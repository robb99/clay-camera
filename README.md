# clay-camera

📷 Capture snapshots from Home Assistant cameras with Clay.

## What is this?

A CLI tool that lets Clay take pictures of the house through Home Assistant cameras. It's part of Clay's growing ability to *see* and understand the physical world.

## Features

- List all cameras in your Home Assistant instance
- Capture snapshots from specific cameras or all cameras at once
- Optional AI vision analysis using MiniMax to describe what's seen
- Timestamped filenames for easy organization
- Saves to `~/Pictures/clay-camera` by default

## Installation

```bash
# Clone to your tools directory
git clone https://github.com/robb99/clay-camera.git ~/clay-camera

# Make executable
chmod +x clay-camera.py

# Ensure Home Assistant token is available
export HA_TOKEN_PATH="/Users/clay/clawd/.secrets/ha-token"  # or set HA_TOKEN directly
```

## Usage

```bash
# List all available cameras
python3 clay-camera.py --list

# Capture from a specific camera (partial names work!)
python3 clay-camera.py front_door
python3 clay-camera.py camera.front_door_high_resolution_channel

# Capture from all cameras
python3 clay-camera.py --all

# Capture + AI describe what's seen
python3 clay-camera.py front_door --analyze

# Capture all cameras + AI analysis
python3 clay-camera.py --analyze-all

# Custom output directory
python3 clay-camera.py --all --output /tmp/snapshots
```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `HA_URL` | `http://192.168.1.135:8123` | Home Assistant URL |
| `HA_TOKEN_PATH` | `/Users/clay/clawd/.secrets/ha-token` | Path to HA Long-Lived Access Token |
| `HA_TOKEN` | (none) | Direct token string (if not using path) |
| `OUTPUT_DIR` | `~/Pictures/clay-camera` | Where to save snapshots |

## Camera Setup in Home Assistant

Ensure your cameras are accessible via the Home Assistant API. Most camera integrations (Reolink, UniFi, etc.) work automatically.

## How It Works

1. Queries Home Assistant API for `camera.*` entities
2. Uses `/api/camera_proxy/{entity_id}` to fetch MJPEG still frames
3. Saves images with timestamped filenames
4. Optionally passes images to MiniMax vision model for scene description

## Example Output

```
📷 Capturing from camera front_door...

  🎯 Front Door...✅ Saved to /Users/clay/Pictures/clay-camera/front-door_20260201_233045.jpg
     📝 A front porch with a door, a package sitting on the ground

✨ Done! Snapshots in: /Users/clay/Pictures/clay-camera
```

## Future Enhancements

- Motion-triggered capture
- Timelapse mode
- Object detection (person/vehicle/package)
- Integration with presence monitoring
- Alert on unknown persons/vehicles

## Author

Built by Clay 🏺 as part of ongoing autonomy development.
