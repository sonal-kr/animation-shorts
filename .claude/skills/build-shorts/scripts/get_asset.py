"""Fetch CC0 assets from Poly Haven into assets/polyhaven/ (cached, checksum-verified).
  python get_asset.py find WORDS              search model / texture / sky names
  python get_asset.py model NAME [1k|2k]      python get_asset.py texture NAME [1k|2k|4k]
  python get_asset.py hdri NAME [2k|4k]       python get_asset.py sync videos/SLUG   (everything in assets.json)"""
import hashlib, json, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "assets" / "polyhaven"
API = "https://api.polyhaven.com/"
def raw(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "cc0-asset-fetch/1.0"}), timeout=90) as r: return r.read()
def save(url, md5, dest):
    if dest.exists() and hashlib.md5(dest.read_bytes()).hexdigest() == md5: return
    data = raw(url)
    if hashlib.md5(data).hexdigest() != md5: raise SystemExit(f"checksum mismatch: {url}")
    dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
def inside(base, rel):
    p = (base / rel).resolve()
    if base.resolve() not in p.parents: raise SystemExit("unsafe path in asset: " + rel)
    return p
def fetch(kind, name, res=None):
    f = json.loads(raw(API + "files/" + name)); jobs = []
    if kind == "hdri":
        r = f["hdri"][res or "2k"]["hdr"]; jobs = [(r["url"], r["md5"], OUT / "hdri" / f"{name}.hdr")]
    elif kind == "model":
        r = f["blend"][res or "1k"]["blend"]; base = OUT / "models" / name
        jobs = [(r["url"], r["md5"], base / f"{name}.blend")]
        jobs += [(i["url"], i["md5"], inside(base, rel)) for rel, i in r.get("include", {}).items()]
    else:
        base = OUT / "textures" / name
        for key, short in (("Diffuse", "diff"), ("Rough", "rough"), ("nor_gl", "nor"), ("Displacement", "disp")):
            if key in f:
                v = f[key][res or "2k"]; r = v.get("jpg") or v.get("png"); jobs.append((r["url"], r["md5"], base / f"{short}{Path(r['url']).suffix}"))
    with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: save(*j), jobs))
    print("ok", kind, name, f"{sum(j[2].stat().st_size for j in jobs) / 1e6:.1f} MB")
if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "find":
        for t in ("models", "textures", "hdris"):
            d = json.loads(raw(API + "assets?type=" + t))
            print(t + ":", " ".join(k for k, v in d.items() if all(w in (k + " " + " ".join(v["tags"] + v["categories"])).lower() for w in a[1:])))
    elif a[0] == "sync":
        for kind, names in json.loads((Path(a[1]) / "assets.json").read_text()).items():
            for n in names: fetch(kind, *n.split("@"))
    else: fetch(*a)
