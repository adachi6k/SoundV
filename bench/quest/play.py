"""Windows D2XX controller for the Starfall Pass bitstream only."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "bench/loader"))
import soundv_load as loader

out = root / "build/quest"
keys = {"a": 1, "d": 2, "j": 4, "k": 8, "t": 16, "r": 32}


def send(cable, key):
    cable.send(loader.scan(0x55, keys.get(key, 0)))


def keyboard(cable):
    import msvcrt

    print("A/D move | J slash | K jump | T gate | R auto | Q quit")
    while True:
        key = msvcrt.getwch().lower()
        if key == "q":
            return
        if key in keys:
            send(cable, key)
            time.sleep(.16)
            send(cable, "")
            time.sleep(.07)


def capture(cable, ffmpeg, device):
    ff = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    cmd = ff + ["-use_wallclock_as_timestamps", "1", "-f", "dshow", "-use_video_device_timestamps", "false", "-rtbufsize", "128M", "-video_size", "720x480",
                "-framerate", "60", "-vcodec", "mjpeg", "-sample_rate", "48000",
                "-channels", "2", "-i", device, "-t", "21", "-c", "copy", "live.mkv"]
    with subprocess.Popen(cmd, cwd=out) as rec:
        start = time.perf_counter()
        for t, key in [(2,"t"), (3,"d"), (3.55,"j"), (4.1,"k"), (4.4,"d"),
                       (5,"t"), (6,"j"), (7,"t"), (8,"r")]:
            time.sleep(max(0, start+t-time.perf_counter()))
            if rec.poll() is not None:
                raise RuntimeError("capture stopped")
            send(cable, key)
            time.sleep(.45 if key=="d" else .18)
            send(cable, "")
            print(t, key, flush=True)
        if rec.wait(timeout=26):
            raise RuntimeError("recording failed")
    subprocess.run(ff+["-i", "live.mkv", "-map", "0:a:0", "-c:a", "pcm_s16le",
                       "live.wav", "-map", "0:v:0", "-vf", "fps=5,scale=180:120:flags=area",
                       "-pix_fmt", "rgb24", "-f", "rawvideo", "live.rgb",
                       "-ss", "3", "-frames:v", "1", "live.png",
                       "-ss", "6", "-frames:v", "1", "gate.png",
                       "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                       "-crf", "17", "-c:a", "aac", "-b:a", "192k", "-movflags",
                       "+faststart", "live.mp4"], cwd=out, check=True, timeout=60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("serial")
    parser.add_argument("--route", default="run-out", help="verified build directory under build/quest")
    parser.add_argument("--load", action="store_true")
    parser.add_argument("--capture", nargs=2, metavar=("FFMPEG", "DEVICE"))
    parser.add_argument("--auto", action="store_true")
    args = parser.parse_args()
    code = int((out / args.route / "usercode").read_text(), 16)
    cable = loader.Cable(args.serial)
    try:
        cable.connect()
        if cable.code(0x13) != code:
            raise RuntimeError("expected the matching quest bitstream")
        cable.send(loader.ir(0x43))
        loader.report(loader.read_status(cable))
        if args.load:
            loader.upload(cable, loader.image(root / "build/game/game.bin"), 0)
            time.sleep(1)
        if loader.expect(cable, 4, 4096)[3] != 5:
            raise RuntimeError("audio not running")
        try:
            if args.capture:
                capture(cable, *args.capture)
            elif not args.auto:
                keyboard(cable)
        finally:
            send(cable, "r")
            time.sleep(.2)
            send(cable, "")
        loader.report(loader.expect(cable, 4, 4096))
        cable.send(loader.RESET)
    finally:
        cable.close()


if __name__ == "__main__":
    main()
