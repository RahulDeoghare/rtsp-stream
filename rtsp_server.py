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
    """Dynamically discover all video files and create RTSP stream configurations"""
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
        video_files.sort()  # Sort chronologically
        
        if VERBOSE_LOGGING:
            print(f"Found {len(video_files)} video files in {ip_dir}")
        
        for video_file in video_files:
            # Extract just the filename without extension for the stream name
            filename = os.path.basename(video_file)
            stream_name = f"{ip_dir}_{os.path.splitext(filename)[0]}"
            
            # Create RTSP URL - replace dots and special chars with underscores
            safe_stream_name = stream_name.replace(".", "_").replace("-", "_")
            rtsp_url = f"rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{safe_stream_name}"
            
            streams.append({
                "video": video_file,
                "rtsp": rtsp_url,
                "ip": ip_dir,
                "filename": filename,
                "stream_name": safe_stream_name
            })
    
    print(f"Total streams discovered: {len(streams)}")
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
    print("No video files found! Please check the VIDEO_BASE_DIR path.")
    print(f"Current path: {VIDEO_BASE_DIR}")
    exit(1)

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

# Start FFmpeg pushers for each video
ffmpeg_processes = []

print(f"\nStarting {len(STREAMS)} RTSP streams...\n")
for i, stream in enumerate(STREAMS):
    video_file = stream["video"]
    rtsp_url = stream["rtsp"]
    ip_dir = stream["ip"]
    filename = stream["filename"]

    print(f"[{i+1}/{len(STREAMS)}] Starting stream: {ip_dir}/{filename}")
    print(f"  → {rtsp_url}")

    # Check if video file exists
    if not os.path.exists(video_file):
        print(f"  ⚠️  Video file not found: {video_file}")
        continue

    # Create FFmpeg command with configurable settings
    ffmpeg_cmd = [
        "ffmpeg",
        "-re", "-stream_loop", "-1",
        "-i", video_file,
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

    # Print progress every N streams
    if (i + 1) % PROGRESS_UPDATE_INTERVAL == 0:
        print(f"  📊 Started {i + 1} streams so far...")

print(f"\n✅ All {len(ffmpeg_processes)} FFmpeg processes started!")

# Detect the actual transport protocol being used
transport_protocol = detect_transport_protocol()

print("\n🎥 RTSP streams are now live:")
print("=" * 60)

# Group streams by IP for better display
streams_by_ip = {}
for stream in STREAMS:
    ip = stream["ip"]
    if ip not in streams_by_ip:
        streams_by_ip[ip] = []
    streams_by_ip[ip].append(stream)

for ip, ip_streams in streams_by_ip.items():
    print(f"\n📹 {ip} ({len(ip_streams)} streams):")
    for i, stream in enumerate(ip_streams[:3]):  # Show first 3 streams per IP
        filename = stream["filename"]
        print(f"  🔴 {filename[:60]}...")
        print(f"      {stream['rtsp']}")
    
    if len(ip_streams) > 3:
        print(f"  ... and {len(ip_streams) - 3} more streams")

print(f"\n📊 Summary:")
print(f"  • Total streams: {len(STREAMS)}")
print(f"  • IP addresses: {len(streams_by_ip)}")
print(f"  • Protocol: RTSP over {transport_protocol}")
print(f"  • Server: {RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}")
print(f"  • Base directory: {VIDEO_BASE_DIR}")

print("\n" + "=" * 60)
print("🔧 Access streams with any RTSP client:")
print(f"  Example: ffplay rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/[stream_name]")
print("  Example: VLC → Media → Open Network Stream")
print("\n💡 Use stream_browser.py to browse, search, and test streams:")
print("  python stream_browser.py list")
print("  python stream_browser.py search <query>")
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
