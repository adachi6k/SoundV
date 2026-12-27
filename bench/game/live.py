"""Exercise the 138K RAM player and record its HDMI capture input on Windows."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / 'bench/loader'))
import soundv_load as loader

out = root / 'build/game'
events = [
    (0, 0x01000000), (3, 0x03000000), (4.5, 0x05000003),
    (6, 0x03000002), (7.5, 0x060000bc), (8.7, 0x01000001),
    (11.1, 0x03000001), (13.5, 0x04000090), (15.9, 0x06000177),
    (18.3, 0x02000000), (18.5, 0x03000000), (19, 0x040000e0),
    (19.1, 0x01000000), (20.1, 0x02000000), (21.1, 0x01000000),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('serial')
    parser.add_argument('ffmpeg')
    parser.add_argument('audio', help='DirectShow capture device name')
    args = parser.parse_args()
    image = loader.image(out / 'game.bin')
    cable = loader.Cable(args.serial)
    try:
        cable.connect()
        loader.report(loader.read_status(cable))
        loader.upload(cable, image, 0)
        cmd = [args.ffmpeg, '-hide_banner', '-nostdin', '-loglevel', 'error',
               '-y', '-f', 'dshow', '-sample_rate', '48000', '-channels', '2',
               '-i', 'audio=' + args.audio, '-t', '25', '-c', 'copy', 'capture.wav']
        with subprocess.Popen(cmd, cwd=out) as rec:
            start = time.perf_counter() + 2
            for delay, word in events:
                time.sleep(max(0, start + delay - time.perf_counter()))
                if loader.expect(cable, 4, 4096)[3] != 5:
                    raise RuntimeError('audio not running or FIFO full')
                cable.send(loader.scan(0x55, word))
                print(f'{time.perf_counter()-start:.5f} {word:08x}', flush=True)
            if rec.wait(timeout=12):
                raise RuntimeError('audio capture failed')
        loader.report(loader.expect(cable, 4, 4096))
        cable.send(loader.RESET)
    finally:
        cable.close()


if __name__ == '__main__':
    main()
