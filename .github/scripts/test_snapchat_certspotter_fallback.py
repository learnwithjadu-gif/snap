import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).with_name("snapchat-certspotter-fallback.py")
SPEC = importlib.util.spec_from_file_location("snapchat_certspotter_fallback", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CertSpotterFallbackTests(unittest.TestCase):
    def test_only_failed_scope_is_retried_and_out_of_scope_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "out"
            output.mkdir()
            scope = {
                "targets": [
                    {"pattern": "*.sc-core.net", "asset_type": "URL wildcard", "max_severity": "critical"},
                    {"pattern": "accounts.snapchat.com", "asset_type": "URL", "max_severity": "critical"},
                ],
                "out_of_scope": ["support.snapchat.com"],
            }
            (root / "scope.json").write_text(json.dumps(scope), encoding="utf-8")
            (output / "passive-assets.json").write_text(json.dumps({
                "network_policy": {"passive_source_requests": 2, "target_host_requests": 0},
                "query_errors": ["Certificate-transparency query failed for %.sc-core.net: HTTP Error 502"],
                "assets": [], "asset_count": 0, "limitations": [],
            }), encoding="utf-8")
            with patch.object(MODULE, "fetch", return_value=[
                {"id": "ct-1", "name_value": "api.sc-core.net", "not_before": "2026-12-01T00:00:00Z",
                 "entry_timestamp": "2026-12-01T00:00:00Z"},
                {"id": "ct-2", "name_value": "support.snapchat.com"},
            ]) as fetch:
                result = MODULE.augment(root / "scope.json", output, root / "summary.json", 10)
            fetch.assert_called_once_with("sc-core.net", True, 10)
            report = json.loads((output / "passive-assets.json").read_text(encoding="utf-8"))
            self.assertEqual([item["hostname"] for item in report["assets"]], ["api.sc-core.net"])
            self.assertEqual(result["target_host_requests"], 0)
            self.assertEqual(result["dns_lookups"], 0)
            self.assertEqual(result["provider_counts"]["Cert Spotter API v1"], 1)
            self.assertEqual(result["status"], "partial")

    def test_fetch_is_limited_to_fixed_https_provider(self):
        class Response:
            status = 200
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self, _limit): return b"[]"

        class Opener:
            def open(self, request, timeout):
                from urllib.parse import urlsplit
                parsed = urlsplit(request.full_url)
                self.asserted = (parsed.scheme, parsed.hostname, parsed.path, timeout)
                return Response()

        opener = Opener()
        with patch.object(MODULE.urllib.request, "build_opener", return_value=opener):
            self.assertEqual(MODULE.fetch("sc-core.net", True, 12), [])
        self.assertEqual(opener.asserted, ("https", "api.certspotter.com", "/v1/issuances", 12))


if __name__ == "__main__":
    unittest.main()
