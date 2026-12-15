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
