# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# Proprietary blobs for m14xq
# These would normally be extracted from the device firmware

PRODUCT_COPY_FILES += \
    vendor/samsung/m14xq/proprietary/bin/samsung-ril:$(TARGET_COPY_OUT_VENDOR)/bin/samsung-ril \
    vendor/samsung/m14xq/proprietary/lib/hw/camera.sm6225.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/camera.sm6225.so \
    vendor/samsung/m14xq/proprietary/lib64/hw/camera.sm6225.so:$(TARGET_COPY_OUT_VENDOR)/lib64/hw/camera.sm6225.so \
    vendor/samsung/m14xq/proprietary/lib/libsec-ril.so:$(TARGET_COPY_OUT_VENDOR)/lib/libsec-ril.so \
    vendor/samsung/m14xq/proprietary/lib64/libsec-ril.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libsec-ril.so \
    vendor/samsung/m14xq/proprietary/vendor/lib/hw/fingerprint.samsung.so:$(TARGET_COPY_OUT_VENDOR)/lib/hw/fingerprint.samsung.so \
    vendor/samsung/m14xq/proprietary/vendor/lib64/hw/fingerprint.samsung.so:$(TARGET_COPY_OUT_VENDOR)/lib64/hw/fingerprint.samsung.so \
    vendor/samsung/m14xq/proprietary/vendor/lib/libsec-native-feature.so:$(TARGET_COPY_OUT_VENDOR)/lib/libsec-native-feature.so \
    vendor/samsung/m14xq/proprietary/vendor/lib64/libsec-native-feature.so:$(TARGET_COPY_OUT_VENDOR)/lib64/libsec-native-feature.so \
    vendor/samsung/m14xq/proprietary/firmware/wlan_mac.bin:$(TARGET_COPY_OUT_VENDOR)/firmware/wlan_mac.bin \
    vendor/samsung/m14xq/proprietary/etc/firmware/wlan_mac.bin:$(TARGET_COPY_OUT_VENDOR)/etc/firmware/wlan_mac.bin

PRODUCT_PACKAGES += \
    SamsungRIL \
    SamsungCamera \
    SamsungFingerprint \
    SamsungPowerHAL \
    SamsungLightHAL \
    SamsungSensors \
    SamsungVibrator \
    SamsungWiFi \
    SamsungBluetooth \
    SamsungNFC \
    SamsungGPS

# One UI proprietary packages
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
    BixbyGlobalAction \
    BixbyWakeup \
    BixbyTextCall \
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
    SamsungSecureFolder \
    SamsungPrivateShare \
    SamsungQuickShare \
    SamsungNearbyShare \
    SamsungMultiControl \
    SamsungSecondScreen \
    SamsungSamsungPass \
    SamsungSamsungPassAutoFill \
    SamsungSamsungPassBiometric \
    SamsungSamsungPassPassword \
    SamsungSamsungPassCard \
    SamsungSamsungPassID \
    SamsungSamsungPassSecure \
    SamsungSamsungPassVault \
    SamsungSamsungPassWallet \
    SamsungSamsungPassWatch \
    SamsungSamsungPassHome \
    SamsungSamsungPassWork \
    SamsungSamsungPassPlay \
    SamsungSamsungPassLive \
    SamsungSamsungPassNow \
    SamsungSamsungPassHere \
    SamsungSamsungPassThere \
    SamsungSamsungPassWhere \
    SamsungSamsungPassWhen \
    SamsungSamsungPassWhy \
    SamsungSamsungPassHow \
    SamsungSamsungPassWho \
    SamsungSamsungPassWhat \
    SamsungSamsungPassWhich \
    SamsungSamsungPassWhose \
    SamsungSamsungPassWhom \
    SamsungSamsungPassWhatever \
    SamsungSamsungPassWhenever \
    SamsungSamsungPassWherever \
    SamsungSamsungPassWhoever \
    SamsungSamsungPassWhichever \
    SamsungSamsungPassWhomever

PRODUCT_COPY_FILES += \
    vendor/samsung/m14xq/proprietary/priv-app/OneUIHome/OneUIHome.apk:$(TARGET_COPY_OUT_SYSTEM)/priv-app/OneUIHome/OneUIHome.apk \
    vendor/samsung/m14xq/proprietary/priv-app/OneUIFramework/OneUIFramework.apk:$(TARGET_COPY_OUT_SYSTEM_EXT)/priv-app/OneUIFramework/OneUIFramework.apk \
    vendor/samsung/m14xq/proprietary/priv-app/OneUISettings/OneUISettings.apk:$(TARGET_COPY_OUT_SYSTEM_EXT)/priv-app/OneUISettings/OneUISettings.apk \
    vendor/samsung/m14xq/proprietary/app/GoodLock/GoodLock.apk:$(TARGET_COPY_OUT_PRODUCT)/app/GoodLock/GoodLock.apk \
    vendor/samsung/m14xq/proprietary/app/SamsungIcons/SamsungIcons.apk:$(TARGET_COPY_OUT_PRODUCT)/app/SamsungIcons/SamsungIcons.apk \
    vendor/samsung/m14xq/proprietary/app/SamsungWallpapers/SamsungWallpapers.apk:$(TARGET_COPY_OUT_PRODUCT)/app/SamsungWallpapers/SamsungWallpapers.apk \
    vendor/samsung/m14xq/proprietary/app/SamsungThemes/SamsungThemes.apk:$(TARGET_COPY_OUT_PRODUCT)/app/SamsungThemes/SamsungThemes.apk
