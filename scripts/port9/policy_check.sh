#!/usr/bin/env bash
# Offline strict policy comparison. Never emit installable policy.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd)
cd "${1:?analysis root}"
case "${2:?stock14, stock17, mixed or trial}" in
    stock14) n=m14-tree; vendor=m14-tree ;;
    stock17) n=m17-fixed; vendor=m17-fixed ;;
    mixed|trial) n=m17-fixed; vendor=m14-tree ;;
    *) exit 2 ;;
esac
s=$n/system/system/etc/selinux
e=$n/system/system/system_ext/etc/selinux
p=$n/product/etc/selinux
v=$vendor/vendor/etc/selinux
test "$(cat "$v/plat_sepolicy_vers.txt")" = 33.0
files=("$s/plat_sepolicy.cil" "$s/mapping/33.0.cil" "$s/mapping/33.0.compat.cil"
       "$e/system_ext_sepolicy.cil" "$e/mapping/33.0.cil" "$e/mapping/33.0.compat.cil")
for x in "$p/product_sepolicy.cil" "$p/mapping/33.0.cil"; do
    if test -f "$x"; then files+=("$x"); fi
done
policy=$v/vendor_sepolicy.cil
if test "$2" = trial; then
    # Evaluate the narrower platform USB label on a private temporary copy.
    tmp=$(mktemp -d)
    trap 'rm -f -- "$tmp/vendor.cil"; rmdir "$tmp"' EXIT
    python3 - "$policy" "$s/plat_sepolicy.cil" "$tmp/vendor.cil" <<'PY'
from pathlib import Path
import sys
vendor, platform, out = map(Path, sys.argv[1:])
line = '(genfscon sysfs "/bus/usb/devices" (u object_r sysfs_ss_writable ((s0) (s0))))'
new = line.replace('sysfs_ss_writable', 'sysfs_usb')
lines = vendor.read_text().splitlines()
if lines.count(line) != 1 or platform.read_text().splitlines().count(new) != 1:
    raise ValueError("unexpected USB contexts")
lines.remove(line)
out.write_text("\n".join(lines) + "\n")
PY
    policy=$tmp/vendor.cil
    files+=("$P/m14-dzk6-compat.cil")
fi
files+=("$v/plat_pub_versioned.cil" "$policy")
case "${3:-strict}" in
    strict) ./policy-tools/secilc39 -m -M true -G -c 30 -o /dev/null -f /dev/null "${files[@]}" ;;
    members) ./policy-tools/cil_members "${files[@]}" ;;
    init-probe)
        # AOSP android-17.0.0_r1 init/selinux.cpp, OpenSplitPolicy.
        # Separate from the strict build gate. Discard the policy immediately.
        python3 "$P/policy_probe.py" "$n" "$vendor" "${files[@]}"
        ;;
    *) exit 2 ;;
esac
