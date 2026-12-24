"""Quality check against the reference shorts.
  python check.py videos/SLUG/SLUG.mp4     format, loudness, frozen stretches, black frames, colour + contact sheet
  python check.py still1.png still2.png    colour only"""
import re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageStat
sys.path.insert(0, str(Path(__file__).parent)); from words import ffmpeg
REF = Path(__file__).resolve().parents[1] / "references" / "look"
def colour(im):
    im = im.convert("RGB"); im.thumbnail((900, 900)); v = ImageStat.Stat(im.convert("HSV")).mean; return v[1] / 2.55, v[2] / 2.55
def judge(name, im, lo, hi):
    s, b = colour(im); ok = lo[0] - 5 <= s <= hi[0] + 5 and lo[1] - 6 <= b <= hi[1] + 6
    print(f"{'ok ' if ok else 'FIX'} {name}: saturation {s:.0f}% (references {lo[0]:.0f}-{hi[0]:.0f}), brightness {b:.0f}% ({lo[1]:.0f}-{hi[1]:.0f})")
files = [Path(a) for a in sys.argv[1:]]; video = files[0].suffix == ".mp4"
refs = [colour(Image.open(p)) for p in REF.glob("*-1.jpg" if video else "*-still.jpg")]; lo, hi = [min(r[i] for r in refs) for i in (0, 1)], [max(r[i] for r in refs) for i in (0, 1)]
if not video:
    for f in files: judge(f.name, Image.open(f), lo, hi)
    sys.exit()
f = files[0]; sheet = f.with_name("sheet.jpg")
subprocess.run([ffmpeg(), "-v", "error", "-y", "-threads", "1", "-i", f, "-an", "-vf", "fps=1,scale=162:288,tile=14x5:padding=3", "-frames:v", "1", "-threads", "1", "-q:v", "3", sheet], check=True)
t = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-threads", "2", "-i", f, "-vf", "scale=180:320,crop=180:190:0:0,freezedetect=n=0.002:d=1,blackdetect=d=0.05", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
get = lambda p: float(re.findall(p, t)[-1]); d = re.search(r"Duration: 0+:(\d+):([\d.]+)", t); sec = int(d[1]) * 60 + float(d[2]); L, P = get(r"I:\s+(-[\d.]+) LUFS"), get(r"Peak:\s+(-?[\d.]+) dBFS")
print("ok " if "1080x1920" in t and re.search(r"\b(30|60) fps", t) else "FIX", "1080x1920 at 30 or 60 fps"); print("ok " if 56 <= sec <= 75 else "FIX", f"length {sec:.1f}s"); print("ok " if -15 <= L <= -13 and P <= -.5 else "FIX", f"loudness {L} LUFS, peak {P} dB")
fr, bl = re.findall(r"freeze_start: ([\d.]+)", t), re.findall(r"black_start:([\d.]+)", t); print("FIX frozen at" if fr else "ok  nothing frozen", *fr); print("FIX black at" if bl else "ok  no black frames", *bl)
judge("picture", Image.open(sheet).crop((0, 0, 14 * 165, int(min(5, -(-sec // 14)) * 291))), lo, hi); print("Now look at", sheet)
