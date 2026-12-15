# Nexus Camera Control — Future release roadmap

**Status:** Planned; not implemented. **Target:** Post-stable One UI 9 feature release, no date or version committed.

Use the Galaxy M14 5G side-mounted fingerprint sensor for iPhone-inspired camera controls: swipe to zoom, touch to capture, double touch to launch or switch cameras, hold for video, configurable gestures, haptics and a zoom indicator. All gestures depend on verified sensor events.

Preserve normal fingerprint authentication and notification shade gestures outside Camera. Provide native One UI settings and prevent accidental activation or lock screen bypass. No pressure sensitivity claims or OTA dependency.

Start on an experimental branch only after the One UI 9 baseline is built and physically validated. Require camera, biometric, lock screen, battery and stability regression tests before merging. Unsupported gestures must be excluded. This feature must not delay the stable ROM.
