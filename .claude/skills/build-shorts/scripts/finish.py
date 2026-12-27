"""Captions + sound + final MP4.
  python finish.py videos/SLUG --clip picture.mp4        python finish.py videos/SLUG --frames DIR
Reads words.json, voiceover.*, sfx-auto.json (from scene.py) and sound.json: {"music": "cinematic-1", "music_db": -27, "ambience": "amb-garden-1", "caption_y": 1395, "sfx": [{"name": "riser", "t": 3.2, "gain": -3}]}"""
import argparse, json, random, re, shutil, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).parent)); from words import ffmpeg, ROOT
FPS, POP = 30, (.70, .93, 1.08, 1.02, 1.0)
PEAK = {"whoosh": -13, "impact": -6, "riser": -13, "thud": -7, "rock": -9, "dirt": -12, "wood": -10, "metal": -11, "splash": -10, "pop": -15, "engine": -17, "glass": -11, "thunder": -12, "car": -15, "drip": -15}  # loudest point of each effect, dBFS
def loudest(p, _c={}):
    if p not in _c:
        t = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", str(p), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        _c[p] = float(re.search(r"max_volume: (-?[\d.]+)", t)[1])
    return _c[p]
def pill(word, hi, scale, y, size=(1080, 1920)):
    S = 2; f = ImageFont.truetype(str(ROOT / "assets/fonts/Poppins-ExtraBold.ttf"), 1); px = 71 * scale; txt = word.upper()
    w = lambda p: ImageFont.truetype(f.path, round(p * S)).getlength(txt) / S
    if w(71) > 900: px *= 900 / w(71)
    f = ImageFont.truetype(f.path, round(px * S)); tw = f.getlength(txt) / S; bw, bh = tw + 34 * scale, 75 * scale; W, H = round(bw + 24), round(bh + 24)
    im = Image.new("RGBA", (W * S, H * S)); d = ImageDraw.Draw(im); x0, y0 = (W - bw) / 2, (H - bh) / 2
    d.rounded_rectangle([x0 * S, y0 * S, (x0 + bw) * S, (y0 + bh) * S], 19 * scale * S, fill=(253, 222, 17, 255) if hi else (37, 35, 38, 246))
    cap = f.getbbox("H"); d.text((W * S / 2 - f.getlength(txt) / 2, H * S / 2 - (cap[1] + cap[3]) / 2), txt, font=f, fill=(16, 15, 14, 255) if hi else (255, 255, 255, 255))
    im = im.resize((W, H), Image.LANCZOS); return im, (round((size[0] - W) / 2), round(y - H / 2))
def captions(words, y, n, out):
    """One small PNG strip per frame, identical frames are shared through the concat list."""
    out.mkdir(parents=True, exist_ok=True); top = round(y - 65); cache = {}; lines = []; j = -1
    def strip(key, im=None, pos=(0, 0)):
        p = out / f"{len(cache):05d}.png"; c = Image.new("RGBA", (1080, 130)); 
        if im: c.alpha_composite(im, (max(0, pos[0]), pos[1] - top))
        c.save(p); cache[key] = p; return p
    for i in range(n):
        t = i / FPS
        while j + 1 < len(words) and words[j + 1]["s"] <= t + .5 / FPS: j += 1
        w = words[j] if j >= 0 and t < words[j]["e"] else None; age = (i - round(w["s"] * FPS)) * 30 // FPS if w else 0; sc = POP[min(max(age, 0), 4)]
        key = (w["w"], w["hi"], sc) if w else None; p = cache.get(key) or strip(key, *(pill(w["w"], w["hi"], sc, y) if w else ())); lines.append(f"file '{p.name}'\nduration {1 / FPS:.6f}")
    (out / "list.txt").write_text("\n".join(lines) + f"\nfile '{p.name}'\n"); return out / "list.txt", top
def pick(name, seed):
    c = [p for p in sorted((ROOT / "assets/sfx").glob(f"{name}*")) if p.suffix in (".mp3", ".wav", ".ogg", ".flac") and re.fullmatch(re.escape(name) + r"(-\d+)?", p.stem)]
    return random.Random(seed).choice(c) if c else None
def mix(v, cfg, dur, out):
    """Voice on top; music and ambience duck under it; every effect sits on its picture event; -14 LUFS."""
    voice = next(p for p in sorted(v.iterdir()) if p.stem == "voiceover" and p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg")); ins, flt, tags = ["-i", str(voice)], [], []
    flt.append("[0:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=70,loudnorm=I=-15:TP=-2:LRA=7,aresample=48000,asplit=2[v][key]"); n = 1; bed = []
    for kind, folder, db in (("music", "music", cfg.get("music_db", -27)), ("ambience", "sfx", cfg.get("ambience_db", -34))):
        if cfg.get(kind):
            p = ROOT / "assets" / folder / cfg[kind]; p = next((q for q in p.parent.glob(p.name + ".*") if q.suffix in (".mp3", ".wav", ".ogg")), p)
            if not p.exists(): raise SystemExit(f"missing {p}")
            ins += ["-stream_loop", "-1", "-i", str(p)]; flt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,atrim={cfg.get(kind + '_from', 0)}:{cfg.get(kind + '_from', 0) + dur},asetpts=PTS-STARTPTS,loudnorm=I={db}:TP=-6:LRA=9,aresample=48000,afade=t=in:d=0.4,afade=t=out:st={dur - 1.2}:d=1.2[b{n}]"); bed.append(f"[b{n}]"); n += 1
    auto = v / "sfx-auto.json"; ev = (json.loads(auto.read_text()) if auto.exists() else []) + cfg.get("sfx", []); used, last = 0, {}
    for i, e in enumerate(sorted(ev, key=lambda e: e["t"])):
        base = e["name"].split("-")[0]
        if e["t"] - last.get(base, -9) < .12 or e["t"] >= dur: continue
        p = pick(e["name"], i)
        if not p: print("no sound file for", e["name"]); continue
        last[base] = e["t"]; used += 1; ln = e.get("len", 9 if base in ("riser", "engine") else 3.2); ins += ["-i", str(p)]
        flt.append(f"[{n}:a]aresample=48000,aformat=channel_layouts=stereo,silenceremove=start_periods=1:start_threshold=-42dB,atrim=0:{ln},volume={PEAK.get(base, -12) - loudest(p) + e.get('gain', 0):.1f}dB,afade=t=out:st={max(0.1, ln - 0.5)}:d=0.5,adelay={round(max(0, e['t'] - e.get('lead', .05)) * 1000)}:all=1[s{n}]"); tags.append(f"[s{n}]"); n += 1
    if bed: flt.append("".join(bed) + f"amix=inputs={len(bed)}:normalize=0[bed];[bed][key]sidechaincompress=threshold=0.03:ratio=4:attack=25:release=350[duck]"); tags.append("[duck]")
    else: flt.append("[key]anullsink")
    flt.append("[v]" + "".join(tags) + f"amix=inputs={len(tags) + 1}:normalize=0:duration=longest,apad,atrim=0:{dur},loudnorm=I=-14:TP={cfg.get('tp', -1)}:LRA=7,aresample=48000[out]")
    # Windows allows 32k characters per command: the filter goes in a file and paths are short
    fs = v / "mix-filter.txt"; fs.write_text(";\n".join(flt), encoding="utf-8"); rel = lambda x: Path(x).resolve().relative_to(ROOT).as_posix(); ins = [rel(x) if i and ins[i - 1] == "-i" else x for i, x in enumerate(ins)]
    subprocess.run([ffmpeg(), "-v", "error", "-y", *ins, "-filter_complex_script", rel(fs), "-map", "[out]", "-c:a", "pcm_s16le", rel(out)], check=True, cwd=ROOT); fs.unlink(); print("mixed", used, "effects")
def main():
    a = argparse.ArgumentParser(); a.add_argument("video"); a.add_argument("--clip"); a.add_argument("--frames"); a.add_argument("--audio-only", action="store_true"); a.add_argument("--out"); a.add_argument("--fps", type=int, default=30); a.add_argument("--swap", help="folder with NNNNN.png frames (counted from 1) that replace those in the clip"); a = a.parse_args(); global FPS; FPS = a.fps
    v = Path(a.video); words = json.loads((v / "words.json").read_text(encoding="utf-8")); s = v / "sound.json"; cfg = json.loads(s.read_text()) if s.exists() else {}
    dur = round(words[-1]["e"] + .6, 2); n = round(dur * FPS); wav = v / "mix.wav"; mix(v, cfg, dur, wav)
    if a.audio_only: return
    lst, top = captions(words, cfg.get("caption_y", 1395), n, v / "captions"); ff = ffmpeg(); full = shutil.which("ffmpeg")
    enc = ["-c:v", "libx264", "-crf", "16", "-preset", "slow"] if full else ["-c:v", "h264_mf", "-b:v", "14M"]; pic = ["-i", a.clip] if a.clip else ["-framerate", str(FPS), "-start_number", "1", "-i", str(Path(a.frames) / "%05d.png")]
    out = Path(a.out or v / f"{v.name}.mp4"); swap = {int(p.stem): p for p in sorted(Path(a.swap).rglob("*.png"))} if a.swap else {}; sw, last = "", "p"
    for i, (f, p) in enumerate(swap.items()): sw += f";[{3 + i}:v]format=yuv420p[w{i}];[{last}][w{i}]overlay=eof_action=repeat:format=yuv420:enable='eq(n,{f - 1})'[q{i}]"; last = f"q{i}"
    if swap: print("swapped frames", *swap)
    # settb/setpts: joined pieces carry slightly uneven times, which dropped frames and shifted --swap; count frames instead
    subprocess.run([ff, "-v", "error", "-y", *pic, "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(wav), *[x for p in swap.values() for x in ("-i", str(p))], "-filter_complex", f"[0:v]settb=1/{FPS},setpts=N,scale=1080:1920:flags=lanczos,fps={FPS}[p]{sw};[1:v]fps={FPS},format=rgba[c];[{last}][c]overlay=0:{top}:eof_action=pass,format=yuv420p[o]", "-map", "[o]", "-map", "2:a", *enc, "-c:a", "aac", "-b:a", "256k", "-t", str(dur), "-movflags", "+faststart", str(out)], check=True); print("wrote", out)
if __name__ == "__main__": main()
