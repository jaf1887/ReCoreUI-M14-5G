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

## Selected device manifest declarations

These entries precede SKU selection and override resolution. M17 remains unmeasured. Keep M14 implementations and validate the M17 framework against them.

| HAL | M14 F | S23 FE GZH9 |
|---|---|---|
| android.hardware.camera.provider | aidl 1  ICameraProvider/internal/0 | hidl 2.6 @2.6::ICameraProvider/legacy/0 ICameraProvider/legacy/0 |
| android.hardware.biometrics.fingerprint | aidl 2 IFingerprint/default | hidl 2.1  IBiometricsFingerprint/default |
| android.hardware.thermal | hidl 1.0,2.0 @1.0::IThermal/default,@2.0::IThermal/default IThermal/default / hidl  @1.0::IThermal/default,@2.0::IThermal/default  override | hidl 1.0,2.0 @1.0::IThermal/default,@2.0::IThermal/default IThermal/default / hidl  @1.0::IThermal/default,@2.0::IThermal/default  override |
| vendor.samsung.hardware.thermal | hidl 1.0  ISehThermal/default | hidl 1.0  ISehThermal/default |
| android.hardware.power | aidl 2 IPower/default | aidl  IPower/default |
| android.hardware.usb | hidl 1.3  IUsb/default | hidl 1.3  IUsb/default |
| android.hardware.bluetooth | hidl 1.1 @1.1::IBluetoothHci/default IBluetoothHci/default | hidl 1.0 @1.0::IBluetoothHci/default IBluetoothHci/default |
| android.hardware.sensors | hidl 2.0  ISensors/default | hidl 2.0  ISensors/default |
| android.hardware.security.keymint | aidl 2 IKeyMintDevice/default,IRemotelyProvisionedComponent/default IKeyMintDevice/default,IRemotelyProvisionedComponent/default override | aidl  IKeyMintDevice/default,IKeyMintDevice/strongbox,IRemotelyProvisionedComponent/default IKeyMintDevice/default,strongbox,IRemotelyProvisionedComponent/default override |
| android.hardware.health | aidl 1 IHealth/default | hidl 2.1 @2.1::IHealth/default IHealth/default / hidl  @2.1::IHealth/default  override |
| android.hardware.wifi | hidl 1.6  IWifi/default | hidl 1.5  IWifi/default |
| android.hardware.nfc | hidl 1.2  INfc/default | hidl 1.2  INfc/default |
| android.hardware.gnss | aidl 2 IGnss/default IGnss/default | hidl 1.1 @1.1::IGnss/default IGnss/default / hidl 2.1 @2.1::IGnss/default IGnss/default |

## DZK6 donor comparison

Both vendors report s5e8535 and VNDK 33. M14 m14x has 79 HAL declarations and M17 a17x has 83, both target level 7. Android CI checkvintf failed on both stock trees and the Core mix. See the comparison below. Keep M14 vendor, ODM and both DLKM images. Unmodified M17 system and product leave a 696,565,760 byte deficit, or 699,400,192 bytes with conservative alignment.

## M14 binary F against DZK6

The extracted M17 level 7 matrix accepts kernel 5.15.197 against minimum 5.15.41 with 267 baseline and 19 applicable conditional configuration rules. This is a configuration check only.

The normalized declaration sets share 90 tuples. Nine appear only on M14 and 14 only on M17, counting override markers. M17 has an empty radio.ims override, which is not proof of a working IMS service. Both declare IOemService dm0, dm1 and pst, with M14 HIDL 1.0 versus M17 AIDL. Inspect the actual client selection before radio testing.

The following 64-bit system clients link to different service libraries according to readelf -dW.

| Function | M14 client and HIDL version | M17 client and AIDL version |
|---|---|---|
| Engineering mode | lib.engmode.samsung.so 1.0 | lib.engmode.samsung.so V1 |
| VaultKeeper | libvkmanager.so 2.0 | libvkmanager.so V1 |
| ICCC | hidl_comm_iccc_client.so 1.0 | aidl_comm_iccc_client.so V3 |
| UCM | libucm_tlc_hidl_api.so 2.0 | libucm_tlc_aidl_api.so V1 |

Retain target security services and require legitimate compatible clients. No entitlement, integrity or runtime compatibility conclusion follows from these declarations.

## Telephony OEM client and security library contracts

M14 liboemservice.so links the HIDL 1.0 interface. The DZK6 vendor library links the AIDL V1 NDK interface. CPLoggingProxy in ModemLogging.apk calls IOemService.getService with dm0 on M14. The M17 client constructs the AIDL descriptor with /dm0, then calls ServiceManager.waitForDeclaredService and Stub.asInterface. Both firmware trees have a V1 Java JAR, so JAR presence alone is insufficient.

The M14 platform-signed diagnostic APK contains the HIDL client. All 91 referenced types and 496 member descriptors resolved using its own DEX and the selected M17 framework, ext, core-oj, core-libart and apache-xml jars. This check does not model class-loader visibility, hidden API rules, resource references, native calls, UID assignment, package downgrade handling or execution. The package requests android.uid.system. Both APKs and both framework-res.apk files passed APK signature verification with the same certificate digest. No APK was re-signed. The versionCode changes from 37 to 35, so installation over previously installed data requires separate review. No logging was started. Calls, IMS and mobile data remain untested.

The static client model selects the original M14 client plus its corresponding generated HIDL library, with other providers from the M17 framework and verified APEX trees. The 32-bit and 64-bit checks found no missing ELF providers or unresolved strong symbols across the VaultKeeper, engineering mode, ICCC and UCM client dependencies. M17 libandroid_servers.so explicitly names AIDL ICCC and UCM clients. Similar exported names do not establish ABI or service compatibility. The model changes no security libraries, signatures or entitlements.

## Android CI 17174557 checkvintf

| System and product | Vendor and boot | Launch API | APEXes | Undeclared instances |
|---|---|---:|---:|---:|
| DZI1 | DZI1 | 33 | 40 | 7 |
| DZK6 | DZK6 | 35 | 53 | 8 |
| DZK6 | DZI1 | 33 | 50 | 13 |

All runs used the corresponding boot image's 5.15.197 configuration,
vendor and ODM together, and system_ext from system. Default SKU is
assumed. Nine mixed findings also occur on one or both stock controls.
The four unique mixed findings are M14 HIDL Engmode 1.0, VaultKeeper 2.0,
ICCC 1.0 and UCM 2.0. The M17 framework device matrix declares AIDL
interfaces in these families. Matching names cannot prove compatible
clients. No matrix entries were edited. All results remain incompatible.

## Native security service dispatch

DZI1 clients on ARM and ARM64 have HIDL getService jump slots for all
four mixed-only VINTF findings. DZK6 clients instead have AIDL fromBinder
relocations and NDK getService (Engmode and VaultKeeper) or checkService
(ICCC and UCM). No direct HIDL fallback appeared in those donor clients.
JNI Engmode has a system library path and dynamic loader imports on both
ABIs. Fifteen donor export names occur as JNI literals and also appear in
the target export set. This cannot prove signatures or runtime behavior.
The loose system/product ELF scan found 17 candidate consumers on DZI1
and 18 on DZK6, including the clients themselves. DZK6 sbauth adds a
VaultKeeper dependency. No security clients or declarations were changed.

## Binary F kernel module linkage

The signed reference kernel release string and all 297 vermagic records
agree on 5.15.197-android13-3-31192385. Vendor boot supplies 296 modules.
The early-init action in vendor/etc/init/init.s5e8535.rc requests
input_booster_lkm from vendor_dlkm. Its two providers exynos_pm_qos
and exynos-ufcc are in the first-stage list at lines 67 and 74.

The offline model processes modules.dep in reverse dependency order,
following Android 17 r1 system/core/libmodprobe/libmodprobe.cpp. It
resolves all 585 direct edges, including 187 with a later provider in
modules.load. The model excludes parallel scheduling and optional effects.
The stock load order remains unchanged.

The checker reads 8,099 exports from the pinned kernel's two PREL32
tables and their adjacent CRC array. All 13,633 kernel version records
and 1,942 inter-module versions matched. All 15,278 strong undefined
imports have version entries. This checks symbol version agreement only.
Module signing, initialization, device probing and runtime timing require
separate evidence.

Six soft references have no named module or matching alias in the stock
ramdisk. They are memory_group_manager, s2mf301-usbpd, pcie-exynos-rc,
s2dos05-regulator, exynos_thermal and exynos-migov. The stock configuration
disables EXYNOS_THERMAL and builds EXYNOS_THERMAL_V2 as a module.
AOSP libmodprobe uses non-strict soft lookups. Samsung behavior remains
unverified. Do not substitute modules based on similar names.

### M146BXXSFDZI1 board selection and charging

Retain the original vendor_boot and DTBO pair. One base covers 0–255.
The three overlay ranges cover 0, 1–2 and 3–32. Each yields 2,469 nodes.
The latter two merged trees match byte for byte. Revision 0 changes FM,
sensor hub, battery ID GPIO and fuel-gauge calibration. Neither INS nor
the M14X_EUR_OPEN compatible string identifies the handset revision.

The stock load list and OF aliases cover TMU v2, MIGOV via the main
profiler, Mali, SEC battery and the SM5714 MFD. This leaves soft-name
resolution and runtime binding open. Both battery nodes have okay status.
Only the SM5714 charger path among the reviewed power nodes has an
unavailable status in its ancestry, on the node itself (disable).

The stock MFD can register children separately. In mfd_sm5714.ko,
AArch64 probe offsets 0x1010–0x1030 in .text pass .data+0x2a0 and count
4 to mfd_add_devices after IRQ setup. ABS64 relocations spaced 0x90
apart resolve to MUIC, fuel gauge, charger and flash LED. Verify with
`readelf -Wr mfd_sm5714.ko` and `aarch64-linux-gnu-objdump -dr mfd_sm5714.ko`.
No proof of successful probe or active charging path yet. Preserve both
driver families and validate supply names and readings on stock hardware.

### Security client selection in the Core framework

The read-only dispatch comparison substitutes only same-name DZI1 client
and binding providers in memory. The original and candidate graphs
both resolve the strong imports for the 32-bit and 64-bit VaultKeeper
JNI libraries and the 64-bit scs and sbauth binaries. This does not
verify message semantics, linker namespaces, SELinux, or live services.
The two Engmode lookups use dynamic loading. The six ICCC and UCM
consumer paths request different names. Do not alias the libraries.
All four transport changes remain open and the images are unchanged.

### Stock SELinux service lookup evidence

The DZI1 and DZK6 ODM policies each have unconditional find rules for
system_server on all four reviewed HIDL and AIDL interfaces. For
VaultKeeper, scs has both lookups. The sbauth domain has the AIDL
lookup, with no unconditional HIDL lookup found in either policy.
DZK6 init starts /system/bin/sbauth and the stock CIL transitions
init via sbauth_exec to sbauth. The same-name library trial therefore
remains blocked despite symbol resolution. No allow rules were added.
These are stock policy queries. They do not prove effective mixed
policy behavior, registration or successful Binder transactions.

### Battery authentication and VaultKeeper

The shared stock vaultkeeperd has property setter operands matching
both DZK6 sbauth start directives. The oneshot service references
/dev/AuthOn. DZI1 lacks this service. Both vendor policies label that
path. Only DZK6 contains AuthOn strings in sec-auth-ds28e30.ko and
sec-auth-sle956681.ko. No matches in DZI1 boot, 296 ramdisk modules
or input booster. This cannot establish physical chip or node presence.

DZI1 starts the HIDL executable at late-fs. DZK6 retains the declaration
without its executable and supplies an early_hal AIDL service. Core
pairs DZK6 clients with DZI1 HIDL. Runtime registration, access and
charging safety remain unverified. Keep target drivers and authentication.

DZK6 lists both drivers in modules.load and declares both compatible
nodes as okay in the 0–32 overlay. DZI1 lists neither driver and has
neither compatible node in revisions 0, 1–2 or 3–32. Block direct
migration of this interface. A load list cannot prove driver binding.

DZI1 BattInfoManager and DZK6 BatteryService constructors probe the
same QR paths in order. sec_auth_2nd selects type 3/count 2, sec_auth
1/1, sbp-fg-2 4/2 and sbp-fg 2/1. When absent, DZI1 offsets 74–76
and DZK6 offsets 763–767 assign 0/1. Preserve that stock fallback.
The four additional high/low full-status paths in DZK6 services.jar
are strings only. Their runtime use remains unverified. The separate
sbauth reference to vk_key_status matches DZK6 sec-battery.ko only
among the two ramdisk inventories.

### Full battery usage counters

DZK6 Build.VERSION reads ro.product.first_api_level, independent of
the running Android version. BattFeatures requires full cycle support
plus either a matching m1q–m3q or m1s–m3s prefix or launch API 37+.
Neither m14x/33 nor a17x/35 qualifies. Under these stock properties
BattInfoManager.init branches from 2153 to 2371, skipping both added
temperature counters. Preserve launch properties and the stock logic.

For m14x, the ordinary counter depends on BFSU in support_functions.
The DZI1 module contains that string. Its live response remains unknown.
When enabled for type zero, the DZK6 branch at 2072 adds only the
ordinary EFS path shared with DZI1. initializeIfNotExist checks existence
before attempting to write 1. Successful access under mixed policy
remains unverified. The host checks never mount or write device EFS.

### Battery counter SELinux access

DZI1, DZK6 and the temporary mixed trial agree on sysfs_battery for
the support_functions class path and the Samsung battery device
genfs prefix. Both FactoryApp mount spellings resolve to app_efs_file.
Unconditional system_server rules cover battery file open/read/getattr,
counter file open/read/getattr/write/create/setattr and parent directory
search/write/add_name. No new grant indicated. Actual symlink resolution,
parent traversal, DAC, live labels and successful writes remain unverified.

### DZK6 heatmap service

The system_ext API 33 mapping already declares telephony_prop_33_0
at line 327. Only heatmap_default_33_0 and heatmap_default_exec_33_0
need declarations. The trial retains the platform sysfs_usb label
at /bus/usb/devices and leaves all access and assertion rules intact.

DZK6 init.sec-heatmap.rc declares a core and charger service absent
on DZI1. It references sec_auth battery nodes and EFS FactoryApp files.
The temporary mixed policy lacks all 13 checked unconditional permissions
for heatmap_default across sysfs_battery and app_efs_file. The equivalent
DZK6 probe lacks none. The system_server result does not cover this
separate domain. Do not assume the service can run or import broad
donor EFS access. No service or battery protection was disabled.

### Heatmap device selection and fallback

DZK6 reads ro.product.device. For literal inputs m14x and a17x the
comparison at 0xcd28–0xcedc takes 0xd0c8 and clears the byte at
0x1928a. With that byte clear, 0xe060 skips the fuel-gauge batch
path. Twelve algorithm library names absent from system/lib64 are
conditional references. Do not infer mandatory dependencies or
copy model-specific libraries based on these strings.

The alternate path calls the reader at 0x123b4. An open failure
returns -1 at 0x1258c. Branches at 0xe498 and 0xe4d0 skip updating
level and temperature respectively. Logging at 0xe544 can therefore
use stale fields. This does not establish any effect on throttling.
No heatmap literal appeared in 103 DEX entries in system and system_ext
framework JARs. Native, application and indirect clients remain open.

Both stock ramdisks contain batt_battery_id in sec-battery.ko.
Only DZK6 contains batt_heatmap in its two authentication modules.
Neither ramdisk yielded exact hmap_logging_control, hmap_logging_data
or ect_output names. Runtime sysfs availability is unknown.
