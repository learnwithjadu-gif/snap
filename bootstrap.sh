#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
EXPECTED="2947038de371c80d86e73a0c93eae6b161c6cea7cf95c61984417cefacca9a18"
command -v base64 >/dev/null || { echo "[!] base64 is required" >&2; exit 1; }
command -v tar >/dev/null || { echo "[!] tar is required" >&2; exit 1; }
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
cat "$ROOT"/bundle.part.* | base64 -d > "$TMP"
ACTUAL="$(sha256sum "$TMP" | awk '{print $1}')"
[[ "$ACTUAL" == "$EXPECTED" ]] || { echo "[!] Bundle checksum mismatch; refusing extraction" >&2; exit 1; }
python3 - "$TMP" "$ROOT" <<'PY'
import pathlib, sys, tarfile
archive, root = sys.argv[1], pathlib.Path(sys.argv[2]).resolve()
with tarfile.open(archive, "r:gz") as tf:
    members = tf.getmembers()
    for item in members:
        dest = (root / item.name).resolve()
        if dest != root and root not in dest.parents:
            raise SystemExit(f"Unsafe archive path: {item.name}")
        if item.issym() or item.islnk() or item.isdev():
            raise SystemExit(f"Refusing link/device member: {item.name}")
    tf.extractall(root)
PY
chmod +x "$ROOT/snap" "$ROOT/tools/optional-tools.sh"
echo "[+] Verified synthetic SNAP bundle and extracted project"
exec "$ROOT/snap" run "$@"
