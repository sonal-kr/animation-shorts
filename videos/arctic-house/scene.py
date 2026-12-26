"""Arctic house on permafrost. One lot, cut open at y=0 through the front of the house.
Front half of the world (ground, front wall, steps) is swapped in and out on hard cuts.
H carries the house (sinks, tilts, is lifted), GL carries everything lying on the ground (it swells when it freezes)."""
import bmesh, bpy, functools, math, random
from mathutils import Euler, Matrix, Vector, noise

SX = (-2.55, -.85, .85, 2.55)          # stilts
FLOOR, CEIL = .36, 2.86
EX, EZ, RZ = 3.42, 2.70, 5.05          # eave and ridge


def build(k):
    A = functools.lru_cache(None)(k.at)
    R = random.Random(33)
    END = k.words[-1]["e"] + .7
    LAST = math.ceil(END * k.fps) + 2

    # ------------------------------------------------------------ helpers
    def vis(objs, spans):
        for o in objs:
            for q in [o, *o.children_recursive]:
                q.hide_render = not any(a <= 0 for a, _ in spans); q.keyframe_insert("hide_render", frame=1)
                for a, b in spans:
                    if a > 0: q.hide_render = False; q.keyframe_insert("hide_render", frame=round(k.f(a)))
                    if b < END: q.hide_render = True; q.keyframe_insert("hide_render", frame=round(k.f(b)))
    def coll(name, objs):
        c = bpy.data.collections.new(name); k.lib.children.link(c)
        for o in objs:
            for u in list(o.users_collection): u.objects.unlink(o)
            c.objects.link(o)
        return c
    def inst(c, loc=(0, 0, 0), rot=0, scale=1.0, parent=None):
        e = bpy.data.objects.new(c.name, None); e.instance_type, e.instance_collection = "COLLECTION", c
        k.s.collection.objects.link(e); e.location, e.rotation_euler = loc, (0, 0, math.radians(rot)); e.scale = (scale,) * 3; e.parent = parent; return e
    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); k.s.collection.objects.link(e); e.location = loc; e.parent = parent; return e
    def par(objs, p):
        for o in objs:
            if o.parent is None: o.parent = p
        return objs
    def island(m, lo=.8, hi=1.15):
        n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]
        geo, mr, hs = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeHueSaturation")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
        if b.links: l.new(b.links[0].from_socket, hs.inputs["Color"])
        else: hs.inputs["Color"].default_value = b.default_value
        l.new(geo.outputs["Random Per Island"], mr.inputs["Value"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b); return m
    def flash(m, t0, t1):
        n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket
        y, mx = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeMixShader"); col = (1.0, .66, .01, 1)
        y.inputs["Base Color"].default_value = col; y.inputs["Emission Color"].default_value = col; y.inputs["Emission Strength"].default_value = .25
        l.new(src, mx.inputs[1]); l.new(y.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); s = mx.inputs[0]
        for t, v in ((t0 - .1, 0), (t0, 1), (t1, 1), (t1 + .25, 0)): s.default_value = v; s.keyframe_insert("default_value", frame=k.f(t))
    def boxes(name, items, mats, bevel=0):
        v, f, mi = [], [], []
        for it in items:
            (x, y, z), (a, b, c) = it[0], it[1]; i = len(v); a, b, c = a / 2, b / 2, c / 2
            v += [(x - a, y - b, z - c), (x + a, y - b, z - c), (x + a, y + b, z - c), (x - a, y + b, z - c), (x - a, y - b, z + c), (x + a, y - b, z + c), (x + a, y + b, z + c), (x - a, y + b, z + c)]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]; mi += [it[2] if len(it) > 2 else 0] * 6
        o = k.add(name, v, f)
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]): o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", mi)
        if bevel: m = o.modifiers.new("bevel", "BEVEL"); m.width, m.segments = bevel, 2
        return o
    def beams(name, segs, mat, bevel=0):
        v, f = [], []
        for s in segs:
            p, q, w = Vector(s[0]), Vector(s[1]), s[2] / 2; h = (s[3] if len(s) > 3 else s[2]) / 2; d = (q - p).normalized()
            up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0)); a = d.cross(up).normalized(); b = a.cross(d); i = len(v)
            for c in (p, q): v += [tuple(c + a * x * w + b * y * h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
        o = k.add(name, v, f, mat)
        if bevel: m = o.modifiers.new("bevel", "BEVEL"); m.width, m.segments = bevel, 2
        return o
    def normals(o):
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); return o
    def ext(name, poly, y0, y1, mat, bevel=0):
        """Profile in x/z, pulled along y."""
        n = len(poly); v = [(x, y0, z) for x, z in poly] + [(x, y1, z) for x, z in poly]
        o = normals(k.add(name, v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], mat))
        if bevel: m = o.modifiers.new("bevel", "BEVEL"); m.width, m.segments = bevel, 3
        return o
    def lathe(name, prof, mat, S=40, sy=1.0, a0=0.0, a1=math.tau):
        """prof: (radius, z). a0..a1 other than a full turn gives an open, sliced part."""
        full = a1 - a0 > 6.28; C = S if full else S + 1; v = [(r * math.cos(a0 + (a1 - a0) * j / S), sy * r * math.sin(a0 + (a1 - a0) * j / S), z) for r, z in prof for j in range(C)]
        f = [(i * C + j, i * C + (j + 1) % C, (i + 1) * C + (j + 1) % C, (i + 1) * C + j) for i in range(len(prof) - 1) for j in range(S)]; o = k.add(name, v, f, mat, True); o.data.set_sharp_from_angle(angle=.7); return o
    def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
    def track(*keys):
        def fn(t):
            if t <= keys[0][0]: return keys[0][1]
            for (a, x), (b, y) in zip(keys, keys[1:]):
                if t < b: return x + (y - x) * ease((t - a) / max(b - a, 1e-6))
            return keys[-1][1]
        fn.keys = keys; return fn
    def bake(o, prop, fn, cuts=()):
        val = fn(0); setattr(o, prop, val); o.keyframe_insert(prop, frame=1); cuts = [*cuts, INS0, DRILL0, UTI0]; at = {round(k.f(c)): c for c in cuts}
        T = lambda f: max((f - 1) / k.fps, at[f] + 1e-4) if f in at else min((f - 1) / k.fps, at[f + 1] - .0345) if f + 1 in at else (f - 1) / k.fps  # old value before a cut, new value after it
        vals = [fn(T(f)) for f in range(1, LAST + 1)]; cf = [round(k.f(c)) - 1 for c in cuts]
        for fc in o.animation_data.action.fcurves:
            if fc.data_path != prop: continue
            i = fc.array_index; pts = fc.keyframe_points; pts.add(LAST - 1); co = []
            for f in range(LAST): v = vals[f]; co += [f + 1, v[i] if hasattr(v, "__len__") else v]
            pts.foreach_set("co", co); pts.foreach_set("interpolation", [1] * LAST)
            for c in cf:
                if 0 < c <= LAST: pts[c - 1].interpolation = "CONSTANT"
            fc.update()
    def feed(sock, tr):
        for t, v in tr.keys: k.key(sock, "default_value", t, v, "SINE", "EASE_IN_OUT")
    def fall(o, t, h=5, time=.3):
        x, y, z = o.location
        k.key(o, "location", t - time, (x, y, z + h), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, z), "QUAD", "EASE_OUT")
        k.key(o, "location", t + .08, (x, y, z + .05), "QUAD", "EASE_IN"); k.key(o, "location", t + .16, (x, y, z))
    def fly(o, t, off, time=.3):
        x, y, z = o.location
        k.key(o, "location", t - time, (x + off[0], y + off[1], z + off[2]), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, z), "QUAD", "EASE_OUT")
        k.key(o, "location", t + .07, (x + off[0] * .012, y + off[1] * .012, z + off[2] * .012)); k.key(o, "location", t + .15, (x, y, z))

    # ------------------------------------------------------------ the important moments
    CUT1 = A("But") - .05                                  # world is cut open
    INS0 = A("So") - .05
    LIFT = A("So", 2) - .05
    STEP0, DRILL0 = A("Now", 3) - .05, A("So", 3) - .05
    PLACE = A("place")
    TOI0, BUR0, UTI0 = A("Only", 3) - .05, A("But", 4) - .05, A("So", 4) - .05
    FRONT = [(0, CUT1), (STEP0, DRILL0), (TOI0, BUR0), (UTI0, 1e9)]
    SEC0, SEC1 = A("At") - .02, TOI0                      # the first tube is shown sliced open
    ON = A("stilts") + .1
    JA, JB = A("drags"), A("up", 2) + .12

    S = track((0, 1), (A("few") - .12, 1), (A("few") + .2, 0), (A("summers") + .1, 0), (A("summers") + .3, .9), (A("later") + .02, 0), (A("Now", 2) - .1, 0), (A("freezing") + .35, 1), (A("all") - .05, 1), (A("summer") + .1, 0), (A("winter", 2) - .15, 0), (A("chill") + .1, 1))
    FRZ = track((0, 1), (A("melts"), 1), (A("few"), .25), (A("later"), 0), (A("freezes") - .05, 0), (A("swells"), 1), (A("all") - .05, 1), (A("summer") + .1, 0), (A("chill") + .1, 0), (A("ground", 3) + .3, 1))
    ACT = track((0, 1.0), (A("getting") - .1, 1.0), (A("warmer") + .45, 2.7), (A("chill"), 2.7), (A("deeper") + .4, 1.7), (A("liquid"), 1.7), (A("thermosyphon", end=True), .85))
    BR = track((0, 0), (A("melts") - .1, 0), (A("few"), .5), (A("floor"), 1.2), (INS0 - .04, 1.2), (INS0, .4), (A("only"), .4), (A("slowly", end=True), .95), (A("carries"), .95), (A("away") + .5, 0))
    PB = track((0, 0), (A("melts", 2) - .1, 0), (A("again") + .2, .85), (UTI0 - .04, .85), (UTI0, 0))
    LG = track((0, 0), (A("swells") - .1, 0), (A("and", 3) + .1, .2), (A("all"), .2), (A("summer") + .2, 0))     # swelling ground
    UPZ = 14.0
    hz = track((0, .02), (A("few"), .02), (A("floor"), -.42), (INS0 - .034, -.42), (INS0, .02), (A("slows"), 0), (A("Now") + .1, -.08), (A("slowly", end=True), -.62), (A("lift"), -.68), (A("house", 2), 1.75), (A("onto") + .1, 1.75), (ON, 1.0),
               (JA, 1.0), (JA + .5, 1.32), (A("stilts", 2) + .1, 1.36), (JB, 1.75), (DRILL0 - .034, 1.75), (DRILL0, UPZ), (PLACE - .42, UPZ), (PLACE - .4, 9.0), (PLACE, 1.0))
    def hzf(t):
        if PLACE - .4 <= t < PLACE: u = (t - PLACE + .4) / .4; return 9.0 - 8.0 * u * u
        if t < A("build") + .06: u = max(0, min(1, (t + .12) / (A("build") + .18))); return .02 + 4.2 * (1 - u * u)
        if PLACE <= t < PLACE + .2: return 1.0 + .05 * math.sin((t - PLACE) / .2 * math.pi)
        return hz(t)
    tl = track((0, 0), (A("few"), 0), (A("later"), 4), (A("floor"), 9), (INS0 - .034, 9), (INS0, 0), (A("Now"), 0), (A("slowly", end=True), -1.6), (A("lift"), -1.6), (A("house", 2), 0), (JA, 0), (JA + .5, -2.4), (A("stilts", 2) + .1, -2.0), (JB, -4.2), (DRILL0 - .034, -4.2), (DRILL0, 0),
               (A("getting"), 0), (A("warmer") + .4, 1.8), (A("chill"), 1.8), (A("deeper"), 0), (A("melts", 2) + .2, 0), (A("again") + .2, 3.2), (UTI0 - .034, 3.2), (UTI0, 0))
    HC = [INS0, DRILL0, UTI0]
    def tilt(t): return math.radians(tl(t))
    H, GL = empty("H"), empty("GL")
    bake(H, "location", lambda t: (0, 0, hzf(t)), HC); bake(H, "rotation_euler", lambda t: (0, tilt(t), 0), HC); bake(GL, "location", lambda t: (0, 0, LG(t)))
    def hw(t, p): return Matrix.Translation((0, 0, hzf(t))) @ Matrix.Rotation(tilt(t), 4, "Y") @ Vector(p)

    # ------------------------------------------------------------ light and weather
    k.sky(elev=44, azim=-48, turn=150)
    n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; l.new(env.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0]); TI, ST, sun = tint.inputs[7], bg.inputs[1], k.sun
    LOOK = {"win": (3.05, (1, .9, .78), (.93, .98, 1.06, 1), .82), "sum": (4.3, (1, .92, .78), (1, 1, 1, 1), .95), "hot": (5.6, (1, .8, .5), (1.2, 1.02, .8, 1), 1.0), "dark": (.8, (.7, .8, 1), (.5, .6, .85, 1), .45), "blow": (1.9, (.86, .93, 1), (.74, .84, .98, 1), .8)}
    def look(t, name, interp="SINE"):
        for o, p, v in zip((sun.data, sun.data, TI, ST), ("energy", "color", "default_value", "default_value"), LOOK[name]): k.key(o, p, t, v, interp)
    look(0, "win"); look(A("few") - .1, "win"); look(A("few") + .15, "sum"); look(A("summers") + .1, "dark"); look(A("later"), "sum"); look(A("Now", 2) - .1, "sum"); look(A("wind"), "blow"); look(A("away"), "blow"); look(A("winter") + .2, "win")
    look(A("all") - .1, "win"); look(A("summer"), "sum"); look(A("Arctic", 2), "sum"); look(A("warmer"), "hot"); look(A("trick"), "hot"); look(A("winter", 2), "blow"); look(A("deeper"), "blow"); look(A("bury"), "win")

    # ------------------------------------------------------------ materials
    white, dark, steel, chrome = k.mat("white", "#F1F0EA", .4, 0, 0, .3), k.mat("darkm", "#24272B", .5), k.mat("steel", "#AEB4B9", .34, 1), k.mat("chrome", "#DDE2E6", .1, 1)
    redw = island(k.mat("clad", "#B3382A", .62, 0, 0, 0, 0, .18, 30), .84, 1.14); trim = k.mat("trim", "#F3F0E6", .5, 0, 0, 0, 0, .08, 40)
    wood = k.tex("wood_planks", 1.5, tint=(1.7, 1.35, 1.0)); timber = island(k.tex("wood_planks", .9, tint=(1.75, 1.42, 1.05), bump=.7).copy(), .85, 1.12); stiltm = k.tex("wood_planks", .8, tint=(1.5, 1.12, .78), bump=.8).copy()
    floorm = k.tex("kitchen_wood", 1.6, tint=(1.5, 1.25, 1.0), bump=.4); lining = k.mat("lining", "#E9DDBF", .8, 0, 0, 0, 0, .06, 60); wains = island(k.mat("wains", "#6E9C96", .55), .93, 1.06); cream = k.mat("cream", "#F4EBD8", .7)
    glow = k.mat("glow", "#FFC46B", .3, 0, 0, .4, 1.1); pane = k.mat("pane", "#9CC4DA", .06, 0, 0, .8); lampm = k.mat("lampglow", "#FFE2A8", .4, 0, 0, 0, 5)
    boardm, ink = k.mat("board", "#F4F1E6", .6), k.mat("ink", "#23211F", .6); rulea, ruleb = k.mat("rulea", "#F2C41C", .45), k.mat("ruleb", "#F1EBDC", .5)
    pink = island(k.mat("batt", "#EE9BAA", .95, 0, 0, 0, 0, .9, 22), .9, 1.1); hot = k.mat("heat", "#FF2A06", .5, 0, 0, 0, .9); cold = k.mat("coldarrow", "#0F62FF", .5, 0, 0, 0, .8)
    ice = k.mat("ice", "#C3E4F2", .16, 0, 0, .6, 0, .25, 6); snowm = k.tex("snow_02", 2.6, tint=(1.02, 1.08, 1.18), bump=.9, spec=.25, sat=.5); snowball = k.mat("snowball", "#EDF3FA", .75, 0, 0, 0, 0, .35, 18)
    orange, blue, green = k.mat("orange", "#F07A14", .4, 0, 0, .3), k.mat("bluep", "#2468B4", .4, 0, 0, .3), k.mat("greenp", "#2E8B57", .5); yel = k.mat("rig", "#F0B21A", .38, 0, 0, .4, 0, .04, 30)
    por = k.mat("porcelain", "#F7F7F4", .08, 0, 0, .9); galv = k.tex("corrugated_iron_02", 1.6, tint=(1.9, 1.95, 2.0), bump=.7, spec=.5, sat=.2).copy(); foam = k.mat("foam", "#F2D98A", .9, 0, 0, 0, 0, .7, 40)
    warmp = k.mat("warmpipe", "#C4502A", .35, .2, 0, .3, .55)

    def nd(m):
        n, l = m.node_tree.nodes, m.node_tree.links
        def val(v=0.0): q = n.new("ShaderNodeValue"); q.outputs[0].default_value = v; return q.outputs[0]
        def M(op, a, b=None, c=None):
            q = n.new("ShaderNodeMath"); q.operation = op
            for i, x in enumerate((a, b, c)):
                if x is None: continue
                if isinstance(x, (int, float)): q.inputs[i].default_value = x
                else: l.new(x, q.inputs[i])
            return q.outputs[0]
        def step(x, lo, hi):
            q = n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"; l.new(x, q.inputs["Value"]); q.inputs["From Min"].default_value, q.inputs["From Max"].default_value = lo, hi; return q.outputs[0]
        def mixc(f, a, b):
            q = n.new("ShaderNodeMix"); q.data_type = "RGBA"; l.new(f, q.inputs[0])
            for i, x in ((6, a), (7, b)):
                if isinstance(x, tuple): q.inputs[i].default_value = (*x, 1)
                else: l.new(x, q.inputs[i])
            return q.outputs[2]
        def nois(scale, det=5, vec=None):
            q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, det; l.new(vec or geo.outputs["Position"], q.inputs["Vector"]); return q.outputs["Fac"]
        geo = n.new("ShaderNodeNewGeometry"); return n, l, geo, val, M, step, mixc, nois
    def seasonal(m, scale=.5, up=.35, col=(.74, .80, .90)):
        """White on everything that faces up while S is 1; melts away in patches."""
        n, l, geo, val, M, step, mixc, nois = nd(m); b = n["Principled BSDF"].inputs["Base Color"]; sn = val(1); sp = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sp.inputs[0])
        thr = M("SUBTRACT", M("MULTIPLY", sn, 1.5), .3); f = M("MULTIPLY", step(M("SUBTRACT", thr, nois(scale, 6)), -.05, .05), step(M("ABSOLUTE", sp.outputs["Z"]), up, up + .25))
        base = b.links[0].from_socket if b.links else tuple(b.default_value)[:3]; l.new(mixc(f, base, col), b); feed(sn, S); return m
    def soil():
        m = k.tex("excavated_soil_wall", 6.5, tint=(1, 1, 1), bump=1.0, spec=.12, sat=.5).copy(); m.name = "soil"; n, l, geo, val, M, step, mixc, nois = nd(m); sp = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"], sp.inputs[0]); X, Z = sp.outputs["X"], sp.outputs["Z"]
        act, frz, br, pb, yl = val(1), val(1), val(0), val(0), val(0); n1 = M("SUBTRACT", nois(.9), .5); n2 = M("SUBTRACT", nois(3.2), .5); wob = M("ADD", M("MULTIPLY", n1, .5), M("MULTIPLY", n2, .16))
        zz = M("ADD", Z, wob); deep = step(M("ADD", zz, act), .05, -.05)                                   # 1 = below the thaw line
        ex, ez = M("DIVIDE", X, 3.7), M("DIVIDE", Z, 2.5); d = M("ADD", M("SQRT", M("ADD", M("MULTIPLY", ex, ex), M("MULTIPLY", ez, ez))), M("MULTIPLY", wob, .35)); bulb = M("MULTIPLY", step(M("SUBTRACT", d, br), .03, -.03), step(br, .02, .1))
        d2 = M("ADD", M("ADD", M("ABSOLUTE", M("ADD", Z, 1.35)), M("MULTIPLY", wob, .7)), M("MAXIMUM", M("SUBTRACT", -.3, X), 0)); pip = M("MULTIPLY", step(M("SUBTRACT", d2, pb), .04, -.04), step(pb, .02, .1))
        wet = M("MAXIMUM", bulb, pip); dry = M("SUBTRACT", 1, wet)
        pv = n.new("ShaderNodeMapping"); pv.inputs["Scale"].default_value = (.55, .55, 4.2); l.new(geo.outputs["Position"], pv.inputs[0]); lens = step(nois(1.5, 4, pv.outputs[0]), .60, .66); lens2 = step(nois(3.4, 3, pv.outputs[0]), .63, .68); veins = M("MAXIMUM", lens, M("MULTIPLY", lens2, .7))
        brown = mixc(step(zz, -.42, -.28), (1.25, .94, .67), (.76, .57, .43)); frost = mixc(step(nois(5.5), .35, .7), (2.1, 2.5, 2.95), (3.4, 3.9, 4.4)); top = mixc(M("MULTIPLY", frz, .86), brown, frost)
        perma = mixc(veins, (.80, 1.24, 1.82), (2.6, 3.5, 4.1)); wedge = val(0)
        for x0, hw_ in ((-5.6, .55), (6.3, .7), (-9.8, .5), (11, .6)): wedge = M("MAXIMUM", wedge, step(M("SUBTRACT", M("ADD", M("ABSOLUTE", M("ADD", M("SUBTRACT", X, x0), M("MULTIPLY", n1, .5))), M("MULTIPLY", n2, .12)), M("MULTIPLY", M("ADD", Z, 4.6), hw_ / 3.6)), .02, -.02))
        perma = mixc(wedge, perma, (2.1, 3.1, 3.9)); c = mixc(deep, top, perma); c = mixc(wet, c, (.66, .46, .31)); rim = M("MULTIPLY", M("MULTIPLY", deep, dry), step(M("ABSOLUTE", M("ADD", M("ADD", zz, act), .05)), .06, .02)); c = mixc(rim, c, (2.6, 3.2, 3.6))
        l.new(mixc(M("MULTIPLY", M("MULTIPLY", yl, deep), dry), c, (3.6, 2.2, .05)), n[m["color_node"]].inputs[7]); sc = n[m["color_node"]].inputs[0]
        b = n["Principled BSDF"]; old = b.inputs["Roughness"].links[0].from_socket; r = n.new("ShaderNodeMix"); r.data_type = "FLOAT"; l.new(M("MAXIMUM", wet, M("MULTIPLY", M("MULTIPLY", deep, dry), veins)), r.inputs[0]); l.new(old, r.inputs[2]); r.inputs[3].default_value = .22; l.new(r.outputs[0], b.inputs["Roughness"])
        for s, tr in ((act, ACT), (frz, FRZ), (br, BR), (pb, PB)): feed(s, tr)
        for w, i in (("frozen", 1), ("permafrost", 1)):
            for t, v in ((A(w, i) - .1, 0), (A(w, i), 1), (A(w, i) + .42, 1), (A(w, i) + .7, 0)): k.key(yl, "default_value", t, v)
        return m
    def twoscale(m, f):
        n, l = m.node_tree.nodes, m.node_tree.links; d = next(q for q in n if q.type == "TEX_IMAGE" and q.image.colorspace_settings.name == "sRGB"); src = d.inputs[0].links[0].from_node
        e = n.new("ShaderNodeTexImage"); e.image, e.projection, e.projection_blend = d.image, "BOX", .25; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = tuple(v * f for v in src.inputs["Scale"].default_value); mp.inputs["Rotation"].default_value[2] = .7
        l.new(src.inputs[0].links[0].from_socket, mp.inputs[0]); l.new(mp.outputs[0], e.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = .55; to = [q.to_socket for q in d.outputs[0].links]
        l.new(d.outputs[0], mx.inputs[6]); l.new(e.outputs[0], mx.inputs[7]); [l.new(mx.outputs[2], q) for q in to]; return m
    soilm = soil(); tundra = twoscale(k.tex("leafy_grass", 4.0, tint=(1.25, 1.35, .62), bump=1.0, spec=.1, sat=.85).copy(), .31)
    n, l, geo, val, M, step, mixc, nois = nd(tundra); b = n["Principled BSDF"].inputs["Base Color"]; l.new(mixc(M("MULTIPLY", step(nois(.16), .48, .62), .6), b.links[0].from_socket, (.24, .13, .045)), b); seasonal(tundra, .55, -.2)
    roofm = seasonal(k.mat("roof", "#4E565F", .5, .1, 0, 0, 0, .05, 30), 1.2, .3)

    # ------------------------------------------------------------ ground
    def slab(x, y, depth, name):
        o = k.box((x[1] - x[0], y[1] - y[0], depth), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, -depth / 2), soilm, 0); o.name = name; o.data.materials.append(tundra)
        for p in o.data.polygons:
            if p.normal.z > .5: p.material_index = 1
        o.parent = GL; return o
    back, front = slab((-40, 40), (0, 40), 14, "ground"), slab((-40, 40), (-50, 0), 14, "front")
    k.g, k.gx, k.gy, k.cutters = back, (-9, 9), (0, 40), []; vis([front], FRONT)
    sinkc = k.box((6.06, 5.3, 4), (0, 2.45, 2), None, 0); k.carve(sinkc); sinkc.parent = H
    holes = []
    for i, x in enumerate(SX):
        c = k.cyl(.26, 6.4, (x, 0, 9), None, 0, 40); k.carve(c); holes.append(c)
    k.details(190, 0)
    for i, (o, p) in enumerate(k.bits):
        z = p[2] * 2.6; o.scale = tuple(v * (1.2 + 1.3 * (i % 5) / 4) for v in o.scale); o.location.z = z; k.bits[i] = (o, (p[0], p[1], z))
        if z > -1.1: o.parent = GL
    def hf(x, y):
        d = max(abs(x) - 40, y - 40, -50 - y, 0); s = min(1, d / 80); s = s * s * (3 - 2 * s)
        return s * (6 + 9 * noise.noise(Vector((x * .011, y * .016, 2.7))) + 1.6 * noise.noise(Vector((x * .05, y * .05, 4))))
    v, f = [], []; G = 61; Q = 10
    for j in range(G):
        for i in range(G): x, y = (i - 30) * Q, (j - 30) * Q; v.append((x, y, hf(x, y)))
    for j in range(G - 1):
        for i in range(G - 1):
            if abs((i - 29.5) * Q) < 40 and -50 < (j - 29.5) * Q < 40: continue
            a = j * G + i; f.append((a, a + 1, a + G + 1, a + G))
    far = k.add("far", v, f, tundra, True); sm = far.modifiers.new("s", "SUBSURF"); sm.subdivision_type = "SIMPLE"; sm.levels = sm.render_levels = 1
    # snowy mountains round the horizon
    v, f = [], []; Q, W = 640, 40
    for j in range(W):
        for i in range(Q):
            a = i / Q * math.tau; r = 270 + j * 8; p = Vector((math.cos(a) * r, math.sin(a) * r, 0)); u = j / (W - 1); prof = math.sin(min(1, u * 1.15) * math.pi * .55)
            h = prof * (20 + 66 * abs(noise.fractal(p * .0078, .85, 2.1, 8)) + 26 * noise.noise(p * .004)); v.append((p.x, p.y, h - 3))
    for j in range(W - 1):
        for i in range(Q): a, b = j * Q + i, j * Q + (i + 1) % Q; f.append((a, a + Q, b + Q, b))
    mt = k.mat("mountain", "#6F7B8C", .95, 0, 0, 0, 0, .7, .3); n, l, geo, val, M, step, mixc, nois = nd(mt); sp, sq = n.new("ShaderNodeSeparateXYZ"), n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Normal"], sp.inputs[0]); l.new(geo.outputs["Position"], sq.inputs[0])
    l.new(mixc(step(M("ADD", M("ADD", M("ABSOLUTE", sp.outputs["Z"]), M("MULTIPLY", sq.outputs["Z"], .006)), M("MULTIPLY", nois(.06), .4)), .92, 1.06), (.17, .21, .28), (.78, .85, .94)), n["Principled BSDF"].inputs["Base Color"]); k.add("mountains", v, f, mt, True)

    # snow sheets: they sink into the ground in summer
    def sh(x, y):
        d = math.hypot(max(abs(x) - 3.15, 0), max(-y - .05, y - 5.1, 0)); w = ease(d / 1.0); w *= min(ease((math.hypot(x - q, y) - .2) / .35) for q in (3.75, 4.6, -3.75)); h = .17 + .11 * noise.noise(Vector((x * .33, y * .33, 7))) + .035 * noise.noise(Vector((x * 1.4, y * 1.4, 3)))
        return h * w - .3 * (1 - w)
    def sheet(name, xs, ys, skirt):
        v = [(x, y, sh(x, y)) for y in ys for x in xs]; nx = len(xs); f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys) - 1) for i in range(nx - 1)]
        f = [q for q in f if max(v[i][2] for i in q) > -.24]
        if skirt: i0 = len(v); v = [(a, .012 if b == ys[0] else b, c) for a, b, c in v]; v += [(x, .012, -.3) for x in xs]; f += [(i0 + i, i0 + i + 1, i + 1, i) for i in range(nx - 1)]
        o = k.add(name, v, f, snowm, True); o.data.set_sharp_from_angle(angle=1.0); o.parent = GL; bake(o, "location", lambda t: (0, 0, -.44 * (1 - S(t)))); return o
    fine = lambda a, b, c, d, s1, s2: sorted(set([round(a + i * s2, 3) for i in range(int((c - a) / s2) + 1)] + [round(c + i * s1, 3) for i in range(int((d - c) / s1) + 1)] + [round(d + i * s2, 3) for i in range(int((b - d) / s2) + 1)]))
    xs = fine(-40, 40, -9, 9, .16, 1.0); sheet("snowback", xs, fine(0, 40, 0, 9, .16, 1.0), True).location.y = 0
    fs = sheet("snowfront", xs, fine(-49, 0, -9, 0, .16, 1.0), False); vis([fs], FRONT)

    # tundra tufts, flowers and pebbles in summer
    grassm = k.grass_mat("tuft", "#5E7A24", "#B9B84A"); tc = bpy.data.collections.new("tufts"); k.lib.children.link(tc)
    for i in range(4): k._blades(tc, 60 + i, n=38, h=.17, spread=.09, mat=grassm)
    fc = bpy.data.collections.new("flowers"); k.lib.children.link(fc)
    for i, c in enumerate(("#F4F1E4", "#E8C531", "#C24C86")):
        m = k.mat(f"petal{i}", c, .6); v, f = [(0, 0, .17)], []
        for q in range(6): a = q / 6 * math.tau; v += [(.035 * math.cos(a - .4), .035 * math.sin(a - .4), .185), (.05 * math.cos(a), .05 * math.sin(a), .18), (.035 * math.cos(a + .4), .035 * math.sin(a + .4), .185)]; j = 1 + q * 3; f.append((0, j, j + 1, j + 2))
        for q in range(3): j = len(v); v += [(-.002, 0, 0), (.002, 0, 0), (.002, 0, .17), (-.002, 0, .17)]; f.append((j, j + 1, j + 2, j + 3))
        k.add(f"flower{i}", v, f, m, False, fc)
    SUM = [(A("few") + .1, A("summers") + .2), (A("later") - .1, A("freezing") + .1), (A("summer") - .15, A("chill") - .1)]
    for c, dn, sd in ((tc, 34, 3), (fc, 2.4, 9)):
        p = k.add("tuftplane", [(-13, .02, 0), (13, .02, 0), (13, 17, 0), (-13, 17, 0)], [(0, 1, 2, 3)]); k.scatter(p, c, dn, (.6, 1.4), sd, avoid=[sinkc] + holes, keep=False); vis([p], SUM)

    # ------------------------------------------------------------ village, trees, poles
    bo = k.model("namaqualand_boulder_02", (0, 0, -60), 0, 1); seenb = set()
    for o in bo.instance_collection.objects:
        for sl_ in o.material_slots:
            if sl_.material and sl_.material.name not in seenb: seenb.add(sl_.material.name); seasonal(sl_.material, 1.5, .3)
    p = k.ph / "models" / "fir_sapling_medium" / "fir_sapling_medium.blend"
    with bpy.data.libraries.load(str(p)) as (src, dst): dst.objects = [q for q in src.objects if q.endswith(("medium_a_LOD1", "medium_b_LOD1", "medium_c_LOD1"))]
    firs = []; seen = set()
    for o in dst.objects:
        for s in o.material_slots:
            if s.material and s.material.name not in seen and "Principled BSDF" in s.material.node_tree.nodes: seen.add(s.material.name); seasonal(s.material, 3.0, .25)
        c = bpy.data.collections.new("fir" + o.name[-6]); k.lib.children.link(c); c.objects.link(o); o.location = (0, 0, 0); firs.append(c)
    for i in range(150):
        x, y = R.uniform(-90, 90), R.uniform(24, 130)
        if abs(x) < 26 and y < 52: continue
        inst(firs[i % 3], (x, y, hf(x, y) - .1), R.uniform(0, 360), R.uniform(.45, .95))
    for x, y, s in ((-9.5, 11, .55), (-12, 15, .7), (10.8, 13.5, .6), (13.5, 10, .5), (-14.5, 8, .45), (15, 18, .75), (-7.6, 17, .5), (8.2, 19, .62), (-17, 21, .8), (18.5, 13, .6)): inst(firs[R.randrange(3)], (x, y, -.05), R.uniform(0, 360), s, GL)
    def cabin(name, col, w, d, h):
        m = island(k.mat("cab" + name, col, .6, 0, 0, 0, 0, .1, 30), .9, 1.1); rows = int(h / .2); it = []
        for i in range(rows): z = .75 + (i + .5) * h / rows; it += [((0, 0, z), (w + .03 * (i % 2), d + .03 * (i % 2), h / rows * .98))]
        o = [boxes("cb", it, m), boxes("sk", [((0, 0, .35), (w - .1, d - .1, .8))], dark)]; top, pk = .75 + h, .75 + h + w * .36
        for y0, y1 in ((-d / 2, -d / 2 + .1), (d / 2 - .1, d / 2)): o.append(ext("gb", [(-w / 2, top), (w / 2, top), (0, pk)], y0, y1, m))
        for s in (-1, 1): o.append(ext("rf", [(0, pk), (s * (w / 2 + .35), top - .25), (s * (w / 2 + .35), top - .05), (0, pk + .22)], -d / 2 - .35, d / 2 + .35, roofm))
        it = []
        for x in (-w * .27, w * .27): it += [((x, -d / 2 - .02, .75 + h * .55), (.95, .08, 1.0), 0), ((x, -d / 2 - .05, .75 + h * .55), (.75, .06, .8), 1), ((x, -d / 2 - .085, .75 + h * .55), (.05, .03, .8), 0)]
        it += [((0, -d / 2 - .04, .75 + 1.0), (.95, .08, 2.0), 0), ((0, -d / 2 - .08, .75 + .95), (.78, .05, 1.8), 2), ((0, -d / 2 - .55, .37), (1.3, 1.0, .75), 3)]
        o += [boxes("wn", it, [trim, glow, blue, wood]), k.cyl(.13, 1.5, (w * .22, d * .1, pk - .1), steel, 0, 16)]; return coll("cabin" + name, o)
    cabs = [cabin("a", "#2F6FA8", 6, 7, 2.6), cabin("b", "#E2A92B", 5.6, 6.5, 2.5), cabin("c", "#3E8E68", 6.4, 7, 2.7), cabin("d", "#C65A36", 5.8, 7, 2.5), cabin("e", "#7C5AA0", 6, 6.6, 2.6)]
    for x, y, r, c in ((-16, 27, 14, 0), (-7.4, 31, 5, 1), (1.6, 30, -4, 2), (10.6, 28, -8, 0), (19.5, 26, -18, 1), (-25, 24, 24, 3), (28.5, 22, -28, 2), (-12, 43, 8, 2), (-2, 45, 0, 3), (8, 44, -6, 4), (18, 42, -12, 3), (-23, 40, 14, 4), (30, 38, -18, 1), (-33, 33, 28, 1), (-20, -32, 160, 1), (20, -34, 200, 0)): inst(cabs[c], (x, y, hf(x, y) - .05), r, 1.0)
    pole = coll("pole", [k.cyl(.11, 7, (0, 0, 3.4), stiltm, 0, 14), k.box((1.7, .1, .12), (0, 0, 6.4), timber)] + [k.cyl(.05, .16, (x, 0, 6.54), white, 0, 10) for x in (-.7, 0, .7)]); px = [-34, -20, -6, 8, 22, 36]
    for x in px: inst(pole, (x, 20.5, 0), 90)
    for a, b in zip(px, px[1:]):
        for q in (-.7, 0, .7): k.tube([(a, 20.5 + q, 6.6), ((a + b) / 2, 20.5 + q, 6.0), (b, 20.5 + q, 6.6)], .018, dark)
    # dressing round the lot: woodpile, fuel barrels, sledge, boulders
    logs = []; end = k.mat("logend", "#E0B777", .8); bark = k.mat("bark", "#6B4A32", .9, 0, 0, 0, 0, .5, 18)
    for q in range(5):
        for i in range(9 - q % 2): c = k.cyl(.1, .9, (i * .205 + (q % 2) * .1, 0, .1 + q * .178), bark, .01, 14); c.rotation_euler[0] = math.pi / 2; e = k.cyl(.088, .912, tuple(c.location), end, 0, 14); e.rotation_euler[0] = math.pi / 2; logs += [c, e]
    wp = coll("woodpile", logs); inst(wp, (5.6, 4.6, 0), 0, 1.0, GL); inst(wp, (-8.4, 6.6, 0), 14, 1.0, GL)
    for x, y, r in ((-5.6, 5.0, 0), (-6.25, 5.25, 50), (-5.9, 4.4, 110)): k.model("Barrel_01", (x, y, 0), r, 1.05).parent = GL
    for x, y, r, s in ((-10, 4.0, 30, 1.0), (9.8, 5.6, 140, 1.2), (12.5, 2.2, 60, 1.5), (-13.5, 3.2, 200, 1.6)): k.model("namaqualand_boulder_02", (x, y, -.1), r, s).parent = GL
    sl = k.group([beams("sl", [((s * .32, -.95, .12), (s * .32, .8, .12), .05, .06) for s in (-1, 1)] + [((s * .32, -.95, .12), (s * .32, -1.25, .4), .05, .05) for s in (-1, 1)] + [((s * .32, y, .12), (s * .32, y, .36), .045) for s in (-1, 1) for y in (-.7, 0, .7)], timber, .008), boxes("slats", [((x, -.05, .39), (.12, 1.9, .03)) for x in (-.3, -.15, 0, .15, .3)], timber, .006), k.box((.5, .6, .35), (0, .4, .58), blue, .03)], (7.2, 1.9, .05), "sledge"); sl.rotation_euler[2] = math.radians(-38); sl.parent = GL

    # front yard: only there with the front half
    fy = [inst(wp, (-6.2, -1.6, .05), 80, .8)]
    for x, y, r, s in ((-4.6, -7.4, 40, .55), (4.9, -6.2, 100, .7), (6.8, -2.6, 10, 1.1), (-7.4, -5.4, 200, 1.0), (3.1, -8.6, 160, .4)): fy.append(k.model("namaqualand_boulder_02", (x, y, -.04), r, s))
    for x, y, s in ((-7.6, 2.4, .34), (7.8, -5.0, .3), (-8.8, -3.4, .4)): fy.append(inst(firs[R.randrange(3)], (x, y, -.03), R.uniform(0, 360), s))
    fy.append(k.model("metal_toolbox", (3.1, -1.5, .1), 25, 1.4)); fy.append(k.model("Barrel_01", (3.75, -1.2, .02), 0, 1.0))
    sv = k.group([k.cyl(.02, 1.25, (0, 0, .85), timber, .003, 12), k.box((.36, .05, .42), (0, 0, .2), blue, .03), k.box((.2, .035, .04), (0, 0, 1.48), dark, .01)], (.35, -.22, .05), "shovel"); sv.rotation_euler = (math.radians(-9), math.radians(6), 0); fy.append(sv)
    vis(fy, FRONT)

    # ------------------------------------------------------------ snowman (melts every summer)
    SM = (-4.75, 1.5); sman = empty("snowman", (SM[0], SM[1], 0), GL); sizes = ((.5, .42), (.36, 1.06), (.25, 1.55)); sb = []
    for r, z in sizes:
        o = k.ball(r, (0, 0, z), snowball); o.parent = sman; sb.append(o)
        def loc(t, z=z): return (0, 0, .03 + (z - .03) * max(.03, S(t)))
        def scl(t): s = S(t); return (1.35 - .35 * s if s < .98 else 1, 1.35 - .35 * s if s < .98 else 1, max(.05, s))
        bake(o, "location", loc); bake(o, "scale", scl)
    face = empty("face", (0, 0, 0), sman); fo = [k.ball(.028, (s * .085, -.225, .06), dark) for s in (-1, 1)] + [k.ball(.02, (x, -.235, -.075 - .02 * math.cos(x * 16)), dark) for x in (-.09, -.045, 0, .045, .09)]
    car = lathe("carrot", [(.0, .0), (.035, .01), (.03, .1), (.018, .2), (.0, .27)], orange, 16); car.location = (0, -.23, .0); car.rotation_euler[0] = math.radians(96); hatm = k.mat("tophat", "#2B2D38", .6)
    fo += [car, k.cyl(.27, .03, (0, 0, .19), hatm, .01), k.cyl(.18, .26, (0, 0, .33), hatm, .02), k.cyl(.185, .06, (0, 0, .23), k.mat("band", "#C8281E", .5), .005)]; par(fo, face)
    bake(face, "location", lambda t: (.0 + .32 * (1 - S(t)), -.12 * (1 - S(t)), .02 + 1.53 * S(t))); bake(face, "rotation_euler", lambda t: (0, .35 * (1 - S(t)), 0))
    arms = beams("twigs", [((s * .32, 0, 1.12), (s * .85, -.05, 1.45), .03) for s in (-1, 1)] + [((s * .7, -.04, 1.35), (s * .74, -.05, 1.55), .02) for s in (-1, 1)], bark); arms.parent = sman; bake(arms, "location", lambda t: (0, 0, -1.08 * (1 - S(t))))
    scarf = lathe("scarf", [(.235, 0), (.29, .04), (.29, .1), (.23, .13)], k.mat("scarfm", "#1F9C94", .9, 0, 0, 0, 0, .5, 60), 32); scarf.parent = sman; bake(scarf, "location", lambda t: (0, 0, .01 + 1.27 * S(t)))

    # ------------------------------------------------------------ the house
    hs = []                                                       # always there
    fw = empty("frontwall", (0, 0, 0), H)                         # only with the front half
    JX = [-3 + i * .75 for i in range(9)]
    hs.append(boxes("sheath", [((0, 2.5, .025), (6.1, 5, .05))], wood)); hs.append(boxes("joists", [((max(-3.0, min(3.0, x)), 2.5, .18), (.07 if abs(x) < 3 else .1, 4.99, .26)) for x in JX] + [((0, 4.97, .18), (6.1, .06, .26))], timber, .006))
    hs.append(boxes("boards", [((-2.94 + i * .147, 2.5, .335), (.142, 4.98, .05)) for i in range(41)], island(floorm.copy(), .86, 1.12), .004)); hs.append(boxes("dirtbay", [((0, 2.6, .055), (6, 4.7, .01))], dark))
    def rows(axis, side, z0, z1, u0, u1, openings=(), gable=False, y=0.0):
        """Clapboards, one box each, with holes for windows and doors."""
        it = []; h = .165
        for i in range(int((z1 - z0) / h)):
            z = z0 + (i + .5) * h; a, b = u0, u1
            if gable and z > EZ + .05: w = (RZ - .02 - z) * EX / (RZ - EZ) + .02; a, b = max(u0, -w), min(u1, w)
            if b - a < .1: continue
            cuts = sorted((max(a, p), min(b, q)) for p, q, r, s in openings if r < z + h * .4 and s > z - h * .4 and q > a and p < b); segs = []; c = a
            for p, q in cuts: segs.append((c, p)); c = q
            segs.append((c, b))
            for p, q in segs:
                if q - p > .02: it.append((((p + q) / 2, y + side * .045 * (1 + .2 * (i % 2)), z), (q - p, .05, h * .96)) if axis == "x" else ((side * (3.09 + .012 * (i % 2)), (p + q) / 2, z), (.05, q - p, h * .96)))
        return it
    for s in (-1, 1):
        hs.append(boxes("clad", rows("y", s, .02, CEIL, 0, 5.0), redw, .006)); hs.append(boxes("lin", [((s * 2.985, 2.5, 1.62), (.15, 5, 2.5), 0), ((s * 2.9, 2.5, .36 + .45), (.03, 4.98, .9), 1), ((s * 2.89, 2.5, 1.28), (.05, 4.98, .05), 2)], [lining, wains, trim])); hs.append(boxes("corner", [((s * 3.1, 5.02, 1.45), (.14, .1, 2.86))], trim, .01))
    BW = (-.55, .75, 1.35, 2.35)                                  # window in the back wall
    hs.append(boxes("backclad", rows("x", 1, .02, RZ, -3.05, 3.05, [BW], True, 5.0), redw, .006)); it = [((-1.77, 4.92, 1.62), (2.44, .12, 2.5)), ((1.87, 4.92, 1.62), (2.24, .12, 2.5)), ((.1, 4.92, .855), (1.3, .12, .97)), ((.1, 4.92, 2.62), (1.3, .12, .5))]; hs.append(boxes("backlin", it, lining))
    hs.append(boxes("wain", [((-2.88 + i * .125, 4.85, .81), (.12, .03, .9)) for i in range(47)], wains, .004)); hs.append(boxes("rail", [((0, 4.84, 1.28), (5.8, .05, .05)), ((0, 4.84, .42), (5.8, .04, .12))], trim, .006)); hs.append(ext("gableback", [(-3.1, CEIL), (3.1, CEIL), (0, RZ - .05)], 4.86, 4.98, timber))
    def window(x0, x1, z0, z1, y, side, gl, parent=None):
        cx, cz, w, h = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0; y1 = y + side * .06
        o = boxes("window", [((cx, y1, z1 + .04), (w + .24, .12, .12), 0), ((cx, y1, z0 - .04), (w + .28, .18, .1), 0), ((x0 - .05, y1, cz), (.12, .12, h), 0), ((x1 + .05, y1, cz), (.12, .12, h), 0), ((cx, y1, cz), (.05, .07, h), 0), ((cx, y1, cz), (w, .064, .05), 0), ((cx, y, cz), (w, .02, h), 1)], [trim, gl], .008); return o
    hs.append(window(*BW, 4.95, 1, pane)); hs.append(window(*BW, 4.9, -1, pane))
    hs.append(boxes("ceiling", [((0, 2.5, CEIL + .03), (6.0, 5, .06), 0)] + [((max(-2.95, min(2.95, x)), 2.5, CEIL + .14), (.07, 4.98, .16), 1) for x in JX], [cream, timber])); hs.append(boxes("attic", [((0, 2.5, CEIL + .235), (5.7, 4.9, .03))], wood))
    def roofp(s, t0, t1): # slab between two offsets above the roof line
        d = Vector((EX, EZ - RZ)).normalized(); nn = Vector((-d.y, d.x)); a, b = Vector((0, RZ)), Vector((EX, EZ)); return [(s * max(0, q.x), q.y) for q in (a + Vector((0, t0 / nn.y)), b + nn * t0, b + nn * t1, a + Vector((0, t1 / nn.y)))]
    roofd = k.mat("roofdark", "#5C6570", .5, .1, 0, 0, 0, .05, 30)
    for s in (-1, 1):
        hs.append(ext("roof", roofp(s, 0, .07), 0, 5.45, timber)); hs.append(ext("roof2", roofp(s, .07, .2), 0, 5.45, roofd)); hs.append(beams("rafters", [((s * .02, y, RZ - .1), (s * (EX - .1), y, EZ - .03), .07, .16) for y in (.05, 1.25, 2.5, 3.75, 4.9)], timber))
        o1, o2 = ext("roofF", roofp(s, 0, .07), -.5, 0, timber), ext("roofF2", roofp(s, .07, .2), -.5, 0, roofd); par([o1, o2, beams("fascia", [((s * .0, -.53, RZ + .08), (s * (EX + .02), -.53, EZ + .08), .05, .26)], trim)], fw)
        for y0, y1, p in ((.012, 5.42, None), (-.47, 0, fw)):
            c = ext("roofsnow", roofp(s, .2, .4), y0, y1, snowm); c.parent = p or H; W1 = [(0, A("few") + .18), (A("summers") + .12, A("later")), (A("Now", 2) - .02, A("summer") + .06), (A("winter", 2) - .08, 1e9)]; vis([c], [(max(a, c_), min(b, d_)) for a, b in W1 for c_, d_ in (FRONT if p else [(0, 1e9)]) if min(b, d_) > max(a, c_)]); bake(c, "location", lambda t, s=s: (-s * .11 * (1 - S(t)), 0, -.21 * (1 - S(t))))
        if s > 0: ff_plug = ext('plug', [(0, RZ + .238), (.2, RZ + .1), (.2, RZ - .215), (0, RZ - .078), (-.2, RZ - .215), (-.2, RZ + .1)], -.562, -.5, trim); ff_plug.parent = fw
        hs.append(boxes("gutter", [((s * (EX + .06), 2.5, EZ + .02), (.12, 5.8, .09))], trim, .02))
    chx, chy = -2.15, 3.55; hs += [k.cyl(.085, 1.75, (chx, chy, 2.05), dark, 0, 24), k.cyl(.15, 2.3, (chx, chy, 4.25), steel, .01, 28), k.cyl(.23, .05, (chx, chy, 5.5), steel, .01, 28), k.cyl(.17, .1, (chx, chy, 5.36), dark, 0, 24)]
    par(hs, H)
    # front wall
    DO, WI = (.88, 1.82, .3, 2.42), (-2.15, -.75, 1.2, 2.3); GW = (-.45, .45, 3.35, 4.05); ff = [boxes("cladF", rows("x", -1, .02, RZ, -3.12, 3.12, [DO, WI, GW], True, 0.0), redw, .006), window(*WI, -.03, -1, glow), window(*GW, -.03, -1, glow)]
    ff += [boxes("doorframe", [((.82, -.09, 1.36), (.13, .13, 2.2)), ((1.88, -.09, 1.36), (.13, .13, 2.2)), ((1.35, -.09, 2.5), (1.32, .14, .14)), ((1.35, -.12, .33), (1.1, .2, .06))], trim, .01), boxes("cornerF", [((s * 3.1, -.06, 1.45), (.16, .12, 2.86)) for s in (-1, 1)], trim, .01)]
    ff += [k.cyl(.05, .16, (2.2, -.16, 2.25), dark, .01), k.ball(.085, (2.2, -.16, 2.14), lampm), boxes("planter", [((-1.45, -.22, 1.02), (1.5, .22, .2))], wood, .01), boxes("num", [((2.22, -.09, 1.7), (.3, .03, .2))], boardm, .01), k.text("66", .17, (2.22, -.11, 1.7), ink)]
    door = empty("door", (.9, -.05, .37)); doorm = k.mat("doorm", "#1E7F86", .4, 0, 0, .3); par([boxes("leaf", [((.45, 0, 1.0), (.9, .06, 2.02))], doorm, .01), boxes("panels", [((.45, -.035, .5), (.62, .03, .7)), ((.24, -.035, 1.45), (.02, .03, .75)), ((.66, -.035, 1.45), (.02, .03, .75))], trim, .008), boxes("dglass", [((.45, -.035, 1.45), (.4, .02, .72))], glow), k.ball(.04, (.8, -.08, 1.0), chrome)], door); ff.append(door); par(ff, fw); vis([q for q in fw.children if not q.name.startswith("roofsnow")], FRONT)
    t = A("don't") - .05; bake(door, "rotation_euler", (lambda t_, a=track((0, 0), (t, 0), (t + .2, 1.65), (DRILL0, 1.65), (DRILL0 + .1, 0)): (0, 0, a(t_)))); k.sound("wood", t + .1)
    # the roof arrives after the walls: everything above the ceiling is one drop, so only the smoke and the lights come later
    lamp_l = bpy.data.lights.new("room", "AREA"); lamp_l.size, lamp_l.energy, lamp_l.color = 2.2, 70, (1, .82, .58); lo = bpy.data.objects.new("room", lamp_l); k.s.collection.objects.link(lo); lo.location = (0, 1.8, 2.75); lo.parent = H
    al = bpy.data.lights.new("attic", "AREA"); al.size, al.energy, al.color = 1.6, 26, (1, .84, .62); ao = bpy.data.objects.new("attic", al); k.s.collection.objects.link(ao); ao.location = (0, 1.4, 4.55); ao.parent = H
    # kitchen
    def item(objs, loc, x_of=None, turn=None, rot=0):
        e = empty("item", loc, H); par(objs if isinstance(objs, list) else [objs], e); e.rotation_euler[2] = math.radians(rot)
        if x_of: bake(e, "location", lambda t: (x_of(t), loc[1], loc[2]), [INS0])
        if turn: bake(e, "rotation_euler", lambda t: (0, turn(t), math.radians(rot)), [INS0])
        return e
    SL0, SL1 = A("kitchen") + .1, A("a", 4)
    def slide(x0, x1, a=0, b=0): return track((0, x0), (SL0 + a, x0), (SL1 + b, x1), (INS0 - .034, x1), (INS0, x0))
    item([k.model("WoodenTable_01", (0, 0, 0), 0, 1.32)], (.25, 2.3, FLOOR), slide(.25, 1.62, .1, 0)); item([k.model("painted_wooden_chair_01", (0, 0, 0), 90, 1.0)], (-1.35, 2.2, FLOOR), slide(-1.35, .1, 0, .1)); item([k.model("painted_wooden_chair_01", (0, 0, 0), -90, 1.0)], (1.75, 1.35, FLOOR), slide(1.75, 2.55, 0, -.3), track((0, 0), (SL0, 0), (SL1 - .2, .28), (INS0 - .034, .28), (INS0, 0)))
    px_ = slide(.25, 2.45, .05, -.1); pz = track((0, 0), (SL1 - .45, 0), (SL1 - .1, -.66), (INS0 - .034, -.66), (INS0, 0)); pot = empty("pot", (.25, 2.05, 1.09), H); k.model("pot_enamel_01", (0, 0, 0), 30, 1.5).parent = pot; bake(pot, "location", lambda t: (px_(t), 2.05 - .8 * min(1, abs(pz(t)) * 1.5), 1.09 + pz(t)), [INS0]); bake(pot, "rotation_euler", lambda t: (0, -2.3 * pz(t), 0), [INS0])
    k.model("barrel_stove", (chx, chy, FLOOR), 20, 1.0).parent = H; k.model("electric_stove", (2.2, 4.5, FLOOR), 0, 1.08).parent = H; k.model("Shelf_01", (-.95 - .7, 4.8, FLOOR), 0, .95).parent = H
    kit_ = [boxes("counter", [((1.2, 4.5, FLOOR + .43), (1.35, .58, .82), 0), ((1.2, 4.47, FLOOR + .88), (1.42, .66, .06), 1), ((2.65, 4.5, FLOOR + .43), (.4, .58, .82), 0)] + [((.88 + i * .65, 4.2, FLOOR + .43), (.58, .03, .7), 2) for i in range(2)], [cream, timber, wains], .01), boxes("cupb", [((1.75, 4.68, 2.3), (1.9, .32, .6), 0)] + [((1.13 + i * .62, 4.5, 2.3), (.56, .03, .52), 2) for i in range(3)], [cream, timber, wains], .01),
            k.box((2.6, 1.7, .015), (.2, 2.2, FLOOR + .008), k.mat("rug", "#A8412F", .95, 0, 0, 0, 0, .5, 90), .004), k.box((2.2, 1.3, .017), (.2, 2.2, FLOOR + .009), k.mat("rug2", "#E3C48C", .95, 0, 0, 0, 0, .5, 90), .004)]
    for x in (-.42, .62): kit_.append(k.box((.3, .05, 1.2), (x, 4.8, 1.85), k.mat("curtain", "#D9702F", .9), .02))
    kit_ += [boxes("frames", [((-2.55, 4.82, 2.0), (.5, .04, .4), 0), ((-2.55, 4.8, 2.0), (.42, .03, .32), 1)], [timber, blue], .005)]; par(kit_, H)
    lampg = empty("hang", (.25, 2.1, CEIL), H); par([k.cyl(.012, .62, (0, 0, -.31), dark, 0, 8), lathe("shade", [(.04, -.58), (.1, -.62), (.27, -.8), (.26, -.8), (.09, -.63)], k.mat("shade", "#C8281E", .4, 0, 0, .3), 32), k.ball(.075, (0, 0, -.74), lampm)], lampg); bake(lampg, "rotation_euler", lambda t: (0, -tilt(t) + .05 * math.sin(t * 5) * (1 if A("few") < t < INS0 or JA < t < STEP0 else .15), 0), HC)
    par([boxes("boxes", [((-1.3, 2.6, 3.4), (.7, .6, .45)), ((-.55, 2.9, 3.35), (.5, .5, .36)), ((1.0, 2.4, 3.42), (.8, .6, .5))], k.mat("carton", "#B98A56", .85), .01), boxes("trunk", [((.1, 1.6, 3.36), (.8, .5, .4))], blue, .03)], H)
    # insulation slides into the floor, bay by bay
    t0, t1 = A("stuff") + .05, A("insulation") - .02
    for i in range(8):
        b = k.box((.64, 4.6, .235), (-2.625 + i * .75, 2.33, .18), pink, .05); b.parent = H; t = t0 + (t1 - t0) * i / 7; vis([b], [(t - .24, 1e9)]); fly(b, t, (0, -4.5, .5), .24); k.sound("pop", t, -8)
    flash(pink, A("insulation"), A("insulation", end=True))
    # smoke
    sm_ = k.mats.get("dust#E9EDF2")
    k.dust(A("house"), (0, -.4, .1), .6, "#E9EDF2", 8); smoke = k.mats["dust#E9EDF2"]
    for i in range(16):
        q = k.ball(.2, (chx, chy, 5.6), smoke); q.parent = H; q.visible_shadow = False; per = 3.2; ph = i / 16 * per; dx, dy = R.uniform(-.2, .2), R.uniform(-.2, .2)
        def pp(t, ph=ph, dx=dx, dy=dy): u = ((t + ph) % per) / per; return (chx + dx * u + 1.5 * u * u, chy + dy, 5.6 + 2.6 * u)
        def ps(t, ph=ph): u = ((t + ph) % per) / per; return (.5 + 2.4 * u,) * 3
        def pc(t, ph=ph): u = ((t + ph) % per) / per; return (1, 1, 1, .5 * (1 - u) * min(1, u * 8) * (1 if t > A("cozy") else 0))
        w = [c / k.fps for c in range(LAST) if ((c / k.fps + ph) % per) < ((c - 1) / k.fps + ph) % per]; bake(q, "location", pp, w); bake(q, "scale", ps, w); bake(q, "color", pc, w)
    k.sound("impact", A("build"), 2); k.sound("wood", A("build") + .04); k.dust(A("build"), (0, -.7, .05), 2.3, "#E9EDF2", 24)
    flash(redw, A("home") - .02, A("home") + .01) if False else None

    # ------------------------------------------------------------ arrows of heat and cold (point along -Z)
    def arrow(m, name):
        v, f, N = [], [], 14
        for i in range(N + 1):
            u = i / N; z = .55 - u * .85; x = .075 * math.sin(u * 7.5) * (1 - u * .4)
            for a in range(10): v.append((x + .042 * math.cos(a / 10 * math.tau), .042 * math.sin(a / 10 * math.tau), z))
        for i in range(N):
            for a in range(10): f.append((i * 10 + a, i * 10 + (a + 1) % 10, (i + 1) * 10 + (a + 1) % 10, (i + 1) * 10 + a))
        f += [tuple(range(10))]; j = len(v); v += [(.03 + .13 * math.cos(a / 16 * math.tau), .13 * math.sin(a / 16 * math.tau), -.28) for a in range(16)] + [(.03, 0, -.58)]; f += [(j + a, j + (a + 1) % 16, j + 16) for a in range(16)] + [tuple(range(j, j + 16))]
        o = normals(k.add(name, v, f, m, True)); o.data.set_sharp_from_angle(angle=.8); o.visible_shadow = False; return coll(name, [o])
    ar, ab = arrow(hot, "heatarrow"), arrow(cold, "coldarrow")
    def stream(c, t0, t1, path, cnt, per, size, seed=0):
        """cnt arrows that keep travelling along path(u, i) -> (position, direction) between t0 and t1."""
        for i in range(cnt):
            e = inst(c); ph = (i * .618 + seed) % 1; vis([e], [(t0, t1)])
            def uu(t, ph=ph): return ((t - t0) / per + ph) % 1
            def lo_(t, i=i): return tuple(path(uu(t), i, t)[0])
            def ro_(t, i=i): d = Vector(path(uu(t), i, t)[1]).normalized(); a = math.atan2(-d.x, -d.z); return (0, a, 0)
            def sc_(t): u = uu(t); s = size * min(1, u * 6, (1 - u) * 6) * min(1, max(0, (t - t0) / .2)); return (max(.001, s),) * 3
            w = [c_ / k.fps for c_ in range(round(t0 * k.fps), round(t1 * k.fps) + 1) if uu(c_ / k.fps) < uu((c_ - 1) / k.fps)]; bake(e, "location", lo_, w); bake(e, "rotation_euler", ro_, w); bake(e, "scale", sc_, w)
    down = lambda xs, z0, z1: (lambda u, i, t: ((xs[i % len(xs)] + .1 * math.sin(i * 2.1), -.2, z0 + (z1 - z0) * u + (hzf(t) if t < A("lift") else 0)), (0, 0, -1)))
    X8 = (-2.5, .4, -1.2, 1.9, -.4, 2.6, -1.9, 1.1)
    stream(ar, A("heat") - .15, INS0 - .04, down(X8, .1, -2.3), 9, 1.1, .85); stream(ar, A("that") - .05, LIFT, down((-2.3, 1.3, -.6, 2.3), .0, -1.1), 4, 2.6, .55)
    def swept(u, i, t):
        x = X8[i % 8] * .9; a = .32
        if u < a: q = u / a; return (x, -.15, .92 - .42 * q), (q * q * 1.2, 0, -1)
        q = (u - a) / (1 - a); return (x + 8.5 * q ** 1.3, -.15 - .3 * q, .5 + .25 * math.sin(q * 5)), (1, 0, -.12)
    stream(ar, A("blows"), A("But", 3) + .1, swept, 9, 2.1, .8)
    stream(ab, A("winter", 2) + .1, A("deeper", end=True) + .1, down((-4.2, 3.6, -1.7, 1.7, 0, -3.1, 4.5, 2.6), 1.0, -3.4), 10, 1.7, 1.35)

    # ------------------------------------------------------------ wind and falling snow
    wm = bpy.data.materials.new("wind"); wm.use_nodes = True; q, w = wm.node_tree.nodes, wm.node_tree.links; q.remove(q["Principled BSDF"]); em, tp, mx = q.new("ShaderNodeEmission"), q.new("ShaderNodeBsdfTransparent"), q.new("ShaderNodeMixShader"); em.inputs[0].default_value = (.92, .97, 1, 1); em.inputs[1].default_value = 1.1; mx.inputs[0].default_value = .62; w.new(tp.outputs[0], mx.inputs[1]); w.new(em.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0]); wy = wm.copy(); flash(wy, A("wind"), A("wind", end=True) + .05)
    def streak(m, name, seed):
        r = random.Random(seed); v, f, N = [], [], 24; ph = r.uniform(0, 6)
        for i in range(N + 1):
            u = i / N; rr = .02 * math.sin(math.pi * u) + .001
            for a in range(6): v.append((-1.5 + 3 * u, rr * math.cos(a / 6 * math.tau), .07 * math.sin(u * 6 + ph) + rr * math.sin(a / 6 * math.tau)))
        for i in range(N):
            for a in range(6): f.append((i * 6 + a, i * 6 + (a + 1) % 6, (i + 1) * 6 + (a + 1) % 6, (i + 1) * 6 + a))
        o = k.add(name, v, f, m, True); o.visible_shadow = False; return coll(name, [o])
    st1, st2 = [streak(wy, f"streakA{i}", i) for i in range(3)], [streak(wm, f"streakB{i}", 9 + i) for i in range(3)]
    def gust(cs, t0, t1, cnt, zs, ys, seed):
        r = random.Random(seed)
        for i in range(cnt):
            e = inst(cs[i % len(cs)]); y, z, per, ph, sc = r.uniform(*ys), r.uniform(*zs), r.uniform(.85, 1.25), r.random(), r.uniform(.7, 1.3); vis([e], [(t0, t1)]); e.scale = (sc, 1, 1)
            def lo_(t, y=y, z=z, per=per, ph=ph): u = ((t - t0) / per + ph) % 1; return (-9 + 18 * u, y, z + .06 * math.sin(u * 9 + ph * 6))
            w = [c / k.fps for c in range(round(t0 * k.fps), round(t1 * k.fps) + 1) if ((c / k.fps - t0) / per + ph) % 1 < (((c - 1) / k.fps - t0) / per + ph) % 1]; bake(e, "location", lo_, w)
    gust(st1, A("freezing") + .15, A("But", 3) + .3, 26, (.24, .88), (-.5, 4.5), 1); gust(st2, A("freezing") + .15, A("But", 3) + .3, 14, (.6, 6), (5.8, 13), 2)
    gust(st2, A("winter", 2), A("deeper", end=True) + .3, 18, (.3, 6), (5.8, 13), 3); gust(st2, A("top"), A("That's", 3), 14, (.6, 2.6), (-.7, 1.6), 5); gust(st2, A("only", 4), END, 22, (.3, .9), (-1.2, 4.5), 4)
    k.sound("amb-wind-1", A("freezing"), -6)
    flake = k.mat("flake", "#FFFFFF", .8, 0, 0, 0, .35)
    for j, (t0, t1, vx, cnt) in enumerate(((0, A("few"), .35, 1500), (A("freezing"), A("winter"), 5.0, 1700), (A("winter"), A("all"), .5, 1300), (A("winter", 2), A("bury"), 4.0, 1700), (A("bury"), END, .7, 1700))):
        r = random.Random(90 + j); dur = t1 - t0; V = Vector((vx, 0, -1.15)); v, f = [], []
        for i in range(int(cnt * (1 + dur * .045))):
            x, y, z, s = r.uniform(-11 - vx * dur, 11), (r.uniform(-9, -.3) if i % 5 < 2 else r.uniform(5.7, 17)), r.uniform(-.2, 10 + 1.15 * dur), r.uniform(.010, .026); q = len(v)
            v += [(x + s, y, z), (x - s, y, z), (x, y + s, z), (x, y - s, z), (x, y, z + s), (x, y, z - s)]; f += [(q + a, q + b, q + c) for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        o = k.add("flakes", v, f, flake); o.visible_shadow = False; vis([o], [(t0, t1)]); k.key(o, "location", t0, (0, 0, 0), "LINEAR"); k.key(o, "location", t1, tuple(V * dur), "LINEAR")

    # ------------------------------------------------------------ boards and rules
    def board(txt, w, h, loc, size, rot=0, post=.9, m=None, y0=0):
        m = m or boardm.copy(); g = k.group([k.box((.09, .09, post + h), (-w * .34, .06, (post + h) / 2 - .2), timber), k.box((.09, .09, post + h), (w * .34, .06, (post + h) / 2 - .2), timber), k.box((w, .07, h), (0, 0, post + h / 2), m, .02), k.text(txt, size, (0, -.042, post + h / 2), ink)], loc, "board"); g.rotation_euler[2] = math.radians(rot); return g, m
    def rule(length, step, loc, w=.24):
        o = []
        for i in range(round(length / step)):
            g = [k.box((w, .05, step), (0, 0, 0), (rulea, ruleb)[i % 2], .008)] + [k.box((w * .5, .012, .016), (-w * .2, -.028, -step / 2 + (q + .5) * step / 5), ink, 0) for q in range(5)]; o.append(k.group(g, (loc[0], loc[1], loc[2] + (i + .5) * step), "rule"))
        return o
    # sign ARCTIC
    sg, sgm = board("ARCTIC", 2.2, .75, (-2.75, -2.7, 0), .48, 8, 1.05); vis([sg], [(A("Arctic") - .3, CUT1)]); fall(sg, A("Arctic"), 5); k.sound("thud", A("Arctic")); k.dust(A("Arctic"), (-2.75, -2.8, .1), .8, "#E9EDF2"); flash(sgm, A("Arctic"), A("Arctic", end=True))
    fj, fjm = board("FROST\nJACKING", 2.3, 1.3, (5.05, .6, 0), .46, -6, .7); fj.parent = GL; vis([fj], [(A("frost") - .3, STEP0)]); fall(fj, A("frost"), 5); k.sound("wood", A("frost")); k.dust(A("frost"), (4.55, .4, .3), .7, "#E9EDF2"); flash(fjm, A("frost"), A("jacking", end=True) - .05)
    pf, pfm = board("PERMAFROST", 3.9, .95, (0, .6, 0), .58, 0, .5); vis([pf], [(A("permafrost") - .3, A("drop") - .25)]); fall(pf, A("permafrost"), 6); k.sound("wood", A("permafrost")); flash(pfm, A("permafrost"), A("permafrost", end=True) - .1)
    ts, tsm = board("THERMOSYPHON", 3.3, .8, (6.5, .95, 0), .4, -4, 2.15); vis([ts], [(A("thermosyphon") - .3, TOI0)]); fall(ts, A("thermosyphon"), 5); k.sound("wood", A("thermosyphon")); k.dust(A("thermosyphon"), (5.9, .8, .2), .7, "#E9EDF2"); flash(tsm, A("thermosyphon"), A("thermosyphon", end=True) - .15)
    # 1 M and 5 M
    r1 = rule(1, .25, (3.35, -.08, .0)); a = A("up") + .05
    for i, o in enumerate(r1): t = a + i * .1; vis([o], [(t - .15, A("But", 3))]); fly(o, t, (0, -3, 0), .15); k.sound("wood", t, -9)
    m1 = boardm.copy(); b1 = k.group([k.box((.95, .06, .55), (0, 0, 0), m1, .02), k.text("1 M", .36, (0, -.036, 0), ink)], (4.05, -.1, .52), "b1"); vis([b1], [(A("meter") - .25, A("But", 3))]); fly(b1, A("meter"), (0, -4, 1), .25); k.sound("thud", A("meter"), -4)
    r5 = rule(5, .5, (1.5, -.08, -5), .3); a, b = A("five") - .05, A("meters")
    for i, o in enumerate(reversed(r5)): t = a + (b - a) * i / 9; vis([o], [(t - .14, A("stays"))]); fly(o, t, (0, -3, 0), .14); k.sound("wood", t, -11)
    m5 = boardm.copy(); b5 = k.group([k.box((1.35, .07, .8), (0, 0, 0), m5, .02), k.text("5 M", .55, (0, -.042, 0), ink)], (2.5, -.12, -2.5), "b5"); vis([b5], [(A("meters") - .28, A("stays"))]); fly(b5, A("meters"), (0, -5, 1), .28); k.sound("thud", A("meters"), -3); flash(m5, A("five") + .02, A("meters", end=True))

    # ------------------------------------------------------------ stilts
    LONG = A("drop")
    def stz(t, x): return hzf(t) - .2 - .8 - x * math.tan(tilt(t))
    s1, s2 = [], []
    bm_ = boxes("bearers", [((0, y, -.1), (5.9, .2, .2)) for y in (.02, 2.5, 4.85)], timber, .012); bm_.parent = H; vis([bm_], [(A("lift"), 1e9)])
    for x in SX:
        for y in (0, 2.5, 4.85):
            o = k.group([k.cyl(.145, 2.2, (0, 0, -.3), stiltm, .012, 28), k.box((.36, .36, .03), (0, 0, .787), steel, .004)], (x, y, 0), "stilt"); s1.append(o); i = SX.index(x); t = A("onto") + .05 + i * .09; t2 = ON
            vis([o], [(t - .2, DRILL0)])
            def lo_(t_, x=x, y=y, t=t): u = max(0, min(1, (t - t_) / .2)); return (x, y - 5 * u * u, stz(t_, x) if t_ > ON else 0)
            bake(o, "location", lo_)
        k.sound("wood", A("onto") + .05 + SX.index(x) * .09, -4)
    k.sound("impact", ON, -3); k.dust(ON, (0, -.2, .1), 2.6, "#B9A98A", 16); flash(stiltm, A("stilts"), A("stilts", end=True) - .1); flash(stiltm, A("up", 2), A("up", 2) + .35); flash(stiltm, A("feet") - .02, A("feet", end=True) + .1)
    for q in range(3): k.sound("wood", JA + q * .5, -2)
    for i, x in enumerate(SX):
        t = LONG + .02 + i * .22
        for y in (0, 2.5, 4.85):
            o = k.group([k.cyl(.145, 5.8, (0, -.03 if y == 0 else 0, -2.1), stiltm, .012, 28), k.box((.36, .36, .03), (0, 0, .787), steel, .004)], (x, y, 0), "longstilt"); vis([o], [(t - .34, 1e9)]); fall(o, t + y * .02, 9, .34); s2.append(o)
        k.sound("thud", t, 0); k.sound("wood", t + .02, -5); k.dust(t, (x, -.1, .05), .8, "#A9967A")
        c = k.cyl(.262, 4.9, (0, 0, 2.45), ice, 0, 36); g = k.group([c], (x, .15, -5.0), "collar"); vis([g], [(A("freeze") - .25, 1e9)]); a, b = A("freeze") - .25 + i * .05, A("in", 3) + .15 + i * .04
        k.key(g, "scale", a, (1, 1, .02), "SINE"); k.key(g, "scale", b, (1, 1, 1))
    k.sound("glass", A("freeze"), 0); k.sound("glass", A("freeze") + .3, -4); k.sound("impact", PLACE, 3); k.sound("wood", PLACE + .03); k.dust(PLACE, (0, -.4, .9), 1.5, "#D9CDB6", 18)

    # frozen topsoil: ice lenses push the ground up
    for i in range(46):
        x, z = R.uniform(-6.5, 6.5), R.uniform(-.92, -.12)
        if min(abs(x - q) for q in SX) < .22: continue
        o = k.ball(1, (x, -.005, z), ice, (.02, .02, .02)); o.rotation_euler[1] = R.uniform(-.12, .12); a = A("freezes") + R.uniform(.05, .7); w, h = R.uniform(.14, .42), R.uniform(.022, .06); vis([o], [(a, STEP0), (DRILL0, A("summer") + .1)]); k.key(o, "scale", a, (.02, .02, .01), "SINE"); k.key(o, "scale", a + 1.0, (w, .035, h))
    for i in range(3): k.sound("glass", A("freezes") + i * .3, -3 - i)
    k.sound("rock", A("swells")); k.sound("rock", JA + .1, -3)
    for x in SX:  # gaps under the lifted stilts fill with ice
        o = k.cyl(.14, 1, (x, .0, 0), ice, 0, 24); vis([o], [(JA + .05, STEP0)]); bake(o, "location", lambda t, x=x: (x, .0, -1.4 + max(.01, stz(t, x)) / 2)); bake(o, "scale", lambda t, x=x: (1, 1, max(.01, stz(t, x))))

    # ------------------------------------------------------------ steps
    step1 = k.group([boxes("st1", [((0, -.3, .1), (1.3, .6, .2))], timber, .012)], (1.35, -.12, 0), "steps1"); step1.parent = GL; vis([step1], [(0, CUT1)])
    stm = timber.copy(); it = [((0, -.45, 1.31), (1.3, .9, .07))] + [((0, -1.03 - i * .27, 1.31 - (i + 1) * .21), (1.2, .3, .06)) for i in range(5)] + [((s * .58, y, .64), (.09, .09, 1.28)) for s in (-1, 1) for y in (-.1, -.82)]
    stairs = k.group([boxes("st2", it, stm, .01), beams("strings", [((s * .6, -.86, 1.2), (s * .6, -2.42, 0), .06, .24) for s in (-1, 1)] + [((s * .62, -.86, 2.15), (s * .62, -2.38, .98), .06, .06) for s in (-1, 1)] + [((s * .62, y, 1.28 - max(0, -y - .86) * .77), (s * .62, y, 2.17 - max(0, -y - .86) * .77), .06) for s in (-1, 1) for y in (-.06, -.86, -1.6, -2.36)] + [((s * .62, -.06, 2.14), (s * .62, -.86, 2.14), .06, .06) for s in (-1, 1)], stm, .008)], (1.35, -.14, 0), "stairs"); stairs.parent = GL; vis([stairs], FRONT[1:])
    flash(stm, A("steps") - .02, A("steps", end=True))

    # ------------------------------------------------------------ drill rig
    HX = SX[2]; DR0, DR1 = A("drill") - .1, A("down") + .05; tipz = track((0, .4), (DR0, .35), (DR1, -5.0), (A("into") - .12, -5.0), (A("into") + .3, .5)); rx = track((0, 0), (A("into") + .3, 0), (A("frozen", 2), 14))
    RG = empty("rig"); bake(RG, "location", lambda t: (HX + rx(t), 0, LG(t) + .14 * S(t))); r_ = []
    for s in (-1, 1): r_.append(boxes("track", [((s * .95, 2.9, .32), (.42, 2.9, .5), 0)] + [((s * .95, 1.5 + i * .2, .32), (.46, .1, .62), 1) for i in range(15)], [dark, k.mat("tread", "#17181A", .8)], .03)); r_ += [c for y in (1.75, 2.3, 2.9, 3.5, 4.05) for c in (k.cyl(.17, .5, (s * .95, y, .3), steel, .02, 24),)]
    for o in r_:
        if o.name.startswith("Cylinder"): o.rotation_euler[1] = math.pi / 2
    r_ += [k.box((1.9, 2.5, .28), (0, 3.0, .76), dark, .05), k.box((1.15, 2.0, 1.15), (.42, 3.3, 1.5), yel, .1), k.box((.95, 1.35, 1.65), (-.62, 2.6, 1.72), yel, .08), k.box((.8, .05, .95), (-.62, 1.91, 1.95), pane, .03), k.box((.05, 1.05, .9), (-1.1, 2.6, 1.95), pane, .03), k.box((1.05, 1.45, .09), (-.62, 2.6, 2.6), dark, .03), k.cyl(.07, .9, (.75, 3.9, 2.4), steel, .01, 16), k.cyl(.1, .16, (-.62, 2.9, 2.72), orange, .02, 20)]
    r_ += [boxes("grille", [((1.01, 2.7 + i * .16, 1.5), (.03, .08, .7)) for i in range(8)], dark), k.text("DRILL", .3, (.42, 2.28, 1.55), ink)]
    MT = 7.4; r_ += [beams("mast", [((s * .27, .55, .15), (s * .27, .55, MT), .11, .11) for s in (-1, 1)] + [((s * .27, .95, .15), (s * .27, .95, MT), .08, .08) for s in (-1, 1)] + [((-.27, .55 + .4 * (i % 2), .4 + i * .5), (.27, .55 + .4 * (i % 2), .4 + i * .5), .06) for i in range(14)] + [((s * .27, .55, .4 + i * .5), (s * .27, .95, .9 + i * .5), .045) for s in (-1, 1) for i in range(13)], yel, .006), beams("ram", [((s * .55, 2.2, .95), (s * .3, .95, 3.4), .1) for s in (-1, 1)], steel), beams("guide", [((-.36, .05, .12), (.36, .05, .12), .06), ((-.36, .05, .12), (-.3, .55, .2), .06), ((.36, .05, .12), (.3, .55, .2), .06)], dark), k.box((.75, .6, .22), (0, .72, MT + .05), yel, .03)]
    hd = empty("head"); par([k.box((.62, .62, .55), (0, .28, .3), yel, .05), k.cyl(.2, .5, (0, 0, .25), dark, .03, 28), k.box((.3, .3, .3), (.3, .15, .75), blue, .04)], hd); hd.parent = RG; bake(hd, "location", lambda t: (0, 0, tipz(t) + 6.2))
    hose = k.tube([(.35, .3, 7.0), (.8, .8, 5.4), (.7, 1.6, 3.4), (.5, 2.4, 2.0)], .035, dark); r_.append(hose); par(r_, RG)
    v, f, N = [], [], 24 * 17
    for i in range(N + 1):
        a = i / 24 * math.tau; z = i / N * 6.0
        for r in (.05, .235): v.append((r * math.cos(a), r * math.sin(a), z))
    f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(N)]; au = k.add("auger", v, f, k.mat("augerm", "#F26A1B", .4, .2, 0, .3), True); sd = au.modifiers.new("s", "SOLIDIFY"); sd.thickness = .025
    ag = k.group([au, k.cyl(.055, 6.2, (0, 0, 3.1), steel, 0, 20), lathe("bit", [(.0, -.14), (.12, .0), (.22, .05), (.05, .1)], dark, 6)], (0, 0, 0), "augerg"); ag.parent = RG; bake(ag, "location", lambda t: (0, 0, tipz(t))); bake(ag, "rotation_euler", lambda t: (0, 0, -t * 11 if DR0 - .3 < t < A("into") + .4 else 0))
    vis([RG], [(DRILL0, A("frozen", 2) + .1)]); k.sound("engine", DRILL0 + .05, -5)
    for i, c in enumerate(holes):
        x = SX[i]
        if x == HX: bake(c, "location", lambda t, x=x: (x, 0, max(-1.8, min(9, min(tipz(t), .5) + 3.2)) if t < DR1 else -1.8 if t < A("freeze") + 3 or True else 9))
        else:
            t = A("into") - .35 + (0, .16, 0, .32)[i]; bake(c, "location", lambda t_, x=x, t=t: (x, 0, 3.4 + (-1.8 - 3.4) * ease((t_ - t) / .22) if t_ > t - .05 else 9)); k.sound("dirt", t + .1); k.dust(t + .12, (x, -.1, .1), 1.0, "#8D7A62")
    clod = [k.mat(f"clod{i}", c, .95, 0, 0, 0, 0, .5, 30) for i, c in enumerate(("#4C3B2E", "#6A5443", "#A9C2D2"))]
    for i in range(80):
        t = DR0 + .15 + i / 80 * (DR1 - DR0); a, sp_ = R.uniform(-2.8, -.3) if i % 3 else R.uniform(0, 6.28), R.uniform(.7, 1.9); o = k.rock(R.uniform(.03, .085), i, clod[2 if i > 30 and i % 2 else i % 2]); vis([o], [(t, A("into") + .2)]); vz = R.uniform(2.6, 4.2); T = 2 * vz / 9.8 + .02
        for u in (0, .25, .5, .75, 1): q = u * T; k.key(o, "location", t + q, (HX + math.cos(a) * sp_ * q * 1.4, max(-.6, math.sin(a) * sp_ * q), .2 + vz * q - 4.9 * q * q), "LINEAR")
    for i in range(4): k.sound("dirt", DR0 + .1 + i * .32)
    mo = k.mound((HX + .95, .75, 0), .75, .42); k.hide(mo, DR0 + .4, A("drop") + .4); k.key(mo, "scale", DR0 + .4, (.1, .1, .05), "SINE"); k.key(mo, "scale", DR1, (1, 1, 1))

    # ------------------------------------------------------------ warmer: thermometer
    thr = k.mat("thred", "#D8261C", .35); col_ = k.cyl(.075, 1, (0, -.07, .5), thr, 0, 20); tcol = k.group([col_], (0, 0, .62), "tcol")
    th = k.group([k.box((.85, .1, 3.0), (0, 0, 1.75), white, .06), k.cyl(.2, .08, (0, -.06, .6), thr, .02), k.box((.12, .03, 2.15), (0, -.045, 1.75), steel, .01), k.box((.1, .1, .8), (0, .06, .1), timber), tcol] + [k.box((.18 if q % 4 else .28, .02, .025), (.24, -.055, .95 + q * .13), ink, 0) for q in range(14)], (-4.15, .55, 0), "thermo"); th.rotation_euler[2] = math.radians(6); vis([th], [(A("Arctic", 2) - .3, A("Here's") - .02)]); fall(th, A("Arctic", 2), 5); k.sound("thud", A("Arctic", 2)); k.dust(A("Arctic", 2), (-4.3, .4, .1), .8, "#B9A98A")
    k.key(tcol, "scale", A("getting") - .1, (1, 1, .55), "SINE"); k.key(tcol, "scale", A("warmer") + .3, (1, 1, 2.05)); flash(thr, A("warmer"), A("warmer", end=True) - .1)

    # ------------------------------------------------------------ thermosyphons
    TB, TT, TR = -4.75, 2.45, .13; TX = (3.75, 4.55, -3.75, -4.0 + .0); TX = (3.75, 4.6, -3.75); tubem = k.mat("tubem", "#C7CED4", .28, .85); finm = k.mat("finm", "#D5DBE0", .3, .8); FZ = [.75 + i * .095 for i in range(17)]
    def tube_closed(x):
        prof = [(.0, TB - .1), (.08, TB - .07), (TR, TB), (TR, TT), (.08, TT + .07), (.0, TT + .1)]; o = [lathe("tube", prof, tubem, 32)]; pr = []
        for z in FZ: pr += [(TR, z - .006), (.36, z - .006), (.36, z + .006), (TR, z + .006)]
        o.append(lathe("fins", pr, finm, 40)); o.append(k.cyl(TR + .03, .12, (0, 0, .5), blue, .01, 32)); return k.group(o, (x, 0, 0), "thermosyphon")
    tubes = [tube_closed(x) for x in TX]
    for i, o in enumerate(tubes): t = A("sealed") + .25 + i * .2; vis([o], [(t - .34, SEC0), (SEC1, 1e9)] if i == 0 else [(t - .34, 1e9)]); fall(o, t, 9, .34); k.sound("metal", t); k.sound("thud", t, -4); k.dust(t, (TX[i], -.1, .15), .7, "#E9EDF2")
    for m in (tubem, finm): flash(m, A("carbon"), A("dioxide", end=True) - .1); flash(m, A("thermosyphon"), A("thermosyphon", end=True) - .15)
    # the sliced one: back half only
    X0 = TX[0]; inner = k.mat("inner", "#5D7080", .45, .3); liqm = k.mat("liquid", "#38A9E8", .08, 0, 0, .8, .12); gasm = k.mat("gas", "#FFF3E2", .35, 0, 0, .5, .35); dropm = k.mat("dropm", "#4FB8F2", .06, 0, 0, .9, .15); chan = k.cyl(TR + .035, 1, (X0, 0, 40), None, 0, 40); chan.scale = (1, 1, 5.1); k.carve(chan)
    k.key(chan, "location", 0, (X0, 0, 40), "CONSTANT"); k.key(chan, "location", SEC0, (X0, 0, -2.35), "CONSTANT"); k.key(chan, "location", SEC1, (X0, 0, 40), "CONSTANT")
    half = [lathe("in", [(.0, TB - .02), (TR - .02, TB + .03), (TR - .02, TT - .02), (.0, TT + .03)], inner, 24, 1, 0, math.pi), lathe("out", [(.0, TB - .1), (TR + .025, TB), (TR + .025, TT), (.0, TT + .1)], tubem, 24, 1, 0, math.pi)]
    half += [boxes("rim", [((s * (TR + .002), .0, (TB + TT) / 2), (.046, .012, TT - TB)) for s in (-1, 1)], tubem), boxes("cap", [((0, .01, TB - .035), (2 * TR + .05, .05, .12)), ((0, .01, TT + .035), (2 * TR + .05, .05, .12))], tubem, .008)]
    pr = []
    for z in FZ: pr += [(TR + .02, z - .008), (.37, z - .008), (.37, z + .008), (TR + .02, z + .008)]
    half.append(lathe("finsH", pr, finm, 24, 1, 0, math.pi)); half.append(lathe("liq", [(.0, TB + .0), (TR - .022, TB + .04), (TR - .022, TB + .78), (.0, TB + .78)], liqm, 24, 1, 0, math.pi)); half.append(boxes("liqf", [((0, .004, TB + .41), (2 * TR - .05, .006, .74))], liqm)); sec = k.group(half, (X0, 0, 0), "section"); vis([sec], [(SEC0, SEC1)])
    B0, B1, ZL = A("soaks") + .15, SEC1, TB + .78
    for i in range(54):  # bubbles in the liquid, then gas puffs all the way up
        r0 = R.uniform(.012, .03); o = k.ball(r0, (X0, 0, TB), gasm); o.visible_shadow = False; per = R.uniform(2.2, 2.9); ph = i / 54; x = R.uniform(-.075, .075); vis([o], [(B0, B1)]); st_ = B0 + ph * per
        def bz(t, per=per, ph=ph, st_=st_):
            if t < st_: return TB + .06
            u = ((t - st_) / per) % 1; return TB + .06 + (.72 * (u / .22) if u < .22 else .72 + (TT - .25 - ZL) * ((u - .22) / .78) ** 1.15)
        def bl(t, x=x, bz=bz, i=i): z = bz(t); return (X0 + x * (1 if z < ZL else 1.05) + .015 * math.sin(t * 7 + i), -.02, z)
        def bs(t, bz=bz, st_=st_): z = bz(t); return (1 if z < ZL else 1.55,) * 3 if t > st_ else (.01,) * 3
        w = [c / k.fps for c in range(round(st_ * k.fps) + 1, round(B1 * k.fps) + 1) if (((c / k.fps) - st_) / per) % 1 < ((((c - 1) / k.fps) - st_) / per) % 1]; bake(o, "location", bl, w); bake(o, "scale", bs, w)
    for i in range(30):  # drops that run back down the wall
        D0 = A("turns", 2) + .1; o = k.ball(R.uniform(.02, .032), (X0, 0, TT), dropm); o.scale = (.8, .8, 1.5); per = R.uniform(1.5, 2.2); st_ = D0 + i / 30 * 1.6; s = -1 if i % 2 else 1; xo = R.uniform(.075, .1); vis([o], [(st_, B1)])
        def dl(t, per=per, st_=st_, s=s, xo=xo): u = ((t - st_) / per) % 1 if t > st_ else 0; return (X0 + s * xo, -.022, TT - .12 - (TT - ZL - .1) * u ** 1.5)
        w = [c / k.fps for c in range(round(st_ * k.fps) + 1, round(B1 * k.fps) + 1) if (((c / k.fps) - st_) / per) % 1 < ((((c - 1) / k.fps) - st_) / per) % 1]; bake(o, "location", dl, w)
    side = lambda z0, h, d0, d1: (lambda u, i, t: ((X0 + (-1 if i % 2 else 1) * (d0 + (d1 - d0) * u), -.12, z0 + h * ((i // 2) % 4) / 3), ((1 if i % 2 else -1), 0, 0)))
    stream(ar, A("soaks") - .1, A("top") + .1, side(TB + .1, 1.1, .95, .3), 8, .95, .34); stream(ab, A("cold") - .1, A("That's", 3), lambda u, i, t: ((X0 - .95 + .55 * u, -.55, .9 + 1.35 * (i % 5) / 4), (1, 0, 0)), 7, 1.0, .33)
    for i in range(4): k.sound("drip", A("soaks") + .3 + i * .45, -2)
    k.sound("splash", A("gas"), -10); k.sound("drip", A("liquid")); k.sound("drip", A("liquid") + .35)
    # nothing plugged in
    pm = k.mat("meter", "#D9DDE0", .4, 0, 0, .3); num = k.mat("num", "#1B1D20", .5); em_ = k.group([k.box((1.0, .24, 1.25), (0, 0, 1.55), pm, .06), k.cyl(.36, .06, (0, -.14, 1.75), white, .01, 40), k.box((.74, .05, .3), (0, -.14, 1.2), num, .02), k.text("0 kWh", .19, (0, -.17, 1.2), lampm), k.box((.1, .1, 1.2), (0, .1, .5), timber)], (5.75, .3, 0), "meterbox")
    for o in em_.children:
        if o.name.startswith("Cylinder"): o.rotation_euler[0] = math.pi / 2
    ndl = k.box((.03, .02, .28), (0, 0, .1), thr, 0); ndp = k.group([ndl], (0, -.19, 1.66), "needle"); ndp.rotation_euler[1] = -1.0; ndp.parent = em_; vis([em_], [(A("uses") - .1, TOI0)]); fall(em_, A("zero") - .05, 5); k.sound("thud", A("zero") - .05); k.dust(A("zero") - .05, (5.75, .2, .2), .7, "#E9EDF2"); flash(pm, A("zero"), A("zero", end=True) + .05)

    # ------------------------------------------------------------ toilet
    def toilet(loc, rot):
        e = empty("toilet", loc); bowl = lathe("bowl", [(.0, .02), (.13, .02), (.12, .16), (.15, .26), (.21, .36), (.225, .42), (.19, .425), (.16, .36), (.08, .24), (.0, .2)], por, 44, 1.25); seat = lathe("seat", [(.225, .425), (.235, .445), (.2, .46), (.15, .455), (.145, .43)], k.mat("seat", "#E9E2D0", .2, 0, 0, .7), 44, 1.25)
        lid = lathe("lid", [(.0, 0), (.22, .0), (.225, .02), (.0, .035)], k.mats["seat"], 44, 1.25); lid.location = (0, .27, .72); lid.rotation_euler[0] = math.radians(80)
        par([bowl, seat, lid, k.box((.5, .22, .42), (0, .42, .66), por, .04), k.box((.54, .26, .05), (0, .42, .89), por, .02), k.cyl(.04, .03, (0, .42, .925), chrome, .005), k.box((.24, .35, .3), (0, .22, .17), por, .05)], e); e.rotation_euler[2] = math.radians(rot); e.scale = (1.25,) * 3; return e
    TO = (-.95, -4.6); wc = toilet((TO[0], TO[1], .12), -18); vis([wc], [(A("toilet") - .3, BUR0)]); fall(wc, A("toilet"), 5); k.sound("thud", A("toilet"), 2); k.sound("impact", A("toilet"), -6); k.dust(A("toilet"), (TO[0], TO[1] - .1, .2), .9, "#E9EDF2")
    for m in (por, k.mats["seat"]): flash(m, A("toilet"), A("toilet", end=True) - .05)

    # ------------------------------------------------------------ buried warm pipe
    bp = [k.tube([(.35, 0, 1.0), (.35, 0, -.7), (.36, 0, -1.2), (.7, 0, -1.35), (1.4, 0, -1.36), (3.0, 0, -1.37), (16, 0, -1.5)], .17, warmp)]
    for i in range(7): c = k.cyl(.205, .16, (1.3 + i * 1.5, 0, -1.36 - i * .015), steel, .01, 28); c.rotation_euler[1] = math.pi / 2; bp.append(c)
    bpg = k.group(bp, (0, 0, 0), "warmpipe"); vis([bpg], [(A("buried") - .28, UTI0)]); k.key(bpg, "location", A("buried") - .28, (0, -5, 1.2), "QUAD", "EASE_IN"); k.key(bpg, "location", A("buried"), (0, 0, 0)); k.key(bpg, "location", A("melts", 2) + .3, (0, 0, 0), "SINE"); k.key(bpg, "location", A("again") + .3, (0, 0, -.2)); k.sound("metal", A("buried")); k.sound("dirt", A("buried"), -3)
    sm2 = lambda u, i, t: ((1.2 + (i * 1.13) % 5.2, -.22, -1.35 + (.25 + .75 * u) * (1 if i % 2 else -1)), (0, 0, 1 if i % 2 else -1)); stream(ar, A("warm", 2), UTI0 - .02, sm2, 11, 1.2, .72); k.sound("drip", A("melts", 2)); k.sound("drip", A("again"), -2)

    # ------------------------------------------------------------ utilidor
    path = [(3.15, 1.9), (9.3, 1.9), (9.3, 24.6)]; segs = []; L = 1.2
    for (xa, ya), (xb, yb) in zip(path, path[1:]):
        d = math.hypot(xb - xa, yb - ya); c = round(d / L)
        for i in range(c): u = (i + .5) / c; segs.append((xa + (xb - xa) * u, ya + (yb - ya) * u, 0 if yb == ya else 90, d / c))
    ZU = .62; P0, P1, Q0, Q1 = A("run"), A("ground", 5), A("insulated") - .15, A("box") - .1
    lidm = galv.copy(); flash(lidm, A("utilidor") + .02, A("utilidor", end=True) - .15); flash(galv, A("utilidor") + .02, A("utilidor", end=True) - .15); pblue, pbrown = k.mat("pblue", "#2F86D6", .35, 0, 0, .4), k.mat("pbrown", "#A85A32", .4, 0, 0, .3)
    for i, (x, y, r, ln) in enumerate(segs):
        u = i / (len(segs) - 1); near = i < 11; g1 = k.group([k.cyl(.12, ln * 1.02, (0, .17, ZU + .3), pblue, 0, 24), k.cyl(.15, ln * 1.02, (0, -.15, ZU + .28), pbrown, 0, 24), boxes("leg", [((0, 0, ZU - .06), (.14, .95, .12)), ((0, -.36, .2), (.12, .12, .8)), ((0, .36, .2), (.12, .12, .8))], timber, .008)], (x, y, 0), "pipes")
        for o in g1.children:
            if o.name.startswith("Cylinder"): o.rotation_euler[1] = math.pi / 2
        g2 = k.group([boxes("tray", [((0, -.42, ZU + .3), (ln * .985, .03, .62), 0), ((0, .42, ZU + .3), (ln * .985, .03, .62), 0), ((0, 0, ZU + .0), (ln * .985, .84, .03), 0), ((0, -.375, ZU + .24), (ln * .98, .06, .44), 1), ((0, .375, ZU + .24), (ln * .98, .06, .44), 1), ((0, 0, ZU + .07), (ln * .98, .7, .1), 1)], [galv, foam])], (x, y, 0), "tray")
        g3 = k.group([boxes("lid", [((0, 0, ZU + .63), (ln * .985, .94, .05))], lidm, .012), boxes("band", [((ln / 2 - .03, 0, ZU + .33), (.07, .96, .7))], steel, .006)], (x, y, 0), "lid")
        for g, t in ((g1, P0 + (P1 - P0) * u ** .6), (g2, Q0 + (Q1 - Q0) * u ** .6), (g3, A("box") + .02 + (A("called") + .25 - A("box")) * u ** .6)):
            g.rotation_euler[2] = math.radians(r); vis([g], [(t - .22, 1e9)]); fall(g, t, 3.5, .22)
            if i % 2 == 0 and near: k.sound("metal", t, -7)
    sn_ = ext("lidsnow", [(-.4, 0), (.4, 0), (.3, .07), (-.3, .07)], 0, 22, snowm); sn_.location = (9.3, 2.2, ZU + .65); vis([sn_], [(A("Congrats") - .05, 1e9)])

    # ------------------------------------------------------------ builder
    J = k.builder((0, 0, 0), 0, 1.0); rt = J["root"]; segb = []
    def gz(t, x=0): return LG(t) + .13 * S(t)
    def outside(x, y, rot, bob=None): return lambda t: ((x, y, gz(t) + (bob(t) if bob else 0)), (0, 0, math.radians(rot)))
    def inside(xf, y, rot): 
        def fn(t):
            x = xf(t) if callable(xf) else xf; p = hw(t, (x, y, FLOOR)); e = (Matrix.Rotation(tilt(t), 3, "Y") @ Matrix.Rotation(math.radians(rot), 3, "Z")).to_euler(); return tuple(p), tuple(e)
        return fn
    def seg(t, fn): segb.append((t, fn))
    zero = dict(armR=(0, -9), armL=(0, 9), elbowR=0, elbowL=0, head=(0, 0), body=(0, 0), legL=0, legR=0, kneeL=0, kneeR=0)
    def reset(t): k.pose(J, t, .02, **zero)
    HEADS = dict(armR=(-150, -36), elbowR=-105, armL=(-150, 36), elbowL=-105, body=(0, 0)); UP = dict(armR=(-165, -20), armL=(-165, 20), elbowR=0, elbowL=0); COLD = dict(armR=(-62, 34), armL=(-62, -34), elbowR=-88, elbowL=-88, body=(8, 0), head=(10, 0))
    seg(0, outside(2.55, -3.0, 150)); k.pose(J, None, armR=(-120, -8), elbowR=-15, armL=(0, 9), head=(-18, 0))
    seg(A("you'd"), lambda t: ((2.55, -3.0, gz(t)), (0, 0, math.radians(150 - 148 * ease((t - A("you'd")) / .4))))); k.pose(J, A("you'd"), .35, armR=(0, -10), elbowR=0, head=(0, 0)); k.pose(J, A("warm") - .05, .22, **UP, head=(-10, 0)); [k.pose(J, A("warm") + .2 + i * .15, .14, armR=(-165, -34 if i % 2 else -8), armL=(-165, 8 if i % 2 else 34)) for i in range(3)]
    seg(CUT1, inside(-1.25, 1.25, 28)); reset(CUT1); k.pose(J, A("your"), .3, armR=(-70, 22), armL=(-70, -22), elbowR=-30, elbowL=-30, head=(6, 0)); k.pose(J, A("it"), .25, armR=(0, -20), armL=(0, 20), elbowR=0, elbowL=0, head=(25, 0)); k.pose(J, A("few") + .2, .3, **UP, head=(0, 0))
    seg(A("few"), inside(slide(-1.25, 1.0, .25, .15), .95, 0)); [k.pose(J, A("kitchen") + i * .24, .22, armR=(-120, -50 if i % 2 else -10), armL=(-120, 10 if i % 2 else 50), body=(-16 if i % 2 else -6, 0), legL=-18 if i % 2 else 8, legR=8 if i % 2 else -18) for i in range(7)]
    seg(INS0, inside(-1.55, .75, -20)); reset(INS0); k.pose(J, INS0 + .08, .25, body=(30, 0), armR=(-60, -4), armL=(-60, 4), head=(20, 0)); k.pose(J, A("insulation") + .1, .3, body=(0, 0), armR=(-35, -40), armL=(-35, 40), elbowR=-75, elbowL=-75, head=(0, 0)); k.pose(J, A("only"), .3, armR=(0, -9), armL=(0, 9), elbowR=0, elbowL=0, head=(22, 0)); k.pose(J, A("sinking") - .1, .3, armR=(-30, -45), armL=(-30, 45), elbowR=-70, elbowL=-70, head=(0, 12))
    seg(A("lift") - .02, outside(4.75, .75, 30)); reset(A("lift") - .02); k.pose(J, A("lift"), .3, **UP, head=(-16, 0)); k.pose(J, A("stilts"), .3, armR=(0, -9), armL=(0, 9), head=(0, 0)); k.pose(J, A("meter"), .25, armR=(-85, 10), head=(0, 12))
    seg(A("freezing"), outside(5.35, 1.1, 20, lambda t: 0)); k.pose(J, A("freezing"), .25, **COLD); [k.pose(J, A("wind") + i * .16, .15, body=(8, 5 if i % 2 else -5), head=(10, -5 if i % 2 else 5)) for i in range(22)]
    k.pose(J, A("drags"), .25, **HEADS, head=(-12, 0))
    fallt, landt = A("the", 8) - .15, A("door") + .16; stp = lambda t: hw(t, (1.35, 0, FLOOR)).z
    def exitf(t):
        if t < fallt: y = .9 - 1.0 * ease((t - A("don't") - .1) / max(.05, fallt - A("don't") - .1)); return (1.35, y, stp(t)), (0, 0, 0)
        u = min(1, (t - fallt) / (landt - fallt)); return (1.35 - .1 * u, -.1 - 2.75 * u, stp(fallt) + .9 * u - (stp(fallt) + .9 - .47) * u * u), (math.radians(90 * ease(u * 1.1)), 0, 0)
    seg(STEP0, exitf); reset(STEP0); k.pose(J, A("don't") + .12, .2, legL=-26, kneeL=16, armR=(-25, -12)); k.pose(J, fallt - .05, .14, **UP, legL=22, legR=-20, head=(-20, 0)); k.pose(J, landt - .06, .14, legL=6, legR=-6, kneeL=70, kneeR=38, head=(-34, 0)); k.sound("impact", landt, 0); k.sound("thud", landt); k.dust(landt, (1.3, -3.3, .1), .95, "#F2F6FA", 20)
    seg(DRILL0, outside(4.1, 1.0, 40)); reset(DRILL0); k.pose(J, DRILL0 + .1, .25, armR=(-95, 0), elbowR=-15, head=(6, 10)); k.pose(J, A("summer"), .25, armR=(0, -9), elbowR=0, head=(24, 0)); k.pose(J, LONG - .1, .25, armR=(-150, -10), head=(-20, 0)); k.pose(J, PLACE - .3, .2, **HEADS, head=(-16, 0)); k.pose(J, PLACE + .25, .2, **UP, head=(-8, 0))
    k.pose(J, A("Arctic", 2), .3, armL=(0, 9), elbowL=0, armR=(-140, 12), elbowR=-100, head=(-8, 20)); k.pose(J, A("warmer"), .25, armR=(-150, 24), elbowR=-80, body=(12, 0), head=(14, 0))
    seg(A("Here's") - .02, outside(2.0, -.0 + .75, -6)); reset(A("Here's") - .02)
    segb.pop(); seg(A("Here's") - .02, outside(4.35, .7, 18)); k.pose(J, A("Here's") + .05, .22, armR=(-160, -8), elbowR=-14, head=(-6, 0)); k.pose(J, A("trick"), .12, armR=(-150, -8), head=(8, 0)); k.pose(J, A("trick") + .14, .12, armR=(-165, -8), head=(-6, 0)); k.pose(J, A("chill"), .25, **COLD)
    seg(A("bury") - .1, outside(6.0, 1.3, 32)); reset(A("bury") - .1); k.pose(J, A("sealed"), .25, armR=(-90, 0), head=(0, 8)); k.pose(J, A("At"), .2, **zero)
    seg(SEC1 - 4.3, outside(7.15, .6, 14)); k.pose(J, A("zero"), .25, armR=(-35, -45), armL=(-35, 45), elbowR=-70, elbowL=-70, head=(0, 14))
    hop = lambda t: .09 * abs(math.sin((t - TOI0) * 9)); seg(TOI0, outside(.75, -4.5, -14, hop)); reset(TOI0); k.pose(J, TOI0 + .02, .1, legL=(-8, 15), legR=(8, -15), kneeL=16, kneeR=16, armR=(-28, 30), armL=(-28, -30), elbowR=-34, elbowL=-34, body=(14, 0)); [k.pose(J, TOI0 + .2 + i * .17, .16, head=(4, 14 if i % 2 else -14)) for i in range(11)]; k.pose(J, A("toilet") + .1, .2, armR=(-88, -30), elbowR=0, head=(4, -28))
    seg(BUR0, inside(-1.2, 1.2, 15)); reset(BUR0); k.pose(J, A("melts", 2), .25, **HEADS, head=(18, 0))
    seg(UTI0, outside(5.6, -.6, 165)); reset(UTI0); k.pose(J, UTI0 + .1, .25, armR=(-120, -10), head=(-4, 0)); k.pose(J, A("box"), .25, **UP, head=(-10, 0))
    seg(A("Congrats") - .05, outside(-1.7, -3.7, 8)); reset(A("Congrats") - .05); k.pose(J, A("Congrats") + .1, .25, **UP, head=(-6, 0)); [k.pose(J, A("Congrats") + .4 + i * .28, .26, armR=(-165, -38 if i % 2 else -8), armL=(-165, 8 if i % 2 else 38)) for i in range(9)]
    segb.sort(key=lambda q: q[0])
    def bf(t):
        f_ = segb[0][1]
        for a, fn in segb:
            if t >= a - 1e-6: f_ = fn
        return f_(t)
    cc = [a for a, _ in segb if a > 0] + [INS0]; bake(rt, "location", lambda t: bf(t)[0], cc); bake(rt, "rotation_euler", lambda t: bf(t)[1], cc)
    k.sound("impact", A("Congrats"), 0); k.sound("rock", A("few") + .4); k.sound("wood", A("kitchen") + .3); k.sound("impact", A("ramp"), -3); k.sound("wood", A("ramp") - .1); k.sound("metal", A("ramp") + .15, -4); k.sound("drip", A("melts")); k.sound("glass", A("frozen"), -2); k.sound("engine", A("lift") - .1, -9); k.sound("whoosh", A("few"), -2)

    # ------------------------------------------------------------ camera
    W = "whip"
    k.shots([
        (0, (-1.5, -16.5, 1.5), (-.1, 0, 2.75), 33),
        (A("you'd") - .1, (3.9, -11.0, 1.3), (1.2, -1.0, 2.35), 37, W),
        (CUT1, (-2.2, -19.5, 2.4), (0, 0, -.1), 38, "cut"),
        (A("and") - .08, (1.6, -13.5, .2), (.1, 0, -.55), 37, W),
        (A("few") - .1, (-3.6, -18.5, 3.2), (0, 0, .4), 36, W),
        (A("your", 2) + .05, (-1.0, -9.8, 2.3), (.25, 1.0, 1.05), 38, W),
        (INS0, (-2.6, -8.4, 2.2), (-.1, 0, .55), 36, "cut"),
        (A("But", 2) - .1, (1.8, -12.0, .6), (.1, 0, -.7), 38, W),
        (A("Now") - .1, (-3.4, -18.0, 2.8), (0, 0, .7), 38, W),
        (LIFT, (3.4, -19.0, 2.2), (.4, 0, 1.0), 36, W),
        (A("Now", 2) - .1, (-2.4, -11.5, 1.1), (.4, .6, .75), 36, W),
        (A("But", 3) - .1, (1.2, -8.6, .9), (.6, 0, -.45), 38, W),
        (A("and", 3) - .1, (3.0, -19.0, 1.6), (.95, 0, 1.2), 35, W),
        (STEP0, (4.4, -10.0, 1.4), (1.1, -1.2, 2.0), 33, "cut"),
        (DRILL0, (3.4, -17.0, 2.0), (.9, 0, .55), 33, "cut"),
        (A("into") - .05, (-1.6, -13.5, 1.4), (0, 0, -.9), 35, W),
        (LONG - .2, (-4.2, -20.5, 3.0), (.3, 0, -.1), 34, W),
        (A("Only", 2) - .1, (2.4, -18.0, 2.2), (-.6, 0, .4), 35, W),
        (A("Here's") - .06, (3.5, -8.0, 1.6), (3.4, .5, 1.25), 36, W),
        (A("let") - .05, (-3.0, -19.5, 2.2), (.1, 0, -.4), 35, W),
        (A("bury") - .1, (5.8, -17.0, 2.2), (1.7, 0, -.6), 35, W),
        (A("At") - .08, (X0 + .35, -4.0, -3.75), (X0, 0, -4.12), 46, W),
        (A("into", 2), (X0 + .3, -3.7, -3.7), (X0, 0, -4.0), 46, "glide"),
        (A("top") - .1, (X0 + .3, -4.4, .9), (X0, 0, .6), 42, "glide"),
        (A("cold") + .1, (X0 - .5, -4.8, 1.75), (X0 - .05, 0, 1.5), 42, "glide"),
        (A("That's", 3) - .05, (6.6, -11.5, 1.6), (5.9, 0, 1.55), 36, W),
        (TOI0, (-.9, -9.4, 1.1), (.0, -4.4, 1.25), 37, "cut"),
        (BUR0, (3.6, -15.5, 1.2), (1.5, 0, -.35), 35, "cut"),
        (UTI0, (11.0, -9.5, 6.4), (6.2, 4.2, .5), 34, "cut"),
        (A("insulated") - .1, (7.2, -2.9, 4.7), (5.6, 2.0, .9), 33, W),
        (A("called") - .05, (12.4, -11.5, 6.6), (6.4, 5.0, .6), 33, W),
        (A("Congrats") - .05, (4.4, -16.5, 2.7), (.25, 0, 2.6), 33, "cut"),
        (A("only", 4) - .15, (-.5, -5.0, .42), (-1.25, 1, .5), 38, W)])
