#!/bin/bash
# extract-files.sh - Extract proprietary blobs from Galaxy M14 5G
# Usage: ./extract-files.sh
# This extracts blobs from a connected M14 5G device (adb root)

set -e

DEVICE=m14xq
VENDOR=samsung
OUT=../../../vendor/${VENDOR}/${DEVICE}/proprietary

echo "=== Extracting proprietary blobs for ${DEVICE} ==="

adb root
adb remount 2>/dev/null || true

mkdir -p ${OUT}/{bin,etc/firmware,lib,lib64,priv-app,app,firmware,etc/permissions}

# One UI framework APKs
for apk in OneUIHome OneUIFramework OneUISettings GoodLock SamsungIcons SamsungWallpapers SamsungThemes; do
    if adb shell test -f /system/priv-app/${apk}/${apk}.apk 2>/dev/null; then
        echo "Pulling ${apk}..."
        adb pull /system/priv-app/${apk}/${apk}.apk ${OUT}/priv-app/ 2>/dev/null || true
    fi
done

# Samsung libraries
for lib in libsec-ril.so libsec-native-feature.so liboneuiframework.so liboneuihome.so; do
    for path in /system/lib64 /vendor/lib64 /system/lib /vendor/lib; do
        if adb shell test -f ${path}/${lib} 2>/dev/null; then
            echo "Pulling ${lib} from ${path}..."
            adb pull ${path}/${lib} ${OUT}/lib64/ 2>/dev/null || true
            break
        fi
    done
done

# RIL binaries
adb pull /vendor/bin/samsung-ril ${OUT}/bin/ 2>/dev/null || true
adb pull /vendor/bin/sec_ril_socket ${OUT}/bin/ 2>/dev/null || true

# Firmware
adb pull /vendor/firmware ${OUT}/firmware/ 2>/dev/null || true

# Permissions
adb pull /etc/permissions ${OUT}/etc/permissions/ 2>/dev/null || true

echo "=== Extraction complete ==="
echo "Blobs saved to: ${OUT}"

# Generate proprietary-files.txt
find ${OUT} -type f | sed "s|${OUT}/||" | sort > ${OUT}/../proprietary-files.txt
echo "Generated proprietary-files.txt"
