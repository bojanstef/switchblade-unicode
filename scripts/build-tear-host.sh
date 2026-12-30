#!/usr/bin/env bash
set -euo pipefail

PLUGIN_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SB_DIR="${SWITCHBLADE_REPO:-$(cd "$PLUGIN_DIR/../switchblade" && pwd)}"
STAGE="$PLUGIN_DIR/.build/tear-host"
OUT="$STAGE/tear_bridge"

# shellcheck source=/dev/null
ROOT="$SB_DIR"
. "$SB_DIR/scripts/toolchain.sh"
ensure_std_store

mkdir -p "$STAGE/libs" "$STAGE/bridge"
if [ ! -d "$STAGE/libs/bwasm" ]; then
  cp -R "$SB_DIR/libs/bwasm" "$SB_DIR/libs/plugin" "$SB_DIR/libs/plugin-host" "$STAGE/libs/"
fi

cat > "$STAGE/workspace.blood" <<'EOF'
Workspace {
    members: [
        "libs/bwasm",
        "libs/plugin",
        "libs/plugin-host",
        "bridge"
    ]
}
EOF

cat > "$STAGE/bridge/package.blood" <<'EOF'
Package {
    name: "tear_bridge"
    entry: "tear_bridge.main"
    caps: [.Env, .Fs, .Stdio]
    deps: [
        Dep { name: "plugin" }
        Dep { name: "plugin.host" }
    ]
}
EOF

cp "$PLUGIN_DIR/scripts/tear_bridge.blood.src" "$STAGE/bridge/main.blood"

(cd "$STAGE" && "$BLOOD" build tear_bridge.main --release -o "$OUT")
