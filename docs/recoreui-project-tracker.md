# ReCoreUI project tracker

Updated 7 December 2026. See the [feasibility and implementation plan](phase-1-feasibility.md) for the donor decision and source evidence.

## Milestones

| Phase | Status | Evidence or next milestone |
| --- | --- | --- |
| 1. Environment and repository audit | Complete | Pinned Revamp source, WSL toolchain, synthetic image and script checks, public release metadata and feasibility plan. |
| 2. Firmware compatibility | Catalogue and release metadata inspected | Verify actual target model, CSC and rollback revision. Pin and hash exact stock and both donor archives. Compare extracted partition layouts, interfaces and security baseline. |
| 3. Experimental port | Pending | Create a development branch from the pinned reference and make a minimal candidate after offline compatibility and provenance checks. |
| 4. Hardware compatibility | Pending | Verify recovery readiness and obtain explicit approval before any physical flash. Run the test matrix on M14 hardware. |
| 5. Flagship features | Pending | Verify one feature at a time and update each classification using M14 test results. |
| 6. Optimisation | Pending | Compare Revamp and candidate on the same device using the protocol below. |
| 7. Validation | Pending | Reproduce the comparisons, pass essential hardware and security gates, and record regressions and limits. |
| 8. Release preparation | Pending | Verify reproducibility, installer assertions, hashes, licensing, recovery rehearsal and release documentation. |

## Environment and test log

- Windows 11 Pro, Core i7-1065G7 (4 cores, 8 threads), 31.8 GiB RAM. Initial host free space was 214.0 GiB on C: and 541.7 GiB on D:. Ubuntu 26.04.1 LTS runs under WSL2 with 8 vCPUs, 15 GiB usable RAM and 4 GiB swap. Ubuntu displayed 935 GiB virtual filesystem free, while the VHDX is on C:. Track C: free space when staging firmware, unpacked images, duplicate workspaces and temporary outputs.
- Existing Windows Git, Git LFS, Python, JDK and Platform Tools were detected. Windows `adb` and `fastboot` are version 37.0.1. Use Windows ADB for USB access and Ubuntu's ext4 filesystem for build inputs and outputs. Revamp CI runs Ubuntu 24.04. Match that version in an isolated environment if the Ubuntu 26.04 toolchain differs in a way that affects builds.
- Ubuntu installation verified for Git LFS 3.7.1, Java 17.0.21.1, image tools and SELinux tooling (`checkpolicy`, `secilc`, `seinfo`, `sesearch`). Verified existing Python, Git, ADB, 7-Zip, LZ4 and EXT4 tooling. Apktool 2.12.1 runs under Java 17. Revamp checks the legacy Ubuntu package name `p7zip-full`. An APT simulation resolved it to the existing `7zip` package. Exact-build preflight and source-matched `checkvintf` remain pending.
- Ubuntu starts shell commands with existing fstab warnings from Android block-device entries and can report a root systemd user-session warning. The entries and default WSL user were left as found. Audit commands run from the shell.
- The Windows reference is the sibling `ReCoreUI-Revamp-reference` clone with a Git-only checkout. The Ubuntu path is `/opt/recoreui-revamp-phase1`. The original nested `recoreui` checkout and local modifications were preserved.
- 7 December, source and public artefact metadata checked. The upstream M14 CI build passed. ZIP directory and updater contents inspected via byte ranges. No complete archive SHA-256 or installer signature was independently verified.
- 7 December, Samloader 2.0.0 returned current firmware tuples for both `SM-S711B / INS` and `SM-M146B / INS`. Firmware archives and target-specific recovery validation remain pending.
- 7 December, synthetic AP-style archive listing and LZ4 round-trip passed. An EXT4 image passed read-only fsck and loop mounting, Android sparse conversion round-tripped byte-for-byte, EROFS creation and fsck passed, and Revamp's `lpmake`, `lpdump` and `lpunpack` rebuilt and recovered an identical synthetic partition. Bash syntax checks passed for the entry point, build scripts and M14 and common patch layers. These tests cover local tooling. Device images and a full ROM build remain pending.
- 7 December, Windows `adb devices` returned no devices. Physical model, CSC, rollback revision, carrier support, test results and the stock restoration path are unverified. There have been no device writes.

## Physical-device test matrix

Run each row on the M14 current build and pinned Revamp when authorised and available, then on the candidate. Record the target SKU, full firmware IDs, version, conditions, date, run count and supporting log or measurement. Every row is **pending**.

| Area | Test and evidence |
| --- | --- |
| Boot and reboot | Ten cold boots and ten normal reboots including first setup and encrypted unlock. Record boot times, boot reason and any loops or forced reboots. |
| SIM and messaging | Test each populated slot, dual-SIM switching, SMS and normal calls. Verify carrier provisioning and modem stability. |
| Mobile data and 5G | Test LTE and 5G on a compatible plan in covered areas, handover, airplane-mode recovery and idle reconnect. |
| VoLTE and VoWiFi | Use a provisioned carrier, confirm IMS registration and bidirectional audio, and test handover. Validate emergency calling only through a carrier-approved test procedure. |
| Wi-Fi | Connect, roam, run transfers and reconnect after sleep across bands supported by the device. |
| Bluetooth | Pair and reconnect audio/data devices. Test media independently from incoming/outgoing HFP calls, microphone, route switch and reconnect. |
| GPS | Measure cold/warm fixes and track accuracy outside, with and without network assistance. |
| Front and rear cameras | Test each exposed sensor, preview, focus, flash, capture, in-app camera, switching and suspend/resume. |
| Video recording | Test Camera video-mode entry, supported resolutions, recording/playback, A/V sync, stabilisation and thermal behaviour. |
| Fingerprint | Enrol, unlock, use a biometric prompt and test gestures where exposed. Verify lockout and reboot credential requirements. |
| Touch and display | Multitouch, edge gestures, low-brightness black-screen regression, ambient brightness, wake/sleep and 60/90 Hz settings and effective refresh rate. |
| NFC | Verify SKU support and test tag read and emulation where available. Record Wallet separately. |
| Audio | Check receiver, speaker, microphones, call audio, recording, wired routing if exposed and USB audio. |
| USB | Test authorised ADB, MTP/file transfer, charging, disconnect and supported OTG accessories. |
| Charging and battery | Test negotiation, temperature, battery percentage and estimates, full charge, charge interruption, overnight idle drain and suspend recovery. |
| Sensors | Exercise proximity, light, accelerometer, rotation and each sensor advertised by the actual SKU. |
| Encryption and Keystore | Verify file-based encryption, direct boot, credential-encrypted file protection before first unlock, biometric key use and stock-equivalent key security. |
| Apps, banks and UPI | Cover install/update, camera/maps/media/notifications, user-approved banking and UPI where available, and the reported Play Integrity and Knox status. Record genuine outcomes without changing integrity checks. |
| SELinux and access controls | Verify enforcing after each boot, examine denial logs, confirm ADB authorisation, normal signature enforcement and secure windows. Review AVB/rollback behaviour and identify root components. |
| Recovery | Verify Download Mode and complete a planned stock restore on the authorised device, including boot, data state and reconnect verification. |

## Performance comparison

Use the same phone, apps and data, display brightness and refresh rates, network, battery charge range and ambient temperature. Let setup, indexing and app compilation settle. Alternate runs where practical and retain raw traces. Record the median and range for at least three repetitions of interactive tests. Repeat overnight idle on each build.

- Use Perfetto FrameTimeline and application launch timing for home/recents, shade, camera and common app starts. Report median and 95th-percentile frame times, missed deadlines and cold/warm launch times.
- Record idle PSS and memory pressure, retained app count and low-memory kills during the same multitasking sequence. Review background work and debloat one package at a time with dependency checks.
- Record overnight battery drain and suspend residency, mixed-use drain, peak battery and SoC temperatures and performance under sustained load. Track wake locks and thermal throttling. Preserve target power, charging and thermal profiles.
- Compare with pinned Revamp and record stock measurements where available. Define tolerances from baseline variability before evaluating candidates. Disable optional features that exceed the agreed memory, frame timing, battery or thermal tolerance.

## Open acceptance criteria

- [ ] Read-only verification of exact SM-M146B unit, CSC, bootloader binary revision and baseline build.
- [ ] Compatible stock recovery package verified and restoration rehearsed.
- [ ] Target partition layout, VINTF, graphics, kernel and SELinux confirmed offline.
- [ ] Reliable boot and essential hardware verified on the physical Galaxy M14 5G.
- [ ] Security review and device tests show no critical regression.
- [ ] Flagship features show measurable benefits with documented hardware and service limits.
- [ ] Performance, thermal behaviour and battery life compared against Revamp.
- [ ] Installation, backup, checksums, known issues, licences and recovery documentation verified.
- [ ] Clean-build reproducibility, versioned source changes and full input/output provenance recorded.
