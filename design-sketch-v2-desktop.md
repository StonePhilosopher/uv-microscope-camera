# UV Fluorescence Microscope Camera App — Windows Desktop

## Problem Statement
Standard Windows camera apps (including the microscope manufacturer's software) auto-white-balance under UV illumination, producing inaccurate fluorescence colors. Human eyes see orange, camera records magenta. Need a desktop app for Windows that controls an attached digital microscope with locked white balance, manual exposure, and RAW capture.

## Hardware Context
- **Camera**: USB digital microscope (Andonstar, 2.1MP native / 1920×1080)
- **Platform**: Windows PC (laptop or desktop)
- **Use case**: Mineral cataloging — UV fluorescence microscopy of rock specimens
- **Current workflow**: Microscope software → capture → color is wrong → frustration

## Core Requirements

### 1. Locked White Balance
- **Custom WB target**: Calibrate against neutral gray card under specific UV LED
- **WB lock**: Once set, never drifts between shots
- **Per-LED profiles**: Save named calibrations for each UV source (365nm Convoy, 395nm LED, etc.)
- **Import/export profiles**: Share calibration files between setups

### 2. Manual / Locked Exposure
- **Exposure lock**: Set once per session
- **Gain/ISO control**: Manual gain for consistent brightness
- **Histogram**: Live histogram to prevent blown highlights
- **Exposure bracketing**: 3-shot bracket for HDR fluorescence

### 3. RAW / Uncompressed Capture
- **Save as BMP/PNG/TIFF**: Uncompressed or lossless — no JPEG color shifts
- **No auto-processing**: Bypass all Windows camera pipeline "enhancements"
- **Optional RAW-like**: Save raw sensor data if the camera/driver supports it

### 4. UV Excitation Filtering
- **UV bleed subtraction**: LED emits visible violet. Subtract known excitation spectrum.
- **Calibration shot**: Black background under UV alone to map excitation pattern
- **Software-only**: No filter hardware needed

### 5. Specimen Integration
- **TN tagging**: Pre-load TN number, auto-tag all photos
- **Wavelength tagging**: Record which UV source was used
- **Batch mode**: Rapid cataloging — click, capture, auto-increment
- **Auto-upload**: Send to rock catalog API with specimen_photos table entry

### 6. Live View
- **Full-screen mode**: For focusing and composition
- **Crosshair overlay**: Center specimen precisely
- **Split-screen**: Compare natural light vs. UV fluorescence side-by-side
- **False-color hints**: Overlay mineral ID based on fluorescence color (optional)

## Technical Architecture

### Platform
- **Windows 10/11 desktop application**
- **Framework options**:
  - Python + OpenCV + Tkinter/PyQt (fastest to prototype)
  - C# + WPF + DirectShow/MediaFoundation (better Windows integration)
  - Electron + node-usb (cross-platform but bloated)

### Camera Interface
- **USB microscope**: Typically exposes as DirectShow or UVC (USB Video Class) device
- **Access method**:
  - DirectShow API (legacy but widely supported)
  - MediaFoundation (modern Windows, more control)
  - OpenCV VideoCapture backend (simpler, less control)
- **Key challenge**: Many cheap USB microscopes use custom drivers that may not expose manual controls

### Critical: Bypassing Auto White Balance
The core technical hurdle: most UVC webcams/microscopes handle white balance internally in firmware. The Windows driver may not expose manual WB controls.

**Approaches**:
1. **Driver-level**: If the microscope has a custom SDK or advanced driver that exposes manual controls
2. **Software correction**: Capture in auto-WB, then apply inverse color correction matrix in post
3. **Raw sensor access**: Some cameras support YUV or raw Bayer output — bypass all processing
4. **Grayscale + false color**: If color is unreliable, capture calibrated grayscale and apply color in software

### Image Pipeline
```
Camera (YUV/Bayer/Compressed) → Driver → Application

In Application:
- If raw Bayer: Demosaic with custom matrix
- If compressed/auto-WB: Apply inverse color correction from calibration
- UV bleed subtraction (software)
- Save as BMP/PNG/TIFF with metadata
- Optional: Generate corrected JPEG for preview
```

### Color Calibration
Since we can't control the camera's WB directly in many cases, the practical approach:

1. **Capture a known standard**: Gray card under UV excitation
2. **Measure the camera's response**: RGB values of what should be neutral gray
3. **Build correction matrix**: Map camera RGB → true RGB under this LED
4. **Apply to all future captures**: Real-time color correction in software

This is less elegant than locking WB at the hardware level, but more robust across different camera models.

## UI Design

```
┌─────────────────────────────────────────┐
│  [ LIVE PREVIEW — Full microscope feed ] │
│                                         │
│         [ specimen under UV ]           │
│                                         │
├─────────────────────────────────────────┤
│  WB Profile: [365nm Convoy ▼]  [Calibrate]│
│  Exposure:   [Manual ▼] [1/15s] [ISO400]│
│  Format:     [PNG ▼] [RAW ✓]            │
│                                         │
│  [ CAPTURE ] [Bracket 3] [Focus Stack]  │
│                                         │
│  Histogram: ████████░░░░░░░░░░          │
│                                         │
│  TN: [TN514___]  λ: [365nm ▼]           │
│  Last: TN514_365nm_001.png (2.1MB)      │
└─────────────────────────────────────────┘
```

## MVP (Phase 1)

1. **Basic capture app** (Python + OpenCV):
   - Connect to USB microscope via DirectShow
   - Display live feed
   - Capture frame as PNG (uncompressed)
   - Manual exposure control (if available via driver)
   - Simple UI: capture button, save dialog

2. **Color calibration workflow**:
   - Capture gray card under UV
   - App calculates correction matrix
   - Apply correction to live preview and saved images
   - Save/load named profiles

3. **TN integration**:
   - Input field for TN number
   - Auto-generate filename: `TN514_365nm_001.png`
   - Optional: POST to rock catalog API

## Technical Risks

- **Camera control limitations**: Cheap USB microscopes may not expose manual WB/exposure via standard APIs
- **Driver dependency**: Andonstar may have custom drivers that limit access
- **Performance**: Real-time color correction on high-res feed needs optimization
- **Color accuracy**: Software correction can only do so much if the camera compresses/color-processes before we get the data

## Research Needed

1. What exact USB microscope model? (Andonstar has multiple variants)
2. Does it expose UVC controls for manual WB/exposure?
3. Is there an SDK or custom driver with advanced controls?
4. What format does the driver output? (MJPEG, YUY2, RGB24, etc.)
5. Can we get raw Bayer data, or only processed RGB?

## Recommended Prototype Path

**Week 1**: Test camera access
- Python script using OpenCV to open microscope, show feed, capture frame
- Check what controls are exposed (v4l2-ctl equivalent on Windows)
- Document available formats and resolutions

**Week 2**: Color correction proof-of-concept
- Capture gray card under UV
- Measure RGB values
- Apply simple 3x3 correction matrix
- Compare corrected vs. uncorrected side-by-side

**Week 3**: UI and workflow
- Tkinter/PyQt interface
- Profile save/load
- TN tagging and auto-filename
- Batch capture mode

**Week 4**: Integration
- Export to rock catalog
- Multi-wavelength composite (if multiple UV sources)
- Focus stacking support (if microscope has fine focus control)

## Alternative: Quick Fix Without New App

Before building custom software, test if existing tools can be configured:

1. **Open Broadcaster Software (OBS)**: Can capture UVC devices with filters. Add a "Color Correction" filter with custom matrix.
2. **AMCap / GraphStudio**: DirectShow graph editors that may expose more camera controls than default apps.
3. ** manufacturer's software**: Check if there's an "advanced" or "pro" mode hidden in settings.
4. **Python + OpenCV script**: Even a simple script that captures and applies correction could validate the approach.

## Open Questions

- Is the Andonstar microscope the primary target, or would this need to support multiple microscope models?
- How important is real-time corrected preview vs. post-capture correction?
- Should the app integrate with the rock catalog API directly, or export files for manual upload?

---
*Revised 2026-05-13 for Windows desktop + USB microscope context.*
