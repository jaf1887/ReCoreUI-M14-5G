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
