#!/bin/bash
# build_rom.sh - Build script for Galaxy M14 5G One UI 6.1 Port (from S24 FE)
# Usage: ./build_rom.sh [clean|bacon|otapackage|recovery]

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}=== Galaxy M14 5G One UI 6.1 Port Build Script ===${NC}"
echo "Device: m14xq (SM-M146B/DS)"
echo "Source: One UI 6.1 from Samsung Galaxy S24 FE"
echo ""

# Detect environment
if [ -z "$ANDROID_BUILD_TOP" ]; then
    echo -e "${YELLOW}[!] ANDROID_BUILD_TOP not set. Are you in the AOSP root?${NC}"
    echo "    Run: source build/envsetup.sh && lunch lineage_m14xq-userdebug"
    exit 1
fi

DEVICE="m14xq"
VENDOR="samsung"
TARGET="lineage_${DEVICE}-userdebug"

ACTION=${1:-bacon}

echo -e "${GREEN}[*] Target device:${NC} $DEVICE"
echo -e "${GREEN}[*] Build variant:${NC} $TARGET"
echo -e "${GREEN}[*] Action:${NC} $ACTION"
echo ""

# Ensure environment is loaded
if [ ! -f build/envsetup.sh ]; then
    echo -e "${RED}[X] build/envsetup.sh not found. Are you in the AOSP root directory?${NC}"
    exit 1
fi

# Source environment
source build/envsetup.sh

# Lunch
echo -e "${GREEN}[*] Running lunch for ${TARGET}...${NC}"
lunch $TARGET || {
    echo -e "${RED}[X] Lunch failed. Make sure device tree is synced.${NC}"
    exit 1
}

case "$ACTION" in
    clean)
        echo -e "${YELLOW}[*] Cleaning build...${NC}"
        make clean
        mka clean
        ;;
    bacon)
        echo -e "${GREEN}[*] Building ROM (bacon)...${NC}"
        mka bacon -j$(nproc --all)
        ;;
    otapackage)
        echo -e "${GREEN}[*] Building OTA package...${NC}"
        mka otapackage -j$(nproc --all)
        ;;
    recovery)
        echo -e "${GREEN}[*] Building recovery image...${NC}"
        mka recoveryimage -j$(nproc --all)
        ;;
    boot)
        echo -e "${GREEN}[*] Building boot image...${NC}"
        mka bootimage -j$(nproc --all)
        ;;
    systemimage)
        echo -e "${GREEN}[*] Building system image...${NC}"
        mka systemimage -j$(nproc --all)
        ;;
    vendorimage)
        echo -e "${GREEN}[*] Building vendor image...${NC}"
        mka vendorimage -j$(nproc --all)
        ;;
    *)
        echo -e "${RED}[X] Unknown action: $ACTION${NC}"
        echo "Usage: $0 [clean|bacon|otapackage|recovery|boot|systemimage|vendorimage]"
        exit 1
        ;;
esac

echo -e "${GREEN}[✓] Build complete!${NC}"
echo -e "${GREEN}[✓] Output: out/target/product/${DEVICE}/${NC}"
