"""Backyard pool: why an empty pool pops out of the ground. One Florida yard, cut open along y = 0 through the middle of the pool.
The front half (y < 0) is there at the start and at the end. Shallow end left, deep end right, valve at x = VX. Ground is z = 0.
P1 = fiberglass pool, P2 = gunite pool. lift1/lift2 = how far each has popped up, wl2 = water in pool 2, gw = groundwater level."""
import bpy, bmesh, functools, math, os, random
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
LITE = os.environ.get("LITE") == "1"
L, W, CR, VX, PX, PR, HO = 4.5, 2.2, .9, 3.0, 6.6, .6, .27      # half length, half width, corner radius, valve, pit centre and radius, offset of the dug hole
def sm(a, b, v): u = max(0.0, min(1.0, (v - a) / (b - a))); return u * u * (3 - 2 * u)
def D(x): return 1.0 + 1.3 * sm(-1.0, 1.9, x)
def dist(x, y):
    """Distance outside the pool edge (minus = inside)."""
    a, b = abs(x) - (L - CR), abs(y) - (W - CR); return math.hypot(max(a, 0), max(b, 0)) + min(max(a, b), 0) - CR
def outline(o):
    """Pool edge, moved outward by o. Same number of points for every o, counter-clockwise from (L, 0)."""
    r = CR + o; ex, ey = L - CR, W - CR; P = [(L + o, ey * i / 4) for i in range(4)]
    P += [(ex + r * math.cos(a), ey + r * math.sin(a)) for a in [i / 8 * math.pi / 2 for i in range(9)]]; P += [(ex - 2 * ex * i / 28, W + o) for i in range(1, 28)]
    P += [(-ex + r * math.cos(a), ey + r * math.sin(a)) for a in [math.pi / 2 + i / 8 * math.pi / 2 for i in range(9)]]; P += [(-L - o, ey * (1 - i / 4)) for i in range(1, 4)]
    return P + [(-L - o, 0)] + [(a, -b) for a, b in P[:0:-1]]
NO = len(outline(0)); LEFT = NO // 2
def rings(o, top=0.0, nw=4, nf=7):
    """Bowl surface at offset o from the inner face: wall, cove, floor."""
    R_ = [[(a, b, top - (D(a) + o - .35 + top) * k / nw) for a, b in outline(o)] for k in range(nw + 1)]
    for i in range(1, 7): q = i / 6 * math.pi / 2; R_.append([(a, b, -(D(a) + o - .35) - .35 * math.sin(q)) for a, b in outline(o - .35 * (1 - math.cos(q)))])
    base = outline(o - .35)
    for i in range(1, nf + 1): u = i / nf; R_.append([(a + (max(-(L - W), min(L - W, a)) - a) * u, b * (1 - u), -(D(a + (max(-(L - W), min(L - W, a)) - a) * u) + o)) for a, b in base])
    return R_
def profile(o, top=0.0):
    """The same bowl where the cut plane slices it: (x, z) from left to right."""
    R_ = rings(o, top); lo = [(r[LEFT][0], r[LEFT][2]) for r in R_]; hi = [(r[0][0], r[0][2]) for r in R_]; xa, xb = lo[-1][0], hi[-1][0]
    return lo + [(xa + (xb - xa) * i / 14, -(D(xa + (xb - xa) * i / 14) + o)) for i in range(1, 14)] + hi[::-1]

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(23); V = Vector; vis, flash, boxes, beams, inst, bake = x.vis, x.flash, x.boxes, x.beams, x.inst, x.bake; END, tr = x.END, x.track
    k.grade = ("AgX - Medium High Contrast", .30)
    # ================================================================ the clock: everything that moves reads these
    SHOVE, DOWN, GOOD, DIRT = A("shove"), A("down"), A("Good"), A("dirt"); CUT0, CUT1 = DIRT - .3, A("Congrats") - .25    # front half of the yard is gone between these
    UPS, POUR, POWER, TOAST, TRICK = A("shoves"), A("night"), A("power"), A("toast"), A("trick"); PULL = A("Putting") + .5
    l1 = tr((-.6, 0), (.35, 1.15), (.85, .86), (1.15, .97), (SHOVE, .95), (DOWN, .22), (GOOD - .05, .2), (GOOD + .2, 1.3), (GOOD + .45, .95), (GOOD + .65, 1.05), (GOOD + .9, .95), (PULL, .95), (PULL + .7, 1.4), (16.15, 10))
    l2 = tr((UPS - .12, 0), (UPS + .3, 1.2), (UPS + .55, .88), (UPS + .8, .97), (36.5, .97), (37.4, .66), (37.62, .22), (37.9, .27), (A("pins") + .1, .1), (A("down", 3), 0), (TOAST - .62, 0), (TOAST - .18, 1.35), (TOAST + .08, .95), (TOAST + .3, 1.06), (TRICK - .3, 1.03), (TRICK + .1, 0))
    kick = lambda t, t0, a: a * math.sin((t - t0) * 11) * math.exp(-(t - t0) * 2.4) if t > t0 else 0
    r1 = lambda t: RAD((-2.6 * sm(-.4, .3, t) - 2.6 * sm(-.4, .1, t) * (1 - sm(.6, 1.6, t))) * (1 - sm(PULL, PULL + .5, t)) + kick(t, .2, 1.8) + kick(t, GOOD, 3) + 2.0 * math.sin(t * 3.0) * sm(10.4, 11.4, t) * (1 - sm(PULL, PULL + .6, t)))
    r2 = lambda t: RAD((-2.4 * min(1, l2(t)) + kick(t, UPS, 2.2) + kick(t, TOAST - .5, 2.6)) * min(1, l2(t) * 2))
    GONE = -2.6; wl2 = tr((24.1, GONE), (24.9, -.3), (25.9, -.3), (27.2, GONE), (30.1, GONE), (30.7, -1.75), (33.0, -1.75), (33.6, GONE), (A("fill"), GONE), (39.1, -.2), (A("drain", 2) - .1, -.2), (42.0, GONE), (57.95, GONE), (59.1, -1.25), (59.6, -1.25), (60.75, -.2), (63.95, -.2), (64.9, GONE), (66.6, GONE), (67.5, -.2), (A("empty", 2) - .5, -.2), (A("empty", 2) + .55, GONE), (A("thing"), GONE), (A("thing") + .9, -2.1))
    gw = tr((7.6, -2.6), (8.9, -2.3), (10.2, -.32), (16.1, -.32), (16.9, -3.6), (31.8, -3.6), (33.7, -.35), (44.9, -.42), (46.5, -3.9), (POUR + .1, -3.9), (49.3, -.25), (50.9, -.3), (51.9, -3.7), (55.8, -3.7), (57.7, -.7), (59.6, -.7), (60.6, -1.7), (64.0, -1.7), (66.3, -.9), (67, -.5), (69, -.4))
    STORM = [(46.75, TRICK - .15), (66.75, CUT1 + .05)]; NIGHT = STORM[0]

    # ================================================================ sky and weather
    k.sky("kloofendal_48d_partly_cloudy_puresky", 140, 1.0, 5.0, 47, -36); n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; hs = n.new("ShaderNodeHueSaturation"); l.new(env.outputs[0], hs.inputs["Color"]); l.new(hs.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0])
    def look(t, sun, sat, col, st):
        for o, p, v in ((k.sun.data, "energy", sun), (hs.inputs["Saturation"], "default_value", sat), (tint.inputs[7], "default_value", (*col, 1)), (bg.inputs[1], "default_value", st)): k.key(o, p, t, v, "SINE")
    DAY, DARK, GREY = (5.4, 1.0, (1, 1, 1), 1.0), (.35, .45, (.30, .38, .58), .62), (.9, .3, (.66, .71, .78), .86)
    look(0, *DAY)
    for (a, b), m in zip(STORM, (DARK, GREY)): look(a - .2, *DAY); look(a + .35, *m); look(b - .25, *m); look(b + .2, *DAY)
    for t in (A("pours"), 48.32, 49.75):
        for dt, v in ((-.04, .62), (0, 2.6), (.08, .62)): k.key(bg.inputs[1], "default_value", t + dt, v, "CONSTANT")
        k.sound("thunder", t, -3)
    for (a, b), num, sd in ((NIGHT, 8000, 5), (STORM[1], 5000, 6)): x.rain(a, b, ((-13, 14), (-9, 16), (-3, 10)), num if not LITE else 1500, (3, .5, -19), .007, sd); k.sound("amb-rain", a, 0)

    # ================================================================ materials
    wood = k.tex("wood_planks", 1.5, tint=(1.9, 1.5, 1.05)); white, dark, black = k.mat("white", "#F4F3EE", .45), k.mat("darkm", "#2A2D31", .5), k.mat("blackm", "#17181A", .7); steel, chrome = k.mat("steel", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .1, 1)
    red, yel, blue, orange = k.mat("red", "#C3261C", .3, 0, 0, .7), k.mat("yelp", "#F4BC12", .3, 0, 0, .5), k.mat("bluep", "#2563B0", .3, 0, 0, .6), k.mat("orangep", "#E8641B", .35, 0, 0, .5); trim, glass = k.mat("trim", "#F7F5EF", .4), k.mat("glass", "#27404D", .05, .1, 0, .9)
    def level(m, z0=.04):
        """Soil below the groundwater level turns wet and blue, with a bright line on top."""
        q, w = m.node_tree.nodes, m.node_tree.links; b = q["Principled BSDF"]; src = b.inputs["Base Color"].links[0].from_socket; geo, sep, nz, a1, a2, mr, cp, mu, m1, m2, lv = (q.new("ShaderNode" + s) for s in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "Math", "MapRange", "Math", "Math", "Mix", "Mix", "Value"))
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.2, 4; w.new(geo.outputs["Position"], sep.inputs[0]); w.new(geo.outputs["Position"], nz.inputs["Vector"]); n2, r2_, m3 = (q.new("ShaderNode" + s) for s in ("TexNoise", "MapRange", "Math")); n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 1.1, 7; w.new(geo.outputs["Position"], n2.inputs["Vector"]); w.new(n2.outputs["Fac"], r2_.inputs["Value"]); r2_.inputs[1].default_value, r2_.inputs[2].default_value, r2_.inputs[3].default_value, r2_.inputs[4].default_value = .30, .70, .74, .95; m3.operation = "MULTIPLY"; w.new(mr.outputs[0], m3.inputs[0]); w.new(r2_.outputs[0], m3.inputs[1]); a1.operation = "MULTIPLY_ADD"; w.new(nz.outputs["Fac"], a1.inputs[0]); a1.inputs[1].default_value = .22; w.new(lv.outputs[0], a1.inputs[2])
        a2.operation = "SUBTRACT"; w.new(a1.outputs[0], a2.inputs[0]); w.new(sep.outputs["Z"], a2.inputs[1]); w.new(a2.outputs[0], mr.inputs["Value"]); mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = 0, .10, 0, .9
        cp.operation = "COMPARE"; w.new(a2.outputs[0], cp.inputs[0]); cp.inputs[1].default_value, cp.inputs[2].default_value = z0, .022; mu.operation = "MULTIPLY"; mu.inputs[1].default_value = .75; w.new(cp.outputs[0], mu.inputs[0])
        for mx, f, col in ((m1, m3.outputs[0], (.012, .10, .22, 1)), (m2, mu.outputs[0], (.42, .80, .95, 1))): mx.data_type = "RGBA"; w.new(f, mx.inputs[0]); mx.inputs[7].default_value = col
        w.new(src, m1.inputs[6]); w.new(m1.outputs[2], m2.inputs[6]); w.new(m2.outputs[2], b.inputs["Base Color"]); bake(lv.outputs[0], "default_value", lambda t: gw(t) - .11); return m
    def reveal(m, keys, edge=.5):
        """Material shows only left of a ragged front that travels along x. keys: (t, x)."""
        q, w = m.node_tree.nodes, m.node_tree.links; out = q["Material Output"]; src = out.inputs[0].links[0].from_socket; geo, sep, nz, ad, lt, tp, mx, lv = (q.new("ShaderNode" + s) for s in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "Math", "BsdfTransparent", "MixShader", "Value"))
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.4, 5; w.new(geo.outputs["Position"], sep.inputs[0]); w.new(geo.outputs["Position"], nz.inputs["Vector"]); ad.operation = "MULTIPLY_ADD"; w.new(nz.outputs["Fac"], ad.inputs[0]); ad.inputs[1].default_value = edge * 2; w.new(sep.outputs["X"], ad.inputs[2])
        lt.operation = "LESS_THAN"; w.new(ad.outputs[0], lt.inputs[0]); w.new(lv.outputs[0], lt.inputs[1]); w.new(lt.outputs[0], mx.inputs[0]); w.new(tp.outputs[0], mx.inputs[1]); w.new(src, mx.inputs[2]); w.new(mx.outputs[0], out.inputs[0])
        for t, v in keys: k.key(lv.outputs[0], "default_value", t, v, "LINEAR")
        return m
    soil = level(x.twoscale(x.soil(((-9, (.56, .50, .41)), (-3.0, (.50, .43, .33)), (-1.5, (.56, .47, .34)), (-.62, (.44, .35, .25)), (-.42, (.20, .155, .11)), (.5, (.19, .145, .10))), 2.5, 4.5, .55, -9, .5), .37))
    holem = level(k.tex("brown_mud_dry", 1.5, tint=(.98, .80, .60), bump=1.5, spec=.1, sat=.7).copy()); dirtm = k.tex("brown_mud_dry", 1.2, tint=(.92, .72, .52), bump=1.5, spec=.08, sat=.75); clodm = k.tex("brown_mud_dry", .6, tint=(.6, .45, .32), bump=1.2, spec=.08, sat=.8)
    grass = x.patchy(x.twoscale(k.tex("leafy_grass", 2.4, tint=(.52, .84, .30), bump=.8, spec=.1, sat=.85).copy(), .31), .12, .74, 1.15); grassb = x.patchy(x.twoscale(k.tex("leafy_grass", 2.4, tint=(.52, .84, .30), bump=.8, spec=.1, sat=.86).copy(), .31), .12, .74, 1.15)
    conc, pave = k.tex("brushed_concrete", 2.4, tint=(1.75, 1.7, 1.6), bump=.8, spec=.2, sat=.5), x.island(k.tex("brushed_concrete", 1.7, tint=(1.8, 1.56, 1.28), bump=.8, spec=.2, sat=.7).copy(), .84, 1.12)
    fib, fibo = k.mat("fiber", "#5DB4D6", .16, 0, 0, .7, 0, .03, 30), k.mat("fibero", "#9DAEAD", .7, 0, 0, 0, 0, .5, 18); fq, fw_ = fibo.node_tree.nodes, fibo.node_tree.links; tc, fn, fr_ = fq.new("ShaderNodeTexCoord"), fq.new("ShaderNodeTexNoise"), fq.new("ShaderNodeValToRGB"); fn.inputs["Scale"].default_value, fn.inputs["Detail"].default_value = 1.7, 9; fw_.new(tc.outputs["Object"], fn.inputs["Vector"]); fw_.new(fn.outputs["Fac"], fr_.inputs[0]); fr_.color_ramp.elements[0].position, fr_.color_ramp.elements[1].position = .47, .56; fr_.color_ramp.elements[0].color, fr_.color_ramp.elements[1].color = (*[c for c in (.40, .47, .47)], 1), (.10, .06, .035, 1); fw_.new(fr_.outputs[0], fq["Principled BSDF"].inputs["Base Color"])
    SP0, SP1 = A("spray"), A("concrete", end=True); GUN = [(0, -9), (SP0, -5.2), (SP1 + .25, 5.6), (SP1 + .3, 99)]; gun = reveal(k.tex("brushed_concrete", 1.1, tint=(1.12, 1.10, 1.06), bump=2.2, spec=.12, sat=.3).copy(), GUN)
    TW0, TW1 = A("trowel"), A("plaster", end=True); PLA = [(0, -9), (TW0, -5.2), (TW0 + 1.15, 5.6), (TW0 + 1.2, 99)]; pla = reveal(k.mat("plaster", "#CFDDDE", .42, 0, 0, .15, 0, .1, 14), PLA); plaf = reveal(k.mat("plastercap", "#FFFFFF", .5), PLA)
    tile = k.mat("tile", "#1F6FA8", .12, 0, 0, .9); tq, tw = tile.node_tree.nodes, tile.node_tree.links; bk = tq.new("ShaderNodeTexVoronoi"); bk.inputs["Scale"].default_value = 9; cr = tq.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color, cr.color_ramp.elements[1].color = (.01, .09, .24, 1), (.10, .42, .62, 1); gg = tq.new("ShaderNodeNewGeometry"); tw.new(gg.outputs["Position"], bk.inputs["Vector"]); tw.new(bk.outputs["Color"], cr.inputs[0]); tw.new(cr.outputs[0], tq["Principled BSDF"].inputs["Base Color"])
    flash(gun, A("gunite"), A("gunite", end=True) + .1); flash(fib, A("boat") + .02, A("boat", end=True))

    # ================================================================ pool bodies
    P1, P2 = x.empty("pool1"), x.empty("pool2")
    for P, li, ro in ((P1, l1, r1), (P2, l2, r2)): bake(P, "location", lambda t, li=li: (0, 0, li(t))); bake(P, "rotation_euler", lambda t, ro=ro: (0, ro(t), 0))
    def halves(name, RI, RO, mats, hole=0, closed=True):
        """Solid between two ring lists, cut at y = 0 into (back, front). mats: inner, outer and rim, cut face."""
        bm = bmesh.new(); lists = [RI[::-1], RO]; seq = RI[::-1] + RO; vs = [[bm.verts.new(p) for p in r] for r in seq]; ni = len(RI)
        for j in range(len(seq) - 1 + (0 if closed else 1)):
            a, b = vs[j], vs[(j + 1) % len(seq)]
            for i in range(NO):
                try: f = bm.faces.new((a[i], a[(i + 1) % NO], b[(i + 1) % NO], b[i])); f.material_index = 0 if j < ni - 1 else 1; f.smooth = True
                except ValueError: pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0005); bmesh.ops.dissolve_degenerate(bm, dist=.0002, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); k.s.collection.objects.link(o); [me.materials.append(m) for m in mats]
        if hole:
            c = k.cyl(hole, 1.4, (VX, 0, -2.4), None, 0, 40); md = o.modifiers.new("b", "BOOLEAN"); md.object, md.solver = c, "EXACT"; bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(c)
        out = []
        for s in (1, -1):
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=.0004, plane_co=(0, 0, 0), plane_no=(0, -s, 0), clear_outer=True)
            ed = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.edgeloop_fill(bm, edges=ed)
            for f in r["faces"]: f.material_index = 2; f.smooth = False
            m2 = bpy.data.meshes.new(name); bm.to_mesh(m2); bm.free(); [m2.materials.append(m) for m in mats if len(m2.materials) < 3]; m2.set_sharp_from_angle(angle=.6); q = bpy.data.objects.new(name, m2); k.s.collection.objects.link(q); out.append(q)
        bpy.data.objects.remove(o); return out
    flat = lambda o, z: [(a, b, z) for a, b in outline(o)]
    back1, front1, back2, front2 = [], [], [], []
    for (b, f), (bs, fs) in ((halves("fiber", rings(0), rings(.07), [fib, fibo, fib]), (back1, front1)), (halves("lip", [flat(-.03, 0), flat(-.03, .07)], [flat(.30, .07), flat(.30, 0)], [fib, fib, fib], closed=False), (back1, front1)),
                             (halves("gunite", rings(0, -.02), rings(.22, -.02), [gun, gun, gun], .26), (back2, front2)), (halves("plaster", rings(-.035, -.02), rings(.002, -.02), [pla, pla, plaf], .26), (back2, front2))): bs.append(b); fs.append(f)
    TILE = A("Now") + .15
    for nm, a, b, m in (("tile", [flat(-.05, -.02), flat(-.05, -.30)], [flat(-.03, -.30), flat(-.03, -.02)], tile), ("coping", [flat(-.09, .0), flat(-.09, .09)], [flat(.30, .09), flat(.30, .0)], k.mat("coping", "#E8E1D2", .55, 0, 0, 0, 0, .2, 25))):
        q, f = halves(nm, a, b, [m, m, m], closed=False); vis([q], [(TILE, 1e9)]); q.parent = P2; k.key(q, "location", TILE - .01, (0, 0, 3), "QUAD", "EASE_IN"); k.key(q, "location", TILE + .22, (0, 0, 0)); front2.append(f)
    k.sound("thud", TILE + .2)
    for o in back1 + front1: o.parent = P1
    for o in back2 + front2: o.parent = P2
    FR0, FR1 = CUT0 + .6, CUT1 - .02; vis(back1, [(0, 16.2)]); vis(front1, [(0, FR0)]); vis(back2, [(SP0, 1e9)]); vis(front2, [(FR1, 1e9)])
    FRONT = x.empty("frontyard"); drop = lambda t: (0, -2.5 * (max(0, t - CUT0) / .55) ** 2, -11 * (max(0, t - CUT0) / .55) ** 2) if t < 20 else (0, 0, -10 * (1 - sm(FR1, FR1 + .5, t)))
    bake(FRONT, "location", drop, cuts=(20,)); [bake(o, "location", drop, cuts=(20,)) for o in front1 + front2]
    for t in (CUT0, FR1 + .4): k.sound("dirt", t, 3); k.sound("impact", t + .05, 1); k.sound("rock", t + .1, -1)
    # pores in the cut shell, and the core that is drilled out
    pore = k.mat("pore", "#1D1B1A", .9); pv, pf_ = [], []; inner, outer = profile(0), profile(.22)
    for _ in range(620 if not LITE else 300):
        i = R.randrange(4, len(inner) - 5); u = R.random(); a0, b0 = V(inner[i]).lerp(V(inner[i + 1]), u), V(outer[i]).lerp(V(outer[i + 1]), u); c = a0.lerp(b0, R.uniform(.06, .94)); r = R.choice((.006, .009, .013, .02)); j = len(pv)
        if abs(c.x - VX) < .3: continue
        pv += [(c.x + r * math.cos(q) * R.uniform(.7, 1.2), -.004, c.y + r * math.sin(q)) for q in [z / 7 * math.tau for z in range(7)]]; pf_.append(tuple(range(j, j + 7)))
    po = k.add("pores", pv, pf_, pore); po.parent = P2; vis([po], [(SP1 + .3, CUT1)])
    TH = A("hole"); core = k.group([k.cyl(.256, .215, (0, 0, -.115), k.tex("brushed_concrete", 1.1, tint=(1.12, 1.10, 1.06), bump=2, spec=.12, sat=.3), .003, 40), k.cyl(.256, .034, (0, 0, .017), k.mat("plaw", "#CFDDDE", .4), .003, 40)], (VX, 0, -2.3), "core"); core.parent = P2; vis([core], [(TW1 + .1, 54.2)])

    # ================================================================ ground
    gm_ = k.s.collection.objects; UP = LEFT + 1
    def sheet(name, s, mat, far):
        """Top of the yard from the hole edge outward, half plane y * s >= 0."""
        rr = [outline(o)[:UP] for o in (HO, .6, 1.2, 2.2, 4)]; last = []
        for a, b in outline(4)[:UP]: q = min(48 / max(abs(a), 1e-6), far / max(b, 1e-6)); last.append((a * q, b * q))
        rr += [[(a + (c - a) * u, b + (d - b) * u) for (a, b), (c, d) in zip(rr[4], last)] for u in (.15, .4, 1)]; v = [(a, b * s, 0) for r in rr for a, b in r]; f = [(j * UP + i, (j + 1) * UP + i, (j + 1) * UP + i + 1, j * UP + i + 1)[::s] for j in range(len(rr) - 1) for i in range(UP - 1)]; return k.add(name, v, f, mat)
    yb = sheet("yard", 1, grassb, 70); yf = sheet("yardfront", -1, grass, 40); yf.parent = FRONT
    q, w = grassb.node_tree.nodes, grassb.node_tree.links; geo, sub, ln, lt, op, mu, tp, mx = (q.new("ShaderNode" + s) for s in ("NewGeometry", "VectorMath", "VectorMath", "Math", "Value", "Math", "BsdfTransparent", "MixShader")); sub.operation, ln.operation, lt.operation, mu.operation = "SUBTRACT", "LENGTH", "LESS_THAN", "MULTIPLY"; sub.inputs[1].default_value = (PX, 0, 0); lt.inputs[1].default_value = PR
    src = q["Material Output"].inputs[0].links[0].from_socket; w.new(geo.outputs["Position"], sub.inputs[0]); w.new(sub.outputs[0], ln.inputs[0]); w.new(ln.outputs["Value"], lt.inputs[0]); w.new(lt.outputs[0], mu.inputs[0]); w.new(op.outputs[0], mu.inputs[1]); w.new(mu.outputs[0], mx.inputs[0]); w.new(src, mx.inputs[1]); w.new(tp.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
    PIT0, PIT1 = A("dig") - .1, A("deep") + .15; [k.key(op.outputs[0], "default_value", t, v, "CONSTANT") for t, v in ((0, 0), (PIT0, 1), (CUT1, 0))]
    H = rings(HO); hv = [(a, b, c) for r in H for a, b, c in r[:UP]]; k.add("hole", hv, [(j * UP + i, j * UP + i + 1, (j + 1) * UP + i + 1, (j + 1) * UP + i) for j in range(len(H) - 1) for i in range(UP - 1)], holem, True)
    HF = k.add("holefront", [(a, -b, c) for a, b, c in hv], [(j * UP + i, (j + 1) * UP + i, (j + 1) * UP + i + 1, j * UP + i + 1) for j in range(len(H) - 1) for i in range(UP - 1)], holem, True); HF.parent = FRONT
    top = [(-48, 0), (-10, 0)] + profile(HO) + [(PX - PR, 0), (PX - PR, -3.3), (PX + PR, -3.3), (PX + PR, 0), (12, 0), (48, 0)]; nt = len(top)
    k.add("cutface", [(a, 0, b) for a, b in top] + [(a, 0, -7) for a, _ in top] + [(a, 0, -70) for a, _ in top], [(j * nt + i, (j + 1) * nt + i, (j + 1) * nt + i + 1, j * nt + i + 1) for j in range(2) for i in range(nt - 1)], soil)
    pw_ = [(PX + PR * math.cos(i / 20 * math.pi), PR * math.sin(i / 20 * math.pi)) for i in range(21)]; k.add("pitwall", [(a, b, z) for z in (0, -1.1, -2.2, -3.3) for a, b in pw_], [(j * 21 + i, j * 21 + i + 1, (j + 1) * 21 + i + 1, (j + 1) * 21 + i) for j in range(3) for i in range(20)] + [tuple(range(63, 84))], holem, True)
    pd = tr((PIT0, 0), (PIT1, 3.3)); fill = k.add("pitsoil", [(PX - PR, .004, 0), (PX + PR, .004, 0), (PX + PR, .004, -3.4), (PX - PR, .004, -3.4)] + [(a, b + .004, 0) for a, b in pw_], [(3, 2, 1, 0), tuple(range(4, 25))], soil); bake(fill, "location", lambda t: (0, 0, -pd(t)), t0=PIT0 - .1, t1=PIT1 + .1); vis([fill], [(0, PIT1 + .05)])
    # stones and roots in the cut face
    def solid_at(a, z):
        d = profile_z(a); return z < d - .12 and not (abs(a - PX) < PR + .08) and not (abs(a - VX) < .95 and z > -3.5)
    pr = profile(HO); profile_z = lambda a: 0 if abs(a) > L + HO + .04 else min(z for c, z in pr if abs(c - a) < .42) if any(abs(c - a) < .42 for c, _ in pr) else 0
    sm_ = [k.mat(f"stone{i}", c, .85, 0, 0, 0, 0, .3, 25) for i, c in enumerate(("#8A8074", "#6C6358", "#A2978A"))]; stc = x.stones("soilstone", .06, sm_, 6)
    for _ in range(190 if not LITE else 90):
        a, z = R.uniform(-9, 10), -.35 - 5.5 * R.random() ** 1.3
        if solid_at(a, z): e = inst(stc, (a, .01, z), R.uniform(0, 360), R.uniform(.4, 1.7)); e.instance_collection = stc
    rv = []
    for _ in range(170):
        a = R.uniform(-11, 11); p = V((a, -.004, -.01))
        if abs(a) < L + HO + .1 or abs(a - PX) < PR + .1: continue
        for _ in range(4): q_ = p + V((R.uniform(-.05, .05), 0, -R.uniform(.04, .13))); rv.append((tuple(p), tuple(q_), .007)); p = q_
    beams("roots", rv, k.mat("rootm", "#C9AE86", .8))
    # gravel bed under the deep end (drain), and in the pit
    gmats = [k.mat(f"grav{i}", c, .85) for i, c in enumerate(("#8E8474", "#6D675E", "#A89B84", "#5A5650"))]; grav = x.stones("gravel", .066, gmats, 8); bed = []
    for _ in range(420 if not LITE else 200):
        a, r = R.uniform(0, math.tau), math.sqrt(R.random()); e = inst(grav, (VX + .88 * r * math.cos(a), R.uniform(-.03, .06), -2.98 + .40 * r * math.sin(a)), R.uniform(0, 360), R.uniform(.8, 1.5)); e.rotation_euler = [R.uniform(0, 6) for _ in range(3)]; bed.append(e)
    bed.append(k.add("bedback", [(VX + .9 * math.cos(i / 30 * math.tau), -.003, -2.98 + .42 * math.sin(i / 30 * math.tau)) for i in range(30)], [tuple(range(30))], k.mat("beddark", "#4A453E", .95))); vis(bed, [(16.2, CUT1 + .3)])
    G0, G1 = A("pack") + .05, A("gravel", end=True); [flash(m, A("gravel"), G1) for m in gmats]; pit = []
    for i in range(560 if not LITE else 240):
        z = -3.24 + 2.95 * (i / (560 if not LITE else 240)); r, a = PR * .95 * math.sqrt(R.random()), R.uniform(0, math.pi); y = r * math.sin(a) * (R.random() ** .7) - .02; e = inst(grav, (PX + r * math.cos(a), y, z + R.uniform(-.04, .04)), 0, R.uniform(.9, 1.7)); e.rotation_euler = [R.uniform(0, 6) for _ in range(3)]
        t = G0 + (G1 - G0) * i / (560 if not LITE else 240); p = tuple(e.location); k.key(e, "location", t - .24, (p[0] * .5 + (PX + R.uniform(-.2, .2)) * .5, p[1], max(1.9, z + 2.2)), "QUAD", "EASE_IN"); k.key(e, "location", t, p); vis([e], [(t - .24, CUT1 + .3)])
    k.sound("rock", G0, 2); k.sound("dirt", G0 + .3, 2); k.sound("rock", G0 + .7, 0)

    # ================================================================ groundwater in the gap under a raised pool
    gwm = k.mats["gapwater"] = bpy.data.materials.new("gapwater"); gwm.use_nodes = True; q, w = gwm.node_tree.nodes, gwm.node_tree.links; b = q["Principled BSDF"]; b.inputs["Base Color"].default_value = (.03, .30, .55, 1); b.inputs["Roughness"].default_value = .08; b.inputs["Coat Weight"].default_value = .6
    geo, sep, nz, ad, lt, tp, mx, lv, al, cl = (q.new("ShaderNode" + s) for s in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "Math", "BsdfTransparent", "MixShader", "Value", "Math", "ValToRGB")); nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 1.6, 4; w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(geo.outputs["Position"], sep.inputs[0]); w.new(nz.outputs["Fac"], cl.inputs[0]); cl.color_ramp.elements[0].position, cl.color_ramp.elements[1].position = .35, .68; cl.color_ramp.elements[0].color, cl.color_ramp.elements[1].color = (.015, .16, .36, 1), (.12, .52, .78, 1); w.new(cl.outputs[0], b.inputs["Base Color"])
    ad.operation, lt.operation, al.operation = "MULTIPLY_ADD", "LESS_THAN", "MULTIPLY"; w.new(nz.outputs["Fac"], ad.inputs[0]); ad.inputs[1].default_value = .06; w.new(sep.outputs["Z"], ad.inputs[2]); w.new(ad.outputs[0], lt.inputs[0]); w.new(lv.outputs[0], lt.inputs[1]); w.new(lt.outputs[0], al.inputs[0]); al.inputs[1].default_value = .93; w.new(al.outputs[0], mx.inputs[0]); w.new(tp.outputs[0], mx.inputs[1]); w.new(b.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0]); bake(lv.outputs[0], "default_value", lambda t: gw(t) + .03 + .015 * math.sin(t * 5))
    flash(gwm, A("groundwater"), A("groundwater", end=True))
    for li, ro, o_, spans in ((l1, r1, .07, [(CUT0, 16.2)]), (l2, r2, .22, [(UPS - .1, A("down", 3)), (TOAST - .6, TRICK + .1)])):
        a_, b_ = profile(HO), profile(o_); nn = len(a_); g = k.add("gap", [(c, .006, z) for c, z in a_] + [(c, .006, z) for c, z in b_], [(i, i + 1, nn + i + 1, nn + i) for i in range(nn - 1)], gwm); g.shape_key_add(name="Basis"); K = g.shape_key_add(name="lift"); T_ = g.shape_key_add(name="tilt"); T_.slider_min, K.slider_max = -1, 20
        for i in range(nn, 2 * nn): K.data[i].co.z += 1; T_.data[i].co.z -= b_[i - nn][0]
        bake(K, "value", li, t0=spans[0][0], t1=spans[-1][1]); bake(T_, "value", ro, t0=spans[0][0], t1=spans[-1][1])
        vis([g], spans)

    # ================================================================ water in the pool
    wt = k.water((0, 1), (0, 1), 0, 1, "#1FA6CC", .22, 1.5, .60); wm = list(wt.data.materials); x.remove([wt]); GR0, GR1 = A("But", 4) + .1, A("gotta") + .1
    for m in wm:
        for nd in m.node_tree.nodes:
            for t, a, b in ((GR0, (.55, .90, .95, 1), (.014, .38, .60, 1)), (GR1, (.45, .62, .22, 1), (.10, .20, .03, 1)), (45, (.45, .62, .22, 1), (.10, .20, .03, 1)), (46, (.55, .90, .95, 1), (.014, .38, .60, 1))):
                if nd.type == "BSDF_TRANSPARENT" and nd.outputs[0].links and nd.outputs[0].links[0].to_node.type == "MIX_SHADER" and abs(nd.inputs[0].default_value[0] - .8) > .01: k.key(nd.inputs[0], "default_value", t, a, "SINE")
                if nd.type == "BSDF_DIFFUSE": k.key(nd.inputs[0], "default_value", t, b, "SINE")
    ow = outline(.0); N2 = UP; wb = k.add("poolwater", [(a, max(b, .012), 0) for a, b in ow[:UP]] + [(-L, .012, -2.35), (L, .012, -2.35)], [tuple(range(UP)), (0, UP - 1, UP, UP + 1)[::-1]], wm[0]); wb.data.materials.append(wm[1]); wb.data.polygons[1].material_index = 1; wf = k.add("poolwaterfull", [(a, b, 0) for a, b in ow], [tuple(range(NO))], wm[0])
    for o in (wb, wf): o.parent = P2; bake(o, "location", lambda t: (0, 0, wl2(t) + .012 * math.sin(t * 3.1)))
    WET = [(24.15, 27.15), (30.15, 33.5), (A("fill") + .02, 41.95), (58.0, 64.85), (66.65, CUT1 + .1)]; vis([wb], WET); vis([wf], [(CUT1 + .1, 1e9)])
    fl_z = lambda px, t: l2(t) + max(wl2(t), -D(px) + .04) - math.sin(r2(t)) * px

    # ================================================================ deck: pavers, the ones at the rim tip up when a pool rises
    PV = x.coll("paver", [k.box((.575, .575, .06), (0, 0, .02), pave, .012)]); WIN = [i / 15 for i in range(0, 30)] + [4.6 + i / 15 for i in range(48)] + [PULL + i / 6 for i in range(12)]; WIN2 = [UPS - .15 + i / 20 for i in range(26)] + [36.4 + i / 8 for i in range(26)] + [TOAST - .7 + i / 20 for i in range(26)] + [TRICK - .35 + i / 15 for i in range(12)]
    def tip(o, li, rnd, times, base, ax):
        """Slab hinges on its outer edge while the pool pushes the inner edge up."""
        o.rotation_mode = "AXIS_ANGLE"
        for t in times: a = min(RAD(58), min(li(t), 1.35) * RAD(rnd)); k.key(o, "rotation_axis_angle", t, (a, *ax), "LINEAR"); k.key(o, "location", t, (base[0], base[1], base[2] + .29 * math.sin(a)), "LINEAR")
    for i in range(-11, 11):
        for j in range(-7, 7):
            a, b = .3 + i * .6, .3 + j * .6; d = dist(a, b)
            if not .42 < d < 1.75: continue
            n_ = V((dist(a + .01, b) - d, dist(a, b + .01) - d, 0)).normalized(); ax = (-n_.y, n_.x, 0); near = d < .95; rnd = R.uniform(20, 46); par = FRONT if b < 0 else None
            for li, times, spans in ((l1, WIN, [(0, 16.25)]), (l2, WIN2, [(TILE + .3 + .03 * (i + 11), 1e9)])) if near else ((None, (), [(0, 1e9)]),):
                if li is l1 and b < 0: spans = [(0, FR0)]; times = [t for t in times if t < CUT0]
                elif b < 0: spans = [(0, FR0), (FR1, 1e9)] if not near else [(FR1, 1e9)]; times = [] if near else times
                e = inst(PV, (a, b, 0)); e.parent = par
                if times: tip(e, li, rnd, times, (a, b, 0), ax)
                if li is l2 and b > 0: k.key(e, "location", TILE + .05 + .03 * (i + 11), (a, b, 4), "QUAD", "EASE_IN"); k.key(e, "location", TILE + .32 + .03 * (i + 11), (a, b, 0)); spans = [(TILE + .05 + .03 * (i + 11), 1e9)]
                if abs(a - PX) < PR + .35 and 0 < b < .9: spans = [(s, min(q_, PIT0)) for s, q_ in spans]
                vis([e], spans)
    [k.sound("wood", TILE + .3 + i * .16, -2) for i in range(4)]

    # ================================================================ flying dirt, splashes
    clod = x.stones("clod", .075, [clodm, dirtm], 6, True); chunk = x.stones("chunk", .11, [conc, pave], 5, True)
    def fr(z): return lambda a, b: z if b > 0 or DUMMY[0] else -30
    DUMMY = [False]
    def burst(t, n, sp, up, front=False, li=0, col=clod, scale=(.3, 1.25), life=1.5):
        """Lumps thrown out along the pool edge."""
        for _ in range(n if not LITE else n // 2):
            i = R.randrange(NO); a, b = outline(.4)[i]
            if not front: b = max(abs(b), .2)
            c, d = outline(1.4)[i]; dv = V((c - a, (d if front else abs(d) + .15) - b, 0)).normalized(); t_ = t + R.uniform(0, .25); e = inst(col, (0, 0, 0), 0, R.uniform(*scale)); s = sp * R.uniform(.3, 1); rest = (lambda p, q_: .05 if front or q_ > .05 else -30)
            x.throw(e, t_, (a, b, .1), (dv.x * s, dv.y * s, up * R.uniform(.4, 1)), rest, (6, 5, 3), life); vis([e], [(max(0, t_), CUT0 if front else t_ + life + 2.5)])
        for i in range(0, NO, 5):
            a, b = outline(.45)[i]
            if front or b >= 0: k.dust(t + R.uniform(0, .2), (a, b, .1), 1.25, "#B79A78", 7)
    burst(-.42, 170, 2.8, 6.4, True); burst(-.1, 80, 2.8, 5.5, True); burst(-.3, 44, 2.6, 5, True, col=chunk, scale=(.3, 1.0)); burst(GOOD, 100, 3.0, 6, True); burst(UPS + .05, 130, 3.0, 6.2); burst(UPS + .1, 40, 2.8, 5.5, col=chunk, scale=(.3, 1.0)); burst(TOAST - .55, 130, 3.2, 6.6); burst(TOAST - .5, 40, 3, 6, col=chunk, scale=(.3, 1.0))
    for t, g in ((0, 3), (GOOD, 3), (UPS + .05, 4), (TOAST - .55, 4)): k.sound("impact", t, g); k.sound("rock", t + .06, g - 1); k.sound("dirt", t + .1, g - 1); k.sound("wood", t + .25, g - 3)
    dropm = k.mat("dropw", "#A9DCEA", .06, 0, 0, .9, .1); drops = []
    for i in range(5):
        r = random.Random(60 + i); bm = bmesh.new()
        for q in range(26): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(.006, .026) if q else .036, matrix=Matrix.Translation((r.gauss(0, .2), r.gauss(0, .2), r.gauss(0, .2))) @ Matrix.Diagonal((1, 1, r.uniform(1, 2.2), 1)))
        me = bpy.data.meshes.new("drops"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(dropm); drops.append(me)
    def splash(t, loc, size=1.0, n=14, push=(0, 0, 0), up=(3.2, 7.2), sound=True, gain=0):
        for i in range(n):
            o = bpy.data.objects.new("drops", drops[i % 5]); gm_.link(o); a = i / n * math.tau + R.uniform(-.3, .3); s = size * R.uniform(1.0, 3.0); o.scale = (max(.45, min(1.9, size * R.uniform(.7, 1.2))),) * 3
            x.throw(o, t, V(loc) + V((math.cos(a), math.sin(a), 0)) * .25 * size, (math.cos(a) * s + push[0], math.sin(a) * s + push[1], R.uniform(*up) * size ** .5 + push[2]), -30, (3, 2, 4), .9, bounce=0); vis([o], [(t, t + .8)])
        if sound: k.sound("splash", t, gain)
    for i in range(14): a, b = outline(.15)[(i * 5) % NO]; splash(.02 + (i % 5) * .07, (a, b, .2), .8, 6, sound=i == 0)
    for t0 in (GOOD + .05, UPS + .08, TOAST - .5):
        for i in range(9): a, b = outline(.2)[(i * 4 + 1) % UP]; splash(t0 + (i % 4) * .05, (a, b, .1), .9, 7, sound=i == 0)

    # ================================================================ boat, crane, cash
    BT = A("boat") + .02; sail = [k.cyl(.07, 5.2, (0, 0, 2.6), wood, .01, 16), k.cyl(.045, 3.0, (1.5, 0, .75), wood, .01, 12), k.add("sail", [(.1, 0, .9), (2.9, 0, .9), (.1, 0, 5.0), (1.1, .38, 1.9), (.35, .3, 3.0)], [(0, 1, 3), (1, 2, 3), (2, 4, 3), (0, 3, 4), (4, 2, 0)], k.mat("sailm", "#FBFAF4", .8), True), boxes("sailstripe", [((.75, .16, 1.55), (1.4, .02, .2))], red), k.add("jib", [(-.12, 0, 4.6), (-2.0, 0, .75), (-.12, .28, .95)], [(0, 1, 2)], red), k.add("pennant", [(0, 0, 5.2), (0, 0, 4.85), (.75, .1, 5.02)], [(0, 1, 2)], yel)]
    sail[1].rotation_euler[1] = math.pi / 2; mast = k.group(sail, (-.3, .75, -1.35), "mast"); mast.parent = P1; vis([mast], [(BT - .3, 16.2)]); x.fall(mast, BT, 8, .3, .12); k.sound("impact", BT, 1); k.sound("wood", BT + .04, 2); k.sound("splash", BT + .1, -2)
    ringm = k.mat("lifering", "#F3F0E8", .4);
    lr = k.group([k.tube([(.34 * math.cos(i / 24 * math.tau), 0, .34 * math.sin(i / 24 * math.tau)) for i in range(25)], .085, ringm)] + [k.box((.2, .19, .2), (.34 * math.cos(a), 0, .34 * math.sin(a)), red, .04) for a in (.78, 2.35, 3.93, 5.5)], (-2.9, 2.08, -.5), "lifering"); lr.parent = P1; vis([lr], [(BT + .05, 16.2)])
    hook = [k.box((.55, .4, .8), (0, 0, 4.6), yel, .06), k.cyl(.05, 14, (0, 0, 12), dark, 0, 10), k.cyl(.3, .12, (0, -.22, 4.7), steel, .02, 24), k.tube([(0, 0, 4.2), (0, 0, 3.95), (.16, 0, 3.75), (0, 0, 3.6), (-.15, 0, 3.72)], .06, steel)]; hook[2].rotation_euler[0] = math.pi / 2; hook.append(beams("slings", [((0, .8, 3.7), (a, b, .1), .07, .02) for a, b in ((4.1, 2.1), (-4.1, 2.1), (4.4, .1), (-4.4, .1))], yel)); hk = k.group(hook, (0, 0, 0), "hook"); hk.parent = P1; vis([hk], [(PULL - .35, 16.2)]); x.fall(hk, PULL - .03, 9, .32, .05); k.sound("metal", PULL, 3); k.sound("engine", PULL, 0)
    FY = A("fifty"); sg = x.sign("$50,000", 3.0, 1.05, (6.9, .9, 0), 0, .72, .9, mat=k.mat("boardA", "#F4F1E6", .6)); vis([sg], [(FY - .3, 18.2)]); x.fall(sg, FY, 6); flash(k.mats["boardA"], FY + .02, A("bucks", end=True)); k.sound("wood", FY, 2)
    billm, bandm = k.mat("bill", "#7FA878", .8), k.mat("band", "#F1EBD8", .7); inkm = k.mat("billink", "#2F5B3A", .8); bill = x.coll("bill", [k.box((.34, .15, .004), (0, 0, 0), billm, 0), k.cyl(.045, .006, (0, 0, 0), inkm, 0, 16), boxes("bedge", [((0, s * .066, 0), (.32, .006, .006)) for s in (-1, 1)] + [((s * .16, 0, 0), (.006, .13, .006)) for s in (-1, 1)], inkm)]); brick_ = x.coll("cash", [k.box((.36, .17, .12), (0, 0, .06), billm, .008), k.box((.09, .176, .126), (0, 0, .06), bandm, .004)])
    rest_ = lambda a, b: (-30 if b < .1 else -(D(a) + HO) + .02 if dist(a, b) < .1 else .03)
    for i in range(230 if not LITE else 110):
        big = i % 4 == 0; e = inst(brick_ if big else bill, (0, 0, 0), 0, 1.5 if big else 1.25); t_ = FY - .15 + 1.9 * R.random(); a, b = R.uniform(1.5, 8.6), R.uniform(.45, 4.2); x.throw(e, t_, (a, b, R.uniform(4.5, 6)), (R.uniform(-1, 1), R.uniform(0, .6), -.5 if big else 0), rest_, (R.uniform(-5, 5), R.uniform(-5, 5), 3), 1.7, 9.8 if big else 4.2, .15); vis([e], [(t_, 17.75)])
    [k.sound("thud", FY + i * .3, -4) for i in range(4)]

    # ================================================================ rebar, spray, iron weight, leaks
    rb = k.mat("rebar", "#7A4A34", .55, .5, 0, 0, 0, .4, 60); RB = A("tie") - .1; RT = A("rebar"); flash(rb, RT, A("rebar", end=True) + .05); o_ = .11
    def across(a):
        d = D(a) + o_; w_ = W + o_ - (0 if abs(a) < L - CR else CR - math.sqrt(max(0, CR ** 2 - (abs(a) - L + CR) ** 2))); P = [(a, w_, .28), (a, w_, -(d - .35)), (a, w_ - .1, -(d - .1)), (a, w_ - .35, -d), (a, 0, -d)]; return [(p, q, .032) for p, q in zip(P, P[1:])]
    def along(y):
        P = [(L + o_, y, .28), (L + o_, y, -(D(L) + o_ - .35)), (L + o_ - .1, y, -(D(L) + o_ - .1)), (L + o_ - .35, y, -(D(L) + o_))]; F = [(4.1 - 8.2 * i / 22, y, -(D(4.1 - 8.2 * i / 22) + o_)) for i in range(23)]; Q = [(-p[0], y, -(1.0 + o_) + (p[2] + D(L) + o_) if i else .28) for i, p in enumerate(P)][::-1]; S_ = P + F + Q; return [(p, q, .032) for p, q in zip(S_, S_[1:])]
    grp = [("x", [s for j in range(5) for s in across(-4.2 + (g * 5 + j) * .29)]) for g in range(6)] + [("y", [s for y in (.02 + g * .56, .30 + g * .56) for s in along(min(y, 1.75))]) for g in range(4)] + [("r", [((*p, z), (*q, z), .032) for z in (-.25 - g * .3,) for p, q in zip(outline(o_)[:UP], outline(o_)[1:UP]) if z > -(D((p[0] + q[0]) / 2) - .3)]) for g in range(6)]
    for i, (kd, segs) in enumerate(grp): o = beams("cage", segs, rb); t = RB + (RT + .1 - RB) * (i + 1) / len(grp); vis([o], [(t - .28, SP1 + .5)]); k.key(o, "location", t - .28, (0, 0, 5) if kd != "r" else (0, 3.5, 2), "QUAD", "EASE_IN"); k.key(o, "location", t, (0, 0, 0), "QUAD", "EASE_OUT"); k.key(o, "location", t + .06, (0, 0, .05)); k.key(o, "location", t + .12, (0, 0, 0)); k.sound("metal", t, -1 if i % 3 == 0 else -5)
    cut_ = [k.cyl(.016, .012, (a, -.004, z), rb, 0, 10) for a, z in [tuple(V(inner[i]).lerp(V(outer[i]), .5)) for i in range(2, len(inner) - 2)] if abs(a - VX) > .3]
    for c in cut_: c.rotation_euler[0] = math.pi / 2; c.parent = P2
    vis(cut_, [(SP1 + .3, CUT1)]); mudc = x.stones("mudc", .035, [k.tex("brushed_concrete", 1.1, tint=(1.12, 1.10, 1.06), bump=2, spec=.12, sat=.3)], 4)
    for i in range(210 if not LITE else 90):
        t_ = SP0 + (SP1 + .1 - SP0) * i / (210 if not LITE else 90); fx = -4.6 + 9.4 * (t_ - SP0) / (SP1 + .25 - SP0); tgt = V((fx + R.uniform(-.3, .6), R.uniform(.3, 2.1), -D(fx) * R.uniform(.3, 1))); p0 = V((max(-3.4, fx - 2.0) + .7, .85, -.35)); e = inst(mudc, (0, 0, 0), 0, R.uniform(.8, 2.4)); T = .28; k.key(e, "location", t_, tuple(p0), "LINEAR"); k.key(e, "location", t_ + T, tuple(tgt), "LINEAR"); vis([e], [(t_, t_ + T)])
        if i % 9 == 0: k.dust(t_ + T, tuple(tgt), .8, "#CFCBC4", 5)
    k.sound("dirt", SP0, 1); k.sound("dirt", SP0 + .5, 1); k.sound("amb-wind", SP0, 2)
    ironm = k.mat("ironw", "#2B2E33", .45, .6, 0, .2, 0, .25, 30);
    def weight(mat, txt, size, ink):
        v = [(sx * w_, sy * w_, z) for z, w_ in ((0, 1.0), (.25, 1.06), (1.35, .72), (1.5, .62)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f = [(3, 2, 1, 0), (12, 13, 14, 15)] + [(j * 4 + i, j * 4 + (i + 1) % 4, j * 4 + 4 + (i + 1) % 4, j * 4 + 4 + i) for j in range(3) for i in range(4)]; b = x._bev(k.add("weight", v, f, mat), .07, 3); h = k.tube([(-.32, 0, 1.45), (-.38, 0, 1.85), (0, 0, 2.08), (.38, 0, 1.85), (.32, 0, 1.45)], .11, mat); t = k.text(txt, size, (0, -.93, .78), ink, .02); t.rotation_euler[0] = math.pi / 2 - .3; return k.group([b, h, t], (0, 0, 0), "weightg")
    TN = A("tons"); iw = weight(ironm, "TONS", .52, white); iw.location = (-7.0, 1.15, 0); vis([iw], [(TN - .3, CUT1)]); x.fall(iw, TN, 8, .3, .1); k.sound("impact", TN, 4); k.sound("metal", TN + .05, 1); [k.dust(TN, (-7 + a * 1.3, .3, .02), .8, "#B79A78", 7) for a in (-1, 0, 1)]
    TL, LK = A("tiny"), A("holes"); jw = x.runwater("jetw", (.10, .45, .62), (.85, .96, 1), .82, (3, 1.5, 1.5), (0, 2.5, 3), 3); flash(pore, TL, LK + .3)
    for i in range(44 if not LITE else 26):
        j = 4 + int((len(outer) - 9) * (i + .5) / (44 if not LITE else 26)); a, z = V(inner[j]).lerp(V(outer[j]), R.uniform(.3, .8)); vy, r = -R.uniform(1.4, 3.2), R.uniform(.008, .026); t_ = LK - .15 + R.uniform(0, .7); P = [(a + R.uniform(-.05, .05) * u, -.01 + vy * u, z + 1.2 * u - 4.9 * u * u) for u in [q / 9 * .85 for q in range(10)]]; o = k.tube(P, r, jw); vis([o], [(t_, 27.25)])
        [splash(t_ + .12 + q * .3, (a, -.1, z), .32, 5, (0, vy, 0), (0, 1.4), False) for q in range(3)]
    k.sound("splash", LK, 1); k.sound("splash", LK + .6, 1); k.sound("drip", TL, 0); k.sound("splash", A("leaks"), 0)

    # ================================================================ half an inch, filling, sixty tons
    HI = A("half"); hs_ = x.sign("1/2 IN.", .95, .36, (5.36, -.10, -.98), 0, .24, 0, mat=k.mat("boardB", "#F4F1E6", .6)); vis([hs_], [(HI - .3, 30.9)]); x.fall(hs_, HI, 3); k.sound("wood", HI); arw = k.group([k.box((.34, .03, .035), (0, 0, 0), white, .004), k._mesh("tipa", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.06, radius2=.0, depth=.13), white, (-.2, 0, 0), 0)], (4.74, -.10, -.98), "arrow"); arw.children[1].rotation_euler[1] = -math.pi / 2; vis([arw], [(HI, 30.9)])
    FI = A("fill"); hw = x.runwater("hosew", (.10, .42, .60), (.88, .97, 1), .9, (1.5, 3, 1.2), (4, 0, -5), 2); st = [(-4.15 + 2.6 * u, 1.2, .95 + .35 * u - 2.0 * u * u) for u in [i / 12 for i in range(13)]];
    js = k.tube(st, .15, hw); vis([js], [(FI + .05, 39.3)]); [splash(FI + .35 + i * .2, (-1.5, 1.2, max(-.9, wl2(FI + .35 + i * .2)) + l2(FI + .35 + i * .2)), .7, 7, sound=i % 5 == 0, gain=-3) for i in range(14)]
    ST = A("tons", 2); wwm = k.mat("waterweight", "#3FB2DB", .05, 0, 0, 1, .12, .15, 4, alpha=.72); ww = weight(wwm, "60 TONS", .44, k.mat("inkw", "#0B2A4A", .5)); ww.scale = (1.25,) * 3; vis([ww], [(ST - .75, ST + .52)]); k.key(ww, "location", ST - .75, (1.4, 1.15, 8), "QUAD", "EASE_IN"); k.key(ww, "location", ST + .06, (1.4, 1.15, .35), "QUAD", "EASE_OUT"); k.key(ww, "location", ST + .5, (1.4, 1.15, -2.2)); k.sound("impact", ST + .1, 4); k.sound("splash", ST + .1, 4)
    [splash(ST + .1 + (i % 3) * .05, (1.4 + 1.6 * math.cos(i), 1.2 + .7 * math.sin(i), -.1), 1.5, 9, sound=False) for i in range(9)]

    # ================================================================ pit: auger, pump, hose
    hv_, hf_ = [], []
    for i in range(121):
        q = i / 120 * math.tau * 7; z = i / 120 * 3.6
        for r in (.05, .56):
            for s in (-.025, .025): hv_.append((r * math.cos(q), r * math.sin(q), z + s))
    for i in range(120): b = i * 4; hf_ += [(b + 1, b + 3, b + 7, b + 5), (b, b + 4, b + 6, b + 2), (b + 2, b + 6, b + 7, b + 3)]
    aug = x.empty("auger"); x.par([k.add("helix", hv_, hf_, orange), k.cyl(.075, 9, (0, 0, 4.5), steel, .01, 20), k._mesh("atip", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=.0, radius2=.12, depth=.3), steel, (0, 0, -.12), 0), k.box((.5, .5, .7), (0, 0, 4.4), yel, .06)], aug)
    az = tr((PIT0 - .45, 5), (PIT0, .15), (PIT1, -3.15), (PIT1 + .15, -3.15), (PIT1 + .6, 6)); bake(aug, "location", lambda t: (PX, 0, az(t)), t0=PIT0 - .5, t1=PIT1 + .7); bake(aug, "rotation_euler", lambda t: (0, 0, -16 * t), t0=PIT0 - .5, t1=PIT1 + .7); vis([aug], [(PIT0 - .45, PIT1 + .6)]); k.sound("engine", PIT0 - .2, 2); k.sound("dirt", PIT0, 3); k.sound("dirt", PIT0 + .5, 3); k.sound("rock", PIT0 + .3, 0)
    for i in range(110 if not LITE else 50): t_ = PIT0 + (PIT1 - PIT0) * R.random(); a = R.uniform(.1, math.pi - .1); e = inst(clod, (0, 0, 0), 0, R.uniform(.5, 1.5)); s = R.uniform(.8, 2.6); x.throw(e, t_, (PX + .3 * math.cos(a), .25 + .3 * math.sin(a), .1), (s * math.cos(a), s * math.sin(a), R.uniform(2, 5)), lambda p, q: (-30 if q < .05 or math.hypot(p - PX, q) < PR else .05), (6, 5, 3), 1.2); vis([e], [(t_, CUT1 if s > 1.2 else t_ + 1.3)])
    heap = [k.mound((PX + 1.35, .75, 0), .7, .42, 3, dirtm), k.mound((PX + .3, 1.35, 0), .6, .34, 5, dirtm)]
    for i, o in enumerate(heap): vis([o], [(PIT0 + .2, CUT1)]); k.key(o, "scale", PIT0 + .2, (.1, .1, .1), "SINE"); k.key(o, "scale", PIT1, (1, 1, 1))
    PU = A("pump"); led = k.mat("ledm", "#39E05B", .3, 0, 0, 0, 2.0); pvc = k.mat("pvc", "#EFEDE6", .35, 0, 0, .3); pump = [k.cyl(.075, 3.5, (0, 0, -1.4), pvc, .004, 24), k.cyl(.13, .5, (0, 0, -3.0), steel, .02, 24), k.cyl(.24, .5, (0, 0, .62), orange, .04, 32), k.cyl(.17, .16, (0, 0, .94), dark, .02, 24), k.box((.2, .1, .16), (0, -.25, .66), dark, .02), k.box((.05, .03, .05), (0, -.31, .67), led, .004), k.box((.7, .5, .06), (0, .05, .36), dark, .02)] + [k.cyl(.262, .02, (0, 0, .45 + i * .06), dark, .002, 32) for i in range(6)] + [k.cyl(.137, .02, (0, 0, -3.17 + i * .06), dark, 0, 24) for i in range(6)]
    pg = k.group(pump, (PX, -.06, 0), "pump"); vis([pg], [(PU - .3, CUT1)]); x.fall(pg, PU, 6, .3); k.sound("metal", PU, 2); k.sound("engine", PU + .1, 1); bake(pg, "rotation_euler", lambda t: (0, .012 * math.sin(t * 60), 0) if t < POWER else (0, 0, 0), t0=PU + .2, t1=POWER + .1)
    hose = k.tube([(PX + .2, -.02, .72), (PX + .7, .0, 1.0), (PX + 1.2, .35, .5), (PX + 1.9, .45, .32), (PX + 2.5, .4, .5)], .075, blue); vis([hose], [(PU, CUT1)]); sp = k.tube([(PX + 2.5 + 1.5 * u, .4 - .2 * u, .5 + .55 * u - 1.3 * u * u) for u in [i / 10 for i in range(11)]], .07, hw); vis([sp], [(PU + .25, POWER)]); [splash(PU + .4 + i * .19, (PX + 3.9, .25, -.1), .5, 5, sound=i % 4 == 0, gain=-5) for i in range(12)]

    # ================================================================ drill, valve, gravel water
    drill = x.empty("drill"); teeth = [((.25 * math.cos(q), .25 * math.sin(q), -.02), (.05, .05, .05)) for q in [i / 14 * math.tau for i in range(14)]]
    bmr = bmesh.new(); bmesh.ops.create_cone(bmr, cap_ends=False, segments=40, radius1=.262, radius2=.262, depth=.85); mer = bpy.data.meshes.new("barrel"); bmr.to_mesh(mer); bmr.free(); mer.materials.append(steel); mer.shade_smooth(); brl = bpy.data.objects.new("barrel", mer); gm_.link(brl); brl.location = (0, 0, .42)
    spn = x.empty("drillspin", (0, 0, 0), drill); x.par([brl, boxes("teeth", teeth, yel), k.cyl(.262, .05, (0, 0, .86), yel, .01, 40), k.cyl(.05, .4, (0, 0, 1.05), steel, .01, 16), boxes("slots", [((.262 * math.cos(q), .262 * math.sin(q), .45), (.03, .03, .5)) for q in (0, 2.1, 4.2)], dark)], spn); x.par([k.box((.42, .34, .5), (0, 0, 1.45), yel, .05), k.box((.44, .1, .2), (0, -.16, 1.45), dark, .02), k.tube([(-.75, 0, 1.55), (-.3, 0, 1.6), (.3, 0, 1.6), (.75, 0, 1.55)], .04, dark)], drill)
    dz = tr((51.45, 5), (TRICK + .55, .02), (A("put") + .05, .02), (TH + .1, -.27), (TH + .3, -.27), (TH + 1.2, 1.3), (54.1, 5)); bake(drill, "location", lambda t: (VX, 0, -2.3 + dz(t)), t0=51.3, t1=54.2); bake(spn, "rotation_euler", lambda t: (0, 0, 22 * t), t0=51.3, t1=54.2); vis([drill], [(51.45, 54.1)]); bake(core, "location", lambda t: (VX, 0, -2.3 + max(0, dz(t) + .27 if t > TH + .3 else 0)), t0=52, t1=54.3)
    k.sound("engine", TRICK + .5, 2); k.sound("rock", A("put"), 2); k.sound("rock", TH - .1, 2); k.sound("pop", TH + .45, 4); [k.dust(A("put") + i * .1, (VX, -.02, -2.25), .7, "#D8D4CC", 7) for i in range(6)]
    VT = A("valve"); vm, vmr, vmb = k.mat("valvew", "#F5F4EF", .28, 0, 0, .5), k.mat("valvelid", "#D9471F", .3, 0, 0, .5), k.mat("brass", "#D9A441", .25, 1); valve = x.empty("valveg", (VX, 0, -2.265), P2); vp = [k.tube([(.285 * math.cos(i / 32 * math.tau), .285 * math.sin(i / 32 * math.tau), .035) for i in range(33)], .045, vm), k.cyl(.2, .02, (0, 0, -.27), dark, 0, 32), k.cyl(.115, .62, (0, 0, -.62), vm, .01, 28), k.cyl(.135, .05, (0, 0, -.94), vm, .01, 28)]
    bmr = bmesh.new(); bmesh.ops.create_cone(bmr, cap_ends=False, segments=40, radius1=.25, radius2=.25, depth=.3); mer = bpy.data.meshes.new("vbody"); bmr.to_mesh(mer); bmr.free(); mer.materials.append(vm); mer.shade_smooth(); bd = bpy.data.objects.new("vbody", mer); gm_.link(bd); bd.location = (0, 0, -.13); vp.append(bd)
    vp += [boxes("vslots", [((.113 * math.cos(q), .113 * math.sin(q), -.42 - j * .085), (.05, .05, .035)) for j in range(6) for q in [i / 6 * math.tau for i in range(6)]], dark), k.box((.09, .3, .07), (-.29, 0, .08), vmb, .015)] + [k.cyl(.022, .05, (.285 * math.cos(q), .285 * math.sin(q), .08), vmb, .004, 8) for q in (.6, 1.6, 2.4, -.6, -1.6, -2.4)]; x.par(vp, valve)
    lid = x.empty("lid", (-.26, 0, .085), valve); x.par([k.cyl(.245, .035, (.26, 0, .0), vmr, .012, 40), k.cyl(.10, .03, (.26, 0, .03), vmb, .008, 24), k.box((.3, .06, .03), (.12, 0, .025), vmr, .008)], lid); spr = k.tube([(.04 * math.cos(i * .9), .04 * math.sin(i * .9), -.22 + i * .006) for i in range(48)], .008, steel); spr.parent = valve
    OP, SH, JM = A("pops"), A("shut"), A("jam")
    def la(t):
        if t < OP: return RAD(2.5) * abs(math.sin(t * 25)) * sm(A("pushes"), OP, t)
        if t < SH: return RAD(76) * sm(OP, OP + .16, t) * (1 - .10 * math.sin(t * 21) * (t < 59.6)) * (1 - .45 * sm(59.7, 60.9, t)) * (1 - sm(SH - .14, SH + .02, t))
        if t < 70: return RAD(4) * abs(math.sin(t * 30)) * sm(A("can") - .2, JM, t) * (t < 67.4)
        return RAD(42) * sm(A("thing"), A("thing") + .3, t) * (1 - .18 * math.sin(t * 17))
    bake(lid, "rotation_euler", lambda t: (0, -la(t), 0), t0=54); vis([valve], [(VT - .35, 1e9)]); x.fall(valve, VT, 3.2, .35, .04); flash(vm, A("valve", 3), A("valve", 3, end=True)); flash(vm, A("hydrostatic"), A("hydrostatic", end=True)); k.sound("metal", VT, 2); k.sound("pop", VT + .05); k.sound("pop", OP, 4); k.sound("splash", OP + .05, 2); k.sound("metal", SH, 4); k.sound("thud", SH, 2); k.sound("splash", A("lets"), 0)
    bub = k.mat("gdrop", "#37A9EE", .08, 0, 0, .9, .3)
    for spans in ((A("groundwater", 4) - .3, 60.4), (65.9, 67.3), (A("thing") - .1, 1e9)):
        for i in range(44 if spans[1] < 1e8 else 0):
            q = k.ball(.042 * R.uniform(.7, 1.3), (0, 0, 0), bub); q.visible_shadow = False; a0, ph, yy = R.uniform(-.95, .95), R.random(), R.uniform(-.10, -.16); stop = spans[0] > 65
            def path(t, a0=a0, ph=ph, yy=yy, stop=stop):
                u = (t * .75 + ph) % 1; u = u if not stop else min(u, .78); a = VX + a0 * (1 - sm(.15, .7, u)) + .06 * math.sin(9 * u + ph * 6); return (a, yy if u < .8 else yy * .3, -3.75 + 1.5 * u)
            c_ = [spans[0] + ((1 - ph) / .75 - spans[0] + j / .75) for j in range(140) if spans[0] < (1 - ph) / .75 + j / .75 < spans[1]]; bake(q, "location", path, t0=spans[0], t1=min(spans[1], END), cuts=c_); vis([q], [spans])
    gush = x.runwater("gushw", (.10, .46, .62), (.80, .95, 1), .66, (3, 3, 1.4), (0, 0, -6), 2.4); fo = []
    for i in range(120 if not LITE else 60):
        q = i * 2.4; up, out = R.uniform(.45, 1.2), R.uniform(.12, .85); y0 = .04; P = [(.12 * math.cos(q) + out * math.cos(q) * u, y0 + .12 * abs(math.sin(q)) + out * math.sin(q) * u if False else y0 + .12 * math.sin(q) + out * math.sin(q) * u, 4 * up * u * (1 - u) * (1 if u < .5 else 1) - .02) for u in [z / 9 for z in range(10)]]; fo.append(k.tube(P, R.uniform(.004, .017), gush))
    fo.append(k.tube([(0, y0, -.05), (.01, y0, .3), (-.01, y0, .62)], .10, gush)); gu = k.group(fo, (VX, .02, -2.22), "fountain"); vis([gu], [(OP + .05, 59.5)]); dome = k.ball(1, (VX, 0, -2.15), gush, (.24, .24, .16)); vis([dome], [(A("thing") + .1, 1e9)]); bake(dome, "scale", lambda t: (.25 + .02 * math.sin(t * 13), .25 + .02 * math.sin(t * 11 + 1), .15 + .045 * math.sin(t * 17)), t0=73); [splash(A("thing") + .1 + i * .1, (VX, 0, -2.05), .34, 6, up=(2.4, 4.2), sound=False) for i in range(30)]; flash(vm, A("hole", 2), A("hole", 2, end=True) + .05)
    for t, s in ((OP + .05, .1), (OP + .3, 1.25), (58.7, 1.0), (59.4, .25)): k.key(gu, "scale", t, (.45 + .55 * s, .45 + .55 * s, s), "SINE")
    [splash(OP + .06 + i * .13, (VX, .05, -1.7 + .02 * i), .6, 14, up=(2.0, 5), sound=False) for i in range(12)]
    # mud that jams the lid
    lump = [k.rock(.27, 3, clodm), k.rock(.17, 5, clodm), k.rock(.14, 8, dirtm), k.rock(.2, 11, clodm)]; DT = A("dirt", 2)
    for i, (o, p) in enumerate(zip(lump, ((.02, -.05, .16), (.24, .1, .1), (-.2, .12, .12), (.1, -.24, .08)))): o.location = V((VX, 0, -2.2)) + V(p); vis([o], [(DT - .32 + i * .07, CUT1)]); x.fall(o, DT + i * .07, 4, .32, .03)
    k.sound("dirt", DT, 4); k.sound("thud", DT + .1, 2); [k.dust(DT + .05, (VX, -.1, -2.1), .7, "#8A6B4C", 9) for _ in range(2)]; [k.sound("metal", JM + i * .16, -6) for i in range(3)]
    for i in range(40): e = inst(clod, (0, 0, 0), 0, R.uniform(.3, 1.1)); a = R.uniform(0, 6.28); x.throw(e, DT + .02, (VX, .1, -2.05), (R.uniform(.2, 1.4) * math.cos(a), abs(R.uniform(.2, 1.4) * math.sin(a)), R.uniform(.5, 2)), lambda p, q: -2.24 if q > 0 else -30, (6, 5, 3), .9); vis([e], [(DT + .02, CUT1)])

    # ================================================================ house, lanai, lights
    stuc = k.mat("stucco", "#EBCFA6", .85, 0, 0, 0, 0, .35, 45); shing = x.island(k.tex("grey_roof_tiles", 1.8, tint=(1.15, .72, .52), bump=1, sat=.9).copy(), .85, 1.12); shut = k.mat("shutter", "#2C6E73", .5); winm = k.mat("winlit", "#33505C", .06, 0, 0, .8); wb_ = winm.node_tree.nodes["Principled BSDF"].inputs; wb_["Emission Color"].default_value = (1, .62, .26, 1); bulb = k.mat("bulb", "#FFE7B0", .3); bb = bulb.node_tree.nodes["Principled BSDF"].inputs; bb["Emission Color"].default_value = (1, .68, .30, 1)
    for s, v in ((wb_["Emission Strength"], .85), (bb["Emission Strength"], 14)):
        for t, q in ((0, 0), (NIGHT[0] - .1, 0), (NIGHT[0] + .3, 1), (POWER - .06, 1), (POWER, .15), (POWER + .08, .9), (POWER + .16, .1), (POWER + .24, .7), (POWER + .3, 0)): k.key(s, "default_value", t, v * q, "LINEAR")
    HX, HY, HW, HD, HZ = -1.0, 10.4, 8.6, 7.4, 2.9
    def house(live):
        g = glass if not live else winm; it = [((0, HD / 2, HZ / 2), (2 * HW, HD, HZ), 0), ((0, HD / 2, .12), (2 * HW + .1, HD + .1, .26), 5)]
        def win(cx, w_, h_, cz=1.65, sh=True): return [((cx, -.02, cz), (w_, .06, h_), 1)] + [((cx + s * w_ / 2, -.05, cz), (.09, .1, h_ + .1), 2) for s in (-1, 1)] + [((cx, -.05, cz + s * h_ / 2), (w_ + .2, .12, .1), 2) for s in (-1, 1)] + [((cx, -.06, cz), (.05, .05, h_), 2), ((cx, -.06, cz), (w_, .05, .05), 2)] + ([((cx + s * (w_ / 2 + .26), -.05, cz), (.38, .05, h_ + .05), 3) for s in (-1, 1)] if sh else [])
        it += win(-6.6, 1.5, 1.4) + win(4.6, 1.4, 1.4) + win(7.0, 1.4, 1.4); it += [((-2.9 + i * 1.25, -.03, 1.25), (1.2, .06, 2.3), 1) for i in range(4)] + [((-3.52 + i * 1.25, -.07, 1.25), (.08, .1, 2.4), 2) for i in range(5)] + [((-1.02, -.07, 2.45), (5.1, .12, .12), 2)] + [((s * (HW + .02), 2 + i * 2.6, 1.65), (.06, 1.3, 1.3), 1) for s in (-1, 1) for i in range(2)]
        it += [((a, -2.6, 1.35), (.24, .24, 2.6), 2) for a in (-4.6, -1.0, 2.6)] + [((-1.0, -1.35, 2.72), (7.8, 2.9, .16), 2), ((-1.0, -1.3, .05), (7.7, 2.7, .1), 5)]
        o = [boxes("house", it, [stuc, g, trim, shut, wood, conc], .008)]; e, z0, z1 = .55, HZ - .02, HZ + 1.95; a, b = HW + e, HD + e; r = HW - HD / 2 + .2; v = [(-a, -e, z0), (a, -e, z0), (a, b, z0), (-a, b, z0), (-r, HD / 2, z1), (r, HD / 2, z1)]; o += [x._bev(k.add("hroof", v, [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4), (3, 2, 1, 0)], shing), .03), boxes("gutter", [((0, -e - .04, z0 + .02), (2 * a + .1, .12, .14)), ((0, b + .04, z0 + .02), (2 * a + .1, .12, .14)), ((-a - .04, HD / 2, z0 + .02), (.12, b + e, .14)), ((a + .04, HD / 2, z0 + .02), (.12, b + e, .14))], trim, .01), k.cyl(.12, .7, (3.4, 2.4, z0 + 1.3), steel, .01, 16)]
        o += [boxes("ac", [((6.0, -.9, .45), (.85, .85, .8), 0), ((6.0, -.9, .9), (.8, .8, .05), 1)] + [((6.0, -1.33, .15 + i * .1), (.8, .02, .04), 1) for i in range(7)], [trim, dark], .02)]; return o
    k.group(house(True), (HX, HY, 0), "home"); HC = x.coll("neighbor", house(False))
    for a, b, r_, s in ((-27, 13, 14, 1.0), (24, 15, -10, 1.0), (-20, 36, 180, 1.05), (4, 40, 176, 1.0), (28, 38, 182, 1.05), (-46, 30, 60, 1.0), (47, 28, -50, 1.0)): inst(HC, (a, b, 0), r_, s)
    bl = [];
    for (a, b, c), (d, e, f) in (((-5.6, 7.75, 2.7), (-6.2, 3.7, 2.9)), ((1.6, 7.75, 2.7), (5.9, 3.9, 2.9)), ((-6.2, 3.7, 2.9), (5.9, 3.9, 2.9))):
        nn = 9 if abs(d - a) < 6 else 20; P = [(a + (d - a) * i / nn, b + (e - b) * i / nn, c + (f - c) * i / nn - .8 * 4 * (i / nn) * (1 - i / nn) * (.4 if nn < 10 else .8)) for i in range(nn + 1)]; k.tube(P, .012, black); bl += [k.ball(.055, (p[0], p[1], p[2] - .08), bulb) for p in P[1:-1]]
    [k.cyl(.045, 3.0, (a, b, 1.5), wood, .01, 12) for a, b in ((-6.2, 3.7), (5.9, 3.9))]
    for loc, en in (((-1, 7.4, 2.3), 130), ((-3.2, 3.6, 2.2), 70), ((3.2, 3.7, 2.2), 70)):
        d = bpy.data.lights.new("warm", "POINT"); d.color, d.shadow_soft_size = (1, .66, .34), .5; o = bpy.data.objects.new("warm", d); gm_.link(o); o.location = loc; [k.key(d, "energy", t, en * q, "LINEAR") for t, q in ((0, 0), (NIGHT[0] - .1, 0), (NIGHT[0] + .3, 1), (POWER - .06, 1), (POWER, .1), (POWER + .08, .9), (POWER + .16, .1), (POWER + .3, 0))]
    # power pole with the transformer that blows
    QX, QY = 9.2, 9.0; pw = k.tex("wood_planks", 1.3, tint=(1.0, .8, .62)); boxes("pole", [((QX, QY, 4.4), (.28, .28, 9), 0), ((QX, QY, 8.2), (2.4, .13, .15), 0), ((QX, QY, 7.3), (1.7, .13, .15), 0)] + [((QX + q_, QY, 8.38), (.09, .09, .22), 1) for q_ in (-1.05, -.45, .45, 1.05)], [pw, steel], .01); k.cyl(.27, .85, (QX - .42, QY - .1, 6.5), steel, .03, 24); k.cyl(.05, .3, (QX - .42, QY - .1, 7.05), dark, .01, 12); wr = []
    for q_ in (-1.05, -.45, .45, 1.05):
        for (a, b), (c, d) in (((QX + q_, QY), (QX + q_, 46)), ((QX + q_, QY), (QX + q_ + 3, -40))):
            if d > 0: wr += [((a + (c - a) * i / 10, b + (d - b) * i / 10, 8.5 - 4 * 1.5 * (i / 10) * (1 - i / 10)), (a + (c - a) * (i + 1) / 10, b + (d - b) * (i + 1) / 10, 8.5 - 4 * 1.5 * ((i + 1) / 10) * (1 - (i + 1) / 10)), .025) for i in range(10)]
    wr += [((QX - .4, QY, 6.9), (6.2, 11.0, 3.6), .03)]; beams("wires", wr, black); boxes("pole2", [((QX, 46, 4.4), (.28, .28, 9)), ((QX, 46, 8.2), (2.4, .13, .15))], pw)
    spk = k.mat("spark", "#FFD27A", .4, 0, 0, 0, 30); spo = [k.ball(.028, (0, 0, 0), spk) for _ in range(90 if not LITE else 40)]
    for i, o in enumerate(spo): t_ = POWER - .02 + (i % 3) * .14; a = R.uniform(0, 6.28); s = R.uniform(.5, 3.6); x.throw(o, t_, (QX - .42, QY - .3, 6.9), (s * math.cos(a), -abs(s * math.sin(a)), R.uniform(0, 4.5)), 0, (0, 0, 0), .95); vis([o], [(t_, t_ + .9)])
    d = bpy.data.lights.new("flashl", "POINT"); d.color, d.shadow_soft_size = (.75, .85, 1), .3; o = bpy.data.objects.new("flashl", d); gm_.link(o); o.location = (QX - .5, QY - .8, 6.8); [k.key(d, "energy", t, v, "LINEAR") for t, v in ((POWER - .06, 0), (POWER, 900), (POWER + .08, 100), (POWER + .16, 700), (POWER + .3, 0))]; k.sound("glass", POWER, 0); k.sound("impact", POWER, 2); k.sound("metal", POWER + .1, 1); k.dust(POWER + .02, (QX - .42, QY - .3, 6.9), 1.4, "#D8DCE2", 10)
    [k.key(led.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", t, v, "CONSTANT") for t, v in ((0, 2), (POWER, 0))]

    # ================================================================ fence, trees, yard things
    fb, ff = [], []
    for s in (-1, 1):
        for i in range(120): (fb if i < 76 else ff).append(((s * 13.6, .1 + i * .25 if i < 76 else -.15 - (i - 76) * .25, .92), (.035, .235, 1.75)))
        fb += [((s * 13.6, 9.5, z), (.06, 19, .1)) for z in (.12, 1.82)] + [((s * 13.6, i * 2.4 + .1, .98), (.13, .13, 1.96)) for i in range(8)]; ff += [((s * 13.6, -5.5, z), (.06, 11, .1)) for z in (.12, 1.82)] + [((s * 13.6, -i * 2.4 - .1, .98), (.13, .13, 1.96)) for i in range(5)]
    boxes("fence", fb, white); o = boxes("fencefront", ff, white); o.parent = FRONT; frontset = [yf, HF, o]
    def palm(seed, h, lean):
        r = random.Random(seed); pts = [(lean * (u ** 1.8), 0, h * u) for u in [i / 6 for i in range(7)]]; o = [k.tube(pts, .15, x.bark), k.ball(.24, (lean, 0, h), x.bark)] + [k.cyl(.165, .05, (lean * ((z + .5) / h) ** 1.8, 0, z + .5), x.bark, .01, 14) for z in [i * .42 for i in range(int((h - .7) / .42))]]; v, f = [], []; c = V((lean, 0, h + .1))
        for i in range(24):
            a = i * 2.4 + r.uniform(-.2, .2); up = r.uniform(-.25, 1.15); Lf = r.uniform(2.0, 2.7); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); pv = c
            for j in range(1, 19):
                u = j / 18; p = c + d * Lf * (u * math.cos(up * .7) + 0) + V((0, 0, Lf * (math.sin(up) * u - 1.0 * u * u))); ww = .62 * math.sin(min(1, u * 1.15 + .08) * math.pi) ** .7 * (1 - .3 * u)
                for sg in (-1, 1): n0 = len(v); tipp = p + s * sg * ww + (p - pv) * 1.6 - V((0, 0, ww * r.uniform(.35, .65))); wd = (p - pv) * .34; v += [tuple(p - wd), tuple(p + wd), tuple(tipp)]; f.append((n0, n0 + 1, n0 + 2))
                pv = p
        o.append(k.add("fronds", v, f, pm)); return x.coll(f"palm{seed}", o)
    x.leafmats(); pm = x.island(k.mat("palml", "#5B8A34", .5), .65, 1.35); PM = [palm(1, 6.2, 1.1), palm(2, 7.6, -.9), palm(3, 5.0, .5)]; OAK = [x.tree(s, 10.0, 4.6, 7500 if not LITE else 1800) for s in (31, 32, 33)]; BUSH = [x.tree(s, 1.4, .9, 800 if not LITE else 260) for s in (41, 42)]; swing = []
    for a, b, i, s in ((-10.6, 4.6, 0, 1.0), (-12.0, 8.6, 1, 1.0), (10.9, 5.6, 2, 1.05), (12.2, 8.0, 0, .95), (-9.4, 11.5, 2, .9), (17, 9, 1, 1.1), (-18, 6, 0, 1.1), (16.5, 22, 1, 1.2), (-15, 24, 0, 1.2), (3, 26, 1, 1.25)): swing.append(inst(PM[i], (a, b, 0), R.uniform(0, 360), s))
    for i, o in enumerate(swing): r0 = o.rotation_euler[2]; bake(o, "rotation_euler", lambda t, i=i, r0=r0: ((.018 + .05 * (NIGHT[0] < t < NIGHT[1])) * math.sin(t * 1.7 + i), (.014 + .05 * (NIGHT[0] < t < NIGHT[1])) * math.sin(t * 2.1 + i * 2), r0))
    for i in range(44 if not LITE else 26): a, b = R.uniform(-46, 46), R.uniform(24, 60); inst(OAK[i % 3], (a, b, 0), R.uniform(0, 360), R.uniform(.7, 1.15))
    for i in range(70 if not LITE else 36): a = R.uniform(.12, math.pi - .12); r_ = R.uniform(66, 80); inst(OAK[i % 3], (r_ * math.cos(a), r_ * math.sin(a), -1), R.uniform(0, 360), R.uniform(.9, 1.5))
    x.hills(92, 7, "#6E8C74", 3, base=9); wtw = [k.ball(1, (0, 0, 24), k.mat("tower", "#D7E4E6", .4), (5, 5, 3.4)), k.cyl(1.1, 22, (0, 0, 11), k.mats["tower"], .05, 20), k.cyl(5.05, .5, (0, 0, 23.4), blue, .05, 48)]; k.group(wtw, (-34, 86, 0), "watertower")
    k.add("far", [(-300, 60, -.4), (300, 60, -.4), (300, 400, -.4), (-300, 400, -.4)], [(0, 1, 2, 3)], k.mat("fargreen", "#5F7F4C", .95))
    for i in range(30): a = -13.0 if i % 2 else 13.0; b = 1.0 + (i // 2) * 1.15; inst(BUSH[i % 2], (a + R.uniform(-.2, .2), b, 0), R.uniform(0, 360), R.uniform(.7, 1.1))
    for i in range(18): a = R.choice((R.uniform(-9.4, -6.3), R.uniform(3.6, 7.4))); k.model(("shrub_04", "anthurium_botany_01", "shrub_02")[i % 3], (a, 9.7 + R.uniform(-.2, .2), 0), R.uniform(0, 360), R.uniform(.7, 1.1))
    [k.model("potted_plant_02", (a, 7.6, .1), a * 40, 1.25) for a in (-4.9, -1.6, 1.9)]; k.model("garden_hose_wall_mounted_01", (2.9, 10.3, 1.0), 0, 1.3)
    def lounger(loc, rot, col):
        g = k.group([boxes("lframe", [((s * .34, 0, .3), (.05, 1.95, .05)) for s in (-1, 1)] + [((s * .34, y, .15), (.05, .05, .3)) for s in (-1, 1) for y in (-.85, .3)], trim, .01), k.box((.66, 1.25, .09), (0, -.33, .36), col, .04), k.box((.66, .85, .09), (0, .62, .60), col, .04)], loc, "lounger"); g.children[2].rotation_euler[0] = RAD(38); g.rotation_euler[2] = RAD(rot); return g
    for loc, rot, c in (((-7.4, 3.6, .02), 62, blue), ((-7.9, 5.4, .02), 76, blue), ((7.6, 4.9, .02), -60, blue)): lounger(loc, rot, c)
    def umbrella(loc, s=1.0, cols=(red, white)):
        v = [(0, 0, 2.55)]; N = 16; v += [(1.35 * math.cos(i / N * math.tau), 1.35 * math.sin(i / N * math.tau), 2.02 - .06 * (i % 2)) for i in range(N)]; o = k.add("shade", v, [(0, i + 1, (i + 1) % N + 1) for i in range(N)]); [o.data.materials.append(c) for c in cols]; o.data.polygons.foreach_set("material_index", [i // 2 % 2 for i in range(N)]); g = k.group([o, k.cyl(.03, 2.6, (0, 0, 1.3), trim, .005, 12), k.ball(.05, (0, 0, 2.6), white)], loc, "umbrella"); g.scale = (s,) * 3; return g
    fdress = [lounger((-3.6, -4.9, .02), 200, blue), lounger((-1.9, -5.0, .02), 172, blue), umbrella((-2.75, -5.7, 0), 1.0, (yel, white)), k.group([k.box((.62, .4, .36), (0, 0, .2), red, .04), k.box((.64, .42, .09), (0, 0, .42), white, .03)], (-.9, -4.6, 0), "cooler"), k.model("potted_plant_02", (4.9, -4.3, 0), 0, 1.4), k.model("potted_plant_02", (-6.4, -4.2, 0), 70, 1.3)] + [inst(BUSH[i % 2], (-9 + i * 1.15 + R.uniform(-.2, .2), -8.6 + .5 * math.sin(i), 0), i * 50, R.uniform(.45, .7)) for i in range(17)] + [k.model(("shrub_04", "shrub_02")[i % 2], (-8.6 + i * 1.3, -7.7 + .5 * math.sin(i * 1.3), 0), i * 70, .9) for i in range(14)]
    for o in fdress: o.parent = FRONT
    vis(fdress, [(FR1, 1e9)]); umbrella((-8.6, 4.3, 0), 1.15); grl = k.group([k.ball(1, (0, 0, .9), black, (.36, .36, .28)), k.cyl(.37, .03, (0, 0, .9), steel, .005), k.box((.2, .04, .04), (0, -.33, 1.1), wood, .01)] + [k.cyl(.018, .8, (.22 * math.cos(a), .22 * math.sin(a), .4), steel, 0, 8) for a in (0, 2.1, 4.2)], (4.2, 6.8, 0), "grill"); lad = [k.tube([(-3.4 + s * .25, W + .55, .05), (-3.4 + s * .25, W + .5, .75), (-3.4 + s * .25, W + .1, .92), (-3.4 + s * .25, W - .16, .6), (-3.4 + s * .25, W - .16, -.7)], .026, chrome) for s in (-1, 1)] + [k.box((.5, .1, .03), (-3.4, W - .16, z), white, .008) for z in (-.3, -.6)]; vis(lad, [(35.8, 1e9)]); [setattr(o, "parent", P2) for o in lad]
    # lawn blades
    dens = 55 if LITE else 200; bc = bpy.data.collections.new("yardblades"); k.lib.children.link(bc); blade = k.grass_mat("yardblade", "#3E6A1C", "#7DAA38"); [k._blades(bc, 10 + i, 46, .07, .08, blade) for i in range(4)]
    def turf(name, xs, ys, keep, par=None, spans=None, seed=1):
        f, v = [], [];
        for a in xs:
            for b in ys:
                if keep(a + .25, b + .25): i = len(v); v += [(a, b, .004), (a + .5, b, .004), (a + .5, b + .5, .004), (a, b + .5, .004)]; f.append((i, i + 1, i + 2, i + 3))
        o = k.add(name, v, f, k.mat("under", "#3F5A1E", .95)); k.scatter(o, bc, dens, (.7, 1.25), seed, keep=False); o.parent = par
        if spans: vis([o], spans)
        return o
    pitz = lambda a, b: abs(a - PX) < 1.0 and 0 <= b < 1.0; rg = lambda a, b: [a + i * .5 for i in range(int((b - a) / .5))]
    turf("lawnb", rg(-13.5, 13.5), rg(0, 10), lambda a, b: dist(a, b) > 1.72 and not pitz(a, b) and not (-5.1 < a < 3.1 and b > 7.4)); turf("lawnp", rg(5.5, 8), rg(0, 1), lambda a, b: pitz(a, b) and dist(a, b) > 1.72, None, [(0, PIT0), (CUT1 + .3, 1e9)], 3); fl_ = turf("lawnf", rg(-11, 11), rg(-8 if LITE else -11, 0), lambda a, b: dist(a, b) > 1.72, FRONT, None, 2); frontset.append(fl_); vis(frontset, [(0, FR0), (FR1, 1e9)])
    lvs = x.coll("fallen", [k.add("fleaf", [(-.05, 0, 0), (0, -.025, .008), (.06, 0, 0), (0, .025, .008)], [(0, 1, 2, 3)], k.mat("fleafm", "#B98A3A", .7))])
    for i in range(110): a, b = R.uniform(-11, 11), R.uniform(0, 9); inst(lvs, (a, b, .075), R.uniform(0, 360), R.uniform(.8, 1.6)) if dist(a, b) > .5 else None

    # ================================================================ gnome, flamingo, ball, birds
    def gnome(loc, t, vel, spans, rest=.05, par=None):
        e = k.model("garden_gnome", loc, R.uniform(-20, 20), 1.9)
        if t is not None: x.throw(e, t, loc, vel, rest, (5, 3, 4), 2.0)
        e.parent = par; vis([e], spans); return e
    gnome((2.0, -3.1, .1), .18, (-1.9, -1.0, 5.6), [(0, CUT0)]); gnome((-2.5, 3.1, .06), None, 0, [(.0, UPS)]); gnome((-2.5, 3.1, .06), UPS + .04, (-1.0, .9, 6.2), [(UPS, 41.8)]); gnome((-1.9, 3.1, .06), None, 0, [(41.8, TOAST - .5)]); gnome((-1.9, 3.1, .06), TOAST - .5, (-1.6, -.9, 6.4), [(TOAST - .5, TRICK + 1)], lambda a, b: .05 if dist(a, b) > 0 else -1); gnome((-2.2, 3.1, .06), None, 0, [(TRICK + 1, 1e9)])
    pinkm = k.mat("pink", "#F2719A", .3, 0, 0, .5); FLM = k.group([k.tube([(.52 * math.cos(i / 28 * math.tau), .52 * math.sin(i / 28 * math.tau), .16) for i in range(29)], .19, pinkm), k.tube([(.55, 0, .25), (.78, 0, .55), (.62, 0, .95), (.78, 0, 1.22), (.98, 0, 1.12)], .1, pinkm), k.ball(.15, (.88, 0, 1.18), pinkm), k.tube([(.98, 0, 1.17), (1.12, 0, 1.12), (1.15, 0, 1.0)], .055, black), k.ball(.028, (.94, -.125, 1.24), black), k.ball(.028, (.94, .125, 1.24), black), k.ball(1, (-.62, 0, .34), pinkm, (.26, .22, .16))], (0, 0, 0), "flamingo"); FLM.scale = (1.15,) * 3
    fx = lambda t: -2.35 + .35 * math.sin(t * .7) + 3.55 * sm(CUT1 + .3, 73.2, t) * (t > CUT1); fy = lambda t: 1.15 + .18 * math.sin(t * .9) if t < CUT1 else .1 + .85 * sm(CUT1 + .5, 73, t) + .1 * math.sin(t * .9)
    def flp(t):
        if t < 2.0: return (-1.0 + 3.8 * t, 2.2 + 1.6 * t, .5 + 5.5 * t - 2.9 * t * t if t < 1.95 else .1)
        if t < 23.5: return (6.6, 5.4, .02)
        return (fx(t), fy(t), fl_z(fx(t), t) - .08)
    bake(FLM, "location", flp, cuts=(23.5, CUT1)); bake(FLM, "rotation_euler", lambda t: (.05 * math.sin(t * 2), 4 * t if t < 1.95 else .04 * math.sin(t * 1.7), 2.6 * min(t, 2) if t < 23.5 else -.5 + .25 * math.sin(t * .5)), cuts=(23.5,))
    ballm = [red, white, blue, yel]; bbm = bpy.data.meshes.new("beachball"); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=.32); bm.to_mesh(bbm); bm.free(); [bbm.materials.append(m) for m in ballm]; bbm.polygons.foreach_set("material_index", [int((math.atan2(p.center.y, p.center.x) + math.pi) / math.tau * 8) % 8 // 1 % 4 for p in bbm.polygons]); bbm.shade_smooth(); bb1 = bpy.data.objects.new("beachball", bbm); gm_.link(bb1); bx = lambda t: 1.6 + .3 * math.sin(t * .8) + (2.0 if t > CUT1 else 0); bake(bb1, "location", lambda t: (bx(t), 1.4 + (-.1 if t > CUT1 else 0) + .2 * math.sin(t), max(fl_z(bx(t), t), -D(bx(t))) + .24), t0=35, cuts=(CUT1,)); bake(bb1, "rotation_euler", lambda t: (t * .5, .4 * math.sin(t), t * .3), t0=35); vis([bb1], [(38.2, 41.9), (CUT1, 1e9)]); bb2 = bpy.data.objects.new("beachball2", bbm); gm_.link(bb2); x.throw(bb2, .08, (3.4, 2.6, .5), (2.4, 1.0, 6.0), .32, (4, 3, 2), 2.0, 9.8, .6)
    wing = k.mat("bird", "#F1F1EE", .8)
    for i in range(10):
        p = k.add("body", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fw, ph0 = R.uniform(8, 11), R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.65*sin(frame/30*{fw:.2f}+{ph0:.2f})+{s}*.1"
        r0, hh, w0, a0 = R.uniform(12, 26), R.uniform(8, 14), R.uniform(.2, .34), R.uniform(0, 6); bake(p, "location", lambda t, r0=r0, hh=hh, w0=w0, a0=a0: (r0 * math.cos(w0 * t + a0), 16 + r0 * math.sin(w0 * t + a0), hh + math.sin(t + a0))); bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (.8,) * 3

    # ================================================================ the builder and his tools
    J = k.builder((0, 0, 0)); EL = J["elbowR"]; plug = k.group([k.cyl(.42, .22, (0, 0, .1), k.mat("rubber", "#D9471F", .45, 0, 0, .4), .05, 40), k.cyl(.5, .08, (0, 0, .24), k.mats["rubber"], .03, 40), k.tube([(.13 * math.cos(i / 16 * math.tau), 0, .4 + .13 * math.sin(i / 16 * math.tau)) for i in range(17)], .03, chrome)], (0, -.05, 1.98), "plug"); plug.parent = J["root"]; vis([plug], [(2.45, 4.32)]); k.sound("pop", A("drain") - .05, 4)
    def tool(objs, spans, loc=(0, -.02, -.3)): g = k.group(objs, loc, "tool"); g.parent = EL; vis([g], spans); return g
    noz = tool([k.cyl(.05, .7, (0, 0, -.3), steel, .01, 16), k.cyl(.075, .16, (0, 0, -.62), yel, .01, 16), k.cyl(.07, .2, (0, 0, .02), dark, .02, 16)], [(SP0 - .3, 22.6)]); hz = k.tube([(-4.4, .9, -.35), (-4.9, 1.2, .3), (-5.6, 1.9, .16), (-7, 2.8, .1), (-10, 3.6, .1)], .07, dark); vis([hz], [(SP0 - .3, 22.6)])
    tool([k.box((.34, .13, .015), (0, 0, -.12), steel, .003), k.cyl(.018, .16, (0, 0, -.03), wood, .004, 10)], [(TW0 - .3, 30.0)]); bucket = tool([k.cyl(.17, .3, (0, 0, -.18), steel, .015, 24), k.cyl(.15, .02, (0, 0, -.33), wm[0], 0, 24)], [(30.05, 31.75)]); pr_ = tool([k.box((.3, .02, .03), (0, 0, -.1), red, .005)], [(17.7, 20.1)])
    gh = tool([k.cyl(.045, .5, (0, 0, -.2), k.mat("greenhose", "#3C8A3F", .4), .01, 14), k.cyl(.06, .12, (0, 0, -.45), vmb, .01, 14)], [(35.6, 39.55)]); hz2 = k.tube([(-4.75, 1.35, .75), (-5.2, 1.5, .1), (-6.4, 2.4, .06), (-6.8, 5, .06), (-4, 8.8, .06), (2.9, 10.1, .9)], .035, k.mats["greenhose"]); vis([hz2], [(35.6, 41.9)])
    umb = umbrella((0, -.05, 0), .52, (yel, white)); umb.parent = EL; umb.rotation_euler = (math.pi, 0, 0); umb.location = (0, -.03, .15); vis([umb], [(NIGHT[0] + .05, TOAST - .5), (66.72, CUT1)])
    base1, base2 = (lambda a, b, z=0: (lambda t: (a, b, l1(t) - math.sin(r1(t)) * a + z))), (lambda a, b, z=0: (lambda t: (a, b, l2(t) - math.sin(r2(t)) * a + z))); fix = lambda a, b, z=.05: (lambda t: (a, b, z))
    def fly1(t):
        u = max(0, t - GOOD - .02); T = 1.05; q = min(1, u / T); return (5.2 + 1.3 * q, -.7 + 3.5 * q, .06 + 4 * 2.6 * q * (1 - q))
    def pop3(t): u = max(0, t - (TOAST - .45)); q = min(1, u / 1.1); z = l2(t) - math.sin(r2(t)) * -.6 - D(-.6) + .04; return (-.6, .95, z + 4 * 1.5 * q * (1 - q))
    sch = [(0, 2.45, base1(1.5, -(W + .16), .07), 42), (2.45, 4.32, base1(1.9, .15, -D(1.9)), 0), (4.32, 7.45, lambda t: (5.2, -.7, .06) if t < GOOD + .02 else fly1(t), -80), (7.45, 13.3, base1(-2.4, 1.0, -1.0), 0), (13.3, 17.72, fix(6.0, 1.9), -15), (17.72, 20.1, fix(-1.1, 1.15, -1.23), 60), (20.1, 22.62, lambda t: (max(-3.4, -4.6 + 9.4 * (t - SP0) / (SP1 + .25 - SP0) - 2.0) if t < SP1 + .2 else 2.4, .85, -D(max(-3.4, -4.6 + 9.4 * (min(t, SP1 + .2) - SP0) / (SP1 + .25 - SP0) - 2.0)) - .02), 80), (22.62, 24.2, fix(-5.35, 1.5), -55), (24.2, 27.45, fix(5.35, 1.35), 10), (27.45, 30.03, fix(2.3, 1.05, -2.27), 105), (30.03, 31.8, fix(2.2, 2.72, .1), 0), (31.8, 35.55, base2(-1.0, 1.15, -.96), 0), (35.55, 39.55, fix(-5.05, 1.25), 88), (39.55, 42.0, fix(-5.15, 1.3), 70), (42.0, 46.78, fix(8.1, .95), -80), (46.78, 50.75, lambda t: base2(-.6, .95, -D(-.6) + .04)(t) if t < TOAST - .45 else pop3(t), 0),
           (50.75, 54.15, lambda t: (VX + .05, .62, -2.27), 0), (54.15, 59.4, fix(4.0, 1.5, -2.27), -40), (59.4, 64.1, fix(5.35, 1.3), -20), (64.1, 66.7, fix(3.95, 1.55, -2.27), -35), (66.7, CUT1 + .02, fix(4.95, 1.35, .1), -10), (CUT1 + .02, 99, lambda t: (fx(t) - .05, fy(t), fl_z(fx(t), t) - .42), 0)]
    Bp = lambda t: next(q for q in sch if q[0] <= t < q[1]); cuts = [q[0] for q in sch if q[0] > 0]; bake(J["root"], "location", lambda t: tuple(Bp(t)[2](t)), cuts); spin3 = lambda t: 360 * sm(TOAST - .4, TOAST + .5, t)
    bake(J["root"], "rotation_euler", lambda t: (RAD(-360 * sm(GOOD + .05, GOOD + .95, t)) if 4.4 < t < 7.4 else 0, 0, RAD(Bp(t)[3] + (spin3(t) if 46.8 < t < 50.7 else 0))), cuts)
    REST, CH, HD = x.REST, x.CHEER, x.HEAD
    def side(p): return {n: (v[0], -v[1]) if n[:3] == "arm" and isinstance(v, tuple) and abs(v[0]) < 90 and abs(v[1]) >= 20 else v for n, v in p.items()}
    stand = lambda t, **p: k.pose(J, t, .03, **side({**REST, **p})); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **side(p))
    stand(0, armR=(-100, -75), armL=(-100, 75), legL=-20, legR=15); [P_(.05 + i * .2, .19, armR=(-120, -70 - 35 * (-1) ** i), armL=(-120, 70 - 35 * (-1) ** i), body=(10 * (-1) ** i, 8 * (-1) ** i), legL=-25 * (i % 2), legR=-25 * ((i + 1) % 2)) for i in range(12)]
    stand(2.46, armR=(-30, -20), armL=(-30, 20)); P_(3.45, .2, armR=(-172, -8), armL=(-172, 8), head=(-10, 0)); P_(4.0, .2, body=(0, 12)); stand(4.33, armR=(-75, -12), armL=(-75, 12), body=(20, 0), legL=-15, legR=20); [P_(SHOVE + i * .15, .14, body=(24 + 9 * (-1) ** i, 0), elbowR=-20 - 14 * (-1) ** i, elbowL=-20 - 14 * (-1) ** i) for i in range(9)]; P_(GOOD, .1, **{**REST, "armR": (-150, -60), "armL": (-150, 60), "legL": (-10, 25), "legR": (-10, -25)}); P_(7.0, .25, legL=-80, legR=-80, armR=(-20, -50), armL=(-20, 50))
    stand(7.46, armR=(-10, -60), armL=(-10, 60), head=(25, 0)); [P_(8.8 + i * .3, .28, head=(20, 25 * (-1) ** i), body=(4 * (-1) ** i, 0), armR=(-15, -60 - 12 * (-1) ** i), armL=(-15, 60 - 12 * (-1) ** i)) for i in range(12)]; P_(A("boat") + .1, .15, **{**REST, "armR": (-140, -22), "elbowR": -95})
    stand(13.31, **HD); P_(14.6, .2, **{**REST, "armR": (-150, -50), "armL": (-150, 50), "head": (-20, 0)}); P_(15.7, .2, **{**REST, **HD}); P_(16.5, .2, **REST); P_(16.9, .2, armR=(-70, -15), elbowR=-20)
    stand(17.73, armR=(-70, -10), armL=(-70, 10), body=(26, 0), legL=-25, kneeL=35); [P_(17.85 + i * .19, .18, armR=(-70 - 25 * (i % 2), -10), elbowR=-30 * ((i + 1) % 2), body=(26, 7 * (-1) ** i)) for i in range(11)]; stand(20.11, armR=(-68, -4), armL=(-60, 4), elbowL=-30, body=(8, 0)); [P_(20.2 + i * .17, .16, armR=(-60 - 14 * (-1) ** i, -4), body=(8, 14 * (-1) ** i)) for i in range(8)]; P_(21.75, .2, **{**REST, **CH})
    stand(22.63, armR=(-60, -10)); P_(TN - .05, .12, **{**REST, "armR": (-150, -45), "armL": (-150, 45), "body": (-12, 0)}); stand(24.21, armR=(-40, -20), armL=(-40, 20), elbowR=-110, elbowL=-110); P_(LK, .2, **{**REST, **HD}); [P_(25.8 + i * .2, .19, body=(6 * (-1) ** i, 8 * (-1) ** i)) for i in range(8)]
    stand(27.46, armR=(-95, -10), body=(8, 0)); [P_(27.6 + i * .24, .23, armR=(-95 - 32 * math.cos(i * 1.57), -10 + 30 * math.sin(i * 1.57)), body=(8, 10 * math.sin(i * 1.57))) for i in range(10)]; stand(30.04, armR=(-85, -5), body=(6, 0)); P_(30.3, .25, elbowR=70, body=(18, 0)); P_(31.3, .2, **{**REST, **CH})
    stand(31.81, armR=(-10, -30), armL=(-10, 30)); P_(33.4, .2, head=(30, 30)); P_(UPS - .05, .12, **{**REST, "armR": (-160, -55), "armL": (-160, 55), "legL": (-20, 15), "legR": (-20, -15)}); [P_(34.7 + i * .15, .14, armR=(-150, -60 + 25 * (-1) ** i), armL=(-150, 60 + 25 * (-1) ** i), body=(10 * (-1) ** i, 6)) for i in range(5)]
    stand(35.56, armR=(-78, -4), armL=(-60, 6), elbowL=-30, body=(5, 0)); [P_(36 + i * .3, .28, armR=(-78 + 7 * (-1) ** i, -4), body=(5, 9 * (-1) ** i)) for i in range(11)]; stand(39.56, armR=(-10, -20)); P_(40.0, .2, armR=(-120, -10), elbowR=-115, body=(-10, 0), head=(-6, 25)); P_(41.1, .2, **{**REST, "armR": (-20, -55), "armL": (-20, 55), "head": (24, 0)})
    stand(42.01, **HD); P_(43.6, .2, **{**REST, "body": (22, 0), "head": (20, 0)}); P_(45.0, .15, **{**REST, "armR": (-80, -15)}); P_(PU + .25, .2, **{**REST, **CH}); x.wave(J, 45.8, 3, .3)
    stand(46.79, armR=(-120, -12), elbowR=-40, head=(-12, 0)); [P_(47.2 + i * .3, .28, head=(-14, 26 * (-1) ** i)) for i in range(3)]; P_(POWER + .05, .12, head=(-4, 50), body=(0, 20)); P_(49.0, .15, head=(24, 0), body=(12, 0)); P_(TOAST - .55, .12, **{**REST, "armR": (-165, -40), "armL": (-165, 40), "legL": (-30, 25), "legR": (20, -25)}); [P_(49.7 + i * .16, .15, armR=(-150, -60 + 25 * (-1) ** i), armL=(-150, 60 + 25 * (-1) ** i), legL=-35 * (i % 2), legR=-35 * ((i + 1) % 2)) for i in range(6)]
    stand(50.76, armR=(-92, -28), armL=(-92, 28), body=(10, 0)); [P_(51.6 + i * .11, .1, body=(10 + 3 * (-1) ** i, 3 * (-1) ** i)) for i in range(11)]; P_(53.0, .3, **{**REST, "armR": (-130, -28), "armL": (-130, 28), "body": (-4, 0)}); stand(54.16, armR=(-40, -10), body=(12, 0), head=(24, 0)); P_(VT + .1, .2, **{**REST, **CH}); P_(56.2, .2, **{**REST, "head": (28, 0), "body": (12, 0)}); P_(OP + .05, .12, **{**REST, "armR": (-130, -50), "armL": (-130, 50), "body": (-12, 0)})
    stand(59.41, head=(20, 0)); P_(SH + .1, .2, **{**REST, **CH}); x.wave(J, 61.8, 6, .3); stand(64.11, head=(20, 0), armR=(-60, -10), elbowR=-110); P_(DT + .05, .15, **{**REST, "armR": (-110, -45), "armL": (-110, 45), "body": (-10, 0)}); P_(66.2, .2, **{**REST, **HD}); stand(66.71, armR=(-120, -12), elbowR=-40); [P_(67.0 + i * .2, .19, head=(4, 34 * (-1) ** i), armL=(-95, 24 + 22 * (-1) ** i)) for i in range(10)]
    SIT = dict(legL=-86, legR=-86, kneeL=20, kneeR=20, body=(-14, 0)); stand(CUT1 + .03, **SIT, armR=(-160, -30), armL=(-20, 35)); [P_(69.4 + i * .32, .3, armR=(-165, -38 if i % 2 else -8)) for i in range(9)]; P_(72.5, .2, armR=(-20, -35)); P_(73.2, .3, head=(28, 20), body=(8, 0))

    # ================================================================ camera
    k.fly([
        (0, (6.0, -5.3, .8), (1.1, -.7, 1.2), 24, "cut", -6), (.95, (3.4, -8.8, 2.5), (.6, -.6, .75), 24, 1.25), (2.3, (3.0, -4.9, 4.4), (1.8, .5, -.75), 25, 1.1), (4.0, (4.3, -5.9, 1.9), (4.1, -.6, .95), 25, 1.1), (5.7, (2.9, -6.4, 1.3), (4.7, .4, 1.6), 24, 1.0), (7.25, (-1.6, -10.6, 2.4), (.1, 0, -.5), 24, 1.2),
        (8.75, (2.9, -6.9, -.9), (1.7, 0, -1.4), 25, 1.3), (10.6, (-.4, -11.4, 1.2), (-.2, 0, .5), 24, 1.2), (12.1, (-3.8, -10.0, 2.6), (.0, .6, 1.7), 24, 1.1), (13.9, (4.7, -11.0, 2.8), (4.1, .8, 1.3), 24, 1.3), (15.9, (-2.6, -8.6, 5.0), (.3, 1.0, -1.0), 24, 1.3), (18.0, (1.3, -6.6, .7), (.7, .9, -1.2), 25, 1.2),
        (19.7, (-2.0, -6.4, .8), lambda t: V((max(-2.3, min(.6, -4.6 + 9.4 * (t - SP0) / (SP1 + .25 - SP0))), .8, -.9)), 25, 1.1), (21.2, (2.6, -9.6, 2.1), (.2, .5, -.9), 24, 1.2), (22.75, (-4.6, -6.6, 1.3), (-6.4, 1.0, 1.0), 25, 1.0), (24.05, (3.3, -2.4, -1.9), (3.9, 0, -2.25), 27, 1.1), (25.6, (2.9, -8.2, -.3), (1.3, 0, -1.5), 24, 1.1), (27.35, (1.0, -4.6, -.6), (2.6, .9, -1.35), 25, 1.2),
        (28.35, (4.0, -2.5, -.6), (4.62, 0, -1.0), 27, 1.0), (29.9, (1.9, -7.6, 1.3), (1.4, 1.0, -.8), 24, 1.2), (31.8, (-2.8, -8.6, -1.2), (-.6, 0, -1.3), 24, 1.3), (33.9, (2.6, -8.4, 1.1), (.4, .4, .1), 24, 1.0), (35.5, (-3.0, -7.4, 2.9), (-2.2, 1.0, .1), 24, 1.2), (36.85, (.6, -11.4, 2.4), (.5, .6, .4), 24, 1.2),
        (39.3, (-2.4, -7.6, 4.4), (-1.3, 1.0, -.5), 24, 1.3), (41.75, (5.4, -8.2, 1.3), (6.5, .3, -.6), 24, 1.3), (43.55, (7.0, -4.9, .3), (6.6, .1, -1.0), 25, 1.1), (45.05, (4.6, -10.4, .4), (5.4, 0, -.9), 24, 1.2), (46.65, (-1.4, -10.4, 2.6), (-.4, 3, .6), 24, 1.2), (47.85, (4.4, -4.4, 3.6), (6.6, 9, 4.3), 24, 1.1), (49.0, (-2.6, -9.0, 1.1), (-.3, .6, .7), 24, 1.0),
        (50.7, (2.0, -5.0, -.7), (2.9, .4, -1.45), 25, 1.3, 9), (54.0, (2.3, -2.7, -1.6), (3.0, 0, -2.3), 26, 1.1), (55.75, (3.8, -3.6, -3.0), (3.0, 0, -2.85), 26, 1.2, 9), (57.35, (4.2, -3.5, -1.3), (3.05, 0, -1.95), 25, 1.1), (59.35, (.8, -8.4, .6), (1.6, 0, -1.0), 24, 1.3), (60.9, (2.2, -3.0, -1.7), (3.0, 0, -2.3), 26, 1.3), (62.45, (4.1, -2.5, -2.5), (3.0, 0, -2.45), 26, 1.3, 8),
        (63.8, (2.6, -5.0, -.9), (3.1, .4, -1.7), 25, 1.2), (65.35, (3.6, -2.5, -1.6), (3.0, 0, -2.2), 26, 1.0), (66.65, (2.8, -8.0, 1.7), (3.4, 1, .2), 24, 1.2), (68.75, (6.0, -12.2, 7.6), (-.3, 1.2, -.3), 24, 1.4), (70.6, (-3.6, -9.0, 4.4), (-.3, .8, .1), 24, 1.5), (72.3, (.4, -3.6, 3.0), (2.6, .5, -1.1), 24, 1.4), (74.0, (2.0, -1.85, .35), (2.85, .3, -1.75), 24, 1.4)])
