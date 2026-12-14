![ReCoreUI Nexus engineering notes](../assets/brand/documentation-header.png)

# Firmware architecture

The central constraint is the Galaxy M14 5G hardware contract. Keep its kernel, device trees, modules, vendor and ODM implementations together. Evaluate M17 framework components against that contract before assembling Core.

## Partition ownership

| Layer | Intended source | Validation |
| --- | --- | --- |
| Boot, init_boot, vendor_boot, recovery and DTBO | M14 | Header versions, kernel configuration, matching modules and a separate boot review |
| Vendor, ODM, vendor_dlkm and system_dlkm | M14 | HAL declarations, VNDK 33, native imports, power and thermal policies |
| System, product and framework resources | M17 candidate | Android release, Samsung PDA, SDK, One UI properties, VINTF, security policy, partition budget |
| Optional apps, models and services | Selected S23 FE candidates | Signature, permissions, dependencies, entitlement, memory and functional tests |

The M14 has no separate system_ext logical partition in the inspected layout. The comparison stops for review if the proposed donor splits this partition differently. A shared chipset does not guarantee interchangeable drivers.

## Implemented analysis pipeline

1. [Preparation](../scripts/port9/prepare.py) checks the input digest and role. [Intake](../scripts/port9/intake.py) checks the archive structure and Odin packages.
2. [Image handling](../scripts/port9/images.py) expands LZ4 and sparse images. The [logical partition reader](../scripts/port9/logical.py) checks metadata copies, extents and group limits.
3. [Core comparison](../scripts/port9/core.py) checks the logical partition signatures against embedded keys, extracts EROFS and checks the system and vendor identities. The full stock boot chain is a separate [audit](../SECURITY.md).
4. [VINTF inventory](../scripts/port9/vintf.py) records device declarations. [Thermal checks](../scripts/port9/thermal.py) compare the policy and vendor files against the stock baseline.
5. [APEX analysis](../scripts/port9/apex_scan.py) inspects runtime, ART and VNDK packages. [Native analysis](../scripts/port9/native.py) walks dependencies without executing target binaries.

The workflow fingerprints each completed stage. It writes local reports including `summary.json`, `device.json` and `native.json`. A missing or modified checkpoint requires review. A successful stock control measures the analysis pipeline itself.

## Boundary between analysis and release

A framework matrix file alone cannot prove VINTF compatibility. The extracted analysis trees also lack some ownership and labelling metadata required for image generation. Core still needs full compatibility checks, reproducible image construction, security review and device testing. Follow the [roadmap](ROADMAP.md) and [build guide](../BUILD_GUIDE.md).
