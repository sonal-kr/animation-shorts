"""Tower crane. One building site: crane at (0,0), slab 10 x 10 m under it, the building behind on the right.
Everything that moves with the crane is baked from plain functions of time, so 20 machines build the same picture."""
import bpy, functools, math, random
from mathutils import Vector, Matrix, noise

TH0 = 215.0                    # direction of the long arm in the first half (degrees)
SEC, ZB = 6.0, .25             # mast section length, height of the mast foot
JZ = 1.35                      # trolley height above the mast top
BX, BY, BW = 4.5, 2.0, 16.0    # building corner and width
FH, NF = 3.0, 24               # floor height, floors
ROOF = .2 + FH * NF
SX, SY = (8.5, 12.5), (2.3, 5.5)  # elevator shaft


def build(k):
    A = functools.lru_cache(None)(k.at)   # the baked motions ask for the same words thousands of times
    R = random.Random(21)
    END = k.words[-1]["e"] + .7
    LAST = math.ceil(END * k.fps) + 2
    D = Vector((math.cos(math.radians(TH0)), math.sin(math.radians(TH0)), 0))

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
        k.s.collection.objects.link(e); e.location, e.rotation_euler = loc, (0, 0, math.radians(rot)); e.scale = scale if isinstance(scale, tuple) else (scale,) * 3; e.parent = parent; return e
    def empty(name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); k.s.collection.objects.link(e); e.location = loc; e.parent = parent; return e
    def par(objs, p):
        for o in objs:
            if o.parent is None: o.parent = p
        return objs
    def island(m, lo=.72, hi=1.2):
        n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]
        geo, mr, hs = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMapRange"), n.new("ShaderNodeHueSaturation")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
        if b.links: l.new(b.links[0].from_socket, hs.inputs["Color"])
        else: hs.inputs["Color"].default_value = b.default_value
        l.new(geo.outputs["Random Per Island"], mr.inputs["Value"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b); return m
    def patchy(m, scale, lo, hi):
        """Large soft light and dark patches, so a big ground never looks tiled."""
        n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]; geo, nz, mr, hs = (n.new("ShaderNode" + q) for q in ("NewGeometry", "TexNoise", "MapRange", "HueSaturation"))
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 6; l.new(geo.outputs["Position"], nz.inputs["Vector"]); l.new(nz.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .33, .66, lo, hi
        l.new(b.links[0].from_socket, hs.inputs["Color"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b); return m
    def flash(m, t0, t1):
        n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket
        y, mx = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeMixShader"); col = (1.0, .66, .01, 1)
        y.inputs["Base Color"].default_value = col; y.inputs["Emission Color"].default_value = col; y.inputs["Emission Strength"].default_value = .25
        l.new(src, mx.inputs[1]); l.new(y.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); s = mx.inputs[0]
        for t, v in ((t0 - .1, 0), (t0, 1), (t1, 1), (t1 + .25, 0)): s.default_value = v; s.keyframe_insert("default_value", frame=k.f(t))
    def beams(name, segs, mat, bevel=0):
        """One mesh of square bars. segs: (start, end, width[, height])."""
        v, f = [], []
        for s in segs:
            p, q, w = Vector(s[0]), Vector(s[1]), s[2] / 2; h = (s[3] if len(s) > 3 else s[2]) / 2; d = (q - p).normalized()
            up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0)); a = d.cross(up).normalized(); b = a.cross(d); i = len(v)
            for c in (p, q): v += [tuple(c + a * x * w + b * y * h) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
        o = k.add(name, v, f, mat)
        if bevel: m = o.modifiers.new("bevel", "BEVEL"); m.width, m.segments = bevel, 2
        return o
    def boxes(name, items, mats, bevel=0):
        """One mesh of boxes. items: (centre, size[, material index])."""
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
    def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
    def track(*keys):
        """Value over time from (t, v) keys, eased between them."""
        def fn(t):
            if t <= keys[0][0]: return keys[0][1]
            for (a, x), (b, y) in zip(keys, keys[1:]):
                if t < b: return x + (y - x) * ease((t - a) / max(b - a, 1e-6))
            return keys[-1][1]
        return fn
    def bake(o, prop, fn, cuts=()):
        """One key per frame, straight lines in between; no blur across cuts."""
        val = fn(0); setattr(o, prop, val); o.keyframe_insert(prop, frame=1); vals = [fn((f - 1) / k.fps) for f in range(1, LAST + 1)]; cf = [round(k.f(c)) - 1 for c in cuts]
        for fc in o.animation_data.action.fcurves:
            if fc.data_path != prop: continue
            i = fc.array_index; pts = fc.keyframe_points; pts.add(LAST - 1); co = []
            for f in range(LAST): v = vals[f]; co += [f + 1, v[i] if hasattr(v, "__len__") else v]
            pts.foreach_set("co", co); pts.foreach_set("interpolation", [1] * LAST)
            for c in cf:
                if 0 < c <= LAST: pts[c - 1].interpolation = "CONSTANT"
            fc.update()
    def fall(o, t, h=5, time=.3):
        x, y, z = o.location
        k.key(o, "location", t - time, (x, y, z + h), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, z), "QUAD", "EASE_OUT")
        k.key(o, "location", t + .08, (x, y, z + .05), "QUAD", "EASE_IN"); k.key(o, "location", t + .16, (x, y, z))
    def fly(o, t, off, time=.35, turn=(0, 0, 0)):
        """Swings in from an offset and snaps into place at t."""
        x, y, z = o.location; r = tuple(o.rotation_euler)
        k.key(o, "location", t - time, (x + off[0], y + off[1], z + off[2]), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, z), "QUAD", "EASE_OUT")
        k.key(o, "rotation_euler", t - time, tuple(a + math.radians(b) for a, b in zip(r, turn)), "QUAD", "EASE_IN"); k.key(o, "rotation_euler", t, r)
        k.key(o, "location", t + .07, (x + off[0] * .012, y + off[1] * .012, z + off[2] * .012)); k.key(o, "location", t + .15, (x, y, z))
    def away(o, t, off, turn, back, time=.75):
        """Is picked off, tumbles out of the picture, and is back in place after `back`."""
        p, r = tuple(o.location), tuple(o.rotation_euler)
        if not o.animation_data: k.key(o, "location", 0, p, "CONSTANT"); k.key(o, "rotation_euler", 0, r, "CONSTANT")
        k.key(o, "location", t, p, "QUAD", "EASE_IN"); k.key(o, "rotation_euler", t, r, "QUAD", "EASE_IN")
        k.key(o, "location", t + time, tuple(a + b for a, b in zip(p, off)), "CONSTANT"); k.key(o, "rotation_euler", t + time, tuple(a + math.radians(b) for a, b in zip(r, turn)), "CONSTANT")
        k.key(o, "location", back, p, "CONSTANT"); k.key(o, "rotation_euler", back, r, "CONSTANT")

    # ------------------------------------------------------------ the important moments
    SLAB0, SLAB1 = A("So", 2) - .04, A("But", 3) - .06          # ground is open
    LAND = A("crane", 2)
    SHAFT0, HERO = A("last") - .42, A("Congrats") - .05
    TIPF, ENDF = A("pulls") - .02, A("over")
    TIPB, ENDB = A("falls") - .08, A("backwards") + .05
    FR0, PUSH0, PUSH1 = A("wrap") + .25, A("pushes"), A("meters", 2) - .02
    GAP = A("gap"); GROW0, GROW1 = A("past") - .02, A("eighty") + .75
    TIE = A("tie"); APART = A("takes")
    N_TALL = 14

    # ------------------------------------------------------------ light and weather
    k.sky(elev=48, azim=-50, turn=150)
    n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1, 1, 1, 1)
    hsv = n.new("ShaderNodeHueSaturation"); l.new(env.outputs[0], hsv.inputs["Color"]); l.new(hsv.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0]); TI, ST, SA, sun = tint.inputs[7], bg.inputs[1], hsv.inputs["Saturation"], k.sun
    def look(t, storm, interp="SINE"):
        for o, p, v in ((sun.data, "energy", .55 if storm else 4.2), (SA, "default_value", .22 if storm else 1), (TI, "default_value", (.44, .49, .55, 1) if storm else (1, 1, 1, 1)), (ST, "default_value", .8 if storm else .95)): k.key(o, p, t, v, interp)
    S0, S1 = A("But", 3) + .1, A("Only") - .35
    look(0, 0); look(S0 - .2, 0); look(A("storm") + .35, 1); look(S1 - .35, 1); look(S1 + .45, 0)
    for t in (A("hits") + .02, A("hits") + .2, A("shoves") + .1):
        k.key(ST, "default_value", t - .04, .8, "CONSTANT"); k.key(ST, "default_value", t, 3.4, "CONSTANT"); k.key(ST, "default_value", t + .07, .8, "SINE"); k.sound("thunder", t, -3)

    # ------------------------------------------------------------ materials
    red = k.mat("red", "#C9261B", .38, 0, 0, .35, 0, .05, 30); redj, redc, redtop = red.copy(), red.copy(), red.copy()
    white, grey, dark, steel, chrome = k.mat("white", "#EFEFEA", .4, 0, 0, .3), k.mat("grey", "#8D9296", .5, .3), k.mat("darkm", "#24272B", .5), k.mat("steel", "#A9AFB4", .32, 1), k.mat("chrome", "#DDE2E6", .08, 1)
    blue, orange, green = k.mat("frame", "#2468B4", .4, 0, 0, .3), k.mat("orange", "#F07A14", .4, 0, 0, .3), k.mat("green", "#2E8B57", .45)
    glass = k.mat("cabglass", "#4D6B78", .05, .2, 0, .8); rope = k.mat("rope", "#1E1F21", .6, .4); conc = k.tex("brushed_concrete", 3.0, tint=(1.5, 1.5, 1.48), bump=.5, spec=.25, sat=.6)
    ballast, slabm = conc.copy(), k.tex("brushed_concrete", 4.0, tint=(1.7, 1.7, 1.66), bump=.5, spec=.3, sat=.5).copy()
    def twoscale(m, f):
        """Blend the photo with a larger, turned copy of itself: hides the repeat on big areas."""
        n, l = m.node_tree.nodes, m.node_tree.links; d = next(q for q in n if q.type == "TEX_IMAGE" and q.image.colorspace_settings.name == "sRGB"); src = d.inputs[0].links[0].from_node
        e = n.new("ShaderNodeTexImage"); e.image, e.projection, e.projection_blend = d.image, "BOX", .25; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = tuple(v * f for v in src.inputs["Scale"].default_value); mp.inputs["Rotation"].default_value[2] = .7
        l.new(src.inputs[0].links[0].from_socket, mp.inputs[0]); l.new(mp.outputs[0], e.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = .55; to = [q.to_socket for q in d.outputs[0].links]
        l.new(d.outputs[0], mx.inputs[6]); l.new(e.outputs[0], mx.inputs[7]); [l.new(mx.outputs[2], q) for q in to]; return m
    gravel = patchy(twoscale(k.tex("gravel_ground_01", 3.4, tint=(1.12, .98, .82), bump=1.1, spec=.12, sat=.9).copy(), .37), .13, .62, 1.12); grassm = patchy(twoscale(k.tex("leafy_grass", 5.0, tint=(.72, 1.32, .5), bump=.9, spec=.1, sat=1.1).copy(), .31), .03, .7, 1.15); asphalt = k.tex("asphalt_02", 4.0, tint=(1.5, 1.5, 1.5), spec=.2)
    wood = k.tex("wood_planks", 1.6, tint=(1.7, 1.35, 1.0)); boardm, ink = k.mat("board", "#F4F1E6", .6), k.mat("ink", "#23211F", .6)
    rulea, ruleb = k.mat("rulea", "#F2C41C", .45), k.mat("ruleb", "#F1EBDC", .5)
    brickm = island(k.mat("bricks", "#B4522F", .8, 0, 0, 0, 0, .35, 30), .72, 1.25); gold = k.mat("gold", "#E8AE2C", .22, 1); lampm = k.mat("lamp", "#FFE9BF", .4, 0, 0, 0, 2.0)
    paintw = k.mat("paint", "#E9E9E4", .6)
    def soil():
        m = k.tex("excavated_soil_wall", 7.0, tint=(1, 1, 1), bump=1.0, spec=.1, sat=.7).copy(); q, w = m.node_tree.nodes, m.node_tree.links
        geo, sep, nz, ad, mr, ramp, sc = (q.new("ShaderNode" + t) for t in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "MapRange", "ValToRGB", "VectorMath")); nz.inputs["Scale"].default_value = .9; ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .6
        w.new(geo.outputs["Position"], sep.inputs[0]); w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], ad.inputs[0]); w.new(sep.outputs["Z"], ad.inputs[2]); mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -9, .5
        w.new(ad.outputs[0], mr.inputs["Value"]); w.new(mr.outputs[0], ramp.inputs[0]); e = ramp.color_ramp.elements
        for i, (z, c) in enumerate(((-9, (.44, .37, .32)), (-5.0, (.56, .46, .38)), (-2.4, (.7, .57, .45)), (-2.2, (.6, .48, .38)), (-.55, (.5, .4, .32)), (-.35, (.36, .3, .25)), (.5, (.42, .35, .28)))):
            el = e[i] if i < 2 else e.new(.5); el.position = (z + 9) / 9.5; el.color = (*c, 1)
        sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 2.5; w.new(ramp.outputs[0], sc.inputs[0]); w.new(sc.outputs[0], q[m["color_node"]].inputs[7]); return m
    soilm = soil()

    # ------------------------------------------------------------ ground
    GX, GYF, GYB, DEEP = (-36, 30), (-52, -5), (-5, 34), 18
    def slab(x, y, depth, name):
        o = k.box((x[1] - x[0], y[1] - y[0], depth), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, -depth / 2), soilm, 0); o.name = name; o.data.materials.append(gravel)
        for p in o.data.polygons:
            if p.normal.z > .5: p.material_index = 1
        return o
    back, front = slab(GX, GYB, DEEP, "ground"), slab(GX, GYF, DEEP, "front")
    k.g, k.gx, k.gy, k.cutters = back, (-14, 14), GYB, []; OUTSIDE = [(0, SLAB0), (SLAB1, 1e9)]; vis([front], OUTSIDE)
    pit = k.box((10, 10.4, 1.6), (0, -.2, 1.2), None, 0); k.carve(pit)
    k.move(pit, [(0, (0, -.2, 1.2)), (SLAB0 + .06, (0, -.2, 1.2)), (A("pour") + .08, (0, -.2, -.5))])
    for i in range(3): k.sound("dirt", SLAB0 + .05 + i * .16)
    k.details(150, 0)
    for i, (o, p) in enumerate(k.bits): z = p[2] * 2.6; o.scale = tuple(v * (1.6 + 1.5 * (i % 5) / 4) for v in o.scale); o.location.z = z; k.bits[i] = (o, (p[0], p[1], z))
    far = 1500
    def quad(name, x0, x1, y0, y1, z, m): return k.add(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], m)
    for x0, x1, y0, y1 in ((-far, GX[0], -far, far), (GX[1], far, -far, far), (GX[0], GX[1], -far, GYF[0]), (GX[0], GX[1], GYB[1], far)): quad("grass", x0, x1, y0, y1, -.02, grassm)
    # roads with kerbs and markings
    marks = []
    for y0, y1 in ((-68, -58), (44, 54)):
        quad("road", -far, far, y0, y1, .0, asphalt); boxes("kerb", [((0, y, .03), (800, .3, .16)) for y in (y0 - .15, y1 + .15)], conc)
        marks += [((x * 6.0, (y0 + y1) / 2, .008), (2.6, .16, .008)) for x in range(-45, 46)]
    quad("roadx", 40, 49, -58, 44, .0, asphalt); marks += [((44.5, y * 6.0, .008), (.16, 2.6, .008)) for y in range(-9, 8)]
    boxes("marks", marks, paintw)
    quad("walk", -200, 200, -57.7, -53.2, .06, k.tex("brushed_concrete", 2.4, tint=(1.35, 1.32, 1.25), spec=.2))
    # distant hills
    v, f = [], []; Q, W = 360, 14
    for j in range(W):
        for i in range(Q):
            a = i / Q * math.tau; r = 1050 + j * 24; p = Vector((math.cos(a) * r, math.sin(a) * r, 0)); u = j / (W - 1)
            v.append((p.x, p.y, math.sin(u * math.pi * .5) * (30 + 46 * abs(noise.fractal(p * .0022, .8, 2.1, 6)) + 26 * noise.noise(p * .0011)) - 2))
    for j in range(W - 1):
        for i in range(Q): a, b = j * Q + i, j * Q + (i + 1) % Q; f.append((a, b, b + Q, a + Q))
    k.add("hills", v, f, k.mat("hill", "#7F9C8E", .95), True)

    # ------------------------------------------------------------ trees and bushes
    leafs = [island(k.mat(f"leaf{i}", c, .55), .6, 1.35) for i, c in enumerate(("#5E8F2E", "#4C7F2A", "#76A038", "#3F7030"))]; bark = k.mat("bark", "#6B5442", .9, 0, 0, 0, 0, .5, 12)
    def tree(seed, h, w, count):
        r = random.Random(seed); v, f = [], []; th = h * .36
        blobs = [(Vector((r.uniform(-w, w) * .55, r.uniform(-w, w) * .55, th + (h - th) * r.uniform(.12, .82))), w * r.uniform(.42, .68)) for _ in range(11)] + [(Vector((0, 0, th + (h - th) * .5)), w * .75)]
        for _ in range(count):
            c, br = blobs[r.randrange(len(blobs))]; d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); p = c + d * br * r.uniform(.72, 1.04); s = r.uniform(.16, .32) * (h / 7) ** .5
            a = (d + Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.4, .9)))).normalized(); x = a.cross(Vector((r.random(), r.random(), .3))).normalized(); y = a.cross(x); i = len(v)
            v += [tuple(p - x * s), tuple(p - y * s * .55 + a * s * .2), tuple(p + x * s), tuple(p + y * s * .55 + a * s * .2)]; f.append((i, i + 1, i + 2, i + 3))
        o = [k.add("leaves", v, f, leafs[seed % 4])]
        if h > 3:
            o.append(k.tube([(0, 0, -.3), (.05, .02, th * .5), (0, 0, th), (.05, 0, h * .62)], .045 * h ** .8, bark))
            for q in range(5): b = blobs[q][0]; o.append(k.tube([(0, 0, th * .85), tuple(b * .5 + Vector((0, 0, th * .5))), tuple(b)], .02 * h ** .8, bark))
        return coll(f"tree{seed}", o)
    trees = [tree(1, 8, 2.9, 2600), tree(2, 10, 3.2, 3000), tree(3, 6.5, 2.4, 2200), tree(4, 9, 2.4, 2600)]; bushes = [tree(5, 1.4, .8, 700), tree(6, 1.1, .9, 700)]
    def scat(c, x, y, z=0): inst(c[R.randrange(len(c))], (x, y, z), R.uniform(0, 360), R.uniform(.8, 1.25))
    for x in range(-150, 151, 9):
        for y in (39.5, 57.5): scat(trees, x + R.uniform(-1.5, 1.5), y + R.uniform(-.6, .6))
    for y in range(-48, 42, 9): scat(trees, -41 + R.uniform(-1, 1), y); scat(trees, 36.5 + R.uniform(-.6, .6), y); scat(trees, 52.5 + R.uniform(-1, 1), y)
    for _ in range(26): scat(trees, R.uniform(-110, -46), R.uniform(-45, 36))
    for _ in range(18): scat(trees, R.uniform(56, 120), R.uniform(-45, 36))
    for _ in range(360):
        a, r = R.uniform(0, math.tau), 90 + 560 * R.random() ** .8; x, y = math.cos(a) * r, math.sin(a) * r
        if y > 60 or y < -130 or abs(x) > 130: scat(trees, x, y)
    for _ in range(60): scat(bushes, R.uniform(-100, 100), R.choice((-52.6, 37.5, 59.5)) + R.uniform(-.5, .5))

    # ------------------------------------------------------------ the city
    wing, frame_ = k.mat("cityglass", "#3B4C58", .08, .3, 0, .6), k.mat("cityframe", "#E4E2DB", .6); shop = k.mat("shop", "#FFE3B0", .4, 0, 0, 0, .5)
    walls = [k.tex("factory_brick", 3.0, tint=c, spec=.15) for c in ((1.7, 1.45, 1.3), (1.35, 1.1, 1.0))] + [k.tex("brushed_concrete", 5, tint=c, spec=.2) for c in ((2.6, 2.4, 2.0), (1.5, 1.85, 2.2), (2.5, 1.6, 1.15), (2.7, 2.65, 2.5))]
    def city(seed):
        r = random.Random(seed); w, d, fl = r.choice((14, 18, 22)), r.choice((12, 14, 16)), r.choice((4, 5, 6, 7, 9, 12)) if seed < 9 else r.choice((15, 18, 22)); h = fl * 3.2 + .8; o = [((0, 0, h / 2), (w, d, h), 0), ((0, 0, h + .15), (w + .5, d + .5, .5), 2)]
        step = r.choice((2.0, 2.4, 3.0)); ww = step * r.uniform(.5, .72); wh = r.uniform(1.5, 2.1)
        for q in range(fl):
            z = q * 3.2 + 1.9
            for L_, off, ax in ((w, d / 2, 0), (w, -d / 2, 0), (d, w / 2, 1), (d, -w / 2, 1)):
                c = int((L_ - 1) / step)
                for i in range(c):
                    u = (i - (c - 1) / 2) * step; s = 1 if off > 0 else -1; m = 3 if q == 0 and seed % 2 else 1
                    fr, gl = ((u, off, z), (ww + .22, .12, wh + .22)), ((u, off + s * .05, z), (ww, .1, wh))
                    if ax: fr, gl = ((off, u, z), (.12, ww + .22, wh + .22)), ((off + s * .05, u, z), (.1, ww, wh))
                    o += [(*fr, 2), (*gl, m)]
            if seed % 3 == 0: o.append(((0, 0, q * 3.2 + .15), (w + .3, d + .3, .3), 2))
        for i in range(3): o.append(((r.uniform(-w * .3, w * .3), r.uniform(-d * .3, d * .3), h + 1.1), (r.uniform(1.5, 3.5), r.uniform(1.5, 3), 1.6), 2))
        return coll(f"city{seed}", [boxes("city", o, [walls[seed % 6], wing, frame_, shop])])
    cities = [city(i) for i in range(12)]
    for ring, (y0, step) in enumerate(((66, 25), (92, 27), (122, 28), (156, 31), (196, 34), (242, 38), (296, 42), (360, 48), (440, 58), (540, 66))):
        x = -y0 * 1.15 - 60
        while x < y0 * 1.15 + 60:
            i = R.randrange(9) if ring < 2 or R.random() < .7 else 9 + R.randrange(3)
            inst(cities[i], (x + R.uniform(-3, 3), y0 + R.uniform(-3, 5), 0), R.choice((0, 0, 180)), R.uniform(.92, 1.15)); x += step + R.uniform(0, 9)
    for sx in (-1, 1):
        for ring in range(9):
            x = sx * (128 + ring * 36 + ring * ring * 2)
            for y in range(-260, 60, 30): inst(cities[R.randrange(9) if R.random() < .8 else 9 + R.randrange(3)], (x + R.uniform(-4, 4), y + R.uniform(-4, 4), 0), 90, R.uniform(.92, 1.15))

    # ------------------------------------------------------------ crane parts (library)
    def lattice(z0, z1, a, bays, w, d):
        """Four posts with zigzag bracing, square of side 2a."""
        c = [(-a, -a), (a, -a), (a, a), (-a, a)]; s = [((x, y, z0), (x, y, z1), w) for x, y in c]; h = (z1 - z0) / bays
        for i in range(bays):
            for j in range(4):
                p, q = c[j], c[(j + 1) % 4]; za, zb = z0 + i * h, z0 + (i + 1) * h
                if (i + j) % 2: p, q = q, p
                s += [((*p, za + .06), (*q, zb - .06), d), ((*c[j], za + .06), (*c[(j + 1) % 4], za + .06), d)]
        return s
    seg = lattice(0, SEC, .94, 4, .2, .1); seg += [((x, y, SEC - .06), (p, q, SEC - .06), .1) for (x, y), (p, q) in zip(((-.94, -.94), (.94, -.94), (.94, .94), (-.94, .94)), ((.94, -.94), (.94, .94), (-.94, .94), (-.94, -.94)))]
    mastm = red.copy()
    def section(m, name):
        pins = boxes("pins", [((x, y, z), (.34, .34, .26)) for x in (-.94, .94) for y in (-.94, .94) for z in (.13, SEC - .13)], steel, .03)
        lad = beams("ladder", [((-.2, .55, 0), (-.2, .55, SEC), .05), ((.2, .55, 0), (.2, .55, SEC), .05)] + [((-.2, .55, .15 + i * .3), (.2, .55, .15 + i * .3), .035) for i in range(20)], steel)
        plat = boxes("plat", [((0, 0, 3.0), (1.7, .5, .05))], grey); return coll(name, [beams("mast", seg, m, .018), pins, lad, plat])
    sec = section(mastm, "section")

    root = empty("crane"); carrier = empty("carrier", (0, 0, ZB + 3 * SEC), root); slew = empty("slew", (0, 0, 0), carrier)
    # turntable, platform, cab, peak
    top = [k.cyl(1.25, .34, (0, 0, .17), dark, .03, 48), k.cyl(1.12, .3, (0, 0, .46), steel, .02, 48), k.box((2.7, 2.5, .28), (0, 0, .72), redtop, .04)]
    top += [k.cyl(.05, .1, (1.17 * math.cos(q / 20 * math.tau), 1.17 * math.sin(q / 20 * math.tau), .37), steel, .008, 6) for q in range(20)]
    top += [boxes("deck", [((0, 2.15, .82), (2.7, 1.9, .07)), ((0, 2.15, .74), (2.5, .1, .14)), ((-1.0, 2.15, .74), (.1, 1.8, .14)), ((1.0, 2.15, .74), (.1, 1.8, .14))], [grey]),
            beams("rail", [((x, y, .85), (x, y, 1.95), .05) for x, y in ((-1.32, 1.3), (-1.32, 2.2), (-1.32, 3.05), (0, 3.05), (1.32, 3.05), (1.32, 2.2), (1.32, 1.3))] + [(p, q, .045) for z in (1.4, 1.95) for p, q in (((-1.32, 1.3, z), (-1.32, 3.05, z)), ((-1.32, 3.05, z), (1.32, 3.05, z)), ((1.32, 3.05, z), (1.32, 1.3, z)))], rulea)]
    pk = []; cs = [(-.8, -.8), (.8, -.8), (.8, .8), (-.8, .8)]; PEAK = 8.2
    for i in range(6):
        z0, z1 = .86 + i * 1.2, .86 + (i + 1) * 1.2; s0, s1 = 1 - .14 * i, 1 - .14 * (i + 1)
        for j in range(4):
            a, b = cs[j], cs[(j + 1) % 4]; pk.append(((a[0] * s0, a[1] * s0, z0), (a[0] * s1, a[1] * s1, z1), .15))
            if i % 2: a, b = b, a
            pk += [((a[0] * s0, a[1] * s0, z0), (b[0] * s1, b[1] * s1, z1), .07), ((cs[j][0] * s1, cs[j][1] * s1, z1), (cs[(j + 1) % 4][0] * s1, cs[(j + 1) % 4][1] * s1, z1), .07)]
    top += [beams("peak", pk, redtop, .012), k.box((.55, .4, .3), (0, 0, PEAK - .08), redtop, .03), k.cyl(.16, .5, (0, 0, PEAK + .05), steel)]; top[-1].rotation_euler[0] = math.pi / 2
    cab = [k.box((1.7, 1.25, .16), (1.0, -1.95, .92), white, .03), k.box((1.7, 1.25, .12), (1.0, -1.95, 2.85), white, .04), k.box((.1, 1.2, 1.85), (.2, -1.95, 1.9), white, .02), k.box((1.5, 1.16, 1.2), (1.02, -1.95, 2.2), glass, .05), k.box((1.62, 1.2, .62), (1.0, -1.95, 1.27), white, .04),
           beams("cabf", [((x, y, 1.5), (x, y, 2.85), .07) for x in (.25, 1.8) for y in (-2.53, -1.37)], white), k.box((.5, .06, .3), (.7, -2.6, 1.25), redtop, .02)]
    top += cab
    # brake lever on the platform
    lever = empty("lever", (.55, 2.5, .86)); leverm = k.mat("lever", "#D8D8D2", .3, .6); par([k.cyl(.035, 1.4, (0, 0, .7), leverm), k.ball(.1, (0, 0, 1.42), k.mat("knob", "#C9261B", .25, 0, 0, .8))], lever)
    bb = k.box((.75, .42, .62), (.55, 2.6, 1.16), dark, .04); bt = k.text("BRAKE", .2, (.55, 2.818, 1.18), rulea); bt.rotation_euler = (math.pi / 2, 0, math.pi); top += [lever, bb, bt]
    par(top, slew)
    # long arm
    jib = empty("jib", (0, 0, 0), slew); s = []; X0, X1, B = 1.3, 25.3, 16; dx = (X1 - X0) / B
    for y in (-.72, .72): s.append(((X0, y, 1.62), (X1, y, 1.62), .15))
    s.append(((X0, 0, 2.95), (X1 - .7, 0, 2.95), .16))
    for i in range(B + 1):
        x = X0 + i * dx; s.append(((x, -.72, 1.62), (x, .72, 1.62), .08))
        if i < B:
            for y in (-.72, .72): s += [((x, y, 1.62), (x + dx / 2, 0, 2.95), .075), ((x + dx / 2, 0, 2.95), (x + dx, y, 1.62), .075)]
            s.append(((x, -.72 if i % 2 else .72, 1.62), (x + dx, .72 if i % 2 else -.72, 1.62), .06))
    jp = [beams("jib", s, redj, .012), beams("ties", [((0, 0, PEAK), (9.6, 0, 3.05), .075), ((0, 0, PEAK), (19.4, 0, 3.05), .075)], steel), boxes("walk", [((13.3, 0, 1.68), (23.6, .4, .04))], grey), k.box((.12, 1.7, .5), (X1 + .05, 0, 1.75), rulea, .02), k.ball(.13, (X1, 0, 2.15), lampm)]
    par(jp, jib)
    trolley = empty("trolley", (18, 0, JZ), jib)
    whl = [k.cyl(.13, .1, (x, y, .24), steel, .01, 20) for x in (-.42, .42) for y in (-.8, .8)]; par([k.box((1.2, 1.7, .14), (0, 0, .1), dark, .02), *whl], trolley)
    for o in whl: o.rotation_euler[0] = math.pi / 2
    hang = empty("hang", (0, 0, 0), trolley); ropes = empty("ropes", (0, 0, 0), hang); par([k.cyl(.028, 1, (x, y, -.5), rope, 0, 8) for x in (-.2, .2) for y in (-.12, .12)], ropes)
    hook = empty("hook", (0, 0, -5), hang); hy = k.mat("hooky", "#F2B705", .35, 0, 0, .4)
    pul = k.cyl(.24, .4, (0, 0, .95), steel, .02); pul.rotation_euler[0] = math.pi / 2
    par([k.box((.62, .34, .5), (0, 0, .82), hy, .05), pul, k.cyl(.07, .3, (0, 0, .5), steel), k.tube([(0, 0, .42), (0, 0, .3), (.13, 0, .2), (.12, 0, .04), (0, 0, 0), (-.13, 0, .06), (-.15, 0, .16)], .05, steel)], hook)
    # short arm with winch, and the four blocks
    cj = empty("counterjib", (0, 0, 0), slew); s = []
    for y in (-.8, .8): s += [((-1.3, y, 1.62), (-8.4, y, 1.62), .2, .3)]
    s += [((-1.3 - i * 1.18, -.8, 1.6), (-1.3 - i * 1.18, .8, 1.6), .1) for i in range(7)]
    winch = k.cyl(.36, 1.0, (-3.4, 0, 2.25), rope); winch.rotation_euler[0] = math.pi / 2
    par([beams("cj", s, redc, .012), boxes("cjdeck", [((-2.9, 0, 1.79), (3.2, 1.5, .05))], grey), beams("cjties", [((0, 0, PEAK), (-7.9, y, 1.75), .075) for y in (-.7, .7)], steel),
         beams("cjrail", [((-1.4 - i * .75, y, 1.8), (-1.4 - i * .75, y, 2.75), .045) for i in range(5) for y in (-.85, .85)] + [((-1.4, y, z), (-4.4, y, z), .04) for y in (-.85, .85) for z in (2.3, 2.75)], rulea),
         winch, k.box((.7, .5, .8), (-2.3, .3, 2.2), white, .03), k.box((.16, 1.3, .7), (-3.4, 0, 2.05), dark, .03)], cj)
    blocks = []
    for i in range(4):
        b = empty(f"block{i}", (-5.05 - i * .84, 0, 1.55), slew); par([k.box((.78, 1.34, 2.7), (0, 0, -.35), ballast, .05), k.box((.62, 1.9, .16), (0, 0, .86), dark, .02)], b)
        for sy in (-1, 1):
            t_ = k.text("4 T", .36, (0, sy * .676, -.95), ink); t_.rotation_euler = (math.pi / 2, 0, math.pi if sy > 0 else 0); t_.parent = b
        blocks.append(b)
    # mast sections
    holders = [empty(f"sec{i}", (0, 0, ZB + SEC * i), root) for i in range(N_TALL + 2)]; secs = [inst(sec, parent=h) for h in holders]
    base = k.group([beams("basecross", [((-1.5, y, .13), (1.5, y, .13), .26) for y in (-.94, .94)] + [((x, -1.5, .13), (x, 1.5, .13), .26) for x in (-.94, .94)], grey, .02)], (0, 0, 0), "base"); base.parent = root

    # ------------------------------------------------------------ crane motion
    def tip(t):
        if t < TIPF or t > SLAB0 - .02 and t: a = 0
        elif t < ENDF: a = 39.3 * ((t - TIPF) / (ENDF - TIPF)) ** 2.2
        elif t < 8.9 and t < A("add") + .02:
            up = A("So") + .02
            a = 39.3 - 3.0 * math.sin(min(1, (t - ENDF) / .26) * math.pi) if t < up else 39.3 * (1 - ease((t - up) / (A("add") - up)))
        elif t < TIPB: a = 0
        elif t < ENDB: a = -70 * ((t - TIPB) / (ENDB - TIPB)) ** 2.2
        else: a = -70 + 4.5 * math.sin(min(1, (t - ENDB) / .3) * math.pi)
        return math.radians(a)
    U = Vector((-D.y, D.x, 0))
    def rootz(t):
        if t < SLAB0: return 0
        if t < LAND: return 14 * (1 - max(0, (t - (LAND - .42)) / .42) ** 2)
        if t < LAND + .2: return .12 * math.sin((t - LAND) / .2 * math.pi)
        return 0
    def rloc(t): a = tip(t); p = D * 1.45 * (1 if a >= 0 else -1); q = p - Matrix.Rotation(a, 3, U) @ p; return (q.x, q.y, q.z + rootz(t))
    CUTS = (SLAB0, SLAB1, SHAFT0, HERO)
    root.rotation_mode = "AXIS_ANGLE"; bake(root, "rotation_axis_angle", lambda t: (tip(t), *U), CUTS); bake(root, "location", rloc, CUTS)
    def topn(t):  # number of sections under the turntable (fractional while climbing)
        if t < PUSH0: return 3
        if t < GROW0: return 3 + ease((t - PUSH0) / (PUSH1 - PUSH0))
        if t < GROW1: return 4 + (N_TALL - 4) * (t - GROW0) / (GROW1 - GROW0)
        if t < A("mostly") + .1: return N_TALL
        return N_TALL + 2 * ease((t - A("mostly") - .05) / 1.25)
    def sway(t):
        """Sideways movement of the mast top (metres, x and y)."""
        c = track((A("wind") - .3, 0), (A("shoves") + .25, .85), (A("arm", 3), .55), (A("sideways") + .1, 1.05), (A("release"), .7), (A("brake") + .1, .75), (A("swings") + .1, .1), (A("wind", 2), 0))(t) + (.07 * math.sin(t * 17) if A("wind") < t < A("brake") else 0)
        g = track((GROW1 - .3, 0), (A("can't") + .2, -5.2), (A("stand") + .22, 1.6), (A("its", 2) + .1, -6.0), (A("So", 4) + .1, 1.7), (TIE - .02, -1.2), (TIE + .14, .12), (TIE + .3, 0))(t)
        s = track((ENDB + 99, 0), (ENDB + 100, 0))(t)
        return Vector((c * .57 + g + s, -c * .82, 0))
    def height(t): return ZB + SEC * topn(t)
    def bend(t, z):
        s, H = sway(t), height(t) - ZB; u = (z - ZB) / H; o = s * u * u; g = s * (2 * u / H); return o, g
    def cloc(t): z = height(t); o, g = bend(t, z); return (o.x, o.y, z - g.length * 0)
    def crot(t): o, g = bend(t, height(t)); return (-g.y, g.x, 0)
    bake(carrier, "location", cloc, CUTS); bake(carrier, "rotation_euler", crot, CUTS)
    for i, h in enumerate(holders):
        zi = ZB + SEC * i
        def hl(t, zi=zi): o, _ = bend(t, zi); return (o.x, o.y, zi)
        def hr(t, zi=zi, i=i):
            a, _ = bend(t, zi); b, _ = bend(t, min(zi + SEC, height(t))); d = (b - a) / SEC; return (-d.y, d.x, 0)
        def hs(t, i=i): return (1, 1, max(.02, min(1, topn(t) - i)) if i >= 4 else 1)
        if i: bake(h, "location", hl, CUTS); bake(h, "rotation_euler", hr, CUTS)
        if i >= 4: bake(h, "scale", hs, CUTS)
    theta_ = track((0, TH0), (A("swings") - .12, TH0), (A("wind", 2) + .1, 338), (A("That's", 2) + .35, 318), (A("weathervaning") + .2, 331), (A("weathervaning") + .9, 324), (S1, 326), (A("building") + .15, 180), (GROW1 + .1, 180), (A("done") - .2, 150), (A("stuck"), 112),
                   (A("So", 5) + .05, 104), (A("smaller") + .75, 38.66), (SHAFT0, 38.66), (SHAFT0 + .02, 204), (HERO, 204), (END + .5, 222))
    def theta(t): return theta_(t) + (2.6 * math.sin(t * 13) + 1.5 * math.sin(t * 29) if A("wind") + .1 < t < A("brake") else 0)
    bake(slew, "rotation_euler", lambda t: (0, 0, math.radians(theta(t))), CUTS)
    PH = 3.25   # top of a slung pallet
    r_ = track((0, 18), (A("So") + .5, 18), (A("hang"), 14), (LAND, 9), (A("building"), 9), (A("trick"), 14), (A("next") - .1, 14), (A("piece") + .1, 4.6), (A("its", 2), 4.6), (A("done"), 16), (A("apart"), 16), (HERO, 13), (END, 9))
    Lg = ZB + 3 * SEC + JZ - PH
    L_ = track((0, 3), (A("arm") + .25, 3), (A("crane") - .1, Lg), (A("first") - .02, Lg), (A("bricks") + .3, Lg - 2.9), (ENDF, Lg - 2.9), (A("So") + .4, 4), (A("hang") - .2, 6), (A("concrete"), Lg), (A("bricks", 2) - .25, Lg), (A("it", 2), Lg - 8), (SLAB0, Lg - 8), (LAND, 5), (A("building"), 5), (A("trick"), 12.7), (FR0 - .1, 12.7),
               (FR0 + .9, 11.0), (A("crane", 5) + .1, 11.0), (A("own") + .12, .45), (A("past"), .45), (GROW1, 4), (A("So", 5) - .5, 4), (A("smaller"), 5), (A("roof") - .02, 5.0), (A("takes"), 2.2), (HERO, 24), (END, 21))
    ROOFL = lambda t: height(t) + JZ - ROOF - 4.9   # rope that puts the roof crane down
    def ropeL(t):
        a = tip(t); L = L_(t)
        if TIPF < t < A("add"): z = (height(t) + JZ) * math.cos(a) - (18 - 1.45) * math.sin(a); L = min(L if t < ENDF else 99, max(.5, z - (1.2 if t > TIPF + .55 else 0))) if t < A("So") else L
        if A("So", 5) - .4 < t < A("takes") - .1: L = 1.2 + (ROOFL(t) - 1.2) * ease((t - A("smaller")) / (A("roof") - .04 - A("smaller")))
        return L
    bake(trolley, "location", lambda t: (r_(t), 0, JZ), CUTS); bake(hang, "rotation_euler", lambda t: (0, -tip(t), 0), CUTS)
    bake(ropes, "scale", lambda t: (1, 1, max(.05, ropeL(t) - 1.0)), CUTS); bake(hook, "location", lambda t: (0, 0, -ropeL(t)), CUTS)
    def hookz(t): return height(t) + JZ - ropeL(t)

    # when each part exists
    ON, OFF = (0, SLAB0), (LAND - .45, SHAFT0)
    jib_t = A("arm") + .02
    vis([jib], [(0, SLAB0), (LAND - .45, SHAFT0), (HERO, 1e9)]); fly(jib, jib_t, (2.5, 0, 9), 1.55, (0, -9, 0)); k.sound("metal", jib_t, 2); k.sound("impact", jib_t, -5); k.sound("whoosh", .35, -3)
    vis([cj], [(A("arm", 2) - .4, SLAB0), (LAND - .45, SHAFT0), (HERO, 1e9)]); fly(cj, A("arm", 2), (-7, 0, 6), .4, (0, 14, 0)); k.sound("metal", A("arm", 2), 1); k.sound("impact", A("arm", 2), -7)
    BT = (A("sixteen"), A("tons"), A("concrete"), A("concrete") + .5)
    for b, t in zip(blocks, BT): vis([b], [(t - .3, SLAB0), (LAND - .45, SHAFT0), (HERO, 1e9)]); fall(b, t, 6); k.sound("thud", t, 1); k.sound("rock", t, -7)
    flash(ballast, A("counterweight"), A("counterweight") + .7)
    P = [(0, SLAB0), (LAND - .45, SHAFT0), (HERO, 1e9)]
    vis([o for o in slew.children if o not in (jib, cj, *blocks)], P); vis(secs[:3], P); vis([base], [(0, SLAB0)])
    vis([secs[3]], [(GAP, SHAFT0), (HERO, 1e9)])
    for i in range(4, N_TALL): t = GROW0 + (i - 4) / (N_TALL - 4) * (GROW1 - GROW0); vis([secs[i]], [(t, SHAFT0), (HERO, 1e9)]); k.sound("metal", t, -5)
    vis(secs[N_TALL:], [(A("mostly") + .05, 1e9)]); k.sound("metal", A("built", 2) + .1, 1)
    k.sound("metal", LAND, 2); k.sound("impact", LAND); k.dust(LAND, (0, 0, .25), 2.2, n=16)
    # falls
    for t, r in ((ENDF, 32.0), (ENDB, -20.7)): p = D * r; k.dust(t, (p.x, p.y, .2), 3.2, n=18); k.sound("impact", t, 2); k.sound("metal", t, 3); k.sound("thunder", t, -6); k.sound("metal", t + .12, -2)
    k.sound("wood", TIPF + .1, -4); k.sound("metal", TIPF + .3, -6); k.sound("metal", TIPB + .1, -5)
    flash(redj, A("crane"), A("crane") + .42); flash(redtop, A("crane"), A("crane") + .42); flash(mastm, A("crane"), A("crane") + .42)
    for m in (redj, redtop, redc, mastm):
        if m is not mastm: flash(m, A("itself"), A("itself") + .45)
        flash(m, A("tower", 2), A("crane", 8) + .35)
    k.sound("engine", A("first"), -8)

    # ------------------------------------------------------------ brick pallets
    def stack(nx=4, ny=7, nz=8): return [((-.72 + i * .48, -.69 + j * .23, .32 + q * .2), (.45, .21, .185)) for q in range(nz) for i in range(nx) for j in range(ny)]
    def pallet(name):
        p = [boxes("pal", [((0, y, .18), (1.95, .2, .05)) for y in (-.7, -.35, 0, .35, .7)] + [((x, 0, .09), (.14, 1.6, .12)) for x in (-.85, 0, .85)], wood, .01), boxes("bricks", stack(), brickm, .012)]
        sl = empty("sling"); par([beams("slings", [((x, y, 0), (x * .96, y * .96, 1.75), .035) for x in (-.98, .98) for y in (-.8, .8)] + [((x * .96, y * .96, 1.75), (0, 0, PH), .035) for x in (-.98, .98) for y in (-.8, .8)], rulea), k.ball(.09, (0, 0, PH), steel)], sl)
        return k.group([*p, sl], (0, 0, 0), name), sl, p[0], p[1]
    P1, sl1, pw1, pb1 = pallet("pallet1"); p18 = D * 18; P1.rotation_euler[2] = math.radians(20)
    def p1z(t): return 0 if t < A("first") - .02 or t > ENDF else max(0, hookz(t) - PH) if t < TIPF else max(0, (height(t) + JZ) * math.cos(tip(t)) - 16.55 * math.sin(tip(t)) - (Lg - 2.9) - PH)
    HIT = next(t for t in (TIPF + i / 60 for i in range(200)) if p1z(t) <= 0)
    bake(P1, "location", lambda t: (p18.x, p18.y, p1z(t)))
    vis([pw1], [(0, SLAB0)]); vis([pb1, sl1], [(0, HIT)])
    bm = k.box((.45, .21, .185), (0, 0, -99), brickm, .012)
    ang = math.radians(20)
    for i, (c, _) in enumerate(stack()):
        if i % 2 and i < 170: continue
        o = bpy.data.objects.new("brick", bm.data); k.s.collection.objects.link(o); o.modifiers.new("b", "BEVEL").width = .012; x, y = c[0] * math.cos(ang) - c[1] * math.sin(ang), c[0] * math.sin(ang) + c[1] * math.cos(ang)
        a, v0 = R.uniform(0, math.tau), R.uniform(.3, 2.6) * (.4 + c[2] / 2); q = Vector((p18.x + x + math.cos(a) * v0 + D.x * v0 * .5, p18.y + y + math.sin(a) * v0 + D.y * v0 * .5, .1 + (.19 if R.random() < .2 else 0)))
        T = HIT + R.uniform(0, .18); T2 = T + .35 + c[2] * .12; rot = [R.uniform(-3, 3), R.uniform(-3, 3), R.uniform(-3, 3)]; end = (R.choice((0, 0, math.pi / 2)), 0, R.uniform(0, 6))
        vis([o], [(HIT, SLAB0)]); k.key(o, "location", T, (p18.x + x, p18.y + y, c[2]), "LINEAR"); k.key(o, "rotation_euler", T, (0, 0, ang), "LINEAR")
        m = Vector((p18.x + x, p18.y + y, c[2])).lerp(q, .5); k.key(o, "location", (T + T2) / 2, (m.x, m.y, c[2] * .75 + .3), "LINEAR"); k.key(o, "location", T2, tuple(q)); k.key(o, "rotation_euler", T2, end)
    k.dust(HIT, (p18.x, p18.y, .3), 1.8, color="#B98A72"); k.sound("rock", HIT, 1); k.sound("thud", HIT)
    P2, sl2, _, _ = pallet("pallet2"); p14 = D * 14; P2.location = (p14.x, p14.y, 0); P2.rotation_euler[2] = math.radians(20); vis([P2], [(A("hang") - .1, SLAB0)])
    t = A("unhook") + .12; k.key(sl2, "scale", t, (1, 1, 1), "QUAD", "EASE_IN"); k.key(sl2, "scale", t + .22, (1.03, 1.03, .56)); k.sound("metal", t, 0); k.sound("whoosh", t + .1, -5)

    # ------------------------------------------------------------ portable toilet: it was in the wrong place
    tb = k.mat("toilet", "#1F7FC4", .4, 0, 0, .2); TP = -D * 20.2
    wc = k.group([k.box((1.2, 1.2, 2.2), (0, 0, 1.15), tb, .06), k.box((1.32, 1.32, .16), (0, 0, 2.3), white, .06), k.box((.92, .05, 1.85), (0, -.61, 1.08), white, .03), k.box((.8, .05, .5), (0, -.63, 1.6), tb, .02), k.cyl(.05, .5, (.4, .4, 2.55), dark), k.box((.1, .06, .18), (.34, -.66, 1.05), dark, .02), k.text("WC", .3, (0, -.665, 1.6), boardm), k.box((1.3, 1.3, .1), (0, 0, .05), dark, .02)], (TP.x, TP.y, 0), "wc")
    wc.scale = (1.35,) * 3; wc.rotation_euler[2] = .15; k.key(wc, "scale", ENDB - .03, (1.35,) * 3, "LINEAR"); k.key(wc, "scale", ENDB + .03, (1.75, 1.75, .13)); vis([wc], [(0, SLAB0)])
    for i, (o, dx, dy, h) in enumerate(((k.box((1.75, 1.75, .2), (0, 0, 0), white, .06), -7.5, -13, 7), (k.box((1.2, .08, 2.4), (0, 0, 0), white, .04), -1.5, -15, 5), (k.box((1.6, .1, 1.4), (0, 0, 0), tb, .04), -10.5, -8.5, 6))):
        vis([o], [(ENDB, SLAB0)])
        for q in range(9): u = q / 8; k.key(o, "location", ENDB + u * .85, (TP.x + dx * u, TP.y - 1 + dy * u, 2.2 * (1 - u) + .12 + 4 * h * u * (1 - u)), "LINEAR"); k.key(o, "rotation_euler", ENDB + u * .85, ((1.571 if i else 0) + (1 - u) * 7, (1 - u) * 5 * (i - 1), u * 2 + i), "LINEAR")
    flat = k.group([k.box((2.1, 2.0, .1), (0, 0, .06), tb, .03), k.box((1.2, 1.9, .07), (.5, .3, .14), white, .03), k.cyl(.07, .7, (-.7, .5, .16), dark)], (-9.5, -13, 0), "wcflat"); flat.rotation_euler[2] = .6; vis([flat], [(SLAB1, 1e9)])

    # ------------------------------------------------------------ slab
    cage = beams("rebar", [((x * .5, -4.9, z), (x * .5, 4.9, z), .045) for x in range(-9, 10) for z in (-1.05, -.2)] + [((-4.9, y * .5, z), (4.9, y * .5, z), .045) for y in range(-9, 10) for z in (-1.0, -.15)] + [((x, y, -1.05), (x, y, -.15), .04) for x in (-4.5, -2.5, 0, 2.5, 4.5) for y in (-4.88, -2, 2)], k.mat("rebar", "#8A4B2C", .6, .6))
    t = A("pour"); vis([cage], [(SLAB0 + .2, 1e9)]); fall(cage, t - .05, 6, .28); k.sound("metal", t - .05)
    slabo = k.box((9.98, 9.99, 1.36), (0, .002, -.6), slabm, .02); vis([slabo], [(t, 1e9)]); k.key(slabo, "location", t + .02, (0, .002, -2.0), "SINE"); k.key(slabo, "location", A("slab") - .02, (0, .002, -.6)); flash(slabm, A("slab"), A("slab") + .4)
    for q in range(3): k.sound("splash", t + .1 + q * .35, -7)
    # mixer truck with a chute
    TR = empty("truck", (9.6, -.5, 0)); tw = k.mat("tyre", "#1B1C1E", .8); drum = empty("drum", (.4, 1.2, 2.55), TR); v, f = [], []; prof = ((-2.6, .55), (-2.3, .9), (-1.1, 1.32), (.5, 1.38), (1.7, 1.0), (2.3, .62)); S = 40
    for y, r in prof: v += [(r * math.cos(a / S * math.tau), y, r * math.sin(a / S * math.tau)) for a in range(S)]
    for i in range(len(prof) - 1): f += [(i * S + a, (i + 1) * S + a, (i + 1) * S + (a + 1) % S, i * S + (a + 1) % S) for a in range(S)]
    dm = [k.add("drum", v, f, white, True)]
    for q in range(2): dm.append(k.tube([(1.0 * (1.4 - .1 * abs(i - 8) / 8 * 3) * math.cos(i * .55 + q * math.pi), -2.1 + i * .24, 1.0 * (1.4 - .1 * abs(i - 8) / 8 * 3) * math.sin(i * .55 + q * math.pi)) for i in range(17)], .06, orange))
    par(dm, drum); drum.rotation_euler[0] = math.radians(10); k.key(drum, "rotation_euler", SLAB0, (math.radians(10), 0, 0), "LINEAR"); k.key(drum, "rotation_euler", SLAB1, (math.radians(10), 5.5, 0), "LINEAR")
    tr = [k.box((1.0, 8.2, .35), (.4, 1.6, .95), dark, .04), k.box((2.4, 1.9, 2.1), (.4, 5.0, 2.0), orange, .16), k.box((2.1, .1, .85), (.4, 5.95, 2.5), glass, .04), k.box((.06, 1.0, .75), (-.83, 5.1, 2.5), glass, .03), k.box((.06, 1.0, .75), (1.63, 5.1, 2.5), glass, .03), k.box((2.5, .25, .5), (.4, 6.05, .95), dark, .06), k.box((1.5, .3, .9), (.4, -1.4, 1.6), dark, .04)]
    for y in (-1.0, .4, 4.9):
        for x in (-.7, 1.5): w = k.cyl(.55, .42, (x, y, .55), tw, .06, 32); w.rotation_euler[1] = math.pi / 2; h = k.cyl(.26, .46, (x, y, .55), steel, .03, 24); h.rotation_euler[1] = math.pi / 2; tr += [w, h]
    ch = beams("chute", [((-.2, -1.3, 2.3), (-5.4, -2.2, 1.0), .6, .06), ((-.2, -1.0, 2.42), (-5.4, -1.9, 1.12), .05, .24), ((-.2, -1.6, 2.42), (-5.4, -2.5, 1.12), .05, .24)], grey); tr.append(ch); par(tr, TR); vis([TR], [(SLAB0, SLAB1)])
    st = k.tube([(4.4, -2.68, 1.12), (4.0, -2.75, .95), (3.75, -2.8, .2), (3.7, -2.8, -1.1)], .2, slabm); vis([st], [(t, A("ten"))])
    # rules and boards
    def board(txt, w, h, loc, size): return k.group([k.box((w, .07, h), (0, 0, 0), boardm, .02), k.text(txt, size, (0, -.042, 0), ink)], loc, "board")
    def rule(length, step, loc, axis, w=.3, m=(rulea, ruleb)):
        o = []; c = round(length / step)
        for i in range(c):
            p = (i + .5) * step; g = [k.box((step, .06, w) if axis == "x" else (w, .06, step), (0, 0, 0), m[i % 2], .01)]
            g += [k.box((.02, .012, w * .5) if axis == "x" else (w * .5, .012, .02), (-step / 2 + (q + .5) * step / 5, -.034, w * .2) if axis == "x" else (-w * .2, -.034, -step / 2 + (q + .5) * step / 5), ink, 0) for q in range(5)]
            o.append(k.group(g, (loc[0] + p, loc[1], loc[2]) if axis == "x" else (loc[0], loc[1], loc[2] + p), "rule"))
        return o
    rl = rule(10, 1, (-5, -5.1, .28), "x", .34); a, b = A("ten"), A("wide") - .05
    for i, o in enumerate(rl): t = a + (b - a) * i / 9; vis([o], [(t - .16, SLAB1)]); fall(o, t, 2, .16); k.sound("wood", t, -11)
    b10 = board("10 M", 2.2, 1.0, (0, -5.16, 1.05), .72); vis([b10], [(A("meters") - .28, SLAB1)]); fall(b10, A("meters"), 5, .28); k.sound("thud", A("meters"), -4)
    rv = rule(1.3, .325, (-3.9, -5.08, -1.28), "z", .34); a = A("over", 3)
    for i, o in enumerate(rv): t = a + i * .1; vis([o], [(t - .14, SLAB1)]); fly(o, t, (0, -3, 0), .14); k.sound("wood", t, -9)
    b13 = board("1.3 M", 1.9, .8, (-2.5, -5.12, -.65), .56); vis([b13], [(A("meter") - .1, SLAB1)]); fly(b13, A("thick") - .05, (0, -4, 0), .25); k.sound("thud", A("thick") - .05, -4)
    # anchors with big nuts
    for i, (x, y) in enumerate(((-.94, -.94), (.94, -.94), (.94, .94), (-.94, .94))):
        g = k.group([k.box((.72, .72, .1), (0, 0, .15), steel, .02), k.box((.36, .36, .5), (0, 0, .4), grey, .02)], (x, y, 0), "anchor"); vis([g], [(A("bolt", 2) - .3, 1e9)]); fall(g, A("bolt", 2) + i * .07, 4, .25); k.sound("metal", A("bolt", 2) + i * .07, -6)
        for j, (a, b) in enumerate(((-.27, -.27), (.27, -.27), (.27, .27), (-.27, .27))):
            nut = k.group([k.cyl(.075, .09, (0, 0, .045), chrome, .012, 6), k.cyl(.035, .24, (0, 0, .09), steel, .004, 12)], (x + a, y + b, .2), "nut"); t = A("down") + .1 + .03 * j + .05 * i; vis([nut], [(t - .4, 1e9)])
            k.key(nut, "location", t - .4, (x + a, y + b, .75), "QUAD", "EASE_IN"); k.key(nut, "location", t, (x + a, y + b, .2)); k.key(nut, "rotation_euler", t - .4, (0, 0, 14), "LINEAR"); k.key(nut, "rotation_euler", t, (0, 0, 0), "LINEAR")
    for q in range(3): k.sound("metal", A("down") + q * .1, -5)

    # ------------------------------------------------------------ storm: rain, leaves, streaks
    rainm = bpy.data.materials.new("rain"); rainm.use_nodes = True; q, w = rainm.node_tree.nodes, rainm.node_tree.links; q.remove(q["Principled BSDF"]); em, tp, mx = q.new("ShaderNodeEmission"), q.new("ShaderNodeBsdfTransparent"), q.new("ShaderNodeMixShader"); em.inputs[0].default_value = (.75, .85, 1, 1); em.inputs[1].default_value = .7; mx.inputs[0].default_value = .3
    w.new(tp.outputs[0], mx.inputs[1]); w.new(em.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
    V = Vector((13, 2, -26)); T0, T1 = A("storm") - .3, S1 + .3; v, f = [], []; u = V.normalized()
    for i in range(11000):
        p = Vector((R.uniform(-80, 36), R.uniform(-44, 26), R.uniform(0, 48 + 26 * (T1 - T0)))); i0 = len(v); L = R.uniform(.7, 1.5); g = .011
        v += [(p.x - g, p.y, p.z), (p.x + g, p.y, p.z), (p.x + g - u.x * L, p.y - u.y * L, p.z - u.z * L), (p.x - g - u.x * L, p.y - u.y * L, p.z - u.z * L)]; f.append((i0, i0 + 1, i0 + 2, i0 + 3))
    rain = k.add("rain", v, f, rainm); rain.visible_shadow = False; vis([rain], [(T0, T1)]); k.key(rain, "location", T0, (0, 0, 0), "LINEAR"); k.key(rain, "location", T1, tuple(V * (T1 - T0)), "LINEAR")
    for c in range(3):
        v, f = [], []
        for i in range(60):
            p = Vector((R.uniform(-40, 30), R.uniform(-34, 10), R.uniform(1, 30))); s_ = R.uniform(.1, .22); a = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized(); b = a.cross(Vector((0, .3, 1))).normalized(); i0 = len(v); v += [tuple(p - a * s_), tuple(p - b * s_ * .5), tuple(p + a * s_), tuple(p + b * s_ * .5)]; f.append((i0, i0 + 1, i0 + 2, i0 + 3))
        o = k.add("debris", v, f, leafs[c]); vis([o], [(T0 + .5, S1)]); k.key(o, "location", T0 + .5, (-34 - c * 9, 0, 0), "LINEAR"); k.key(o, "location", S1, (70 - c * 9, 6, 4), "LINEAR")
    k.sound("whoosh", A("wind"), 1); k.sound("whoosh", A("shoves"), 0); k.sound("metal", A("arm", 3), -3); k.sound("whoosh", A("swings"), 1)
    t0, t1 = A("release") + .05, A("brake") + .05; k.key(lever, "rotation_euler", t0, (0, math.radians(12), 0), "SINE"); k.key(lever, "rotation_euler", t1, (0, math.radians(-13), 0)); k.sound("metal", t1 - .1, 3); flash(leverm, A("brake"), A("brake") + .4)
    lever.rotation_euler = (0, math.radians(12), 0)
    # golden rooster on the peak
    out = [(-1.0, .55), (-1.15, 1.1), (-.95, 1.5), (-.7, 1.55), (-.75, 1.15), (-.55, .95), (-.2, .9), (.15, 1.05), (.3, 1.45), (.32, 1.75), (.42, 1.95), (.5, 1.82), (.58, 1.98), (.66, 1.82), (.76, 1.9), (.78, 1.66), (1.0, 1.55), (.78, 1.46), (.8, 1.25), (.68, 1.2), (.66, .85), (.45, .5), (.1, .32), (.12, .1), (-.12, .1), (-.14, .32), (-.55, .38)]
    nq = len(out); rv_ = [(x, y, z) for y in (-.05, .05) for x, z in out]; ro = k.add("rooster", rv_, [tuple(range(nq)), tuple(range(2 * nq - 1, nq - 1, -1))] + [(i, i + nq, (i + 1) % nq + nq, (i + 1) % nq) for i in range(nq)], gold)
    vane = empty("vane", (0, 0, PEAK + .3), carrier); arrow = beams("arrow", [((-1.5, 0, .02), (1.5, 0, .02), .09), ((1.5, 0, .02), (1.15, 0, .3), .09), ((1.5, 0, .02), (1.15, 0, -.26), .09), ((-1.5, 0, .02), (-1.8, 0, .3), .09), ((-1.5, 0, .02), (-1.8, 0, -.26), .09)], gold); pole = k.cyl(.05, .7, (0, 0, -.2), gold)
    turner = empty("turner", (0, 0, .2), vane); par([ro, arrow], turner); par([pole], vane); vis([vane], [(A("weathervaning") - .35, GROW0 + .2)]); fall(vane, A("weathervaning"), 6, .35); k.sound("pop", A("weathervaning")); k.sound("glass", A("weathervaning"), -8)
    bake(turner, "rotation_euler", lambda t: (0, 0, math.radians(theta(t) if t > A("weathervaning") + .6 else theta(t) + 200 * (1 - ease((t - A("weathervaning") + .3) / .9)))))

    # ------------------------------------------------------------ climbing frame
    cage_ = empty("climb", (0, 0, 0), carrier); a_, zt, zl = 1.5, -.15, -9.3; sides = {}
    def panel(ax, sgn, z0, z1):
        pt = (lambda u, z: (u, sgn * a_, z)) if ax == "y" else (lambda u, z: (sgn * a_, u, z)); s = []; b = max(1, round((z1 - z0) / 2.3)); h = (z1 - z0) / b
        for i in range(b):
            q = 1 if i % 2 else -1; s += [(pt(-q * a_, z0 + i * h), pt(q * a_, z0 + (i + 1) * h), .1), (pt(-a_, z0 + i * h), pt(a_, z0 + i * h), .13)]
        return s + [(pt(-a_, z1), pt(a_, z1), .16)]
    post = lambda x, y: ((x, y, zl), (x, y, zt), .2)
    segs = {"front": [post(-a_, -a_), post(a_, -a_)] + [((-a_, -a_, z), (a_, -a_, z), .16) for z in (zl, zl + 1.4, zl + 2.8, zt)] + [((-a_, -a_, zl), (a_, -a_, zl + 1.4), .1), ((a_, -a_, zl + 1.4), (-a_, -a_, zl + 2.8), .1)],
            "back": panel("y", 1, zl, zt) + [post(-a_, a_), post(a_, a_)], "right": panel("x", 1, zl, zt), "left": panel("x", -1, zl, zl + 2.8) + [((-a_, -a_, zt), (-a_, a_, zt), .18)]}
    offs = {"front": (0, -9, 0), "back": (0, 9, 0), "right": (9, 0, 0), "left": (-9, 0, 0)}
    for i, (nme, s) in enumerate(segs.items()):
        o = empty(nme, (0, 0, 0), cage_); g = [beams(nme, s, blue, .015)]
        dx_, dy_ = {"front": (0, -1), "back": (0, 1), "right": (1, 0), "left": (-1, 0)}[nme]
        for z in (zl + .1, zl + 2.9):
            c = (dx_ * (a_ + .45), dy_ * (a_ + .45), z); g.append(boxes("wp", [(c, (3.9 if dy_ else .8, 3.9 if dx_ else .8, .06))], grey)); e_ = a_ + .85; rl_ = []
            for u in (-1.9, -.95, 0, .95, 1.9): p = (u, dy_ * e_) if dy_ else (dx_ * e_, u); rl_.append(((*p, z), (*p, z + 1.05), .045))
            for zz in (.55, 1.05): p, q = ((-1.95, dy_ * e_), (1.95, dy_ * e_)) if dy_ else ((dx_ * e_, -1.95), (dx_ * e_, 1.95)); rl_.append(((*p, z + zz), (*q, z + zz), .04))
            g.append(beams("wr", rl_, rulea))
        if nme == "front":
            for x in (-1.05, 1.05): g += [k.cyl(.17, 6.4, (x, -1.32, zl + 3.6), dark, .02), k.cyl(.21, .3, (x, -1.32, zl + .55), steel, .02), k.cyl(.21, .3, (x, -1.32, zl + 6.75), steel, .02)]
        if nme == "left": g += [beams("mono", [((-5.2, y, zt - .12), (1.2, y, zt - .12), .12, .2) for y in (-.62, .62)], blue)]
        par(g, o); t = A("climbing") - .05 + i * .24; vis([o], [(t - .3, SHAFT0), (HERO, 1e9)]); fly(o, t, offs[nme], .3); k.sound("metal", t, 0); k.sound("thud", t, -5)
    flash(blue, A("frame") + .15, A("frame") + .75)
    rods = k.group([k.cyl(.1, 7.4, (x, -1.32, ZB + 18 + zl + 3.9), chrome, .01) for x in (-1.05, 1.05)] + [k.box((.5, .55, .3), (x, -1.2, ZB + 18 + zl + .25), steel, .03) for x in (-1.05, 1.05)], (0, 0, 0), "rods"); vis([rods], [(A("frame") + .3, GROW0)])
    k.sound("engine", PUSH0 - .1, -3); k.sound("engine", A("hoists") - .1, -5)
    r6 = rule(6, 1, (-1.95, -1.85, ZB + 18.05), "z", .34)
    for i, o in enumerate(r6):
        t = next(t for t in (PUSH0 + j / 60 for j in range(400)) if height(t) >= ZB + 18 + min(5.9, i + .95)); vis([o], [(t, A("Then", 3) + .0)]); fly(o, t + .1, (-1.5, 0, 0), .1); k.sound("wood", t, -11)
    b6 = board("6 M", 1.9, 1.0, (-3.6, -1.95, ZB + 21.2), .7); vis([b6], [(A("six") - .1, A("Then", 3))]); fly(b6, A("six") + .12, (-7, 0, 0), .25); k.sound("thud", A("six") + .12, -4)
    # the section that hangs as balance and is then fitted
    fl = inst(sec); X_ = track((0, -14), (GAP - .72, -14), (GAP - .71, -4.6), (GAP - .7, -4.6), (GAP, 0))
    def floc(t):
        if t < A("piece") + .25: x = -r_(t)
        else: x = -4.6 * (1 - ease((t - A("piece") - .25) / (GAP - A("piece") - .25)))
        z = max(0, hookz(t) - .9 - SEC) if t > A("trick") else 0; z = min(z, ZB + 18); return (x if t > A("building") else -14, 0, ZB + 18 if t > A("piece") - .1 else z)
    bake(fl, "location", floc); vis([fl], [(A("building"), GAP)]); slg = beams("slg", [((x, y, SEC), (0, 0, SEC + .9), .04) for x in (-.94, .94) for y in (-.94, .94)], steel); slg.parent = fl; vis([slg], [(A("trick"), A("piece") + .22)])
    k.sound("metal", GAP, 3); k.sound("impact", GAP, -3); k.sound("metal", FR0 + .3, -6); k.dust(GAP, (0, -.4, ZB + 18.1), .9, color="#D9D4CC")

    # ------------------------------------------------------------ the building: raw floors, then the facade
    rawm = k.tex("brushed_concrete", 3.5, tint=(1.6, 1.58, 1.5), bump=.4, spec=.2, sat=.5); inner, floorw = k.mat("inner", "#EDE6DA", .8), wood; strip = k.mat("strip", "#FFF1D6", .4, 0, 0, 0, 3.0); net = k.mat("net", "#3E8C78", .75)
    x0, x1, y0, y1 = BX, BX + BW, BY, BY + BW; (a, b), (c, d) = SX, SY; h0 = .3
    sl = [((x0 + a) / 2, (y0 + y1) / 2, a - x0, BW), ((b + x1) / 2, (y0 + y1) / 2, x1 - b, BW), ((a + b) / 2, (d + y1) / 2, b - a, y1 - d)]
    raw = [((x, y, h0 / 2), (w_, d_, h0)) for x, y, w_, d_ in sl] + [((x, y, 1.65), (.42, .42, 2.7)) for x in (x0 + .5, x0 + 5.6, x1 - 5.6, x1 - .5) for y in (y0 + .5, y0 + 5.5, y1 - 5.5, y1 - .5) if not (a - .3 < x < b + .3 and y < d + .3)]
    raw += [((a - .12, (c + d) / 2, 1.65), (.24, d - c, 2.7)), ((b + .12, (c + d) / 2, 1.65), (.24, d - c, 2.7)), ((a + .55, d + .12, 1.65), (1.1, .24, 2.7)), ((b - .55, d + .12, 1.65), (1.1, .24, 2.7)), (((a + b) / 2, d + .12, 2.72), (b - a - 2.2, .22, .56))]
    door = [(((a + b) / 2 + q * .45, d + .05, 1.37), (.88, .08, 2.14)) for q in (-1, 1)]
    floor = coll("floor", [boxes("raw", raw, rawm), boxes("door", door, k.mat("door", "#2F7F86", .45, .2), .015)])
    rails = coll("rails", [boxes("net", [((x, y0 + .1, .85), (3.6, .04, .95)) for x in (x0 + 2, x0 + 6, x0 + 10, x0 + 14)] + [((x0 + .1, y, .85), (.04, 3.6, .95)) for y in (y0 + 2, y0 + 6, y0 + 10, y0 + 14)], net), beams("props", [((x, y, .3), (x, y, 3.0), .09) for x in (x0 + 2.8, x0 + 9.5, x0 + 12.2) for y in (y0 + 1.2, y0 + 8, y0 + 12)], rulea)])
    wm = bpy.data.materials.new("window"); wm.use_nodes = True; q, w = wm.node_tree.nodes, wm.node_tree.links; q.remove(q["Principled BSDF"]); gl_, tp, mx, fr_ = q.new("ShaderNodeBsdfGlossy"), q.new("ShaderNodeBsdfTransparent"), q.new("ShaderNodeMixShader"), q.new("ShaderNodeLayerWeight"); gl_.inputs["Roughness"].default_value = .02; gl_.inputs[0].default_value = (.92, .97, 1, 1); tp.inputs[0].default_value = (.62, .74, .76, 1); fr_.inputs[0].default_value = .62
    w.new(fr_.outputs["Fresnel"], mx.inputs[0]); w.new(tp.outputs[0], mx.inputs[1]); w.new(gl_.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
    slat = k.tex("wood_planks", 2.2, tint=(2.0, 1.45, .95), sat=1.05); band = k.mat("band", "#F1EFE9", .55, 0, 0, 0, 0, .05, 20); mull = k.mat("mull", "#2B2F33", .45, .4)
    def skin(seed):
        r = random.Random(seed); m, bay = [], []
        for side in range(4):
            for i in range(8):
                u = -7 + i * 2; is_bay = side == 0 and i in (2, 3); o = bay if is_bay else m; z = 1.65; kind = "wood" if r.random() < .34 else "glass"
                def P_(u_, n_, zz, su, sn, sz, mi): 
                    p = {0: (x0 + 8 + u_, y0 - n_), 1: (x0 - n_, y0 + 8 + u_), 2: (x0 + 8 + u_, y1 + n_), 3: (x1 + n_, y0 + 8 + u_)}[side]; o.append(((p[0], p[1], zz), (su, sn, sz) if side % 2 == 0 else (sn, su, sz), mi))
                P_(u, .1, .1, 2.0, .46, .56, 0)
                if kind == "wood":
                    P_(u, 0, z, 2.0, .1, 2.6, 2)
                    for q_ in range(8): P_(u - .875 + q_ * .25, .1, z, .12, .14, 2.6, 1)
                else:
                    P_(u, .0, z, 1.9, .03, 2.55, 3); P_(u, .02, .42, 2.0, .1, .1, 2); P_(u, .02, 2.92, 2.0, .1, .1, 2)
                    if r.random() < .5: P_(u - .3, .02, z, .06, .1, 2.6, 2)
                P_(u - 1, .04, z, .09, .16, 2.7, 2)
        mats = [band, slat, mull, wm]; g = [boxes("skin", m, mats)]
        ins = [(((x0 + a) / 2 - .3, y0 + 3.6, 1.65), (a - x0 - 1.2, .12, 2.7), 0), (((b + x1) / 2 + .3, y0 + 3.6, 1.65), (x1 - b - 1.2, .12, 2.7), 0), ((x0 + 3.4, y0 + 10, 1.65), (.12, 9, 2.7), 0), ((x1 - 3.4, y0 + 10, 1.65), (.12, 9, 2.7), 0)] + [((x, y0 + 1.8, 2.93), (1.6, .14, .05), 1) for x in (x0 + 2, x1 - 4, x1 - 2)] + [((x0 + 1.7, y, 2.93), (.14, 1.6, .05), 1) for y in (y0 + 5, y0 + 9, y0 + 13)]
        ins += [((x0 + r.uniform(1.2, 3), y0 + 2.6, .75), (1.6, .75, .85), 2), ((x1 - r.uniform(2, 5), y0 + 2.6, .7), (1.9, .8, .75), 2), ((x1 - 1.2, y0 + 2.2, 1.1), (.5, .5, 1.6), 3)]
        g.append(boxes("rooms", ins, [inner, strip, floorw, leafs[1]])); return coll(f"skin{seed}", g), coll(f"bay{seed}", [boxes("bay", bay, mats)])
    skins = [skin(i) for i in range(1, 5)]
    FA, FB = A("building") - .05, A("taller") + .1; NA = 12
    for j in range(NF):
        z = .2 + FH * j; e, g = inst(floor, (0, 0, z)), inst(rails, (0, 0, z)); s_, b_ = (inst(q_, (0, 0, z)) for q_ in skins[(j * 3 + j // 4) % 4])
        t = FA + (FB - FA) * j / (NA - 1) if j < NA else GROW0 + .05 + (GROW1 - GROW0) * (j - NA) / (NF - NA)
        ts = A("building", 3) - .15 + 1.0 * j / NF
        for o in (e, g): fall(o, t, 7 if j < NA else 5, .22)
        vis([e], [(t - .22, 1e9)]); vis([g], [(t - .22, ts)]); vis([s_], [(ts, 1e9)]); vis([b_], [(ts, SHAFT0), (HERO, 1e9)])
        fly(s_, ts + .12, (0, -2.5, 0), .12); fly(b_, ts + .12, (0, -2.5, 0), .12)
        if j < NA or j % 2: k.sound("thud", t, -5)
        if j % 3 == 0: k.sound("glass", ts, -11); k.sound("wood", ts + .05, -9)
    k.dust(FA, (x0, y0, .3), 2.4)
    lob = boxes("podium", [((x0 + 8, y0 + 8, .1), (BW + 1.5, BW + 1.5, .24))], conc); vis([lob], [(FA - .2, 1e9)])
    # roof
    rf = [boxes("roofslab", [((x0 + 8, y0 + 8, ROOF + .12), (BW + .2, BW + .2, .3))], rawm), boxes("parapet", [((x0 + 8, y, ROOF + .6), (BW + .7, .3, 1.0)) for y in (y0 - .15, y1 + .15)] + [((x, y0 + 8, ROOF + .6), (.3, BW, 1.0)) for x in (x0 - .15, x1 + .15)], band, .03),
          boxes("deckr", [((x0 + 4, y0 + 4.2, ROOF + .3), (7.2, 7.4, .08))], floorw), boxes("ac", [((x1 - 2.6, y1 - 2.4, ROOF + .95), (2.6, 1.7, 1.3)), ((x1 - 5.8, y1 - 2.2, ROOF + .8), (1.8, 1.4, 1.0))], grey, .05), boxes("planters", [((x0 + .9, y0 + 9 + i * 2.1, ROOF + .55), (.9, 1.9, .55)) for i in range(4)] + [((x0 + 3 + i * 2.2, y1 - .9, ROOF + .55), (2.0, .9, .55)) for i in range(4)], slat, .02)]
    rf += [inst(bushes[i % 2], (x0 + .9, y0 + 8.6 + i * 1.05, ROOF + .75), i * 70, .8) for i in range(8)] + [inst(bushes[i % 2], (x0 + 2.4 + i * 1.1, y1 - .9, ROOF + .75), i * 50, .8) for i in range(8)]
    t = A("done"); vis(rf, [(t - .25, 1e9)])
    for o in rf: fall(o, t, 5, .25)
    k.sound("impact", t, -3); k.sound("thud", t, 1)

    # ------------------------------------------------------------ ties to the building
    tm = k.mat("tie", "#F0B90B", .4, 0, 0, .3); TZ = [ZB + 6 * q for q in (3.5, 6.5, 9.5, 11.4)]
    for i, z in enumerate(TZ):
        t = TIE + (0, 0, 0, 0)[i]; col = k.group([beams("collar", [((-1.25, y, 0), (1.25, y, 0), .24, .34) for y in (-1.22, 1.22)] + [((x, -1.25, 0), (x, 1.25, 0), .24, .34) for x in (-1.22, 1.22)], tm, .02)], (0, 0, z), "collar")
        arms = [beams("strut", [(p, q, .2)], tm, .02) for p, q in (((1.2, -1.2, z), (x0 + .1, y0 + .5, z)), ((1.2, 1.2, z), (x0 + .1, y0 + .5, z)), ((1.2, 1.2, z), (x0 + .1, y0 + 5.5, z)))]; pl = boxes("tplate", [((x0 - .06, y, z), (.2, .8, .8)) for y in (y0 + .5, y0 + 5.5)], steel, .02)
        sp = lambda t: [(t, APART + .9 + (3 - i) * .12), (HERO, 1e9)]
        vis([col], sp(t - .2)); fly(col, t, (-6, -3, 0), .2)
        for j, o in enumerate(arms): u = TIE + .25 + j * .17; vis([o], sp(u - .16)); fly(o, u, (-5, -3, 0), .16); (k.sound("metal", u, 0) if i == 2 else None)
        vis([pl], sp(t))
    flash(tm, TIE + .02, TIE + .5); k.sound("metal", TIE, 3); k.sound("impact", TIE, -4)

    # ------------------------------------------------------------ smaller cranes on the roof
    RZ = ROOF + .27
    def derrick(m, m2, H, Lb, el, name):
        """Small roof crane; the boom points along +x. Returns the group and the parts that fly off."""
        s = Lb / 14; g = empty(name); bs = empty("d_base", (0, 0, 0), g); par([beams("dbase", [((-2.2, y * 1.6, .16), (2.2, y * 1.6, .16), .24) for y in (-1, 1)] + [((x * 1.9, -1.9, .16), (x * 1.9, 1.9, .16), .24) for x in (-1, 1)], dark, .02), boxes("dw", [((x * 1.9, y * 1.6, .45), (.7, .7, .4)) for x in (-1, 1) for y in (-1, 1)], conc, .04)], bs)
        ms = empty("d_mast", (0, 0, 0), g); par([beams("dmast", lattice(.25, H, .55, max(2, round(H / 1.2)), .15, .08), m, .012)], ms)
        tp_ = empty("d_top", (0, 0, H), g); par([k.cyl(.75, .25, (0, 0, .12), dark, .02), k.box((2.6, 1.6, .3), (-.4, 0, .38), m, .04), k.box((1.0, 1.7, 1.1), (-1.6, 0, 1.0), m2, .06), k.box((1.0, .8, 1.3), (.3, -1.15, 1.0), m2, .06), k.box((.7, .06, .6), (.4, -1.56, 1.25), glass, .02), beams("aframe", [((.2, y, .5), (-1.0, y * .4, 3.6), .13) for y in (-.6, .6)] + [((-1.5, y, .5), (-1.0, y * .4, 3.6), .13) for y in (-.6, .6)], m, .01)], tp_)
        bo = empty("d_boom", (.7, 0, H + .55), g); e = math.radians(el); bb_ = []; nb = max(4, round(Lb / 1.3)); sz = lambda u: .42 * (1 - .55 * u)
        P3 = lambda i, y, z: (Lb * i / nb * math.cos(e) - z * math.sin(e), y, Lb * i / nb * math.sin(e) + z * math.cos(e))
        for i in range(nb):
            a_0, a_1 = sz(i / nb), sz((i + 1) / nb); c4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            for j in range(4): p, q_ = c4[j], c4[(j + 1) % 4]; bb_ += [(P3(i, p[0] * a_0, p[1] * a_0), P3(i + 1, p[0] * a_1, p[1] * a_1), .09), (P3(i, p[0] * a_0, p[1] * a_0), P3(i + 1, q_[0] * a_1, q_[1] * a_1), .05), (P3(i, p[0] * a_0, p[1] * a_0), P3(i, q_[0] * a_0, q_[1] * a_0), .05)]
        tipp = P3(nb, 0, 0); par([beams("dboom", bb_, m, .008), beams("dropes", [((-1.7, y, 3.05), tipp, .04) for y in (-.15, .15)], rope), k.cyl(.2, .3, tipp, steel), k.cyl(.02, Lb * .32, (tipp[0] + .2, 0, tipp[2] - Lb * .16), rope, 0, 8), k.box((.3, .2, .4), (tipp[0] + .2, 0, tipp[2] - Lb * .32), hy, .03)], bo)
        return g, [bo, tp_, ms, bs]
    whitem = k.mat("rc", "#E9ECEE", .35, 0, 0, .4); d1, p1 = derrick(whitem, k.mat("rc2", "#2468B4", .4, 0, 0, .3), 3.6, 14, 44, "roofcrane"); C1 = Vector((12.5, 10, 0)); LANDR = A("roof") + .02
    def d1loc(t):
        if t >= LANDR: return (C1.x, C1.y, RZ + .1 * math.sin(min(1, (t - LANDR) / .2) * math.pi))
        a = math.radians(theta(t)); r = r_(t); o, _ = bend(t, height(t)); return (o.x + r * math.cos(a), o.y + r * math.sin(a), max(RZ, hookz(t) - 4.7))
    bake(d1, "location", d1loc); d1.rotation_euler[2] = math.radians(218)
    sl_ = beams("d1sling", [((x * 1.9, y * 1.6, .7), (0, 0, 4.75), .05) for x in (-1, 1) for y in (-1, 1)], rope); sl_.parent = d1; vis([sl_], [(A("So", 5) - .1, LANDR + .1)])
    k.sound("thud", LANDR, 3); k.sound("impact", LANDR, -2); k.dust(LANDR, (C1.x, C1.y, RZ), 1.6); k.sound("engine", A("lifts", 2), -6)
    # the big crane comes apart from the top
    t = APART - .05; aw = lambda o, u, off, turn: away(o, u, off, turn, HERO - .2)
    for i, b in enumerate(reversed(blocks)): aw(b, t + i * .06, (-26, 6 - i * 3, -30), (60, 90, 40)); k.sound("metal", t + i * .06, -5)
    aw(cj, t + .24, (-34, -4, -26), (40, 70, 30)); aw(jib, t + .36, (18, 26, -20), (30, 50, 60)); k.sound("metal", t + .24, 0); k.sound("whoosh", t + .3, 0); k.sound("metal", t + .4, 1)
    TOPGONE = t + .62
    # everything that is left above the mast lifts off together
    bake(carrier, "delta_location", lambda u: (0, 0, 0) if u < TOPGONE or u > HERO - .2 else tuple(Vector((-30, -8, -16)) * min(1, (u - TOPGONE) / .7) ** 1.7 + Vector((0, 0, 5 * math.sin(min(1, (u - TOPGONE) / .7) * math.pi)))), CUTS)
    bake(carrier, "delta_rotation_euler", lambda u: (0, 0, 0) if u < TOPGONE or u > HERO - .2 else (0, -1.5 * min(1, (u - TOPGONE) / .7) ** 1.5, 0), CUTS)
    for i in range(N_TALL): u = TOPGONE + .1 + (N_TALL - 1 - i) * .07; aw(secs[i], u, (-34, -10 + (i % 3) * 6, -8), (30, -120, 40)); (k.sound("metal", u, -5) if i % 2 else None)
    # the even smaller one
    omat = orange.copy(); d2, p2 = derrick(omat, k.mat("oc2", "#33383D", .4, 0, 0, .3), 1.5, 5.2, 46, "minicrane"); C2 = (8.0, 6.6, RZ); d2.location = C2; d2.scale = (.62,) * 3; d2.rotation_euler[2] = math.radians(38); LANDM = A("smaller", 2) + .02
    vis([d2], [(LANDM - .3, SHAFT0)]); fall(d2, LANDM, 7, .3); k.sound("thud", LANDM, 0); k.sound("pop", LANDM); k.dust(LANDM, C2, .8)
    t = A("takes", 2) - .05
    for i, (o, off, turn) in enumerate(zip(p1, ((14, -10, 14), (10, 12, 16), (16, -6, 12), (12, 10, 10)), ((60, 50, 90), (40, -60, 50), (70, 30, -60), (30, 40, 90)))): away(o, t + i * .17, off, turn, 999, .6); k.sound("metal", t + i * .17, 0); k.sound("whoosh", t + i * .17, -9)
    vis([d1], [(A("So", 5) - .1, SHAFT0)])

    # ------------------------------------------------------------ down the elevator shaft, in pieces
    EX, EY = (SX[0] + SX[1]) / 2, (SY[0] + SY[1]) / 2; lift = empty("lift", (EX, EY, 0)); par([k.box((3.5, 2.5, .14), (0, 0, .07), steel, .02), beams("lframe", [((x, y, .14), (x, y, 2.9), .1) for x in (-1.7, 1.7) for y in (-.1,)] + [((-1.7, -.1, 2.9), (1.7, -.1, 2.9), .16)] + [((x, y, .14), (x, y, 1.1), .05) for x in (-1.7, 1.7) for y in (-1.2, 1.2)] + [((x, -1.2, 1.1), (x, 1.2, 1.1), .05) for x in (-1.7, 1.7)], rulea, .01)], lift)
    par([k.cyl(.03, 80, (x, -.1, 42.9), rope, 0, 8) for x in (-.2, .2)], lift)
    def bits(L, a, bays): return lattice(0, L, a, bays, .07, .045)
    pcs = [beams("pc1", bits(1.9, .2, 4), omat, .006), beams("pc2", bits(1.7, .2, 4), omat, .006), beams("pc3", bits(2.2, .16, 5), omat, .006), k.box((.75, .6, .6), (1.15, .3, .45), k.mat("oc2", "#33383D"), .04), k.cyl(.3, .16, (1.2, -.6, .22), dark, .02), k.box((.55, .45, .4), (1.15, .3, .95), omat, .04)]
    for o, loc, rot in zip(pcs, ((-.75, .55, .34), (-.7, .1, .34), (-.95, .35, .72)), ((0, math.pi / 2, 0), (0, math.pi / 2, .06), (0, math.pi / 2, -.05))): o.location, o.rotation_euler = loc, rot
    par(pcs, lift); E0, E1 = 62.5, 38.0
    ez = lambda t: E0 + (E1 - E0) * ((t - SHAFT0) / (HERO - SHAFT0)) if t > SHAFT0 else E0
    bake(lift, "location", lambda t: (EX, EY, ez(t))); vis([lift], [(SHAFT0, HERO)])
    nums = []
    for j in range(10, 23):
        z = .2 + FH * j; t_ = k.text(str(j), .95, (SX[0] + .68, SY[1] - .02, z + 1.55), k.mat("num", "#E0A800", .6)); nums.append(t_); lt = k.box((1.2, .1, .08), (EX, SY[1] - .06, z + 2.62), strip, .01); nums.append(lt)
    vis(nums, [(SHAFT0, HERO)]); k.sound("engine", SHAFT0 + .1, -2); k.sound("metal", A("pieces"), -2)
    ld = bpy.data.lights.new("lift", "AREA"); ld.energy, ld.size, ld.color = 420, 3, (1, .93, .82); lo = bpy.data.objects.new("liftlight", ld); k.s.collection.objects.link(lo); lo.parent = lift; lo.location = (0, -4.5, 4.0); lo.rotation_euler = (math.radians(55), 0, 0); vis([lo], [(SHAFT0, HERO)])

    # ------------------------------------------------------------ site dressing
    cont = k.tex("container_side", 2.6, tint=(1.5, 1.5, 1.5)); cm = [k.mat(f"cont{i}", c, .5, 0, 0, .15) for i, c in enumerate(("#2F6E9E", "#D9D6CC", "#3E7D4F"))]
    def container(m, loc, rot, office):
        o = [k.box((6.0, 2.4, 2.6), (0, 0, 1.35), m, .04), boxes("ribs", [((-2.85 + i * .3, s_ * 1.21, 1.35), (.14, .07, 2.3)) for i in range(20) for s_ in (-1, 1)], m), beams("cf", [((x, y, 0), (x, y, 2.7), .16) for x in (-2.95, 2.95) for y in (-1.17, 1.17)] + [((-3, y, z), (3, y, z), .16) for y in (-1.17, 1.17) for z in (.08, 2.66)], m)]
        if office: o += [k.box((1.5, .1, 1.0), (x, -1.26, 1.6), glass, .02) for x in (-1.7, .2)] + [k.box((1.64, .08, 1.14), (x, -1.24, 1.6), white, .02) for x in (-1.7, .2)] + [k.box((.9, .1, 2.0), (2.1, -1.26, 1.1), white, .02)]
        g = k.group(o, loc, "container"); g.rotation_euler[2] = math.radians(rot); return g
    container(cm[1], (-24, 24, 0), 0, True); container(cm[0], (-24, 24, 2.7), 0, True); container(cm[2], (-31, 14, 0), 88, False); container(cm[0], (25.5, 26, 0), 80, False); _ = cont
    stock = section(red.copy(), "stock")
    for i, (x, y, r, z) in enumerate(((-15, 18, 8, 0), (-15.3, 21, 5, 0), (-15, 24, 4, 0))): e = inst(stock, (x + 3, y, .95), 0); e.rotation_euler = (0, -math.pi / 2, math.radians(r))
    def pile(x, y, items, m, r=0): o = boxes("pile", items, m, .01); o.location = (x, y, 0); o.rotation_euler[2] = math.radians(r); return o
    pile(-22, 4, [((0, (i % 5) * .32, .12 + i // 5 * .14), (5.5, .28, .12)) for i in range(25)], wood, 8); pile(-26, -8, [((0, (i % 5) * .32, .12 + i // 5 * .14), (4.5, .28, .12)) for i in range(20)], wood, -20)
    pipes = [k.cyl(.35, 5, (0, i * .74 + (.37 if q else 0), .35 + q * .64), rawm, .02) for q in range(2) for i in range(4 - q)]
    for o in pipes: o.rotation_euler[1] = math.pi / 2
    k.group(pipes, (-30, -22, 0), "pipes").rotation_euler[2] = .3
    for i, (x, y, r) in enumerate(((-27, -18, 20), (-24, 9, 0), (22, -14, 30), (24, -20, 70), (-32, 0, 10))): c, cs_, _, _ = pallet("spare"); c.location = (x, y, 0); c.rotation_euler[2] = math.radians(r); [bpy.data.objects.remove(q) for q in list(cs_.children)]
    for i, (x, y, r) in enumerate(((-33, -46, 0), (-29.5, -46, 2), (24, -44, 60), (26, -40, 65), (27, -36, 78), (-34, -30, 90), (-34, -26, 88))): k.model("concrete_road_barrier", (x, y, 0), r, 1.2)
    for i in range(9): k.model("cement_bag", (20 + (i % 3) * .75, -9 + (i // 3) * .5, .1 + (i % 2) * .16), 90 + R.uniform(-9, 9), 1.3)
    k.model("portable_generator", (-13.5, -36.5, 0), 30, 1.4); k.model("metal_toolbox", (-9.3, -36.6, 0), -20, 1.5); k.model("flood_lights", (-27, 17, 0), 200, 1.6); k.model("flood_lights", (27, 4, 0), 100, 1.6); k.model("wooden_ladder", (-20.6, 22.2, 0), 0, 1.3)
    for x in range(-90, 91, 30): k.model("street_lamp_01", (x, 42.6, 0), 0, 1.3); k.model("street_lamp_01", (x + 11, -56.5, 0), 180, 1.3)
    cone = [k.cyl(.02, .02, (0, 0, .3), orange)]; v = [(r * math.cos(q / 20 * math.tau), r * math.sin(q / 20 * math.tau), z) for z, r in ((.03, .19), (.25, .13), (.42, .09), (.7, .03)) for q in range(20)]; co_ = k.add("cone", v, [(i * 20 + q, i * 20 + (q + 1) % 20, (i + 1) * 20 + (q + 1) % 20, (i + 1) * 20 + q) for i in range(3) for q in range(20)] + [tuple(range(60, 80))], orange, True); co_.data.materials.append(white)
    for p in co_.data.polygons:
        if 20 <= p.index < 40: p.material_index = 1
    cc = coll("conec", [co_, k.box((.5, .5, .05), (0, 0, .025), orange, .01), *cone])
    for x, y in ((-7, -7), (7.5, -7.5), (-7.2, 7), (-3, -9), (3.4, -8.6), (-19, -28), (12, -30), (18, -24), (-10, -30), (4, -34), (-14.6, -40), (1, -44)): inst(cc, (x, y, 0), R.uniform(0, 90), 1.35)
    # fence
    fp = coll("fence", [beams("fp", [((0, 0, 0), (0, 0, 2.1), .07), ((0, 0, .15), (3, 0, .15), .04), ((0, 0, 2.05), (3, 0, 2.05), .05), ((0, 0, 1.1), (3, 0, 1.1), .03)] + [((i * .2, 0, .15), (i * .2, 0, 2.05), .014) for i in range(1, 15)], steel), k.box((.7, .22, .14), (0, 0, .07), conc, .02)])
    ban = [coll(f"ban{i}", [k.box((2.8, .02, 1.5), (1.5, -.04, 1.1), m, 0)]) for i, m in enumerate((k.mat("ban0", "#F2F1EA", .7), k.mat("ban1", "#2C7F63", .7), k.mat("ban2", "#D8452C", .7)))]
    def run(x, y, dx_, dy_, cnt, rot, nof=()):
        for i in range(cnt):
            if i in nof: continue
            p = (x + dx_ * 3 * i, y + dy_ * 3 * i, 0); inst(fp, p, rot)
            if i % 4 == 1: inst(ban[(i // 4) % 3], p, rot)
    run(-36, -51.5, 1, 0, 22, 0); run(-36, 33.5, 1, 0, 22, 0); run(-35.7, -51.5, 0, 1, 28, 90); run(29.7, -51.5, 0, 1, 28, 90)
    # stones and tyre tracks on the site
    peb = bpy.data.collections.new("pebbles"); k.lib.children.link(peb); pm = [k.mat(f"peb{i}", c, .9, 0, 0, 0, 0, .2, 30) for i, c in enumerate(("#9C8B78", "#7E7164", "#B5A48E"))]
    for i in range(6): k.rock(.05, 40 + i, pm[i % 3], peb)
    for (ya, yb), sp in (((-5, 33), None), ((-51, -5), OUTSIDE)):
        p = k.add("pebbleplane", [(-35, ya, 0), (29, ya, 0), (29, yb, 0), (-35, yb, 0)], [(0, 1, 2, 3)]); k.scatter(p, peb, 1.6, (.3, 1.7), 5, avoid=[pit], keep=False, tilt=1.5)
        if sp: vis([p], sp)
    k.lawn((-14, 10), (-92, -69), 170, .13, seed=3)

    # ------------------------------------------------------------ builder
    done_ = {q.name for q in (flat, front)}
    for o in list(k.s.collection.objects):
        if o.parent is None and o.type in ("EMPTY",) and -52 < o.location.y < -5.05 and GX[0] - 1 < o.location.x < GX[1] + 1 and abs(o.location.z) < 1 and o.name not in done_ and not (o.animation_data and o.animation_data.action): vis([o], OUTSIDE)
    J = k.builder((0, 0, 0), 0, 1.0); rt = J["root"]
    def stand(t, loc, rot): k.key(rt, "location", t, loc, "CONSTANT"); k.key(rt, "rotation_euler", t, (0, 0, math.radians(rot)), "CONSTANT")
    zero = dict(armR=(0, -9), armL=(0, 9), elbowR=0, elbowL=0, head=(0, 0), body=(0, 0))
    def reset(t): k.pose(J, t, .02, **zero)
    HEADS = dict(armR=(-150, -36), elbowR=-105, armL=(-150, 36), elbowL=-105, body=(0, 0)); UP = dict(armR=(-165, -20), armL=(-165, 20), elbowR=0, elbowL=0)
    stand(0, (-10.7, -36.0, 0), 150); k.pose(J, None, armR=(-120, -8), elbowR=-15, armL=(0, 9), head=(-22, 0))
    t = A("you'd"); k.key(rt, "rotation_euler", t, (0, 0, math.radians(150)), "SINE"); k.key(rt, "rotation_euler", t + .4, (0, 0, math.radians(18)), "CONSTANT"); k.pose(J, t, .35, armR=(0, -10), elbowR=0, head=(0, 0)); k.pose(J, A("have"), .25, **UP, head=(-10, 0))
    q0 = p18 + Vector((-3.2, -2.4, 0)); t = A("But") + .15; stand(t, tuple(q0), 60); reset(t); k.pose(J, A("pallet"), .3, armR=(-150, -12), head=(-18, 0))
    t = A("pulls") - .05; stand(t, (-15, -33, 0), 40); reset(t); k.pose(J, A("whole"), .2, **HEADS, head=(-10, 20))
    t = A("So") + .2; stand(t, (3.5, -9, 0), 160); reset(t)
    q1 = p14 + Vector((-1.35, -.95, 0)); t = A("But", 2) - .15; stand(t, tuple(q1), 118); reset(t); k.pose(J, t + .1, .3, armR=(-150, 4), armL=(-150, -4), elbowR=-12, elbowL=-12, head=(-24, 0)); k.pose(J, A("unhook") + .1, .16, armR=(-60, -30), armL=(-60, 30), body=(-10, 0))
    t = A("it", 2) - .02; stand(t, (-9, -27, 0), -24); reset(t); k.pose(J, A("over", 2), .2, **HEADS, head=(-6, 0))
    t = SLAB0; stand(t, (-7.2, -3.3, 0), 60); reset(t); k.pose(J, t + .2, .25, armR=(-85, -10), head=(10, 0)); k.pose(J, A("ten"), .25, armR=(0, -14), armL=(0, 14), head=(8, 0))
    t = A("bolt", 2) - .1; stand(t, (-3.0, -2.3, .08), 50); reset(t); k.pose(J, A("crane", 2) - .2, .2, **HEADS, head=(-16, 0)); k.pose(J, A("down"), .2, **UP, head=(-8, 0))
    t = SLAB1; stand(t, (-14.0, -36, 0), 42); reset(t); k.pose(J, A("storm"), .3, armR=(-150, -10), elbowR=-80, body=(12, 0), head=(4, 0)); k.pose(J, A("shoves"), .25, armR=(-120, -40), armL=(-120, 40), elbowR=-20, elbowL=-20, body=(-14, 0), head=(-14, 0))
    def onpl(x, y): a = math.radians(TH0); o, _ = bend(A("release"), height(A("release"))); return (o.x * .8 + x * math.cos(a) - y * math.sin(a), o.y * .8 + x * math.sin(a) + y * math.cos(a), ZB + 18 + .86)
    t = A("So", 3) - .06; stand(t, onpl(-.07, 2.5), -55); reset(t); k.pose(J, t + .02, .05, armR=(-84, 14), armL=(-84, -14), elbowR=-4, elbowL=-4, body=(22, 0), head=(-8, 0)); k.pose(J, t0, t1 - t0, body=(-13, 0), armR=(-63, 14), armL=(-63, -14), elbowR=-6, elbowL=-6, head=(6, 0))
    t = A("it", 3) + .08; stand(t, (-9, -20, 0), 20); reset(t)
    t = A("Only") - .05; stand(t, (-14, -30, 0), 150); reset(t); k.pose(J, A("taller"), .25, armR=(-140, -10), elbowR=-95, head=(-26, 0))
    t = A("Here's") + .05; stand(t, (-7.5, -8, 0), 120); reset(t); k.pose(J, A("hoists"), .3, armR=(-160, -12), head=(-24, 0))
    t = GAP + .4; stand(t, (-14, -40, 0), 150); reset(t)
    t = A("done") + .32; stand(t, (6.9, 5.2, RZ + .07), 12); reset(t); k.pose(J, A("crane", 6) - .1, .25, armR=(-150, -14), elbowR=-100, head=(-12, 25)); k.pose(J, A("stuck") + .1, .25, armL=(-20, 42), head=(-6, -22))
    t = A("So", 5) + .02; k.pose(J, t, .3, **UP, head=(-18, 20)); t = A("takes") - .3; stand(t, (6.2, 4.0, RZ + .07), -120); reset(t); k.pose(J, A("big"), .2, **HEADS, head=(-14, 0))
    t = A("Then", 4) - .02; stand(t, (6.0, 5.6, RZ + .07), -35); reset(t); k.pose(J, A("smaller", 2), .2, armR=(-90, 20), head=(0, -20)); k.pose(J, A("that", 2), .2, **UP, head=(-10, 0))
    t = SHAFT0; reset(t); k.pose(J, t + .1, .3, armL=(-25, 34), elbowL=-60, head=(8, -20)); k.pose(J, A("shaft"), .3, armR=(-150, -20), head=(-4, 0))
    # the ride down needs its own keys, one a frame
    n0, n1 = round(k.f(SHAFT0)), round(k.f(HERO)) - 1
    for fr in range(n0, n1 + 1): u = (fr - 1) / k.fps; k_loc = (EX - .1, EY - .55, ez(u) + .14); rt.location = k_loc; rt.keyframe_insert("location", frame=fr)
    for c in rt.animation_data.action.fcurves:
        if c.data_path == "location":
            for p in c.keyframe_points:
                if n0 <= p.co.x < n1: p.interpolation = "LINEAR"
                elif abs(p.co.x - n1) < .5: p.interpolation = "CONSTANT"
    k.key(rt, "rotation_euler", SHAFT0, (0, 0, math.radians(-8)), "CONSTANT")
    t = HERO; stand(t, (-9.05, -87.2, 0), 14); reset(t); k.pose(J, A("Congrats") + .12, .3, **UP, head=(-6, 0))
    for q_ in range(5): k.pose(J, A("Congrats") + .5 + q_ * .3, .28, armR=(-165, -38 if q_ % 2 else -8), armL=(-165, 8 if q_ % 2 else 38))
    t = A("Well"); k.key(rt, "rotation_euler", t, (0, 0, math.radians(20)), "SINE"); k.key(rt, "rotation_euler", t + .4, (0, 0, math.radians(-28)), "SINE"); k.pose(J, t, .3, armR=(0, -14), elbowR=0, armL=(-168, 16), elbowL=0, head=(-20, 0)); k.sound("impact", HERO + .05, -1); k.sound("engine", A("mostly"), -5); k.sound("metal", A("itself", 2) + .1, 2)

    # ------------------------------------------------------------ camera
    W_ = "whip"; Z3 = ZB + 18
    k.shots([
        (0, (-9.4, -46.6, 2.2), (-8.4, 0, 12.0), 29),
        (A("But") + .02, (-22.8, -27.5, 2.0), (-15.6, -10.6, 3.6), 32, W_),
        (A("bricks") + .16, (-13, -66, 11), (-12.0, -4, 10.0), 30, W_),
        (A("So") - .05, (14, -27, 19.5), (2.6, 1, 20.0), 32, W_),
        (A("and", 1) - .02, (10.5, -13.5, 21.5), (4.2, 2.6, 19.0), 32, W_),
        (A("But", 2) - .12, (-14.2, -19.5, 2.1), (-12.0, -8.4, 2.1), 34, W_),
        (A("and", 2) - .1, (8, -58, 8), (9, 4, 12.5), 33, W_),
        (SLAB0, (-7.5, -24.5, 6.6), (.6, -4, -.5), 35, "cut"),
        (A("and", 4) - .06, (-7.2, -13.2, 3.3), (-.3, -1.0, 1.5), 32, W_),
        (SLAB1, (-11.5, -44.5, 2.4), (-6.5, 0, 14), 29, "cut"),
        (A("shoves") - .15, (-20, -30, 13), (-6.5, -2, 17.5), 30, W_),
        (A("So", 3) - .08, (4.1, -8.0, 20.9), (1.0, -1.9, 19.95), 40, W_),
        (A("and", 6) - .02, (-20, -52, 42), (4, 0, 20.0), 28, W_),
        (A("That's", 2) - .02, (-6, -14.5, 28.5), (0, 0, 27.0), 34, W_),
        (A("Only") - .12, (-16, -74, 14), (5, 4, 18), 32, W_),
        (A("than") - .05, (-10, -31, 2.0), (3, 2, 19), 26, W_),
        (A("Here's") - .1, (-10, -31, 21), (-.6, 0, 20.5), 32, W_),
        (A("You", 6) - .1, (-8.0, -20, 17), (.3, 0, 14.6), 32, W_),
        (A("top", 1) + .35, (-8.4, -20.5, 23.5), (-.2, 0, 19.6), 32, "glide"),
        (A("Then", 3) - .08, (-19, -38, 13), (-6, 0, 16.5), 31, W_),
        (A("piece") - .12, (-8.4, -17.5, 24.6), (-.5, 0, 21.0), 30, W_),
        (A("But", 4) - .06, (-44, -120, 26), (4, 2, 43), 33, W_),
        (A("So", 4) - .06, (1.2, -18, 61), (2.5, 1.0, ZB + 6 * 9.5), 33, W_),
        (A("Only", 2) - .08, (-52, -92, 40), (8, 6, 40), 32, W_),
        (A("and", 8) - .1, (12.5, -14, 80.5), (3.8, 3.4, 77.5), 28, W_),
        (A("lifts", 2) - .12, (26, -20, 86), (8.6, 7.5, 78.5), 28, W_),
        (A("which") + .1, (30, -30, 88), (4.5, 3, 80.5), 28, W_),
        (A("Then", 4) - .1, (-.5, -8.5, 77.2), (9.4, 8, 74.6), 30, W_),
        (SHAFT0, (EX - 1.5, -7.2, ez(SHAFT0) + 1.9), (EX, 3.4, ez(SHAFT0) + 1.0), 31, "cut"),
        (HERO - .034, (EX - .4, -6.6, ez(HERO) + 1.8), (EX, 3.4, ez(HERO) + .95), 31, "glide"),
        (HERO, (-8.2, -95.5, 1.7), (1.5, 0, 33.0), 27, "cut"),
        (END + .3, (-8.0, -94.9, 1.6), (1.5, 0, 40.0), 27, "glide")])
    # the ride is steady, not eased
    for o in (k.cam, k.aim):
        for c in o.animation_data.action.fcurves:
            for p in c.keyframe_points:
                if abs(p.co.x - k.f(SHAFT0)) < .6: p.interpolation = "LINEAR"
