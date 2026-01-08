import subprocess
import time
import os
import psutil
import socket
import glob

try:
    from config import *
except ImportError:
    # Fallback to hardcoded values if config.py is not available
    VIDEO_BASE_DIR = "/media/2TB/rtsp"
    RTSP_SERVER_HOST = "localhost"
    RTSP_SERVER_PORT = 8554
    STARTUP_DELAY_BETWEEN_STREAMS = 0.5
    PROGRESS_UPDATE_INTERVAL = 10
    SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]
    SUPPRESS_FFMPEG_OUTPUT = True
    VERBOSE_LOGGING = True

def discover_video_files(base_dir):
    """Dynamically discover camera IPs and create one stable RTSP stream per camera"""
    streams = []
    
    if not os.path.exists(base_dir):
        print(f"Warning: Base directory {base_dir} does not exist!")
        return streams
    
    # Get all IP directories
    ip_dirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
    ip_dirs.sort()  # Sort for consistent ordering
    
    if VERBOSE_LOGGING:
        print(f"Found IP directories: {ip_dirs}")
    
    for ip_dir in ip_dirs:
        ip_path = os.path.join(base_dir, ip_dir)
        
        # Get all supported video files in this IP directory
        video_files = []
        for ext in SUPPORTED_EXTENSIONS:
            video_files.extend(glob.glob(os.path.join(ip_path, f"*{ext}")))
        
        if not video_files:
            if VERBOSE_LOGGING:
                print(f"No video files found in {ip_dir}")
            continue
            
        video_files.sort()  # Sort chronologically
        
        if VERBOSE_LOGGING:
            print(f"Found {len(video_files)} video files in {ip_dir}")
        
        # Create a stable RTSP URL based on camera IP only
        clean_ip = ip_dir.replace(".", "_").replace("-", "_")
        rtsp_url = f"rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{clean_ip}"
        
        # Use the latest/newest video file for this camera
        latest_video = video_files[-1]  # Last file (newest based on sort)
        
        streams.append({
            "video_files": video_files,  # All videos for this camera
            "current_video": latest_video,  # Currently selected video
            "rtsp": rtsp_url,
            "ip": ip_dir,
            "clean_ip": clean_ip,
            "video_count": len(video_files)
        })
    
    print(f"Camera streams discovered: {len(streams)} cameras with stable RTSP URLs")
    return streams

# Discover all video streams dynamically
STREAMS = discover_video_files(VIDEO_BASE_DIR)

# Download MediaMTX if not present
if not os.path.exists("mediamtx"):
    print("Downloading MediaMTX...")
    subprocess.run([
        "wget", "-q",
        "https://github.com/bluenviron/mediamtx/releases/latest/download/mediamtx_linux_amd64.tar.gz"
    ])
    subprocess.run(["tar", "-xvzf", "mediamtx_linux_amd64.tar.gz"])

# Check if we found any streams
if not STREAMS:
    print("No cameras with video files found! Please check the VIDEO_BASE_DIR path.")
    print(f"Current path: {VIDEO_BASE_DIR}")
    exit(1)

print(f"Found {len(STREAMS)} cameras with video files")
print(f"Total video files across all cameras: {sum(stream['video_count'] for stream in STREAMS)}")

# Start MediaMTX RTSP server
print("Starting MediaMTX server...")
rtsp_server = subprocess.Popen(["./mediamtx"])
time.sleep(2)

def detect_transport_protocol(port=None):
    """Detect if RTSP server is using TCP or UDP on the given port"""
    if port is None:
        port = RTSP_SERVER_PORT
        
    connections = psutil.net_connections()
    
    tcp_found = False
    udp_found = False
    
    for conn in connections:
        if conn.laddr and conn.laddr.port == port:
            if conn.type == socket.SOCK_STREAM:  # TCP
                tcp_found = True
            elif conn.type == socket.SOCK_DGRAM:  # UDP
                udp_found = True
    
    if tcp_found and udp_found:
        return "TCP/UDP"
    elif tcp_found:
        return "TCP"
    elif udp_found:
        return "UDP"
    else:
        return "Unknown"

# Start FFmpeg pushers for each camera
ffmpeg_processes = []

print(f"\nStarting {len(STREAMS)} camera RTSP streams...\n")
for i, stream in enumerate(STREAMS):
    current_video = stream["current_video"]
    rtsp_url = stream["rtsp"]
    ip_dir = stream["ip"]
    video_count = stream["video_count"]
    filename = os.path.basename(current_video)

    print(f"[{i+1}/{len(STREAMS)}] Starting camera stream: {ip_dir}")
    print(f"  📁 {video_count} video files available")
    print(f"  🎬 Current video: {filename}")
    print(f"  🔗 Stable RTSP URL: {rtsp_url}")

    # Check if video file exists
    if not os.path.exists(current_video):
        print(f"  ⚠️  Video file not found: {current_video}")
        continue

    # Create FFmpeg command with configurable settings
    ffmpeg_cmd = [
        "ffmpeg",
        "-re", "-stream_loop", "-1",
        "-i", current_video,
        "-c:v", FFMPEG_SETTINGS.get("video_codec", "libx264"),
        "-profile:v", FFMPEG_SETTINGS.get("profile", "baseline"),
        "-pix_fmt", FFMPEG_SETTINGS.get("pixel_format", "yuv420p"),
        "-preset", FFMPEG_SETTINGS.get("preset", "veryfast"),
        "-tune", FFMPEG_SETTINGS.get("tune", "zerolatency"),
        "-g", str(FFMPEG_SETTINGS.get("gop_size", 50)),
        "-keyint_min", str(FFMPEG_SETTINGS.get("keyint_min", 50)),
    ]
    
    # Add audio settings
    if not FFMPEG_SETTINGS.get("audio", False):
        ffmpeg_cmd.append("-an")  # No audio
    
    # Add RTSP settings
    ffmpeg_cmd.extend([
        "-f", "rtsp",
        "-rtsp_transport", FFMPEG_SETTINGS.get("transport", "tcp"),
        rtsp_url
    ])

    # Set up output suppression
    stdout_setting = subprocess.DEVNULL if SUPPRESS_FFMPEG_OUTPUT else None
    stderr_setting = subprocess.DEVNULL if SUPPRESS_FFMPEG_OUTPUT else None

    p = subprocess.Popen(ffmpeg_cmd, stdout=stdout_setting, stderr=stderr_setting)

    ffmpeg_processes.append(p)
    time.sleep(STARTUP_DELAY_BETWEEN_STREAMS)  # Configurable delay between streams
    print(f"  ✅ Stream started successfully\n")

print(f"✅ All {len(ffmpeg_processes)} camera streams started!")

# Detect the actual transport protocol being used
transport_protocol = detect_transport_protocol()

print("\n🎥 Stable RTSP Camera Streams:")
print("=" * 60)

# Display camera streams with stable URLs
for stream in STREAMS:
    ip = stream["ip"]
    rtsp_url = stream["rtsp"]
    video_count = stream["video_count"]
    current_video = os.path.basename(stream["current_video"])
    
    print(f"\n� {ip}")
    print(f"  🔗 RTSP: {rtsp_url}")
    print(f"  📁 {video_count} video files available")
    print(f"  🎬 Currently streaming: {current_video}")

print(f"\n📊 Summary:")
print(f"  • Camera streams: {len(STREAMS)}")
print(f"  • Total video files: {sum(stream['video_count'] for stream in STREAMS)}")
print(f"  • Protocol: RTSP over {transport_protocol}")
print(f"  • Server: {RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}")
print(f"  • Base directory: {VIDEO_BASE_DIR}")

print("\n" + "=" * 60)
print("🔧 Access stable camera streams:")
print("📱 Each camera has a consistent RTSP URL that never changes!")
print()
for stream in STREAMS:
    ip = stream["ip"]
    clean_ip = stream["clean_ip"]
    print(f"  📹 {ip}: rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{clean_ip}")

print(f"\n💡 Example usage:")
print(f"  VLC: rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/192_168_1_72")
print(f"  FFplay: ffplay -rtsp_transport tcp rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/192_168_1_73")
print(f"  Browser: Use stream_browser.py to manage cameras and videos")

print("\nPress CTRL+C to stop all streams.")

# Wait for all FFmpeg processes
try:
    for p in ffmpeg_processes:
        p.wait()
except KeyboardInterrupt:
    print("\n\n🛑 Stopping all streams...")
    print("This may take a moment...")

    # Terminate all FFmpeg processes
    for i, p in enumerate(ffmpeg_processes):
        try:
            p.terminate()
            print(f"  Stopped stream {i+1}/{len(ffmpeg_processes)}")
        except:
            pass

    # Stop MediaMTX server
    try:
        rtsp_server.terminate()
        print("  Stopped MediaMTX server")
    except:
        pass

    print("✅ All streams stopped successfully!")
