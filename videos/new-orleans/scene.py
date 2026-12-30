"""New Orleans: why the city keeps sinking. One world, cut open along y = 0: river, levee, your lot with the house, street, pump, canal; the lake is far behind.
Ground starts at z = 0, sea level is z = SEA. Two sinkings: D = the yard drops (the house on pilings stays), B = the whole bowl drops with the houses."""
import bpy, bmesh, functools, math, os, random
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
SEA, LITE = -.5, bool(os.environ.get("LITE"))
W2, YF, YB, FL = 4.6, 1.9, 8.4, .32                      # house: half width, front wall, back wall, floor level
# time, yard drop, bowl drop (eased the same way for everything)
STATE = [(0, 0, 0), (13.82, 0, 0), (14.2, .5, 0), (14.32, .5, 0), (14.72, .92, 0), (22.7, .92, 0), (24.7, 1.15, 0), (25.5, 1.15, 0), (25.85, 1.35, 0), (36.15, 1.35, 0), (38.1, 1.35, 2.4), (56.75, 1.35, 2.4), (57.7, 1.35, 3.1), (67.2, 1.35, 3.1), (68.7, 1.35, 3.25)]

def sm(a, b, v): u = max(0.0, min(1.0, (v - a) / (b - a))); return u * u * (3 - 2 * u)
def state(t):
    for (a, d, b), (a2, d2, b2) in zip(STATE, STATE[1:]):
        if t < a2: u = 1 - math.cos(max(0, (t - a) / (a2 - a)) * math.pi / 2); return d + (d2 - d) * u, b + (b2 - b) * u
    return STATE[-1][1:]
def wy(x, y): return sm(-22, -14.5, x) * (1 - sm(22.5, 28, x)) * (1 - sm(24, 34, y))
def wb(x, y): return sm(-30, -17, x) * (1 - sm(22.5, 41.5, x)) * (1 - sm(72, 95, y))
def canal(x): return sm(42.0, 42.5, x) * (1 - sm(49.5, 50, x))
def h0(x, y):
    """The ground before anything sinks."""
    c = canal(x); z = 3.0 * sm(-30, -36, x) * (1 - sm(-39, -44, x)) - 6.5 * sm(-43, -50, x) * sm(-200, -186, x)
    if x > -28: z += 2.4 * sm(94, 98, y) * (1 - sm(101, 105, y)) * (1 - c) - 5.0 * sm(104, 110, y)
    return z - 3.0 * c * (1 - sm(108, 112, y))
def pond(x, y): r = math.hypot((x + 9.4) / 3.7, (y - .7) / 3.4); return 1.35 * sm(0, .5, 1 - r)
def fac(d): return max(0.0, 1 - max(0, d) / 11)
def sink(x, y, t, d=0): D, B = state(t); return -(wy(x, y) * D + wb(x, y) * B) * fac(d)
def gz(x, y, t): return h0(x, y) + sink(x, y, t)

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(17); V = Vector; tr = x.track; vis, flash, boxes, beams, inst, bake = x.vis, x.flash, x.boxes, x.beams, x.inst, x.bake; S = k.s.collection.objects; END = x.END
    k.grade = ("AgX - Medium High Contrast", .62)
    ST1, ST2 = (A("rains") - .45, 51.0), (A("soak") + .05, 66.7)
    k.sky("kloofendal_48d_partly_cloudy_puresky", 140, .95, 5.0, 46, -38); x.weather([ST1, ST2], storm=(.62, .67, .74), hits=(A("rains"), A("rains") + .17, 45.0, A("storm")))
    for c in k.s.world.node_tree.animation_data.action.fcurves:   # calmer blue sky
        if "Hue" in c.data_path and "inputs[1]" in c.data_path:
            for p in c.keyframe_points: p.co.y *= .78; p.handle_left.y *= .78; p.handle_right.y *= .78
    x.rain(ST1[0], ST1[1], ((-34, 46), (-18, 34), (-8, 18)), 9000 if not LITE else 2500, (4, 1, -22), .012); x.rain(ST2[0], ST2[1], ((-18, 4), (-8, 12), (-7, 6)), 5000 if not LITE else 1500, (3, .5, -18), .007, 6)

    # ================================================================ materials
    wood = k.tex("wood_planks", 1.5, tint=(1.9, 1.5, 1.05)); white, dark, black = k.mat("white", "#F2F0EA", .5), k.mat("darkm", "#2A2D31", .5), k.mat("tirem", "#1B1C1E", .8, 0, 0, 0, 0, .2, 60)
    glass, steel, chrome = k.mat("glass", "#2C424D", .06, .1, 0, .8), k.mat("steel", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .12, 1); lamp, amber, tail = k.mat("lampm", "#FFF6DC", .2, 0, 0, .6, .4), k.mat("amberm", "#F59A14", .3, 0, 0, .5), k.mat("tailm", "#B3161B", .25, 0, 0, .6)
    red, navy, yel = k.mat("red", "#C3261C", .3, 0, 0, .7), k.mat("navyp", "#1E3A6E", .35, 0, 0, .6), k.mat("yelp", "#F4BC12", .3, 0, 0, .5); conc = k.tex("brushed_concrete", 3.0, tint=(1.7, 1.66, 1.56), bump=.8, spec=.2, sat=.5); brick = k.tex("factory_brick", 2.0, tint=(1.25, .95, .85), bump=1); orangem = k.tex("brown_mud_dry", .9, tint=(.62, .46, .36), bump=1.3, spec=.08, sat=.7); rope = k.mat("rope", "#C9A66B", .85); lightw, lightr, tire, hub = lamp, tail, black, chrome
    fl = [x.island(k.mat(f"foam{i}", c, .5), .85, 1.1) for i, c in enumerate(("#EEF4F1", "#DCE8E4"))]; dropm = k.mat("dropw", "#BFDCE0", .08, 0, 0, .9, .1)
    def texrest(m):
        """Textures and soil layers stick to the ground while it sinks: they use the stored rest position."""
        n, l = m.node_tree.nodes, m.node_tree.links; at = n.new("ShaderNodeAttribute"); at.attribute_name = "rest"
        for q in list(l):
            if q.from_node.type == "NEW_GEOMETRY" and q.from_socket.name == "Position": s = q.to_socket; l.remove(q); l.new(at.outputs["Vector"], s)
        m["rest"] = 1; return m
    def rest(o):
        co = [c for q in o.data.vertices for c in q.co]; at = o.data.attributes.new("rest", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", co); return o
    def keyed(sk, i, f=1.0):
        sk.slider_max = 10
        for s in STATE: k.key(sk, "value", s[0], s[i] * f, "SINE")
    def sinks(o, house=False, extra=None):
        """Mesh in world coordinates that follows both sinkings, vertex by vertex. extra: {name: fn(x, y, z, depth) -> (dx, dy, dz)} for more shape keys."""
        P = [tuple(q.co) for q in o.data.vertices]; o.shape_key_add(name="Basis"); out = {}
        for nm, w, i in (("D", wy, 1), ("B", wb, 2)):
            s = o.shape_key_add(name=nm)
            for q, p in zip(s.data, P): q.co = (p[0], p[1], p[2] - w(p[0], p[1]) * fac(h0(p[0], p[1]) - p[2]))
            keyed(s, i)
        for nm, fn in (extra or {}).items():
            s = o.shape_key_add(name=nm); out[nm] = s
            for q, p in zip(s.data, P): d = fn(*p, h0(p[0], p[1]) - p[2]); q.co = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
        o["ex"] = 1; return (o, out) if extra else o
    def ride(o, px=None, py=None, off=0.0, d=1.0, b=1.0):
        """Object that stands on the ground and goes down with it."""
        a, c = (o.location.x if px is None else px), (o.location.y if py is None else py); z = h0(a, c) + off; u, v = wy(a, c) * d, wb(a, c) * b
        for s in STATE: k.key(o, "location", s[0], (o.location.x, o.location.y, z - u * s[1] - v * s[2]), "SINE")
        return o
    grass = texrest(x.patchy(x.twoscale(k.tex("leafy_grass", 2.6, tint=(.67, 1.0, .50), bump=.8, spec=.1, sat=.82).copy(), .31), .09, .7, 1.15)); mud = texrest(x.patchy(x.twoscale(k.tex("brown_mud_03", 2.8, tint=(.62, .55, .42), bump=1.2, spec=.3, sat=.8).copy(), .33), .2, .65, 1.15)); mudwet = k.mat("mudwet", "#3A2C1E", .25, 0, 0, .5, 0, .5, 5)
    soil = texrest(x.twoscale(x.soil(((-9, (.60, .53, .43)), (-6.3, (.56, .49, .39)), (-6.0, (.42, .43, .42)), (-3.6, (.36, .37, .36)), (-3.3, (.21, .165, .13)), (-.7, (.18, .14, .108)), (-.35, (.29, .24, .17)), (.5, (.29, .245, .17))), 2.5, 4.5, .5, -9, .5), .37))
    asph = texrest(x.patchy(k.tex("asphalt_02", 3.0, tint=(.95, .95, .97), bump=.8, spec=.25, sat=.4).copy(), .25, .8, 1.12)); walkm = texrest(k.tex("brushed_concrete", 2.2, tint=(1.7, 1.66, 1.55), bump=.7, spec=.2, sat=.5).copy()); linem, linew = k.mat("linem", "#E9B21A", .6), k.mat("linew", "#ECEAE2", .6); dirtm = k.tex("brown_mud_dry", 1.4, tint=(.70, .50, .37), bump=1.5, spec=.08, sat=.8)

    # ================================================================ ground, street, canal, water
    def ax(*seg): return sorted({round(a + (b - a) * i / n, 3) for a, b, n in seg for i in range(n + 1)})
    xs = ax((-230, -60, 12), (-60, -44, 6), (-44, -28, 16), (-28, -14, 14), (-14, -5, 26), (-5, 23, 40), (23, 41.5, 20), (41.5, 50.5, 18), (50.5, 80, 8), (80, 260, 8)); ys = ax((0, 5, 14), (5, 24, 22), (24, 72, 16), (72, 116, 22), (116, 420, 8))
    pk = {"pond": lambda a, b, z, d: (0, 0, -pond(a, b) * max(0, 1 - max(0, d) / 3.2))}; PO0, PO1 = A("Ponds") - .12, A("Ponds") + .6
    def terrain(name, X, Y, off, mat, extra=None, skip=None): o = x.grid(name, X, Y, (lambda a, b: h0(a, b) + (off(a, b) if callable(off) else off)), mat, skip); rest(o); return sinks(o, extra=extra)
    def pondkey(s): k.key(s, "value", PO0, 0, "SINE"); k.key(s, "value", PO1, 1)
    LAWN = 10.5; g1 = terrain("mudland", xs, ys, 0, mud); vis([g1], [(0, LAWN)]); g2, e = terrain("land", xs, ys, 0, grass, pk); pondkey(e["pond"]); vis([g2], [(LAWN, 1e9)])
    pb = [-13.5 + i * .3 for i in range(28)]; g3, e = terrain("pondbed", pb, [i * .3 for i in range(14)], lambda a, b: .012 if pond(a, b) > .02 else -.05, mud, pk); pondkey(e["pond"]); vis([g3], [(PO0, 1e9)])
    dep = (0, .2, .45, .8, 1.2, 1.7, 2.3, 3, 3.8, 5, 6.5, 8.5, 11, 16, 26, 45, 80, 130); v = [(a, 0, h0(a, 0) - d) for d in dep for a in xs]; n_ = len(xs); f = [(j * n_ + i, (j + 1) * n_ + i, (j + 1) * n_ + i + 1, j * n_ + i + 1) for j in range(len(dep) - 1) for i in range(n_ - 1)]
    face, e = sinks(rest(k.add("cutface", v, f, soil)), extra=pk); pondkey(e["pond"])
    SX0, SX1 = 15.6, 22.2; yy = [q for q in ys if q <= 92]; mid = (SX0 + SX1) / 2; city = []
    city += [terrain("road", [SX0 + i * (SX1 - SX0) / 8 for i in range(9)], yy, .03, asph)] + [terrain("yline", [mid + s * .13 - .05, mid + s * .13 + .05], yy, .042, linem) for s in (-1, 1)] + [terrain("walk", [a, a + .7, a + 1.4], yy, .12, walkm) for a in (SX0 - 1.5, SX1 + .1)] + [terrain("curb", [a, a + .12], yy, .125, linew) for a in (SX0 - .1, SX1)]
    cr = ax((-29, 13.8, 40)); [city.append(terrain("cross", cr, [y0 + i * 1.5 for i in range(5)], .03, asph)) for y0 in (24.5, 50)]; [city.append(terrain("crossl", cr, [y0, y0 + .1], .042, linem)) for y0 in (27.4, 53)]; vis(city, [(LAWN, 1e9)])
    river = k.water((-188, -41.5), (.02, 410), 1.5, 7, "#6E8C82", .35, .35, .75); lake = k.water((-27, 320), (105, 410), -.4, 4, "#4E93A5", .3, .4, .7); can = k.water((42.4, 49.6), (.02, 112), -.15, 2.7, "#5E9C9A", .3, .8, .6)
    cw = [boxes("canalwall", [((a, 55 + 3.3, -.6), (.32, 104, 4.4)), ((a, .6, -.6), (.32, 1.2, 4.4)), ((a, 3.6, -2), (.32, 4.8, 2.0)), ((a - .25, 3.0, -2.2), (.8, 5.9, 2.4))] if a < 45 else [((a, 55, -.6), (.32, 110, 4.4))], conc, .03) for a in (42.2, 49.8)]
    lw = boxes("floodwall", [((-37.4, 1 + i * 6, 3.6), (.35, 5.92, 1.5)) for i in range(60)], conc, .03); vis([lw, *cw], [(LAWN, 1e9)]); LEV = A("levee")
    for t, o in ((LEV, None),):
        lv = x.grid("leveeglow", [-43.5 + i * .5 for i in range(28)], [0, 40, 120], lambda a, b: h0(a, b) + .03, yel); lvf = k.add("leveeglowf", [(-43.5 + i * .5, -.03, h0(-43.5 + i * .5, 0) + .03) for i in range(28)] + [(-43.5 + i * .5, -.03, -.6) for i in range(28)], [(i, i + 28, i + 29, i + 1) for i in range(27)], yel); vis([lv, lvf], [(t, t + .42)])

    # flood water in the bowl
    FW = k.water((-31, 41), (.02, 96), 0, 6, "#6B7F6E", .35, .9, .8); lev = tr((41.9, -4.3), (43.7, -2.72), (48.4, -2.72), (53.2, -3.95), (53.4, -5)); bake(FW, "location", lambda t: (0, 0, lev(t)), t0=41.8, t1=53.5); vis([FW], [(ST1[0], 53.4)])
    PW = k.water((-13.2, -5.4), (.02, 4.2), 0, 1.6, "#4E8E8C", .2, 2.2, .55); pl = tr((64.6, -1.25), (66.2, -.3)); bake(PW, "location", lambda t: (0, 0, gz(-9, 1, t) + pl(t)), t0=64.4); vis([PW], [(64.5, 1e9)])

    # water standing in the soil, and the wood and leaves of the old swamp
    wm = k.mats["wetsoil"] = bpy.data.materials.new("wetsoil"); wm.use_nodes = True; q, w = wm.node_tree.nodes, wm.node_tree.links; pr = q["Principled BSDF"]; tp, mx, nz, ge, mr = (q.new("ShaderNode" + s) for s in ("BsdfTransparent", "MixShader", "TexNoise", "NewGeometry", "MapRange")); pr.inputs["Base Color"].default_value = (.018, .085, .13, 1); pr.inputs["Roughness"].default_value = .12; nz.inputs["Scale"].default_value = 2.6; nz.inputs["Detail"].default_value = 6
    w.new(ge.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], mr.inputs["Value"]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .35, .65, .05, .42; w.new(mr.outputs[0], mx.inputs[0]); w.new(tp.outputs[0], mx.inputs[1]); w.new(pr.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
    for t, v_ in ((0, .42), (20.0, .42), (20.6, .78), (21.9, .78), (22.5, 0), (65.7, 0), (66.4, .6), (END, .5)): k.key(mr.inputs[4], "default_value", t, v_, "SINE")
    for t, v_ in ((0, (.018, .085, .13, 1)), (20.0, (.018, .085, .13, 1)), (20.6, (.02, .17, .34, 1)), (60, (.02, .17, .34, 1)), (65, (.02, .11, .21, 1)), (END, (.02, .11, .21, 1))): k.key(pr.inputs["Base Color"], "default_value", t, v_, "SINE")
    wx = [-14 + i for i in range(37)]; wet = k.add("wet", [(a, -.018, -.08) for a in wx] + [(a, -.018, -.12 - 3.48 * sm(-14, -11, a) * sm(22, 16, a)) for a in wx], [(i, i + 37, i + 38, i + 1) for i in range(36)], wm); wet.visible_shadow = False
    wet, e = sinks(wet, extra={"dry": lambda a, b, z, d: (0, 0, -3.45 if z > -1 else 0), "pd": lambda a, b, z, d: (0, 0, -pond(a, 0) if z > -1 else 0)}); pondkey(e["pd"])
    for t, v_ in ((0, 0), (A("Dry"), 0), (A("rot") + .1, 1), (A("stays") - .7, 1), (A("wet") + .25, .03), (END, .03)): k.key(e["dry"], "value", t, v_, "SINE")
    pm = [k.mat(f"plant{i}", c, .75) for i, c in enumerate(("#8A9A45", "#B58A4A", "#6F7F38", "#9A6B3A"))]; brm = k.tex("bark_brown_02", .8, tint=(1.5, 1.2, .9), bump=1.2); rr = random.Random(5); lv_, lf, lm, cen = [], [], [], []
    for i in range(1500 if not LITE else 700):
        cx_, cz = rr.uniform(-13.8, 13.5), -.25 - 2.9 * rr.random() ** 1.1; a, L, ww = rr.uniform(0, 6.28), rr.uniform(.07, .2), rr.uniform(.018, .05); u, p_ = V((math.cos(a), 0, math.sin(a))), V((-math.sin(a), 0, math.cos(a))); c = V((cx_, -.03, cz)); i0 = len(lv_)
        pts = [c - u * L, c - u * L * .3 + p_ * ww, c + u * L * .4 + p_ * ww * .8, c + u * L, c + u * L * .4 - p_ * ww * .8, c - u * L * .3 - p_ * ww]; lv_ += [(q_.x, -.022 - rr.uniform(0, .035), q_.z) for q_ in pts]; cen += [c] * 6; lf.append(tuple(range(i0, i0 + 6))); lm.append(rr.randrange(4))
    lo = k.add("leavesold", lv_, lf); [lo.data.materials.append(m) for m in pm]; lo.data.polygons.foreach_set("material_index", lm); ci = iter(cen)
    def crumple(a, b, z, d): c = next(ci); return ((c.x - a) * .72, 0, (c.z - z) * .72 - .05)
    lo, e = sinks(lo, extra={"rot": crumple, **pk}); pondkey(e["pond"]); PL, RT = A("plants"), A("rot"); k.key(e["rot"], "value", RT - .1, 0, "SINE"); k.key(e["rot"], "value", RT + 1.1, 1); rotm = k.mat("rotm", "#1A120C", .9)
    logs = []
    for i in range(16):
        a, z, L, g_ = rr.uniform(-13, 13), rr.uniform(-3.0, -.6), rr.uniform(.5, 1.5), rr.uniform(-.5, .5); o = k.cyl(1, 2, (0, 0, 0), brm, 0, 14); m_ = Matrix.Translation((a, .02, z)) @ Matrix.Rotation(g_, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Diagonal((rr.uniform(.07, .15), rr.uniform(.07, .13), L / 2, 1)); o.data.transform(m_); o, e = sinks(o, extra=pk); pondkey(e["pond"]); logs.append(o)
    rootv = []
    for i in range(110):
        a, z = rr.uniform(-13.8, 13.5), rr.uniform(-2.8, -.05); p = V((a, -.02, z)); d = V((rr.uniform(-1, 1), 0, -1)).normalized()
        for _ in range(5): q_ = p + d * rr.uniform(.08, .2); rootv.append((tuple(p), tuple(q_), .016)); p = q_; d = (d + V((rr.uniform(-.6, .6), 0, rr.uniform(-.3, .1)))).normalized()
    ro, e2 = sinks(beams("roots", rootv, k.mat("rootm", "#A98A5C", .8)), extra=pk); pondkey(e2["pond"])
    for m in [*pm, brm, k.mats["rootm"]]: x.fade(m, rotm, ((RT - .2, 0), (RT + .9, .88), (END, .88))); flash(m, PL, PL + .45)
    # dry cracks in the soil
    def crack(name, starts, seed, n=9, step=.32, w0=.055, plane="face"):
        r = random.Random(seed); v, f = [], []
        def go(p, a, w_, m, dp=0):
            prev = None
            for i in range(m):
                d = V((math.cos(a), math.sin(a))); s = V((-d.y, d.x)) * w_ * (1 - i / m); j = len(v); q_ = [p + s, p - s]; v.extend((c.x, -.03, c.y) if plane == "face" else (c.x, c.y, .03) for c in q_)
                if prev is not None: f.append((prev, prev + 1, j + 1, j) if plane != "face" else (prev, j, j + 1, prev + 1))
                prev = j; p = p + d * step * r.uniform(.6, 1.3); a += r.uniform(-.55, .55)
                if dp < 2 and r.random() < .34: go(p, a + r.choice((-1, 1)) * r.uniform(.6, 1.2), w_ * .7, max(3, m - i - 2), dp + 1)
        for p, a in starts: go(V(p), a, w0, n)
        return k.add(name, v, f, k.mat("crackm", "#0D0906", .95))
    ck = [sinks(crack("cracks", [((a, -.06), -math.pi / 2 + rr.uniform(-.3, .3)) for a in [-13 + i * 1.7 for i in range(16)]], 4)), sinks(crack("cracktop", [((rr.uniform(-13, 13.5), rr.uniform(.3, 1.8)), rr.uniform(0, 6)) for _ in range(16)], 5, 8, .4, .045, "top"))]
    DR = A("dirt", 3); vis(ck, [(DR - .15, PO0)]); k.sound("rock", DR - .1); k.sound("rock", DR + .35, -3)

    # ================================================================ your house, built in two halves
    sid = x.island(k.mat("siding", "#9CC0C6", .55, 0, 0, 0, 0, .12, 30), .9, 1.08); trim = k.mat("trim", "#F6F4EE", .45); shut = k.mat("shutter", "#1F4B45", .5); door = k.mat("door", "#B5261E", .35, 0, 0, .5); ins = k.mat("insul", "#E79AA6", .95, 0, 0, 0, 0, .8, 30); plaster = k.mat("plaster", "#EFE3CC", .85); floorm = x.island(k.tex("wood_planks", 1.1, tint=(1.7, 1.15, .7)).copy(), .8, 1.15); shing = x.island(k.tex("grey_roof_tiles", 1.6, tint=(.62, .60, .62), bump=1, sat=.5).copy(), .85, 1.15); slabm = k.tex("brushed_concrete", 2.4, tint=(1.8, 1.75, 1.65), bump=.8, spec=.2, sat=.5)
    HM = [sid, trim, shut, door, glass, ins, plaster, floorm, slabm, red, navy, brick, dark]
    def prism(name, pts, xa, xb, mat):
        """Outline in the YZ plane, extruded along x."""
        n = len(pts); ar = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if ar > 0 else pts[::-1]
        return k.add(name, [(a, y, z) for a in (xa, xb) for y, z in pts], [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], mat)
    def cutrow(u0, u1, z, h, opens):
        """Pieces of one board between the openings (a, b, z0, z1)."""
        out = [(u0, u1)]
        for a, b, c, d in opens:
            if z + h / 2 > c and z - h / 2 < d: out = [q for p, r in out for q in ((p, min(r, a)), (max(p, b), r)) if q[1] - q[0] > .02]
        return out
    RID, RZ0, RZ1 = 4.25, 3.3, 5.95; rz = lambda y: RZ0 + (RZ1 - RZ0) * (1 - abs(y - RID) / 4.65)
    def houseparts():
        slab = [((0, 4.25, .16), (2 * W2, 8.6, .32), 8)] + [((0, .02, .16), (2 * W2 + .08, .1, .36), 8)]
        wins = [(-4.0, -2.75), (.75, 1.95), (2.75, 3.95)]; op = [(a, b, 1.1, 2.75) for a, b in wins] + [(-2.0, -1.0, .3, 2.6)]; w = []
        for i in range(27):   # front and back wall: siding outside, insulation, plaster inside
            z = FL + .08 + i * .16; top = min(rz(YF), rz(YB)) - .06
            if z > top: break
            for y, sg, o in ((YF, -1, op), (YB, 1, [(-3.6, -2.4, 1.1, 2.5), (1.5, 2.8, 1.1, 2.5)])):
                for a, b in cutrow(-W2, W2, z, .16, o): w += [(((a + b) / 2, y + sg * .02, z), (b - a, .045, .15), 0), (((a + b) / 2, y - sg * .055, z), (b - a, .1, .16), 5), (((a + b) / 2, y - sg * .115, z), (b - a, .02, .16), 6)]
            
        for i in range(36):   # side walls with the gable
            z = FL + .08 + i * .16
            if z > RZ1 - .3: break
            hw = min((YB - YF) / 2 if z < rz(YB) - .1 else 9, 4.65 * (1 - max(0, z + .1 - RZ0) / (RZ1 - RZ0))); c0, c1 = (YF, YB) if z < rz(YB) - .15 else (RID - hw, RID + hw)
            for a, b in cutrow(c0, c1, z, .16, [(3.4, 4.6, 1.1, 2.6), (5.8, 7.0, 1.1, 2.6)]):
                for sg in (-1, 1): w += [((sg * (W2 + .01), (a + b) / 2, z), (.045, b - a, .15), 0), ((sg * (W2 - .06), (a + b) / 2, z), (.1, b - a, .16), 5), ((sg * (W2 - .12), (a + b) / 2, z), (.02, b - a, .16), 6)]
        def window(cx, cz, ww, hh, y, sg, shutters=True):
            q = [((cx, y, cz), (ww, .03, hh), 4)] + [((cx + s * ww / 2, y + sg * .03, cz), (.09, .1, hh + .16), 1) for s in (-1, 1)] + [((cx, y + sg * .04, cz + s * hh / 2), (ww + .2, .12, .1), 1) for s in (-1, 1)] + [((cx, y + sg * .025, cz), (.04, .04, hh), 1), ((cx, y + sg * .025, cz), (ww, .05, .05), 1)]
            if shutters: q += [((cx + s * (ww / 2 + .27), y + sg * .045, cz), (.38, .05, hh + .06), 2) for s in (-1, 1)] + [((cx + s * (ww / 2 + .27), y + sg * .075, cz - hh / 2 + .1 + j * .13), (.3, .02, .05), 2) for s in (-1, 1) for j in range(int(hh / .13))]
            return q
        for a, b in wins: w += window((a + b) / 2, 1.92, b - a, 1.6, YF, -1)
        for a, b in ((-3.6, -2.4), (1.5, 2.8)): w += window((a + b) / 2, 1.8, b - a, 1.4, YB, 1, False)
        for a, b in ((3.4, 4.6), (5.8, 7.0)):
            for sg in (-1, 1): w += [((sg * W2, (a + b) / 2, 1.85), (.03, b - a, 1.5), 4)] + [((sg * (W2 + .03), q, 1.85), (.1, .09, 1.64), 1) for q in (a, b)] + [((sg * (W2 + .04), (a + b) / 2, 1.85 + s * .76), (.12, b - a + .2, .1), 1) for s in (-1, 1)] + [((sg * (W2 + .025), (a + b) / 2, 1.85), (.05, b - a, .05), 1)]
        w += [((-1.5, YF, 1.45), (.96, .06, 2.24), 3), ((-1.5, YF - .04, 1.95), (.5, .02, .7), 4), ((-1.5, YF - .04, .95), (.6, .02, .6), 3), ((-1.14, YF - .07, 1.4), (.05, .06, .05), 12)] + [((-1.5 + s * .54, YF - .03, 1.46), (.1, .1, 2.35), 1) for s in (-1, 1)] + [((-1.5, YF - .03, 2.66), (1.25, .12, .14), 1)] + [((s * (W2 + .02), y, 1.85), (.12, .12, 3.1), 1) for s in (-1, 1) for y in (YF, YB)]
        w += [((-W2 + .09 + i * .184, 5.15, FL + .01), (.176, 6.3, .03), 7) for i in range(50)]                    # floor boards
        w += [((2.2, 5.2, .62), (2.0, .85, .32), 9), ((2.2, 5.6, .95), (2.0, .24, .75), 9)] + [((2.2 + s * 1.05, 5.2, .75), (.2, .9, .6), 9) for s in (-1, 1)] + [((-2.6, 6.6, .6), (1.7, 2.3, .4), 1), ((-2.6, 7.3, .85), (1.5, .6, .18), 1), ((-2.6, 6.2, .84), (1.72, 1.5, .1), 10), ((-2.6, 7.78, 1.0), (1.8, .1, 1.1), 7), ((.75, 6.0, .95), (.6, .6, 1.25), 1), ((.9, 5.2, 1.65), (.1, 5, 2.65), 6), ((2.6, 8.25, 1.9), (.9, .05, .6), 12)]
        p = [((s * 4.4, .22, 1.78), (.2, .2, 2.92), 1) for s in (-1, 1)] + [((q, .22, 1.78), (.18, .18, 2.92), 1) for q in (-2.35, -.55, 1.9)] + [((q, .22, z), (.3, .3, .12), 1) for q in (-4.4, -2.35, -.55, 1.9, 4.4) for z in (.4, 3.1)] + [((0, .22, 3.2), (2 * W2 + .1, .22, .26), 1), ((0, 1.05, 3.27), (2 * W2, 1.8, .05), 1)]
        for s in (-1, 1): p += [((s * (W2 - .04), y, (3.27 + rz(y)) / 2 - .03), (.07, .13, max(.02, rz(y) - 3.3)), 0) for y in [-.2 + i * .13 for i in range(16)]]
        for a, b in ((-4.4, -2.35), (-.55, 1.9), (1.9, 4.4)): p += [(((a + b) / 2, .22, z), (b - a, .07, .07), 1) for z in (.55, 1.25)] + [((a + (b - a) * (i + .5) / 13, .22, .9), (.04, .04, .68), 1) for i in range(13)]
        return slab, w, p
    SLB, WAL, POR = houseparts()
    def clip(items, s):
        o = []
        for (c, d, m) in items:
            a, b = c[0] - d[0] / 2, c[0] + d[0] / 2; a, b = (a, min(b, 0)) if s < 0 else (max(a, 0), b)
            if b - a > .008: o.append((((a + b) / 2, c[1], c[2]), (b - a, d[1], d[2]), m))
        return o
    def roof(s, over=.35):
        o = []; xa, xb = (-W2 - over, 0) if s < 0 else (0, W2 + over); N = 17
        for sg in (-1, 1):
            low = []; top = []
            for i in range(N + 1):
                y = RID + sg * 4.65 * (1 - i / N) + sg * .0; z = rz(y); low.append((y, z - .02))
                if i < N: y2 = RID + sg * 4.65 * (1 - (i + 1) / N); top += [(y + sg * .03, z + .12), (y2 + sg * .03, rz(y2) + .075)]
            for i in range(N): o.append(prism("shing", [top[2 * i], top[2 * i + 1], (top[2 * i + 1][0], top[2 * i + 1][1] - .05), (top[2 * i][0], top[2 * i][1] - .06)], xa, xb, shing))
            o.append(prism("deck", [(low[0][0], low[0][1]), (RID, RZ1 - .02), (RID, RZ1 + .05), (low[0][0], low[0][1] + .07)], xa, xb, wood)); o.append(prism("fascia", [(low[0][0] + sg * .05, low[0][1] - .1), (low[0][0], low[0][1] - .1), (low[0][0], low[0][1] + .1), (low[0][0] + sg * .05, low[0][1] + .1)], xa, xb, trim))
            e = xa if s < 0 else xb; o.append(prism("rake", [(low[0][0], low[0][1] - .1), (RID, RZ1 - .1), (RID, RZ1 + .1), (low[0][0], low[0][1] + .1)], e - .04, e + .04, trim))
        o.append(k.box((xb - xa, .3, .07), ((xa + xb) / 2, RID, RZ1 + .11), shing, .02))
        if s > 0: o += [k.box((.7, .7, 1.7), (3.0, 5.6, 6.0), brick, .02), k.box((.84, .84, .12), (3.0, 5.6, 6.9), conc, .02)]
        return o
    AS = {"slab": (1.62, A("build", 2) + .1), "walls": (A("your") + .1, A("on", 2)), "porch": (A("dream") + .08, A("top") - .05), "roof": (A("house") + .1, A("top") + .22)}
    DROP0, DROP1, CR = A("house", 2) - .05, A("sinks") + .1, A("cracks"); YANK, GONE = A("So") + .02, 7.4
    def housepose(t, s):
        """Where one half of the house is: (location, tilt)."""
        if t < GONE:
            z = -.62 * (max(0, min(1, (t - DROP0) / (DROP1 - DROP0)))) ** 2; z += .05 * math.sin((t - DROP1) * 26) * math.exp(-(t - DROP1) * 6) if t > DROP1 else 0; u = max(0, min(1, (t - CR) / .62)); a = RAD(14.5) * (u * u * (3 - 2 * u)) + (RAD(1.4) * math.sin((t - CR - .62) * 22) * math.exp(-(t - CR - .62) * 6) if t > CR + .62 else 0); a += .008 * math.sin(t * 47) * sm(DROP1, CR, t) * (t < CR); X = s * .32 * u; z -= .12 * u
            if t > YANK: v = (t - YANK) / .5; z += 26 * v * v; X += s * 3 * v * v
            return (X, 0, z), s * a
        z = -state(t)[1]; sh = .012 * math.sin(t * 40) * (A("won't") - .1 < t < A("budge") + .3); return (sh, 0, z), 0
    HV = [(1.2, GONE), (GONE + .1, 1e9)]; halves = []
    for s in (-1, 1):
        H = x.empty("half", (0, 0, 0)); halves.append(H); bake(H, "location", lambda t, s=s: housepose(t, s)[0], cuts=(GONE,)); bake(H, "rotation_euler", lambda t, s=s: (0, housepose(t, s)[1], 0), cuts=(GONE,))
        for nm, objs in (("slab", [boxes("slab", clip(SLB, s), HM, .015)]), ("walls", [boxes("walls", clip(WAL, s), HM)]), ("porch", [boxes("porch", clip(POR, s), HM, .01)]), ("roof", roof(s))):
            g = x.empty(nm, (0, 0, 0), H); x.par(objs, g); t1, t2 = AS[nm]; vis([g], [(t1 - .3, GONE), (t2 - .3, 1e9)])
            for t in (t1, t2): k.key(g, "location", t - .3, (0, 0, 9), "QUAD", "EASE_IN"); k.key(g, "location", t, (0, 0, 0), "QUAD", "EASE_OUT"); k.key(g, "location", t + .07, (0, 0, .05), "QUAD", "EASE_IN"); k.key(g, "location", t + .14, (0, 0, 0), "CONSTANT" if t == t1 else "LINEAR")
    for nm, (t1, t2) in AS.items():
        for t in (t1, t2):
            k.sound("impact" if nm in ("slab", "roof") else "wood", t, 0 if nm != "slab" else 2)
            for j in range(4): k.dust(t, (-4.2 + j * 2.8, -.1, .25), 1.1 if nm == "slab" else .7, n=6)
    # studs and boards that stick out where the house is torn
    torn = [[], []]
    for i in range(60): s = i % 2; y, z = R.choice([(YF - .05, R.uniform(.5, 4.2)), (YB + .05, R.uniform(.5, 3.2)), (R.uniform(2.2, 8.2), FL + .02), (.22, 3.2)]); L = R.uniform(.12, .5); torn[s].append((((-1 if s else 1) * L / 2, y, z), (L, .035, .09), R.choice((0, 5, 7, 1))))
    for s, H in ((0, halves[0]), (1, halves[1])): o = boxes("torn", torn[s], HM); o.parent = H; vis([o], [(CR, GONE)])
    zz = [(R.uniform(-.13, .13), i * .16) for i in range(27)]; ckv = [(p + s * .022 * (1 - z / 6), YF - .05 if z > .36 else -.045, z) for p, z in zz for s in (-1, 1)]; cl = k.add("crackline", ckv, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(26)], k.mat("crackm", "#0D0906", .95)); cl.parent = halves[0]; vis([cl], [(A("floor") - .05, CR + .1)]); k.key(cl, "scale", A("floor") - .05, (1, 1, .02), "QUAD", "EASE_IN"); k.key(cl, "scale", CR, (1, 1, 1)); k.sound("rock", A("floor"), -2)
    bits = [k.box((R.uniform(.3, 1.3), .03, .15), (0, 0, 0), R.choice([sid, trim, floorm, wood]), .004) for _ in range(46 if not LITE else 20)] + [k.box((.3, .3, .03), (0, 0, 0), shing, .004) for _ in range(34 if not LITE else 14)]
    for o in bits: t = CR + R.uniform(0, .3); x.throw(o, t, (R.uniform(-.4, .4), R.uniform(.2, 5), R.uniform(1, 5.6)), (R.uniform(-4.5, 4.5), R.uniform(-4.5, .8), R.uniform(1, 6)), lambda a, b: .03 if b > 0 else -9, tuple(R.uniform(-9, 9) for _ in range(3)), 1.5); vis([o], [(t, GONE - .1)])
    for i in range(9): k.dust(CR + .05 + i * .07, (R.uniform(-.7, .7), .3 + i * .6, .4 + (i % 4)), 1.5, "#D9CDBB", 8)
    for i in range(10): k.dust(DROP1 - .05 + (i % 3) * .05, (-5 + i * 1.1, -.05, .05), 1.2, "#6A5238", 7); k.dust(CR + .55, (-5 + i * 1.1, -.05, .05), 1.0, "#6A5238", 6)
    k.sound("impact", DROP1, 3); k.sound("dirt", DROP1, 2); k.sound("wood", CR, 3); k.sound("impact", CR + .05, 4); k.sound("glass", CR + .2, -4); k.sound("rock", CR + .4, 2); k.sound("impact", CR + .6, 0); k.sound("whoosh", YANK + .05, 2)
    clod = x.stones("clod", .07, [mudwet, dirtm], 6, True)
    def clods(t, n, box, sp, up, rest=0, life=1.2, scale=(.6, 2.2), end=None, push=(0, 0, 0)):
        for _ in range(n):
            e = inst(clod, (0, 0, 0), 0, R.uniform(*scale)); a = R.uniform(0, 6.28); t_ = t + R.uniform(0, .12); x.throw(e, t_, tuple(R.uniform(*b) for b in box), (math.cos(a) * sp * R.uniform(.3, 1) + push[0], math.sin(a) * sp * R.uniform(.3, 1) + push[1], up * R.uniform(.4, 1) + push[2]), rest, (6, 5, 3), life); vis([e], [(t_, end or t_ + life + .3)])
    fr = lambda z: (lambda a, b: z if b > 0 else -30); clods(DROP1 - .05, 46, ((-5, 5), (-.1, .5), (0, .1)), 2.6, 5.5, fr(.02)); clods(1.6, 30, ((-5, 5), (-.1, .5), (0, .1)), 2.4, 5, fr(.02)); clods(CR + .55, 30, ((-5, 5), (-.1, .5), (0, .1)), 2.6, 5, fr(.02))
    # flag, chairs, plant on the porch
    fv = [(i / 23 * 1.5, .10 * math.sin(i / 23 * 7) * i / 23, -j / 13 * .8 - .12 * (i / 23) ** 2) for j in range(14) for i in range(24)]; fg = k.add("flag", fv, [(j * 24 + i, (j + 1) * 24 + i, (j + 1) * 24 + i + 1, j * 24 + i + 1) for j in range(13) for i in range(23)]); [fg.data.materials.append(m) for m in (k.mat("fred", "#B3202A", .7), k.mat("fwhite", "#F5F3EC", .7), k.mat("fblue", "#22305C", .7))]; fg.data.polygons.foreach_set("material_index", [2 if j < 7 and i < 10 else j % 2 for j in range(13) for i in range(23)]); wvm = fg.modifiers.new("wave", "WAVE"); wvm.height, wvm.width, wvm.narrowness, wvm.speed, wvm.use_y = .07, .5, 2.2, .035, False
    stars = boxes("stars", [((.05 + c * .065, .075 * math.sin((.05 + c * .065) / 1.5 * 7) * .3 - .012, -.045 - r_ * .06), (.018, .03, .018)) for r_ in range(7) for c in range(9)], k.mats["fwhite"]); fp = k.cyl(.02, 1.9, (0, 0, 0), wood, 0, 12); fp.rotation_euler = (0, RAD(55), 0); fp.location = (.4, 0, -.28)
    fgp = k.group([fg, fp, stars], (4.4, .02, 2.6), "flagpole"); fg.location = stars.location = (.5, 0, -.15); fgp.parent = halves[1]; por = [k.model("painted_wooden_chair_01", (3.0, 1.1, FL), 200, 1.0), k.model("potted_plant_02", (-.75, 1.45, FL), 0, 1.1), k.model("potted_plant_02", (-2.25, 1.45, FL), 40, 1.0)]
    for o in por: o.parent = halves[1] if o.location.x > 0 else halves[0]
    vis([fgp, *por], [(2.95, GONE), (A("top") + .3, 1e9)])

    # ================================================================ pilings and hammers
    PB = [A("pilings"), 8.47, 8.80, 9.12, 9.44, 9.75]; TOPS = [6.3, 5.0, 3.7, 2.4, 1.2, .5, 0]; PA = 7.42
    pilm = k.tex("bark_brown_02", 1.0, tint=(1.9, 1.45, 1.0), bump=.9); iron = k.mat("iron", "#4A4B4E", .45, .8); pts = x.coll("piling", [k.cyl(.17, 7.2, (0, 0, -3.6), pilm, .01, 24), k._mesh("tip", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.01, radius2=.17, depth=.5), pilm, (0, 0, -7.45), 0, True), k.cyl(.182, .12, (0, 0, -.12), iron, .01, 24), k.cyl(.182, .1, (0, 0, -7.1), iron, .01, 24)]); flash(pilm, PB[0], PB[0] + .42)
    def ztop(t, i):
        t -= (i % 8) * .035
        if t < PA: return 6.3 + 12 * min(1, max(0, (PA - t) / .3)) ** 1.0
        z = TOPS[0]
        for b, a_, c in zip(PB, TOPS, TOPS[1:]):
            if t >= b: z = a_ + (c - a_) * min(1, (t - b) / .12)
        return z
    PX = [-4.2 + i * 1.2 for i in range(8)]
    for j, y in enumerate((.0, 2.9, 5.7, 8.3)):
        for i, a in enumerate(PX):
            e = inst(pts, (a, y, 0), 37 * i); bake(e, "location", lambda t, i=i, a=a, y=y: (a, y, ztop(t, i)), t0=7.0, t1=10.4); [k.key(e, "location", s[0], (a, y, -s[2]), "SINE") for s in STATE if s[0] > 11]; vis([e], [(7.05 + j * .03, 1e9)])
    wt = x.coll("weight", [k.box((.62, .5, .95), (0, 0, .5), k.mat("hammerm", "#E2571E", .4, 0, 0, .4), .05), k.box((.72, .6, .16), (0, 0, .1), iron, .03), k.box((.72, .6, .12), (0, 0, .95), iron, .03), k.cyl(.03, 14, (0, 0, 8), dark, 0, 8), k.cyl(.12, .1, (0, 0, 1.05), iron, .02, 16)])
    for i, a in enumerate(PX):
        def hz(t, i=i):
            u = t - i * .035; z = ztop(t, i); nx = next((b for b in PB if b > u), None)
            if nx is None: return z + 12 * max(0, u - PB[-1] - .1) ** 2
            pv = max([b for b in PB if b <= u] or [nx - .55]); q = (u - pv) / (nx - pv); return z + (1.35 * math.sin(min(1, q / .62) * math.pi / 2) if q < .62 else 1.35 * (1 - ((q - .62) / .38) ** 2))
        e = inst(wt, (a, .0, 0)); bake(e, "location", lambda t, a=a, hz=hz: (a, .0, hz(t)), t0=7.4, t1=10.5); vis([e], [(7.5, 10.4)])
    for n, b in enumerate(PB): k.sound("impact" if n % 2 == 0 else "thud", b, 1); k.sound("wood", b + .12, -1); clods(b, 14, ((-4.5, 4.5), (-.1, .3), (0, .1)), 1.6, 3.4, fr(.02), .8, (.5, 1.4), 10.3); [k.dust(b, (PX[q], -.15, .05), .7, "#6A5238", 5) for q in range(n % 2, 8, 2)]
    [k.sound("wood", PA + i * .04, -3) for i in range(3)]

    # ================================================================ plants, lawn, trees
    dens = 60 if LITE else 210; bc = bpy.data.collections.new("yardblades"); k.lib.children.link(bc); blade = k.grass_mat("yardblade", "#4A6B2C", "#94AE58"); [k._blades(bc, 10 + i, 46, .075, .08, blade) for i in range(4)]; under = k.mat("under", "#33451B", .95)
    def turf(a, b, c, d, t0, t1=1e9, seed=1):
        o = k.add("turf", [(a, c, .012), (b, c, .012), (b, d, .012), (a, d, .012)], [(0, 1, 2, 3)], under); k.scatter(o, bc, dens, (.7, 1.25), seed, keep=False); vis([o], [(t0, t1)])
        for s in STATE: k.key(o, "location", s[0], (0, 0, -s[1] - s[2]), "SINE")
    turf(-13.8, -5.2, .02, 5.2, LAWN, PO0, 1); turf(-13.8, -5.2, 5.2, 18, LAWN, seed=2); turf(-5.2, -4.75, .02, 5.2, LAWN, seed=3); turf(-5.2, 4.75, 8.8, 18, LAWN, seed=4); turf(4.75, 13.9, .02, 2.25, LAWN, seed=5); turf(4.75, 13.9, 8.4, 18, LAWN, seed=6); turf(4.75, 13.9, 5.7, 8.4, LAWN, seed=7)
    moss = k.mat("moss", "#9AA58A", .95)
    def mossy(objs, spots, seed):
        r = random.Random(seed); v, f = [], []
        for c in spots:
            for _ in range(9):
                p = V(c) + V((r.gauss(0, .3), r.gauss(0, .3), r.uniform(-.1, .2))); L = r.uniform(.5, 1.5); a = r.uniform(0, 3.14); d = V((math.cos(a), math.sin(a), 0)) * r.uniform(.03, .08); i = len(v); v += [tuple(p - d), tuple(p + d), tuple(p + d * .7 - V((.04, 0, L * .6))), tuple(p - d * .7 - V((.04, 0, L * .6))), tuple(p - V((0, 0, L)))]; f += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
        o = k.add("moss", v, f, moss); [u.objects.unlink(o) for u in list(o.users_collection)]; objs.objects.link(o)
    def cypress(seed, h=13):
        r = random.Random(seed); v, f = [], []; S_ = 22; Z = [-.8, 0, .25, .6, 1.1, 1.8, 3, 6, h * .8, h]
        for z in Z:
            rad = (.26 + .75 * math.exp(-max(0, z) / .75)) * (1 - .8 * max(0, z) / h)
            for i in range(S_): a = i / S_ * math.tau; q = rad * (1 + .22 * math.exp(-max(0, z) / 1.4) * math.sin(a * 6 + seed)); v.append((q * math.cos(a), q * math.sin(a), z))
        for j in range(len(Z) - 1): f += [(j * S_ + i, j * S_ + (i + 1) % S_, (j + 1) * S_ + (i + 1) % S_, (j + 1) * S_ + i) for i in range(S_)]
        o = [k.add("trunk", v, f, brm, True)]; lv2, lf2, sp = [], [], []
        for i in range(17):
            z = h * (.42 + .56 * i / 16); L = (1 - i / 17) * 2.6 + .7; a = i * 2.4 + r.uniform(-.3, .3); e = V((math.cos(a) * L, math.sin(a) * L, z + .3)); o.append(k.tube([(0, 0, z - .2), tuple(e * .5 + V((0, 0, z * .5))), tuple(e)], .045, brm)); sp.append(tuple(e * .75 + V((0, 0, z * .25 - .1))))
            for _ in range(170 if not LITE else 60):
                u = r.uniform(.25, 1.1); c = V((e.x * u + r.gauss(0, .35), e.y * u + r.gauss(0, .35), z + .3 * u + r.gauss(0, .14))); s_ = r.uniform(.08, .18); d1 = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .3))).normalized() * s_; d2 = d1.cross(V((0, 0, 1))).normalized() * s_ * .45; j = len(lv2); lv2 += [tuple(c - d1), tuple(c - d2), tuple(c + d1), tuple(c + d2)]; lf2.append((j, j + 1, j + 2, j + 3))
        o.append(k.add("cypleaf", lv2, lf2, x.leafmats()[seed % 4])); c = x.coll(f"cyp{seed}", o); mossy(c, sp[:9], seed); return c
    CY = [cypress(s, h) for s, h in ((1, 13), (2, 11), (3, 15))]; OAK = []
    for s in (31, 32, 33): c = x.tree(s, 14.0, 7.4, 9000 if not LITE else 2200); r_ = random.Random(s); mossy(c, [(r_.uniform(-5, 5), r_.uniform(-5, 5), r_.uniform(5.6, 8)) for _ in range(16)], s); OAK.append(c)
    BUSH = [x.tree(s, 1.5, 1.3, 420) for s in (41, 42)]
    knee = x.coll("knee", [k._mesh("knee", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.16, radius2=.04, depth=.7), brm, (0, 0, .3), .02, True)])
    sw = []
    for i in range(64 if not LITE else 30):
        a, b = (R.uniform(-30, 30), R.uniform(12.5, 40)) if i > 9 else [(-8.5, 5), (-12, 2.2), (9.5, 4.5), (13, 9), (-7, 11), (6, 12.5), (-17, 5), (17.5, 3), (0, 13), (11, 1.4)][i]; sw.append(inst(CY[i % 3], (a, b, h0(a, b)), R.uniform(0, 360), R.uniform(.75, 1.15)))
        for _ in range(3): sw.append(inst(knee, (a + R.gauss(0, 1.1), b + R.gauss(0, .9), 0), 0, R.uniform(.7, 1.6)))
    vis(sw, [(0, LAWN)])
    pad = x.coll("pad", [k.add("pad", [(0, 0, 0)] + [(.2 * math.cos(a), .2 * math.sin(a), .012) for a in [RAD(15 + i * 330 / 14) for i in range(15)]], [(0, i, i + 1) for i in range(1, 15)], k.mat("padm", "#5C8F33", .5))])
    # swamp water with a whirlpool
    VC = V((.7, 2.5, 0)); wl = tr((0, .95), (.25, .9), (1.45, -.25), (1.7, -.6)); gxw = ax((-60, -4, 14), (-4, 6, 50), (6, 60, 14)); gyw = ax((.02, 7, 36), (7, 46, 13)); dp = lambda a, b: -1.05 * math.exp(-(math.hypot(a - VC.x, b - VC.y) / 1.05) ** 1.3)
    vm = k.mat("vortex", "#5F6B45", .07, 0, 0, .8); nd, li = vm.node_tree.nodes, vm.node_tree.links; vm.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .93
    geo, sub, ln, dv, ad, tv, vr, nz2, cr2, bp = (nd.new("ShaderNode" + s) for s in ("NewGeometry", "VectorMath", "VectorMath", "Math", "Math", "Value", "VectorRotate", "TexNoise", "ValToRGB", "Bump")); sub.operation = "SUBTRACT"; sub.inputs[1].default_value = tuple(VC); ln.operation = "LENGTH"; dv.operation = "DIVIDE"; ad.operation = "ADD"; ad.inputs[1].default_value = .55; nz2.inputs["Scale"].default_value = 1.9; nz2.inputs["Detail"].default_value = 6
    li.new(geo.outputs["Position"], sub.inputs[0]); li.new(sub.outputs[0], ln.inputs[0]); li.new(ln.outputs["Value"], ad.inputs[0]); li.new(tv.outputs[0], dv.inputs[0]); li.new(ad.outputs[0], dv.inputs[1]); li.new(sub.outputs[0], vr.inputs["Vector"]); li.new(dv.outputs[0], vr.inputs["Angle"]); li.new(vr.outputs[0], nz2.inputs["Vector"]); li.new(nz2.outputs["Fac"], cr2.inputs[0]); li.new(cr2.outputs[0], nd["Principled BSDF"].inputs["Base Color"]); li.new(nz2.outputs["Fac"], bp.inputs["Height"]); bp.inputs["Strength"].default_value = .7; bp.inputs["Distance"].default_value = .12; li.new(bp.outputs[0], nd["Principled BSDF"].inputs["Normal"])
    e_ = cr2.color_ramp.elements; e_[0].position, e_[1].position = .36, .66; e_[0].color, e_[1].color = (.028, .045, .018, 1), (.42, .47, .30, 1); q_ = e_.new(.52); q_.color = (.09, .12, .045, 1); q_ = e_.new(.6); q_.color = (.16, .2, .09, 1); k.key(tv.outputs[0], "default_value", 0, -9.0, "LINEAR"); k.key(tv.outputs[0], "default_value", 2, -24.0, "LINEAR")
    sww = x.grid("swampwater", gxw, gyw, dp, vm); sfr = k.add("swampfront", [(a, .02, dp(a, .02)) for a in gxw] + [(a, .02, -3) for a in gxw], [(i, i + len(gxw), i + len(gxw) + 1, i + 1) for i in range(len(gxw) - 1)], k.mat("swfront", "#4E5A38", .1, 0, 0, .5, alpha=.8)); bake(sww, "location", lambda t: (0, 0, wl(t)), t1=2); bake(sfr, "location", lambda t: (0, 0, wl(t)), t1=2); vis([sww, sfr], [(0, 1.75)])
    dr_ = [k.cyl(.92, .05, (VC.x, VC.y, .02), k.mat("hole", "#050505", .9), 0, 40), k.tube([(VC.x + 1.0 * math.cos(i / 24 * math.tau), VC.y + 1.0 * math.sin(i / 24 * math.tau), .05) for i in range(25)], .09, chrome)]; vis(dr_, [(0, 1.6)])
    def orbit(r0, a0, w_, t): u = max(0, 1 - t / 1.5); r_ = .25 + (r0 - .25) * u ** .8; a = a0 - w_ * (t + 1.6 * t * t) * (1.6 / (r_ + .5)); return VC.x + r_ * math.cos(a), VC.y + r_ * math.sin(a) * .85, a, r_
    for i in range(70 if not LITE else 34):
        e = inst(pad, (0, 0, 0), 0, R.uniform(.5, 1.5)); r0, a0 = R.uniform(1.0, 3.9), R.uniform(0, 6.28)
        def pf(t, r0=r0, a0=a0): a, b, _, _ = orbit(r0, a0, 1.7, t); return (a, max(.06, b), max(.03, wl(t) + dp(a, b) + .02))
        bake(e, "location", pf, t1=2); bake(e, "rotation_euler", lambda t, a0=a0: (0, .1, a0 - 5 * t), t1=2); vis([e], [(0, 1.62)])

    # ================================================================ the gator
    gsk, gbl, eyem = k.mat("gator", "#59662F", .5, 0, 0, .35, 0, .9, 16), k.mat("gbelly", "#C9BE86", .6), k.mat("geye", "#E7B416", .15, 0, 0, .8)
    def gator():
        P = [(-2.0, .02, .02, .1), (-1.6, .05, .1, .12), (-1.1, .1, .16, .15), (-.6, .17, .2, .18), (-.2, .27, .25, .2), (.3, .33, .27, .22), (.75, .3, .25, .21), (1.0, .22, .2, .2), (1.2, .23, .2, .2), (1.4, .2, .15, .19), (1.65, .125, .075, .17), (1.95, .11, .06, .165), (2.1, .09, .07, .165), (2.16, .03, .03, .165)]; S_ = 20; v, f, mi = [], [], []
        for a, hw, up, c in P: v += [(a, hw * math.cos(j / S_ * math.tau), c + (up if math.sin(j / S_ * math.tau) > 0 else up * .7) * math.copysign(abs(math.sin(j / S_ * math.tau)) ** .8, math.sin(j / S_ * math.tau))) for j in range(S_)]
        for i in range(len(P) - 1): f += [(i * S_ + j, (i + 1) * S_ + j, (i + 1) * S_ + (j + 1) % S_, i * S_ + (j + 1) % S_) for j in range(S_)]; mi += [1 if S_ * .55 < j < S_ * .95 else 0 for j in range(S_)]
        b = k.add("gbody", v, f, gsk, True); b.data.materials.append(gbl); b.data.polygons.foreach_set("material_index", mi); o = [b]; sc = []
        for i in range(24):
            a = -1.85 + i * .115; j = next(q for q in range(len(P)) if P[q][0] > a); u = (a - P[j - 1][0]) / (P[j][0] - P[j - 1][0]); hw, up, c = (P[j - 1][q] + (P[j][q] - P[j - 1][q]) * u for q in (1, 2, 3))
            for s in ((-.55, -.2, .2, .55) if hw > .15 else (-.3, .3)): sc.append((a, s * hw, c + up * math.sqrt(1 - s * s) * .97, .05 + hw * .1))
        v, f = [], []
        for a, y, z, h in sc: i = len(v); v += [(a - .05, y - .025, z), (a + .05, y - .025, z), (a + .05, y + .025, z), (a - .05, y + .025, z), (a - .025, y, z + h)]; f += [(i, i + 1, i + 4), (i + 1, i + 2, i + 4), (i + 2, i + 3, i + 4), (i + 3, i, i + 4)]
        o.append(k.add("scutes", v, f, k.mat("gdark", "#3E4A22", .55)))
        for s in (-1, 1):
            o += [k.ball(1, (1.27, s * .13, .39), gsk, (.1, .075, .075)), k.ball(.05, (1.31, s * .175, .41), eyem), k.ball(1, (1.33, s * .215, .412), black, (.012, .012, .035)), k.ball(1, (2.08, s * .04, .235), gsk, (.05, .03, .025))]
            for a in (.75, -.15): o += [k.tube([(a, s * .22, .2), (a + .08, s * .5, .22), (a + .02, s * .56, .03)], .075, gsk), k.ball(1, (a + .1, s * .58, .03), gsk, (.14, .09, .035))]
        v, f = [], []
        for i in range(17):
            for s in (-1, 1): a = 1.42 + i * .042; y = s * (.2 - .11 * min(1, (a - 1.4) / .28)); j = len(v); v += [(a - .014, y, .155), (a + .014, y, .155), (a, y + s * .02, .155), (a, y + s * .012, .1)]; f += [(j, j + 1, j + 3), (j + 1, j + 2, j + 3), (j + 2, j, j + 3)]
        o.append(k.add("teeth", v, f, k.mat("tooth", "#F7F1DC", .3))); return x.coll("gator", o)
    GT = gator(); G1 = inst(GT, (0, 0, 0), 0, 1.0)
    def g1p(t): a, b, an, r_ = orbit(2.6, -1.15, 1.05, t); return a, b, an, r_
    bake(G1, "location", lambda t: (g1p(t)[0], max(.75, g1p(t)[1]), max(-.1, wl(t) + dp(*g1p(t)[:2]) - .12)), t1=2); bake(G1, "rotation_euler", lambda t: (.25 * math.sin(t * 14), -.22, g1p(t)[2] - math.pi / 2), t1=2); vis([G1], [(0, 1.6)])

    # ================================================================ water splashes
    drops = []
    for i in range(5):
        r = random.Random(60 + i); bm = bmesh.new()
        for q in range(26): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(.006, .028) if q else .04, matrix=Matrix.Translation((r.gauss(0, .24), r.gauss(0, .24), r.gauss(0, .24))) @ Matrix.Diagonal((1, 1, r.uniform(1, 2.2), 1)))
        me = bpy.data.meshes.new("drops"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(dropm); drops.append(me)
    def splash(t, loc, size=1.0, n=14, push=(0, 0, 0), sound=True, gain=0):
        for i in range(n):
            o = bpy.data.objects.new("drops", drops[i % 5]); S.link(o); a = i / n * math.tau + R.uniform(-.3, .3); sp_ = size * R.uniform(1.0, 3.0); o.scale = (max(.7, min(1.9, size * R.uniform(.7, 1.2))),) * 3
            x.throw(o, t, V(loc) + V((math.cos(a), math.sin(a), 0)) * .3 * size, (math.cos(a) * sp_ + push[0], math.sin(a) * sp_ + push[1], R.uniform(3.2, 7.2) * size ** .5 + push[2]), -30, (3, 2, 4), 1.1, bounce=0); vis([o], [(t, t + 1.0)])
        k.dust(t, loc, size * .7, "#E3EDEE", 8)
        if sound: k.sound("splash", t, gain)
    splash(0, (3.5, 2.0, .9), 1.3, 18, (1, 0, 1), gain=2); splash(.35, (0, 1.4, .8), .9, 10, sound=False); splash(.8, (1.4, 1.6, .4), 1.0, 12, gain=-3)

    # ================================================================ driveway, yard things
    DX0, DX1 = 10.4, 14.3; dwy = [4.7 + i * .55 for i in range(11)] + [10.4 + i * .3 for i in range(15)]; dv_, df = [], []
    for z in (0, -.16):
        for a in dwy: dv_ += [(a, 2.5, z + .04), (a, 5.6, z + .04)]
    n_ = len(dwy); df = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n_ - 1)] + [(2 * i, 2 * n_ + 2 * i, 2 * n_ + 2 * i + 2, 2 * i + 2) for i in range(n_ - 1)] + [(2 * i + 1, 2 * i + 3, 2 * n_ + 2 * i + 3, 2 * n_ + 2 * i + 1) for i in range(n_ - 1)] + [(0, 1, 2 * n_ + 1, 2 * n_)]
    dw = rest(k.add("driveway", dv_, df, walkm)); P = [tuple(q.co) for q in dw.data.vertices]; dw.shape_key_add(name="Basis")
    for nm, i, w_ in (("D", 1, lambda a: max(0, min(1, (a - DX0) / (DX1 - DX0)))), ("B", 2, lambda a: 1)):
        s = dw.shape_key_add(name=nm); [setattr(q, "co", (p[0], p[1], p[2] - w_(p[0]))) for q, p in zip(s.data, P)]; keyed(s, i)
    vis([dw], [(LAWN, 1e9)]); dpil = [inst(pts, (a, y, 0)) for a in (5.4, 7.7, 10.1) for y in (2.75, 5.3)]
    for o in dpil: [k.key(o, "location", s[0], (o.location.x, o.location.y, -.1 - s[2]), "SINE") for s in STATE]
    vis(dpil, [(LAWN, 1e9)])
    pk_ = [((a, .06, .42), (.09, .03, .8)) for a in []]; fen = []
    for i in range(108): fen.append(((-13.9, .1 + i * .165, .45), (.03, .1, .86 + (.05 if i % 10 == 0 else 0))))
    for i in range(168): fen.append(((-13.9 + i * .165, 18.0, .45), (.1, .03, .86)))
    fen += [((-13.87, 9, z), (.04, 18, .07)) for z in (.25, .68)] + [((0, 17.97, z), (27.8, .04, .07)) for z in (.25, .68)]; fe = sinks(boxes("fence", fen, white)); vis([fe], [(LAWN, 1e9)])
    mb = k.group([k.box((.1, .1, 1.15), (0, 0, .57), white, .01), k.box((.22, .5, .16), (0, -.05, 1.2), navy, .02), k._mesh("mbtop", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=.11, radius2=.11, depth=.5), navy, (0, -.05, 1.28), .01, True), k.box((.02, .05, .26), (.13, .08, 1.4), red, .005), k.box((.02, .16, .09), (.13, .1, 1.5), red, .005)], (13.55, 1.2, 0), "mailbox"); mb.children[2].rotation_euler[0] = math.pi / 2; ride(mb); vis([mb], [(LAWN + .2, 1e9)])
    pinkm = k.mat("pink", "#F2719A", .35, 0, 0, .4); flam = x.coll("flamingo", [k.ball(1, (0, 0, .75), pinkm, (.2, .1, .12)), k.tube([(.15, 0, .8), (.28, 0, .95), (.2, 0, 1.12), (.27, 0, 1.27), (.36, 0, 1.22)], .032, pinkm), k.ball(.05, (.33, 0, 1.24), pinkm), k.tube([(.36, 0, 1.23), (.43, 0, 1.17)], .02, black)] + [k.cyl(.009, .7, (a, 0, .33), steel, 0, 8) for a in (-.05, .05)] + [k.ball(1, (-.16, 0, .8), pinkm, (.13, .06, .07))])
    for i, (a, b, r_) in enumerate(((-11.0, .8, 200), (-11.9, 1.6, 150), (6.2, .8, -20), (-12.9, 4.9, 40))): o = ride(inst(flam, (a, b, 0), r_, 1.1)); vis([o], [(LAWN + .2, 1e9)])
    grl = k.group([k.ball(1, (0, 0, .85), black, (.34, .34, .26)), k.cyl(.35, .03, (0, 0, .86), steel, .005), k.box((.2, .04, .04), (0, -.3, 1.08), wood, .01)] + [k.cyl(.018, .8, (.22 * math.cos(a), .22 * math.sin(a), .4), steel, 0, 8) for a in (0, 2.1, 4.2)], (8.8, 7.3, 0), "grill"); ride(grl); vis([grl], [(LAWN + .2, 1e9)])
    for a, b, i, s in ((-11, 12.5, 0, .62), (9.5, 13.5, 1, .58), (-1, 21, 2, .62), (12.4, 21, 0, .5), (-17.5, 8, 2, .55)): o = ride(inst(OAK[i], (a, b, 0), R.uniform(0, 360), s)); vis([o], [(LAWN, 1e9)])
    for i in range(16): a = (-4.4 + i * .62) if i < 15 else 0; o = ride(k.model("shrub_04" if i % 2 else "shrub_02", (-13.4, 5.5 + i * .8, 0), R.uniform(0, 360), R.uniform(.5, .8))); vis([o], [(LAWN, 1e9)])

    # ================================================================ neighborhood: shotgun houses, oaks, poles, cars
    def shotgun(seed, wall, dc):
        r = random.Random(seed); m = x.island(k.mat(f"wall{seed}", wall, .6), .92, 1.06); ml = [m, trim, shut if seed % 2 else k.mat("shut2", "#7B2F2A", .5), k.mat(f"door{seed}", dc, .4), glass, floorm, brick, dark, conc]; w, d, h = 2.6, 11.0, 3.2; o = []; b0 = .55
        o += [((s * w, d / 2, b0 + .08 + i * .2), (.05, d - 1.6, .19), 0) for i in range(16) for s in (-1, 1)] + [((0, 1.65 if q == 0 else d - .8, b0 + .08 + i * .2), (2 * w, .05, .19), 0) for i in range(16) for q in (0, 1)] + [((0, d / 2 + .4, b0 + 1.6), (2 * w - .06, d - 1.8, 3.1), 0), ((0, d / 2, b0 - .06), (2 * w + .1, d, .14), 5)]
        for a in (-1.55, 0, 1.55): dr__ = a == 0; o += [((a, 1.6, b0 + (1.2 if dr__ else 1.5)), (.95, .06, 2.3 if dr__ else 1.7), 3 if dr__ else 4)] + [((a + s * .55, 1.58, b0 + (1.2 if dr__ else 1.5)), (.14 if dr__ else .3, .07, 2.4 if dr__ else 1.75), 1 if dr__ else 2) for s in (-1, 1)] + [((a, 1.58, b0 + 2.45), (1.3, .1, .14), 1)]
        for y in (4, 6.5, 9): o += [((s * (w + .02), y, b0 + 1.6), (.06, .95, 1.6), 4) for s in (-1, 1)] + [((s * (w + .04), y + q * .62, b0 + 1.6), (.06, .28, 1.65), 2) for s in (-1, 1) for q in (-1, 1)]
        o += [((a, .12, b0 + 1.62), (.15, .15, 3.1), 1) for a in (-2.45, -.85, .85, 2.45)] + [((0, .12, b0 + 3.15), (2 * w + .1, .2, .24), 1)] + [((s * 1.65, .12, b0 + z), (1.6, .06, .07), 1) for s in (-1, 1) for z in (.25, .95)] + [((s * (.95 + i * .2), .12, b0 + .6), (.04, .04, .68), 1) for s in (-1, 1) for i in range(8)] + [((0, -.3 - i * .28, b0 - .12 - i * .16), (1.5, .3, .1), 5) for i in range(3)] + [((a, y, b0 / 2 - .1), (.4, .4, b0 + .1), 6) for a in (-2.3, 0, 2.3) for y in (.3, 3, 6, 9, 10.7)]
        g = [boxes("shot", o, ml)]; t_ = b0 + h
        for s in (-1, 1): g.append(x.side("shroof", [(0, t_ + 1.75), (s * (w + .4), t_ - .05), (s * (w + .4), t_ + .07), (0, t_ + 1.9)], -.3, d + .3, shing))
        g += [x.side("gable", [(-w, t_ - .02), (w, t_ - .02), (0, t_ + 1.7)], y, y + .06, m) for y in (.05, d - .3)] + [k.cyl(.3, .08, (0, .04, t_ + .7), trim, .01, 24), k.box((.6, .6, 1.5), (.9, 7, t_ + 1.6), brick, .02)]; g[-2].rotation_euler[0] = math.pi / 2; return x.coll(f"shot{seed}", g)
    SH = [shotgun(i, c, d) for i, (c, d) in enumerate((("#E8A33D", "#2F5C8A"), ("#D9675A", "#F2E3B5"), ("#8DB56B", "#A32A22"), ("#E9D9A6", "#27625A"), ("#B08CC4", "#F0C040"), ("#5E9DB8", "#C8432B"), ("#F1F0E8", "#1D3E66")))]
    hood = []; n_ = 0
    for a in (-24.5, -17.5, -10.5, -3.5, 3.5, 10.0, 27.0):
        for b in (32.5, 57.5, 70):
            if b > 60 and (a < 6 or a > 20): continue
            hood.append((a, b, n_)); n_ += 1
    hood += [(-20.5, 3.5, 3)] + [(a, 21.5, i + 2) for i, a in enumerate((-24.5, -17.8))]
    for a, b, i in hood: o = ride(inst(SH[i % 7], (a, b, 0), R.uniform(-1.5, 1.5), R.uniform(.94, 1.06))); vis([o], [(LAWN, 1e9)])
    for i in range(46 if not LITE else 20): a, b = R.choice([(R.uniform(-28, 13), 44 + R.uniform(0, 3)), (R.uniform(-28, 13), R.uniform(66, 69)), (R.uniform(25, 40), R.uniform(44, 50)), (R.uniform(-27, 12), 31.5), (R.uniform(-28, 38), R.uniform(82, 92))]); o = ride(inst(OAK[i % 3], (a, b, 0), R.uniform(0, 360), R.uniform(.36, .6))); vis([o], [(LAWN, 1e9)])
    far = []
    for i in range(150 if not LITE else 50): a, b = R.choice([(R.uniform(52, 200), R.uniform(2, 100)), (R.uniform(-215, -200), R.uniform(0, 380)), (R.uniform(56, 120), R.uniform(1, 40))]); far.append(inst((OAK + CY)[i % 6], (a, b, max(-1, h0(a, b))), R.uniform(0, 360), R.uniform(.6, 1.0)))
    pw, wires = [], []; PY = [20 + i * 16 for i in range(5)]
    for y in PY: pw += [((23.9, y, 4.6), (.26, .26, 9.4)), ((23.9, y, 8.6), (2.3, .12, .14)), ((23.9, y, 7.7), (1.7, .12, .14))] + [((23.9 + q, y, 8.76), (.08, .08, .2)) for q in (-1.05, -.5, .5, 1.05)] + [((23.55, y, 7.0), (.42, .42, .8))]
    po_ = sinks(boxes("poles", pw, k.tex("wood_planks", 1.3, tint=(1.0, .8, .62)), .01)); wr = []
    for q in (-1.05, -.5, .5, 1.05):
        for a, b in zip(PY, PY[1:]): wr += [((23.9 + q, a + (b - a) * i / 8, 8.86 - 1.6 * (i / 8) * (1 - i / 8)), (23.9 + q, a + (b - a) * (i + 1) / 8, 8.86 - 1.6 * ((i + 1) / 8) * (1 - (i + 1) / 8)), .025) for i in range(8)]
    vis([po_, sinks(beams("wires", wr, black))], [(LAWN, 1e9)])
    hyd = k.group([k.cyl(.13, .6, (0, 0, .3), red, .02, 20), k.ball(1, (0, 0, .62), red, (.14, .14, .13)), k.cyl(.05, .1, (0, 0, .77), chrome, .01, 6), k.cyl(.2, .06, (0, 0, .04), red, .01, 20)] + [k.box((.42, .13, .13), (0, 0, .45), chrome, .03)], (14.7, 1.0, .12), "hydrant"); ride(hyd, off=.12); vis([hyd], [(LAWN, 1e9)])
    def car(col, kind):
        g = x.empty("car"); m = k.mat("car" + col, col, .25, .2, 0, 1); bus = kind == "bus"; L_ = 9.5 if bus else 4.2
        if bus: o = [k.box((2.3, L_, 2.5), (0, 0, 1.65), m, .16), k.box((2.34, L_ - .8, .95), (0, 0, 2.1), glass, .05), k.box((2.0, L_ + .04, 1.1), (0, 0, 2.0), glass, .05), k.box((2.36, L_ - .2, .12), (0, 0, 1.35), k.mat("stripe2", "#F4F4EE", .3), .02)]; wy = 3.1
        else:
            pr = [(-2.1, .35), (-2.1, .85), (-1.95, 1.0), (-1.15, 1.08), (-.6, 1.55), (.9, 1.58), (1.6, 1.12), (2.05, 1.02), (2.1, .5), (2.05, .35)]; bd = x.side("body", pr, -.86, .86, m, .07); bd.rotation_euler[2] = math.pi / 2; wn = x.side("glass", [(-1.0, 1.1), (-.55, 1.5), (.85, 1.52), (1.42, 1.12)], -.875, .875, glass, .03); wn.rotation_euler[2] = math.pi / 2; o = [bd, wn, x.beams("ws", [((-.68, -1.14, 1.12), (.68, -1.14, 1.12), .02)], glass)]; wy = 1.32
            ws = k.add("wsh", [(-.7, -1.12, 1.12), (.7, -1.12, 1.12), (.62, -.62, 1.555), (-.62, -.62, 1.555)], [(0, 1, 2, 3)], glass); o.append(ws)
        for s in (-1, 1):
            o += [k.box((.36, .06, .16), (s * (.95 if bus else .6), -L_ / 2 - .01, .78), lightw, .03), k.box((.3, .06, .16), (s * (.95 if bus else .62), L_ / 2 + .01, .85), lightr, .03)]
            for q in (-1, 1): w = k.cyl(.45 if bus else .33, .24, (s * (1.08 if bus else .8), q * wy, .45 if bus else .33), tire, .04); w.rotation_euler[1] = math.pi / 2; h_ = k.cyl(.22, .26, (s * (1.09 if bus else .81), q * wy, .45 if bus else .33), hub, .02); h_.rotation_euler[1] = math.pi / 2; o += [w, h_]
        x.par(o, g); return g
    parked = [("#C8261D", 16.15, 14, 0), ("#F1F1EC", 16.15, 22, 0), ("#2F6DB3", 21.65, 11, 180), ("#F2C21B", 21.65, 36, 180), ("#3C7D4B", 16.15, 43, 0), ("#D9782B", 21.65, 62, 180)]
    for c, a, b, r_ in parked: g = car(c, "car"); g.location = (a, b, 0); g.rotation_euler[2] = RAD(r_); ride(g, off=.03); vis([g], [(LAWN, 1e9)])
    def driving(c, kind, lane, y0, v_, t0, t1):
        g = car(c, kind); g.rotation_euler[2] = 0 if v_ < 0 else math.pi; bake(g, "location", lambda t: (lane, y0 + v_ * (t - t0), gz(lane, y0 + v_ * (t - t0), t) + .03), t0=t0 - .1, t1=t1); vis([g], [(t0, t1)])
    driving("#F2C21B", "bus", 18.05, 60, -9, 36.0, 41.6); driving("#7FB6C9", "car", 20.1, 6, 8, 36.2, 41.6); driving("#C8261D", "car", 17.95, 70, -9, 56.5, 63); driving("#2B2F36", "car", 19.9, 5, 8, 57.5, 64.5)
    def wheel(r, w, parent, loc):
        e = x.empty("wheel", loc, parent); o = [k.cyl(r, w, (0, 0, 0), black, .05, 40), k.cyl(r * .58, w + .02, (0, 0, 0), steel, .02, 28), k.cyl(r * .2, w + .1, (0, 0, 0), chrome, .02, 16)]
        for q in o: q.rotation_euler[0] = math.pi / 2
        o.append(boxes("tread", [((0, 0, 0), (.001, .001, .001))], black)); s = 26; bm = bmesh.new()
        for q in range(s):
            a = q / s * math.tau
            for sg in (-1, 1):
                vs = [bm.verts.new((math.cos(a + sg * .03 + d) * rr_, sg * w * .27 + y * w * .2, math.sin(a + sg * .03 + d) * rr_)) for rr_ in (r - .02, r + .022) for d, y in ((-.07, -1), (.07, -1), (.07, 1), (-.07, 1))]
                for fc in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([vs[c] for c in fc])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o[-1].data); bm.free()
        o.append(boxes("nuts", [((math.cos(q / 8 * math.tau) * r * .4, sg * (w / 2 + .02), math.sin(q / 8 * math.tau) * r * .4), (.05, .04, .05)) for q in range(8) for sg in (-1, 1)], chrome)); return x.par(o, e) and e
    def heap(n, seed, x0=-4.0, x1=1.25, z0=2.3, hh=.75, rad=.135):
        r = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1); bv = [tuple(q.co) for q in bm.verts]; bf = [[q.index for q in c.verts] for c in bm.faces]; bm.free(); v, f = [], []
        for i in range(n):
            a, b = r.uniform(x0, x1), r.uniform(-1.05, 1.05); u = (a - (x0 + x1) / 2) / ((x1 - x0) / 2); z = z0 + hh * max(0, 1 - u * u) * (1 - (b / 1.15) ** 2) + r.uniform(-.05, .05); j, c = len(v), rad * r.uniform(.9, 1.08)
            v += [(a + p * c, b + q * c, z + w * c) for p, q, w in bv]; f += [[j + q for q in fc] for fc in bf]
        return k.add("heap", v, f, orangem, True)
    def truck(name, cabm, bodym, kind="dump"):
        """Front looks to +x, origin on the ground. About 45 parts plus wheels."""
        T = x.empty(name); o = []; add = o.append
        add(x.side("cab", [(1.72, .78), (3.98, .78), (4.06, 1.35), (3.98, 1.86), (3.62, 2.86), (3.44, 2.98), (1.72, 3.0)], -1.18, 1.18, cabm, .07))
        ws = k.box((.05, 2.02, .98), (3.845, 0, 2.34), glass, .02); ws.rotation_euler[1] = -.346; add(ws)
        for s in (-1, 1):
            add(x.side("window", [(2.2, 1.92), (3.72, 1.92), (3.42, 2.7), (2.2, 2.7)], s * 1.17, s * 1.2, glass, .012)); add(boxes("door", [((2.13, s * 1.185, 1.85), (.02, .02, 1.95)), ((3.76, s * 1.185, 1.35), (.02, .02, .95)), ((2.95, s * 1.185, .9), (1.65, .02, .02)), ((2.35, s * 1.21, 1.68), (.24, .05, .05))], dark))
            add(boxes("steps", [((3.0, s * 1.2, .62), (.55, .16, .05)), ((3.0, s * 1.2, .36), (.55, .16, .05))], steel, .01)); add(beams("mirror", [((3.72, s * 1.18, 2.5), (3.95, s * 1.46, 2.55), .04), ((3.72, s * 1.18, 1.95), (3.95, s * 1.46, 1.95), .04)], dark)); add(k.box((.1, .24, .72), (3.95, s * 1.46, 2.25), dark, .03))
            add(k.box((.08, .42, .24), (4.06, s * .82, 1.02), lamp, .03)); add(k.box((.09, .14, .24), (4.05, s * 1.1, 1.02), amber, .02)); add(k.cyl(.085, 2.5, (1.58, s * .98, 2.35), chrome, .01, 20)); add(k.cyl(.12, .9, (1.58, s * .98, 1.9), steel, .02, 20))
            arch = [(2.7 + .68 * math.cos(q / 12 * math.pi), .52 + .68 * math.sin(q / 12 * math.pi)) for q in range(13)]; add(x.side("arch", arch + [(p * .93 + 2.7 * .07, z * .93 + .52 * .07) for p, z in arch[::-1]], s * .86, s * 1.26, dark, .01))
            add(k.box((.05, .24, .16), (-4.24 if kind == "dump" else -3.4, s * .92, .98), tail, .02)); add(k.box((.03, .62, .5), (-4.12 if kind == "dump" else -3.3, s * .95, .5), dark, .01))
        add(k.box((.16, 2.46, .34), (4.06, 0, .68), dark, .06)); add(boxes("grille", [((4.07, 0, 1.12 + q * .11), (.05, 1.15, .05)) for q in range(5)] + [((4.04, 0, 1.34), (.05, 1.25, .62), 1)], [chrome, dark], .008)); add(k.box((.3, 2.1, .06), (3.72, 0, 2.98), cabm, .02)); add(boxes("rooflamps", [((3.2, q * .42, 3.05), (.14, .16, .09)) for q in range(-2, 3)], amber, .02)); add(boxes("wiper", [((3.98, -.35, 1.95), (.03, .6, .03)), ((3.98, .45, 1.95), (.03, .6, .03))], dark))
        rear = -4.2 if kind == "dump" else -3.4; add(boxes("rails", [(((1.8 + rear) / 2, s * .42, .84), (1.8 - rear, .12, .26)) for s in (-1, 1)] + [((q, 0, .84), (.12, .84, .16)) for q in (1.2, 0, -1.2, -2.5, rear + .1)], dark, .01)); add(k.cyl(.31, 1.3, (.75, -1.0, .72), chrome, .04, 28)); o[-1].rotation_euler[1] = math.pi / 2; add(boxes("straps", [((.4, -1.0, .72), (.06, .68, .68)), ((1.1, -1.0, .72), (.06, .68, .68))], dark, .02)); add(k.box((1.0, .5, .5), (.75, .98, .72), dark, .04))
        full = []
        if kind == "dump":
            wt = .07; L0, L1 = -4.2, 1.45; add(boxes("bin", [((-1.38, s * 1.2, 1.78), (L1 - L0, wt, 1.24)) for s in (-1, 1)] + [((L0, 0, 1.78), (wt, 2.4, 1.24)), ((L1, 0, 1.92), (wt, 2.4, 1.52)), ((-1.38, 0, 1.18), (L1 - L0, 2.4, .1))], bodym, .02))
            add(boxes("ribs", [((L0 + .02 + q * (L1 - L0) / 8, s * 1.26, 1.78), (.1, .07, 1.24)) for q in range(9) for s in (-1, 1)] + [((-1.38, s * 1.26, 2.4), (L1 - L0 + .1, .1, .12)) for s in (-1, 1)] + [((L0 - .05, q * .58, 1.78), (.07, .1, 1.24)) for q in range(-2, 3)] + [((L0 - .05, 0, 2.4), (.1, 2.5, .12))], bodym, .015))
            add(k.box((1.7, .02, .5), (-1.38, -1.3, 1.8), cabm, .005)); t_ = k.text("ORANGES", .33, (-1.38, -1.315, 1.8), white); add(t_)
            full = [heap(520, 3), k.box((5.4, 2.24, 1.1), (-1.38, 0, 1.75), orangem, 0)]; ax = (2.7, -1.95, -3.15)
        else:
            add(boxes("towdeck", [((-.9, 0, 1.1), (4.7, 2.3, .22)), ((.9, 0, 1.6), (.9, 2.3, .8)), ((-.6, 1.05, 1.4), (1.7, .2, .4)), ((-.6, -1.05, 1.4), (1.7, .2, .4))], cabm, .04)); add(beams("boom", [((.6, s * .35, 1.4), (-3.7, s * .16, 3.1), .16) for s in (-1, 1)] + [((-1.6, s * .28, 1.2), (-2.3, s * .24, 2.5), .13) for s in (-1, 1)] + [((-3.7, -.3, 3.1), (-3.7, .3, 3.1), .2)], dark, .015)); add(k.cyl(.3, .8, (.1, 0, 1.55), rope, .02)); o[-1].rotation_euler[0] = math.pi / 2
            add(boxes("beacon", [((2.6, 0, 3.1), (.35, 1.5, .16)), ((2.6, 0, 3.02), (.2, 1.0, .06), 1)], [amber, dark], .03)); add(boxes("hazard", [((-.9 + q * .5, -1.16, 1.1), (.24, .02, .2)) for q in range(-4, 5)], dark)); ax = (2.7, -2.1)
        x.par(o, T); W = [wheel(.52, .32, T, (q, s * 1.09, .52)) for q in ax for s in (-1, 1)]; W += [wheel(.52, .3, T, (q, s * .74, .52)) for q in ax[1:] for s in (-1, 1)]; x.par(full, T); return T, W, full, o

    # ================================================================ three feet down: rule, board, pickup off the ramp
    T3 = A("feet"); ru = x.rule(.92, (-5.05, -.06, -.92), "z", .17, .31); vis([ru], [(T3 - .3, 17.6)]); x.fall(ru, T3 - .02, 3); b3 = x.sign("3 FT", 1.15, .5, (-5.85, -.06, -.72), 0, .34, 0); vis([b3], [(T3 - .25, 17.6)]); x.fall(b3, T3 + .06, 3); flash(k.mats["board"], T3 + .02, T3 + .4); k.sound("wood", T3)
    YD = A("drops"); k.sound("impact", YD + .3, 3); k.sound("dirt", YD, 2); k.sound("rock", YD + .7, 1); [k.dust(YD + .3 + .5 * (i % 2), (-13 + i * 2.2, -.05, -.5), 1.1, "#7A6248", 7) for i in range(12)]; clods(YD + .3, 36, ((-13, 13), (-.1, .4), (-.5, -.2)), 1.8, 3, fr(-.9), 1.0)
    pick = x.empty("pickup"); pm_ = k.mat("pickm", "#C22A1E", .22, .1, 0, 1); po = [x.side("pbody", [(-2.65, .5), (-2.65, 1.12), (-.35, 1.12), (-.3, 1.2), (1.25, 1.2), (2.4, 1.1), (2.62, .95), (2.65, .5)], -.95, .95, pm_, .06), x.side("pcab", [(-.42, 1.15), (-.32, 1.82), (.72, 1.86), (1.35, 1.2)], -.86, .86, pm_, .05), k.box((.05, 1.5, .6), (1.06, 0, 1.52), glass, .02), k.box((.04, 1.4, .45), (-.41, 0, 1.52), glass, .02), boxes("pbed", [((-1.5, 0, 1.135), (2.1, 1.6, .02))], black), boxes("ptrim", [((2.67, 0, .62), (.12, 1.9, .2), 0), ((-2.68, 0, .62), (.12, 1.9, .18), 0), ((2.62, 0, .92), (.06, 1.1, .22), 1), ((0, .97, .52), (2.2, .06, .08), 0), ((0, -.97, .52), (2.2, .06, .08), 0)], [chrome, dark], .02)]
    po[2].rotation_euler[1] = -.75
    for s in (-1, 1): po += [x.side("pwin", [(-.25, 1.24), (-.2, 1.74), (.66, 1.78), (1.12, 1.24)], s * .865, s * .885, glass, .01), k.box((.06, .32, .2), (2.62, s * .74, .93), lamp, .03), k.box((.05, .16, .3), (-2.66, s * .84, .92), tail, .02), k.box((.1, .16, .14), (1.12, s * 1.06, 1.32), pm_, .03), boxes("pdoor", [((-.36, s * .955, .9), (.015, .015, .6)), ((.95, s * .955, .9), (.015, .015, .6)), ((-.12, s * .97, 1.05), (.16, .03, .04))], dark)] + [x.side("parch", [(c + .47 * math.cos(q / 12 * math.pi), .42 + .47 * math.sin(q / 12 * math.pi)) for q in range(13)], s * .93, s * .965, dark, .01) for c in (-1.65, 1.65)]
    x.par(po, pick); PWH = [wheel(.4, .26, pick, (c, s * .84, .4)) for c in (-1.65, 1.65) for s in (-1, 1)]; JT = A("ski") + .02; LD = A("jump") + .32
    def pickp(t):
        if t < JT: a = DX0 + 2.2 - (t - JT) * 11.5
        elif t < LD: a = DX0 + 2.2 - (t - JT) * 7.6
        else: u = min(1, (t - LD) / .35); a = DX0 + 2.2 - (LD - JT) * 7.6 - .28 * u * (2 - u)
        rz_ = lambda q: .06 - state(t)[0] * max(0, min(1, (q - DX0) / (DX1 - DX0))) - state(t)[1]; f_, r_ = rz_(a - 1.65), rz_(a + 1.65); z, p = (f_ + r_) / 2, math.atan2(f_ - r_, 3.3)
        if JT <= t < LD: u = (t - JT) / (LD - JT); z = z * 0 + (-.42 * (1 - u) + .06 * u) - state(t)[1] + 4 * 1.25 * u * (1 - u); p = RAD(17 - 26 * u)
        elif t >= LD: z += .07 * math.sin((t - LD) * 18) * math.exp(-(t - LD) * 6)
        return a, z, p
    bake(pick, "location", lambda t: (pickp(t)[0], 4.05, pickp(t)[1]), t0=14.8); bake(pick, "rotation_euler", lambda t: (0, -pickp(t)[2], math.pi), t0=14.8); vis([pick], [(15.0, 1e9)]); [bake(w_, "rotation_euler", lambda t: (0, -(pickp(t)[0]) / .4, 0), t0=14.8, t1=18) for w_ in PWH]; k.sound("engine", 15.05, 1); k.sound("whoosh", JT, 2); k.sound("impact", LD, 3); k.sound("metal", LD + .05, 1); [k.dust(LD, (6 + i, 3.0, .1), .9, n=6) for i in range(4)]; [k.dust(JT - .1 + i * .06, (DX0 + 3 - i * .4, 3.2, -.5), .6, n=5) for i in range(5)]
    can_ = k.group([k.cyl(.27, .7, (0, 0, .35), k.mat("trash", "#4C7A56", .5), .02, 24), k.cyl(.3, .06, (0, 0, .73), k.mats["trash"], .02, 24)], (5.2, 3.2, .06), "trashcan"); vis([can_], [(LAWN + .2, 34)]); x.throw(can_, LD + .1, (5.2, 3.2, .06), (-.6, -3.4, 4.2), lambda a, b: .3 if b > 2.4 else gz(5, .8, 17), (6, 3, 2), 1.5)
    hoop = k.group([k.cyl(.05, 3.3, (0, 0, 1.6), steel, .01, 12), k.box((1.1, .05, .75), (0, -.2, 3.2), white, .02), k.box((.45, .06, .35), (0, -.21, 3.1), red, .01), k.tube([(.22 * math.cos(i / 12 * math.tau), -.46 + .22 * math.sin(i / 12 * math.tau), 2.95) for i in range(13)], .014, red)], (9.6, 5.9, 0), "hoop"); ride(hoop, d=0); vis([hoop], [(LAWN, 1e9)])

    # ================================================================ giant sponge, board
    SP = A("shrinks") + .25; spm = k.mat("sponge", "#EDC04B", .95, 0, 0, 0, 0, 1.0, 26); sb = bmesh.new(); bmesh.ops.create_cube(sb, size=1); bmesh.ops.subdivide_edges(sb, edges=sb.edges, cuts=22, use_grid_fill=True)
    pits = [V((R.uniform(-1.4, 1.4), R.uniform(-.65, .65), R.uniform(0, 1.05))) for _ in range(260)]
    for q in sb.verts:
        p = V((q.co.x * 2.8, q.co.y * 1.3, (q.co.z + .5) * 1.05)); n_ = V((q.co.x ** 7 * 128 * .06, q.co.y ** 7 * 128 * .06, q.co.z ** 7 * 128 * .06)); p = p - n_
        for c in pits:
            d = (p - c).length
            if d < .12: p = p + (V((0, 0, .5)) - V((p.x * .3, p.y * .7, p.z))).normalized() * .10 * (1 - d / .12)
        q.co = p
    me = bpy.data.meshes.new("sponge"); sb.to_mesh(me); sb.free(); me.materials.append(spm); me.shade_smooth(); spo = bpy.data.objects.new("sponge", me); S.link(spo); hol = [k.ball(1, (0, 0, 0), k.mat("pit", "#7A5516", 1), (r_, .02, r_ * .8)) for r_ in [R.uniform(.02, .06) for _ in range(70)]]
    for o in hol: o.location = (R.uniform(-1.3, 1.3), -.635, R.uniform(.08, .97)); o.parent = spo
    spc = ride(x.empty("spongebase", (-8.5, 1.2, 0))); spo.parent = spc; spo.scale = (1.35,) * 3; vis([spo], [(SP - .3, 26.9)]); x.fall(spo, SP, 5); k.sound("thud", SP, 2); DS = A("sponge")
    for t, v_ in ((SP + .1, (1.35, 1.35, 1.35)), (DS + .6, (1.05, 1.1, .38))): k.key(spo, "scale", t, v_, "SINE")
    x.fade(spm, k.mat("spdry", "#A9793A", .95), ((SP, 0), (DS + .6, .8))); k.sound("wood", DS + .1, -6)
    SB = A("subsidence"); bs = x.sign("SUBSIDENCE", 5.4, 1.05, (0, -.3, -3.0), 0, .78, 1.5, mat=k.mat("board2", "#F4F1E6", .6)); vis([bs], [(SB - .3, 27.0)]); x.fall(bs, SB, 5); flash(k.mats["board2"], SB + .02, SB + .5); k.sound("impact", SB, 1); k.sound("dirt", SB + .05, 1); [k.dust(SB + .1, (-13 + i * 2.4, -.05, -1), .9, "#7A6248", 6) for i in range(11)]

    # ================================================================ truck with dirt
    TK, TWH, full, tparts = truck("dump", navy, yel); TB0, TB1, TL = 26.2, A("truck") + .55, 29.6; tilt = x.empty("tilt", (-4.1, 0, 1.15), TK)
    for o in list(tparts) + list(full):
        if o.name.split(".")[0] in ("bin", "ribs", "heap") or abs(o.location.x + 1.38) < .01:
            if o.type == "FONT" or abs(o.location.y + 1.3) < .01: x.remove([o]); continue
            o.parent = tilt; o.location = V(o.location) - V((-4.1, 0, 1.15))
    F0, F1 = A("more") - .1, A("dirt", 2) + .35; bake(tilt, "rotation_euler", lambda t: (0, -RAD(46) * (sm(F0 - .45, F0 + .1, t) - sm(28.7, 29.5, t)), 0), t0=26, t1=32); [k.key(full[0], "scale", t, (1, 1, v_), "SINE") for t, v_ in ((F0, 1), (F1, .3))]
    txp = lambda t: 13.0 + 17 * (1 - sm(TB0, TB1, t)) + 24 * max(0, t - TL) ** 1.6 * .4; bake(TK, "location", lambda t: (txp(t), 1.32, gz(min(22, txp(t)), 1, t) + .02 + (.8 * sm(29.7, 31, t) if t > 29.7 else 0)), t0=26, t1=32.2); TK.scale = (.9,) * 3; vis([TK], [(TB0 - .1, 32)]); [bake(w_, "rotation_euler", lambda t: (0, txp(t) / .47, 0), t0=26, t1=32) for w_ in TWH]; k.sound("engine", TB0, 1); k.sound("metal", F0 - .3, -2); k.sound("dirt", F0, 3); k.sound("dirt", F0 + .45, 3)
    hf = lambda a, b: sm(-13.8, -12, a) * (1 - sm(8.6, 12.4, a)) * (1 - sm(11, 15, b)); fx, fy = ax((-13.8, 12.6, 60)), ax((-.012, 1.6, 6), (1.6, 15, 24)); FILL = x.grid("fill", fx, fy, lambda a, b: hf(a, b) * (1 + .10 * noise.noise(V((a * 1.7, b * 1.7, 0))) + .05 * noise.noise(V((a * 5, b * 5, 3)))), dirtm)
    FR = k.add("fillface", [(a, -.012, hf(a, 0) * (1 + .10 * noise.noise(V((a * 1.7, -.02, 0))) + .05 * noise.noise(V((a * 5, -.06, 3))))) for a in fx] + [(a, -.012, 0) for a in fx], [(i, i + len(fx), i + len(fx) + 1, i + 1) for i in range(len(fx) - 1)], dirtm)
    FH = [(F0, .02), (F1, 1.2), (A("keeps") + .05, 1.2), (A("sinking") + .55, .38), (36.2, .38)]; fh = tr(*FH)
    for o in (FILL, FR):
        bake(o, "location", lambda t: (0, 0, gz(0, 1, t)), t0=27, t1=36.4); bake(o, "scale", lambda t: (1, 1, fh(t)), t0=27, t1=36.4); vis([o], [(F0, 36.05)])
    for i in range(210 if not LITE else 80): e = inst(clod, (0, 0, 0), 0, R.uniform(1, 3.4)); t_ = F0 + R.uniform(0, .75); x.throw(e, t_, (R.uniform(7.9, 8.8), R.uniform(.4, 2.2), .55), (-R.uniform(1, 9.5), R.uniform(-1, 1.4), R.uniform(.5, 4.2)), lambda a, b, r=R.uniform(-.1, .1): -.2 + r if b > .05 else -30, (6, 5, 3), 1.2); vis([e], [(t_, t_ + 1.1)])
    [k.dust(F0 + i * .09, (8 - i * 1.6, .5, -.3), 1.6, "#9A7B58", 9) for i in range(9)]; KS = A("keeps"); k.sound("dirt", KS, 2); k.sound("dirt", A("sinking"), 2); [k.dust(KS + .1 + .07 * i, (-12 + i * 2, -.05, -.4), .9, "#7A6248", 6) for i in range(11)]

    # ================================================================ gas line
    gm = k.mat("gasm", "#D8A51C", .4, .1, 0, .4); GX, GY = 2.4, -.13; SN = A("snaps") + .05; gt = gm
    up = k.group([k.cyl(.085, .72, (0, 0, -.2), gt, .004, 24), k.cyl(.125, .1, (0, 0, .02), gt, .01, 24), k.cyl(.11, .06, (0, 0, -.52), gt, .008, 24)] + [k._mesh("jag", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=.05, radius2=.005, depth=.12), gt, (.03, 0, -.6), 0)], (GX, GY, 0), "gasup")
    dn = k.group([k.cyl(.085, 1.75, (0, 0, -.88), gt, .004, 24), k.cyl(.13, .2, (0, 0, -1.75), gt, .01, 24), k.cyl(.11, .06, (0, 0, -.04), gt, .008, 24)], (GX, GY, -.56), "gasdown"); hzp = k.cyl(.085, 12, (6.0, 0, -1.75), gt, .004, 24); hzp.rotation_euler[1] = math.pi / 2; hzp.parent = dn; [setattr(q, "parent", dn) for q in [k.cyl(.12, .1, (2 + i * 2.4, 0, -1.75), gt, .01, 24) for i in range(4)]]
    for q in dn.children:
        if q is not hzp and abs(q.location.z + 1.75) < .01 and q.location.x > 1: q.rotation_euler[1] = math.pi / 2
    k.key(dn, "location", SN - .04, (GX, GY, -.56), "QUAD", "EASE_IN"); k.key(dn, "location", SN + .12, (GX + .12, GY, -1.08), "SINE"); k.key(dn, "location", SN + .3, (GX + .1, GY, -1.04)); k.key(dn, "rotation_euler", SN - .04, (0, 0, 0), "SINE"); k.key(dn, "rotation_euler", SN + .14, (0, .13, 0)); k.key(dn, "rotation_euler", A("swap") + .3, (0, .13, 0), "SINE"); k.key(dn, "rotation_euler", A("swap") + .6, (0, 0, 0)); vis([up, dn], [(28.75, 36.1)]); flash(gt, A("gas"), A("gas") + .5); k.sound("metal", SN, 4); k.sound("impact", SN, 1)
    gasc = "#DDE8D2"
    for i in range(34): t_ = SN + .05 + i * .085; k.dust(t_, (GX + R.uniform(-.05, .15), GY - .05, -.62 if i % 2 else -1.0), .55 + .25 * (i % 3), gasc, 4)
    k.sound("amb-wind", SN, 0); FX = A("flexible"); flexm = k.mat("flexm", "#F08A1D", .45, 0, 0, .3); fpts = [V((GX + .30 * math.sin(u * math.pi * 2) + .1 * u, GY - .02, -.50 - .56 * u)) for u in [i / 40 for i in range(41)]]
    flx = [k.tube([tuple(p) for p in fpts[::4]], .06, flexm)]
    for a, b in zip(fpts, fpts[1:]): r_ = k.cyl(.083, .016, tuple((a + b) / 2), flexm, .004, 20); r_.rotation_mode = "QUATERNION"; r_.rotation_quaternion = (b - a).to_track_quat("Z", "Y"); flx.append(r_)
    flx += [k.cyl(.1, .12, tuple(fpts[0] + V((0, 0, .02))), steel, .01, 6), k.cyl(.1, .12, tuple(fpts[-1] + V((0, 0, -.02))), steel, .01, 6)]; fxg = x.empty("flex", (GX, GY, -.5)); 
    for o in flx: o.parent = fxg; o.location = V(o.location) - V((GX, GY, -.5))
    vis([fxg], [(FX - .3, 36.1)]); x.slide(fxg, FX, (0, -4, .4), .3); [k.key(fxg, "scale", FX + .15 + i * .11, (1 + .28 * (-1) ** i * math.exp(-i * .4), 1, 1), "SINE") for i in range(8)]; flash(flexm, FX, FX + .5); k.sound("metal", FX, 0); k.sound("pop", FX + .1)

    # ================================================================ sea level
    seam = k.mat("seam", "#2C8CE0", .12, 0, 0, .4, .35, alpha=.40); sea = k.add("sea", [(-29.5, -.02, 0), (41.5, -.02, 0), (41.5, 95, 0), (-29.5, 95, 0)], [(0, 1, 2, 3)], seam); sea.visible_shadow = False; ln_ = k.box((71, .07, .09), (6, -.06, 0), k.mat("seal", "#BFE6FF", .3, 0, 0, 0, .9), 0); seg = k.group([sea, ln_], (0, 0, SEA), "sealevel"); BL, HF = A("below"), A("half", 2); vis([seg], [(BL, 39.75), (HF, 77.0)])
    for a, b in ((BL, A("sea")), (HF, HF + .6)): k.key(seg, "location", a, (0, 0, SEA - 3.2), "SINE"); k.key(seg, "location", b, (0, 0, SEA), "CONSTANT" if a == BL else "SINE")
    k.sound("splash", BL, -5); ss = x.sign("SEA LEVEL", 4.4, 1.05, (-7.6, .6, 0), 0, .72, 3.25, mat=k.mat("board3", "#F4F1E6", .6)); ss.location.z = -3.75; vis([ss], [(A("sea") - .3, 41.7)]); x.fall(ss, A("sea"), 5); flash(k.mats["board3"], A("sea"), A("level", end=True)); k.sound("wood", A("sea")); k.sound("dirt", 36.3, 2); k.sound("rock", 36.9, 1); k.sound("impact", A("bowl"), 2)

    # ================================================================ steamboat, sailboats
    sbw = k.mat("boatw", "#F7F5EE", .45); sbr = k.mat("boatr", "#B7261D", .4); o = [x.side("hull", [(-17, 1.1), (-15.5, -.6), (14.5, -.6), (18, 1.3), (18, 1.6), (-17, 1.6)], -4.2, 4.2, sbr, .1)]; it = []
    for lv_i, (z, L, W_) in enumerate(((1.7, 31, 8.6), (4.5, 27, 8), (7.3, 20, 7), (10.0, 7, 4.4))):
        it += [((0, 0, z), (L, W_, .18), 0), ((0, 0, z + 1.3), (L - 4, W_ - 2.4, 2.4), 0)]; n_ = int(L / 1.6)
        for i in range(n_ + 1):
            for s in (-1, 1): it.append(((-L / 2 + i * L / n_, s * (W_ / 2 - .1), z + 1.35), (.1, .1, 2.6), 0))
        it += [((0, s * (W_ / 2 - .1), z + q), (L, .06, .07), 0) for s in (-1, 1) for q in (.5, .95)] + [((-L / 2 + 3 + i * 1.5, s * (W_ / 2 - 1.18), z + 1.3), (.8, .05, 1.3), 2) for i in range(int((L - 5) / 1.5)) for s in (-1, 1)] + [((0, 0, z + 2.72), (L + .3, W_ + .3, .1), 1)]
    o.append(boxes("decks", it, [sbw, sbr, glass])); stk = [k.cyl(.55, 8, (7.5, s * 1.9, 13.0), black, .02, 24) for s in (-1, 1)] + [k.cyl(.85, .5, (7.5, s * 1.9, 17.0), black, .1, 12) for s in (-1, 1)] + [k.cyl(.6, .3, (7.5, s * 1.9, 15.2), yel, .02, 24) for s in (-1, 1)]; pwh = x.empty("paddle", (-19.0, 0, 2.2)); pd = boxes("paddles", [((0, 0, 0), (.4, 7.4, .4))], sbr)
    pdl = beams("paddleb", [((3.0 * math.cos(a), -3.7, 3.0 * math.sin(a)), (3.0 * math.cos(a), 3.7, 3.0 * math.sin(a)), .16, .7) for a in [i / 14 * math.tau for i in range(14)]] + [((0, y, 0), (3.1 * math.cos(a), y, 3.1 * math.sin(a)), .14) for a in [i / 14 * math.tau for i in range(14)] for y in (-3.5, 0, 3.5)], sbr); pd.parent = pdl.parent = pwh; BOAT = k.group([*o, *stk, pwh], (0, 0, 0), "steamboat"); BOAT.rotation_euler[2] = math.pi / 2; k.key(pwh, "rotation_euler", 0, (0, 0, 0), "LINEAR"); k.key(pwh, "rotation_euler", END + 1, (0, 62, 0), "LINEAR")
    byf = lambda t: 21 + (t - 39) * 1.6 if t < 60 else 34 + (t - 72) * 2.0; bake(BOAT, "location", lambda t: (-59, byf(t), 1.8 + .08 * math.sin(t * 1.3)), cuts=(60,)); vis([BOAT], [(LAWN, 1e9)])
    pf_ = lambda t, i: ((t * .45 + i / 9) % 1); smk = []
    for i in range(18):
        q = k.ball(.8, (0, 0, 0), k.mats["dust#E3EDEE"]); q.visible_shadow = False; s = 1 if i % 2 else -1; bake(q, "location", lambda t, i=i, s=s: (-59 + s * 1.9 + 3 * pf_(t, i // 2), byf(t) + 7.5 - 7 * pf_(t, i // 2), 18.6 + 6 * pf_(t, i // 2)), t0=36, t1=END + .5); bake(q, "scale", lambda t, i=i: (.7 + 2.2 * pf_(t, i // 2),) * 3, t0=36, t1=END + .5); q.color = (1, 1, 1, .3); vis([q], [(36, 1e9)])
    sail = x.coll("sail", [x.side("shull", [(-2.4, .5), (-1.9, -.2), (1.9, -.2), (2.9, .7)], -.8, .8, white, .05), k.cyl(.05, 7.5, (.3, 0, 3.9), steel, 0, 10), k.add("sheet", [(.2, 0, 1), (.2, 0, 7.4), (-2.3, .5, 1.1)], [(0, 1, 2)], white), k.add("jib", [(.45, 0, 6.6), (2.7, 0, .8), (.45, .35, 1.0)], [(0, 1, 2)], red)])
    for i in range(9): e = inst(sail, (0, 0, 0), R.uniform(0, 360), 1.3); a, b = 20 + i * 9 + R.uniform(-3, 3), R.uniform(122, 190); bake(e, "location", lambda t, a=a, b=b, i=i: (a + .8 * (t - 50) * (-1) ** i, b, -.35 + .1 * math.sin(t + i)), t0=50, t1=END + .5); vis([e], [(50, 1e9)])

    # ================================================================ storm, bathtub
    [k.sound("amb-rain", ST1[0], 0), k.sound("amb-rain", ST2[0], -3)]
    def bath():
        v, f = [], []; S = 64; Lx, Ly = 4.9, 1.95; prof = [(.62, -1.35), (.84, -1.25), (.93, -.6), (1.0, .55), (1.045, .68), (1.03, .76), (.985, .72), (.95, .5), (.88, -.6), (.8, -1.08), (.5, -1.15)]; brass = k.mat("brassm", "#D9A441", .25, 1)
        for r_, z in prof:
            for i in range(S): a = i / S * math.tau; c, s = math.cos(a), math.sin(a); e = .55; v.append((Lx * r_ * math.copysign(abs(c) ** e, c), Ly * r_ * math.copysign(abs(s) ** e, s), z + (.35 * max(0, -c) ** 6 if z > .4 else 0)))
        for j in range(len(prof) - 1): f += [(j * S + i, j * S + (i + 1) % S, (j + 1) * S + (i + 1) % S, (j + 1) * S + i) for i in range(S)]
        f += [tuple(range(S - 1, -1, -1)), tuple((len(prof) - 1) * S + i for i in range(S))]; o = [k.add("bath", v, f, k.mat("enamel", "#F7F7F3", .12, 0, 0, .9), True)]
        for a in (-3.3, 3.3):
            for b in (-1.1, 1.1): o += [k.ball(1, (a, b * 1.12, -1.42), brass, (.3, .26, .3)), k.ball(1, (a, b * 1.3, -1.72), brass, (.24, .3, .14))]
        dk = [k.ball(1, (3.7, 0, .75), yel, (.62, .48, .42)), k.ball(.36, (4.05, 0, 1.35), yel), k.ball(1, (4.45, 0, 1.3), k.mat("beak", "#F07A1A", .4), (.22, .2, .09)), k.ball(1, (3.15, 0, 1.0), yel, (.25, .2, .2))] + [k.ball(.06, (4.3, s * .2, 1.45), black) for s in (-1, 1)]
        w_ = k.add("bathwater", [(Lx * .93 * math.copysign(abs(math.cos(i / S * math.tau)) ** .55, math.cos(i / S * math.tau)), Ly * .93 * math.copysign(abs(math.sin(i / S * math.tau)) ** .55, math.sin(i / S * math.tau)), .38) for i in range(S)], [tuple(range(S))], k.mat("bathw", "#7FC3CC", .05, 0, 0, .9, 0, .25, 3)); return k.group([*o, *dk, w_], (0, 0, 0), "bath")
    BT = bath(); BT.scale = (.25, .27, .25); TX = tr((42.2, 4.2), (45, 8.6), (52.9, 17.9), ease=False); TY = tr((42.2, 1.3), (49, 1.4), (52.9, 3.4)); rest_ = lambda t: gz(18, 3, t) + .50
    def tubp(t): z = lev(t) + .10 + .05 * math.sin(t * 2.6) if t < 53.4 else -9; return V((TX(t), TY(t), max(z, rest_(t))))
    bake(BT, "location", lambda t: tuple(tubp(t)), t0=42); bake(BT, "rotation_euler", lambda t: (.07 * math.sin(t * 2.1), .06 * math.sin(t * 1.7), .12 * math.sin(t * .9)) if t < 52.8 else (.12, .05, .25), t0=42); vis([BT], [(ST1[0] + .2, 63.0)])
    G2 = inst(GT, (0, 0, 0), 0, 1.05); bake(G2, "location", lambda t: (tubp(t).x - 3.1 - .2 * math.sin(t * 2), 1.6 + .25 * math.sin(t * 1.3), lev(t) - .24), t0=42, t1=53); bake(G2, "rotation_euler", lambda t: (0, -.03, .12 * math.sin(t * 3)), t0=42, t1=53); vis([G2], [(ST1[0] + .4, 51.8)]); [splash(42.4 + i * .5, (3 + i * 1.6, .7, -2.7), .5, 6, sound=i % 3 == 0, gain=-6) for i in range(6)]

    # ================================================================ screw pumps
    PR, PL_ = 2.13, 18.0; casem = x.island(k.mat("casing", "#3F7F78", .4, .2, 0, .3, 0, .15, 12), .9, 1.1); blm = k.mat("blade", "#E8641B", .3, .1, 0, .6); SPN = x.empty("spin", (0, 0, 0)); arc = [RAD(a) for a in range(-100, 121, 10)]
    def shell(name, xa, xb, r0, r1, mat): n = len(arc); v = [(a, r * math.cos(q), r * math.sin(q)) for a, r in ((xa, r1), (xb, r1), (xb, r0), (xa, r0)) for q in arc]; f = [(j * n + i, ((j + 1) % 4) * n + i, ((j + 1) % 4) * n + i + 1, j * n + i + 1) for j in range(4) for i in range(n - 1)] + [(0, 3 * n, 2 * n, n), (n - 1, 2 * n - 1, 3 * n - 1, 4 * n - 1)]; return k.add(name, v, f, mat, False)
    pp = [shell("casing", 0, PL_, PR - .1, PR, casem)] + [shell("flange", a - .09, a + .09, PR - .02, PR + .2, casem) for a in [0.1 + i * 2.56 for i in range(8)]]; bv = []
    for i in range(8): bv += [((.1 + i * 2.56 + s * .12, (PR + .1) * math.cos(q), (PR + .1) * math.sin(q)), (.07, .09, .09)) for q in arc[::2] for s in (-1, 1)]
    pp += [boxes("bolts", bv, steel), k.cyl(.62, 2.2, (PL_ + .2, 0, 0), k.mat("motor", "#2F6B44", .4, 0, 0, .4), .08, 32)]; pp[-1].rotation_euler[1] = math.pi / 2; pp += [k.box((.25, 4.0, .3), (PL_ - .2, 0, -.0), steel, .03), k.box((.25, .3, 4.0), (PL_ - .2, 0, 0), steel, .03), k.box((.2, 4.0, .25), (.5, 0, 0), steel, .03)]
    pit, NB = 5.0, 220; v, f = [], []
    for st_ in (0, 1):
        i0 = len(v)
        for i in range(NB + 1):
            a = .9 + (PL_ - 2.2) * i / NB; q = (a / pit) * math.tau + st_ * math.pi
            for s in (-.05, .05): v += [(a + s, r * math.cos(q), r * math.sin(q)) for r in (.28, 1.1, 1.96)]
        for i in range(NB): b = i0 + i * 6; f += [(b + j, b + j + 1, b + j + 7, b + j + 6) for j in (0, 1)] + [(b + 3 + j, b + 9 + j, b + 10 + j, b + 4 + j) for j in (0, 1)] + [(b + 2, b + 5, b + 11, b + 8)]
    bl = k.add("blades", v, f, blm, False); bl.data.set_sharp_from_angle(angle=.7); sh_ = k.cyl(.3, PL_ + .4, (PL_ / 2, 0, 0), steel, .02, 28); sh_.rotation_euler[1] = math.pi / 2; nose = k.ball(1, (0, 0, 0), blm, (.7, .4, .4)); [setattr(o, "parent", SPN) for o in (bl, sh_, nose)]; PUMP = x.coll("pump", [*pp, SPN, bl, sh_, nose]); flash(blm, A("screw") + .1, A("pump", end=True))
    ang = tr((47.6, 0), (48.6, 5), (60.9, 5 + 12.3 * 7.5), (62.4, 5 + 12.3 * 7.5 + 5), (75.8, 5 + 12.3 * 7.5 + 5), (76.6, 5 + 12.3 * 7.5 + 8), (82, 5 + 12.3 * 7.5 + 48), ease=False); bake(SPN, "rotation_euler", lambda t: (-ang(t), 0, 0), t0=45)
    P0, P1 = V((24.6, 3.7, -1.25)), V((42.0, 3.7, 2.25)); AL = math.atan2(P1.z - P0.z, P1.x - P0.x)
    def pumpat(t, y, sc, dz=0):
        e = inst(PUMP, (P0.x, y, P0.z + dz), 0, sc); e.rotation_euler = (0, -AL, 0); vis([e], [(t - .32, 1e9)]); x.fall(e, t, 14, .32, .08); k.sound("impact", t, 4); k.sound("metal", t + .04, 2); [k.dust(t, (25 + i * 2.6, y - 2, gz(25 + i * 2.6, y, t) + .2), 1.9, n=9) for i in range(7)]; cd = boxes("cradle", [((P0.x + math.cos(AL) * d * sc, y, P0.z + dz + math.sin(AL) * d * sc - PR * sc - 1.3), (.8, 3.4 * sc, 3.4)) for d in (3, 8, 13)], conc, .05); vis([cd], [(t - .02, 1e9)]); return e
    TP = A("screw"); pumpat(TP, P0.y, 1.0); pumpat(A("bigger"), 10.2, 1.18, .5); pumpat(A("pumps"), 17.6, 1.4, 1.0)
    fw = x.runwater("tubewater", (.05, .24, .27), (.72, .88, .88), .88, (.35, 1.2, 1.2), (3.2, 0, 0), 1.7); wa = [RAD(a) for a in range(192, 349, 6)]; n_ = len(wa); tw = k.add("tubewater", [(a, 1.97 * math.cos(q), 1.97 * math.sin(q)) for a in (.1, PL_ + .3) for q in wa], [(i, i + 1, i + 1 + n_, i + n_) for i in range(n_ - 1)] + [(0, n_, 2 * n_ - 1, n_ - 1)], fw); tw.location, tw.rotation_euler = P0, (0, -AL, 0)
    vis([tw], [(48.3, 54.2), (76.2, 1e9)]); k.key(tw, "scale", 48.3, (.01, 1, 1), "SINE"); k.key(tw, "scale", 49.7, (1, 1, 1), "SINE"); OUT = P0 + V((math.cos(AL), 0, math.sin(AL))) * (PL_ + .3); gu = []
    for i in range(15):
        u = i / 14; c = OUT + V((2.6 * u, 0, -.5 - (OUT.z + .45) * u * u)); gu += [(c.x, c.y + (j / 10 - .5) * (3.7 + 1.0 * u), c.z - .5 * (1 - u) * (2 * abs(j / 10 - .5)) ** 0 + .35 * (1 - u) * (abs(j / 10 - .5) * 2) ** 2) for j in range(11)]
    gush = k.add("gush", gu, [(i * 11 + j, i * 11 + j + 1, (i + 1) * 11 + j + 1, (i + 1) * 11 + j) for i in range(14) for j in range(10)], x.runwater("gushw", (.12, .38, .42), (.88, .96, .97), .92, (.6, 1.6, .5), (2, 0, -7), 1.6), True); GU = A("up") - .15; vis([gush], [(GU, 54.4), (76.2, 1e9)])
    for a, b in ((GU, 54.3), (76.4, 79.8)): [splash(a + i * .16, (OUT.x + 2.5, 3.7 + R.uniform(-1.8, 1.8), -.1), 1.25, 7, (1.0, 0, 0), sound=i % 5 == 0, gain=-4) for i in range(int((b - a) / .16))]
    [splash(48.3 + i * .22, (24.4, 1.6 + R.uniform(-.5, 1), -2.6), .8, 6, (1.5, 0, 0), sound=i % 5 == 0, gain=-5) for i in range(20)]; k.sound("engine", 47.9, -1); k.sound("splash", A("canal"), 1)
    RF = A("fourteen"); r14 = x.rule(4.27, (24.2, 1.2, P0.z - PR), "z", .26, .61); vis([r14], [(RF - .3, 60)]); x.fall(r14, RF, 6); b14 = x.sign("14 FT", 1.9, .75, (22.6, 1.25, -.2), 0, .52, 0, mat=k.mat("board4", "#F4F1E6", .6)); vis([b14], [(A("feet", 2) - .3, 53)]); x.fall(b14, A("feet", 2), 5); flash(k.mats["board4"], A("feet", 2), A("wide")); k.sound("wood", RF); k.sound("wood", A("feet", 2)); po14 = k.box((.12, .12, 4.4), (22.6, 1.32, -2.3), wood, .01); vis([po14], [(A("feet", 2), 53)])
    MG = A("million"); bm_ = x.sign("1,000,000 GAL", 5.2, .95, (33.2, .9, -.35), 0, .62, 0, mat=k.mat("board5", "#F4F1E6", .6)); bm_.rotation_euler[1] = 0; vis([bm_], [(MG - .3, 51.5)]); x.fall(bm_, MG, 5); flash(k.mats["board5"], MG, A("gallons", end=True)); k.sound("wood", MG); pg_ = boxes("bposts", [((33.2 + s * 2.1, 1.0, -1.1), (.14, .14, 2.0)) for s in (-1, 1)], wood); vis([pg_], [(MG, 51.5)])
    ph = [boxes("station", [((35.5, 25.5, 1.4), (10, 6, 8), 0), ((35.5, 25.5, 5.5), (10.6, 6.6, .3), 1), ((35.5, 22.45, 4.6), (10.1, .1, .16), 1)] + [((31.6 + i * 1.95, 22.46, 2.4), (1.0, .1, 2.6), 2) for i in range(5)] + [((31.6 + i * 1.95, 22.42, 1.0), (1.3, .2, .14), 1) for i in range(5)] + [((30.46, 23.6 + i * 1.9, 2.4), (.1, 1.0, 2.6), 2) for i in range(3)], [brick, conc, glass], .02), k.text("PUMP STATION", .62, (35.5, 22.38, 4.95), white, .02)]; vis(ph, [(LAWN, 1e9)])

    # ================================================================ valve, pond, rain gardens
    VX, VY = 21.0, 1.1; vb = x.empty("valve", (VX, VY, 0)); ride(vb, off=.12); vwh = x.empty("vwheel", (0, -.12, 1.15), vb); rr_ = [k.tube([(.5 * math.cos(i / 24 * math.tau), 0, .5 * math.sin(i / 24 * math.tau)) for i in range(25)], .05, red)] + [k.box((.96, .05, .06), (0, 0, 0), red, .01), k.box((.06, .05, .96), (0, 0, 0), red, .01), k.ball(.09, (0, -.02, 0), steel)]; [setattr(o, "parent", vwh) for o in rr_]
    for o in (k.cyl(.16, 1.0, (0, .1, .5), steel, .02, 24), k.cyl(.24, .1, (0, .1, .06), steel, .02, 24), k.ball(1, (0, .1, 1.12), steel, (.2, .2, .22)), k.cyl(.24, .1, (0, .1, .92), steel, .02, 24)): o.parent = vb
    vis([vb], [(56, 63.4)]); k.key(vwh, "rotation_euler", A("trick"), (0, 0, 0), "SINE"); k.key(vwh, "rotation_euler", A("stay"), (0, 9.5, 0)); k.sound("metal", A("trick"), -2); k.sound("metal", A("let"), -3)
    k.sound("dirt", PO0, 2); k.sound("dirt", PO0 + .3, 1); clods(PO0 + .1, 50, ((-12, -7), (.2, 2.5), (-4.4, -4.2)), 2.6, 5, fr(-4.4), 1.1, (1, 2.6)); cat = []
    for q in range(3):
        r = random.Random(80 + q); v, f = [], []; o = []
        for _ in range(26): a, b, h_ = r.gauss(0, .16), r.gauss(0, .12), r.uniform(.7, 1.5); d = V((r.uniform(-.25, .25), r.uniform(-.2, .2), 0)); w_ = V((r.uniform(-1, 1), r.uniform(-1, 1), 0)).normalized() * .018; i = len(v); v += [(a - w_.x, b - w_.y, 0), (a + w_.x, b + w_.y, 0), (a + d.x * .4 + w_.x, b + d.y * .4 + w_.y, h_ * .6), (a + d.x * .4 - w_.x, b + d.y * .4 - w_.y, h_ * .6), (a + d.x, b + d.y, h_)]; f += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
        o.append(k.add("reed", v, f, x.leafmats()[q]))
        for _ in range(5): a, b, h_ = r.gauss(0, .14), r.gauss(0, .1), r.uniform(1.2, 1.7); o += [k.cyl(.008, h_, (a, b, h_ / 2), x.leafmats()[0], 0, 6)] + ([k.cyl(.032, .22, (a, b, h_), k.mat("cattail", "#5A3219", .9), .015, 12)] if q else [k.ball(1, (a, b, h_), k.mat("iris", "#6A3FC0", .5), (.09, .09, .06)), k.ball(1, (a, b, h_ + .05), k.mats["iris"], (.05, .05, .07)), k.ball(.022, (a, b - .07, h_), yel)])
        cat.append(x.coll(f"cat{q}", o))
    RG = A("rain"); spots = []
    for i in range(46): a = R.uniform(.15, 3.0) if i < 34 else R.uniform(2.9, 6.4); q = 1.0 + R.uniform(-.08, .16); spots.append((-9.4 + 3.75 * q * math.cos(a), .7 + 3.45 * q * math.sin(a)))
    spots = [(a, b) for a, b in spots if .15 < b < 5 and a < -5.35] + [(R.uniform(5.3, 13.2), R.uniform(.25, 1.9)) for _ in range(34)]
    for i, (a, b) in enumerate(spots):
        pk2 = i % 5; o = inst(cat[pk2 % 3], (a, b, 0), R.uniform(0, 360), R.uniform(.7, 1.15)) if pk2 < 4 else k.model("anthurium_botany_01" if i % 2 else "nettle_plant", (a, b, 0), R.uniform(0, 360), .9); ride(o, off=-.03); t_ = RG - .15 + .75 * i / len(spots); k.pop(o, t_, .32, "pop" if i % 9 == 0 else None)
    gdm = k.mat("pondw", "#3F7F86", .04, 0, 0, .9, 0, .15, 3); far_p = []
    for a, b, rx, ry in ((-21, 15, 3.0, 3.8), (4.5, 14.8, 3.6, 2.4), (-9, 40.5, 5, 2.6), (6, 41, 4, 2.4), (28, 40, 4, 5), (-20, 64, 5, 3), (-1, 88, 6, 4)):
        o = k.add("farpond", [(a + rx * (1 + .12 * math.sin(3 * q)) * math.cos(q), b + ry * (1 + .1 * math.cos(2 * q)) * math.sin(q), h0(a, b) + .05) for q in [i / 40 * math.tau for i in range(40)]], [tuple(range(40))], gdm); sinks(o); far_p.append(o)
        for i in range(9): q = R.uniform(0, 6.28); e = ride(inst(cat[i % 3], (a + rx * 1.1 * math.cos(q), b + ry * 1.1 * math.sin(q), 0), 0, 1.5)); far_p.append(e)
    vis(far_p, [(PO1 + .6, 1e9)]); G3 = inst(GT, (0, 0, 0), 0, .85); g3t = A("soak")
    def g3p(t): u = sm(g3t, g3t + 1.1, t); z0 = gz(-13, 2, t); return (-13.2 + 4.2 * u + .35 * max(0, min(3.4, t - g3t - 1.1)), 1.7 - .5 * u, max(z0 + pl(t) - .20 if t > 64.5 else -99, z0 - pond(-13.2 + 4.2 * u, 1.4)) if u > .25 else z0 - .3 * u)
    bake(G3, "location", g3p, t0=63); bake(G3, "rotation_euler", lambda t: (0, .25 * math.sin(math.pi * sm(g3t, g3t + .9, t)), -.1 + .08 * math.sin(t * 2.2)), t0=63); vis([G3], [(63.6, 1e9)]); splash(g3t + .55, (-10.8, 1.3, -4.9), .9, 10); k.sound("splash", A("storm"), -4)
    STP = A("sunk"); zS = FL - 3.25; stm = [boxes("stairs", [((4.78 + i * .32, 1.0, -.1 - i * .185), (.34, 1.25, .07)) for i in range(9)] + [((4.78 + i * .32, y, -.55 - i * .185 + .2), (.3, .07, .4)) for i in range(9) for y in (.42, 1.58)], wood, .01), beams("rails", [((4.7, y, .85), (7.4, y, -.72), .07) for y in (.42, 1.58)] + [((4.8 + i * .85, y, -.2 - i * .49), (4.8 + i * .85, y, .8 - i * .49), .07) for i in range(4) for y in (.42, 1.58)], white)]; sg_ = k.group(stm, (0, 0, zS), "stairs"); vis([sg_], [(STP - .3, 1e9)]); x.fall(sg_, STP, 5); k.sound("wood", STP, 2); k.dust(STP, (6.5, .4, -4.3), .9)

    # ================================================================ the city: cathedral, towers, dome, streetcar, confetti
    cath = [boxes("cath", [((0, 5, 6), (15, 14, 12), 0), ((0, -2.4, 13.5), (4.4, 2.4, 4.2), 0)] + [((s * 5.6, -2.2, 7), (3.2, 3.2, 14), 0) for s in (-1, 1)] + [((q, -2.6, z), (1.1, .2, 2.6), 1) for q in (-5.6, 0, 5.6) for z in (3.2, 8.2)] + [((q, -3.85, z), (1.1, .1, 2.2), 1) for q in (-5.6, 5.6) for z in (4, 9)] + [((0, -2.5, z), (15.4, .8, .35), 2) for z in (5.9, 11.9)] + [((q, -2.7, 6), (.5, .5, 11.8), 2) for q in (-3.4, -1.6, 1.6, 3.4)], [k.mat("cathw", "#EFE8D8", .7), k.mats["glass"], trim], .03)]
    slate = k.mat("slate", "#3C444D", .5)
    for q, y, z, r_, h_ in ((-5.6, -2.2, 14, 2.1, 7.5), (5.6, -2.2, 14, 2.1, 7.5), (0, -2.4, 19.2, 1.5, 9)): o = k._mesh("spire", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=r_, radius2=.04, depth=h_), slate, (q, y, z + h_ / 2), .02); cath += [o, k.box((.1, .1, 1.3), (q, y, z + h_ + .5), yel, 0), k.box((.7, .1, .1), (q, y, z + h_ + .7), yel, 0)]
    cath += [k.cyl(1.6, 3.6, (0, -2.4, 17.4), k.mats["cathw"], .05, 8), x.side("croof", [(-7.8, 11.9), (7.8, 11.9), (0, 16)], -1.4, 12.2, slate, .03)]; cg = k.group(cath, (-4, 63, 0), "cathedral"); ride(cg); vis([cg], [(LAWN, 1e9)])
    tw_ = []
    for i, (a, b, w_, d_, h_) in enumerate(((-24, 82, 10, 10, 38), (-12, 88, 11, 10, 46), (-23, 91, 12, 8, 30), (1, 90, 9, 9, 32), (11, 87, 10, 10, 40), (12, 70, 8, 8, 28), (-26, 66, 7, 8, 24))):
        m = k.mat(f"tower{i}", ("#B9B2A6", "#8FA3AF", "#A99C8A", "#8D9196", "#7E8F98", "#A08874", "#C3BCAD", "#9AA7A6")[i], .5); it = [((0, 0, h_ / 2), (w_, d_, h_), 0), ((0, 0, h_ + .6), (w_ * .6, d_ * .6, 2.4), 0)]
        for z in range(2, int(h_) - 1, 3): it += [((0, -d_ / 2, z + .5), (w_ - 1, .12, 1.6), 1), ((w_ / 2, 0, z + .5), (.12, d_ - 1, 1.6), 1)]
        it += [((-w_ / 2 + .5 + q * (w_ - 1) / 5, -d_ / 2 - .05, h_ / 2), (.35, .3, h_), 0) for q in range(6)] + [((w_ / 2 + .05, -d_ / 2 + .5 + q * (d_ - 1) / 5, h_ / 2), (.3, .35, h_), 0) for q in range(6)]; o = boxes("tower", it, [m, glass]); o.location = (a, b, 0); ride(o); tw_.append(o)
    dm = k.group([k.ball(1, (0, 0, 7), k.mat("domew", "#DDD9CC", .4), (15, 15, 7)), k.cyl(15.6, 7.5, (0, 0, 3.7), k.mat("domeb", "#A9845C", .4, .3), .3, 48)], (31, 86, 0), "dome"); dm.scale = (.62,) * 3; ride(dm, off=-1); tw_.append(dm); vis(tw_, [(LAWN, 1e9)])
    grn, crm = k.mat("scg", "#2F5D3A", .35, 0, 0, .6), k.mat("scr", "#A3271F", .35, 0, 0, .5); scar = [boxes("scar", [((0, 0, 1.25), (2.5, 13, 1.1), 0), ((0, 0, 3.05), (2.6, 13.2, .34), 1), ((0, 0, 3.35), (1.7, 9, .3), 1), ((0, 0, .72), (2.3, 12.4, .2), 2), ((0, 0, 1.0), (2.56, 13.06, .1), 3)] + [((s * 1.2, -6.2 + i * 1.24, 2.35), (.1, .16, 1.2), 0) for i in range(11) for s in (-1, 1)] + [((q, s * 6.45, 2.35), (.14, .1, 1.2), 0) for q in (-1.2, -.4, .4, 1.2) for s in (-1, 1)] + [((0, 0, 2.3), (2.2, 12.5, 1.1), 4)], [grn, crm, dark, yel, glass], .02), k.cyl(.16, .12, (0, -6.56, 2.75), lamp, .02, 20), k.tube([(0, 1, 3.5), (0, 4.5, 6.6)], .03, dark)]; scar[1].rotation_euler[0] = math.pi / 2; SC = k.group(scar, (18.9, 40, 0), "streetcar"); scy = lambda t: 46 - (t - 71.8) * 4.2; bake(SC, "location", lambda t: (18.9, scy(t), gz(18.9, scy(t), t) + .06), t0=71); vis([SC], [(71.5, 1e9)])
    rc = random.Random(9); cfm = [k.mat(f"conf{i}", c, .4, 0, 0, .3, .15) for i, c in enumerate(("#7A2FB5", "#1E9E4A", "#F5C21A"))]; v_, f_, mi = [], [], []; CT = A("Congrats"); W = V((.6, .2, -3.2))
    for i in range(3600 if not LITE else 900): p = V((rc.uniform(-34, 46), rc.uniform(-40, 40), rc.uniform(-3, 52))); s = rc.uniform(.05, .13); a, b = V((rc.gauss(0, 1), rc.gauss(0, 1), rc.gauss(0, 1))).normalized() * s, V((rc.gauss(0, 1), rc.gauss(0, 1), rc.gauss(0, 1))).normalized() * s; j = len(v_); v_ += [tuple(p - a), tuple(p - b), tuple(p + a), tuple(p + b)]; f_.append((j, j + 1, j + 2, j + 3)); mi.append(i % 3)
    cf = k.add("confetti", v_, f_); [cf.data.materials.append(m) for m in cfm]; cf.data.polygons.foreach_set("material_index", mi); cf.visible_shadow = False; vis([cf], [(CT, 1e9)]); k.key(cf, "location", CT, (0, 0, 8), "LINEAR"); k.key(cf, "location", 81, tuple(V((0, 0, 8)) + W * (81 - CT)), "LINEAR"); k.sound("impact", CT, 2); k.sound("impact", A("New"), 1)
    wing = k.mat("bird", "#F1F1EE", .8)
    for i in range(12):
        p = k.add("body", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fl_ = R.uniform(8, 11); ph0 = R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.65*sin(frame/30*{fl_:.2f}+{ph0:.2f})+{s}*.1"
        r0, hh, w0, a0 = R.uniform(14, 34), R.uniform(9, 17), R.uniform(.2, .32), R.uniform(0, 6); bake(p, "location", lambda t, r0=r0, hh=hh, w0=w0, a0=a0: (2 + r0 * math.cos(w0 * t + a0), 14 + r0 * math.sin(w0 * t + a0), hh + math.sin(t + a0))); bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (.8,) * 3

    # ================================================================ the builder
    J = k.builder((0, 0, 0)); plug = k.group([k.cyl(.62, .3, (0, 0, .12), k.mat("rubber", "#D9471F", .45, 0, 0, .4), .06, 40), k.cyl(.72, .1, (0, 0, .3), k.mats["rubber"], .04, 40), k.tube([(.16 * math.cos(i / 16 * math.tau), 0, .5 + .16 * math.sin(i / 16 * math.tau)) for i in range(17)], .035, chrome)], (0, -.05, 2.02), "plug"); plug.parent = J["root"]; chn = []
    for i in range(12): q = k.tube([(.055 * math.cos(j / 10 * math.tau), 0, .09 * math.sin(j / 10 * math.tau)) for j in range(11)], .018, chrome); q.location = (-.45 - .10 * i, -.1, 2.05 - .13 * i); q.rotation_euler = (0, .6, i % 2 * 1.5); q.parent = J["root"]; chn.append(q)
    vis([plug, *chn], [(0, 1.55)]); por_ = lambda t: FL + housepose(t, 1)[0][2]
    fx_ = lambda a, b, dz=0, r_=0: (lambda t: ((a, b, gz(a, b, t) + dz), r_)); BO0 = A("Sketchy")
    def bk(t): u = sm(BO0 + .1, BO0 + .85, t); return (5.7 + 1.5 * u, .85, gz(6, 1, t) + fh(t) * .98), -35
    def gapf(t): u = max(0, min(1, (t - CR - .05) / .3)); return (0, 1.0 - .75 * u, por_(t) * (1 - u) + .0 * u if t < YANK else 0), 0
    sch = [(0, 1.55, lambda t: ((1.95, 2.55, .12 + .05 * math.sin(t * 14)), -14)), (1.55, 2.92, fx_(-6.4, .8, 0, 25)), (2.92, 7.35, gapf), (7.35, 11.4, fx_(-6.3, .9, 0, 25)), (11.4, 13.35, lambda t: ((-5.12 + .03 * math.sin(t * 20), 1.35, 0), 90)), (13.35, 17.4, fx_(-7.0, 1.2, .012, 10)), (17.4, 26.6, fx_(-6.2, 1.5, .012, 20)), (26.6, 28.4, fx_(15.0, .75, .13, -40)), (28.4, 29.75, lambda t: ((-6.0, .9, gz(-6, 1, t) + fh(t) * .98), 8)), (29.75, 33.95, bk), (33.95, 35.95, lambda t: ((3.35, .55, gz(3, .5, t) + fh(t)), -70)), (35.95, 42.25, lambda t: ((-.4, 1.0, por_(t)), 0)),
           (42.25, 46.1, lambda t: (tuple(tubp(t) + V((-.35, 0, -.80))), 90)), (46.1, 47.95, fx_(23.2, 1.0, .1, 20)), (47.95, 54.9, lambda t: (tuple(tubp(t) + V((-.35, 0, -.80))), 90)), (54.9, 58.1, fx_(11.6, .75, .012, -25)), (58.1, 60.25, fx_(22.6, .8, .12, 150)), (60.25, 63.2, fx_(21.0, 1.75, .12, 0)), (63.2, 68.7, fx_(-5.05, 1.3, .012, -30)), (68.7, 71.85, lambda t: ((2.75, .85, por_(t)), 30)), (71.85, 99, lambda t: ((.75, .85, por_(t) + .3 * abs(math.sin((t - 72) * 5.2)) * (t < 75)), 0))]
    def Bp(t): return next(f(t) for a, b, f in sch if a <= t < b)
    cuts = [a for a, b, f in sch if a > 0]; bake(J["root"], "location", lambda t: tuple(Bp(t)[0]), cuts); bake(J["root"], "rotation_euler", lambda t: (0, 0, RAD(Bp(t)[1])), cuts); REST, CH, HD = x.REST, x.CHEER, x.HEAD
    def side(p): return {n: (v[0], -v[1]) if n[:3] == "arm" and isinstance(v, tuple) and abs(v[0]) < 90 and abs(v[1]) >= 20 else v for n, v in p.items()}
    stand = lambda t, **p: k.pose(J, t, .03, **side({**REST, **p})); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **side(p))
    stand(0, armR=(-172, -8), armL=(-172, 8), body=(-6, 0)); [P_(.05 + i * .22, .2, body=(-6 + 5 * (-1) ** i, 9 * (-1) ** i), legL=-12 * (i % 2), legR=-12 * ((i + 1) % 2)) for i in range(6)]; stand(1.56, **CH); stand(2.93, **CH); x.wave(J, 3.0, 2, .2); P_(3.65, .2, **{**REST, "armR": (-20, -70), "armL": (-20, 70), "head": (20, 0)}); [P_(4.1 + i * .16, .15, armR=(-10, -85 - 25 * (-1) ** i), armL=(-10, 85 - 25 * (-1) ** i), body=(7 * (-1) ** i, 6)) for i in range(6)]; P_(5.05, .2, **{**REST, "head": (38, 0), "body": (14, 0)}); P_(CR - .02, .12, armR=(-150, -60), armL=(-150, 60), legL=(-6, 20), legR=(-6, -20), head=(-8, 0), body=(0, 0)); P_(6.35, .2, **{**REST, **HD}); stand(7.36, **HD); P_(10.25, .2, **{**REST, **CH}); x.wave(J, 10.6, 2, .25)
    stand(11.41, armR=(-88, -6), armL=(-88, 6), body=(16, 0), legL=-25, legR=18, kneeR=10); [P_(11.6 + i * .2, .19, body=(20 + 7 * (-1) ** i, 0), elbowR=-14 - 12 * (-1) ** i, elbowL=-14 - 12 * (-1) ** i, legL=-25 - 10 * (i % 2), legR=18 + 8 * (i % 2)) for i in range(8)]; stand(13.36, armR=(-10, -30), armL=(-10, 30)); P_(13.82, .12, armR=(-160, -40), armL=(-160, 40), legL=-25, legR=20); [P_(14.05 + i * .15, .14, armR=(-150, -50 + 25 * (-1) ** i), armL=(-150, 50 + 25 * (-1) ** i), body=(6 * (-1) ** i, 0)) for i in range(5)]; P_(14.95, .2, **{**REST, "head": (10, 60)}); P_(16.3, .15, **{**REST, **HD})
    stand(17.41, armR=(-30, -55), armL=(-30, 55), elbowR=-60, elbowL=-60); P_(23.4, .15, armR=(-140, -30), armL=(-140, 30), elbowR=0, elbowL=0); P_(23.9, .2, **{**REST, "armR": (-55, -10), "head": (15, 45)}); P_(25.6, .15, **{**REST, **HD}); stand(26.61, armR=(-165, -10)); [P_(26.7 + i * .2, .19, armR=(-165 + 60 * (i % 2), -10), armL=(-165 + 60 * (i % 2), 10)) for i in range(8)]; stand(28.41, armR=(-35, -30), armL=(-35, 30), elbowR=-95, elbowL=-95); [P_(28.6 + i * .17, .16, head=(4, 32 * (-1) ** i)) for i in range(7)]
    stand(29.76, armR=(0, -20), armL=(0, 20), head=(15, 30)); P_(SN, .1, armR=(-120, -40), armL=(-120, 40), body=(-14, 0)); P_(31.6, .2, armR=(-60, -10), elbowR=-110, armL=(-20, 30), head=(6, 25)); [P_(BO0 + .1 + i * .19, .18, legL=-28 * (-1) ** i, legR=28 * (-1) ** i, armR=(-75, -20), armL=(-75, 20), body=(-8, 0)) for i in range(4)]; P_(BO0 + .9, .15, legL=0, legR=0); stand(33.96, armR=(-65, -5), armL=(-55, 5), elbowR=-30, body=(24, 0), legL=-30, kneeL=40); [P_(34.3 + i * .16, .15, armR=(-65 - 25 * (i % 2), -5)) for i in range(9)]
    stand(35.96, armR=(-20, -60), armL=(-20, 60)); [P_(36.2 + i * .18, .17, armR=(-30, -80 - 20 * (-1) ** i), armL=(-30, 80 - 20 * (-1) ** i), body=(6 * (-1) ** i, 5)) for i in range(10)]; P_(38.3, .2, **{**REST, **HD}); P_(40.2, .2, **{**REST, "armL": (-110, 25), "head": (-12, -40)}); SIT = dict(legL=-88, legR=-88, kneeL=12, kneeR=12, armR=(-35, -28), armL=(-35, 28), elbowR=-35, elbowL=-35)
    stand(42.26, **SIT); [P_(42.8 + i * .3, .28, head=(4, 22 * (-1) ** i)) for i in range(10)]; stand(46.11, armR=(-150, -25), head=(-28, -15)); P_(46.9, .2, armL=(-150, 25), armR=(-150, -25)); stand(47.96, **SIT); [P_(48.2 + i * .4, .38, head=(-4, 20 * (-1) ** i)) for i in range(12)]; P_(53.5, .2, armR=(-20, -70), armL=(-20, 70), head=(18, 0)); P_(54.2, .2, head=(6, 40)); stand(54.91, body=(22, 0), head=(26, 10), armR=(-15, -20), armL=(-15, 20)); P_(56.8, .12, **{**REST, "armR": (-160, -45), "armL": (-160, 45)}); [P_(57.0 + i * .15, .14, armR=(-150, -50 + 25 * (-1) ** i), armL=(-150, 50 + 25 * (-1) ** i)) for i in range(6)]
    stand(58.11, head=(-25, 0)); P_(59.0, .12, **{**REST, "armR": (-130, -50), "armL": (-130, 50), "body": (-10, 0)}); P_(59.8, .12, **{**REST, **HD}); stand(60.26, armR=(-82, 14), armL=(-82, -14), body=(6, 0)); [P_(60.4 + i * .28, .27, armR=(-82 + 22 * math.cos(i * 1.6), 14 * math.sin(i * 1.6)), armL=(-82 - 22 * math.cos(i * 1.6), 14 * math.sin(i * 1.6)), body=(6, 9 * math.sin(i * 1.6))) for i in range(9)]; stand(63.21, **CH); x.wave(J, 64.2, 4, .3); P_(65.6, .2, **{**REST, "armR": (-60, -30), "armL": (-60, 30), "elbowR": -20}); P_(68.0, .2, **{**REST, **CH})
    stand(68.71, body=(24, 0), head=(28, 0), armR=(-10, -30), armL=(-10, 30)); P_(69.9, .25, **{**REST, "armR": (-25, -60), "armL": (-25, 60), "elbowR": -50, "elbowL": -50, "head": (0, 25)}); P_(70.8, .2, **{**REST, "head": (30, 0), "body": (18, 0)}); P_(71.4, .15, **{**REST, "armR": (-80, -10)}); stand(71.86, **CH); x.wave(J, 72.1, 24, .3)

    # ================================================================ camera: one calm flight, about 30 views a minute
    tubaim = lambda t: tubp(t) + V((-.5, 0, .35)); rel = lambda fn, t, o: tuple(fn(t) + V(o)); lk = lambda t: V((44.5, 30 + 17 * sm(51.9, 53.6, t), -.4))
    k.fly([
        (0, (1.3, -2.7, 2.35), (1.45, 2.2, 1.45), 22, "cut"), (.65, (-4.6, -11.2, 4.4), (0, 3.0, 2.1), 25, 1.2), (2.7, (3.4, -7.8, 2.7), (.1, 1.2, 2.5), 25, 1.0), (3.95, (1.3, -6.4, 1.1), (0, 1, 1.6), 23, 1.0), (5.3, (-1.6, -10.8, 3.0), (0, 2, 3.1), 24, 1.0), (6.85, (4.6, -11.5, 2.6), (.3, 0, 1.9), 25, 1.0),
        (8.45, (2.6, -7.4, -3.0), (.3, 0, -3.7), 25, 1.2), (9.95, (-5.4, -13.0, 3.2), (0, 2, 2.2), 25, 1.2), (11.35, (-7.4, -4.4, 1.9), (-4.7, 1.5, 1.2), 26, 1.1), (13.0, (-8.2, -7.6, .5), (-4.8, .6, -.2), 25, 1.1), (15.0, (6.4, -8.2, -.6), (9.0, 3.4, .9), 23, 1.3), (17.1, (-7.6, -5.4, -1.4), (-8.4, 0, -1.7), 25, 1.4), (19.2, (-9.3, -2.1, -1.8), (-9.0, 0, -1.9), 26, 1.1),
        (21.1, (-8.0, -4.0, -1.7), (-8.6, 0, -1.9), 25, 1.1), (22.7, (-6.0, -6.6, .7), (-7.7, .8, -.65), 25, 1.2), (24.95, (-2.4, -12.5, 1.8), (-.6, 1, .6), 25, 1.1), (26.4, (9.0, -12.0, 2.8), (6.8, 1, .5), 24, 1.3), (28.1, (-3.6, -4.4, 1.2), (-5.7, .9, .8), 26, 1.3), (29.65, (4.3, -5.2, -.3), (2.8, .3, -.75), 25, 1.2), (32.3, (7.6, -4.8, .1), (5.6, .8, -.2), 25, 1.0), (33.75, (3.4, -3.9, -.7), (2.6, 0, -.8), 25, 1.1),
        (35.55, (3, -29, 24), (-8, 26, 0), 23, 1.45), (37.8, (-4.4, -16.0, 3.6), (-3.8, 4, .2), 24, 1.1), (39.2, (-20, -21, 5.8), (-45, 9, 4.8), 23, 1.15), (41.3, (2, -16.5, 3.8), (3.4, 10, -.8), 24, 1.5), (42.95, rel(tubaim, 44.05, (1.9, -4.9, 1.5)), tubaim, 25, 1.1, 3), (44.75, (22.5, -13.5, 2.6), (31.5, 3.5, 1.2), 23, 1.3), (46.25, (20.4, -7.4, -.4), (25.4, 2.4, .2), 23, 1.1), (47.8, (28.0, -6.6, 2.4), (32.0, 3.6, 1.1), 24, 1.2),
        (49.6, (36.6, -5.4, 4.0), (37.4, 3.6, 1.9), 24, 1.2), (50.85, (48.4, -7.5, 4.4), (44.2, 3.6, .6), 24, 1.1), (51.95, (46.5, 2, 11.5), lk, 24, 1.3), (53.0, (21.6, -5.6, -1.4), (17.9, 3.4, -2.3), 25, (1.4, 6)), (54.85, (8.6, -5.4, -3.4), (9.6, 0, -4.4), 25, 1.2), (56.45, (-3, -15.5, 1.6), (2, 3, -.7), 24, 1.3), (58.2, (19.5, -18, 9.5), (32, 8, 2.0), 24, 1.4),
        (60.25, (19.6, -4.4, -2.3), (21.0, 1.2, -2.8), 26, 1.3), (62.75, (-5.8, -8.6, -.4), (-8.9, 1, -3.4), 25, 1.5), (64.85, (-7.0, -6.2, -3.0), (-9.3, .8, -4.3), 25, 1.1), (66.05, (-6.6, -6.4, -5.0), (-7.6, 0, -5.4), 25, 1.0), (67.3, (-1.2, -14.5, -.6), (-1.6, 2, -2.0), 25, 1.3), (69.0, (9.4, -7.2, -1.4), (5.3, 1.0, -2.4), 25, 1.3), (71.75, (24, -27, 27), (-3, 32, 2), 24, 1.7), (74.45, (15, -25, 15), (0, 27, .5), 24, 1.5), (76.3, (29, -13, 5.5), (33.5, 6, .6), 24, 1.1), (78.1, (33, -40, 42), (0, 34, 1), 25, 1.6)])
