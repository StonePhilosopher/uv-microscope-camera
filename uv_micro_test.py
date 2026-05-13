#!/usr/bin/env python3
"""
UV Fluorescence Microscope Test Script
Tests camera access, captures frames, applies color correction.

Usage:
  python uv_micro_test.py --list          # List available cameras
  python uv_micro_test.py --preview 0     # Live preview from camera 0
  python uv_micro_test.py --capture 0     # Capture single frame from camera 0
  python uv_micro_test.py --calibrate 0   # Interactive calibration workflow

Requirements:
  pip install opencv-python numpy
"""

import cv2
import numpy as np
import sys
import argparse
import json
import os
from datetime import datetime
from pathlib import Path

# Default calibration file
CALIBRATION_FILE = Path.home() / ".uv_microscope_calibration.json"

def list_cameras():
    """List all available video capture devices."""
    print("Scanning for cameras...")
    cameras = []
    for i in range(10):
        cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)  # DirectShow backend on Windows
        if cap.isOpened():
            ret, frame = cap.read()
            if ret:
                h, w = frame.shape[:2]
                cameras.append({"index": i, "width": w, "height": h})
                print(f"  Camera {i}: {w}x{h}")
            cap.release()
    
    if not cameras:
        print("No cameras found. Try:")
        print("  - Ensure microscope is plugged in")
        print("  - Check Device Manager for 'Imaging devices'")
        print("  - Try running as administrator")
    return cameras

def capture_frame(camera_index, show_info=True):
    """Capture a single frame from the specified camera."""
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"ERROR: Cannot open camera {camera_index}")
        return None
    
    # Try to set properties (may not work for all cameras)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)  # Try to disable auto exposure
    
    # Read a few frames to stabilize
    for _ in range(5):
        ret, frame = cap.read()
    
    if not ret:
        print("ERROR: Failed to capture frame")
        cap.release()
        return None
    
    # Report actual properties
    if show_info:
        actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        actual_fps = cap.get(cv2.CAP_PROP_FPS)
        print(f"Capture: {actual_w}x{actual_h} @ {actual_fps}fps")
    
    cap.release()
    return frame

def preview_camera(camera_index):
    """Show live preview with interactive controls."""
    cap = cv2.VideoCapture(camera_index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print(f"ERROR: Cannot open camera {camera_index}")
        return
    
    print("\nPreview Controls:")
    print("  SPACE - Capture frame")
    print("  C     - Calibrate (capture gray card)")
    print("  L     - Toggle color correction")
    print("  S     - Save current frame")
    print("  Q/ESC - Quit")
    
    calibration = load_calibration()
    apply_correction = False
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        display = frame.copy()
        
        if apply_correction and calibration:
            display = apply_color_correction(display, calibration)
        
        # Add overlay text
        text = f"Correction: {'ON' if apply_correction else 'OFF'}"
        if calibration:
            text += f" | Profile: {calibration.get('name', 'unknown')}"
        cv2.putText(display, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        
        cv2.imshow("UV Microscope Preview", display)
        
        key = cv2.waitKey(1) & 0xFF
        if key in [ord('q'), 27]:
            break
        elif key == ord(' '):
            # Capture
            fname = f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(fname, frame)
            print(f"Captured: {fname}")
            if apply_correction and calibration:
                corr = apply_color_correction(frame, calibration)
                fname_corr = f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}_corrected.png"
                cv2.imwrite(fname_corr, corr)
                print(f"Corrected: {fname_corr}")
        elif key == ord('c'):
            # Calibrate
            print("\nPlace neutral gray card under UV light...")
            print("Press SPACE when ready (or Q to cancel)")
            while True:
                ret, cal_frame = cap.read()
                if ret:
                    cv2.imshow("UV Microscope Preview", cal_frame)
                key2 = cv2.waitKey(1) & 0xFF
                if key2 == ord(' '):
                    calibrate_from_frame(cal_frame)
                    calibration = load_calibration()
                    break
                elif key2 in [ord('q'), 27]:
                    break
        elif key == ord('l'):
            apply_correction = not apply_correction
            print(f"Color correction: {'ON' if apply_correction else 'OFF'}")
        elif key == ord('s'):
            fname = f"save_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(fname, frame)
            print(f"Saved: {fname}")
    
    cap.release()
    cv2.destroyAllWindows()

def calibrate_from_frame(frame):
    """Interactive calibration from a captured gray card frame."""
    print("\n=== Calibration ===")
    print("Select the gray card region by clicking and dragging...")
    
    roi = cv2.selectROI("Select gray card region", frame, fromCenter=False)
    cv2.destroyWindow("Select gray card region")
    
    if roi[2] == 0 or roi[3] == 0:
        print("Calibration cancelled (no region selected)")
        return
    
    x, y, w, h = roi
    gray_region = frame[y:y+h, x:x+w]
    
    # Calculate average RGB
    avg_rgb = np.mean(gray_region, axis=(0, 1))
    print(f"Average RGB in region: R={avg_rgb[2]:.1f}, G={avg_rgb[1]:.1f}, B={avg_rgb[0]:.1f}")
    
    # For a neutral gray card under "white" fluorescence, R=G=B
    # Build correction matrix to neutralize the color cast
    # Simple diagonal scaling: divide each channel by its average, then normalize
    target = np.mean(avg_rgb)  # Target gray value
    scale = target / avg_rgb  # Scale factors for B, G, R
    
    print(f"Correction scales: B={scale[0]:.3f}, G={scale[1]:.3f}, R={scale[2]:.3f}")
    
    calibration = {
        "name": f"cal_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
        "timestamp": datetime.now().isoformat(),
        "gray_rgb": avg_rgb.tolist(),
        "scale": scale.tolist(),
        "target": float(target),
        "roi": roi
    }
    
    save_calibration(calibration)
    print(f"Calibration saved: {CALIBRATION_FILE}")
    
    # Show before/after
    corrected = apply_color_correction(frame, calibration)
    comparison = np.hstack([frame, corrected])
    cv2.imshow("Before (left) / After (right) correction", comparison)
    print("Press any key to close comparison...")
    cv2.waitKey(0)
    cv2.destroyWindow("Before (left) / After (right) correction")

def apply_color_correction(frame, calibration):
    """Apply color correction matrix to a frame."""
    if not calibration or "scale" not in calibration:
        return frame
    
    scale = np.array(calibration["scale"])
    
    # Apply per-channel scaling
    corrected = frame.astype(np.float32)
    for i in range(3):
        corrected[:, :, i] *= scale[i]
    
    # Clip to valid range
    corrected = np.clip(corrected, 0, 255).astype(np.uint8)
    
    return corrected

def save_calibration(calibration):
    """Save calibration to JSON file."""
    calibrations = []
    if CALIBRATION_FILE.exists():
        with open(CALIBRATION_FILE) as f:
            calibrations = json.load(f)
    
    calibrations.append(calibration)
    
    with open(CALIBRATION_FILE, 'w') as f:
        json.dump(calibrations, f, indent=2)

def load_calibration(name=None):
    """Load most recent or named calibration."""
    if not CALIBRATION_FILE.exists():
        return None
    
    with open(CALIBRATION_FILE) as f:
        calibrations = json.load(f)
    
    if not calibrations:
        return None
    
    if name:
        for cal in calibrations:
            if cal.get("name") == name:
                return cal
        return None
    
    return calibrations[-1]  # Return most recent

def list_calibrations():
    """List all saved calibrations."""
    if not CALIBRATION_FILE.exists():
        print("No calibrations found")
        return
    
    with open(CALIBRATION_FILE) as f:
        calibrations = json.load(f)
    
    print(f"\nSaved calibrations ({len(calibrations)}):")
    for i, cal in enumerate(calibrations):
        rgb = cal["gray_rgb"]
        print(f"  {i}: {cal['name']} | Gray: R={rgb[2]:.0f} G={rgb[1]:.0f} B={rgb[0]:.0f} | {cal['timestamp'][:10]}")

def analyze_colors(frame):
    """Simple color analysis of a frame."""
    mean = np.mean(frame, axis=(0, 1))
    std = np.std(frame, axis=(0, 1))
    
    print(f"\nColor analysis:")
    print(f"  Mean:  B={mean[0]:.1f}, G={mean[1]:.1f}, R={mean[2]:.1f}")
    print(f"  Std:   B={std[0]:.1f}, G={std[1]:.1f}, R={std[2]:.1f}")
    
    # Simple "dominant color" estimate
    max_channel = np.argmax(mean)
    colors = ["Blue", "Green", "Red"]
    print(f"  Dominant: {colors[max_channel]}")
    
    # Fluorescence intensity (brightness)
    brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
    print(f"  Brightness: {brightness:.1f}/255")
    
    return mean, std

def main():
    parser = argparse.ArgumentParser(description="UV Microscope Test Script")
    parser.add_argument("--list", action="store_true", help="List available cameras")
    parser.add_argument("--preview", type=int, metavar="N", help="Live preview from camera N")
    parser.add_argument("--capture", type=int, metavar="N", help="Capture single frame from camera N")
    parser.add_argument("--calibrate", type=int, metavar="N", help="Calibration mode for camera N")
    parser.add_argument("--analyze", action="store_true", help="Analyze color of captured frame")
    parser.add_argument("--calibrations", action="store_true", help="List saved calibrations")
    
    args = parser.parse_args()
    
    if args.calibrations:
        list_calibrations()
        return
    
    if args.list:
        cameras = list_cameras()
        if cameras:
            print(f"\nFound {len(cameras)} camera(s)")
            print("\nTo preview: python uv_micro_test.py --preview 0")
        return
    
    if args.preview is not None:
        preview_camera(args.preview)
        return
    
    if args.capture is not None:
        frame = capture_frame(args.capture)
        if frame is not None:
            fname = f"capture_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(fname, frame)
            print(f"Saved: {fname}")
            
            if args.analyze:
                analyze_colors(frame)
        return
    
    if args.calibrate is not None:
        print("Calibration mode: Will open camera and wait for gray card")
        preview_camera(args.calibrate)
        return
    
    # Default: show help
    parser.print_help()
    print("\nQuick start:")
    print("  1. python uv_micro_test.py --list")
    print("  2. python uv_micro_test.py --preview 0")
    print("  3. In preview: press C to calibrate, SPACE to capture")

if __name__ == "__main__":
    main()
