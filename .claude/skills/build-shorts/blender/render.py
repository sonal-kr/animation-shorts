"""blender -b --factory-startup -P render.py -- VIDEO_DIR [--frames 1-1900 | --list 30,400] [--samples 96] [--percent 100] [--out DIR] [--check]"""
import argparse, importlib.util, json, sys, time
from pathlib import Path
import bpy
here = Path(__file__).resolve(); root = here.parents[4]; sys.path.insert(0, str(here.parent)); sys.dont_write_bytecode = True
from kit import Kit
p = argparse.ArgumentParser(); p.add_argument("video"); p.add_argument("--frames"); p.add_argument("--list"); p.add_argument("--samples", type=int, default=96)
p.add_argument("--percent", type=int, default=100); p.add_argument("--out"); p.add_argument("--fps", type=int, default=30); p.add_argument("--check", action="store_true"); a = p.parse_args(sys.argv[sys.argv.index("--") + 1:])
video = Path(a.video).resolve(); k = Kit(root, video, a.fps)
spec = importlib.util.spec_from_file_location("scene", video / "scene.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); t = time.time(); m.build(k); k.settle_cuts()
k.quality(a.samples, a.percent); (video / "sfx-auto.json").write_text(json.dumps(k.sfx, indent=1)); print(f"scene built in {time.time() - t:.1f}s, {len(bpy.data.objects)} objects", flush=True)
if a.check: sys.exit(0)
if a.list: frames = [int(x) for x in a.list.split(",")]
else: lo, hi = a.frames.split("-"); frames = range(int(lo), int(hi) + 1)
out = Path(a.out or video / "frames").resolve(); out.mkdir(parents=True, exist_ok=True)
for f in frames:
    dst = out / f"{f:05d}.png"
    if dst.exists() and dst.stat().st_size > 1000: continue
    t = time.time(); k.s.frame_set(f); k.per_frame(); k.s.render.filepath = str(dst); bpy.ops.render.render(write_still=True); print(f"frame {f} {time.time() - t:.1f}s", flush=True)
