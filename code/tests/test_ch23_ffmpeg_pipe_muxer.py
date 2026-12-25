"""ffmpeg is never started: subprocess.Popen is replaced by a recorder."""
import subprocess

import pytest

from conftest import load_listing


@pytest.fixture
def launched(monkeypatch):
    mod = load_listing("ch23/ffmpeg_pipe_muxer.py")
    seen = {}

    def fake_popen(cmd, **kw):
        seen["cmd"], seen["kw"] = cmd, kw
        return "PROCESS"

    monkeypatch.setattr(mod.subprocess, "Popen", fake_popen)
    return mod, seen


def value_after(cmd, flag):
    return cmd[cmd.index(flag) + 1]


def test_defaults_build_expected_command(launched):
    mod, seen = launched
    assert mod.launch_ffmpeg_pipe_muxer("out.mp4") == "PROCESS"
    cmd = seen["cmd"]
    assert cmd[0] == "ffmpeg" and cmd[-1] == "out.mp4"
    assert value_after(cmd, "-s") == "1920x1080"
    assert value_after(cmd, "-r") == "30"
    assert value_after(cmd, "-i") == "pipe:0"
    assert value_after(cmd, "-f") == "rawvideo"
    assert "+faststart" in cmd and "libx264" in cmd and "yuv420p" in cmd
    # input pixel format precedes -i, output pixel format follows it
    pix = [i for i, a in enumerate(cmd) if a == "-pix_fmt"]
    assert cmd[pix[0] + 1] == "rgb24" and pix[0] < cmd.index("-i") < pix[1]


def test_custom_geometry_and_pipes(launched):
    mod, seen = launched
    mod.launch_ffmpeg_pipe_muxer("o.mp4", width=640, height=360, fps=12)
    assert value_after(seen["cmd"], "-s") == "640x360"
    assert value_after(seen["cmd"], "-r") == "12"
    kw = seen["kw"]
    assert kw["stdin"] == subprocess.PIPE and kw["stderr"] == subprocess.PIPE
    assert kw["stdout"] == subprocess.DEVNULL
    assert kw["bufsize"] == 10 * 1024 * 1024
