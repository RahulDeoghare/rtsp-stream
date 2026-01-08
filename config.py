# RTSP Server Configuration
# Modify these settings as needed

# Base directory containing video files organized by camera IP
# Structure expected: /base/dir/192.168.1.72/video1.mp4, /base/dir/192.168.1.73/video2.mp4, etc.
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

# Camera Stream Settings
# How to handle multiple videos per camera
VIDEO_SELECTION_MODE = "latest"  # Options: "latest", "oldest", "largest", "smallest"

# Stream naming for cameras
# Camera 192.168.1.72 becomes rtsp://host:port/192_168_1_72
CAMERA_URL_FORMAT = "{clean_ip}"  # {clean_ip}, {ip}, custom format

# Performance settings
STARTUP_DELAY_BETWEEN_STREAMS = 0.5  # seconds between starting each camera
PROGRESS_UPDATE_INTERVAL = 10  # show progress every N streams (not used for cameras)

# File filtering
SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]
EXCLUDE_PATTERNS = []  # Add patterns to exclude certain files

# Logging
SUPPRESS_FFMPEG_OUTPUT = True  # Set to False for debugging
VERBOSE_LOGGING = True

# Camera Management
AUTO_START_ALL_CAMERAS = True  # Start all cameras automatically
RESTART_FAILED_STREAMS = True  # Restart streams that fail (future feature)