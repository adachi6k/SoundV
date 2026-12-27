"""Local preview with decoded backgrounds and full-length host reference PCM."""
import base64
import io
import json
from pathlib import Path
import struct
import sys
import subprocess
import wave

out = Path(sys.argv[1] if len(sys.argv)>1 else "build/hdmi")
# 858 x 525 at 27 MHz gives exactly 800.8 audio frames per video frame.
commands = "".join(f"{m}\n" * 96096 for m in (1, 2, 4, 8, 7))
words = subprocess.check_output(["build/screen/combo.ref"], input=commands, text=True)
audio = b"".join(struct.pack("<I", int(w, 16)) for w in words.split())
stream = io.BytesIO()
with wave.open(stream, "wb") as f:
    f.setparams((2, 2, 48000, 0, "NONE", ""))
    f.writeframes(audio)
peaks = []
for i in range(600):
    begin, end = i * 4004 // 5, (i + 1) * 4004 // 5
    block = struct.unpack(f"<{2*(end-begin)}h", audio[begin*4:end*4])
    peaks.append([max(map(abs, block[n::2])) >> 7 for n in (0, 1)])


def encode(data):
    return base64.b64encode(data).decode("ascii")


pictures = [encode((out / f"scene{i}.png").read_bytes()) for i in range(5)]
html = """<!doctype html><html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SoundV HDMI demo</title>
<style>
body{background:#040b14;color:#98b8ce;text-align:center;font:15px sans-serif;margin:5vh auto}
canvas,audio{width:min(96vw,720px);display:block;margin:auto}canvas{aspect-ratio:4/3}
</style>
<canvas width="720" height="480" aria-label="SoundV 音源と左右のピーク"></canvas>
<audio controls loop src="data:audio/wav;base64,WAV"></audio>
<p>HDMI 復号画像と参照 C 音声によるプレビュー　｜　小音量で再生してください</p>
<script>
const audio=document.querySelector('audio'), ctx=document.querySelector('canvas').getContext('2d');
const images=PICTURES.map(data=>{const img=new Image(); img.src='data:image/png;base64,'+data; return img});
const peaks=PEAKS;
audio.volume=0.18;
function draw(){
  const frame=Math.min(599,Math.floor(audio.currentTime*60000/1001));
  ctx.drawImage(images[Math.floor(frame/120)],0,0);
  for(let ch=0;ch<2;ch++) for(let i=0;i<28;i++){
    ctx.fillStyle=i*4<peaks[frame][ch]?(i>=24?'#ffae55':'#39e6be'):'#1c344b';
    ctx.fillRect(152+i*16,336+ch*40,13,24);
  }
  ctx.fillStyle='#081424'; ctx.fillRect(104,420,480,12);
  ctx.fillStyle='#39e6be'; ctx.fillRect(104,420,4*(frame%120),12);
  requestAnimationFrame(draw);
}
Promise.all(images.map(img=>img.decode())).then(draw);
</script></html>"""
(out / "preview.html").write_text(html.replace("PEAKS", json.dumps(peaks))
                                 .replace("PICTURES", json.dumps(pictures))
                                 .replace("WAV", encode(stream.getvalue()), 1))
