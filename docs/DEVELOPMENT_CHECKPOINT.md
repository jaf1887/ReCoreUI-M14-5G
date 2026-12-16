# Private Core trial

Development only. Do not flash. The experiment uses the metadata-preserving DZK6 rebuild with the DZI1 ModemLogging HIDL client. Five other logical images including product remain stock DZI1. Earlier M17 product comparisons cannot establish compatibility for this mix.

## Reproduction

From the ROM checkout in Ubuntu, use the pinned inputs from the [build guide](../BUILD_GUIDE.md), AOSP avbtool, Android CI 17174557 fec and lpmake, fsck.erofs and a private disposable RSA4096 key. Set TRIAL and OUTPUT to distinct new paths with space for the signed image and raw super. Use the same key to reproduce the hashes.

```sh
base=/root/recore9
export PATH="$base/ota17174557/bin:$PATH"
python3 scripts/port9/avb_trial.py "$base" "$TRIAL" "$KEY"
python3 scripts/port9/super_trial.py "$base" "$TRIAL" "$OUTPUT"
python3 -m unittest discover -s scripts/port9
```

Two signing runs produced matching system and vbmeta hashes. The host verified the system footer and hashtree. The trial preserved non-system descriptors, including the original dtbo, prism and optics chains. The test key has no demonstrated bootloader trust. Samsung-specific trailing data is not reproduced. The CSC discrepancies still prevent rollback acceptance.

Physical acceptance is blocked. ADB found no device. Policy compatibility, VINTF, health services, SSRM, encryption and charging safety remain open. The trial excludes the neverallow removal experiment. No Galaxy AI features are enabled.

## Readback and remaining failures

The 8,287,944,704-byte super.raw matched DZI1 geometry and all six partition hashes on readback. Its SHA-256 is `542a77da6595c1cfbcaa8cba1b8ab0c306efdcb32a5e5f04bcdf499b765bd442`. This is a local development artifact.

`python3 -m unittest discover -s scripts/port9` passed 150 tests. Run `python3 scripts/port9/check_vintf.py /root/recore9 --target-product` for the extracted tree comparison. This checks donor system declarations with target product, vendor and ODM. It does not execute the rebuilt system. The checker returned 65 on both controls and Core, with 7, 8 and 13 undeclared instances respectively. Four appeared only on Core.

- `vendor.samsung.hardware.security.engmode@1.0::ISehEngmode/default`
- `vendor.samsung.hardware.security.vaultkeeper@2.0::ISehVaultKeeper/default`
- `vendor.samsung.hardware.tlc.iccc@1.0::ISehIccc/default`
- `vendor.samsung.hardware.tlc.ucm@2.0::ISehUcm/default`
