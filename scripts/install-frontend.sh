
#!/usr/bin/env bash

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UI_DIR="$REPO_ROOT/user_interface"
NODE_INSTALL_SCRIPT="$REPO_ROOT/scripts/install-node.sh"

echo "SolArk frontend dependency setup"

# Verify Node.js and npm.
if ! command -v node >/dev/null 2>&1 || \
   ! command -v npm >/dev/null 2>&1; then

    echo "Node.js or npm is missing."
    echo "Running Node.js installation script..."

    if [ ! -f "$NODE_INSTALL_SCRIPT" ]; then
        echo "ERROR: Node installation script not found:"
        echo "$NODE_INSTALL_SCRIPT"
        exit 1
    fi

    bash "$NODE_INSTALL_SCRIPT"

    # Make the user-local Node installation available immediately.
    export PATH="$HOME/.local/bin:$PATH"
fi

# Verify installation.
if ! command -v node >/dev/null 2>&1; then
    echo "ERROR: Node.js installation failed."
    exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
    echo "ERROR: npm installation failed."
    exit 1
fi

echo "Node.js: $(node --version)"
echo "npm:     $(npm --version)"

mkdir -p "$UI_DIR"

cd "$UI_DIR"

# Initialize the project if package.json does not exist.
if [ ! -f package.json ]; then
    echo "Creating frontend package.json..."
    npm init -y
fi

echo "Installing frontend dependencies..."

# Runtime library for Home Assistant web components.
npm install lit

# Frontend build and type-checking tools.
npm install --save-dev vite typescript @types/node

echo ""
echo "Frontend dependencies installed successfully."
echo ""
echo "Installed packages:"
npm list --depth=0

echo ""
echo "Next: configure vite.config.ts and TypeScript."
