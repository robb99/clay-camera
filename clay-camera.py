#!/usr/bin/env python3
"""
Clay Camera - Capture snapshots from Home Assistant cameras.

Usage:
    clay-camera.py --list                    # List available cameras
    clay-camera.py camera_name               # Capture from specific camera
    clay-camera.py --all                     # Capture from all cameras
    clay-camera.py camera_name --analyze     # Capture + AI describe scene
    clay-camera.py --analyze-all             # Capture all + AI describe each

Options:
    --list           List all available cameras
    --all            Capture from all cameras
    --analyze        Use MiniMax vision to describe what's seen
    --analyze-all    Capture all cameras and analyze each
    --output DIR     Output directory [default: ~/Pictures/clay-camera]
    --help           Show this help
"""

import os
import sys
import json
import argparse
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError

# Config
HA_URL = os.environ.get("HA_URL", "http://192.168.1.135:8123")
HA_TOKEN = open(os.environ.get("HA_TOKEN_PATH", "/Users/clay/clawd/.secrets/ha-token")).read().strip()
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", os.path.expanduser("~/Pictures/clay-camera")))

# Ensure output dir exists
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def get_ha_headers():
    return {"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"}


def get_cameras():
    """Fetch all camera entities from Home Assistant."""
    try:
        req = Request(f"{HA_URL}/api/states", headers=get_ha_headers())
        with urlopen(req, timeout=10) as response:
            entities = json.loads(response.read().decode())
            cameras = [e for e in entities if e['entity_id'].startswith('camera.')]
            return cameras
    except Exception as e:
        print(f"Error fetching cameras: {e}", file=sys.stderr)
        return []


def list_cameras():
    """Print available cameras."""
    cameras = get_cameras()
    if not cameras:
        print("No cameras found!")
        return
    
    print(f"\n📷 Available Cameras ({len(cameras)}):\n")
    for cam in cameras:
        name = cam['attributes'].get('friendly_name', cam['entity_id'])
        print(f"  {cam['entity_id']}")
        print(f"    └─ {name}\n")


def capture_camera_snapshot(entity_id, output_path):
    """Capture a snapshot from a specific camera."""
    try:
        # HA camera proxy endpoint
        url = f"{HA_URL}/api/camera_proxy/{entity_id}"
        req = Request(url, headers=get_ha_headers())
        
        with urlopen(req, timeout=30) as response:
            image_data = response.read()
            
            with open(output_path, 'wb') as f:
                f.write(image_data)
            
            return True
    except HTTPError as e:
        print(f"  ⚠️ HTTP Error {e.code} for {entity_id}", file=sys.stderr)
    except URLError as e:
        print(f"  ⚠️ Connection error for {entity_id}: {e.reason}", file=sys.stderr)
    except Exception as e:
        print(f"  ⚠️ Error capturing {entity_id}: {e}", file=sys.stderr)
    return False


def analyze_image(image_path):
    """Use MiniMax vision to describe an image."""
    try:
        # Try using the image tool via subprocess
        result = subprocess.run(
            ["clay", "image", image_path, "Describe what's in this image. Be concise."],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            return result.stdout.strip()
    except Exception as e:
        pass
    
    # Fallback: basic description based on file info
    return f"Snapshot saved: {image_path.name}"


def main():
    parser = argparse.ArgumentParser(
        description="Capture snapshots from Home Assistant cameras",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('camera', nargs='?', help='Camera entity_id (e.g., camera.front_door)')
    parser.add_argument('--list', action='store_true', help='List available cameras')
    parser.add_argument('--all', action='store_true', help='Capture from all cameras')
    parser.add_argument('--analyze', action='store_true', help='Analyze image with AI vision')
    parser.add_argument('--analyze-all', action='store_true', help='Capture and analyze all cameras')
    parser.add_argument('--output', type=str, help='Output directory')
    
    args = parser.parse_args()
    
    if args.output:
        global OUTPUT_DIR
        OUTPUT_DIR = Path(args.output)
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    if args.list:
        list_cameras()
        return
    
    cameras = get_cameras()
    if not cameras:
        print("No cameras available. Check Home Assistant connection.")
        sys.exit(1)
    
    if args.all or args.analyze_all:
        targets = [c['entity_id'] for c in cameras]
        mode_name = "all cameras" if args.all else "all cameras (with analysis)"
    elif args.camera:
        # Support partial names like "front_door" -> "camera.front_door"
        entity_id = args.camera if args.camera.startswith('camera.') else f"camera.{args.camera}"
        targets = [entity_id]
        mode_name = f"camera {args.camera}"
        # Verify it exists
        if not any(c['entity_id'] == entity_id for c in cameras):
            # Try partial match
            matches = [c['entity_id'] for c in cameras if args.camera in c['entity_id']]
            if matches:
                targets = matches
            else:
                print(f"Camera '{args.camera}' not found. Use --list to see available cameras.")
                sys.exit(1)
        mode_name = f"camera(s): {', '.join(targets)}"
    else:
        parser.print_help()
        print("\n\n📷 Example usage:")
        print("  clay-camera.py --list                    # List cameras")
        print("  clay-camera.py front_door                # Capture front door")
        print("  clay-camera.py --all                     # Capture all")
        print("  clay-camera.py front_door --analyze      # Capture + describe")
        print("  clay-camera.py --analyze-all             # All + AI descriptions")
        return
    
    print(f"\n📷 Capturing from {mode_name}...\n")
    
    for entity_id in targets:
        # Get friendly name
        cam = next((c for c in cameras if c['entity_id'] == entity_id), {})
        friendly_name = cam.get('attributes', {}).get('friendly_name', entity_id)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_name = entity_id.replace('camera.', '').replace('_', '-')
        filename = f"{safe_name}_{timestamp}.jpg"
        output_path = OUTPUT_DIR / filename
        
        print(f"  🎯 {friendly_name}...", end=" ")
        if capture_camera_snapshot(entity_id, str(output_path)):
            print(f"✅ Saved to {output_path}")
            
            # Analyze if requested
            if args.analyze or args.analyze_all:
                description = analyze_image(output_path)
                print(f"     📝 {description}")
        else:
            print("❌ Failed")
    
    print(f"\n✨ Done! Snapshots in: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
