# Writing scene.py
`def build(k):` receives the kit (`blender/kit.py`; read it, it is short). 1 unit = 1 m, Z up, the camera looks from -Y towards +Y, the cutaway face is at y=0. Times are seconds. `videos/_test/scene.py` is a working garden example.

**Time everything from words**: `t = k.at("excavator")`, second use of a word: `k.at("mole", 2)`, end of a word: `k.at("down", end=True)`. Never type a guessed time.

| Need | Call |
|---|---|
| Light, sky | `k.sky(hdri, turn, elev=50, azim=-40)`; use Poly Haven "puresky" HDRIs; try `turn` until the clouds behind the main shots are bright |
| Materials | `k.tex("wood_planks", metres)` real texture on any shape · `k.mat(name, "#hex", rough, metal, trans, coat, emit, bump, bump_scale)` |
| Shapes | `k.box k.cyl k.ball k.tube k.text k.rock k.add(verts, faces)` · `k.group([...], loc)` |
| Downloaded models | `k.model("shrub_04", loc, rot, scale)`; list it in `assets.json`. Find names: `get_asset.py find garden` |
| Ground, digging | `k.ground(...)`, `k.details()`, `k.tunnel(points, r)`, `k.carve(cutter)`: animate the cutter and the hole digs itself. Carve **before** `k.lawn()` so grass disappears over holes |
| Nature | `k.lawn() k.mound(loc) k.water(x, y, z, depth) k.scatter(surface, collection, density)` |
| Entrances | `k.drop(obj, t)` `k.pop(obj, t)` `k.hide(obj, t0, t1)` |
| Motion | `k.move(obj, [(t, (x, y, z)), ...])` `k.spin(obj, t0, t1, turns)` `k.dust(t, loc)` |
| Yellow flash | `k.highlight(obj, t, t + .5)` |
| Builder | `J = k.builder(loc, rot)`, `k.pose(J, t, armR=(-125, -18), elbowR=-35, head=(5, 10))`, `k.walk(J, t0, t1, a, b)` |
| Camera | `k.shots([(t, position, look_at, lens, "whip"/"cut"/"glide"), ...])`, `k.focus(obj, fstop)` |
| Extra sound | `k.sound("splash", t)` |

`assets.json`: `{"hdri": ["kloofendal_48d_partly_cloudy_puresky@4k"], "texture": ["brown_mud_dry@2k"], "model": ["shrub_04@1k"]}`

**Garden props the references themselves use** (Poly Haven): `garden_gnome`, `garden_hose_wall_mounted_01`, `potted_plant_02`. Good company: `anthurium_botany_01`, `planter_box_01`, `plastic_monobloc_chair_01`, `outdoor_table_chair_set_01`, `watering_can_metal_01`. Some files hold several variants side by side: add `only=0`. For a beach or street pass `turf="#C9B08C"` (its own colour) to `k.ground`. Mown stripes: `k.lawn(stripes=1.1)`.

## Reaching reference quality
- Bevel every hard edge; nothing in reality is perfectly sharp. Real textures on every large surface, 2k near the camera.
- Break repetition: vary scale, rotation, spacing and colour a little on everything repeated.
- Fill the background: at least three depth layers. Dress the set with 10+ small props.
- Model machines from many parts: 30-80 pieces with bolts, hoses, glass, tread. Plain boxes look cheap.
- Water needs something under it (sand, stones), foam or spray where it moves, and a slightly transparent colour.
- Weight: fast fall, tiny bounce, dust, and nearby things react.
- Use `k.rng` or a seeded random, never unseeded: the 20 machines must build the identical scene.
- Anything simulated must be computed from the frame number, or keyframed. Live physics breaks when frames are split over machines.
- Memory: repeat with `k.model` or `k.scatter` (instances), not copies.

Run `check.py` on stills too: colour drifts orange, dark or oversaturated easily.
Check a still at the start, middle and end of each move, plus every landing frame. Typical faults: things floating or sunk, grass poking through, caption zone too busy, hero in shadow, whip passing through a wall.
