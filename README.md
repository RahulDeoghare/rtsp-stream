# Dynamic RTSP Video Server

This system automatically discovers and serves all video files from your disk as RTSP streams. Perfect for serving hundreds of surveillance videos from multiple IP cameras organized in directories.

## 🎯 Features

- **Automatic Discovery**: Scans your video directory structure and creates RTSP streams for all video files
- **Multi-Format Support**: Supports MP4, AVI, MKV, MOV files
- **Organized Streaming**: Groups streams by IP address/camera for easy management  
- **Stream Browser**: Built-in tools to search, test, and play streams
- **Configurable**: Easy to customize settings via `config.py`
- **Performance Optimized**: Efficient H.264 encoding with proper settings

## 📁 Directory Structure Expected

```
/media/2TB/rtsp/
├── 192.168.1.72/
│   ├── NVR_ch2_main_20251215135108_20251215150000.mp4
│   ├── NVR_ch2_main_20251215150000_20251215153536.mp4
│   └── ... more files
├── 192.168.1.73/
│   ├── NVR_ch3_main_20251215140208_20251215150001.mp4
│   └── ... more files
└── 192.168.1.XX/
    └── ... more cameras
```

## 🚀 Quick Start

### 1. Configuration
Edit `config.py` to set your video directory:
```python
VIDEO_BASE_DIR = "/media/2TB/rtsp"  # Change this to your path
```

### 2. Start the RTSP Server
```bash
python rtsp_server.py
```

This will:
- Download MediaMTX RTSP server (if needed)
- Scan your video directories
- Start RTSP streams for all video files
- Display available streams

### 3. Browse Available Streams
Use the stream browser to explore your streams:

```bash
# List all streams
python stream_browser.py list

# Search for specific streams
python stream_browser.py search "192.168.1.72"
python stream_browser.py search "20251215"

# Test if a stream is working
python stream_browser.py test "NVR_ch2_main_20251215135108"

# Play a stream
python stream_browser.py play "192_168_1_72_NVR_ch2_main_20251215135108_20251215150000"
```

## 🎮 Stream Naming Convention

Files are automatically converted to stream names:
- **File**: `/media/2TB/rtsp/192.168.1.72/NVR_ch2_main_20251215135108_20251215150000.mp4`
- **Stream Name**: `192_168_1_72_NVR_ch2_main_20251215135108_20251215150000`
- **RTSP URL**: `rtsp://localhost:8554/192_168_1_72_NVR_ch2_main_20251215135108_20251215150000`

## 🔧 Usage Examples

### With VLC Media Player
1. Open VLC
2. Media → Open Network Stream
3. Enter: `rtsp://localhost:8554/[stream_name]`

### With FFmpeg/FFplay
```bash
ffplay -rtsp_transport tcp rtsp://localhost:8554/[stream_name]
```

### With curl (testing)
```bash
curl -I rtsp://localhost:8554/[stream_name]
```

## ⚙️ Configuration Options

Edit `config.py` to customize:

```python
# Directory settings
VIDEO_BASE_DIR = "/your/video/path"

# Server settings  
RTSP_SERVER_HOST = "localhost"
RTSP_SERVER_PORT = 8554

# Performance tuning
STARTUP_DELAY_BETWEEN_STREAMS = 0.5  # Delay between starting streams
PROGRESS_UPDATE_INTERVAL = 10        # Progress update frequency

# Video formats
SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]

# FFmpeg settings
FFMPEG_SETTINGS = {
    "video_codec": "libx264",
    "profile": "baseline",
    "preset": "veryfast",
    "audio": False  # Disable audio for better performance
}
```

## 📊 Performance Notes

With 396 video files across 5 IP cameras:
- **Memory Usage**: ~50-100MB per stream
- **CPU Usage**: Depends on video resolution and encoding settings
- **Startup Time**: ~2-3 minutes for 400 streams
- **Network**: Each stream uses bandwidth based on video bitrate

## 🛠️ Troubleshooting

### Stream Not Found
```bash
python stream_browser.py search "partial_filename"
```

### Test Stream Connectivity
```bash
python stream_browser.py test "stream_name"
```

### Check Server Status
Look for this output when starting:
```
✅ All 396 FFmpeg processes started!
🎥 RTSP streams are now live:
```

### Performance Issues
- Reduce `STARTUP_DELAY_BETWEEN_STREAMS` in config
- Use `"preset": "ultrafast"` for faster encoding
- Enable `SUPPRESS_FFMPEG_OUTPUT = True` to reduce I/O

### Path Issues
Make sure your `VIDEO_BASE_DIR` path is:
- Absolute path (starts with `/`)
- Accessible by the script
- Contains subdirectories with video files

## 🔄 Stream Management

### Stop All Streams
Press `Ctrl+C` in the server terminal

### Restart Individual Stream
Currently requires restarting the entire server

### Add New Videos
New videos added to directories will be picked up on next server restart

## 📈 Scaling

For production use with many streams:
- Use dedicated server hardware
- Consider stream-on-demand instead of all streams
- Monitor system resources
- Use SSD storage for better I/O performance

## 🎯 Use Cases

- **Surveillance Review**: Browse recorded footage by camera and time
- **Video Archive**: Serve large video collections over network
- **Remote Access**: Access security camera footage remotely
- **Video Analysis**: Stream videos to analysis tools
- **Backup Verification**: Test and validate video file integrity

## 📝 Files

- `rtsp_server.py` - Main RTSP server with auto-discovery
- `stream_browser.py` - Stream browsing and testing utility
- `config.py` - Configuration settings
- `mediamtx` - RTSP server binary (auto-downloaded)
- `mediamtx.yml` - RTSP server configuration

## 🆘 Support

If you encounter issues:
1. Check the configuration in `config.py`
2. Verify video file paths exist
3. Test individual streams with the browser
4. Check system resources (CPU, memory, disk I/O)
5. Review FFmpeg logs (set `SUPPRESS_FFMPEG_OUTPUT = False`)