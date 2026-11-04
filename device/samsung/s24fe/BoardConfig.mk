# Copyright (C) 2026 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0

# S24 FE device tree - Source for One UI port
# SM-S711B / Exynos 2400

LOCAL_PATH := device/samsung/s24fe

# Architecture
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-2a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_ABI2 :=
TARGET_CPU_VARIANT := cortex-x4
TARGET_CPU_VARIANT_RUNTIME := cortex-x4

TARGET_2ND_ARCH := arm
TARGET_2ND_ARCH_VARIANT := armv8-2a
TARGET_2ND_CPU_ABI := armeabi-v7a
TARGET_2ND_CPU_ABI2 := armeabi
TARGET_2ND_CPU_VARIANT := cortex-a720
TARGET_2ND_CPU_VARIANT_RUNTIME := cortex-a720

# Platform
TARGET_BOARD_PLATFORM := exynos2400
TARGET_BOARD_PLATFORM_GPU := xclipse-940
TARGET_USES_64_BIT_BINDER := true

# Bootloader
TARGET_BOOTLOADER_BOARD_NAME := exynos2400
TARGET_NO_BOOTLOADER := true

# Kernel
BOARD_KERNEL_IMAGE_NAME := Image
BOARD_KERNEL_SEPARATED_DTBO := true
TARGET_KERNEL_SOURCE := kernel/samsung/exynos2400
TARGET_KERNEL_CONFIG := vendor/s24fe_defconfig

# One UI source properties (for reference during port)
BOARD_SYSTEM_PROP += $(LOCAL_PATH)/system.prop

# Samsung-specific
BOARD_VENDOR_SAMSUNG_PROPERTIES := true
DEVICE_PACKAGE_OVERLAYS += $(LOCAL_PATH)/overlay

include vendor/samsung/s24fe/BoardConfigVendor.mk
