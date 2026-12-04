
#!/usr/bin/env bash

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UI_DIR="$REPO_ROOT/user_interface"

cd "$REPO_ROOT"

# Install Node.js and npm if missing.
if ! command -v node >/dev/null 2>&1 || \
   ! command -v npm >/dev/null 2>&1; then
    echo "Node.js or npm is missing. Installing Node.js..."
    bash scripts/install-node.sh

    # Make newly installed Node.js available immediately.
    export PATH="$HOME/.local/bin:$PATH"
fi

# Verify Node.js and npm.
if ! command -v node >/dev/null 2>&1 || \
   ! command -v npm >/dev/null 2>&1; then
    echo "ERROR: Node.js/npm installation failed."
    exit 1
fi

# Install frontend dependencies if necessary.
if [ ! -d "$UI_DIR/node_modules" ]; then
    echo "Installing Sol-Ark frontend dependencies..."
    cd "$UI_DIR"
    npm ci
fi

# Build frontend.
echo "Building SolArk frontend..."
cd "$UI_DIR"
npm run build

echo "Sol-Ark frontend build completed."
