import subprocess
import time
import os
import psutil
import socket

# List of input videos and RTSP paths
STREAMS = [
    {"video": "72.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_72"},
    {"video": "73.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_73"},
    # {"video": "74.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_74"},
    {"video": "75.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_75"},
    {"video": "76.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_76"},
    {"video": "77.mp4", "rtsp": "rtsp://localhost:8554/192_168_1_77"},
]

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

# Start FFmpeg pushers for each video
ffmpeg_processes = []

print("\nStarting all RTSP streams...\n")
for stream in STREAMS:
    video = stream["video"]
    rtsp_url = stream["rtsp"]

    print(f"Starting stream: {video} → {rtsp_url}")

    # p = subprocess.Popen([
    #     "ffmpeg", "-re", "-stream_loop", "-1",
    #     "-i", video,
    #     "-c", "copy", "-f", "rtsp", rtsp_url
    # ])

    p = subprocess.Popen([
        "ffmpeg",
        "-re", "-stream_loop", "-1",
        "-i", video,

        # VIDEO TRANSCODE (THIS IS THE FIX)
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
    ])


    ffmpeg_processes.append(p)
    time.sleep(1)  # Give time for connection to establish

# Detect the actual transport protocol being used
transport_protocol = detect_transport_protocol(8554)

print("\nRTSP streams are live:")
for stream in STREAMS:
    print(f"  🎥 {stream['video']} → {stream['rtsp']} (Protocol: RTSP over {transport_protocol})")

print(f"\nTransport Protocol Detected: {transport_protocol}")
print("Press CTRL+C to stop.")

# Wait for all FFmpeg processes
try:
    for p in ffmpeg_processes:
        p.wait()
except KeyboardInterrupt:
    print("Stopping streams...")

    for p in ffmpeg_processes:
        p.terminate()

    rtsp_server.terminate()
