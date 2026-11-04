# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# Inherit from those products. Most specific first.
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/updatable_apex.mk)

# Inherit from m14xq device
$(call inherit-product, device/samsung/m14xq/device.mk)

# Inherit from One UI port overlays
$(call inherit-product, device/samsung/oneui-common/oneui.mk)

# Inherit some common LineageOS stuff
$(call inherit-product, vendor/lineage/config/common_full_phone.mk)

# Device identifiers
PRODUCT_DEVICE := m14xq
PRODUCT_NAME := lineage_m14xq
PRODUCT_BRAND := samsung
PRODUCT_MODEL := SM-M146B/DS
PRODUCT_MANUFACTURER := samsung

# Boot animation
TARGET_SCREEN_HEIGHT := 1600
TARGET_SCREEN_WIDTH := 720

# Build fingerprint
BUILD_FINGERPRINT := samsung/m14xqxx/m14xq:14/UQ1A.240105.001/M146BXXU2AXXXXX:user/release-keys
PRODUCT_BUILD_PROP_OVERRIDES += \
    BuildDesc="m14xqxx-user 14 UQ1A.240105.001 M146BXXU2AXXXXX release-keys" \
    ProductName=m14xq \
    DeviceName=m14xq \
    BuildFingerprint=samsung/m14xqxx/m14xq:14/UQ1A.240105.001/M146BXXU2AXXXXX:user/release-keys

# Device uses high-density artwork where available
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xxhdpi

# Boot animation
TARGET_BOOTANIMATION_HALF_RES := true

# One UI features
PRODUCT_PACKAGES += \
    OneUIHome \
    GoodLock \
    OneUIFramework \
    OneUISettings \
    SamsungIcons \
    SamsungWallpapers \
    SamsungThemes \
    GoodLockModules

# One UI permissions
PRODUCT_COPY_FILES += \
    device/samsung/oneui-common/permissions/com.samsung.android.oneui.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.oneui.xml \
    device/samsung/oneui-common/permissions/com.samsung.android.goodlock.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.goodlock.xml

# Include vendor blobs
$(call inherit-product-if-exists, vendor/samsung/m14xq/m14xq-vendor.mk)
