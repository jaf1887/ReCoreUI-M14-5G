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
