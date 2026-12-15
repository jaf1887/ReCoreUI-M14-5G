# Pending measurements
Use matched signal, SIM, brightness, ambient temperature and charge window. Compare overnight drain per hour, deep sleep fraction, wake locks and identical foreground workloads across three runs per build. Preserve stock charge and thermal limits. No battery results yet.

### DZI1 and DZK6 vendor health service

Run `python3 scripts/port9/power_supply.py ~/recore9` after stock extraction.
The two vendor trees share the exact health executable, init service,
AIDL IHealth v1 manifest, Samsung health V1 NDK library and Samsung
thermal 1.0 interface library. Keep the M14 copies. This comparison
does not resolve the separate Samsung framework health app issue.

The stock sec-battery module contains exact cisd_wire_count and lrp
strings. The HAL also names wc_param_info, absent as a literal from
the module. Both stock HALs share this reference. Check runtime file
presence and error handling before attributing any fault to the port.
No sysfs writes or changes to battery policy were made.

### Wireless parameter registration on both stock builds

The power_supply.py command also needs the BatteryTrace JDK and dexlib2
dependencies. It validates services.jar and reads DEX 039 and 041.
BattUtils.readNode(String,boolean) initializes v1 to the empty string.
FileReader construction at DZI1 PC 18 and DZK6 PC 23 is covered by
IOException handlers at 62 and 67. These reach return v1 at 86 and 94.
BatteryService.registerContentObserver branches on isEmpty at 652 and
697 to returns at 692 and 744, skipping sehWriteEnableToParam at 680
and 732 respectively. PCs are method-relative DEX code units.

Thus a missing file raising FileNotFoundException has an expected
fallback on this registration path. Do not synthesize a sysfs node.
This finding does not cover every caller or the separate thermal APK.
The shared native HAL has a conditional path that can attempt a parameter
partition write after a failed attribute open. Static objdump review only.
Never invoke a write to test this behavior. Keep the M14 vendor service.
