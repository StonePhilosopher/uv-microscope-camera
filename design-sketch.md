# UV Fluorescence Camera App — Design Sketch

## Problem Statement
Standard camera apps auto-white-balance under UV illumination, producing inaccurate fluorescence colors. Human eyes see orange, camera records magenta. Need an app that captures fluorescence emission faithfully.

## Core Requirements

### 1. Locked White Balance
- **Custom WB target**: User calibrates against a neutral gray card under their specific UV LED
- **WB lock**: Once set, WB does not drift between shots or when moving between specimens
- **Presets**: Pre-loaded WB values for common UV wavelengths (365nm, 395nm, 310nm, 255nm)
- **Per-LED calibration**: Save named profiles — "Professor's 365nm Convoy", "395nm cheap eBay", etc.

### 2. Manual / Locked Exposure
- **Exposure lock**: Set once for a session, don't let bright fluorescence blow out dim areas
- **Exposure bracketing**: 3-shot bracket (under/normal/over) for high-dynamic-range fluorescence
- **Histogram display**: Live histogram to catch blown highlights in fluorescent regions

### 3. RAW Capture
- **RAW + JPEG**: RAW for true color correction, JPEG for quick preview
- **RAW white balance metadata**: Store the custom WB settings in EXIF so post-processing knows the calibration

### 4. UV Excitation Filtering (Software)
- **UV bleed removal**: The LED emits some visible violet. Software subtracts known excitation spectrum from image
- **Requires**: Calibration photo of LED alone on black background to map the excitation bleed pattern

### 5. Fluorescence Color Reference Overlay
- **Live false-color mode**: Overlay mineral ID hints based on observed fluorescence color
  - Orange-yellow → calcite (Mn²⁺)
  - Blue-violet → fluorite (Eu²⁺)
  - Green → willemite (Mn²⁺ in Zn-silicate)
  - Red-pink → calcite (Pb²⁺ or Mn²⁺ in specific lattice)
  - Yellow-green → opal/organic
- **Confidence indicator**: Low/medium/high based on color purity and intensity

### 6. Multi-Wavelength Composite
- **Stack mode**: Take photos at 365nm, 395nm, 310nm (if available) and composite into one image
- **Channel assignment**: 365nm → red channel, 395nm → green channel, 310nm → blue channel
- **Result**: False-color image showing mineral response differences across wavelengths
- **Use case**: TN498 apophyllite — different effects at different wavelengths mapped simultaneously

### 7. Specimen Metadata
- **Per-photo notes**: TN number, mineral guess, UV wavelength, exposure settings
- **Auto-timestamp**: Log when each photo was taken
- **Batch mode**: Pre-load a list of TNs, app cycles through them with single-tap capture

## Technical Architecture

### Platform
- **Primary**: Android (Camera2 API gives full manual control)
- **Secondary**: iOS (AVFoundation is more restrictive but doable with Halide-style approach)

### Key APIs
- Android: `CameraCharacteristics.CONTROL_AWB_MODE_OFF` + `CaptureRequest.COLOR_CORRECTION_TRANSFORM`
- iOS: `AVCaptureDevice.whiteBalanceModeLocked` + custom `AVCaptureWhiteBalanceGains`

### Image Pipeline
```
Camera RAW → Custom WB matrix → UV bleed subtraction → False-color overlay (optional) → Save RAW + processed JPEG
```

### Color Calibration Math
The core issue: camera RGB filters ≠ human cones. Need a transformation matrix that maps camera RGB under UV excitation to something closer to human perception.

Approach:
1. Shoot known fluorescent standards (calcite, fluorite, willemite) with the app
2. User manually tags "this is what orange looks like to me"
3. App learns a per-camera, per-LED color correction matrix
4. Apply that matrix to all future shots with same setup

## MVP (Minimum Viable Product)

Phase 1: Basic Fluorescence Camera
- Manual WB lock with gray card calibration
- RAW capture
- Exposure lock
- Save with metadata (wavelength, exposure, TN)

Phase 2: Smart Features
- UV bleed subtraction
- Live false-color mineral hints
- Multi-wavelength composite

Phase 3: Integration
- Export to rock catalog API (auto-upload photos to TN)
- Batch mode for rapid cataloging
- Share color profiles between users (community calibration database)

## UI Sketch

```
[ LIVE PREVIEW ]

[ WB: Custom (365nm) ]  [ EXP: 1/15s ISO800 ]  [ RAW ✓ ]

[ Capture ] [ Bracket 3 ] [ Stack Mode ]

Histogram: ████████░░░░░░░░░░

False-color: [ OFF | Hints | Full ]

Last capture: TN514 — 365nm — 2.3MB RAW
```

## Use Cases

1. **Cataloging session**: Professor picks up specimen, app shows live preview under UV. Taps capture. Photo auto-tagged with TN514, 365nm, 1/15s. RAW saved for later color correction.

2. **Mystery mineral**: Unknown specimen glows odd color. App suggests "possible wavellite (blue-white fibrous)" based on color and habit. Professor checks with loupe — confirmed radial fibers.

3. **Multi-wavelength comparison**: TN432 zincite/willemite. App takes 365nm, 310nm, 255nm shots. Composites into false-color: green = willemite, yellow = zincite, both = overlap.

4. **Color accuracy**: Mayer china plate. App captures RAW with locked WB. Post-process shows true orange emission curve, not magenta JPEG artifact.

## Open Questions

- Can we get accurate enough color without a spectrometer reference?
- Is the Android Camera2 API consistent enough across devices for shared profiles?
- How to handle the "camera sees magenta, human sees orange" metamerism problem — is a simple matrix enough, or do we need spectral estimation?

## Next Steps

1. Validate with existing manual-RAW workflow on Android
2. Build proof-of-concept: locked WB + RAW capture + basic metadata
3. Test against known specimens (TN432 zincite/willemite, TN514 muscovite)
4. If promising, spec out full app architecture

---
*Sketched 2026-05-13. Not a commitment — a sediment layer.*
