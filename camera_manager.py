#!/usr/bin/env python3
"""
Camera Stream Manager
Manage stable RTSP streams for cameras and switch between video files
"""

import os
import glob
import subprocess
import sys
import json
import signal
from datetime import datetime

try:
    from config import VIDEO_BASE_DIR, RTSP_SERVER_HOST, RTSP_SERVER_PORT, SUPPORTED_EXTENSIONS
except ImportError:
    VIDEO_BASE_DIR = "/media/2TB/rtsp"
    RTSP_SERVER_HOST = "localhost"
    RTSP_SERVER_PORT = 8554
    SUPPORTED_EXTENSIONS = [".mp4", ".avi", ".mkv", ".mov"]

class CameraStreamManager:
    def __init__(self):
        self.cameras = {}
        self.ffmpeg_processes = {}
        self.discover_cameras()
    
    def discover_cameras(self):
        """Discover all camera directories and their videos"""
        if not os.path.exists(VIDEO_BASE_DIR):
            print(f"❌ Base directory {VIDEO_BASE_DIR} does not exist!")
            return
        
        ip_dirs = [d for d in os.listdir(VIDEO_BASE_DIR) 
                  if os.path.isdir(os.path.join(VIDEO_BASE_DIR, d))]
        ip_dirs.sort()
        
        for ip_dir in ip_dirs:
            ip_path = os.path.join(VIDEO_BASE_DIR, ip_dir)
            
            # Get all video files
            video_files = []
            for ext in SUPPORTED_EXTENSIONS:
                video_files.extend(glob.glob(os.path.join(ip_path, f"*{ext}")))
            
            if not video_files:
                continue
                
            video_files.sort()
            
            clean_ip = ip_dir.replace(".", "_").replace("-", "_")
            rtsp_url = f"rtsp://{RTSP_SERVER_HOST}:{RTSP_SERVER_PORT}/{clean_ip}"
            
            self.cameras[ip_dir] = {
                "ip": ip_dir,
                "clean_ip": clean_ip,
                "rtsp_url": rtsp_url,
                "video_files": video_files,
                "current_video_index": len(video_files) - 1,  # Start with latest
                "current_video": video_files[-1],
                "ffmpeg_process": None
            }
        
        print(f"📹 Discovered {len(self.cameras)} cameras")
    
    def list_cameras(self):
        """List all cameras and their current status"""
        if not self.cameras:
            print("❌ No cameras found!")
            return
        
        print("📹 Camera Stream Status:")
        print("=" * 80)
        
        for ip, camera in self.cameras.items():
            video_count = len(camera["video_files"])
            current_index = camera["current_video_index"]
            current_file = os.path.basename(camera["current_video"])
            process_status = "🟢 Running" if self.is_camera_streaming(ip) else "🔴 Stopped"
            
            print(f"\n📍 {ip}")
            print(f"  Status: {process_status}")
            print(f"  RTSP URL: {camera['rtsp_url']}")
            print(f"  Videos: {video_count} files available")
            print(f"  Current: [{current_index + 1}/{video_count}] {current_file}")
    
    def list_camera_videos(self, camera_ip):
        """List all videos for a specific camera"""
        if camera_ip not in self.cameras:
            print(f"❌ Camera {camera_ip} not found!")
            return
        
        camera = self.cameras[camera_ip]
        video_files = camera["video_files"]
        current_index = camera["current_video_index"]
        
        print(f"📹 Videos for camera {camera_ip}:")
        print("=" * 80)
        
        for i, video_file in enumerate(video_files):
            filename = os.path.basename(video_file)
            status = "▶️ CURRENT" if i == current_index else "  "
            file_size = os.path.getsize(video_file) / (1024 * 1024)  # MB
            mod_time = datetime.fromtimestamp(os.path.getmtime(video_file))
            
            print(f"[{i+1:3d}] {status} {filename}")
            print(f"       Size: {file_size:.1f} MB | Modified: {mod_time.strftime('%Y-%m-%d %H:%M')}")
    
    def switch_camera_video(self, camera_ip, video_index=None, video_name=None):
        """Switch the video being streamed for a camera"""
        if camera_ip not in self.cameras:
            print(f"❌ Camera {camera_ip} not found!")
            return False
        
        camera = self.cameras[camera_ip]
        video_files = camera["video_files"]
        
        # Find the target video
        if video_index is not None:
            if 1 <= video_index <= len(video_files):
                target_index = video_index - 1  # Convert to 0-based index
            else:
                print(f"❌ Invalid video index! Must be between 1 and {len(video_files)}")
                return False
        elif video_name is not None:
            # Search by filename
            target_index = None
            for i, video_file in enumerate(video_files):
                filename = os.path.basename(video_file)
                if video_name.lower() in filename.lower():
                    target_index = i
                    break
            
            if target_index is None:
                print(f"❌ Video matching '{video_name}' not found!")
                return False
        else:
            print("❌ Must specify either video_index or video_name!")
            return False
        
        target_video = video_files[target_index]
        
        if target_index == camera["current_video_index"]:
            print(f"✅ Camera {camera_ip} is already streaming this video")
            return True
        
        print(f"🔄 Switching camera {camera_ip} to video [{target_index + 1}]:")
        print(f"   From: {os.path.basename(camera['current_video'])}")
        print(f"   To:   {os.path.basename(target_video)}")
        
        # Stop current stream if running
        if self.is_camera_streaming(camera_ip):
            self.stop_camera_stream(camera_ip)
        
        # Update camera configuration
        camera["current_video_index"] = target_index
        camera["current_video"] = target_video
        
        # Start new stream
        if self.start_camera_stream(camera_ip):
            print(f"✅ Successfully switched camera {camera_ip} to new video")
            return True
        else:
            print(f"❌ Failed to start stream for camera {camera_ip}")
            return False
    
    def start_camera_stream(self, camera_ip):
        """Start streaming for a specific camera"""
        if camera_ip not in self.cameras:
            print(f"❌ Camera {camera_ip} not found!")
            return False
        
        camera = self.cameras[camera_ip]
        
        if self.is_camera_streaming(camera_ip):
            print(f"⚠️ Camera {camera_ip} is already streaming")
            return True
        
        video_file = camera["current_video"]
        rtsp_url = camera["rtsp_url"]
        
        if not os.path.exists(video_file):
            print(f"❌ Video file not found: {video_file}")
            return False
        
        # Create FFmpeg command
        ffmpeg_cmd = [
            "ffmpeg", "-y",  # -y to overwrite output
            "-re", "-stream_loop", "-1",
            "-i", video_file,
            "-c:v", "libx264",
            "-profile:v", "baseline",
            "-pix_fmt", "yuv420p",
            "-preset", "veryfast",
            "-tune", "zerolatency",
            "-g", "50",
            "-keyint_min", "50",
            "-an",  # No audio
            "-f", "rtsp",
            "-rtsp_transport", "tcp",
            rtsp_url
        ]
        
        try:
            process = subprocess.Popen(
                ffmpeg_cmd, 
                stdout=subprocess.DEVNULL, 
                stderr=subprocess.DEVNULL
            )
            
            camera["ffmpeg_process"] = process
            print(f"🟢 Started streaming camera {camera_ip}")
            print(f"   Video: {os.path.basename(video_file)}")
            print(f"   RTSP: {rtsp_url}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to start camera {camera_ip}: {e}")
            return False
    
    def stop_camera_stream(self, camera_ip):
        """Stop streaming for a specific camera"""
        if camera_ip not in self.cameras:
            print(f"❌ Camera {camera_ip} not found!")
            return False
        
        camera = self.cameras[camera_ip]
        
        if not self.is_camera_streaming(camera_ip):
            print(f"⚠️ Camera {camera_ip} is not currently streaming")
            return True
        
        try:
            process = camera["ffmpeg_process"]
            process.terminate()
            process.wait(timeout=5)
            camera["ffmpeg_process"] = None
            print(f"🔴 Stopped streaming camera {camera_ip}")
            return True
            
        except subprocess.TimeoutExpired:
            # Force kill if terminate doesn't work
            process.kill()
            camera["ffmpeg_process"] = None
            print(f"🔴 Force stopped camera {camera_ip}")
            return True
            
        except Exception as e:
            print(f"❌ Error stopping camera {camera_ip}: {e}")
            return False
    
    def is_camera_streaming(self, camera_ip):
        """Check if a camera is currently streaming"""
        if camera_ip not in self.cameras:
            return False
        
        process = self.cameras[camera_ip]["ffmpeg_process"]
        if process is None:
            return False
        
        # Check if process is still running
        return process.poll() is None
    
    def start_all_cameras(self):
        """Start streaming for all cameras"""
        print("🚀 Starting all camera streams...")
        
        success_count = 0
        for camera_ip in self.cameras:
            if self.start_camera_stream(camera_ip):
                success_count += 1
        
        print(f"✅ Started {success_count}/{len(self.cameras)} camera streams")
    
    def stop_all_cameras(self):
        """Stop streaming for all cameras"""
        print("🛑 Stopping all camera streams...")
        
        for camera_ip in self.cameras:
            self.stop_camera_stream(camera_ip)
        
        print("✅ All camera streams stopped")

def show_help():
    """Show usage help"""
    print("""
📹 Camera Stream Manager - Usage:

Commands:
  python camera_manager.py list                           - List all cameras and status
  python camera_manager.py videos <camera_ip>             - List videos for a camera
  python camera_manager.py switch <camera_ip> <index>     - Switch to video by index
  python camera_manager.py switch <camera_ip> <name>      - Switch to video by name
  python camera_manager.py start <camera_ip>              - Start streaming a camera
  python camera_manager.py stop <camera_ip>               - Stop streaming a camera
  python camera_manager.py start-all                      - Start all cameras
  python camera_manager.py stop-all                       - Stop all cameras
  python camera_manager.py help                           - Show this help

Examples:
  python camera_manager.py list
  python camera_manager.py videos 192.168.1.72
  python camera_manager.py switch 192.168.1.72 1
  python camera_manager.py switch 192.168.1.72 "20251215135108"
  python camera_manager.py start 192.168.1.72
  python camera_manager.py stop-all

Camera URLs are stable and never change:
  📹 192.168.1.72: rtsp://localhost:8554/192_168_1_72
  📹 192.168.1.73: rtsp://localhost:8554/192_168_1_73
  📹 192.168.1.75: rtsp://localhost:8554/192_168_1_75

The video content can be switched while keeping the same RTSP URL!
""")

def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    manager = CameraStreamManager()
    command = sys.argv[1].lower()
    
    if command == "list":
        manager.list_cameras()
    
    elif command == "videos" and len(sys.argv) > 2:
        camera_ip = sys.argv[2]
        manager.list_camera_videos(camera_ip)
    
    elif command == "switch" and len(sys.argv) > 3:
        camera_ip = sys.argv[2]
        target = sys.argv[3]
        
        # Check if target is a number (index) or string (name)
        try:
            video_index = int(target)
            manager.switch_camera_video(camera_ip, video_index=video_index)
        except ValueError:
            manager.switch_camera_video(camera_ip, video_name=target)
    
    elif command == "start" and len(sys.argv) > 2:
        camera_ip = sys.argv[2]
        manager.start_camera_stream(camera_ip)
    
    elif command == "stop" and len(sys.argv) > 2:
        camera_ip = sys.argv[2]
        manager.stop_camera_stream(camera_ip)
    
    elif command == "start-all":
        manager.start_all_cameras()
    
    elif command == "stop-all":
        manager.stop_all_cameras()
    
    elif command == "help":
        show_help()
    
    else:
        print("❌ Invalid command!")
        show_help()

if __name__ == "__main__":
    main()