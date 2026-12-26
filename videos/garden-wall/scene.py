"""Garden retaining wall. Everything is an outline in the XZ plane, extruded along y: patio x < 0, wall at x = 0, hill to the right.
Cut face at y = 0 shows the wall from the side; the front half (y < 0) is hidden only in section shots, on hard cuts."""
import bpy, functools, math, random
from mathutils import Vector, noise
from extras import Extras, RAD

CH, BD, BW = .2, .3, .45                    # block height, depth, width
YB, YF = 6.3, -6.3                          # ends of the wall
SET = .0375                                 # setback per row
def soft(u, w): return 0 if u < -w else u if u > w else (u + w) ** 2 / (4 * w)
def H0(x): return .45 * (soft(x - .45, .25) - soft(x - 6.6, .8)) + .04 * soft(x - 7, 1)
def bat(z): return SET * z / CH


def build(k):
    x = Extras(k); A, R, END = functools.lru_cache(None)(k.at), x.R, x.END; vis, flash, boxes, beams, ease = x.vis, x.flash, x.boxes, x.beams, x.ease
    # ------------------------------------------------------------ the important moments
    C1, D1 = A("So") - .06, A("But", 4) - .06                # section 1: trench, rain, gravel, fabric
    C2, D2 = A("So", 4) - .06, A("Now") - .06                # section 2: rows set back
    C3, D3 = A("Here's") - .05, A("So", 6) - .06             # section 3: grids
    HERO, BR = A("Congrats") - .05, A("same") - .28
    SECT = [(C1, D1), (C2, D2), (C3, D3)]; FRONT = [(0, C1), (D1, C2), (D2, C3), (D3, 1e9)]
    def cut(spans, a, b=1e9): return [(max(s, a), min(e, b)) for s, e in spans if min(e, b) > max(s, a)]
    def dual(fn, a, b=1e9):
        """Build something as a back half and a front half; the front one is away in section shots."""
        p, q = fn(0, YB), fn(YF, 0); vis(p, [(a, b)]); vis(q, cut(FRONT, a, b)); return p, q
    RAIN1, RAIN2 = (A("rains") - .25, A("So", 2) - .05), (A("storm") - .3, A("So", 3) - .1)
    k.sky(elev=50, azim=-52, turn=150); x.weather([RAIN1, RAIN2], storm=(.5, .55, .62), hits=(A("rains"), A("rains") + .16, A("storm")))
    for a, b in (RAIN1, RAIN2): x.rain(a, b, ((-7, 8), (-6, 12), (0, 9)), 7000, (2, .5, -14), .0045)
    k.sound("splash", A("rains"), -4)

    # ------------------------------------------------------------ materials
    blockm = k.tex("brushed_concrete", 1.1, tint=(2.0, 1.72, 1.36), bump=1.0, spec=.15, sat=.6).copy(); n, l = blockm.node_tree.nodes, blockm.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]; oi, mr, hs = (n.new("ShaderNode" + q) for q in ("ObjectInfo", "MapRange", "HueSaturation")); mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .74, 1.16
    l.new(oi.outputs["Random"], mr.inputs["Value"]); l.new(b.links[0].from_socket, hs.inputs["Color"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b)
    soilm = x.soil(((-6, (.46, .38, .32)), (-3.4, (.56, .46, .38)), (-1.6, (.68, .56, .45)), (-.9, (.62, .5, .4)), (-.4, (.52, .42, .34)), (1.2, (.5, .4, .32)), (3.4, (.44, .36, .29))), 2.4, 3.2, .7, -6, 3.4)
    fillm = k.tex("brown_mud_dry", 1.3, tint=(.74, .56, .44), bump=1.3, spec=.08, sat=.7).copy(); fill2 = fillm.copy(); looser = k.tex("brown_mud_dry", .9, tint=(.6, .46, .37), bump=1.4, spec=.08, sat=.6)
    grassm = x.patchy(x.twoscale(k.tex("leafy_grass", 2.6, tint=(.6, 1.15, .42), bump=.8, spec=.1, sat=1.05).copy(), .31), .09, .72, 1.15); under = k.mat("under", "#33451B", .95); blade = k.grass_mat("lawnblade"); wild = k.grass_mat("wildblade", "#4A6E1E", "#93AE42")
    pave = x.island(k.tex("brushed_concrete", 1.9, tint=(1.85, 1.74, 1.58), bump=.7, spec=.2, sat=.6).copy(), .8, 1.14); conc = k.tex("brushed_concrete", 3.2, tint=(1.75, 1.72, 1.64), bump=.6, spec=.2, sat=.5); wood = k.tex("wood_planks", 1.5, tint=(1.9, 1.5, 1.05)); fence = x.island(k.tex("wood_planks", 1.7, tint=(2.0, 1.55, 1.08)).copy(), .8, 1.15)
    white, dark, glass, steel, ink = k.mat("white", "#F2F0EA", .5), k.mat("darkm", "#2A2D31", .5), k.mat("glass", "#33464F", .06, .1, 0, .8), k.mat("steel", "#A9AFB4", .32, 1), k.mat("ink", "#23211F", .6); red, yellow = k.mat("red", "#C8281E", .3, 0, 0, .6), k.mat("yel", "#F2B50C", .35, 0, 0, .4)
    grav = [k.mat(f"gr{i}", c, .7, 0, 0, 0, 0, .15, 40) for i, c in enumerate(("#A9ABA8", "#8C9092", "#C2C0B8", "#777C80"))]; gravb = k.tex("gravel_ground_01", .7, tint=(.95, .97, 1.0), bump=1.1, spec=.1, sat=.2).copy(); mudm = k.mat("mud", "#5B3F28", .4, 0, 0, .3)
    fabric = k.mat("fabric", "#F2F1EC", .85, 0, 0, 0, 0, .25, 90); gridm = k.mat("grid", "#F0641E", .4, 0, 0, .3); pipem = k.mat("pipe", "#F3C21B", .4, 0, 0, .3); rope = k.mat("rope", "#C9A66B", .85); wat = x.runwater("wat", (.05, .30, .46), (.55, .86, .95), .82, (4, 4, 4), (0, 0, 5), 1.4); drop_ = k.mat("dropm", "#2F9FE0", .08, 0, 0, .9, .25)

    # ------------------------------------------------------------ ground: outline of the natural hill, and the dug-out versions
    HX = [-9 + i * .5 for i in range(18)] + [i * .05 for i in range(0, 61)] + [3.15 + i * .15 for i in range(0, 39)] + [9 + i for i in range(0, 5)]
    def outline(h, bottom=-6): return [(-9, bottom)] + [(p, h(p)) for p in HX] + [(13, bottom)]
    def base(h, a, b, trench=False):
        pts = outline(h)
        if trench: i = next(j for j, p in enumerate(pts) if p[0] >= 0 and j > 1); pts = [p for p in pts if p[0] < -.13 or p[1] < -1] ; pts = pts[:-1]; pts += [(-.13, 0), (-.13, -.36), (.5, -.36), (.5, 0)] + [(q, h(q)) for q in HX if q > .5] + [(13, -6)]
        return dual(lambda p, q: [x.side("base", pts, p, q, soilm)], a, b)
    def dug(e): return lambda q: min(H0(q), max(0, (q - e) * 2.4)) if q > 0 else 0
    E1, E2 = .95, 1.85; base(H0, 0, C1); base(dug(E1), C1, D2, True); base(dug(E2), D2, 1e9, True)
    plugs = [x.side("plug", [(-.13, z), (.5, z), (.5, z + .12), (-.13, z + .12)], 0, YB, soilm) for z in (-.36, -.24, -.12)]; t = A("trench")
    for i, o in enumerate(plugs[::-1]): vis([o], [(C1, t - .22 + i * .13)]); k.sound("dirt", t - .22 + i * .13)
    clod = x.stones("clod", .05, [looser], 5, True)
    for i in range(46): e = x.inst(clod, (0, 0, 0), 0, R.uniform(.5, 1.6)); t0 = t - .25 + R.uniform(0, .4); x.throw(e, t0, (R.uniform(-.1, .45), R.uniform(0, 3), -.05), (R.uniform(-4, -1.2), R.uniform(-.6, .4), R.uniform(2, 4.4)), .05, life=1.2); vis([e], [(t0, A("rains"))])
    heap = k.mound((-1.55, 1.2, 0), .7, .42, 3, looser); vis([heap], [(t + .1, D1)]); k.pop(heap, t + .05, sound=None); vis([heap], [(t + .05, D1)])

    # ------------------------------------------------------------ gravel, stones on the faces
    chips = x.stones("chips", .032, grav, 8, True); big = x.stones("chipsb", .032, grav, 6)
    def facing(name, pts, mat, dens, coll=None, scale=(.6, 1.35)):
        """Loose stones on the cut face of an outline."""
        n_ = len(pts); area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if area > 0 else pts[::-1]; o = k.add(name, [(a, -.006, b) for a, b in pts], [tuple(range(n_))], mat); k.scatter(o, coll or chips, dens, scale, 4, tilt=3); return o
    pad = [(-.12, -.355), (.49, -.355), (.49, -.2), (-.12, -.2)]
    PD = A("stone") - .25; p1, _ = dual(lambda p, q: [x.side("pad", pad, p, q, gravb)], PD); pf = facing("padface", pad, gravb, 1500); vis([pf], SECT and cut(SECT, PD))
    for o in [*p1, pf]: k.key(o, "location", PD, (0, 0, -.16), "SINE"); k.key(o, "location", PD + .3, (0, 0, 0))
    k.sound("rock", PD, 1)
    for i in range(70): e = x.inst(chips, (0, 0, 0), 0, R.uniform(.8, 1.7)); t0 = PD - .3 + R.uniform(0, .35); vis([e], [(t0, t0 + .32)]); p = (R.uniform(-.08, .45), R.uniform(0, 1.5)); k.key(e, "location", t0, (*p, 1.4), "QUAD", "EASE_IN"); k.key(e, "location", t0 + .3, (*p, -.2))

    # ------------------------------------------------------------ blocks
    def brick(name, w, seed):
        o = boxes(name, [((BD / 2, 0, CH / 2), (BD - .006, w - .012, CH - .006))], blockm); bm = o.modifiers.new("bevel", "BEVEL"); bm.width, bm.segments = .014, 2; f = boxes(name + "f", [((-.004, 0, CH / 2), (.02, w - .05, CH - .045))], blockm); fb = f.modifiers.new("bevel", "BEVEL"); fb.width, fb.segments = .012, 2; return x.coll(name, [o, f])
    BK, BHF = brick("block", BW, 1), brick("blockhalf", BW / 2, 2)
    def spots(i, p, q):
        """Block centres (y, half?) of row i between p and q, running bond, whole joint at y = 0."""
        out = []; y = p
        if i % 2: out.append((p + BW / 4, True)); y = p + BW / 2
        while y < q - .01:
            w = min(BW, q - y); out.append((y + w / 2, w < BW * .8)); y += w
        return out
    def row(i, p, q, bx, ret=None):
        """One row as a movable group, with the side return that runs back into the hill."""
        g = x.empty("row", (bx, 0, (i - 1) * CH)); [x.inst(BHF if h else BK, (0, y, 0), 0, 1, g) for y, h in spots(i, p, q)]; z = (i - 1) * CH
        if ret and i > 0:
            xe = next(q_ for q_ in (j * .05 for j in range(200)) if H0(q_) > z + CH * .5); y = q if q > 0 else p; a = BD + (BW / 2 if i % 2 else 0)
            while a < xe + .2: x.inst(BK, (a + BW / 2 - bx, y - math.copysign(BD, y), 0), 90 if y < 0 else -90, 1, g).location.x += 0; a += BW
        return g
    def raise_(rows, t0, t1, h=3.5):
        for j, o in enumerate(rows): t_ = t0 + (t1 - t0) * j / max(1, len(rows) - 1); x.fall(o, t_, h, .26, .015); yield o, t_
    def wall(i0, i1, a, b, bx, t0=None, t1=None, h=3.5):
        halves = [[row(i, p, q, bx(i), True) for i in range(i0, i1)] for p, q in ((0, YB), (YF, 0))]
        for s_, rows in enumerate(halves):
            if t0 is None: vis(rows, [(a, b)] if s_ == 0 else cut(FRONT, a, b))
            else:
                for o, t_ in raise_(rows, t0, t1, h):
                    vis([o], [(t_ - .26, b)] if s_ == 0 else cut(FRONT, t_ - .26, b))
                    if s_ == 0: k.sound("rock", t_, -1); k.dust(t_, (-.15, .5 if any(p_ < t_ < q_ for p_, q_ in SECT) else -2, max(.05, o.location.z)), .5, n=5)
        return halves
    straight = lambda i: 0.0; lean = lambda i: SET * i

    # ------------------------------------------------------------ fills and lawns
    def inv(h, z): return next(q for q in (j * .01 for j in range(1, 1300)) if h(q) >= z)
    def fillpts(h, z0, z1, s, b=lambda z: 0):
        """Soil between the wall side (offset s) and the hill, from z0 up to z1."""
        e0, e1 = max(inv(h, max(z0, .012)), s + b(z0) + .02), inv(h, z1); m = [e0 + (e1 - e0) * j / 12 for j in range(13)]; return [(s + b(z0), z0), (s + b(z1), z1)] + [(q, min(z1, max(z0, h(q)) - (.1 if z0 <= 0 and q < e1 - .01 else 0))) for q in m[::-1]]
    bc = bpy.data.collections.new("lawnblades"); k.lib.children.link(bc); [k._blades(bc, 10 + i, 46, .055, .07, blade) for i in range(4)]; wc = bpy.data.collections.new("wildblades"); k.lib.children.link(wc); [k._blades(wc, 20 + i, 46, .13, .11, wild) for i in range(4)]
    def turf(name, xa, xb, h, p, q, coll=None, dens=230, seed=1, step=.25):
        nx = max(2, round((xb - xa) / step)); o = x.grid(name, [xa + (xb - xa) * i / nx for i in range(nx + 1)], [p + (q - p) * j / 14 for j in range(15)], lambda a, b: h(a) + .012, under); k.scatter(o, coll or bc, dens, (.7, 1.25), seed, tilt=.14); return o
    def skirt(name, xa, xb, h, mat=None):
        """Thin dark turf edge on the cut face."""
        m = [xa + (xb - xa) * i / 30 for i in range(31)]; return x.side(name, [(q, h(q) + .015) for q in m] + [(q, h(q) - .05) for q in m[::-1]], -.012, .1, mat or under)
    # natural slope outside the terrace
    top1, top2 = inv(H0, 1.2), inv(H0, 2.4); LW0 = A("grid") + .3
    dual(lambda p, q: [turf("slopeA", .32, 12.5, H0, p, q, wc, 120, 3)], 0, C1); dual(lambda p, q: [turf("slopeB", 1.32, 12.5, H0, p, q, wc, 120, 3)], C1, A("row", 2) + .4); dual(lambda p, q: [turf("slopeB2", top1 - .1, 12.5, H0, p, q, wc, 120, 3)], A("row", 2) + .4, D2); dual(lambda p, q: [turf("slopeC", top1 - .1, 12.5, H0, p, q, wc, 120, 3)], D2, LW0); dual(lambda p, q: [turf("slopeC2", top2 - .1, 12.5, H0, p, q, wc, 120, 3)], LW0)
    sk = [skirt("skB", a, 12.5, H0) for a in (1.32, top1 - .1, top2 - .1)]; [vis([o], cut(SECT, a, b)) for o, a, b in zip(sk, (C1, A("row", 2) + .4, LW0), (A("row", 2) + .4, LW0, 1e9))]

    # ------------------------------------------------------------ 1: blocks just stacked, then the slide
    SL = A("slides") - .25; t0, t1 = .08, A("blocks") + .02
    wall(1, 7, 0, SL, straight, t0, t1); flash(blockm, A("blocks"), A("blocks") + .4)
    FILL0 = A("slope") + .05; flat = lambda q: 1.2
    def slump(q):  # surface after the slide
        u = (q + 1.9) / 4.6; return max(H0(q) + .01, 1.2 * ease(u) * (.9 + .1 * math.sin(q * 5))) if u > 0 else .0
    def sliding(p, q):
        n_ = 32; xs = [.3 + (top1 - .3) * i / n_ for i in range(n_ + 1)]; xt = [-1.95 + (top1 + 1.95) * i / n_ for i in range(n_ + 1)]; ys = [p + (q - p) * j / 14 for j in range(15)]; out = []
        for nm, dz, mt in (("fillA", 0, looser), ("lawnA", .012, under)):
            o = x.grid(nm, xs, ys, lambda a, b: 1.2 + dz, mt); W = len(xs); o.shape_key_add(name="Basis"); s_ = o.shape_key_add(name="slump")
            for j, yy in enumerate(ys):
                for i in range(W): w = 1 + .13 * noise.noise(Vector((yy * .8, 3, 1))); s_.data[j * W + i].co = (xt[i] * w if xt[i] < 0 else xt[i], yy, slump(xt[i]) + dz + .05 * noise.noise(Vector((xt[i] * 2, yy * 2, 0))))
            k.key(s_, "value", SL + .05, 0, "QUAD", "EASE_IN"); k.key(s_, "value", A("patio") - .05, 1); out.append(o)
        k.scatter(out[1], bc, 230, (.7, 1.25), 1, tilt=.14); return out
    for (p, q), sp in (((0, YB - .3), [(0, C1)]), ((YF + .3, 0), cut(FRONT, 0, C1))):
        f_, g_ = sliding(p, q); vis([f_], cut(sp, FILL0)); vis([g_], cut(sp, A("flat") - .1)); k.key(f_, "location", FILL0, (0, 0, -1.0), "SINE"); k.key(f_, "location", A("have") + .1, (0, 0, 0)); k.key(g_, "scale", A("flat") - .1, (.12, 1, 1), "SINE"); k.key(g_, "scale", A("lawn") + .05, (1, 1, 1))
    k.sound("dirt", FILL0 + .1); k.sound("dirt", FILL0 + .6); k.sound("whoosh", A("flat"))
    lost = []
    for i in range(1, 7):
        for p, q in ((0, YB), (YF, 0)):
            for y, h in spots(i, p, q):
                e = x.inst(BHF if h else BK, (0, y, (i - 1) * CH)); z = (i - 1) * CH; ph = .05 * math.sin(y * 1.3); vis([e], cut(FRONT, SL, C1))
                if i == 1:  # the bottom row shoots out
                    k.key(e, "location", SL, (0, y, 0), "QUAD", "EASE_OUT"); k.key(e, "location", A("onto") + .25, (-1.9 + ph * 4 + R.uniform(-.25, .25), y + R.uniform(-.1, .1), .02), "SINE"); k.key(e, "rotation_euler", SL, (0, 0, 0), "QUAD", "EASE_OUT"); k.key(e, "rotation_euler", A("onto") + .25, (0, 0, R.uniform(-.5, .5)))
                else: x.throw(e, SL + .1 + ph + (6 - i) * .05, (0, y, z), (-R.uniform(.7, 1.9) - .22 * i, R.uniform(-.3, .3), R.uniform(-.2, .6)), lambda a, b, r=R.uniform(.0, .26): r if a < -.4 else max(0, slump(a)) + r * .4, (R.uniform(-1.5, 1.5), -R.uniform(1.5, 4.5), R.uniform(-1.5, 1.5)), 1.9, bounce=.12)
                lost.append(e)
    for i in range(7): k.dust(SL + .3 + i * .1, (-.6 - i * .15, -4.5 + i * 1.5, .2), 1.2); k.sound("rock", SL + .15 + i * .13, 0 if i % 2 else 2)
    k.sound("impact", A("slides"), 1); k.sound("thud", A("patio"))

    # ------------------------------------------------------------ 2: buried first row, rain
    BURY = A("bury"); [dual(lambda p, q, c=c: [x.side("packed", c, p, q, fillm)], BURY + .3) for c in ([(-.13, -.2), (0, -.2), (0, -.004), (-.13, -.004)], [(.3, -.2), (.5, -.2), (.5, -.004), (.3, -.004)])]; r0 = wall(0, 1, BURY - .26, D1, straight, BURY, BURY); flash(blockm, BURY + .02, BURY + .42); k.sound("impact", BURY, 0)
    wall(1, 7, 0, D1, straight, A("row", 2) - .05, A("row", 2) + .4)
    GR = A("foot") - .3; W1 = A("rains")
    def poly(name, pts, mat, a, b): return dual(lambda p, q: [x.side(name, pts, .004 if p == 0 and name.startswith("fill") else p, q, mat)], a, b)[0]
    wr1 = A("row", 2) + .38; poly("fillB", fillpts(dug(E1), 0, 1.19, .3), fillm, wr1, GR); k.sound("dirt", wr1);
    for a, b, s in ((wr1 + .02, GR, .3), (GR, D1, .62)):
        dual(lambda p, q: [turf("lawnB", s, top1 + .05, flat, p, q, seed=2)], a, b); o = skirt("skl", s, top1 + .05, flat); vis([o], cut(SECT, a, b))
    flash(fillm, A("sponge"), A("sponge", end=True) + .05); SPG = (A("sponge") - .08, A("sponge", end=True) + .1)
    def wetface(s, a, keys, h=dug(E1), b=lambda z: 0, zt=1.16):
        """Blue ground water standing in the soil, seen on the cut face; rises and falls."""
        m = k.mats.get("wetface")
        if not m:
            m = k.mats["wetface"] = bpy.data.materials.new("wetface"); m.use_nodes = True; q, w = m.node_tree.nodes, m.node_tree.links; pb = q["Principled BSDF"]; tr, mx, nz, g, mr_ = (q.new("ShaderNode" + t) for t in ("BsdfTransparent", "MixShader", "TexNoise", "NewGeometry", "MapRange")); pb.inputs["Base Color"].default_value = (.02, .17, .38, 1); pb.inputs["Roughness"].default_value = .15; nz.inputs["Scale"].default_value = 5; nz.inputs["Detail"].default_value = 5
            w.new(g.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], mr_.inputs["Value"]); mr_.inputs["From Min"].default_value, mr_.inputs["From Max"].default_value, mr_.inputs["To Min"].default_value, mr_.inputs["To Max"].default_value = .35, .65, .18, .62; w.new(mr_.outputs[0], mx.inputs[0]); w.new(tr.outputs[0], mx.inputs[1]); w.new(pb.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
        pts = fillpts(h, 0, zt, s, b); o = k.add("wet", [(a_, -.02, z) for a_, z in pts], [tuple(range(len(pts)))], m); o.visible_shadow = False
        for t, v in keys: k.key(o, "scale", t, (1, 1, max(.004, v)), "SINE")
        return o
    we = wetface(.3, 0, ((W1 + .1, 0), (A("up") + .1, .55), (A("sponge") + .2, 1), (GR, 1))); vis([we], [(W1 + .1, SPG[0]), (SPG[1], GR)]); we2 = wetface(.62, 0, ((GR, 1), (A("holes"), .96), (A("bottom", 2) + .35, .03))); vis([we2], [(GR, A("But", 3))])
    for i in range(4): k.sound("drip", W1 + .4 + i * .5)
    # arrows of water pressure, longer at the bottom
    arr = []
    for i, z in enumerate((.16, .42, .68, .94)):
        L = 1.15 - .24 * i; o = x.side("arrow", [(.0, 0), (.24, .15), (.24, .06), (L, .06), (L, -.06), (.24, -.06), (.24, -.15)], -.10, -.03, drop_, .012); o.location = (.33, -.03, z); arr.append(o); t = A("shoves") - .15 + i * .07; vis([o], [(t, GR)]); k.key(o, "location", t, (1.1, -.03, z), "QUAD", "EASE_OUT"); k.key(o, "location", t + .25, (.33, -.03, z))
        for j in range(6): u = t + .45 + j * .42; k.key(o, "location", u, (.33, -.03, z), "SINE"); k.key(o, "location", u + .2, (.45, -.03, z), "SINE")
    k.sound("whoosh", A("shoves")); k.sound("rock", A("wall", 1) + .15)
    def bulge(rows, t0, t1, amt, back=None):
        for i, o in enumerate(rows):
            p = tuple(o.location); d = amt * math.sin(min(1, (i + .8) / len(rows)) * math.pi * .62); k.key(o, "location", t0, p, "SINE"); k.key(o, "location", t1, (p[0] - d, p[1], p[2])); k.key(o, "rotation_euler", t0, (0, 0, 0), "SINE"); k.key(o, "rotation_euler", t1, (0, -RAD(amt * 9), 0))
            if back: k.key(o, "location", back, (p[0] - d, p[1], p[2]), "SINE"); k.key(o, "location", back + .3, p); k.key(o, "rotation_euler", back, (0, -RAD(amt * 9), 0), "SINE"); k.key(o, "rotation_euler", back + .3, (0, 0, 0))
    B_rows = [o for o in k.s.collection.objects if o.name.startswith("row")][-12:-6]; bulge(B_rows, A("shoves"), A("wall") + .3, .22, GR - .15)
    bd = x.sign("HYDROSTATIC\nPRESSURE", 1.75, .72, (-1.62, .55, 0), 0, .2, .55); t = A("hydrostatic"); vis([bd], [(t - .3, GR)]); x.fall(bd, t, 4); k.sound("wood", t); k.dust(t, (-1.6, .3, .05), .6); flash(k.mats["board"], t, A("pressure", end=True))

    # ------------------------------------------------------------ 3: a foot of gravel, the pipe, the mud, the fabric
    poly("fillC", fillpts(dug(E1), 0, 1.19, .62), fillm, GR, D1); GP0, GP1 = A("foot") - .1, A("gravel") + .25; col = [(.302, 0), (.618, 0), (.618, 1.17), (.302, 1.17)]
    gb = poly("gravel", col, gravb, GP0, D1); gf = facing("gravelface", col, gravb, 2300); vis([gf], [(GP0, D1)])
    for o in (*gb, gf): k.key(o, "scale", GP0, (1, 1, .01), "LINEAR"); k.key(o, "scale", GP1, (1, 1, 1))
    for i in range(120): e = x.inst(chips, (0, 0, 0), 0, R.uniform(.8, 1.5)); t0 = GP0 - .25 + (GP1 - GP0) * i / 120; p = (R.uniform(.33, .59), R.uniform(-.0, 1.2)); vis([e], [(t0, t0 + .3)]); k.key(e, "location", t0, (*p, 2.6), "QUAD", "EASE_IN"); k.key(e, "location", t0 + .28, (*p, 1.15 * i / 120))
    k.sound("rock", GP0, 2); k.sound("rock", GP0 + .35); flash(gravb, A("foot"), A("foot") + .4); [flash(m, A("foot"), A("foot") + .4) for m in grav]
    rf = x.rule(.31, (.305, -.1, 1.36), "x", .11, .31 / 3); vis([rf], [(A("foot") - .3, A("pipe") - .25)]); x.fall(rf, A("foot"), 2); b1 = x.sign("1 FT", .62, .3, (.46, -.1, 1.52), 0, .19, 0); vis([b1], [(A("foot") - .25, A("pipe") - .25)]); x.fall(b1, A("foot") + .05, 2); k.sound("wood", A("foot"))
    PI = A("pipe"); PX, PZ = .46, .115; pl = k.cyl(.085, 7.0, (0, 0, 0), pipem, .004, 40); pl.rotation_euler[0] = math.pi / 2; ins = k.cyl(.07, .02, (0, -3.505, 0), dark, 0, 32); ins.rotation_euler[0] = math.pi / 2
    ribs = [k.cyl(.092, .02, (0, -3.45 + i * .07, 0), pipem, .004, 40) for i in range(26)]
    for o in ribs: o.rotation_euler[0] = math.pi / 2
    hol = []
    for i in range(13):
        for a in (20, 75, 130): o = k.cyl(.0135, .012, (-.088 * math.cos(RAD(a)), -3.415 + i * .14, .088 * math.sin(RAD(a))), dark, 0, 16); o.rotation_euler[1] = -RAD(90 - a); hol.append(o)
    pg = k.group([pl, ins, *ribs, *hol], (PX, 2.55, PZ), "pipe"); vis([pg], [(PI - .3, D1)]); x.slide(pg, PI, (0, -4.5, .5), .32); k.sound("metal", PI, -2); k.sound("thud", PI); flash(pipem, PI, PI + .4)
    fl = x.side("spout", [(0, .02), (.05, .03), (.05, -.05), (-.05, -.05), (-.05, .02)], -.02, 0, wat); bpy.data.objects.remove(fl)
    def spout(a, b, stop=None):
        pts = [(PX, -.93 - .0, PZ - .01), (PX, -1.12, PZ - .03), (PX - .02, -1.3, PZ - .16), (PX - .03, -1.42, PZ - .5), (PX - .03, -1.5, -1.6)]; s_ = k.tube(pts, .055, wat); vis([s_], [(a, b)]); 
        if stop: k.key(s_.data, "bevel_depth", stop, .055, "SINE"); k.key(s_.data, "bevel_depth", b, .004)
        return s_
    spout(A("holes") + .1, A("clogged") + .1, A("until")); k.sound("splash", A("holes") + .1, -3); k.sound("drip", A("clogged"), 2)
    MU0, MU1 = A("mud") - .1, A("clogged"); 
    for i in range(170):  # mud creeping in from the soil side
        z = R.uniform(.12, 1.14); u = R.random(); t0 = MU0 + (MU1 - MU0 - .5) * u; e = x.inst(clod, (0, 0, 0), R.uniform(0, 360), 1); xe = .60 - .27 * R.random() ** (.6 if u > .5 else 1.4); e.scale = (.02,) * 3; vis([e], [(t0, A("So", 3) - .04)]); k.key(e, "location", t0, (.66, -.02, min(1.15, z + .12)), "SINE"); k.key(e, "location", t0 + .7, (xe, -.028, z)); s_ = R.uniform(.45, .95); k.key(e, "scale", t0, (.2,) * 3, "SINE"); k.key(e, "scale", t0 + .5, (s_, s_ * .5, s_ * .8))
    TC = A("So", 3) - .04
    for m in grav + [gravb]: x.fade(m, mudm, ((MU0 + .3, 0), (MU1, .72), (TC - .02, .72), (TC + .02, 0)))
    k.sound("dirt", MU0); k.sound("dirt", MU0 + .9); wm = wetface(.62, 0, ((MU1 - .5, .03), (TC, .5))); vis([wm], [(MU1 - .5, TC)])
    FB0, FB1 = A("filter") - .05, A("fabric") + .3; fs = dual(lambda p, q: [k.box((.022, q - p, 1.24), (.622, (p + q) / 2, .62), fabric, .004)], FB0, D1)[0]; ff = k.box((.03, .06, 1.24), (.622, -.05, .62), fabric, .006); vis([ff], [(FB0, D1)]); flap = k.box((.34, 6.2, .02), (.80, 3.1, 1.235), fabric, .006); vis([flap], [(FB0, D1)])
    for o in (*fs, ff): z = o.location.z; k.key(o, "scale", FB0, (1, 1, .02), "LINEAR"); k.key(o, "scale", FB1, (1, 1, 1)); k.key(o, "location", FB0, (o.location.x, o.location.y, 1.23), "LINEAR"); k.key(o, "location", FB1, (o.location.x, o.location.y, z))
    rl = k.cyl(.07, 6.4, (.64, 3.05, 1.3), fabric, .01, 32); rl.rotation_euler[0] = math.pi / 2; vis([rl], [(FB0 - .3, FB1 + .12)]); k.key(rl, "location", FB0 - .3, (.64, 3.05, 2.6), "QUAD", "EASE_IN"); k.key(rl, "location", FB0, (.64, 3.05, 1.3), "LINEAR"); k.key(rl, "location", FB1, (.64, 3.05, .08)); k.key(rl, "rotation_euler", FB0, (math.pi / 2, 0, 0), "LINEAR"); k.key(rl, "rotation_euler", FB1, (math.pi / 2, 14, 0)); k.key(rl, "scale", FB0, (1, 1, 1), "LINEAR"); k.key(rl, "scale", FB1, (.4, .4, 1))
    k.sound("whoosh", FB0); flash(fabric, A("filter") + .05, A("fabric", end=True))
    for i in range(54):  # water passes, mud does not
        z = R.uniform(.2, 1.1); t0 = A("Water", 2) - .2 + R.uniform(0, 2.6); d = k.ball(.019, (0, 0, 0), drop_, (1.3, 1, 1)); vis([d], [(t0, t0 + 1.0)]); k.key(d, "location", t0, (1.05, -.05, z), "LINEAR"); k.key(d, "location", t0 + .5, (.58, -.06, z - .03), "QUAD", "EASE_IN"); k.key(d, "location", t0 + 1.0, (.42, -.05, max(.12, z - .75)))
    for i in range(34):
        z = R.uniform(.25, 1.12); t0 = A("mud", 2) - .55 + R.uniform(0, .8); e = x.inst(clod, (0, 0, 0), 0, R.uniform(.5, .85)); vis([e], [(t0, D1)]); k.key(e, "location", t0, (R.uniform(1.0, 1.2), -.05, z + .03), "QUAD", "EASE_IN"); k.key(e, "location", t0 + .4, (.675, -.05, z), "QUAD", "EASE_OUT"); k.key(e, "location", t0 + .48, (.70, -.05, z - .01), "SINE"); k.key(e, "location", t0 + 1.2, (.685, -.05, max(.03, z - .16)))
    k.sound("drip", A("Water", 2)); k.sound("drip", A("through"), 2); k.sound("dirt", A("mud", 2)); k.sound("thud", A("doesn't"), -3)
    spout(A("Water", 2) + .2, D1)

    # ------------------------------------------------------------ 4: tips forward, then every row further back
    tp = x.empty("tipper", (0, 0, 0)); TW = wall(1, 7, D1, C2, straight)
    for h_ in TW:
        for o in h_: o.parent = tp
    tb = wall(0, 1, D1, C2, straight); t = A("tips"); k.key(tp, "rotation_euler", D1, (0, 0, 0), "SINE"); k.key(tp, "rotation_euler", t - .1, (0, -RAD(1.5), 0), "SINE"); k.key(tp, "rotation_euler", A("forward") + .35, (0, -RAD(17), 0), "SINE"); k.key(tp, "rotation_euler", C2, (0, -RAD(15), 0)); k.sound("rock", t, 1); k.sound("rock", A("forward"))
    def terrace1(a, b, bf, s=.62):
        poly("fillD", fillpts(dug(E1), 0, 1.19, s, bf), fillm, a, b); dual(lambda p, q: [turf("lawnD", s + bf(1.2) - .02, top1 + .05, flat, p, q, seed=2)], a, b); c = [(.302, 0), (.618, 0), (.618 + bf(1.17), 1.17), (.302 + bf(1.17), 1.17)]; poly("gravelD", c, gravb, a, b); g_ = facing("gravelfaceD", c, gravb, 2300); vis([g_], cut(SECT, a, b))
        fa = [(.612, 0), (.634, 0), (.634 + bf(1.24), 1.24), (.612 + bf(1.24), 1.24)]; poly("fabD", fa, fabric, a, b); q_ = x.side("fabf", fa, -.03, 0, fabric); vis([q_], cut(SECT, a, b)); o = skirt("skD", s + bf(1.2), top1 + .05, flat); vis([o], cut(SECT, a, b))
        pc = k.group([k.cyl(.085, .5, (0, -.12, 0), pipem, .004, 40), k.cyl(.07, .02, (0, -.372, 0), dark, 0, 32)], (PX, .12, PZ), "pipeend"); [setattr(c_, "rotation_euler", (math.pi / 2, 0, 0)) for c_ in pc.children]; vis([pc], cut(SECT, a, b))
    terrace1(D1, C2, lambda z: 0); terrace1(C2, D2, bat); ST = [A("set") + (A("back", 2) + .1 - A("set")) * i / 5 for i in range(6)]
    SR = wall(0, 7, C2, D2, straight)
    for h_ in SR:
        for i, o in enumerate(h_):
            if i: p = tuple(o.location); t = ST[i - 1]; k.key(o, "location", t - .16, p, "QUAD", "EASE_IN"); k.key(o, "location", t + .05, (lean(i) + .012, p[1], p[2]), "QUAD", "EASE_OUT"); k.key(o, "location", t + .14, (lean(i), p[1], p[2])); (k.sound("rock", t, 0) if h_ is SR[0] else None)
    flash(blockm, A("leans"), A("leans") + .5); k.sound("impact", A("leans"), -2)
    ln = beams("leanline", [((-.13, 0, -.02), (-.13 + bat(1.75), 0, 1.75), .028)], red); ln.location.y = -.12; vis([ln], [(A("leans") - .05, D2)]); k.key(ln, "scale", A("leans") - .05, (1, 1, .02), "QUAD", "EASE_OUT"); k.key(ln, "scale", A("leans") + .25, (1, 1, 1))

    # ------------------------------------------------------------ 5: twice as tall, and gone again
    BU = A("wins") - .02; low = wall(0, 7, D2, BU, lean); TL0, TL1 = A("wall", 3) - .1, A("taller") + .1; hi = wall(7, 13, D2, BU, lean, TL0, TL1); poly("fillE1", fillpts(dug(E2), 0, 1.19, .3, bat), fillm, D2, BU); dual(lambda p, q: [turf("lawnE1", .3 + bat(1.2), top1 + .05, flat, p, q, seed=2)], D2, TL0 + .2)
    flash(blockm, A("taller"), A("taller") + .4); f2 = poly("fillE2", fillpts(H0, 1.19, 2.39, .3, bat), fillm, TL0, BU)
    fl2 = dual(lambda p, q: [turf("lawnE2", .32 + bat(2.4), top2 + .05, lambda _: 2.4, p, q, seed=5)], TL1 - .15, BU)
    for g_ in fl2:
        for o in g_: k.key(o, "scale", TL1 - .15, (.1, 1, 1), "SINE"); k.key(o, "scale", TL1 + .2, (1, 1, 1))
    k.sound("dirt", TL0 + .1); k.sound("dirt", TL1)
    for h_ in low + hi:
        for o in h_:
            p = o.location.copy(); z = p.z; d = .2 * math.sin(max(0, min(1, z / 2.4)) * math.pi * .7); fr = round(k.f(A("soil", 3) - .1)); k.key(o, "location", A("soil", 3) - .15, tuple(p), "SINE"); k.key(o, "location", BU, (p.x - d, p.y, p.z)); k.key(o, "rotation_euler", A("soil", 3) - .15, (0, 0, 0), "SINE"); k.key(o, "rotation_euler", BU, (0, -.05, 0))
    def slump2(q): u = (q + 3.0) / 7.6; return max(H0(q) * .97, 2.4 * ease(u) * (.93 + .07 * math.sin(q * 4))) if u > 0 else 0
    for (p, q) in ((0, YB - .3), (YF + .3, 0)):
        n_ = 36; xs = [.55 + (top2 - .55) * i / n_ for i in range(n_ + 1)]; xt = [-3.05 + (top2 + 3.05) * i / n_ for i in range(n_ + 1)]; ys = [p + (q - p) * j / 14 for j in range(15)]
        for nm, dz, mt in (("mess", 0, looser), ("messlawn", .012, under)):
            o = x.grid(nm, xs, ys, lambda a, b: 2.4 + dz, mt); W = len(xs); o.shape_key_add(name="Basis"); s_ = o.shape_key_add(name="slump")
            for j, yy in enumerate(ys):
                for i in range(W): w = 1 + .22 * noise.noise(Vector((yy * .7, 8, 1))); s_.data[j * W + i].co = (xt[i] * w if xt[i] < 0 else xt[i], yy, slump2(xt[i]) + dz + .08 * noise.noise(Vector((xt[i] * 2, yy * 2, 0))))
            k.key(s_, "value", BU, 0, "QUAD", "EASE_IN"); k.key(s_, "value", BU + .6, 1); vis([o], [(BU, C3)])
            if dz: k.scatter(o, bc, 200, (.7, 1.25), 1, tilt=.14)
    for i in range(1, 13):
        for p, q in ((0, YB), (YF, 0)):
            for y, h in spots(i, p, q):
                z = (i - 1) * CH; d = .2 * math.sin(max(0, min(1, z / 2.4)) * math.pi * .7); e = x.inst(BHF if h else BK, (0, 0, 0)); vis([e], [(BU, C3)]); mid = math.exp(-(y / 3.6) ** 2)
                x.throw(e, BU, (lean(i) - d, y, z), (-(1.0 + 3.4 * math.sin(z / 2.4 * math.pi * .8) * (.35 + mid)) * R.uniform(.7, 1.2), R.uniform(-.5, .5), R.uniform(-.2, 1.3)), lambda a, b, r=R.uniform(0, .3): (r if a < -.8 else max(0, slump2(a)) + r * .5), (R.uniform(-3, 3), -R.uniform(1, 6), R.uniform(-3, 3)), 1.5, bounce=.15)
    for i in range(9): k.dust(BU + i * .05, (-.6 - i * .14, -4.5 + i * 1.1, .3 + .15 * i), 1.9)
    k.sound("impact", BU, 4); k.sound("rock", BU + .1, 3); k.sound("thunder", BU, -5); k.sound("rock", BU + .4, 1)

    # ------------------------------------------------------------ 6: reinforced earth, layer by layer
    GL = 1.5; Z = [0, .4, 1.0, 1.6, 2.2, 2.4]; whole = x.empty("whole"); T0 = [A("make") - .15, A("Every", 2) - .1, A("rows") - .05, A("bury", 2) + .05, A("grid") - .1]; hz = dug(E2); own = []
    # rows of every layer: row i sits at z (i - 1) * CH
    lay = [range(0, 3), range(3, 6), range(6, 9), range(9, 12), range(12, 13)]
    def grid_(z, p, q):
        """Sheet of plastic mesh from the wall face back into the hill."""
        x0 = bat(z) + .03; s_ = [((x0, p + j * .11, z), (x0 + GL, p + j * .11, z), .016, .012) for j in range(int((q - p) / .11) + 1)] + [((x0 + i * .11, p, z), (x0 + i * .11, q, z), .02, .012) for i in range(int(GL / .11) + 1)]; return beams("geogrid", s_, gridm)
    allg = []
    for j in range(5):
        t = T0[j]; tg = t; tb_ = t + (.05 if j == 0 else .26)
        if j:  # grid first, unrolled from the wall
            g_, gf_ = grid_(Z[j], -.62, YB - .3), grid_(Z[j], YF + .3, -.62); allg += [g_, gf_]
            for o, sp in ((g_, [(tg, 1e9)]), (gf_, cut(FRONT, tg))): vis([o], sp); o.parent = whole; k.key(o, "scale", tg, (.05, 1, 1), "SINE", "EASE_OUT"); k.key(o, "scale", tg + .28, (1, 1, 1))
            ro = k.cyl(.06, YB, (0, YB / 2 - .3, Z[j] + .07), gridm, .01, 24); ro.rotation_euler[0] = math.pi / 2; vis([ro], [(tg, tg + .3)]); k.key(ro, "location", tg, (bat(Z[j]), YB / 2 - .3, Z[j] + .07), "SINE", "EASE_OUT"); k.key(ro, "location", tg + .28, (bat(Z[j]) + GL, YB / 2 - .3, Z[j] + .07)); k.sound("whoosh", tg, -3); k.sound("metal", tg + .2, -8)
        for (p, q), s_ in (((0, YB), 0), ((YF, 0), 1)):
            for i in lay[j]:
                o = row(i, p, q, lean(i), True); o.parent = whole; tt = tb_ + (i - lay[j][0]) * .05; sp = [(tt - .24, 1e9)] if s_ == 0 else cut(FRONT, tt - .24); vis([o], sp); x.fall(o, tt, 2.6, .24, .012); (k.sound("rock", tt, 0) if s_ == 0 else None)
            zb_, zt_ = Z[j] + (.006 if j else 0), Z[j + 1] - .008 if j < 4 else 2.385
            for nm, x0, x1, mt in (("gv", .30, .612, gravb), ("reinf", .62, None, fill2)):
                if x1: pts = [(x0 + bat(zb_), zb_), (x1 + bat(zb_), zb_), (x1 + bat(zt_), zt_), (x0 + bat(zt_), zt_)]
                else: xe = GL + .06; pts = [(x0 + bat(zb_), zb_), (xe + bat(zb_), zb_), (xe + bat(zt_), zt_), (x0 + bat(zt_), zt_)]
                o = x.side(nm, pts, p, q, mt); o.parent = whole; vis([o], [(tb_, 1e9)] if s_ == 0 else cut(FRONT, tb_)); k.key(o, "location", tb_, (0, 0, .5), "QUAD", "EASE_IN"); k.key(o, "location", tb_ + .16, (0, 0, 0))
                if x1 and s_ == 0: g2 = facing("gvf", pts, gravb, 2000); g2.parent = whole; vis([g2], cut(SECT, tb_ + .1))
            xe = GL + .06; back_ = fillpts(hz, zb_, zt_, xe, bat); o = x.side("backfill", back_, p or .004, q, fillm); vis([o], [(tb_, 1e9)] if s_ == 0 else cut(FRONT, tb_))
        k.sound("dirt", tb_ + .1)
    fb3 = x.side("fab3", [(.612, 0), (.632, 0), (.632 + bat(2.42), 2.42), (.612 + bat(2.42), 2.42)], -.025, 0, fabric); fb3.parent = whole; vis([fb3], [(T0[4] + .3, D3)]); flash(gridm, A("grid") + .1, A("grid", end=True) + .2)
    LW = T0[4] + .5; DIG0, DIG1 = A("dig", 2) - .1, A("new") + .1; lt = dual(lambda p, q: [turf("lawnG", .32 + bat(2.4), top2 + .05, lambda _: 2.4, p, q, seed=5)], LW)
    for g_ in lt:
        for o in g_:
            k.key(o, "scale", LW, (.1, 1, 1), "SINE"); k.key(o, "scale", LW + .3, (1, 1, 1)); k.key(o, "scale", DIG0, (1, 1, 1), "SINE"); k.key(o, "scale", DIG1, (.14, 1, 1), "CONSTANT"); k.key(o, "scale", HERO, (1, 1, 1), "CONSTANT")
    skg = skirt("skG", .32 + bat(2.4), top2 + .05, lambda _: 2.4); vis([skg], cut(SECT, LW + .3)); bare = dual(lambda p, q: [x.grid("bare", [.6 + i * .3 for i in range(18)], [p + (q - p) * j / 20 for j in range(21)], lambda a, b: 2.402 + .035 * noise.noise(Vector((a * 3, b * 3, 0))), looser)], DIG0, HERO)
    # pulling: wall, grids and soil move as one block, a hand's width
    PU0, PU1 = A("move") - .1, A("along") - .05; k.key(whole, "location", PU0, (0, 0, 0), "SINE"); k.key(whole, "location", A("dragging"), (-.05, 0, 0), "SINE"); k.key(whole, "location", PU1, (-.17, 0, 0), "SINE"); k.key(whole, "location", PU1 + .25, (0, 0, 0)); flash(fill2, A("tons") - .02, A("dirt", end=True)); k.sound("rock", A("dragging"), 1); k.sound("dirt", A("tons"), 2); k.sound("thud", PU1 + .2)
    rp = k.cyl(.022, 1, (0, 0, 0), rope, 0, 12); rp.rotation_euler[1] = math.pi / 2; vis([rp], [(A("Now", 2) - .1, PU1 + .02)]); hook = k.tube([(.12 * math.cos(a / 14 * math.tau), 0, .12 * math.sin(a / 14 * math.tau)) for a in range(15)], .025, steel); hook.location = (-.02, .5, 1.2); hook.parent = whole; vis([hook], [(A("Now", 2) - .1, D3)])
    x.bake(rp, "location", lambda t: (-1.42 - .02 * math.sin(t * 9), .5, 1.17), t0=A("Now", 2) - .15, t1=PU1 + .1); rp.scale.z = 2.75
    # sixty percent
    rv = x.rule(2.4, (-.2, -.28, 0), "z", .15, .3); rh = x.rule(1.44, (bat(1.0) + .02, -.74, 1.1), "x", .14, .24); b100, b60 = x.sign("100%", .95, .42, (-.85, -.3, 1.45), 0, .27, 0), x.sign("60%", .8, .42, (1.0, -.76, 1.24), 0, .29, 0)
    for o, t in ((rh, A("sixty") - .1), (b60, A("sixty")), (rv, A("wall", 5) - .1), (b100, A("wall", 5))): vis([o], [(t - .3, D3)]); x.fall(o, t, 3.5); k.sound("wood", t)
    hl = grid_(Z[2], -.7, -.62); vis([hl], [(A("each", 2) - .05, D3)])

    # ------------------------------------------------------------ lawn is dug up
    rlm = k.cyl(.36, 6.6, (0, 0, 0), under, .02, 40); k.scatter(rlm, bc, 170, (.7, 1.2), 9, tilt=.3); rs = [k.cyl(r_, .02, (0, 0, s_ * 3.31), looser if i % 2 else under, 0, 40) for i, r_ in enumerate((.35, .28, .21, .14)) for s_ in (-1, 1)]; ra = k.group([rlm, *rs], (0, 0, 0), "lawnroll")
    for i, o in enumerate(rs): o.location.z += (i // 2) * .004 * (1 if o.location.z > 0 else -1)
    vis([ra], [(DIG0, HERO)]); ra.rotation_euler = (math.pi / 2, 0, 0); k.key(ra, "location", DIG0, (top2 - .1, 0, 2.62), "SINE"); k.key(ra, "location", DIG1, (1.35, 0, 2.78)); k.key(ra, "rotation_euler", DIG0, (math.pi / 2, 0, 0), "SINE"); k.key(ra, "rotation_euler", DIG1, (math.pi / 2, -9, 0)); k.key(ra, "scale", DIG0, (.4, .4, 1), "SINE"); k.key(ra, "scale", DIG1, (1, 1, 1)); k.sound("dirt", DIG0, 2); k.sound("whoosh", DIG0)
    for i, (a, b_, r_) in enumerate(((2.6, -2.6, .62), (3.9, .8, .75), (3.2, 3.2, .6))): m = k.mound((a, b_, 2.4), r_, r_ * .6, i, looser); k.pop(m, DIG0 + .25 + i * .15, sound=None); vis([m], [(DIG0 + .25 + i * .15, HERO)]); k.sound("dirt", DIG0 + .25 + i * .15)
    sp_ = k.model("rusted_spade_01", (2.55, -1.6, 2.4), 30, 1.25); vis([sp_], [(DIG0 + .1, HERO)]); x.fall(sp_, DIG0 + .4, 3)

    # ------------------------------------------------------------ patio, house, fence, garden things
    def paving(p, q):
        it = []; r = random.Random(int(p * 10) + 99); y = p
        while y < q - .05:
            a = -9.0 + r.choice((0, .3))
            while a < -.4: w = r.choice((.6, .6, .9)); w = min(w, -.36 - a); (it.append(((a + w / 2, y + .3, .0), (w - .014, .586, .05 + r.uniform(0, .006)))) if w > .12 else None); a += w
            y += .6
        return [boxes("paving", it, pave, .006)]
    dual(paving, 0); dual(lambda p, q: [k.box((.32, q - p, .06), (-.2, (p + q) / 2, 0), gravb, 0)], 0)
    def terrain(a, b): return 0 if a < 0 else H0(a)
    fx = [-120, -90, -70, -55, -42, -32, -24, -18, -13, -9, -6, -3, 0, .3, .6, 1, 1.5, 2, 2.6, 3.2, 4, 5, 6, 7, 8, 10, 13, 17, 22, 30, 40, 55, 75, 100, 140]
    backg = x.grid("lawnback", fx, [YB, 7.5, 9, 11, 14, 18, 23, 30, 40, 52, 70, 100, 150, 220], lambda a, b: terrain(a, b) * (1 if b < 30 else max(0, 1 - (b - 30) / 14)) - .002, grassm); frontg = x.grid("lawnfront", fx, [-150, -90, -60, -40, -28, -20, -15, -11, -8.5, YF], lambda a, b: terrain(a, b) - .002, grassm); vis([frontg], FRONT)
    L_, R_ = x.grid("lawnleft", [-120, -60, -30, -18, -12, -9], [YF, 0, YB], lambda a, b: -.002, grassm), x.grid("lawnright", [12.9, 17, 22, 30, 40, 55, 75, 100, 140], [YF, 0, YB], lambda a, b: terrain(a, b) - .002, grassm)
    for a, b, c, d, dn, sp in ((-8.9, -.3, YB, 9.2, 200, None), (.4, 12, YB, 9.2, 160, None), (.4, 12, -11, YF, 160, FRONT), (-9, -.3, -11.5, YF, 200, FRONT)): o = turf("near", a, b, lambda q: terrain(q, 0), c, d, wc if a > 0 else bc, dn, 7, .4); (vis([o], sp) if sp else None)
    def house():
        o = [k.box((13, 8, 3.1), (0, 0, 1.55), white, .02), k.box((13.3, 8.3, .3), (0, 0, .1), conc, .02)]; roof = k.tex("grey_roof_tiles", 2.2, tint=(1.15, 1.15, 1.2)); v = [(-7.1, -4.9, 2.95), (7.1, -4.9, 2.95), (7.1, 0, 5.9), (-7.1, 0, 5.9), (7.1, 4.9, 2.95), (-7.1, 4.9, 2.95), (-7.1, -4.9, 3.1), (7.1, -4.9, 3.1), (7.1, 0, 6.08), (-7.1, 0, 6.08), (7.1, 4.9, 3.1), (-7.1, 4.9, 3.1)]
        o.append(k.add("roof", v, [(6, 7, 8, 9), (8, 10, 11, 9), (0, 1, 7, 6), (1, 2, 8, 7), (2, 4, 10, 8), (3, 0, 6, 9), (5, 3, 9, 11), (1, 0, 3, 2), (2, 3, 5, 4)], roof)); o.append(k.add("gable", [(-6.5, -4, 3.1), (-6.5, 4, 3.1), (-6.5, 0, 5.6), (6.5, -4, 3.1), (6.5, 4, 3.1), (6.5, 0, 5.6)], [(0, 2, 1), (3, 4, 5)], white)); o.append(boxes("siding", [((0, -4.012, .4 + i * .2), (13, .02, .012)) for i in range(14)] + [((6.512, 0, .4 + i * .2), (.02, 8, .012)) for i in range(14)], k.mat("seam", "#C9C7C0", .7)))
        for a, w, h, z in ((-4.4, 1.5, 1.4, 1.75), (-1.6, 1.5, 1.4, 1.75), (4.7, 1.3, 1.4, 1.75), (1.7, 2.3, 2.3, 1.38)):
            o += [k.box((w + .22, .1, h + .22), (a, -4.03, z), white, .015), k.box((w, .1, h), (a, -4.06, z), glass, .01), boxes("bars", [((a, -4.12, z), (.05, .03, h)), ((a, -4.12, z + (h * .18 if h < 2 else .35)), (w, .03, .05))], dark if h > 2 else white)]
        for b in (-1.8, 1.6): o += [k.box((.1, 1.6, 1.5), (6.53, b, 1.7), white, .015), k.box((.1, 1.4, 1.3), (6.56, b, 1.7), glass, .01)]
        o += [k.box((.9, .9, 1.7), (-3.2, 1.2, 6.0), k.mat("brick", "#A65238", .85, 0, 0, 0, 0, .3, 24), .02), k.box((1.05, 1.05, .14), (-3.2, 1.2, 6.9), conc, .02), k.box((13.6, .14, .16), (0, -4.95, 2.98), white, .03)]
        for a in (-6.3, -2.9, .1, 3.3, 6.3): o.append(k.box((.16, .16, 2.9), (a, -4.75, 1.5), white, .02))
        return k.group(o, (-5.2, 18.6, 0), "house")
    house(); far_ = [(-26, 33, 8), (-30, 52, -4), (22, 40, 12), (-44, 26, 30)]
    hs2 = bpy.data.collections.new("h2"); k.lib.children.link(hs2)
    for i, (a, b, r_) in enumerate(far_):
        w = k.mat(f"hw{i}", ("#E9DFCB", "#C9D3D6", "#E3C9B0", "#DAD8CF")[i], .7); g_ = k.group([k.box((11, 8, 5.4), (0, 0, 2.7), w, .02), k.add("rf", [(-6, -4.8, 5.3), (6, -4.8, 5.3), (6, 0, 8.4), (-6, 0, 8.4), (6, 4.8, 5.3), (-6, 4.8, 5.3)], [(0, 1, 2, 3), (2, 4, 5, 3), (0, 3, 5), (1, 4, 2)], k.tex("grey_roof_tiles", 2.2, tint=((1.5, .8, .6), (1, 1, 1.1), (1.4, .75, .55), (.9, .9, 1))[i])), boxes("w", [((a_, -4.02, z), (1.2, .08, 1.3)) for a_ in (-3.6, -1.2, 1.2, 3.6) for z in (1.7, 4.1)], glass)], (a, b, terrain(a, b) if b < 30 else 0), "nb"); g_.rotation_euler[2] = RAD(r_)
    def fences(p0, p1, spans=None):
        p0, p1 = Vector(p0), Vector(p1); L = (p1 - p0).length; n_ = int(L / .15); d = (p1 - p0).normalized(); a = math.atan2(d.y, d.x); it = []
        for i in range(n_): c = p0 + d * (i + .5) * .15; o_ = terrain(c.x, c.y); it.append((c, o_))
        v, f = [], []
        for c, z in it:
            h = 1.75 + R.uniform(-.015, .015); w = .07; i = len(v); nn = Vector((-d.y, d.x)) * .012
            for zz in (z + .04, z + h): v += [(c.x - d.x * w - nn.x, c.y - d.y * w - nn.y, zz), (c.x + d.x * w - nn.x, c.y + d.y * w - nn.y, zz), (c.x + d.x * w + nn.x, c.y + d.y * w + nn.y, zz), (c.x - d.x * w + nn.x, c.y - d.y * w + nn.y, zz)]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
        o = [k.add("fence", v, f, fence)]; ps = [p0 + d * j for j in range(0, int(L) + 1, 2)]; o.append(boxes("posts", [((c.x, c.y, terrain(c.x, c.y) + .95), (.1, .1, 1.95)) for c in ps], fence, .01)); o.append(beams("rails", [((a_.x, a_.y, terrain(a_.x, 0) + z), (b_.x, b_.y, terrain(b_.x, 0) + z), .05, .09) for a_, b_ in zip(ps, ps[1:]) for z in (.4, 1.4)], fence))
        if spans: vis(o, spans)
    fences((2.4, 9.4), (13, 9.4)); fences((13, 9.4), (13, 0)); fences((13, 0), (13, -14), FRONT); fences((-11.5, 13), (-11.5, -14))
    gn = k.model("garden_gnome", (0, 0, 0), 0, 1.6); GN = k.group([gn], (0, 0, 0), "gnome"); gx = lambda t, p, r, i="CONSTANT": (k.key(GN, "location", t, p, i), k.key(GN, "rotation_euler", t, tuple(RAD(q) for q in r), i))
    t = A("lawn"); gx(0, (1.0, -1.7, 9), (0, 0, -25)); gx(t - .3, (1.0, -1.7, 5.2), (0, 0, -25), "QUAD"); gx(t, (1.0, -1.7, 1.21), (0, 0, -25)); vis([GN], [(t - .3, 1e9)]); k.sound("thud", t); k.dust(t, (1, -1.7, 1.25), .5)
    gx(SL + .1, (1.0, -1.7, 1.21), (0, 0, -25), "QUAD"); gx(A("onto"), (-.7, -1.9, .75), (0, -70, -25), "QUAD"); gx(A("patio"), (-1.75, -2.1, .16), (0, -96, -10)); gx(C1, (1.75, 1.6, 1.21), (0, 0, -20)); vis([GN], [(A("lawn") - .3, C1), (wr1 + .1, 1e9)])
    gx(D1, (1.0, -1.5, 1.21), (0, 0, -25)); gx(C2, (1.8, 1.5, 1.21), (0, 0, -20)); gx(D2, (1.5, -1.6, 1.21), (0, 0, -25)); gx(TL0 + .1, (1.5, -1.6, 1.21), (0, 0, -25), "SINE"); gx(TL1, (1.5, -1.6, 2.41), (0, 0, -25)); gx(BU, (1.5, -1.6, 2.41), (0, 0, -25), "QUAD"); gx(BU + .5, (-1.4, -2.2, .9), (30, -100, -25), "QUAD"); gx(BU + .8, (-2.4, -2.4, .16), (10, -96, -50)); gx(C3, (2.6, 1.6, 9), (0, 0, -20)); gx(LW + .1, (2.6, 1.6, 5), (0, 0, -20), "QUAD"); gx(LW + .4, (2.6, 1.6, 2.41), (0, 0, -20)); gx(D3, (1.75, -2.9, 2.41), (0, 0, -25)); gx(DIG1 - .15, (1.75, -2.9, 2.41), (0, 0, -25), "QUAD"); gx(DIG1 + .2, (1.15, -3.0, 2.52), (0, -92, -25)); gx(HERO, (1.2, -1.5, 2.41), (0, 0, -30))
    for n_, a, b, r_, s_, sp in (("WoodenTable_01", -6.2, 4.2, 10, 1, None), ("painted_wooden_chair_01", -5.1, 4.0, 80, 1, None), ("painted_wooden_chair_01", -7.3, 4.3, -95, 1, None), ("potted_plant_02", -8.2, 6.6, 0, 1.5, None), ("potted_plant_02", -3.4, 8.7, 60, 1.4, None), ("planter_box_01", -6.6, 10.2, 0, 1.4, None), ("planter_pot_clay", -4.2, 9.6, 0, 1.6, None), ("potted_plant_02", -7.2, -4.6, 60, 1.4, FRONT), ("planter_pot_clay", -7.9, -3.9, 0, 1.7, FRONT)): o = k.model(n_, (a, b, .03), r_, s_); (vis([o], sp) if sp else None)
    fr = []
    for i in range(46):
        a, b = R.uniform(-11, 12.4), R.choice((R.uniform(8.6, 9.1), R.uniform(10, 12.4)))
        if a < 2 and b > 9.5 and -9 < a: continue
        k.model(("shrub_02", "shrub_04", "anthurium_botany_01")[i % 3], (a, b, terrain(a, b)), R.uniform(0, 360), R.uniform(.7, 1.2))
    for b in (-7.6, -8.8, -10.2, 7.4): o = k.model(("shrub_02", "shrub_04")[int(b) % 2], (3.4 + abs(b) * .2, b, terrain(4, 0)), 40 * b, 1.0); (fr.append(o) if b < 0 else None)
    trees = [x.tree(1, 8, 2.9, 2600), x.tree(2, 10, 3.2, 3000), x.tree(3, 6.5, 2.4, 2200), x.tree(4, 5, 2.0, 1700)]
    for a, b, i in ((8.5, 12.5, 0), (11.8, 15, 1), (16.5, 9, 1), (17, 1, 0), (4.6, 13.5, 3), (15.5, -7, 2), (19, 17, 2), (-15, 9, 0), (-16, 1, 1), (-15.5, -8, 2), (-17, 20, 1), (24, 6, 1), (26, 20, 0)): e = x.inst(trees[i], (a, b, terrain(a, b)), R.uniform(0, 360), R.uniform(.85, 1.15)); (fr.append(e) if b < 0 else None)
    for _ in range(120):
        a, b = R.uniform(-110, 130), R.uniform(24, 160)
        if b < 95 and -34 < a < 62: continue
        x.inst(trees[R.randrange(4)], (a, b, 0 if b > 44 else terrain(a, b)), R.uniform(0, 360), R.uniform(.8, 1.4))
    vis(fr, FRONT); x.hills(330, 60, "#7F9C7E", 1, base=26, step=16, rough=.005); x.hills(520, 110, "#93ABA6", 2, base=40, step=20, rough=.004)
    # flowers and seat for the finished garden
    pet = [k.mat(f"pet{i}", c, .5) for i, c in enumerate(("#E8447A", "#F6D13B", "#F4F1EA", "#9B5BD0"))]; fcs = []
    for m in pet: fcs.append(x.coll("flower", [k.cyl(.005, .2, (0, 0, .1), x.leafmats()[1], 0, 6), k.ball(.018, (0, 0, .205), pet[1] if m is not pet[1] else k.mat("fc", "#8A4B14", .6))] + [k.ball(1, (.032 * math.cos(q / 6 * math.tau), .032 * math.sin(q / 6 * math.tau), .2), m, (.024, .018, .008)) for q in range(6)]))
    done = []
    for i in range(150): b = R.uniform(-5.9, 5.9); done.append(x.inst(fcs[i % 4], (R.uniform(.92, 1.25), b, 2.4), R.uniform(0, 360), R.uniform(.8, 1.6)))
    for i in range(90): done.append(x.inst(fcs[(i // 9) % 4], (R.uniform(-.62, -.42), -6 + (i // 9) * 1.33 + R.uniform(-.3, .3), .02), R.uniform(0, 360), R.uniform(.7, 1.2)))
    ch = [k.model("painted_wooden_chair_01", (2.9, -1.0, 2.41), -60, 1.0), k.model("potted_plant_02", (3.7, -.4, 2.41), 0, 1.2), k.model("shrub_04", (4.6, 2.6, 2.4), 0, .9), k.model("shrub_02", (4.4, -3.2, 2.4), 30, .9)]; done += ch; vis(done, [(HERO, 1e9)])
    for i, o in enumerate(ch): x.fall(o, HERO + .25 + i * .12, 4)
    k.sound("impact", HERO + .1, 0); k.sound("pop", HERO + .35); t = A("reinforced"); flash(blockm, t, A("earth", end=True)); k.sound("impact", t, 0)

    # ------------------------------------------------------------ the highway bridge at the end of the garden
    BY, BZ = 62.0, 9.0; pan, itm = conc.copy(), []; x.island(pan, .82, 1.12); r = random.Random(4)
    for j in range(6):
        for i in range(44):
            for w_ in (0, 1):
                if w_ == 0: itm.append(((6.75 + i * 1.5 + (.75 if j % 2 else 0), BY, .75 + j * 1.5), (1.46, .3, 1.46)))
                elif i < 9: itm.append(((6.0, BY + .75 + i * 1.5, .75 + j * 1.5), (.3, 1.46, 1.46)))
    itm += [((6.46, BY, .75 + j * 1.5), (.56, .3, 1.46)) for j in (1, 3, 5)]; boxes("panels", itm, pan, .05); k.box((70, 13.2, BZ - .1), (41.2, BY + 6.9, BZ / 2 - .05), fillm, 0); flash(pan, A("holds"), A("holds") + .5); flash(pan, A("bridges"), A("bridges", end=True))
    deck = [((-30, BY + 6.8, BZ + .45), (214, 14.4, .5)), ((-30, BY - .3, BZ + 1.1), (214, .3, .9)), ((-30, BY + 13.9, BZ + 1.1), (214, .3, .9))]; boxes("deck", deck, conc, .03); boxes("girders", [((-30.5, BY + 1.4 + i * 2.7, BZ - .4), (72, .5, 1.3)) for i in range(5)], k.mat("girder", "#3F6F8C", .45, .3), .03); boxes("deckroad", [((-30, BY + 6.8, BZ + .72), (214, 12.6, .05))], k.tex("asphalt_02", 4, tint=(1.4, 1.4, 1.42)))
    for a in (-16, -40, -64): boxes("pier", [((a, BY + 2 + i * 4.8, 4.0), (1.3, 1.3, 8)) for i in range(3)] + [((a, BY + 6.8, 8.1), (1.7, 13.4, 1.0))], conc, .08)
    k.add("under", [(-13, 30, .02), (3, 30, .02), (3, 200, .02), (-13, 200, .02)], [(0, 1, 2, 3)], k.tex("asphalt_02", 4, tint=(1.35, 1.35, 1.38))); boxes("um", [((-5, 32 + i * 5, .03), (.16, 2.4, .01)) for i in range(30)], white); boxes("lamps", [((a, BY + 14.2, BZ + 4.5), (.14, .14, 8)) for a in range(-100, 80, 22)] + [((a, BY + 13.2, BZ + 8.4), (.12, 2.2, .1)) for a in range(-100, 80, 22)], steel)
    def lorry(m, L=9):
        o = [k.box((L, 2.5, 2.8), (-1, 0, 2.3), m, .06), boxes("lr", [((-1 - L / 2 + .3 + i * .6, s_ * 1.27, 2.3), (.08, .05, 2.6)) for i in range(int(L / .6)) for s_ in (-1, 1)], m), x.side("cab", [(L / 2 - .9, .7), (L / 2 + 1.2, .7), (L / 2 + 1.25, 1.7), (L / 2 + .9, 2.9), (L / 2 - .9, 3.0)], -1.2, 1.2, red if m is white else white, .07), k.box((.06, 2.0, .9), (L / 2 + 1.09, 0, 2.3), glass, .02), k.box((L + 1.6, 1.0, .25), (0, 0, .75), dark, .02)]
        for a in (L / 2 + .3, -L / 2 + .6, -L / 2 + 1.9): 
            for s_ in (-1, 1): q = k.cyl(.52, .35, (a, s_ * 1.05, .52), dark, .05, 32); q.rotation_euler[0] = math.pi / 2; h_ = k.cyl(.28, .37, (a, s_ * 1.05, .52), steel, .02, 24); h_.rotation_euler[0] = math.pi / 2; o += [q, h_]
        return x.coll("lorry", o)
    cars = [lorry(white), lorry(yellow, 7), lorry(k.mat("blue", "#2B66A8", .35, 0, 0, .4), 10)]
    for i, (c, x0, lane, v_) in enumerate(((0, -70, 3.4, 15), (1, -40, 3.4, 15), (2, -8, 3.4, 15), (0, 60, 10, -14), (1, 92, 10, -14), (2, 30, 10, -14), (1, -100, 3.4, 15))): e = x.inst(cars[c], (x0, BY + lane, BZ + .75), 0 if v_ > 0 else 180); k.key(e, "location", 0, (x0 - v_ * BR * .25, BY + lane, BZ + .75), "LINEAR"); k.key(e, "location", BR - .5, (x0, BY + lane, BZ + .75), "LINEAR"); k.key(e, "location", END + 1, (x0 + v_ * (END + 1.5 - BR), BY + lane, BZ + .75), "LINEAR")
    k.sound("engine", BR + .4, 0); k.sound("engine", A("highway") + .2, -2); k.sound("impact", A("holds"), -2)

    # ------------------------------------------------------------ builder
    J = k.builder((-1.35, -3.6, .03), -60, 1.0); stand = lambda t, loc, rot, **p: x.stand(J, t, loc, rot, **p); pose = lambda t, d=.25, **p: k.pose(J, t, d, **p)
    stand(0, (-1.5, -3.4, .03), -100, armR=(-60, -10), armL=(-60, 10), body=(12, 0)); pose(A("blocks"), .25, armR=(0, -10), armL=(0, 10), body=(0, 0)); pose(A("have"), .25, **x.CHEER, head=(-8, 0)); k.key(J["root"], "rotation_euler", A("technically"), (0, 0, RAD(-100)), "SINE"); k.key(J["root"], "rotation_euler", A("have"), (0, 0, RAD(-35)), "CONSTANT")
    t = A("But") + .02; stand(t, (-2.7, 1.6, .03), 55, armR=(0, -10)); pose(A("slides") - .1, .2, **x.HEAD, head=(-6, 0)); k.key(J["root"], "location", A("slides"), (-2.7, 1.6, .03), "QUAD", "EASE_OUT"); k.key(J["root"], "location", A("slides") + .3, (-3.3, 1.9, .5), "QUAD", "EASE_IN"); k.key(J["root"], "location", A("slides") + .55, (-3.9, 2.1, .03), "CONSTANT")
    stand(C1, (-1.35, 2.6, .03), 60, body=(20, 0), armR=(-55, -6), armL=(-55, 6)); spd = k.model("rusted_spade_01", (0, 0, 0), 0, 1); vis([spd], [(C1, A("bury") - .1)]); spd.location = (-.85, 2.45, .02); spd.rotation_euler = (0, RAD(12), RAD(80))
    for i in range(4): pose(C1 + .2 + i * .28, .26, body=(26 if i % 2 else 6, -8 if i % 2 else 8))
    pose(A("row", 2), .25, armR=(0, -9), armL=(0, 9), body=(0, 0)); t = A("But", 2) - .05; stand(t, (-2.6, 2.4, .03), 40); pose(A("rains") + .1, .3, armR=(-150, -10), elbowR=-80, body=(10, 0)); t = A("All") - .1; stand(t, (-.92, 1.7, .03), 90, armR=(-86, -8), armL=(-86, 8), body=(16, 0), legR=-20, legL=16)
    for i in range(6): k.key(J["root"], "location", A("shoves") + i * .2, (-.92 - .03 * i, 1.7, .03), "SINE")
    stand(A("That's") + .05, (0, -60, -20), 0); stand(D1, (-.98, -2.2, .03), 90, armR=(-86, -8), armL=(-86, 8), body=(18, 0), legR=-24, legL=18); k.key(J["root"], "location", A("tips"), (-.98, -2.2, .03), "SINE"); k.key(J["root"], "location", A("forward") + .35, (-1.32, -2.2, .03), "CONSTANT"); pose(A("tips"), .5, body=(6, 0), head=(-14, 0))
    stand(C2, (-1.05, 1.5, .03), 90, armR=(-80, -6), armL=(-80, 6), body=(8, 0))
    for t in ST: k.pose(J, t - .2, .1, body=(0, 0)); k.pose(J, t - .06, .1, body=(20, 0))
    pose(A("leans"), .3, armR=(0, -9), armL=(-120, 40), body=(0, 0), head=(0, -30)); stand(D2, (-2.5, -4.6, .03), -115); pose(A("bigger") - .1, .25, armR=(-120, -50), armL=(-120, 50), head=(-10, 0)); pose(A("taller"), .2, **x.CHEER, head=(-16, 0)); pose(BU, .15, **x.HEAD, head=(-6, 0)); k.key(J["root"], "location", BU + .05, (-2.5, -4.6, .03), "QUAD", "EASE_OUT"); k.key(J["root"], "location", BU + .4, (-4.0, -5.6, .03), "CONSTANT")
    stand(C3, (-1.5, 1.6, .03), 55); pose(A("make"), .25, armR=(-150, -12)); pose(A("Every", 2), .25, armR=(-70, -10), armL=(-70, 10)); t = A("Now", 2) - .1; stand(t, (-3.05, .5, .03), 90, armR=(-84, 10), armL=(-84, -10), body=(-10, 0), legR=-14, legL=14)
    for i in range(5): u = A("can't") + i * .5; k.pose(J, u, .25, body=(-26, 0), head=(-8, 0)); k.pose(J, u + .25, .24, body=(-16, 0))
    k.pose(J, PU1, .15, body=(-60, 0), armR=(-120, -30), armL=(-120, 30), legR=-60, legL=-60); k.key(J["root"], "location", PU1, (-3.05, .5, .03), "QUAD", "EASE_IN"); k.key(J["root"], "location", PU1 + .25, (-3.5, .5, -.42), "CONSTANT"); k.sound("thud", PU1 + .25, 1)
    t = A("Only") + .02; stand(t, (-1.7, 1.9, .03), 40); pose(A("sixty") - .1, .25, armR=(-130, -20), head=(-8, 0)); stand(D3, (3.5, .2, 2.41), -60, body=(16, 0), armR=(-60, -8), armL=(-60, 8)); pose(DIG1, .25, body=(8, 0), armR=(0, -14), armL=(0, 14), head=(24, 0))
    stand(HERO, (1.75, -2.6, 2.41), -28); pose(HERO + .15, .3, **x.CHEER, head=(-6, 0)); x.wave(J, HERO + .6, 7)

    # ------------------------------------------------------------ camera
    w, g = "whip", "glide"
    k.shots([
        (0, (-4.7, -8.3, 1.9), (-.05, -.6, .62), 34),
        (A("have") - .1, (-4.2, -9.0, 4.4), (.9, -.4, .75), 34, w),
        (A("But") - .06, (-5.4, -5.6, 1.15), (-.4, -.2, .62), 32, w),
        (C1, (-1.0, -6.4, 1.35), (.15, 0, .12), 35, "cut"),
        (A("But", 2) - .06, (-1.4, -8.2, 1.7), (.5, 0, .55), 35, w),
        (A("All") - .1, (-1.5, -5.6, 1.15), (.05, 0, .62), 34, w),
        (A("That's") - .05, (-1.9, -7.0, 1.4), (-.35, 0, .75), 35, w),
        (A("So", 2) - .08, (-.5, -4.3, 1.55), (.5, 0, .56), 36, w),
        (A("and", 4) - .06, (-.95, -3.4, .95), (.42, -.25, .1), 38, w),
        (A("But", 3) - .06, (-.1, -2.9, 1.05), (.47, 0, .4), 38, w),
        (A("until") - .05, (-.75, -3.3, .8), (.42, -.3, .12), 38, w),
        (A("So", 3) - .06, (.1, -3.7, 1.35), (.62, 0, .48), 37, w),
        (A("Water", 2) - .1, (.55, -2.7, .95), (.64, 0, .46), 40, w),
        (D1, (-3.9, -6.6, 1.45), (-.3, -.9, 1.0), 35, "cut"),
        (C2, (-1.9, -5.9, 1.25), (.05, 0, .62), 35, "cut"),
        (D2, (-6.6, -10.2, 4.3), (.7, -.4, 1.15), 33, "cut"),
        (C3, (-1.7, -9.6, 2.6), (.95, 0, 1.15), 34, "cut"),
        (A("Every", 2) - .1, (-.9, -7.2, 2.5), (.95, 0, 1.1), 34, w),
        (A("Now", 2) - .1, (-2.2, -10.2, 2.1), (-.3, 0, 1.15), 34, w),
        (A("Only") - .08, (-.7, -8.0, 2.0), (.45, 0, 1.2), 34, w),
        (D3, (-3.9, -9.6, 5.6), (1.7, -.4, 2.0), 33, "cut"),
        (HERO, (-6.2, -9.6, 2.5), (.3, -.6, 1.35), 32, "cut"),
        (BR, (-9.5, 30.5, 3.1), (8.0, 62, 7.4), 30, "cut"),
        (END, (-8.6, 33.0, 3.3), (8.0, 62, 7.4), 30, g)])
