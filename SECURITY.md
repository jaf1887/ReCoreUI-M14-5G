# ReCoreUI Nexus security

## Reporting a concern

Use GitHub’s private vulnerability reporting form under Security when available. Otherwise contact the maintainer through a private channel listed on [the maintainer profile](https://github.com/jaf1887). If no private channel is available, request one without disclosing the issue. Keep credentials, account identifiers, private logs and exploit details out of public reports.

No supported production release exists. The inherited AOSP test certificate and key match the public Android 15 r1 test pair. Anyone can use that pair. It cannot establish release authenticity and must never be used for a Nexus release. Production keys must remain outside the repository and CI.

## Local analysis

Treat all inputs as untrusted. Use an isolated unprivileged workspace and verified tools. Avoid mounting images. Do not run inherited binaries without provenance checks.
Unlocking can wipe data and weakens verified boot. Custom firmware may permanently trip Knox. Wallet, Secure Folder, Play Integrity and banking apps may fail. No bypasses. AVB chain, signed rollback indexes, SELinux enforcement, KeyMint, file encryption and patch coverage remain unverified. A newer framework cannot update older vendor security patches.

## M146BXXSFDZI1 stock AVB audit

Full verification failed. AOSP avbtool.py from android-15.0.0_r1 verified the embedded RSA4096 signatures of vbmeta, vbmeta_system, dtbo, prism and optics. The chained public keys matched their parent descriptors. No independent OEM trust anchor was supplied. All six logical image hash trees passed under both root and system metadata. Boot, init_boot, vendor_boot, recovery, dtbo and the remaining direct hashes passed.

Both CSC prism and optics failed SHA-256 tree verification in sparse and raw form. Comparison with the stored leaf hashes found a single different 4096-byte block at index zero in each. Both first blocks include SignerVer03 metadata. Its presence does not establish the cause. The stored top tree blocks match the signed roots. Keep both images unchanged and out of release or recovery packages pending an independent stock comparison. No AVB flags were modified.

To reproduce with a private directory of raw partition images named after the descriptors, use python3 scripts/port9/avb_audit.py /path/to/avbtool.py /path/to/raw. Supply the AOSP tagged source pinned by SHA-256 in the script. Use the stock sboot payload for the bootloader descriptor. The script checks hash, hashtree and chain descriptors. It does not verify device rollback fuses or replace device testing.

The separate binary G CSC reproduced the same first-block failures as binary F. The cause remains undetermined. This observation does not authorise an exception, a bootloader revision change or use of either CSC as verified recovery media.
