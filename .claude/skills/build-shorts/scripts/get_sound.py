"""Download CC0 (public domain) cinematic sound from Openverse into assets/.
Usage: python get_sound.py                 fill every category in WANT that has no files yet
       python get_sound.py sfx myname "search words" MIN_SEC MAX_SEC COUNT
Every file is logged in assets/SOUND-LICENSES.csv. Polite: one request at a time, honours rate limits."""
import csv, json, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
LOG = ROOT / "assets" / "SOUND-LICENSES.csv"
UA = {"User-Agent": "cc0-sound-fetch/1.0"}
WANT = [  # kind, name, query, min s, max s, how many
    ("sfx", "whoosh", "cinematic whoosh", .4, 4, 4), ("sfx", "impact", "cinematic impact boom", 2, 9, 4),
    ("sfx", "riser", "cinematic riser", 1.5, 9, 3), ("sfx", "thud", "heavy thud", .2, 4, 4),
    ("sfx", "rock", "rock impact", .3, 5, 3), ("sfx", "dirt", "shovel dirt", .4, 6, 3),
    ("sfx", "wood", "wood impact", .2, 3, 3), ("sfx", "metal", "metal impact", .3, 5, 3),
    ("sfx", "splash", "water splash", .5, 6, 3), ("sfx", "pop", "pop", .05, 1.2, 3),
    ("sfx", "engine", "excavator", 3, 40, 2), ("sfx", "glass", "glass break", .5, 5, 2),
    ("sfx", "amb-garden", "birds garden ambience", 15, 240, 2), ("sfx", "amb-rain", "rain ambience", 15, 240, 1),
    ("sfx", "amb-sea", "ocean waves", 15, 240, 1), ("sfx", "amb-city", "city street ambience", 15, 240, 1),
    ("music", "cinematic", "cinematic music", 40, 400, 4), ("music", "tension", "suspense music", 40, 400, 3),
    ("music", "epic", "epic orchestral", 40, 400, 3)]

def get(url, tries=6):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            wait = int(e.headers.get("Retry-After") or 20 * (n + 1))
            if wait > 120: raise SystemExit(f"Daily limit reached. Try again in {wait / 3600:.0f} hours, or use the other sources in references/sound.md.")
            print(f"  asked to wait {wait}s", flush=True); time.sleep(wait)
    raise RuntimeError("still rate limited, try again later")

def fetch(kind, name, query, lo, hi, count):
    folder = ROOT / "assets" / kind; folder.mkdir(parents=True, exist_ok=True)
    have = len(list(folder.glob(f"{name}-[0-9]*.mp3")))
    if have >= count: return print("have", name)
    q = urllib.parse.urlencode(dict(q=query, license="cc0", page_size=20))
    hits = json.loads(get("https://api.openverse.org/v1/audio/?" + q))["results"]
    new = not LOG.exists()
    with LOG.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new: w.writerow(["file", "title", "creator", "licence", "source page", "seconds"])
        for h in hits:
            sec = (h["duration"] or 0) / 1000
            if have >= count: break
            if not lo <= sec <= hi or h["license"] != "cc0": continue
            time.sleep(1.5)
            try: data = get(h["url"])
            except Exception as e: print("  skip", h["title"], e); continue
            if not (data[:3] == b"ID3" or data[:1] == b"\xff"): print("  skip, not mp3:", h["title"]); continue
            have += 1; p = folder / f"{name}-{have}.mp3"; p.write_bytes(data)
            w.writerow([f"{kind}/{p.name}", h["title"], h.get("creator"), "CC0", h["foreign_landing_url"], round(sec, 1)])
            print(p.name, "|", h["title"], f"| {sec:.1f}s", flush=True)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    for job in ([(a[0], re.sub(r"[^a-z0-9-]", "-", a[1].lower()), a[2], float(a[3]), float(a[4]), int(a[5]))] if a else WANT):
        try: fetch(*job)
        except Exception as e: print("FAILED", job[1], e, flush=True)
        time.sleep(5)
