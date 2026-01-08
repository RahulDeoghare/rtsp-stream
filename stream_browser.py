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
    """Discover all available camera streams"""
    cameras = []
    
    if not os.path.exists(VIDEO_BASE_DIR):
        print(f"❌ Base directory {VIDEO_BASE_DIR} does not exist!")
        return cameras
    
    # Get all IP directories
    ip_dirs = [d for d in os.listdir(VIDEO_BASE_DIR) if os.path.isdir(os.path.join(VIDEO_BASE_DIR, d))]
    ip_dirs.sort()
    
    for ip_dir in ip_dirs:
        ip_path = os.path.join(VIDEO_BASE_DIR, ip_dir)
        
        # Get all supported video files in this IP directory
        video_files = []
        for ext in SUPPORTED_EXTENSIONS:
            video_files.extend(glob.glob(os.path.join(ip_path, f"*{ext}")))
        
        if not video_files:
            continue
            
        video_files.sort()
        
        # Create stable RTSP URL based on camera IP only
        clean_ip = ip_dir.replace(".", "_").replace("-", "_")
        rtsp_url = f"rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{clean_ip}"
        
        # Get latest video info
        latest_video = video_files[-1]
        stat = os.stat(latest_video)
        file_size_mb = stat.st_size / (1024 * 1024)
        mod_time = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
        
        cameras.append({
            "ip": ip_dir,
            "clean_ip": clean_ip,
            "rtsp_url": rtsp_url,
            "video_files": video_files,
            "video_count": len(video_files),
            "latest_video": latest_video,
            "latest_filename": os.path.basename(latest_video),
            "latest_size_mb": file_size_mb,
            "latest_modified": mod_time
        })
    
    return cameras

def list_streams():
    """List all available camera streams with stable URLs"""
    cameras = discover_streams()
    
    if not cameras:
        print("❌ No camera streams found!")
        return
    
    total_videos = sum(camera['video_count'] for camera in cameras)
    print(f"📹 Found {len(cameras)} cameras with {total_videos} total video files\n")
    
    print("🔗 Stable Camera RTSP Streams:")
    print("=" * 80)
    
    for camera in cameras:
        ip = camera["ip"]
        rtsp_url = camera["rtsp_url"]
        video_count = camera["video_count"]
        latest_file = camera["latest_filename"]
        file_size = camera["latest_size_mb"]
        mod_time = camera["latest_modified"]
        
        print(f"\n📍 {ip}")
        print(f"  🔗 RTSP URL: {rtsp_url}")
        print(f"  📁 Videos: {video_count} files")
        print(f"  🎬 Latest: {latest_file}")
        print(f"  📊 Size: {file_size:.1f} MB | Modified: {mod_time}")
    
    print(f"\n💡 Each camera has a stable RTSP URL that never changes!")
    print(f"   Use camera_manager.py to switch between videos for each camera.")
    print(f"   The RTSP URL stays the same, only the video content changes.")

def search_streams(query):
    """Search for cameras or videos matching a query"""
    cameras = discover_streams()
    matching_cameras = []
    
    query_lower = query.lower()
    for camera in cameras:
        # Check if query matches IP or any video filename
        ip_match = query_lower in camera['ip'].lower()
        video_match = any(query_lower in os.path.basename(video).lower() 
                         for video in camera['video_files'])
        
        if ip_match or video_match:
            matching_cameras.append(camera)
    
    if not matching_cameras:
        print(f"❌ No cameras found matching '{query}'")
        return
    
    print(f"🔍 Found {len(matching_cameras)} cameras matching '{query}':\n")
    
    for camera in matching_cameras:
        ip = camera["ip"]
        rtsp_url = camera["rtsp_url"]
        video_count = camera["video_count"]
        
        print(f"📍 {ip}")
        print(f"  🔗 RTSP: {rtsp_url}")
        print(f"  📁 {video_count} videos available")
        
        # Show matching video files
        matching_videos = [v for v in camera['video_files'] 
                          if query_lower in os.path.basename(v).lower()]
        
        if matching_videos:
            print(f"  🎬 Matching videos:")
            for video in matching_videos[:3]:  # Show first 3 matches
                filename = os.path.basename(video)
                print(f"      • {filename}")
            if len(matching_videos) > 3:
                print(f"      ... and {len(matching_videos) - 3} more")
        
        print()

def test_stream(camera_ip_or_url):
    """Test a specific camera stream"""
    cameras = discover_streams()
    
    if camera_ip_or_url.startswith("rtsp://"):
        # Direct RTSP URL
        rtsp_url = camera_ip_or_url
        print(f"🧪 Testing RTSP stream: {rtsp_url}")
    else:
        # Search by camera IP
        target_camera = None
        for camera in cameras:
            if (camera_ip_or_url.lower() in camera['ip'].lower() or 
                camera_ip_or_url.lower() in camera['clean_ip'].lower()):
                target_camera = camera
                break
        
        if not target_camera:
            print(f"❌ Camera '{camera_ip_or_url}' not found!")
            return
        
        rtsp_url = target_camera['rtsp_url']
        print(f"🧪 Testing camera: {target_camera['ip']}")
        print(f"   RTSP URL: {rtsp_url}")
        print(f"   Videos available: {target_camera['video_count']}")
    
    # Test with ffprobe
    print(f"   Testing connectivity...")
    
    try:
        result = subprocess.run([
            "ffprobe", "-v", "quiet", "-show_streams", "-show_format", 
            "-timeout", "10000000", rtsp_url
        ], capture_output=True, text=True, timeout=15)
        
        if result.returncode == 0:
            print("✅ Camera stream is accessible!")
            
            # Parse basic info
            output = result.stdout
            if "codec_name=h264" in output:
                print("   📹 Video codec: H.264")
            if "width=" in output:
                width = output.split("width=")[1].split("\n")[0]
                height = output.split("height=")[1].split("\n")[0]
                print(f"   📐 Resolution: {width}x{height}")
            
        else:
            print("❌ Camera stream is not accessible!")
            print(f"   Error: {result.stderr}")
            print("   💡 Make sure the RTSP server is running and camera is streaming")
            
    except subprocess.TimeoutExpired:
        print("⏰ Connection timeout - camera may not be streaming")
        print("   💡 Try: python camera_manager.py start <camera_ip>")
    except FileNotFoundError:
        print("❌ ffprobe not found - please install ffmpeg")

def play_stream(camera_ip_or_url):
    """Play a camera stream with ffplay"""
    cameras = discover_streams()
    
    if camera_ip_or_url.startswith("rtsp://"):
        rtsp_url = camera_ip_or_url
        print(f"▶️  Playing: {rtsp_url}")
    else:
        # Find camera
        target_camera = None
        for camera in cameras:
            if (camera_ip_or_url.lower() in camera['ip'].lower() or 
                camera_ip_or_url.lower() in camera['clean_ip'].lower()):
                target_camera = camera
                break
        
        if not target_camera:
            print(f"❌ Camera '{camera_ip_or_url}' not found!")
            return
        
        rtsp_url = target_camera['rtsp_url']
        print(f"▶️  Playing camera: {target_camera['ip']}")
        print(f"   RTSP URL: {rtsp_url}")
    
    try:
        subprocess.run(["ffplay", "-rtsp_transport", "tcp", rtsp_url])
    except KeyboardInterrupt:
        print("\n⏹️  Playback stopped")
    except FileNotFoundError:
        print("❌ ffplay not found - please install ffmpeg")

def show_help():
    """Show usage help"""
    print("""
📹 Camera Stream Browser - Stable RTSP URLs

🔗 Each camera has a permanent RTSP URL that NEVER changes!
   The same URL always works, but you can switch the video content.

Commands:
  python stream_browser.py list                    - List all cameras with stable URLs
  python stream_browser.py search <query>         - Search for cameras/videos  
  python stream_browser.py test <camera_ip>       - Test if a camera stream works
  python stream_browser.py play <camera_ip>       - Play a camera stream
  python stream_browser.py help                   - Show this help

Camera Management:
  python camera_manager.py list                   - Show all cameras and status
  python camera_manager.py videos <camera_ip>     - List all videos for a camera
  python camera_manager.py switch <camera_ip> <#> - Switch to different video
  python camera_manager.py start <camera_ip>      - Start streaming a camera

Examples:
  python stream_browser.py list
  python stream_browser.py search "192.168.1.72"
  python stream_browser.py test 192.168.1.72
  python stream_browser.py play 192.168.1.73
  
  python camera_manager.py videos 192.168.1.72
  python camera_manager.py switch 192.168.1.72 5
  python camera_manager.py start-all

🎯 Stable RTSP URLs (never change):
  📹 Camera 192.168.1.72: rtsp://localhost:8554/192_168_1_72
  📹 Camera 192.168.1.73: rtsp://localhost:8554/192_168_1_73
  📹 Camera 192.168.1.75: rtsp://localhost:8554/192_168_1_75
  📹 Camera 192.168.1.76: rtsp://localhost:8554/192_168_1_76
  📹 Camera 192.168.1.77: rtsp://localhost:8554/192_168_1_77

💡 The magic: Same RTSP URL, different video content!
   Use camera_manager.py to switch between videos while keeping the URL stable.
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