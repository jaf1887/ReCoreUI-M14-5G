# M14x DZI1 kernel development

**Do not flash release 483961387.** Its Image fails all 297 stock DZI1
module checks. The existing development ZIP has no model enforcement.
The original checksum sidecar names an earlier file. Use SHA256SUMS
to identify the assets. No kernel here has physical acceptance evidence.

## Reproduce the local candidate

Use a dedicated Linux build directory. The Windows repository is a
wrapper. Its m14xq_defconfig selects SM6225, which conflicts with the
Exynos target. Use arch/arm64/configs/m14x_defconfig from the actual
Samsung source below. Keep the OEM kernel, radio, battery and thermal
references backed up. Never substitute donor firmware partitions.

Use Git, Python 3.10+, kmod, LLVM 23, ccache, make, flex, bison, bc,
OpenSSL development files and the arm64 and armhf cross toolchains.
Run the following from this repository with WORK set to an empty
Linux directory and STOCK set to the DZI1 analysis root.

```sh
git clone https://github.com/devhunter1/android_kernel_samsung_s5e8535.git "$WORK/samsung"
git -C "$WORK/samsung" checkout --detach 906601a25962356b037817ed5deaa483b44b9233
git clone https://github.com/Baka-SU/BakaSU.git "$WORK/bakasu"
git -C "$WORK/bakasu" checkout --detach 239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb
git clone https://github.com/osm0sis/AnyKernel3.git "$WORK/ak3"
git -C "$WORK/ak3" checkout --detach 41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1
bash scripts/build_m14x_rc3.sh "$WORK"
python3 -B -m unittest discover -s scripts -p test_kernel_guards.py
python3 -B scripts/check_release_abi.py "$STOCK" "$WORK/out"
python3 -B scripts/package_m14x.py "$WORK" "$STOCK" "$WORK/candidate"
```

The stock root needs boot-f/boot.img, stock-f-modules/lib/modules and
m14-tree/vendor_dlkm/lib/modules. The checker also accepts the original
published ZIP instead of the out directory. Exit 2 rejects that release.
It compares imported kernel CRCs. Driver-to-driver bindings, actual
probe, AVB, recovery behavior and manager authentication require
additional validation. No automatic signing, flashing or publication.
The installer guard tests use fake properties and files. No block
devices are opened in the tests.

The combined debug APK has the Nexus Kernel Manager label and Android
v2 signing. Its signer must be accepted legitimately. Never override
signature verification. No SUSFS or stealth features are requested
by the build wrapper. Keep upstream GPL, AnyKernel3 and project notices
and provide corresponding sources with any binary distribution.

## Replacement development build, 2026-12-16

The pinned build completed Image, modules and DTBs. The ARM64 Image
contains 7,946 exports. Its version records match all 13,633 checked
kernel imports from 297 stock modules. Both layout CRCs are 0x0222dd63.
Two guard tests passed. Two packaging runs on this Image produced
identical ZIPs (21,325,050 bytes). Both sha256sum -c and unzip -t passed.

- Image SHA-256 `f1bd64bb0b1caa0bd173721d022729bbdf5521839c83e54f10ad5dbb6d451c34`
- Local ZIP SHA-256 `d4aefee77ea8b2030431a0753eb50fd2eb268b8f23796a8cb59857ff4b792b3e`

Do not flash the older public ZIP. This local replacement has no
physical boot, recovery, manager pairing or charging safety evidence.
Binary F alone does not identify DZI1. A wrong boot image can prevent
startup and cause data loss. Keep the stock boot chain and backups.
