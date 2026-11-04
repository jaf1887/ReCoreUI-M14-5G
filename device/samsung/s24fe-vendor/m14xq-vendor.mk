# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# S24 FE vendor blobs - Source for One UI port
# These contain the One UI 6.1 framework APKs and libraries

PRODUCT_COPY_FILES += \
    vendor/samsung/s24fe/proprietary/priv-app/OneUIHome/OneUIHome.apk:system/priv-app/OneUIHome/OneUIHome.apk \
    vendor/samsung/s24fe/proprietary/priv-app/OneUIFramework/OneUIFramework.apk:system_ext/priv-app/OneUIFramework/OneUIFramework.apk \
    vendor/samsung/s24fe/proprietary/priv-app/OneUISettings/OneUISettings.apk:system_ext/priv-app/OneUISettings/OneUISettings.apk \
    vendor/samsung/s24fe/proprietary/app/GoodLock/GoodLock.apk:product/app/GoodLock/GoodLock.apk \
    vendor/samsung/s24fe/proprietary/app/SamsungIcons/SamsungIcons.apk:product/app/SamsungIcons/SamsungIcons.apk \
    vendor/samsung/s24fe/proprietary/app/SamsungWallpapers/SamsungWallpapers.apk:product/app/SamsungWallpapers/SamsungWallpapers.apk \
    vendor/samsung/s24fe/proprietary/app/SamsungThemes/SamsungThemes.apk:product/app/SamsungThemes/SamsungThemes.apk

# One UI libraries
PRODUCT_COPY_FILES += \
    vendor/samsung/s24fe/proprietary/lib64/liboneuiframework.so:$(TARGET_COPY_OUT_SYSTEM_EXT)/lib64/liboneuiframework.so \
    vendor/samsung/s24fe/proprietary/lib64/liboneuihome.so:$(TARGET_COPY_OUT_SYSTEM)/lib64/liboneuihome.so \
    vendor/samsung/s24fe/proprietary/lib64/libgoodlock.so:$(TARGET_COPY_OUT_PRODUCT)/lib64/libgoodlock.so

PRODUCT_PACKAGES += \
    OneUIHome \
    OneUIFramework \
    OneUISettings \
    GoodLock \
    SamsungIcons \
    SamsungWallpapers \
    SamsungThemes
