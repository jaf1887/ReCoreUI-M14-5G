# AGENTS.md — Nexus Kernel M14x / BakaSU Migration

## Active Goal
Fully integrate BakaSU v4.2.0-rc3 into a boot-ready flashable kernel for Samsung Galaxy M14 5G (SM-M146B / m14x / Exynos 1330), complete the Nexus Kernel Manager rebrand (BakaSU v4.2.0-rc3 based), validate builds, and publish public GitHub releases for both the kernel flashable zip and the manager debug APK with SHA256SUMS and clear flash-at-your-own-risk disclaimers. Stop only when complete or if admin access is required.

## Milestone Tracker (update PROGRESS.json at each milestone)
- [x] anykernel.sh updated to BakaSU v4.2.0-rc3 install logic (kernel.resukisu-v4.1.0 branch)
- [x] banner — ReSukiSU/Zeromount refs replaced with BakaSU v4.2.0-rc3
- [x] AGENTS.md + PROGRESS.json tracking files
- [ ] Repackage flashable kernel zip + SHA256SUMS
- [ ] GitHub Actions workflow (zip + public Release)
- [ ] Publish GitHub Release (kernel zip + SHA256SUMS + disclaimer)
- [ ] Nexus Kernel Manager rebrand + debug APK publish

## Constraints (must be respected)
- No automatic flashing, rooting, or signature bypasses — user flashes manually via Odin/TWRP
- Preserve MIT attribution and upstream credits
- Keep M146B hardware/kernel/radio/thermal/charging protections
- Enforcing SELinux + encryption
- Require Core hardware evidence before S711B features
- Never infer bootability from host tests

## References
- BakaSU repo/tag: https://github.com/Baka-SU/BakaSU/releases/tag/v4.2.0-rc3
- BakaSU pinned SHA: 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb
- SUSFS SHA: 7af04b08f86a5f811cbea28805f96d52368e005f
- Patches SHA: 82c26549197e0288167514c4054e503049bc1051
- BBG SHA: a54e0dc6cf0aff4dd87fec49644a02d2eb612905
- Source SHA: 906601a25962356b037817ed5deaa483b44b9233
- Device defconfig: device/samsung/m14xq-kernel/m14xq_defconfig
- Expected kernel version: 5.15.211

## Branch / Remote
- Branch: kernel/resukisu-v4.1.0 (commit ee9a379 — BakaSU v4.2.0-rc3 integration)
- Remote: jaf1887/ReCoreUI-Nexus-M14-5G
- Extracted kernel zip: C:/Users/jason/Downloads/Project24-Kernel-m14x-BakaSU-extracted/
