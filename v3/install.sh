#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUNDLE_PREFIX="$ROOT/v3/snap3-v3.0.1.part."
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/snap3-v3/3.0.1"
EXPECTED_SHA256="f734a3abbdbdafe1db2ba8420108cc5a9b6b7c0d80f6ae3ed79bfece71a76940"
command -v python3 >/dev/null || { echo "[!] python3 is required" >&2; exit 1; }
command -v base64 >/dev/null || { echo "[!] base64 is required" >&2; exit 1; }
command -v sha256sum >/dev/null || { echo "[!] sha256sum is required" >&2; exit 1; }
shopt -s nullglob
parts=("${BUNDLE_PREFIX}"*)
[[ ${#parts[@]} -eq 6 ]] || { echo "[!] Expected six v3.0.1 source bundle parts, found ${#parts[@]}" >&2; exit 1; }
if [[ -e "$DEST" ]]; then
  if [[ -f "$DEST/snap3/__main__.py" ]]; then
    echo "[+] SNAP v3.0.1 already exists at $DEST; preserving it."
  else
    echo "[!] $DEST exists but is incomplete; refusing to overwrite it." >&2
    exit 1
  fi
else
  parent="$(dirname "$DEST")"
  mkdir -p "$parent"
  tmp="$(mktemp -d "$parent/.snap3-v3.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  cat "${parts[@]}" | base64 --decode > "$tmp/source.tar.xz"
  ACTUAL_SHA256="$(sha256sum "$tmp/source.tar.xz" | awk '{print $1}')"
  [[ "$ACTUAL_SHA256" == "$EXPECTED_SHA256" ]] || { echo "[!] Source archive SHA-256 mismatch" >&2; exit 1; }
  mkdir "$tmp/extract"
  python3 - "$tmp/source.tar.xz" "$tmp/extract" <<'PY'
import pathlib, sys, tarfile
archive, destination = map(pathlib.Path, sys.argv[1:])
root = destination.resolve()
with tarfile.open(archive, "r:xz") as tf:
    for member in tf.getmembers():
        target = (root / member.name).resolve()
        if target != root and root not in target.parents:
            raise SystemExit(f"Unsafe archive path: {member.name}")
        if member.issym() or member.islnk() or member.isdev():
            raise SystemExit(f"Refusing link/device member: {member.name}")
    tf.extractall(destination, filter="data")
PY
  [[ -f "$tmp/extract/snap3/__main__.py" && -f "$tmp/extract/pyproject.toml" ]] || { echo "[!] Archive layout verification failed" >&2; exit 1; }
  mv "$tmp/extract" "$DEST"
fi
export SNAP3_HOME="$DEST"
export PYTHONPATH="$DEST${PYTHONPATH:+:$PYTHONPATH}"
python3 -m snap3 self-test
mkdir -p "$HOME/.local/bin"
if [[ ! -e "$HOME/.local/bin/snap3" ]]; then
  cat > "$HOME/.local/bin/snap3" <<'WRAPPER'
#!/usr/bin/env bash
set -Eeuo pipefail
SNAP3_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/snap3-v3/3.0.1"
export PYTHONPATH="$SNAP3_HOME${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m snap3 "$@"
WRAPPER
  chmod 0755 "$HOME/.local/bin/snap3"
  echo "[+] Installed command: $HOME/.local/bin/snap3"
else
  echo "[!] Existing $HOME/.local/bin/snap3 was preserved; run with PYTHONPATH=$DEST python3 -m snap3"
fi
