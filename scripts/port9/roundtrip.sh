#!/usr/bin/env bash
# Local donor validation only. No AVB signing or packaging.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
R=${1:?WSL analysis root}
out=${2:?new output directory}
mkdir -- "$out"
src="$R/erofs-holes"
gcc -O2 -DHAVE_CONFIG_H -D_FILE_OFFSET_BITS=64 -I"$src" -I"$src/include" \
    "$P/erofs_inventory.c" "$src/lib/.libs/liberofs.a" -llz4 -lz -luuid -lcrypto -o "$out/inventory"
for n in system product; do
    original="$R/m17-lp/$n.img"
    image="$out/$n.img"
    expected=$(python3 -c 'import sys,json; print(json.load(open(sys.argv[1]))["primary"]["logical"]["partitions"][sys.argv[2]]["sha256"])' "$P/../../FIRMWARE_MANIFEST.json" "$n")
    echo "$expected  $original" | sha256sum -c -
    "$R/erofs/bin/fsck.erofs" "$original"
    "$out/inventory" "$original" > "$out/$n.source"
    uuid=$(python3 -c 'import sys,uuid; print(uuid.UUID(sys.argv[1][:32]))' "$expected")
    python3 "$P/metadata.py" tar "$out/$n.source" "$R/m17-fixed/$n" |
        "$R/erofs-wide/mkfs/mkfs.erofs" --tar -zlz4 -U"$uuid" -T 1640995200 --quiet "$image"
    "$R/erofs/bin/fsck.erofs" --extract "$image"
    "$out/inventory" "$image" > "$out/$n.rebuilt"
    python3 "$P/metadata.py" compare "$out/$n.source" "$out/$n.rebuilt"
done
(cd "$out" && sha256sum system.img product.img > checksums.tmp && mv checksums.tmp SHA256SUMS)
