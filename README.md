# UV Microscope Camera

A Windows desktop application for capturing accurate UV fluorescence photographs through a USB digital microscope. Solves the common problem where standard camera apps auto-white-balance under UV light, producing inaccurate colors.

## The Problem

When photographing fluorescent minerals under UV LEDs, most camera software shifts colors unpredictably:
- Human eyes see **orange** fluorescence
- Camera records **magenta** fluorescence
- The discrepancy makes cataloging and documentation unreliable

This tool captures with locked white balance and applies software color correction calibrated to your specific UV source.

## Features

- **Live preview** from USB microscope with interactive controls
- **Color calibration** against a neutral gray card under your UV LED
- **Locked white balance** — once calibrated, colors stay consistent
- **Save original + corrected frames** as PNG (uncompressed)
- **Multi-profile support** — save calibrations for different UV wavelengths (365nm, 395nm, etc.)
- **Batch capture mode** for rapid specimen cataloging

## Quick Start

### Requirements
- Python 3.8+
- Windows 10/11
- USB digital microscope (UVC compatible)

### Installation

```bash
pip install opencv-python numpy
python uv_micro_test.py --list
```

### Usage

```bash
# List available cameras
python uv_micro_test.py --list

# Live preview (replace 0 with your camera index)
python uv_micro_test.py --preview 0
```

In preview mode:
- **SPACE** — Capture frame (saves original + corrected PNG)
- **C** — Calibrate: place gray card under UV, select region, save profile
- **L** — Toggle color correction on/off
- **S** — Save current frame
- **Q/ESC** — Quit

### Calibration Workflow

1. Place a neutral gray card under your UV LED
2. Press **C** in preview mode
3. Click and drag to select the gray card region
4. The app calculates per-channel correction scales
5. Press **L** to toggle corrected view and verify
6. Press **SPACE** to capture — saves both original and corrected frames

Calibration profiles are saved to `~/.uv_microscope_calibration.json`.

## How It Works

Most USB microscopes handle white balance internally in firmware and don't expose manual controls to Windows. This tool works around that limitation:

1. **Capture** in whatever format the camera provides
2. **Measure** the RGB response of a known neutral gray target
3. **Calculate** per-channel scale factors to neutralize the color cast
4. **Apply** the correction matrix to all subsequent captures

The correction is specific to each UV LED source because the excitation spectrum differs (365nm vs 395nm LEDs have different visible bleed-through).

## Future: Full Desktop App

This script is a proof-of-concept. A full application would include:
- Native Windows UI (not command-line)
- Integration with rock catalog database (auto-upload specimen photos)
- Multi-wavelength composite imaging
- Focus stacking support
- Live false-color mineral identification hints

See `design-sketch-v2-desktop.md` for the full architecture.

## Hardware Notes

Tested with: Andonstar USB digital microscopes (and similar UVC-compatible devices)

The tool uses OpenCV with the DirectShow backend (`cv2.CAP_DSHOW`) on Windows. If your microscope doesn't appear in `--list`, check:
- Device Manager → Imaging devices for the microscope
- Manufacturer's driver software may need to be closed (releases the device)
- Try running as Administrator if access is denied

## License

MIT — use freely, modify for your setup.

---
*Built for mineral cataloging, but works for any UV fluorescence microscopy.*
