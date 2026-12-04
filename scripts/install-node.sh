
#!/usr/bin/env bash

set -euo pipefail

# Minimum Node.js major version.
NODE_MAJOR=26

# User-local installation locations.
INSTALL_ROOT="$HOME/.local/lib/nodejs"
BIN_DIR="$HOME/.local/bin"

echo "Checking Node.js installation..."

# Only support Linux.
if [ "$(uname -s)" != "Linux" ]; then
    echo "ERROR: This script supports Linux only."
    exit 1
fi

# Check whether an acceptable Node.js version is already installed.
if command -v node >/dev/null 2>&1; then
    CURRENT_VERSION="$(node --version 2>/dev/null || true)"

    if [[ "$CURRENT_VERSION" =~ ^v?([0-9]+)\. ]]; then
        CURRENT_MAJOR="${BASH_REMATCH[1]}"

        if (( CURRENT_MAJOR >= NODE_MAJOR )); then
            echo "Node.js $CURRENT_VERSION is already installed."
            echo "Required: Node.js $NODE_MAJOR or newer."

            if ! command -v npm >/dev/null 2>&1; then
                echo "ERROR: npm is missing from PATH."
                exit 1
            fi

            echo "npm: $(npm --version)"
            echo "No installation necessary."
            exit 0
        fi

        echo "Node.js $CURRENT_VERSION is older than required."
    else
        echo "Existing Node.js version could not be determined."
    fi
else
    echo "Node.js is not installed."
fi

echo "Installing Node.js $NODE_MAJOR or newer..."

# Verify installation prerequisites.
for cmd in curl python3 tar sha256sum; do
    if ! command -v "$cmd" >/dev/null 2>&1; then
        echo "ERROR: Required command '$cmd' is missing."
        exit 1
    fi
done

# Determine Node.js binary architecture.
case "$(uname -m)" in
    x86_64)
        NODE_ARCH="x64"
        ;;
    aarch64|arm64)
        NODE_ARCH="arm64"
        ;;
    *)
        echo "ERROR: Unsupported architecture: $(uname -m)"
        exit 1
        ;;
esac

# Find the latest Node.js release for the requested major version.
INDEX_URL="https://nodejs.org/dist/index.json"

NODE_VERSION=$(
    curl -fsSL "$INDEX_URL" |
    python3 -c "
import json, sys

versions = json.load(sys.stdin)
matches = [
    v['version'] for v in versions
    if v['version'].startswith('v${NODE_MAJOR}.')
]

if not matches:
    sys.exit('No Node.js ${NODE_MAJOR}.x release found')

print(matches[0])
"
)

echo "Installing Node.js $NODE_VERSION ($NODE_ARCH)..."

ARCHIVE="node-${NODE_VERSION}-linux-${NODE_ARCH}.tar.xz"
DOWNLOAD_URL="https://nodejs.org/dist/${NODE_VERSION}"

TEMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TEMP_DIR"' EXIT

cd "$TEMP_DIR"

# Download Node.js and official checksums.
curl -fSLO "${DOWNLOAD_URL}/${ARCHIVE}"
curl -fsSLO "${DOWNLOAD_URL}/SHASUMS256.txt"

# Verify downloaded archive.
grep "  ${ARCHIVE}$" SHASUMS256.txt | sha256sum -c -

# Install into the user's local directory.
mkdir -p "$INSTALL_ROOT" "$BIN_DIR"

NODE_DIR="${INSTALL_ROOT}/${NODE_VERSION}"

rm -rf "$NODE_DIR"
mkdir -p "$NODE_DIR"

tar -xJf "$ARCHIVE" \
    --strip-components=1 \
    -C "$NODE_DIR"

# Create convenient executable links.
ln -sfn "$NODE_DIR/bin/node" "$BIN_DIR/node"
ln -sfn "$NODE_DIR/bin/npm" "$BIN_DIR/npm"
ln -sfn "$NODE_DIR/bin/npx" "$BIN_DIR/npx"

# Make local binaries available in future shells.
PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'

for rc in "$HOME/.profile" "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$rc" ] && ! grep -Fq "$PATH_LINE" "$rc"; then
        echo "$PATH_LINE" >> "$rc"
    fi
done

# Make available in this terminal immediately.
export PATH="$BIN_DIR:$PATH"

echo ""
echo "Node.js installation complete."
echo "Node: $(node --version)"
echo "npm:  $(npm --version)"
echo ""
echo "Installation directory: $NODE_DIR"
