Galaxy M14 5G - One UI 6.1 Port (from S24 FE)
=================================================

This project combines:
  - ReCoreUI firmware-patching framework (objectives/m14x)
  - One UI 6.1 framework ported from Samsung Galaxy S24 FE (SM-S711B)
  - LineageOS 21 device tree for Galaxy M14 5G (SM-M146B)

Device: Galaxy M14 5G (SM-M146B/DS, m14x)
Platform: Exynos 1380 (S5E8835)
Source FW: S24 FE (One UI 6.1 / Android 16)

Directory layout:
  build_rom_unified.sh      - Main build script
  recoreui/                 - ReCoreUI m14x support (cloned/downloaded)
    objectives/m14x/        - Device objective config & patches
    platform/m14x/          - Platform-specific files (kernel, images)
  device/samsung/m14xq/     - LineageOS device tree (fallback source build)
  vendor/samsung/m14xq/     - Vendor blobs
  scripts/                  - Porting utilities
  build/                    - Build configuration
  docs/                     - Documentation

Prerequisites (Linux):
  sudo apt install jq rsync apktool e2fsprogs erofs-utils openjdk-17-jdk

Build:
  ./build_rom_unified.sh build

Output:
  out/ - Flashable ROM zip

Notes:
  - Requires stock firmware for SM-M146B and source firmware for SM-S711B
  - Proprietary blobs must be extracted from your own devices
  - Samsung Knox will be tripped
