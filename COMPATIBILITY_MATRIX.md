# Provisional component policy
Samsung release records establish OS families only. Upstream m14x configuration supplies target assumptions. Donor hardware remains unverified.

|Component|M14|M17|S23 FE|Disposition|
|---|---|---|---|---|
|Framework|Android 15 F candidate|Android 17|Android 16|Requires adaptation|
|SoC, CPU, GPU|ex_1330 upstream|1330 expected|2200 expected|Must retain target implementation|
|Display, resolution, touch|60/90 Hz non-AMOLED per upstream|Unknown|Unknown|Must retain target implementation|
|RAM, refresh, sensors, NFC, GNSS|Unknown variant|Unknown|Unknown|Requires physical validation|
|Kernel, ABI, modules, dynamic partitions|Unknown|Unknown|Unknown|Must retain target implementation|
|Camera sensors and HAL, fingerprint|Side key per upstream|Unknown|Unknown|Must retain target implementation|
|Modem, radio, Wi-Fi, Bluetooth, USB, audio codecs|Unknown|Unknown|Unknown|Must retain target implementation|
|Battery capacity, charging, thermal zones, power and sensors HAL|Stock SIOP expected|Unknown|Unknown|Must retain target implementation|
|VINTF, SELinux, file encryption, KeyMint, Keystore|Unknown|Unknown|Unknown|Requires adaptation|

## Extracted binary F evidence superseding the provisional target column

| Item | M146BXXSFDZI1 | Decision |
|---|---|---|
| Vendor | SM-M146B, m14x, erd8535, s5e8535, Mali EGL, arm64-v8a and 32-bit ARM | Retain target |
| System | Android 15, SDK 35, One UI 70000, essi | Requires adaptation to M17 |
| Vendor interface | SDK 33, first API 33, VINTF target level 7 | Requires framework compatibility validation |
| Kernel | 5.15.197-android13-3-31192385 | Retain boot and matching modules |
| Boot images | boot, init_boot and vendor_boot v4, recovery v2 | Retain target |
| Dynamic group | 8,283,750,400 bytes maximum, 7,852,240,896 used | 431,509,504 bytes nominal headroom before alignment |
| Logical images | system, product, odm, vendor, system_dlkm and vendor_dlkm, all EROFS | Keep target layout |
| Data | F2FS with v2 inline wrapped-key file encryption and wrapped-key metadata encryption | Preserve fstab and validate KeyMint physically |
| Power | AIDL IPower 2, HIDL thermal 1.0 and 2.0 | Preserve target and test physically |

The older S711BXXSIGZH9 reference uses s5e9925, device r11s and a 12,002,000,896-byte group including optics and prism. Its 9,849,319,424 bytes of used extents exceed the M14 group. Its partition layout cannot be reused. No M17 image has been measured.
