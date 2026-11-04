# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# One UI common configuration for porting
# This file contains shared One UI 6.1 components from S24 FE

PRODUCT_PACKAGES += \
    OneUIHome \
    OneUIFramework \
    OneUISettings \
    SamsungIcons \
    SamsungWallpapers \
    SamsungThemes \
    GoodLock \
    GoodLockModules \
    SamsungMembers \
    SamsungPay \
    SamsungHealth \
    SamsungNotes \
    SamsungCalendar \
    SamsungClock \
    SamsungCalculator \
    SamsungContacts \
    SamsungMessages \
    SamsungInternet \
    SamsungGallery \
    SamsungMyFiles \
    SamsungVoiceRecorder \
    SamsungSamsungPass \
    SamsungSecureFolder \
    SamsungKnox \
    SamsungDeX \
    GameLauncher \
    SamsungDitto \
    SmartThings \
    SamsungLinkSharing \
    ARZone \
    ExpertRaw \
    SamsungFood \
    SamsungDaily \
    BixbyService \
    BixbyVoice \
    BixbyVision \
    BixbyHome \
    LiveCaption \
    CircleToSearch \
    PhotoRemaster \
    EditSuggestions \
    GenerativeEdit \
    SketchToImage \
    NoteAssist \
    TranscriptAssist \
    ChatAssist \
    Interpreter \
    SamsungKids \
    SamsungSecureWiFi \
    SamsungAdaptiveSound \
    SamsungAdaptiveDisplay \
    SamsungEyeComfortShield \
    SamsungBlueLightFilter \
    SamsungVisionBooster \
    SamsungRefreshRate \
    SamsungMotionSmoothness \
    SamsungColorTone \
    SamsungScreenMode \
    SamsungAlwaysOnDisplay \
    SamsungEdgePanel \
    SamsungEdgeLighting \
    SamsungSideKey \
    SamsungMotionGesture \
    SamsungPalmSwipe \
    SamsungSmartStay \
    SamsungEasySettings \
    SamsungDeviceCare \
    SamsungPrivateShare \
    SamsungQuickShare \
    SamsungNearbyShare \
    SamsungMultiControl \
    SamsungSecondScreen

# One UI permissions
PRODUCT_COPY_FILES += \
    device/samsung/oneui-common/permissions/com.samsung.android.oneui.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.oneui.xml \
    device/samsung/oneui-common/permissions/com.samsung.android.goodlock.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.goodlock.xml \
    device/samsung/oneui-common/permissions/com.samsung.android.samsungpass.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.samsungpass.xml \
    device/samsung/oneui-common/permissions/com.samsung.android.knox.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/com.samsung.android.knox.xml

# One UI system properties
PRODUCT_SYSTEM_DEFAULT_PROPERTIES += \
    ro.build.oneui=6.1 \
    ro.product.oneui.version=6.1 \
    ro.samsung.oneui.theme.enable=true \
    ro.samsung.oneui.home.enable=true \
    ro.samsung.oneui.enable=true

# Include One UI overlay
DEVICE_PACKAGE_OVERLAYS += device/samsung/oneui-common/overlay
