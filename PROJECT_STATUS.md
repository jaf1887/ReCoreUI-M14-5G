# ReCoreUI 9 Ultra — M14x Edition

**Development**

**Main development device — Galaxy M14 5G (SM-M146B, m14x)**

The binary F reference M146BXXSFDZI1 passed ZIP integrity checks and all five embedded Odin checksums. An independently authenticated digest and the phone's full build and board revision remain outstanding. No device writes have been performed.

M176BXXS8DZK6 extracted properties confirm Android 17, SDK 37 and One UI 9. Unmodified Core exceeds target capacity. Samsung health policy compatibility remains unresolved. The local S23 FE reference is Android 16 and remains isolated. No release package exists.

See [firmware evidence](FIRMWARE_MANIFEST.json), [progress](PROGRESS.json) and [host tests](TEST_REPORT.md).

## DZK6 metadata and policy checkpoint

The corrected EROFS tar rebuild preserved source metadata and file hashes across system and product. The unsigned validation images fit before AVB. Policy compilation, security and telephony HAL differences, thermal policy retention, AVB, rollback and physical testing remain open. See BUILD_MANIFEST.json for local hashes.
