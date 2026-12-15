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
