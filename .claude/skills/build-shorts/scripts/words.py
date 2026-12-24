"""Exact time of every spoken word:  python words.py videos/SLUG   (needs voiceover.* and script.txt) -> words.json
Whisper supplies the timing; script.txt supplies the spelling, so names and numbers are always written as scripted.
Words marked *like this* in script.txt become yellow captions."""
import difflib, json, os, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
def ffmpeg():
    if shutil.which("ffmpeg"): return "ffmpeg"
    hits = sorted(Path(os.environ.get("LOCALAPPDATA", "")).glob("CapCut/Apps/*/ffmpeg.exe"))
    if hits: return str(hits[-1])
    raise SystemExit("ffmpeg not found")
LAG = .05  # whisper marks words slightly early (measured against the reference shorts)
norm = lambda s: re.sub(r"[^\w]", "", s.lower())
def main(v):
    v = Path(v); audio = next(p for p in sorted(v.iterdir()) if p.stem == "voiceover" and p.suffix.lower() in (".mp3", ".wav", ".m4a", ".ogg"))
    wav = v / "voice16k.wav"; subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", audio, "-ac", "1", "-ar", "16000", wav], check=True)
    exe = next((ROOT / "tools/whisper").rglob("whisper-cli.exe"))
    subprocess.run([exe, "-m", ROOT / "tools/whisper/ggml-base.en.bin", "-f", wav, "-ojf", "-of", v / "whisper", "-t", "3", "-np", "-ml", "1", "-sow"], check=True, stdout=subprocess.DEVNULL)
    heard = [(s["text"].strip(), s["offsets"]["from"] / 1000 + LAG, s["offsets"]["to"] / 1000 + LAG) for s in json.loads((v / "whisper.json").read_text(encoding="utf-8", errors="replace"))["transcription"] if norm(s["text"])]
    script = [w for w in re.sub(r"\[[^\]]*\]", " ", (v / "script.txt").read_text(encoding="utf-8")).split() if norm(w)]
    out = [None] * len(script); m = difflib.SequenceMatcher(None, [norm(w) for w in script], [norm(h[0]) for h in heard], autojunk=False)
    for tag, a, b, c, d in m.get_opcodes():
        if b == a: continue
        if tag == "equal":
            for i in range(b - a): out[a + i] = heard[c + i][1:]
        else:  # spread the unmatched words over the gap, longer words get more time
            t0 = heard[c][1] if d > c else (heard[c - 1][2] if c else 0); t1 = heard[d - 1][2] if d > c else (heard[c][1] if c < len(heard) else t0 + .3 * (b - a))
            tot = sum(len(norm(w)) + 1 for w in script[a:b]); t = t0
            for i in range(a, b): q = (len(norm(script[i])) + 1) / tot * max(t1 - t0, .08 * (b - a)); out[i] = (t, t + q); t += q
    words = [dict(w=re.sub(r"[*.,!?;:\"“”]|—", "", w), s=round(s, 3), e=round(e, 3), hi="*" in w) for w, (s, e) in zip(script, out)]
    for a, b in zip(words, words[1:]): b["s"] = max(b["s"], a["s"] + .04); a["e"] = round(b["s"] if b["s"] - a["e"] < .6 else a["e"] + .25, 3)
    (v / "words.json").write_text(json.dumps(words, indent=0, ensure_ascii=False), encoding="utf-8"); hit = sum(t[2] - t[1] for t in m.get_opcodes() if t[0] == "equal")
    print(f"{len(words)} words, {hit} matched exactly ({hit * 100 // len(words)}%), ends at {words[-1]['e']}s")
    if hit < .85 * len(words): print("WARNING: voiceover and script.txt differ. Heard:", " ".join(h[0] for h in heard))
if __name__ == "__main__": main(sys.argv[1])
