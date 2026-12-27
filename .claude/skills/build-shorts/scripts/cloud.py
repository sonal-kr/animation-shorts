"""Cloud render on GitHub (needs gh signed in, and this folder pushed to a repo).
  python cloud.py busy                              are the machines free?
  python cloud.py stills SLUG 30,400,900 [percent] [samples]  test frames
  python cloud.py draft SLUG                        small, rough moving preview on 10 machines
  python cloud.py full SLUG [samples] [fps] [machines]   whole picture (default 64, 30 fps, 20 machines)
  python cloud.py queue SLUG SLUG ...               finals in this order on 20 machines; each starts as soon as the one before has a free machine
  python cloud.py get SLUG RUN_ID                   download the result into videos/SLUG/"""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
def sh(*a, check=True): return subprocess.run(a, cwd=ROOT, check=check, capture_output=True, text=True, encoding="utf-8").stdout.strip()
def busy():
    me = sh("gh", "api", "user", "--jq", ".login"); n = 0
    for r in json.loads(sh("gh", "repo", "list", "--limit", "30", "--json", "name")):
        for x in json.loads(sh("gh", "run", "list", "-R", f"{me}/{r['name']}", "-L", "10", "--json", "status,displayTitle,databaseId", check=False) or "[]"):
            if x["status"] != "completed": n += 1; print("active:", r["name"], x["displayTitle"], x["status"], x["databaseId"])
    print("free" if not n else f"{n} other run(s) are using or waiting for the 20 machines"); return n
def push(slug):
    own = [f"videos/{slug}/{n}" for n in ("scene.py", "assets.json", "words.json")]; sh("git", "add", *own)  # only this short: others may be half done
    if sh("git", "diff", "--cached", "--name-only", "--", *own): sh("git", "commit", "-m", f"{slug}: update scene\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>", "--", *own)
    sh("git", "push")
def start(slug, mode, frames, samples="96", percent="100", fps="30", machines="10", pieces="80", nxt=""):
    push(slug); sh("gh", "workflow", "run", "render.yml", "-f", f"video={slug}", "-f", f"mode={mode}", "-f", f"frames={frames}", "-f", f"samples={samples}", "-f", f"percent={percent}", "-f", f"fps={fps}", "-f", f"machines={machines}", "-f", f"pieces={pieces}", "-f", f"next={nxt}")
    print("started. Follow it with: gh run list -L 3")
def last(slug, fps=30): return round((json.loads((ROOT / "videos" / slug / "words.json").read_text(encoding="utf-8"))[-1]["e"] + .6) * int(fps))
c, a = sys.argv[1], sys.argv[2:]
if c == "busy": busy()
elif c == "stills": start(a[0], "stills", a[1], a[3] if len(a) > 3 else "64", a[2] if len(a) > 2 else "100")
elif c in ("full", "draft"):
    if c == "draft": a = [a[0], "8", "30", "10"]
    fps = a[2] if len(a) > 2 else "30"; start(a[0], "full", last(a[0], fps), a[1] if len(a) > 1 else "64", "25" if c == "draft" else "100", fps, a[3] if len(a) > 3 else "20", "80" if c == "draft" else "160")
elif c == "queue":
    for s in a[1:]: push(s)
    start(a[0], "full", last(a[0]), "64", machines="20", pieces="160", nxt=",".join(f"{s}:{last(s)}" for s in a[1:]))
elif c == "get": sh("gh", "run", "download", a[1], "-D", str(ROOT / "videos" / a[0] / "cloud")); print("\n".join(str(p) for p in (ROOT / "videos" / a[0] / "cloud").rglob("*.*")))
