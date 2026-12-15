#!/usr/bin/env bash
# No device operations. Only a verified data image receives a checksum.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
R=$(realpath "${1:?analysis root}")
out=${2:?fresh output directory}
mkdir -- "$out"
python3 "$P/oem_client.py" check "$R" > "$out/inputs.json"
cp=/usr/share/java/dexlib2.jar:/usr/share/java/guava.jar
javac -cp "$cp" -d "$out" "$P/DexContract.java"
java -cp "$out:$cp" DexContract "$R/m14-tree/system/system/system_ext/app/ModemLogging/ModemLogging.apk" \
    "$R"/m17-fixed/system/system/framework/{framework,ext}.jar \
    "$R"/verified-core/com.android.art/javalib/{core-oj,core-libart,apache-xml}.jar | tee "$out/dex.log"
src="$R/erofs-holes"
gcc -O2 -DHAVE_CONFIG_H -D_FILE_OFFSET_BITS=64 -I"$src" -I"$src/include" \
    "$P/erofs_inventory.c" "$src/lib/.libs/liberofs.a" -llz4 -lz -luuid -lcrypto -o "$out/inventory"
expected=$(python3 -c 'import sys,json; print(json.load(open(sys.argv[1]))["primary"]["logical"]["partitions"]["system"]["sha256"])' "$P/../../FIRMWARE_MANIFEST.json")
echo "$expected  $R/m17-lp/system.img" | sha256sum -c -
"$out/inventory" "$R/m17-lp/system.img" > "$out/system.source"
image="$out/system.partial"
python3 "$P/oem_client.py" tar "$R" "$out/system.source" |
    "$R/erofs-wide/mkfs/mkfs.erofs" --tar -zlz4 -U61c9740e-5c91-46ee-a8c3-109829630d32 -T 1640995200 --quiet "$image"
"$R/erofs/bin/fsck.erofs" --extract "$image"
"$out/inventory" "$image" > "$out/system.rebuilt"
python3 "$P/oem_client.py" compare "$R" "$out/system.source" "$out/system.rebuilt" | tee "$out/compare.log"
(cd "$out" && mv system.partial system.img && sha256sum system.img > checksums.tmp && mv checksums.tmp SHA256SUMS)
