
#!/usr/bin/env bash
set -euo pipefail

# Prepares sources on a Linux build PC. DOES NOT build or flash a kernel.
# Switched to BakaSU (KernelSU fork) v4.2.0-rc3.
# Source integration and Samsung compatibility still untested.
: "${SOURCE_URL:?Set SOURCE_URL to the matching SM-M146B Project-24 kernel source Git URL}"
: "${SOURCE_REF:?Set SOURCE_REF to the verified kernel source commit SHA or immutable tag}"
BAKASU_SHA="${BAKASU_SHA:-239e1e8871b8fcd51a6e5b3002e0ba522fdd99fb}"
EXPECTED_KERNEL_VERSION="${EXPECTED_KERNEL_VERSION:-5.15.211}"
WORKDIR="${WORKDIR:-$PWD/work}"

if [[ ! "$BAKASU_SHA" =~ ^[[:xdigit:]]{40}$ ]]; then
  echo "BAKASU_SHA must be an exact 40-digit commit ID." >&2
  exit 2
fi
mkdir -p "$WORKDIR"
if [[ -e "$WORKDIR/kernel" || -e "$WORKDIR/bakasu" ]]; then
  echo "STOP: $WORKDIR/kernel or $WORKDIR/bakasu exists. Use a fresh WORKDIR." >&2
  exit 2
fi

git clone --no-checkout "$SOURCE_URL" "$WORKDIR/kernel"
git -C "$WORKDIR/kernel" checkout --detach "$SOURCE_REF"
EXPECTED_KERNEL_VERSION="$EXPECTED_KERNEL_VERSION" bash "$(dirname "$0")/verify-source.sh" "$WORKDIR/kernel"

git clone https://github.com/Baka-SU/BakaSU.git "$WORKDIR/bakasu"
git -C "$WORKDIR/bakasu" checkout --detach "$BAKASU_SHA"
mkdir -p "$WORKDIR/reports"
{
  printf "source_url=%s\n" "$SOURCE_URL"
  printf "source_commit=%s\n" "$(git -C "$WORKDIR/kernel" rev-parse HEAD)"
  printf "bakasu_commit=%s\n" "$(git -C "$WORKDIR/bakasu" rev-parse HEAD)"
  printf "expected_kernel_version=%s\n" "$EXPECTED_KERNEL_VERSION"
} > "$WORKDIR/reports/provenance.txt"

# Wire BakaSU into the kernel tree directly (do not follow upstream setup.sh,
# which clones BakaSU and tracks a moving branch).
cd "$WORKDIR/kernel"
[[ ! -e drivers/kernelsu && ! -L drivers/kernelsu ]] ||
  { echo "STOP: drivers/kernelsu already exists; start from a fresh source checkout" >&2; exit 3; }
ln -s ../bakasu/kernel drivers/kernelsu
grep -qF "obj-$(CONFIG_KSU) += kernelsu/" drivers/Makefile ||
  printf "\nobj-$(CONFIG_KSU) += kernelsu/\n" >> drivers/Makefile
grep -qF "source \"drivers/kernelsu/Kconfig\"" drivers/Kconfig ||
  printf "\nsource \"drivers/kernelsu/Kconfig\"\n" >> drivers/Kconfig
[[ -f "$WORKDIR/bakasu/kernel/Kconfig" ]] || { echo "STOP: BakaSU Kconfig missing" >&2; exit 3; }

actual="$(git -C "$WORKDIR/bakasu" rev-parse HEAD)"
if [[ "${actual,,}" != "${BAKASU_SHA,,}" ]]; then
  echo "STOP: setup selected $actual, expected $BAKASU_SHA" >&2
  exit 3
fi
printf "Integrated BakaSU commit: %s\n" "$actual"
printf "Integration completed. This is NOT a built kernel or flashable ZIP.\n"
printf "Before compiling, resolve the EXACT device defconfig, Samsung vendor patches, toolchain and original boot image.\n"


