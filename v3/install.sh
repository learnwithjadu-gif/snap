#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
ARCHIVE="$ROOT/v3/snap3-source.tar.xz"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/snap3-v3/3.0.0"
command -v python3 >/dev/null || { echo "[!] python3 is required" >&2; exit 1; }
command -v tar >/dev/null || { echo "[!] tar is required" >&2; exit 1; }
if [[ ! -f "$ARCHIVE" ]]; then echo "[!] Missing source archive: $ARCHIVE" >&2; exit 1; fi
if [[ ! -f "$DEST/snap3/__main__.py" ]]; then
  parent="$(dirname "$DEST")"; mkdir -p "$parent"
  tmp="$(mktemp -d "$parent/.snap3-v3.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  tar -xJf "$ARCHIVE" -C "$tmp"
  [[ -f "$tmp/snap3/__main__.py" && -f "$tmp/pyproject.toml" ]] || { echo "[!] Archive layout verification failed" >&2; exit 1; }
  mkdir -p "$DEST"
  cp -a "$tmp/." "$DEST/"
fi
export SNAP3_HOME="$DEST"
export PYTHONPATH="$DEST${PYTHONPATH:+:$PYTHONPATH}"
python3 -m snap3 self-test
mkdir -p "$HOME/.local/bin"
if [[ ! -e "$HOME/.local/bin/snap3" ]]; then
  cat > "$HOME/.local/bin/snap3" <<'WRAPPER'
#!/usr/bin/env bash
set -Eeuo pipefail
SNAP3_HOME="${XDG_DATA_HOME:-$HOME/.local/share}/snap3-v3/3.0.0"
export PYTHONPATH="$SNAP3_HOME${PYTHONPATH:+:$PYTHONPATH}"
exec python3 -m snap3 "$@"
WRAPPER
  chmod 0755 "$HOME/.local/bin/snap3"
  echo "[+] Installed command: $HOME/.local/bin/snap3"
else
  echo "[!] Existing $HOME/.local/bin/snap3 was preserved; run with PYTHONPATH=$DEST python3 -m snap3"
fi
