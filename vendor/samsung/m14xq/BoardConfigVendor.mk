# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# Proprietary blobs for m14xq - vendor partition
# BoardConfigVendor.mk

BOARD_VENDOR_SEPOLICY_DIRS += vendor/samsung/m14xq/sepolicy/vendor
BOARD_PROPERTY_OVERRIDES_SPLIT_ENABLED := true

TARGET_COPY_OUT_VENDOR := vendor

# Include proprietary blob list
-include vendor/samsung/m14xq/proprietary-files.txt
