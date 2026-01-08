# Dynamic RTSP Camera Server with Stable URLs

This system creates **stable RTSP URLs for each camera** that never change, while allowing you to switch between different video files for each camera. Perfect for surveillance systems where you want consistent URLs but need to access different recordings.

## 🎯 Key Features

- **🔗 Stable RTSP URLs**: Each camera gets one permanent URL that never changes
- **📹 Camera-Based Streaming**: One stream per camera IP, not per video file  
- **🔄 Dynamic Video Switching**: Change videos without changing RTSP URLs
- **📁 Auto-Discovery**: Scans directory structure and organizes by camera
- **🎛️ Stream Management**: Tools to control which video each camera streams
- **⚡ High Performance**: Optimized H.264 encoding for smooth streaming

## 🎯 The Problem This Solves

**Before**: Each video file got its own RTSP URL
- `rtsp://localhost:8554/192_168_1_72_video1_20251215135108`
- `rtsp://localhost:8554/192_168_1_72_video2_20251215150000`
- URLs change when videos change ❌

**After**: Each camera gets one stable URL
- `rtsp://localhost:8554/192_168_1_72` ✅
- Same URL, different video content as needed
- Perfect for applications that need consistent endpoints

## 📁 Directory Structure Expected

```
/media/2TB/rtsp/
├── 192.168.1.72/          ← Camera 1
│   ├── NVR_ch2_main_20251215135108_20251215150000.mp4
│   ├── NVR_ch2_main_20251215150000_20251215153536.mp4
│   └── ... more recordings
├── 192.168.1.73/          ← Camera 2
│   ├── NVR_ch3_main_20251215140208_20251215150001.mp4
│   └── ... more recordings
└── 192.168.1.XX/          ← More cameras
    └── ... more recordings
```

## 🚀 Quick Start

### 1. Start the RTSP Server
```bash
cd /Users/rahul/rtsp-stream
python rtsp_server.py
```

This will:
- Download MediaMTX RTSP server (if needed)
- Discover all camera directories
- Create stable RTSP URLs for each camera
- Start streaming the latest video from each camera

### 2. View Your Stable Camera URLs
```bash
# List all cameras and their permanent URLs
python stream_browser.py list

# Example output:
# 📹 192.168.1.72
#   🔗 RTSP URL: rtsp://localhost:8554/192_168_1_72
#   📁 Videos: 85 files
#   🎬 Latest: NVR_ch2_main_20251219110002_20251219112127.mp4
```

### 3. Manage Camera Videos
```bash
# See all videos for a camera
python camera_manager.py videos 192.168.1.72

# Switch camera to a different video (by index)
python camera_manager.py switch 192.168.1.72 1

# Switch camera to a different video (by name/pattern)
python camera_manager.py switch 192.168.1.72 "20251215135108"

# Start/stop individual cameras
python camera_manager.py start 192.168.1.72
python camera_manager.py stop 192.168.1.72

# Control all cameras
python camera_manager.py start-all
python camera_manager.py stop-all
```

## 🔗 Your Stable RTSP URLs

Based on your camera structure, you'll get these **permanent URLs**:

```bash
📹 Camera 192.168.1.72: rtsp://localhost:8554/192_168_1_72
📹 Camera 192.168.1.73: rtsp://localhost:8554/192_168_1_73  
📹 Camera 192.168.1.75: rtsp://localhost:8554/192_168_1_75
📹 Camera 192.168.1.76: rtsp://localhost:8554/192_168_1_76
📹 Camera 192.168.1.77: rtsp://localhost:8554/192_168_1_77
```

These URLs **never change** - you can bookmark them, use them in applications, or share them. Only the video content changes when you switch recordings.

## 🎮 Usage Examples

### With VLC Media Player
1. Open VLC
2. Media → Open Network Stream
3. Enter: `rtsp://localhost:8554/192_168_1_72`
4. The URL stays the same forever! ✅

### With FFmpeg/FFplay
```bash
# Always the same command for camera 72
ffplay -rtsp_transport tcp rtsp://localhost:8554/192_168_1_72

# Switch the video being streamed (URL stays the same!)
python camera_manager.py switch 192.168.1.72 5
# VLC/FFplay still connected to the same URL, now seeing different video
```

### Test Camera Connectivity
```bash
# Test if camera stream is working
python stream_browser.py test 192.168.1.72

# Play camera in video player
python stream_browser.py play 192.168.1.73
```

## 🛠️ Camera Management Workflow

### Initial Setup
```bash
# Start the server (streams latest video from each camera)
python rtsp_server.py

# Your cameras are now streaming at stable URLs
# 192.168.1.72 → rtsp://localhost:8554/192_168_1_72
# 192.168.1.73 → rtsp://localhost:8554/192_168_1_73
# etc.
```

### Switch Videos (URLs Stay the Same!)
```bash
# See what videos are available for camera 72
python camera_manager.py videos 192.168.1.72

# Switch to video #1 (oldest)
python camera_manager.py switch 192.168.1.72 1

# Switch to a specific time period
python camera_manager.py switch 192.168.1.72 "20251215135108"

# The RTSP URL rtsp://localhost:8554/192_168_1_72 never changes!
# But now it's streaming different content
```

### Monitor Status
```bash
# Check which cameras are streaming what
python camera_manager.py list

# Example output:
# 📹 192.168.1.72
#   Status: 🟢 Running
#   RTSP URL: rtsp://localhost:8554/192_168_1_72
#   Videos: 85 files available
#   Current: [12/85] NVR_ch2_main_20251215150000_20251215153536.mp4
```

## ⚙️ Configuration

Edit `config.py` to customize:

```python
# Main settings
VIDEO_BASE_DIR = "/media/2TB/rtsp"          # Your video directory
RTSP_SERVER_HOST = "localhost"              # Server host
RTSP_SERVER_PORT = 8554                     # Server port

# Video selection when starting
VIDEO_SELECTION_MODE = "latest"             # "latest", "oldest", "largest"

# Performance
STARTUP_DELAY_BETWEEN_STREAMS = 0.5         # Delay between camera starts
SUPPRESS_FFMPEG_OUTPUT = True               # Hide FFmpeg logs

# File formats
SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]
```

## 🎯 Use Cases

### Surveillance Review
- **Fixed URLs**: Security software can always connect to the same camera URLs
- **Video Switching**: Switch between different time periods without reconfiguring
- **Multiple Viewers**: Multiple people can connect to the same camera URL simultaneously

### Video Archive Management  
- **Consistent Access**: Applications always know where to find each camera
- **Content Management**: Easily switch which recording is being served
- **API Integration**: Build web interfaces using stable camera endpoints

### Remote Monitoring
- **Reliable Connections**: URLs never break when adding new recordings
- **Time-based Access**: Switch cameras to specific time periods on demand
- **Mobile Friendly**: Consistent URLs work great with mobile RTSP apps

## 📊 Performance & Scale

With your 5 cameras and 396 total videos:
- **Memory**: ~50-100MB per camera stream (not per video!)
- **CPU**: Efficient encoding shared across fewer streams
- **Startup**: ~10-15 seconds (5 cameras vs 396 individual streams)
- **Management**: Easy switching between 396 videos without URL changes

## �️ Advanced Management

### Auto-Switch to Latest Videos
```python
# Script to auto-switch all cameras to their newest recording
for camera in cameras:
    newest_video_index = len(camera.videos)
    camera_manager.switch_camera_video(camera.ip, newest_video_index)
```

### Time-based Switching
```bash
# Switch all cameras to recordings from a specific time
python camera_manager.py switch 192.168.1.72 "20251215140000"
python camera_manager.py switch 192.168.1.73 "20251215140000"
```

## 🆘 Troubleshooting

### Camera Not Streaming
```bash
# Check status
python camera_manager.py list

# Restart camera
python camera_manager.py stop 192.168.1.72
python camera_manager.py start 192.168.1.72
```

### Video Switch Not Working
```bash
# List available videos
python camera_manager.py videos 192.168.1.72

# Test the stream
python stream_browser.py test 192.168.1.72
```

### Connection Issues
```bash
# Test with different transport
ffplay -rtsp_transport udp rtsp://localhost:8554/192_168_1_72

# Check server logs (set SUPPRESS_FFMPEG_OUTPUT = False in config.py)
```

## 📝 Files Overview

- `rtsp_server.py` - Main server with camera-based stable URLs
- `camera_manager.py` - Switch videos for cameras, manage streams
- `stream_browser.py` - Browse and test camera streams
- `config.py` - Configuration settings
- `README.md` - This documentation

## ✅ Summary

🎯 **The Magic**: Your cameras get permanent RTSP URLs that never change, but you can switch the video content being streamed anytime!

- 📹 **5 cameras** = **5 stable RTSP URLs** 
- 🔄 **396 videos** = **Switch between any video on any camera**
- 🔗 **URLs never change** = **Perfect for applications and bookmarks**
- ⚡ **Better performance** = **5 streams instead of 396**
- 🎛️ **Easy management** = **Simple tools to control everything**

Perfect for surveillance systems, video archives, or any scenario where you need reliable, consistent video streaming endpoints! 🚀