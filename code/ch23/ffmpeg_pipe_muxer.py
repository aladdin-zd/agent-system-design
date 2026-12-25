import subprocess
import os
import sys

def launch_ffmpeg_pipe_muxer(output_mp4: str, width: int = 1920, height: int = 1080, fps: int = 30):
    """
    Spawns an ffmpeg subprocess reading raw RGB24 frames from stdin.
    This function itself writes no intermediate image files to disk.
    """
    cmd = [
        "ffmpeg",
        "-y",                       # Overwrite output
        "-loglevel", "error",       # Keep stderr short: nothing drains that pipe here
        "-f", "rawvideo",           # Input format is raw uncompressed video
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",  # Resolution
        "-pix_fmt", "rgb24",        # 3 bytes per pixel
        "-r", str(fps),             # Input frame rate
        "-i", "pipe:0",             # Read frames directly from stdin (pipe:0)
        "-c:v", "libx264",          # Encode to standard H.264
        "-preset", "veryfast",      # Favors encoding speed
        "-crf", "20",               # High quality
        "-pix_fmt", "yuv420p",      # Broad compatibility with mobile/browsers
        "-movflags", "+faststart",  # Web-optimized MP4 header placement
        output_mp4
    ]

    # Spawn with standard pipes
    process = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        bufsize=10 * 1024 * 1024    # 10 MB pipe buffer to reduce backpressure stalls
    )
    return process
