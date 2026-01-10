import subprocess
import time
import os
import psutil
import socket
import glob

# List of video folders and RTSP paths
STREAMS = [
    {"folder": "72", "rtsp": "rtsp://localhost:8554/192_168_1_72"},
    {"folder": "73", "rtsp": "rtsp://localhost:8554/192_168_1_73"},
    {"folder": "75", "rtsp": "rtsp://localhost:8554/192_168_1_75"},
    {"folder": "76", "rtsp": "rtsp://localhost:8554/192_168_1_76"},
    {"folder": "77", "rtsp": "rtsp://localhost:8554/192_168_1_77"},
]

def get_videos_from_folder(folder_name):
    """Get all video files from a specific folder, sorted by name"""
    videos_path = f"videos/{folder_name}/*"
    video_files = glob.glob(videos_path)
    # Filter for common video extensions and sort
    video_extensions = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv']
    video_files = [f for f in video_files if any(f.lower().endswith(ext) for ext in video_extensions)]
    return sorted(video_files)

def create_concat_file(video_files, folder_name):
    """Create a concat file for FFmpeg to play videos sequentially"""
    concat_filename = f"concat_{folder_name}.txt"
    with open(concat_filename, 'w') as f:
        for video_file in video_files:
            # Use absolute paths to avoid issues
            abs_path = os.path.abspath(video_file)
            f.write(f"file '{abs_path}'\n")
    return concat_filename

# Download MediaMTX if not present
if not os.path.exists("mediamtx"):
    print("Downloading MediaMTX...")
    subprocess.run([
        "wget", "-q",
        "https://github.com/bluenviron/mediamtx/releases/latest/download/mediamtx_linux_amd64.tar.gz"
    ])
    subprocess.run(["tar", "-xvzf", "mediamtx_linux_amd64.tar.gz"])

# Start MediaMTX RTSP server
print("Starting MediaMTX server...")
rtsp_server = subprocess.Popen(["./mediamtx"])
time.sleep(2)

def detect_transport_protocol(port=8554):
    """Detect if RTSP server is using TCP or UDP on the given port"""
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

# Start FFmpeg pushers for each video folder
ffmpeg_processes = []
concat_files = []

print("\nStarting all RTSP streams...\n")
for stream in STREAMS:
    folder_name = stream["folder"]
    rtsp_url = stream["rtsp"]
    
    # Check if videos folder exists
    videos_folder = f"videos/{folder_name}"
    if not os.path.exists(videos_folder):
        print(f"Warning: Folder {videos_folder} does not exist. Skipping...")
        continue
    
    # Get all videos from the folder
    video_files = get_videos_from_folder(folder_name)
    
    if not video_files:
        print(f"Warning: No video files found in {videos_folder}. Skipping...")
        continue
    
    print(f"Found {len(video_files)} videos in folder {folder_name}")
    print(f"Starting stream: {folder_name} → {rtsp_url}")
    
    # Create concat file for sequential playback
    concat_file = create_concat_file(video_files, folder_name)
    concat_files.append(concat_file)

    # Start FFmpeg with concat demuxer (no loop, plays sequentially then stops)
    p = subprocess.Popen([
        "ffmpeg",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_file,

        # VIDEO TRANSCODE
        "-c:v", "libx264",
        "-profile:v", "baseline",
        "-pix_fmt", "yuv420p",
        "-preset", "veryfast",
        "-tune", "zerolatency",
        "-g", "50",
        "-keyint_min", "50",

        # NO AUDIO (recommended)
        "-an",

        "-f", "rtsp",
        "-rtsp_transport", "tcp",
        rtsp_url
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    ffmpeg_processes.append(p)
    time.sleep(1)  # Give time for connection to establish

# Detect the actual transport protocol being used
transport_protocol = detect_transport_protocol(8554)

print("\nRTSP streams are live:")
for stream in STREAMS:
    folder_name = stream["folder"]
    videos_folder = f"videos/{folder_name}"
    if os.path.exists(videos_folder):
        video_count = len(get_videos_from_folder(folder_name))
        print(f"  🎥 Folder {folder_name} ({video_count} videos) → {stream['rtsp']} (Protocol: RTSP over {transport_protocol})")

print(f"\nTransport Protocol Detected: {transport_protocol}")
print("Note: Streams will stop automatically when all videos in each folder are finished.")
print("Press CTRL+C to stop early.")

# Monitor FFmpeg processes and wait for completion
try:
    while ffmpeg_processes:
        # Check which processes are still running
        running_processes = []
        for i, p in enumerate(ffmpeg_processes):
            if p.poll() is None:  # Process is still running
                running_processes.append(p)
            else:
                # Process finished
                folder_name = STREAMS[i]["folder"]
                print(f"Stream for folder {folder_name} has finished all videos.")
        
        ffmpeg_processes = running_processes
        
        if not ffmpeg_processes:
            print("All streams have finished playing their videos.")
            break
        
        time.sleep(2)  # Check every 2 seconds

except KeyboardInterrupt:
    print("Stopping streams...")

    for p in ffmpeg_processes:
        p.terminate()

# Cleanup concat files
for concat_file in concat_files:
    try:
        os.remove(concat_file)
    except:
        pass

rtsp_server.terminate()
