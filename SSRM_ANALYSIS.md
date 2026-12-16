# SSRM triage
Upstream objectives/m14x/m14x.sh selects siop_m14x_s5e8535. Verify the actual stock policy and all thermal zones before reuse. The A14x ssrm_fix.sh inserts rcClean after sysfs reads in ProcessRestrictionManager. The substitution can repeat on rerun. Do not apply it to M17 without reproducing the empty freezer task input and inspecting the method and caller.
Compare stock and Core service PIDs, stack traces, thermal HAL zone units, CPU/GPU limits, charging current and battery temperature under matching conditions. Separate parser errors from missing nodes or SELinux denials. Stop on abnormal heating, charging or sensor failure. No fixes validated.

## Stock M146BXXSFDZI1 evidence

The selector in system/system/etc/floating_feature.xml resolves to res/raw/siop_m14x_s5e8535.xml inside SamsungDeviceHealthManagerService.apk. The same package also contains an A14x resource. The target policy uses SKIN for AP, CHG, CHG+DISPLAY, CP, DISPLAY and WIFI. CAM uses LRP. These are policy names, not confirmed physical sensor mappings.

The vendor thermal manifest declares android.hardware.thermal HIDL 1.0 and 2.0 plus Samsung ISehThermal 1.0. The init service sec-thermal-1-0 runs as system. power-samsung.xml declares AIDL IPower version 2. Preserve these contracts and validate against the M17 framework matrix.

Stock ssrm.jar classes.dex contains /dev/freezer/abnormal/tasks, battery temperature and SIOP paths, thermistor alternatives and CPU policy paths. String presence does not establish the failing call or the existence of these nodes at runtime. libcfms.ssrm.samsung.so needs libhyperintf.so and libprocessgroup.so among other libraries. Check symbols and linker namespaces before changing userspace.

Run python3 scripts/port9/thermal.py ~/recore9/m14-tree --baseline scripts/port9/m14-f-thermal.json on the extracted target and repeat against staged Core. This checks specific file hashes and policy selection only. Runtime safety remains untested.

## Secondary reference exclusion
The S711BXXSIGZH9 selector is siop_r11s_exynos2200. Its Device Health Manager APK includes assets/siop_default and assets/siop_model. No resource called res/raw/siop_m14x_s5e8535.xml appeared in the APK directory. Asset contents have not been resolved. Changing the selector alone cannot demonstrate that this service loads the M14 policy. Exclude this donor service from the port.

The stock vendor compatibility matrix requires vendor-ndk 33. The thermal service graph selects libbase, libc++, libcamera_metadata, libcutils, libhardware, libhidlbase and libutils from the VNDK 33 APEX. The power service selects libbase, libc++, libcutils and libutils there. The system device health SSRM library imports libnativehelper from ART in both ARM ABIs. Retain these as comparison points for the M17 scan. Library name matches alone do not justify transplanting an older APEX.

## DZK6 donor comparison

M17 selects siop_a17x_s5e8535. The corrected SamsungDeviceHealthManagerService APK passes ZIP CRC at 13,250,777 bytes and contains binary assets/siop_default and assets/siop_model. No named stock M14 XML was found in that APK. Changing the selector alone cannot establish M14 thresholds. Require policy and sensor evidence before any device test.

## Expanded policy and power checks

The four M14 power, thermal, health and USB services and four SSRM roots reach 75 stock and 73 Core native graph nodes. None includes the literal /sys/bus/usb/devices. The USB HAL references typec, moisture detection and usb_notify paths. The thermal HAL references battery usb_temp and siop_level. The two DZK6 libdevicehealth SSRM variants retain a formatted CPU frequency path and GPU clock and utilization paths. Fixed cpu4 and cpu7 frequency strings only appeared in the target variants.

Check resolved symlinks, dynamic paths, HAL denials, temperature telemetry and charging behavior on hardware. The temporary USB policy changes potential writers including charging, power and thermal domains. Literal strings cannot certify safety.

## DZK6 asset and API comparison

This supersedes the earlier opaque asset finding. The signed DZK6 health APK reads its floating feature into n5/i0.c. The settings/k loader detects ssrm_default and selects siop_default and siop_model from assets. Its stream reader uses the selector for both documents. The ordinary path submits default then model to SiopExpression. A separate fallback reads ssrm_default. Changing the selector alone cannot substitute M14 XML. The host analysis decodes the stock documents in memory without modifying any signed file.

The fallback document is identical across devices. The default documents have matching component and model settings sections but differ in scenarios and overheat settings. The M14 model contains seven components and 22 scenarios. The M17 model has five component entries including separate CP entries for two regions and ten scenarios. Skin and LTB sensor choices change from LRP2 and LIGHT to SKIN and PALM. The M14 CHG and CHG+DISPLAY components match the M17 default components by normalized XML. No M14 model component matches the M17 model exactly. These are document comparisons. Neither actual sensor calibration nor dynamic precedence or charging safety is established.

In a parent-first DEX model, both stock app and framework pairs have zero unresolved references. Pairing the binary F health APK with DZK6 introduces 21 unresolved descriptors, including IBatteryStats and a camera frame-rate interface. The M14 app invokes the five-integer setTemperatureNCurrent method. The M17 app invokes a six-integer variant. Defaulting an extra measurement or suppressing missing callbacks would be unsafe. Keep both substitutions blocked pending compatible service and policy evidence. No hardware behavior is inferred.

## DZI1 and DZK6 service boundary

Both stock pairs match their own ssrm.jar native declarations in ARM and
ARM64. LoadDetectMonitor changes from nativeStartLoadMonitor()V to
nativeProcessLoadMonitor()V. Keep jar and JNI implementations together.
All nine CustomFrequencyManagerService bindings agree. Both libcfms.ssrm.samsung.so
builds depend on libhyperintf.so and in turn vendor.samsung.hardware.hyper-V2-cpp.so.
System C++ and vendor NDK libraries contain the same AIDL hash literal
a441ea0d6fcf9a8d771c17914859ac86346259a5. This cannot establish runtime
registration, supported resource IDs or frequency limits.

The setTemperatureNCurrent proxy writes five integers on DZI1 and six on
DZK6. Both services call the permission helper. History changes four byte
temperatures to shorts and adds iSysAvg after iNow. DZK6 health app code
in j5/y, j5/q and u3/e links the additional input to a conditional power_avg
reader. Both APKs reference /sys/class/power_supply/battery/power_avg.
A fallback or a shell read cannot establish valid units or app access.
Check asynchronous field forwarding and physical behavior before relying
on these readings. No thermal or charging policy changed.

DZK6 BatteryStatsService posts ExternalSyntheticLambda14. The IPUT source
registers correspond to parameter slots 1, 2, 3, 5 and 6. The worker reads
those five integer fields and calls setTemperatureNCurrentLocked(IIIIIJJ)V.
The fourth input is absent from this capture despite six history fields.
This static observation does not establish how the eventual sub-battery
value is populated or whether the M14 needs it. No replacement value assumed.
The extended --check-ssrm audit passed and all 66 host tests still passed.

## Binary F vendor calibration

The stock thermal service references /vendor/etc/mercury.json. Its front
and rear grids each contain 364 cells (13 by 28), eight heat-source regions
and seven inputs (BAT, CF, CHG, DNSPK, VAP, VPA, VWIFI). DZK6 has two
calibrations including mercury_hv.json. Each has 351 cells per side,
four regions and five inputs (AP, BAT, CHG, LRPTHM, WIFI). Preserve the
M14 file alongside the matching service. The stock baseline now compares
its exact digest and inventory. Grid checks validate structure only.

The signed health APK Temperature enum constructs LRP2 at ordinal 26
on DZI1 and 27 on DZK6. Both sensor managers (Q/o and a1/m respectively)
have an LRP2 map insertion after a two-input selection in method P.
Do not transfer enum ordinals. The presence of the label cannot prove
HAL input availability or effective model selection.

Across all DEX units of each services.jar, the only direct write to
BatteryStatsImpl.mSub_batt_temp (DZI1) or mTempSubBattery (DZK6) is in
the constructor. Both fields are read by setTemperatureNCurrentLocked.
This reduces evidence for a new DZK6 regression in that history slot.
Reflection, native writes and actual hardware readings remain untested.

### LRP2 input mapping on DZI1 and DZK6

Both health managers use SehTemperature.name for the initial K map and
the O change callback. The numeric type read in O feeds a diagnostic
string. Readings pass through Math.round(value * 10), with additional
processing in H on updates. K skips -999. The update path distinguishes
existing and new entries. Do not use the Java enum ordinal as a HAL ID.

D reads the static A array, built by Enum.name() from four members. These
resolve to AP2, CHG2, MEM2 and WIFI2 on both builds. Front and rear lookups
use _F and _R. P selects between candidates and the manager conditionally
publishes LRP2. The application can compute this name without receiving
an explicit LRP2 reading. This does not select LRP2 as the DZK6 skin policy.

The AArch64 vendor service initializes five short string prefixes at
0x1efa4 (M14) and 0x1ea24 (M17). The reviewed 192 bytes match. Follow
the 24-byte stride loop in aarch64-linux-gnu-objdump -d output. The
one-byte string appends reference F at 0x7531 and R at 0x74a4. The
extra DC2 prefix is outside the four-member aggregation. The checker
pins these manual interpretations to the two exact service hashes.
All four regions occur on both sides of all three Mercury maps.

This resolves the static name question only. No callback delivery,
temperature accuracy, throttling or signed policy compatibility is proven.

### DZI1 application startup against DZK6

The 21 missing descriptors map to 62 distinct combinations of descriptor,
caller and operation. Five descriptors have possible exact call paths from
MainApplication.onCreate. Branches and early returns can prevent execution.

* The battery callback stub and its constructor account for two descriptors.
  MainApplication.c can initialize p/b via d. Its constructor calls e,
  which constructs K/f and its K/e callback before the registration
  duplicate check. K/e extends the missing IBatteryStatsCallback$Stub.
  Separately, p/b.j dispatches q/q.i for a new key. K/f.i calls the missing
  registerBatteryStatsCallback. DZK6 uses IBatteryStatsNetworkCallback
  with a void registration result and a separate asynchronous usage request.
* n1/g construction invokes the unavailable no-argument SemAppRestrictionManager
  constructor. DZK6 health code passes Context.
* O1/r0.p and R1/w.c can reach invokeOemRilRequestRawForSubscriber within
  loops. Neither invocation is unconditional. DZK6 calls the phone-based
  variant. Subscriber identifiers cannot be assumed to be phone indices.
* O1/e0 construction references the absent smart FPS interface in a field
  assignment. This alone does not establish camera policy execution.

A null path in stock_callers means unknown. No general virtual dispatch,
handler scheduling, callback invocation, reflection or control-flow proof
is included. Retaining DZI1 would require more than a temperature API
adapter. Do not suppress callbacks or redirect modem calls by name.

### INS component and scenario comparison

This static model assumes Indian sales and country settings. The active
phone CSC remains unconfirmed. The pinned XML has regional alternatives
for XSG and KSA. The review excludes them from the Indian selection.
DZI1 settings/M and DZK6 settings/k set the skin selector on the last
document. SiopExpression.j0 and m0 respectively revisit existing entries.
DZI1 J0 and DZK6 N merge limiter maps for matching component sensors and
replace the component otherwise. The scenario merge also updates priority
and version. The model rejects unreviewed nested, deletion or regional
limiter syntax. It does not execute the Android services or evaluate
dynamic scenario conditions.

| Compared to DZI1 ordinary declarations | Identical | Changed | Missing | Added |
|---|---:|---:|---:|---:|
| DZK6 component limiters | 0 | 22 | 0 | 2 |
| DZK6 scenario limiters | 2 | 35 | 0 | 3 |
| DZK6 complex overheat rules, literal formulas | 0 | 5 | 1 | 0 |
| DZK6 fallback component limiters | 0 | 9 | 13 | 1 |

All 22 shared component keys differ in their component temperature source.
DZI1 camera uses LRP and the remaining components resolve SKIN to LRP2.
DZK6 uses SKIN. GPUFreqMax also differs in min and Brightness in temp
and value. The two additional CP keys are LteCCDrop and NrCCDrop.
Charging, charging with display, and ScreenOff charging retain matching
limiter attributes but the associated sensors differ. DZK6 also declares
SpkHeatControl charging. Neither identical attributes nor matching keys
prove safe behavior.

The LCD, LTB, GDM, GDMLTB and SS overheat threshold strings differ.
SS also changes its literal formula from AP*BAT*PA to AP*SKIN*PA.
DEX is absent from the donor complex rules. This says nothing about
DeX availability. The two fallback documents agree on ten component
keys but do not cover normal stock controls. Keep both health candidates
blocked. No limits or signed assets were modified.

### DZK6 policy source review

MainApplication calls settings/k.n. The alternate model Document method
k.e returns null. k.f reads through k.j, which opens AssetManager streams
on both branches. The fallback k.h also calls k.f. The separate direct
file XML parser caller in n5/w0 reads platform.xml for data usage UIDs.
No supported external M14 model policy path was established.

The health audit checks all 397 DZI1 and 413 DZK6 loose APK ZIP inventories
for siop_ and ssrm_default entries. Only each health APK matched. It
decodes the binary manifest of each APK under overlay directories in
isolation so legacy aapt does not parse unrelated resource tables.
None of the 45 target or 57 donor overlays targets com.sec.android.sdhms.
These checks do not cover runtime downloads or prove that a resource
overlay can replace assets. Keep the original signed packages unchanged.

### DZI1 startup handlers against DZK6

The health check records method-relative smali lines and handlers for
six candidate paths covering five missing descriptors. K/f allocates K/e
before callback registration. The synthetic constructor delegates to
the private constructor whose superclass is the missing
IBatteryStatsCallback$Stub. Neither descriptor has a handler on the
nine-method path. Registration returns boolean on DZI1. DZK6 uses a
network callback with void registration and a separate usage callback
for requestSemBatteryUsageStats. A name substitution cannot implement
both contracts.

Manual review of the pinned APK found that both RIL catch-all blocks
close streams then rethrow (O1/r0 goto_137 and R1/w goto_d4).
The restriction manager path releases monitors and rethrows in n1/E
and n1/F. Exception handlers on the FPS and RIL routes cannot catch
LinkageError. Field references alone do not prove eager resolution.
The report follows one shortest descriptor path per site. It does
not establish branch execution or a device crash.

Keep both candidates blocked. The signed DZK6 app resolves the checked
framework descriptors but still needs a supported target thermal policy.

### DZK6 policy selector and subscription path

The application reads SEC_FLOATING_FEATURE_SYSTEM_CONFIG_SIOP_POLICY_FILENAME.
At initial assignment it maps the literal ssrm_default to siop_a17x_s5e8535.
Later conditional assignments exist. This is a static branch review and
does not establish the effective runtime value. The bundled ssrm_default
asset selects the packaged asset path. In memory all three DZK6 assets
parse under the stock donor selector. None parse under siop_m14x_s5e8535.
Changing the floating feature alone cannot supply M14 policy data.

The DZK6 dispatcher can skip registration via A1. Otherwise it tests
whether Android IThermal/default is declared through ServiceManager.
The reviewed vendor manifests on both builds declare HIDL IThermal
1.0 and 2.0 plus ISehThermal 1.0. The HIDL branch registers a Samsung
thermal callback. This inventory covers vendor declarations only.
The event consumer queries samples by enum name. A missing map key
returns a shared sample with four fields initialized to -999. Neither
SKIN presence nor a valid calibrated reading follows from HAL registration.
Retain target thermal control. Require valid readings and a reviewed
target-compatible signed policy before a Core trial.

### Type 3 threshold evidence and invalid readings

In both hash-pinned thermal services the AArch64 initializer at 0x18978
sets type 3 and the SKIN label, then loads 14 floats. The hot array
begins at structure offset 24. The code at 0x11ed0 compares an indexed
entry with a sample. The name assignment at 0x12334 uses the current
type 3 entry's name. The initial label alone cannot prove that a Samsung
callback delivers a key literally named SKIN.

| Service | Hot array | Cold array |
| --- | --- | --- |
| M14 DZI1 | 36 38 40 42 46 55 85 | 34 36 38 40 44 50 60 |
| M17 DZK6 | 38 40 42 45 47 55 85 | 36 38 40 43 45 50 60 |

These are initialization values. No live trip points were measured or
changed. Preserve the M14 thermal HAL and calibration.

DZK6 Temperature.c includes SKIN in its first event array. On a missing
map key, the default sample supplies -999 to raw, pst and skin through
Temperature.m and l. The j5/u event reporter reads raw and passes it
as the second integer to j5/y.l. That method maps -999 and -888 to
32768 for the third integer sent to IBatteryStats.setTemperatureNCurrent.
This is a reporting path. Throttling and charging decisions need separate
evidence. Do not interpret these sentinel values as temperatures.

### Early control and multistage CPU/GPU limiters

The pinned DZK6 callback k5/z0 reads SKIN through a1/t.p and takes
the processed sample. k5/a1.a returns on -888 or -999 before the
HighModeDefault or early thermal scenario calls. This does not clear a
previous state. Actual scenario registration remains unverified.

SiopExpression.d0 gives value attributes priority over multistage.
For multistage entries e0 reads tempType, defaulting to SKIN when
absent. k0 replaces SKIN with the model setting loaded by m0.
With the DZK6 parser applied separately to each model document, each
has one multistage CPUFreqMax and one multistage GPUFreqMax entry.
They select LRP2 for DZI1 and SKIN for DZK6. The respective value-rule
counts are 9 CPU and 7 GPU versus 5 CPU and 5 GPU. This comparison
does not assume the DZI1 policy can be loaded by the signed DZK6 APK.

The enabled j5/d4.n path reads Temperature.p (processed value plus
shift) and passes a potentially adjusted input to n5/r0.b. The
early-control sentinel return cannot establish safe behavior for this
separate controller. No limits, sensor mappings or shifts were changed.

### DZK6 multistage error history

In n5/r0.b(D)D the first direct use of the incoming double is the
subtraction from the controller target. A timing branch can return
before sampling. The update path prepends the difference to a history
of at most three values. No comparison against an invalid temperature
precedes that subtraction. This leaves a risk if an upstream producer
provides an invalid processed sample. It does not prove a bad sample
reaches an active controller or establish a physical throttling failure.

The stock probe distinguishes current Android HAL type 3 readings from
cached ones. Android type 3 readings alone cannot establish delivery to
Samsung ISehThermal callbacks, which use a separate interface.
