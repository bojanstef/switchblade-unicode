#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SB_DIR="${SWITCHBLADE_REPO:-$(cd "$PLUGIN_DIR/../switchblade" && pwd)}"

if ! command -v wasm-ld >/dev/null 2>&1; then
  if command -v rustup >/dev/null 2>&1; then
    RUST_WASM_LD_DIR="$(dirname "$(rustup which rustc)")/../lib/rustlib/$(rustc -vV | awk '/^host:/{print $2}')/bin/gcc-ld"
    if [ -x "$RUST_WASM_LD_DIR/wasm-ld" ]; then
      export PATH="$RUST_WASM_LD_DIR:$PATH"
    fi
  fi
fi

if ! command -v wasm-ld >/dev/null 2>&1; then
  echo "build.sh: wasm-ld not found on PATH (install LLVM/LLD or Rust stable toolchain)" >&2
  exit 1
fi

bash "$SB_DIR/scripts/build-plugin.sh" "$PLUGIN_DIR" -o "$PLUGIN_DIR/plugin.wasm" "$@"
ls -lh "$PLUGIN_DIR/plugin.wasm"
