# RTSP Server Configuration
# Modify these settings as needed

# Base directory containing video files
# This should point to your video directory structure
VIDEO_BASE_DIR = "/media/2TB/rtsp"

# MediaMTX RTSP server settings
RTSP_SERVER_HOST = "localhost"
RTSP_SERVER_PORT = 8554

# FFmpeg encoding settings
FFMPEG_SETTINGS = {
    "video_codec": "libx264",
    "profile": "baseline", 
    "pixel_format": "yuv420p",
    "preset": "veryfast",
    "tune": "zerolatency",
    "gop_size": 50,
    "keyint_min": 50,
    "audio": False,  # Disable audio for better performance
    "transport": "tcp"
}

# Stream naming
# How to generate stream names from file paths
STREAM_NAME_FORMAT = "{ip}_{filename_no_ext}"

# Performance settings
STARTUP_DELAY_BETWEEN_STREAMS = 0.5  # seconds
PROGRESS_UPDATE_INTERVAL = 10  # show progress every N streams

# File filtering
SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]
EXCLUDE_PATTERNS = []  # Add patterns to exclude certain files

# Logging
SUPPRESS_FFMPEG_OUTPUT = True  # Set to False for debugging
VERBOSE_LOGGING = True