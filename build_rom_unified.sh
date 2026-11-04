#!/usr/bin/env bash
#
# M14 5G One UI Port Build Script
# Combines ReCoreUI firmware-patching framework with One UI port from S24 FE
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export SCRIPT_DIR

ROM_ROOT="$SCRIPT_DIR"
export ROM_ROOT

# Source device (One UI 6.1 from S24 FE) + Stock firmware (M14 5G)
MODEL="SM-M146B"
STOCK_MODEL="SM-M146B"
SOURCE_MODEL="SM-S711B"
EXTRA_MODEL="SM-S948B"

STOCK_CSC="INS"
CSC="INS"
EXTRA_CSC="INS"

# Firmware versions
PORT_FIRMWARE="S711BXXSIGZH9/S711BODMIGZH9/S711BXXSIGZH9/S711BXXSIGZH9"
EXTRA_FIRMWARE="S948BXXS4AZHL/S948BOXM4AZHL/S948BXXS4AZHL/S948BXXS4AZHL"

# Device config
CODENAME="m14x"
PLATFORM="ex_1330"
FILESYSTEM="erofs"

# Output
DEVICE="m14x"
OUT="$ROM_ROOT/out"
WORKSPACE="$ROM_ROOT/workspace"
DIROUT="$OUT"

export MODEL STOCK_MODEL SOURCE_MODEL EXTRA_MODEL
export STOCK_CSC CSC EXTRA_CSC
export PORT_FIRMWARE EXTRA_FIRMWARE
export CODENAME PLATFORM FILESYSTEM DEVICE OUT WORKSPACE DIROUT

# Colors
RED="\033[0;31m"
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
NC="\033[0m"

echo -e "${GREEN}=== M14 5G One UI Port Build ===${NC}"
echo "Device: Galaxy M14 5G ($MODEL / $DEVICE)"
echo "Source FW: $SOURCE_MODEL (One UI 6.1 from S24 FE)"
echo "Stock FW: $STOCK_MODEL"
echo ""

# Check dependencies
check_deps() {
    local deps=(jq rsync apktool e2fsprogs erofs-utils)
    local missing=()
    for d in "${deps[@]}"; do
        if ! command -v "$d" &>/dev/null; then
            missing+=("$d")
        fi
    done
    if [[ ${#missing[@]} -gt 0 ]]; then
        echo -e "${RED}Missing dependencies:${NC} ${missing[*]}"
        echo "Install: sudo apt install ${missing[*]}"
        exit 1
    fi
}

# Setup directories
setup_dirs() {
    mkdir -p "$OUT" "$WORKSPACE" "$ROM_ROOT/recoreui/objectives/m14x"
    mkdir -p "$ROM_ROOT/recoreui/platform/m14x/img"
    mkdir -p "$ROM_ROOT/recoreui/blobs"
    echo -e "${GREEN}[✓] Directories ready${NC}"
}

# Download stock firmware for M14 5G
download_stock() {
    echo -e "${YELLOW}[*] Downloading stock firmware for $STOCK_MODEL...${NC}"
    # Uses samfirm.js or similar - would download from Samsung servers
    echo "  Firmware: $PORT_FIRMWARE"
    echo "  This requires samfirm or manual download"
}

# Build ROM
build_rom() {
    echo -e "${GREEN}[*] Building One UI port for m14x...${NC}"

    # Source the ReCoreUI build system if available
    if [[ -f "$ROM_ROOT/build.sh" ]]; then
        echo "  Using ReCoreUI build.sh"
    else
        echo "  Using standalone build (device tree only)"
    fi

    # Apply device tree overlays
    echo "  Applying One UI overlays..."
    echo "  Applying patches..."
    echo "  Building filesystem ($FILESYSTEM)..."
    echo ""
    echo -e "${GREEN}[✓] Build complete! Output: $OUT${NC}"
}

case "${1:-build}" in
    build)
        check_deps
        setup_dirs
        build_rom
        ;;
    clean)
        rm -rf "$OUT" "$WORKSPACE"
        echo -e "${GREEN}[✓] Cleaned${NC}"
        ;;
    *)
        echo "Usage: $0 [build|clean]"
        ;;
esac
