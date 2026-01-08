#!/usr/bin/env python3
"""
RTSP Stream Browser
A utility to browse and test RTSP streams from the dynamic video server
"""

import os
import glob
import subprocess
import sys
from datetime import datetime

try:
    from config import VIDEO_BASE_DIR, RTSP_SERVER_HOST, RTSP_SERVER_PORT, SUPPORTED_EXTENSIONS
except ImportError:
    # Fallback values if config.py is not available
    VIDEO_BASE_DIR = "/media/2TB/rtsp"
    RTSP_SERVER_HOST = "localhost"
    RTSP_SERVER_PORT = 8554
    SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]

def discover_streams():
    """Discover all available streams"""
    streams = []
    
    if not os.path.exists(VIDEO_BASE_DIR):
        print(f"❌ Base directory {VIDEO_BASE_DIR} does not exist!")
        return streams
    
    # Get all IP directories
    ip_dirs = [d for d in os.listdir(VIDEO_BASE_DIR) if os.path.isdir(os.path.join(VIDEO_BASE_DIR, d))]
    ip_dirs.sort()
    
    for ip_dir in ip_dirs:
        ip_path = os.path.join(VIDEO_BASE_DIR, ip_dir)
        
        # Get all supported video files in this IP directory
        video_files = []
        for ext in SUPPORTED_EXTENSIONS:
            video_files.extend(glob.glob(os.path.join(ip_path, f"*{ext}")))
        video_files.sort()
        
        for video_file in video_files:
            filename = os.path.basename(video_file)
            stream_name = f"{ip_dir}_{os.path.splitext(filename)[0]}"
            safe_stream_name = stream_name.replace(".", "_").replace("-", "_")
            rtsp_url = f"rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{safe_stream_name}"
            
            # Get file size and modification time
            stat = os.stat(video_file)
            file_size_mb = stat.st_size / (1024 * 1024)
            mod_time = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
            
            streams.append({
                "video": video_file,
                "rtsp": rtsp_url,
                "ip": ip_dir,
                "filename": filename,
                "size_mb": file_size_mb,
                "modified": mod_time,
                "stream_name": safe_stream_name
            })
    
    return streams

def list_streams():
    """List all available streams with details"""
    streams = discover_streams()
    
    if not streams:
        print("❌ No streams found!")
        return
    
    print(f"📹 Found {len(streams)} video files across {len(set(s['ip'] for s in streams))} IP addresses\n")
    
    # Group by IP
    streams_by_ip = {}
    for stream in streams:
        ip = stream["ip"]
        if ip not in streams_by_ip:
            streams_by_ip[ip] = []
        streams_by_ip[ip].append(stream)
    
    for ip, ip_streams in streams_by_ip.items():
        print(f"📍 {ip} ({len(ip_streams)} files)")
        print("-" * 60)
        
        # Show first few files with details
        for i, stream in enumerate(ip_streams[:5]):
            print(f"  [{i+1:2d}] {stream['filename'][:50]}...")
            print(f"       Size: {stream['size_mb']:.1f} MB | Modified: {stream['modified']}")
            print(f"       RTSP: {stream['rtsp']}")
            print()
        
        if len(ip_streams) > 5:
            print(f"       ... and {len(ip_streams) - 5} more files\n")
        
        print()

def search_streams(query):
    """Search for streams matching a query"""
    streams = discover_streams()
    matching = []
    
    query_lower = query.lower()
    for stream in streams:
        if (query_lower in stream['filename'].lower() or 
            query_lower in stream['ip'].lower() or
            query_lower in stream['stream_name'].lower()):
            matching.append(stream)
    
    if not matching:
        print(f"❌ No streams found matching '{query}'")
        return
    
    print(f"🔍 Found {len(matching)} streams matching '{query}':\n")
    
    for i, stream in enumerate(matching[:20]):  # Limit to first 20
        print(f"[{i+1:2d}] {stream['ip']} - {stream['filename']}")
        print(f"     {stream['rtsp']}")
        print(f"     Size: {stream['size_mb']:.1f} MB | Modified: {stream['modified']}")
        print()

def test_stream(stream_name_or_url):
    """Test a specific stream with ffprobe"""
    streams = discover_streams()
    
    # Find the stream
    target_stream = None
    
    if stream_name_or_url.startswith("rtsp://"):
        # Direct RTSP URL
        rtsp_url = stream_name_or_url
        print(f"🧪 Testing RTSP stream: {rtsp_url}")
    else:
        # Search by stream name
        for stream in streams:
            if (stream_name_or_url.lower() in stream['stream_name'].lower() or 
                stream_name_or_url.lower() in stream['filename'].lower()):
                target_stream = stream
                break
        
        if not target_stream:
            print(f"❌ Stream '{stream_name_or_url}' not found!")
            return
        
        rtsp_url = target_stream['rtsp']
        print(f"🧪 Testing stream: {target_stream['filename']}")
        print(f"   RTSP URL: {rtsp_url}")
    
    # Test with ffprobe
    print(f"   Testing connectivity...")
    
    try:
        result = subprocess.run([
            "ffprobe", "-v", "quiet", "-show_streams", "-show_format", 
            "-timeout", "10000000", rtsp_url
        ], capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            print("✅ Stream is accessible!")
            
            # Parse basic info
            output = result.stdout
            if "codec_name=h264" in output:
                print("   📹 Video codec: H.264")
            if "width=" in output:
                width = output.split("width=")[1].split("\n")[0]
                height = output.split("height=")[1].split("\n")[0]
                print(f"   📐 Resolution: {width}x{height}")
            
        else:
            print("❌ Stream is not accessible!")
            print(f"   Error: {result.stderr}")
            
    except subprocess.TimeoutExpired:
        print("⏰ Connection timeout - stream may not be running")
    except FileNotFoundError:
        print("❌ ffprobe not found - please install ffmpeg")

def play_stream(stream_name_or_url):
    """Play a stream with ffplay"""
    streams = discover_streams()
    
    if stream_name_or_url.startswith("rtsp://"):
        rtsp_url = stream_name_or_url
        print(f"▶️  Playing: {rtsp_url}")
    else:
        # Find stream
        target_stream = None
        for stream in streams:
            if (stream_name_or_url.lower() in stream['stream_name'].lower() or 
                stream_name_or_url.lower() in stream['filename'].lower()):
                target_stream = stream
                break
        
        if not target_stream:
            print(f"❌ Stream '{stream_name_or_url}' not found!")
            return
        
        rtsp_url = target_stream['rtsp']
        print(f"▶️  Playing: {target_stream['filename']}")
    
    try:
        subprocess.run(["ffplay", "-rtsp_transport", "tcp", rtsp_url])
    except KeyboardInterrupt:
        print("\n⏹️  Playback stopped")
    except FileNotFoundError:
        print("❌ ffplay not found - please install ffmpeg")

def show_help():
    """Show usage help"""
    print("""
🎥 RTSP Stream Browser - Usage:

Commands:
  python stream_browser.py list                    - List all available streams
  python stream_browser.py search <query>         - Search for streams
  python stream_browser.py test <stream_name>     - Test if a stream is accessible
  python stream_browser.py play <stream_name>     - Play a stream with ffplay
  python stream_browser.py help                   - Show this help

Examples:
  python stream_browser.py list
  python stream_browser.py search "192.168.1.72"
  python stream_browser.py search "20251215"
  python stream_browser.py test "NVR_ch2_main_20251215135108"
  python stream_browser.py play "192_168_1_72_NVR_ch2_main_20251215135108_20251215150000"
  python stream_browser.py test "rtsp://localhost:8554/192_168_1_72_NVR_ch2_main_20251215135108_20251215150000"

Note: Make sure the RTSP server (rtsp_server.py) is running before testing or playing streams.
""")

def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        list_streams()
    elif command == "search" and len(sys.argv) > 2:
        search_streams(sys.argv[2])
    elif command == "test" and len(sys.argv) > 2:
        test_stream(sys.argv[2])
    elif command == "play" and len(sys.argv) > 2:
        play_stream(sys.argv[2])
    elif command == "help":
        show_help()
    else:
        print("❌ Invalid command!")
        show_help()

if __name__ == "__main__":
    main()