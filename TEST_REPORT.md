# Development evidence
Ubuntu 22.04 WSL2, Python 3.10.6. Six unittest cases passed with bash build.sh --check-port9. Synthetic archive checks include digest mismatch, unsafe paths, absent containers, wrong model and repeat output. Property rejection and profile separation passed. Synthetic EROFS and EXT4 round trips through sparse and LZ4 passed with byte comparison. Unknown images and insufficient capacity rejected. bash -n build.sh passed. Default entry returned 2.

No physical testing. Pending first boot, setup, reboot cycles, display and touch, fingerprint, camera and recording, audio, calls, mobile data, Wi-Fi, Bluetooth, OTG, charging, sleep, thermal readings, SSRM, Samsung apps, AI and long-duration stability.

## Binary F intake
All ten host cases passed after adding metadata corruption, range, overlap, group overflow, extent reconstruction and Odin trailer tests. On the local M146BXXSFDZI1 ZIP, all five Odin trailers and ZIP CRCs passed. SHA-256 was computed locally and verified on a second read. No independent publisher digest was available. Neither physical boot nor AVB trust has been established.

## Extracted reference
All 13 cases passed after adding SIOP mapping, duplicate entry and missing charging component tests. The binary F reference passed the static thermal baseline comparison. The LP reader reconstructed six partition images. Ubuntu erofs-utils 1.7.1 fsck.erofs extracted all six as an unprivileged user. The device VINTF scan recorded 79 declarations including overrides. This is an inventory only. No framework matrix check was possible.
