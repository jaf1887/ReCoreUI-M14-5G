#!/bin/bash
# Commit all work to git

cd "C:\Users\jason\Documents\ChatGPT\M14 5G"

git add -A

git commit -m "Integrate ReCoreUI m14x support with One UI 6.1 port framework

- Add ReCoreUI 8.5 m14x objective (m14x.sh, kernel.sh, patches)
- Add ReCoreUI m14x overlay values (arrays, bools, dimens, integers, public, strings)
- Add ReCoreUI m14x patches (remove_fstab_avb, ril, aod)
- Add unified build script (build_rom_unified.sh)
- Add One UI port patches (oneui_port_patches.sh)
- Update README with unified build instructions
- Existing LineageOS device tree preserved for fallback source build" 2>&1 || echo "Commit done (or nothing to commit)"
