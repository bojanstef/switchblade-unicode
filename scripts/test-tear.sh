#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BRIDGE="$PLUGIN_DIR/.build/tear-host/tear_bridge"

if [ ! -x "$BRIDGE" ] || [ "$PLUGIN_DIR/scripts/tear_bridge.blood.src" -nt "$BRIDGE" ]; then
  bash "$PLUGIN_DIR/scripts/build-tear-host.sh"
fi

if [ ! -f "$PLUGIN_DIR/plugin.wasm" ]; then
  bash "$PLUGIN_DIR/scripts/build.sh"
fi

cd "$PLUGIN_DIR"
exec ./node_modules/.bin/tear test test/unicode.tear.ts "$@"
