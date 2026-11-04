# Galaxy M14 5G One UI 6.1 Port (from S24 FE)
================================================

## Overview

This is a One UI 6.1 port for the Samsung Galaxy M14 5G (SM-M146B/DS,
codename: m14xq). The port uses LineageOS 21 (Android 14) as the base and
imports the One UI 6.1 framework from the Samsung Galaxy S24 FE.

## Device Specifications

| Component | Specification |
|-----------|---------------|
| Model | SM-M146B/DS |
| Codename | m14xq |
| Platform | Exynos 1380 (S5E8835) / SM6225 |
| CPU | 4x Cortex-A78 @ 2.4GHz + 4x Cortex-A55 @ 2.0GHz |
| GPU | ARM Mali-G68 MP4 |
| RAM | 4GB / 6GB LPDDR4X |
| Storage | 64GB / 128GB UFS 2.2 |
| Display | 6.5 inch PLS LCD, 1080 x 2408, 90Hz |
| Camera | 50MP main + 5MP ultrawide + 2MP macro |
| Battery | 6000 mAh, 25W charging |
| Android | 14 (One UI 6.1) |

## Directory Structure

device/samsung/m14xq/          # Device tree (makefiles, configs, props)
device/samsung/m14xq-kernel/   # Kernel source & defconfig
device/samsung/m14xq-vendor/   # Vendor-specific config
device/samsung/m14xq-proprietary/  # Proprietary blobs (extract from device)
vendor/samsung/m14xq/          # Vendor blobs makefiles
device/samsung/oneui-common/   # One UI 6.1 common framework
device/samsung/s24fe/          # S24 FE reference (One UI source)
device/samsung/s24fe-vendor/   # S24 FE vendor blobs
build/                         # Build scripts
scripts/                       # Porting automation
patches/                       # Device-specific patches
docs/                          # Documentation

## Build Instructions

### Prerequisites

sudo apt install bc bison build-essential ccache curl flex g++-multilib gcc-multilib git gnupg gperf imagemagick lib32ncurses5-dev lib32readline-dev lib32z1-dev liblz4-tool libncurses5-dev libsdl1.2-dev libwxgtk3.0-gtk3-dev libxml2 libxml2-utils lzop pngcrush rsync schedtool squashfs-tools xsltproc zip zlib1g-dev openjdk-11-jdk

### Initialize Repo

repo init -u https://github.com/LineageOS/android.git -b lineage-21.0 --git-lfs
cp .repo/local_manifests/m14xq-oneui.xml .repo/local_manifests/
repo sync -c -j --force-sync --no-clone-bundle

### Build

source build/envsetup.sh
lunch lineage_m14xq-userdebug
mka bacon -j

Or use the build script:
./build/build_rom.sh bacon

## Porting from S24 FE

The One UI 6.1 framework is sourced from the S24 FE:

./scripts/port_from_s24fe.sh

## Important Notices

1. **Proprietary blobs**: You must extract proprietary vendor blobs from your own
   M14 5G and S24 FE devices. Do not distribute copyrighted blobs.
2. **Kernel**: The kernel source for Exynos 1380 must be obtained from Samsung
   or LineageOS community sources.
3. **Warranty**: Flashing custom ROMs may void your warranty.
4. **Backup**: Always backup your data before flashing.

## Known Issues (Port)

- Some One UI features may not work on Exynos 1380 (designed for Exynos 2400)
- Camera post-processing may require porting from S24 FE blobs
- Samsung Knox will be tripped (custom ROM)
- Samsung Pay / Secure Folder require Knox and will not work

## Credits

- LineageOS project for Android 14 base
- Samsung for One UI 6.1 framework
- Community device tree contributors