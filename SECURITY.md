# Security boundaries
Treat all inputs as untrusted. Use an isolated unprivileged workspace and verified tools. Avoid mounting images. Do not run inherited binaries without provenance checks.
Unlocking can wipe data and weakens verified boot. Custom firmware may permanently trip Knox. Wallet, Secure Folder, Play Integrity and banking apps may fail. No bypasses. AVB chain, signed rollback indexes, SELinux enforcement, KeyMint, file encryption and patch coverage remain unverified. A newer framework cannot update older vendor security patches.

## M146BXXSFDZI1 stock AVB audit

Full verification failed. AOSP avbtool.py from android-15.0.0_r1 verified the embedded RSA4096 signatures of vbmeta, vbmeta_system, dtbo, prism and optics. The chained public keys matched their parent descriptors. No independent OEM trust anchor was supplied. All six logical image hash trees passed under both root and system metadata. Boot, init_boot, vendor_boot, recovery, dtbo and the remaining direct hashes passed.

Both CSC prism and optics failed SHA-256 tree verification in sparse and raw form. Comparison with the stored leaf hashes found a single different 4096-byte block at index zero in each. Both first blocks include SignerVer03 metadata. Its presence does not establish the cause. The stored top tree blocks match the signed roots. Keep both images unchanged and out of release or recovery packages pending an independent stock comparison. No AVB flags were modified.

To reproduce with a private directory of raw partition images named after the descriptors, use python3 scripts/port9/avb_audit.py /path/to/avbtool.py /path/to/raw. Supply the AOSP tagged source pinned by SHA-256 in the script. Use the stock sboot payload for the bootloader descriptor. The script checks hash, hashtree and chain descriptors. It does not verify device rollback fuses or replace device testing.

The separate binary G CSC reproduced the same first-block failures as binary F. The cause remains undetermined. This observation does not authorise an exception, a bootloader revision change or use of either CSC as verified recovery media.

## DZK6 metadata and policy checkpoint

The offline policy trial uses secilc and libsepol 3.9 with neverallow checks enabled. The raw mix fails on heatmap_default_33_0 in the system_ext 33.0 mapping. Three missing declarations and a conflicting /bus/usb/devices context were isolated. The test uses the M17 sysfs_usb context in place of the M14 sysfs_ss_writable context on a private copy. USB functionality and write requirements are unknown. No access grants were added and no trial policy is distributed.

Strict checks report 122 assertions for stock M14, 212 for stock M17 and 211 for the trial including extended assertions. Among 368 unique printed rule pairs in the trial, ten text pairs occur in neither stock log. Eight involve appdomain and system_server_wrapfd, one involves init relabeling and one involves charonservice setting vendor_ims_prop. Attribute names can change meaning between policies. Review expansions and Android build semantics before inferring new access or changing policy. Runtime enforcement is unverified.

## Expanded policy and power checks

The ten trial-only printed rule pairs expand to 87 concrete ordinary permission intersections. The full trial has 13,551 unique source, target, class and permission tuples, all present among 13,602 M17 tuples. 5,040 are absent from the 8,655 M14 tuples. This comparison excludes extended permissions, unreported rules and runtime constraints. A shared conflict is still a conflict.

[Android 17 init](https://android.googlesource.com/platform/system/core/+/refs/tags/android-17.0.0_r1/init/selinux.cpp) uses OpenSplitPolicy and a different compilation mode from the strict build checks. The decoded source SHA-256 is fe0c79ed657ff7cffbde0026cebd0f741b2b5703dbd092d2e19b2df52b5a139e. The [init build definition](https://android.googlesource.com/platform/system/core/+/refs/tags/android-17.0.0_r1/init/Android.bp) and DZK6 device matrix specify policy version 30.

Under AOSP identifier matching, both stock ODM policies and the mixed set lack matching platform and system_ext identifiers. The M17 product identifier also lacks an ODM counterpart. The fallback probe mirrors AOSP init, which skips build-time neverallow validation. The independent strict checks remain mandatory. No change to the phone, stock policies or enforcing mode was made. Samsung init behavior remains unverified.

The raw mix fails. The temporary declaration and USB trial compiles in memory with zero permissive types. The trial and M17 both show 12 possible file writers for sysfs_usb. Stock M14 has 252 for sysfs_ss_writable in the same compilation mode. Of the trial domains, usbauthservice is absent from the stock M14 writer list. Review USB authorization and the 241 removed domains. These counts include conditional branches and do not demonstrate access to a particular physical node.

## CSC parity evidence

Both DZI1 prism and optics differ from the embedded AVB tree at 103
bytes in offsets 0 through 151. Both binary G images differ at 102 bytes
in the same range. For each image the first interleaved Reed-Solomon
parity equation produced a block matching the original salted SHA-256
leaf. The stored tree was checked against the embedded signed root.
The ext superblock and SignerVer03 marker agree between the raw block
and in-memory comparison. No changed block was written or exported.
The origin and bootloader treatment of the differing bytes remain unknown.
All four raw images still fail verification. Do not use them for rollback.

## CSC archive provenance

SHA-256 comparisons of all eight compressed prism and optics members
from DZI1 and DZK6 CSC and HOME_CSC matched their local extractions and
each other within each device/build. DZI1 LZ4 output matched the archived
sparse inputs. Independently expanding DZK6 with lz4 and simg2img reproduced
the same block-zero-only failure, 103 changed bytes in offsets 0 through
151 for each image, and successful in-memory parity comparison.
The first little-endian word of both partitions was 15 for F, 16 for G
and 8 for DZK6. This correlation with binary revisions does not establish
the format, authenticity or acceptability of that region. Neither CSC
variant resolves the mismatch. No image is approved for recovery.

## DZI1 CSC mount requirements

The binary F vendor_boot v4 platform fragment contains two fstab.s5e8535
files. Both agree with vendor/etc/fstab.s5e8535 on the two physical
read-only ext4 partitions, with nofail, avb and first_stage_mount flags.
Recovery v2 lists both as recoveryonly. Root vbmeta chains prism at
rollback location 2 and optics at 3. The embedded chain keys agree.
The nofail flag does not provide integrity evidence.

Both system scs.rc files import /prism/etc/init/init.rc. The DZI1 and
DZK6 imported files read via debugfs differ only in OMC version and
build ID. They include the OMR mount. Retain the M14 CSC and do not
substitute donor images. Neither raw CSC image passes its hash tree.

The DZK6 heatmap boot action requests mode 0666 on four files under
/efs/FactoryApp/batt_ECT. The mode alone cannot establish effective
access under SELinux or parent-directory restrictions. Hold this
integration for ownership and consumer review. Preserve stock M14
charging and thermal protections. No device EFS changes were made.
