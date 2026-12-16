"""Reconcile SELinux neverallow conflicts between M17 plat and M14 vendor policy.

Removes conflicting neverallows from M14 vendor policy where M17 plat policy
explicitly permits the same access. Never edits stock trees; output goes to a
fresh build overlay.

Conflict patterns identified:
  P1 (8): M17 allows appdomain -> system_server_wrapfd (anon_inode ...)
          M14 neverallows vendor apps from base_typeattr attrs containing
          system_server_wrapfd for the same class/perms.
"""
import hashlib
from pathlib import Path
import re
import sys

VENDOR = Path("vendor/etc/selinux/vendor_sepolicy.cil")

P1 = [
    ("attiqi_app_33_0", "base_typeattr_657_33_0"),
    ("mobicore_app", "base_typeattr_700_33_0"),
    ("vendor_ims_app", "base_typeattr_669_33_0"),
    ("vendor_rcs_app", "base_typeattr_674_33_0"),
    ("vendor_sqe_app", "base_typeattr_679_33_0"),
    ("vendor_telephony_silentlogging_app", "base_typeattr_684_33_0"),
    ("vendor_test_app", "base_typeattr_689_33_0"),
    ("vendor_wlbt_app", "base_typeattr_694_33_0"),
]
P1_CLASS = "(anon_inode (ioctl read write create getattr setattr lock relabelfrom relabelto append map unlink link rename execute quotaon mounton audit_access open execmod watch watch_mount watch_sb watch_with_perm watch_reads))"


def read_digest(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("unexpected stock source " + str(path))
    return data


def strip_neverallows(data, pairs, class_str):
    out = []
    removed = 0
    lines = data.split(b"\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(rb"\(neverallow\s+(\S+)\s+(\S+)\s+(.*)\)\s*$", line)
        if m:
            src, tgt, rest = m.group(1), m.group(2), m.group(3)
            for psrc, ptgt in pairs:
                if src == psrc.encode() and tgt == ptgt.encode() and rest.strip() == class_str.encode():
                    removed += 1
                    i += 1
                    continue
        out.append(line)
        i += 1
    return b"\n".join(out), removed


def main(root, dest):
    a = root / "m14-tree"
    vdata = read_digest(a / VENDOR, "718bc2d8903f8c63c7a40be96076f359afa49d3a75029b041cdbe855c4d45e1a")
    vdata, removed = strip_neverallows(vdata, P1, P1_CLASS)
    print("Removed %d conflicting neverallows from M14 vendor overlay" % removed)
    dest.mkdir(parents=True, exist_ok=True)
    out = dest / VENDOR
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(vdata)
    print("Wrote overlay: " + str(out))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
