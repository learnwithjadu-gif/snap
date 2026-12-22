#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORK="$ROOT/workbench"
mkdir -p "$WORK"
TMP="$(mktemp)"
trap 'rm -f "$TMP"' EXIT
EXPECTED="a2d26fe06359a4ed9f9853b073f35a14fcd6da8d9dccfafc68a5a2fcf7e6efd0"
command -v base64 >/dev/null || { echo "[!] base64 is required" >&2; exit 1; }
command -v sha256sum >/dev/null || { echo "[!] sha256sum is required" >&2; exit 1; }
python3 - "$ROOT" "$TMP" "$EXPECTED" <<'PY'
import base64, hashlib, lzma, pathlib, sys, tarfile
root = pathlib.Path(sys.argv[1]).resolve()
archive = pathlib.Path(sys.argv[2])
expected = sys.argv[3]
parts = sorted(root.glob("bundle-v2.part.*"))
if len(parts) != 15:
    raise SystemExit(f"Expected 15 versioned bundle parts, found {len(parts)}")
with archive.open("wb") as out:
    for part in parts:
        raw = base64.b64decode(part.read_text().strip(), validate=True)
        out.write(raw)
actual = hashlib.sha256(archive.read_bytes()).hexdigest()
if actual != expected:
    raise SystemExit(f"Bundle checksum mismatch: {actual}")
with lzma.open(archive, "rb") as compressed:
    with tarfile.open(fileobj=compressed, mode="r:") as tf:
        members = tf.getmembers()
        for member in members:
            target = (root / "workbench" / member.name).resolve()
            work = (root / "workbench").resolve()
            if target != work and work not in target.parents:
                raise SystemExit(f"Unsafe archive path: {member.name}")
            if member.issym() or member.islnk() or member.isdev():
                raise SystemExit(f"Refusing link/device member: {member.name}")
        tf.extractall(root / "workbench")
PY
chmod +x "$WORK/snap" "$WORK/tools/optional-tools.sh"
echo "[+] Verified SNAP v2 synthetic bundle; source extracted into workbench/"
echo "[+] Persistent workbench/state and workbench/reports are excluded from the bundle and remain intact"
exec "$WORK/snap" run "$@"
