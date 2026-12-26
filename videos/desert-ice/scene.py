"""Desert ice (yakhchal). One site: pool + shade wall on the left, pit and dome on the right.
Sun comes from -X, so the wall shades the pool. Cut face at y=0 through the pit centre; the front half is swapped on hard cuts."""
import bpy, math, random
from mathutils import Euler, Vector, noise

DX = 3.0                      # dome / pit centre is (DX, 0)
PIT_R, PIT_D = 4.4, 5.0
PX, PY = (-9.0, -4.5), (5.0, 17.0)
NC, DH = 26, 11.0             # dome courses, height


def build(k):
    A = k.at
    R = random.Random(11)
    END = k.words[-1]["e"] + .7

    # ------------------------------------------------------------ helpers
    def vis(objs, spans):
        """Show objects only inside the given (start, end) spans."""
        for o in objs:
            for q in [o, *o.children_recursive]:
                q.hide_render = not any(a <= 0 for a, _ in spans); q.keyframe_insert("hide_render", frame=1)
                for a, b in spans:
                    if a > 0: q.hide_render = False; q.keyframe_insert("hide_render", frame=round(k.f(a)))
                    if b < END: q.hide_render = True; q.keyframe_insert("hide_render", frame=round(k.f(b)))
    def cut(spans, a, b=1e9): return [(max(s, a), min(e, b)) for s, e in spans if min(e, b) > max(s, a)]
    def coll(name, objs):
        c = bpy.data.collections.new(name); k.lib.children.link(c)
        for o in objs:
            for u in list(o.users_collection): u.objects.unlink(o)
            c.objects.link(o)
        return c
    def inst(c, loc, rot=0, scale=1.0):
        e = bpy.data.objects.new(c.name, None); e.instance_type, e.instance_collection = "COLLECTION", c
        k.s.collection.objects.link(e); e.location, e.rotation_euler, e.scale = loc, (0, 0, math.radians(rot)), (scale,) * 3; return e
    def island(m, lo=.72, hi=1.2):
        """Every brick / block of a mesh gets its own brightness."""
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
    def blocks(name, items, mat, bevel=.025):
        """items: list of 8 corner points (bottom ring of 4, top ring of 4)."""
        v, f = [], []
        for c in items:
            i = len(v); v += c
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + a, i + (a + 1) % 4, i + 4 + (a + 1) % 4, i + 4 + a) for a in range(4)]
        o = k.add(name, v, f, mat)
        if bevel: b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments = bevel, 2
        return o
    def softdust(color):
        """Soft, broken-up dust instead of clean see-through balls: k.dust picks this material up by its name."""
        m = k.mats["dust" + color] = bpy.data.materials.new("dust"); m.use_nodes = True; q, w = m.node_tree.nodes, m.node_tree.links; q.remove(q["Principled BSDF"])
        geo, dot, ab, pw, inf, nz, mr, m1, m2, tr, df, mx = (q.new("ShaderNode" + x) for x in ("NewGeometry", "VectorMath", "Math", "Math", "ObjectInfo", "TexNoise", "MapRange", "Math", "Math", "BsdfTransparent", "BsdfDiffuse", "MixShader"))
        dot.operation = "DOT_PRODUCT"; w.new(geo.outputs["Normal"], dot.inputs[0]); w.new(geo.outputs["Incoming"], dot.inputs[1]); ab.operation = "ABSOLUTE"; w.new(dot.outputs["Value"], ab.inputs[0]); pw.operation = "POWER"; pw.inputs[1].default_value = 2.6; w.new(ab.outputs[0], pw.inputs[0])
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = 2.4, 5; w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], mr.inputs["Value"]); mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .36, .62, .15, 1.7
        m1.operation = m2.operation = "MULTIPLY"; w.new(pw.outputs[0], m1.inputs[0]); w.new(mr.outputs[0], m1.inputs[1]); w.new(m1.outputs[0], m2.inputs[0]); w.new(inf.outputs["Alpha"], m2.inputs[1]); df.inputs[0].default_value = (*(((int(color[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (1, 3, 5)), 1)
        w.new(m2.outputs[0], mx.inputs[0]); w.new(tr.outputs[0], mx.inputs[1]); w.new(df.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
    for c_ in ("#CDB9A0", "#CFE6EE", "#DDEFF5"): softdust(c_)
    def cube8(cx, cy, z, sx, sy, sz, a=0.0):
        c, s = math.cos(a), math.sin(a); p = [(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)]
        return [(cx + x * c - y * s, cy + x * s + y * c, zz) for zz in (z, z + sz) for x, y in p]
    def board(txt, w, h, loc, rot=0, size=.3, post=1.2):
        g = k.group([k.box((.08, .08, post + h), (-w * .36, .04, (post + h) / 2), wood), k.box((.08, .08, post + h), (w * .36, .04, (post + h) / 2), wood), k.box((w, .06, h), (0, -.03, post + h / 2), boardm, .015),
                     k.text(txt, size, (0, -.066, post + h / 2), ink)], loc, "board"); g.rotation_euler[2] = math.radians(rot); return g
    def rule(length, loc, axis="z", w=.16):
        o = []
        for i in range(round(length * 2)):
            c = (.25 + i * .5); s = (w, .05, .5) if axis == "z" else (.5, .05, w); p = (0, 0, c) if axis == "z" else (c, 0, 0)
            o.append(k.box(s, p, rulea if i % 2 else ruleb, .008))
            for q in range(5):
                d = i * .5 + q * .1 + .05; o.append(k.box((w * .5, .01, .014) if axis == "z" else (.014, .01, w * .5), (-w * .22, -.03, d) if axis == "z" else (d, -.03, w * .22), ink, 0))
        return k.group(o, loc, "rule")
    def fall(o, t, h=5, time=.3):
        z = o.location.z; x, y = o.location.x, o.location.y
        k.key(o, "location", t - time, (x, y, z + h), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, z), "QUAD", "EASE_OUT")
        k.key(o, "location", t + .08, (x, y, z + .035), "QUAD", "EASE_IN"); k.key(o, "location", t + .16, (x, y, z))

    # ------------------------------------------------------------ light, sky, day and night
    k.sky(elev=48, azim=-55, turn=150)
    n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint, mixn, co, vor, lt, br, nb, band, add, lp, cam = (n.new("ShaderNode" + q) for q in ("Mix", "Mix", "TexCoord", "TexVoronoi", "MapRange", "Math", "TexNoise", "MapRange", "Mix", "LightPath", "Math"))
    tint.data_type = mixn.data_type = add.data_type = "RGBA"; tint.blend_type, add.blend_type = "MULTIPLY", "ADD"; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1, 1, 1, 1)
    l.new(env.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], mixn.inputs[6])
    vor.inputs["Scale"].default_value = 95; l.new(co.outputs["Generated"], vor.inputs["Vector"]); l.new(co.outputs["Generated"], nb.inputs["Vector"]); nb.inputs["Scale"].default_value = 2.2; nb.inputs["Detail"].default_value = 6
    lt.inputs["From Min"].default_value, lt.inputs["From Max"].default_value, lt.inputs["To Min"].default_value, lt.inputs["To Max"].default_value = .04, .115, 2.4, 0
    l.new(vor.outputs["Distance"], lt.inputs["Value"]); br.operation = "MULTIPLY"; l.new(lt.outputs[0], br.inputs[0]); l.new(vor.outputs["Color"], br.inputs[1])
    band.inputs["From Min"].default_value, band.inputs["From Max"].default_value, band.inputs["To Max"].default_value = .5, .8, .05; l.new(nb.outputs["Fac"], band.inputs["Value"])
    cam.operation = "MULTIPLY_ADD"; l.new(br.outputs[0], cam.inputs[0]); l.new(lp.outputs["Is Camera Ray"], cam.inputs[1]); l.new(band.outputs[0], cam.inputs[2])
    add.inputs[0].default_value = 1; amb = n.new("ShaderNodeMix"); amb.data_type = "RGBA"; amb.inputs[6].default_value, amb.inputs[7].default_value = (.018, .034, .095, 1), (.006, .013, .045, 1); l.new(lp.outputs["Is Camera Ray"], amb.inputs[0]); l.new(amb.outputs[2], add.inputs[6]); l.new(cam.outputs[0], add.inputs[7]); l.new(add.outputs[2], mixn.inputs[7]); l.new(mixn.outputs[2], bg.inputs[0])
    N, TI, ST = mixn.inputs[0], tint.inputs[7], bg.inputs[1]; sun = k.sun
    LOOK = {  # energy, colour, elevation, azimuth, sky strength, sky tint, night amount
        "day": (4.2, (1, .88, .72), 48, -55, .95, (1, 1, 1, 1), 0), "hot": (5.0, (1, .86, .62), 62, -55, 1.0, (1.12, 1.02, .85, 1), 0), "noon": (4.8, (1, .9, .74), 76, -55, .95, (1, 1, 1, 1), 0),
        "dusk": (1.6, (1, .42, .16), 7, -100, .55, (1.25, .72, .5, 1), .25), "gone": (0, (1, .35, .12), 1, -110, .5, (.8, .5, .6, 1), .7), "moon0": (0, (.5, .66, 1), 42, -40, .8, (.5, .5, .8, 1), .9),
        "night": (1.15, (.5, .66, 1), 46, -40, .95, (.4, .5, .9, 1), 1), "dawn0": (0, (1, .45, .2), 2, -8, .6, (1.1, .7, .6, 1), .6), "dawn": (2.4, (1, .62, .34), 14, -14, .75, (1.15, .92, .8, 1), .08)}
    def look(t, name, interp="SINE"):
        e, c, el, az, st, ti, nn = LOOK[name]
        for o, p, v in ((sun.data, "energy", e), (sun.data, "color", c), (sun, "rotation_euler", (math.radians(90 - el), 0, math.radians(az))), (ST, "default_value", st), (TI, "default_value", ti), (N, "default_value", nn)): k.key(o, p, t, v, interp)
    def sunset(t, d):
        look(t, "day"); look(t + d * .45, "dusk"); look(t + d * .62, "gone", "CONSTANT"); look(t + d * .63, "moon0"); look(t + d, "night")
    def sunrise(t, d): look(t, "night"); look(t + d * .28, "moon0", "CONSTANT"); look(t + d * .29, "dawn0"); look(t + d * .55, "dawn"); look(t + d, "day")
    look(0, "day"); sunset(A("overnight") - .75, 1.9); sunrise(A("But") - .1, 1.5)
    sunset(A("clear") - .35, 1.3); sunrise(A("But", 2), 1.9)
    sunset(A("Now") - .1, .55); sunrise(A("fresh") - .02, .75)
    look(A("summer") - .4, "day"); look(A("summer") + .3, "hot", "CONSTANT"); look(A("So", 3) - .05, "day")
    look(A("Now", 2), "day"); look(A("shines"), "noon", "CONSTANT"); look(A("Here's") - .05, "day")

    # ------------------------------------------------------------ materials
    sand = k.tex("sandy_gravel_02", 3.2, tint=(1.45, 1.4, 1.22), bump=1.2, spec=.15, sat=.72)
    mud = island(k.tex("clay_plaster", 1.7, tint=(1.75, 1.6, 1.42), bump=.8, spec=.1, sat=.66).copy(), .74, 1.14)
    mudw = island(k.tex("clay_plaster", 1.9, tint=(1.8, 1.66, 1.5), bump=.8, spec=.1, sat=.6).copy(), .76, 1.12)
    wallm, sparem = mudw.copy(), mud.copy()
    plaster = k.tex("clay_plaster", 2.6, tint=(2.05, 1.9, 1.72), bump=.7, spec=.1, sat=.58)
    core = k.mat("mortar", "#8A7355", .95, 0, 0, 0, 0, .4, 12)
    wood = k.tex("wood_planks", 1.2, tint=(1.6, 1.3, 1.0)); darkw = k.mat("dark", "#17110C", .9)
    boardm = k.mat("board", "#E2D0A8", .8, 0, 0, 0, 0, .12, 50); ink = k.mat("ink", "#2B2622", .7)
    rulea, ruleb = k.mat("rulea", "#F2C41C", .45), k.mat("ruleb", "#F1EBDC", .5)
    strawt = k.tex("reed_roof_03", 1.1, tint=(2.6, 2.3, 1.6), bump=1, spec=.1, sat=.9); strawm = island(k.mat("strands", "#D9B45A", .7), .7, 1.25)
    ice = k.mat("ice", "#BFE2EF", .14, 0, 0, .6, 0, .22, 5); island(ice, .82, 1.08)
    ice.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value = .25; ice.node_tree.nodes["Principled BSDF"].inputs["Subsurface Radius"].default_value = (.08, .16, .2)
    red, white, steel = k.mat("red", "#C8281E", .35), k.mat("white", "#F3F1EA", .35, 0, 0, .3), k.mat("steel", "#C9CED2", .22, 1)
    wat = k.mat("wat", "#6FB9C9", .05, 0, 0, .9, 0, .35, 6); wat.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .62
    q_, w_ = wat.node_tree.nodes, wat.node_tree.links; g_, mp, nz, mx = (q_.new("ShaderNode" + t) for t in ("NewGeometry", "Mapping", "TexNoise", "Mix")); mp.inputs["Scale"].default_value = (5, 5, 1.1); nz.inputs["Detail"].default_value = 5; nz.inputs["Scale"].default_value = 1.6; mx.data_type = "RGBA"  # streaks of light and dark in running water
    mx.inputs[6].default_value, mx.inputs[7].default_value = (.07, .33, .45, 1), (.62, .88, .93, 1); w_.new(g_.outputs["Position"], mp.inputs["Vector"]); w_.new(mp.outputs[0], nz.inputs["Vector"]); w_.new(nz.outputs["Fac"], mx.inputs[0]); w_.new(mx.outputs[2], q_["Principled BSDF"].inputs["Base Color"])
    def soil():
        m = k.tex("excavated_soil_wall", 7.5, tint=(1, 1, 1), bump=1.0, spec=.1, sat=.55).copy(); q, w = m.node_tree.nodes, m.node_tree.links
        geo, sep, nz, ad, mr, ramp, sc = (q.new("ShaderNode" + t) for t in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "MapRange", "ValToRGB", "VectorMath")); nz.inputs["Scale"].default_value = 1.1; ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .5
        w.new(geo.outputs["Position"], sep.inputs[0]); w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], ad.inputs[0]); w.new(sep.outputs["Z"], ad.inputs[2]); mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -9, .4
        w.new(ad.outputs[0], mr.inputs["Value"]); w.new(mr.outputs[0], ramp.inputs[0]); e = ramp.color_ramp.elements
        for i, (z, c) in enumerate(((-9, (.5, .42, .36)), (-5.4, (.62, .52, .42)), (-3.1, (.66, .54, .43)), (-2.9, (.82, .7, .57)), (-1.0, (.78, .66, .53)), (-.7, (.95, .85, .7)), (.3, (1, .92, .78)))):
            el = e[i] if i < 2 else e.new(.5); el.position = (z + 9) / 9.4; el.color = (*c, 1)
        sc.operation = "SCALE"; sc.inputs["Scale"].default_value = 2.7; w.new(ramp.outputs[0], sc.inputs[0]); w.new(sc.outputs[0], q[m["color_node"]].inputs[7]); return m
    soilm = soil()
    def icefilm(name, scale):
        """Thin sheet of ice that grows over the water as `g` goes 0 -> 1."""
        m = k.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; q, w = m.node_tree.nodes, m.node_tree.links; b = q["Principled BSDF"]
        geo, nz, vo, cr, sub, th, tr, mx, col = (q.new("ShaderNode" + t) for t in ("NewGeometry", "TexNoise", "TexVoronoi", "MapRange", "Math", "MapRange", "BsdfTransparent", "MixShader", "Mix"))
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 7; vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = scale * 1.3
        w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(geo.outputs["Position"], vo.inputs["Vector"]); cr.inputs["From Max"].default_value = .03; w.new(vo.outputs["Distance"], cr.inputs["Value"])
        col.data_type = "RGBA"; col.inputs[6].default_value, col.inputs[7].default_value = (.93, .98, 1, 1), (.52, .76, .86, 1); w.new(cr.outputs[0], col.inputs[0]); w.new(col.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .16; b.inputs["Coat Weight"].default_value = .5
        sub.operation = "SUBTRACT"; w.new(nz.outputs["Fac"], sub.inputs[1]); sub.inputs[0].default_value = .1; th.inputs["From Min"].default_value, th.inputs["From Max"].default_value, th.inputs["To Max"].default_value = -.02, .06, .93
        w.new(sub.outputs[0], th.inputs["Value"]); w.new(th.outputs[0], mx.inputs[0]); w.new(tr.outputs[0], mx.inputs[1]); w.new(b.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0]); return m, sub.inputs[0]
    def grow(g, keys):
        for t, v in keys: k.key(g, "default_value", t, .1 + .85 * v, "SINE")

    # ------------------------------------------------------------ when the front half of the world is there
    HERE = A("Here's") - .05
    CUTS = [(A("So", 3) - .05, A("Now", 2) + .1), ((A("walls") - .2) - .05, A("and", 4) - .03), (A("Some") - .05, A("Only", 2) - .05)]
    FRONT = [(0, CUTS[0][0]), (CUTS[0][1], CUTS[1][0]), (CUTS[1][1], CUTS[2][0]), (CUTS[2][1], 1e9)]
    IN0, IN1 = CUTS[2][1], A("Congrats") - .05

    # ------------------------------------------------------------ ground
    def slab(x, y, depth, name):
        o = k.box((x[1] - x[0], y[1] - y[0], depth), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, -depth / 2), soilm, 0); o.name = name; o.data.materials.append(sand)
        for p in o.data.polygons:
            if p.normal.z > .5: p.material_index = 1
        return o
    back, front = slab((-40, 40), (0, 40), 14, "ground"), slab((-40, 40), (-50, 0), 14, "front")
    k.g, k.gx, k.gy, k.cutters = back, (-12, 18), (0, 40), []; vis([front], FRONT)
    pit = k.cyl(PIT_R, 9, (DX, 0, 4.6), sides=96, bevel=0); poolc = k.box((PX[1] - PX[0], PY[1] - PY[0], 2), ((PX[0] + PX[1]) / 2, (PY[0] + PY[1]) / 2, 1.05), None, 0)
    shaft = k.cyl(.55, 3.0, (DX, 0, -3.3), sides=40, bevel=0); chan = k.tube([(DX - .3, 0, -7.25), (DX + 6, 0, -7.4), (DX + 14, 0, -7.6), (45, 0, -8.2)], .5)
    bpy.context.view_layer.objects.active = chan
    for s in bpy.context.selected_objects: s.select_set(False)
    chan.select_set(True); bpy.ops.object.convert(target="MESH"); chan = bpy.context.object
    for c in (poolc, pit, shaft, chan): k.carve(c)
    m2 = front.modifiers.new("cut", "BOOLEAN"); m2.object, m2.solver, m2.operation = pit, "EXACT", "DIFFERENCE"
    t = A("dig"); k.move(pit, [(0, (DX, 0, 4.6)), (t, (DX, 0, 4.6)), (A("deep") - .15, (DX, 0, 4.5 - PIT_D))])
    for i in range(4): k.sound("dirt", t + .05 + i * .33)
    pc = tuple(poolc.location); t = A("pour"); k.move(poolc, [(0, pc), (t - .35, pc), (t + .2, (pc[0], pc[1], .58))]); k.sound("dirt", t - .3)
    t = A("dig", 2); k.key(shaft, "location", 0, (-60, 0, -3.3), "CONSTANT"); k.move(shaft, [(t, (DX, 0, -3.3)), (t + .55, (DX, 0, -5.9))]); k.move(chan, [(0, (-60, 0, 0)), (t + .3, (-60, 0, 0)), (t + .95, (0, 0, 0))], interp="SINE")
    k.sound("dirt", t); k.sound("dirt", t + .35); k.sound("rock", t + .6)
    k.details(260, 0)
    for i, (o, p) in enumerate(k.bits): z = p[2] * 5; o.scale = tuple(v * (2 + 1.6 * (i % 5) / 4) for v in o.scale); o.location.z = z; k.bits[i] = (o, (p[0], p[1], z))
    def hf(x, y):
        d = max(abs(x) - 40, y - 40, -50 - y, 0); s = min(1, d / 70); s = s * s * (3 - 2 * s)
        return s * (4.5 + 7 * noise.noise(Vector((x * .013, y * .019, 1.7))) + 1.5 * noise.noise(Vector((x * .05, y * .06, 4))))
    v, f = [], []; G = 61; S = 10
    for j in range(G):
        for i in range(G): x, y = (i - 30) * S, (j - 30) * S; v.append((x, y, hf(x, y)))
    for j in range(G - 1):
        for i in range(G - 1):
            cx, cy = (i - 29.5) * S, (j - 29.5) * S
            if abs(cx) < 40 and -50 < cy < 40: continue
            a = j * G + i; f.append((a, a + 1, a + G + 1, a + G))
    far = k.add("far", v, f, sand, True); sm = far.modifiers.new("s", "SUBSURF"); sm.subdivision_type = "SIMPLE"; sm.levels = sm.render_levels = 1
    # mountains on the whole horizon
    v, f = [], []; Q, W = 640, 40
    for j in range(W):
        for i in range(Q):
            a = i / Q * math.tau; r = 280 + j * 7.5; p = Vector((math.cos(a) * r, math.sin(a) * r, 0)); u = j / (W - 1); prof = math.sin(min(1, u * 1.15) * math.pi * .55)
            h = prof * (26 + 62 * abs(noise.fractal(p * .0085, .85, 2.1, 8)) + 30 * noise.noise(p * .004)); v.append((p.x, p.y, h - 3))
    for j in range(W - 1):
        for i in range(Q): a, b = j * Q + i, j * Q + (i + 1) % Q; f.append((a, a + Q, b + Q, b))
    k.add("mountains", v, f, k.mat("mountain", "#AD8F78", .95, 0, 0, 0, 0, .7, .35), True)

    # ------------------------------------------------------------ pebbles, bushes, rocks
    peb = bpy.data.collections.new("pebbles"); k.lib.children.link(peb); pm = [k.mat(f"peb{i}", c, .9, 0, 0, 0, 0, .2, 30) for i, c in enumerate(("#A88F74", "#8C7762", "#C2AB8E"))]
    for i in range(6): k.rock(.05, 40 + i, pm[i % 3], peb)
    for y, sp in (((0, 40), None), ((-45, 0), FRONT)):
        p = k.add("pebbleplane", [(-34, y[0], 0), (34, y[0], 0), (34, y[1], 0), (-34, y[1], 0)], [(0, 1, 2, 3)]); k.scatter(p, peb, 1.7, (.25, 1.5), 5, avoid=[pit, poolc], keep=False, tilt=1.5)
        if sp: vis([p], sp)
    def free(x, y): return not (-13 < x < 12 and -15 < y < 21) and not (-6 < x < 16 and -52 < y < -5)
    c = k.model("wild_rooibos_bush", (0, 0, -50), 0, 1); full = c.instance_collection; bpy.data.objects.remove(c); subs = []
    for o in sorted(full.objects, key=lambda o: o.name): s = bpy.data.collections.new("bush_" + o.name); k.lib.children.link(s); s.objects.link(o); b = o.bound_box; s.instance_offset = (sum(q[0] for q in b) / 8, sum(q[1] for q in b) / 8, 0); subs.append(s)
    nfront = []
    for i in range(110):
        x, y = R.uniform(-60, 60), R.uniform(-48, 75)
        if free(x, y): e = inst(subs[i % len(subs)], (x, y, hf(x, y) - .02), R.uniform(0, 360), R.uniform(1.0, 2.3)); (nfront.append(e) if y < 0 else None)
    for x, y, r, s, nm in ((-14.5, 23, 20, 1.5, "02"), (15, 9, 140, 1.7, "02"), (13.5, 14, 80, 2.2, "05"), (-15, 5, 200, 2, "05"), (12.5, 4.5, 10, 1.3, "05"), (18, 26, 60, 2.4, "02"), (-22, 34, 100, 2.6, "02"), (16, -12, 30, 1.6, "02"), (-14, -9, 75, 1.8, "05")):
        o = k.model("namaqualand_boulder_" + nm, (x, y, -.03), r, s); (nfront.append(o) if y < 0 else None)
    vis(nfront, FRONT)

    # ------------------------------------------------------------ palms and the village
    leaf = island(k.mat("palm", "#6E8F3A", .55), .7, 1.25); trunk = k.tex("palm_bark", .8, tint=(2.2, 1.8, 1.4)); date = k.mat("dates", "#B5651D", .5)
    def palm(seed, h):
        r = random.Random(seed); lean = (r.uniform(-.9, .9), r.uniform(-.5, .5)); top = Vector((lean[0], lean[1], h)); v, f = [], []
        tr = k.tube([(0, 0, -.2), (lean[0] * .15, lean[1] * .15, h * .35), (lean[0] * .5, lean[1] * .5, h * .7), tuple(top)], .17, trunk)
        for q in range(22):
            a = q / 22 * math.tau + r.uniform(-.15, .15); up = r.uniform(-.25, 1.15); L = r.uniform(2.3, 3.0); d = Vector((math.cos(a), math.sin(a), 0)); side = Vector((-d.y, d.x, 0)); prev = None
            def at(u): return top + d * (L * u * math.cos(up * (1 - u * .4))) + Vector((0, 0, L * (math.sin(up) * u - .95 * u * u)))
            for s in range(1, 25):
                u = s / 24; p, p2 = at(u), at(u - 1 / 24); w = .62 * math.sin(math.pi * min(1, u * .88 + .1)); i = len(v)
                for sg in (-1, 1): j = len(v); tip = p + side * sg * w + d * .22 - Vector((0, 0, .22 * w + r.uniform(0, .08))); v += [tuple(p2), tuple(p), tuple(tip)]; f.append((j, j + 1, j + 2))
        o = [tr, k.add("fronds", v, f, leaf)]
        for q in range(4): a = r.uniform(0, 6.28); o.append(k.ball(.17, (top.x + .28 * math.cos(a), top.y + .28 * math.sin(a), top.z - .35), date, (1, 1, 1.6)))
        return coll(f"palm{seed}", o)
    palms = [palm(1, 6.5), palm(2, 8), palm(3, 5.2)]
    for i in range(46):
        x, y = R.uniform(-52, 52), R.uniform(30, 62)
        if -13 < x < 12 and y < 34: continue
        inst(palms[i % 3], (x, y, hf(x, y)), R.uniform(0, 360), R.uniform(.8, 1.3))
    for x, y in ((-19, 14), (-23, 9), (21, 13), (24, 6), (19, 19), (-18, 26)): inst(palms[R.randrange(3)], (x, y, 0), R.uniform(0, 360), R.uniform(.85, 1.15))
    for x, y in ((-28, -14), (30, -12), (-32, -26), (34, -30), (-45, 0), (46, 4)): inst(palms[R.randrange(3)], (x, y, hf(x, y)), R.uniform(0, 360), 1.1)
    def house(seed):
        r = random.Random(seed); w, d, h = r.uniform(5, 9), r.uniform(5, 7), r.uniform(3.2, 5.5); o = [k.box((w, d, h + 1), (0, 0, h / 2 - .5), plaster, .1), k.box((w + .15, d + .15, .35), (0, 0, h + .1), plaster, .06)]
        o.append(k.box((1, .12, 2), (r.uniform(-w * .3, w * .3), -d / 2, 1), darkw, .02))
        for i in range(3): o.append(k.box((.55, .12, .8), ((i - 1) * w * .3, -d / 2, h * .68), darkw, .02))
        for i in range(int(w / .8)): o.append(k.cyl(.07, .6, (-w / 2 + .5 + i * .8, -d / 2 - .1, h - .35), wood, 0, 8)); o[-1].rotation_euler[0] = math.pi / 2
        kind = seed % 3
        if kind == 0: o.append(k.ball(1, (0, 0, h), plaster, (min(w, d) * .42, min(w, d) * .42, min(w, d) * .4)))
        if kind == 1:  # windcatcher
            o.append(k.box((1.7, 1.7, 4.5), (w * .22, 0, h + 2.2), plaster, .05)); o.append(k.box((1.95, 1.95, .25), (w * .22, 0, h + 4.5), plaster, .05))
            for i in range(4): o.append(k.box((.2, .1, 1.8), (w * .22 - .57 + i * .38, -.86, h + 3.2), darkw, .01))
        return coll(f"house{seed}", o)
    houses = [house(i) for i in range(6)]
    for i, (x, y, r) in enumerate(((-34, 50, 12), (-25, 56, -6), (-15, 52, 4), (-6, 58, -8), (3, 53, 5), (12, 57, -4), (21, 51, 8), (30, 57, -10), (39, 52, -14), (-20, 68, 0), (-2, 70, 6), (16, 69, -5), (33, 70, 4), (-44, 60, 20), (48, 62, -20), (-52, 18, 70), (54, 20, -75), (-50, -30, 100), (52, -40, -110))):
        inst(houses[i % 6], (x, y, hf(x, y) - .15), r, R.uniform(.95, 1.25))
    k.model("wicker_basket_01", (-3.2, 3.6, 0), 30, 2.2); k.model("planter_pot_clay", (-2.7, 4.3, 0), 0, 2.6); k.model("planter_pot_clay", (-3.3, 4.5, 0), 70, 2.0)

    # ------------------------------------------------------------ bucket (the prop that stays)
    BX, BY = -2.0, -6.0
    def bucket(loc, water=True):
        o = [k.model("wooden_bucket_01", (0, 0, 0), 20, 1.6)]
        if water: o.append(k.cyl(.245, .02, (0, 0, .46), wat, 0, 48))
        return k.group(o, loc, "bucket")
    b1 = bucket((BX, BY, 0)); t = A("bucket"); fall(b1, t, 4); vis([b1], cut(FRONT, t - .3)); k.dust(t, (BX, BY, 0), .7); k.sound("thud", t); k.sound("splash", A("water")); k.sound("impact", t, -4)
    for i in range(22):  # splash
        a, s = R.uniform(0, 6.28), R.uniform(.25, .7); q = k.ball(R.uniform(.012, .032), (BX, BY, .5), wat); t1 = t + .02; k.hide(q, t1, t1 + .6)
        for u in (0, .33, .66, 1): k.key(q, "location", t1 + u * .55, (BX + math.cos(a) * s * u, BY + math.sin(a) * s * u, .5 + 1.9 * u * R.uniform(.85, 1) - 2.4 * u * u), "LINEAR")
    film, g0 = icefilm("filmb", 9); fo = k.cyl(.243, .014, (BX, BY, .485), film, 0, 48); vis([fo], [(A("overnight"), A("But") + 1.2)])
    t = A("ice"); grow(g0, ((0, 0), (A("technically"), 0), (t - .1, 1), (A("But") + .15, 1), (A("sunrise") + .4, 0))); flash(film, t, t + .4); k.sound("glass", t, -5)
    b1w = b1.children[1]; t = A("colder"); k.move(b1, [(t, (0, 0, 0)), (t + .08, (.09, 0, 0)), (t + .2, (-.07, .03, 0)), (t + .32, (.04, 0, 0)), (t + .45, (0, 0, 0))], "rotation_euler"); k.sound("drip", t)

    # ------------------------------------------------------------ pool
    CX, CY = (PX[0] + PX[1]) / 2, (PY[0] + PY[1]) / 2; rim = []; L = .62
    for sgn, x in ((-1, PX[0] - .2), (1, PX[1] + .2)):
        for i in range(round((PY[1] - PY[0] + .8) / L)): rim.append(cube8(x, PY[0] - .1 + i * L, -.12, .4, L - .05, .25 + R.uniform(-.01, .02), R.uniform(-.03, .03)))
    for y in (PY[0] - .2, PY[1] + .2):
        for i in range(round((PX[1] - PX[0]) / L)): rim.append(cube8(PX[0] + .34 + i * L, y, -.12, L - .05, .4, .25 + R.uniform(-.01, .02), R.uniform(-.03, .03)))
    ro = blocks("rim", rim, mudw); t = A("wide"); k.hide(ro, t - .3); fall(ro, t, 3); k.sound("rock", t); k.dust(t, (PX[1], PY[0], .1), 1.4)
    lin = k.box((PX[1] - PX[0] - .02, PY[1] - PY[0] - .02, .04), (CX, CY, -.4), mudw, 0); k.hide(lin, A("pour") + .15)
    w = k.water((PX[0] + .01, PX[1] - .01), (PY[0] + .01, PY[1] - .01), -.06, .32, color="#4FA9B5", tint=.5, waves=.3, scale=1.1); t = A("pour"); k.hide(w, t + .2); k.move(w, [(t + .2, (0, 0, -.3)), (A("pool") + .1, (0, 0, 0))], interp="SINE")
    k.sound("splash", t + .1); k.sound("splash", A("shallow"), -3); flash(w.data.materials[0], A("shallow"), A("pool") + .05)
    film2, g1 = icefilm("filmp", 1.1); fp = k.box((PX[1] - PX[0] - .02, PY[1] - PY[0] - .02, .05), (CX, CY, -.045), film2, 0); HARV = A("morning") - .15; vis([fp], [((A("can") - .18), A("again") + .3), (A("Now") + .2, HARV + .5)])
    grow(g1, ((0, 0), (A("even"), .15), (A("ice", 2), .75), (A("air") + .2, 1), (A("sun"), 1), (A("puddle") + .1, 0), (A("Now") + .2, 0), (A("fresh") + .1, 1), (HARV, 1), (HARV + .5, 0))); k.sound("glass", A("make"), -4); k.sound("glass", A("ice", 2), -6); k.sound("drip", A("puddle")); k.sound("glass", A("ice", 4), -3)
    # floes that break up as the ice turns back into a puddle
    for i in range(26):
        s = R.uniform(.35, .9); q = k.box((s, s * R.uniform(.6, 1), .07), (R.uniform(PX[0] + .6, PX[1] - .6), R.uniform(PY[0] + .6, PY[1] - .6), -.05), ice, .02); q.rotation_euler[2] = R.uniform(0, 6); t = A("sun") + R.uniform(.4, .8); p = q.location; k.hide(q, t, A("again") + .3)
        k.key(q, "scale", t, (1, 1, 1), "SINE"); k.key(q, "scale", A("again") + R.uniform(-.4, .25), (.05, .05, .3)); k.key(q, "location", t, tuple(p), "SINE"); k.key(q, "location", A("again"), (p.x + R.uniform(-.4, .4), p.y + R.uniform(-.4, .4), p.z))
    # pouring bucket
    b2 = bucket((-4.75, 6.0, 1.15), False); t = A("pour"); vis([b2], [(A("So") - .06, A("clear") - .6)]); k.move(b2, [(0, (0, 0, 0)), (t - .2, (0, -.2, 0)), (t + .15, (0, -1.95, 0))], "rotation_euler")
    st = k.tube([(-5.2, 6.0, 1.3), (-5.5, 6.0, 1.15), (-5.68, 6.0, .6), (-5.72, 6.0, -.1)], .1, wat); vis([st], [(t + .1, A("instead") + .2)])
    # heat leaving for space
    hot = k.mat("heat", "#FF4A0C", .5, 0, 0, 0, 1.7)
    for i in range(16):
        x, y, t = R.uniform(PX[0] + .5, PX[1] - .5), PY[0] + .8 + (i * 7 % 16) / 16 * 10, A("heat") - .15 + i * .11
        g = k.group([k.tube([(.16 * math.sin(q * 1.15), 0, q * .28) for q in range(11)], .05, hot), k.add("tip", [(-.2, 0, 2.75), (.2, 0, 2.75), (0, .2, 2.75), (0, -.2, 2.75), (0, 0, 3.25)], [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (0, 3, 1, 2)], hot)], (x, y, -3.4), "heat")
        vis([g], [(t, A("That's"))]); k.key(g, "location", t, (x, y, -3.4), "SINE", "EASE_IN"); k.key(g, "location", t + 2.3, (x, y, 46));
    k.sound("whoosh", A("escapes")); k.sound("whoosh", A("space"), -2)
    bd = board("RADIATIVE\nCOOLING", 2.5, 1.15, (-8.1, 11.0, -.35), 32, .36, .9); vis([bd], [(A("radiative") - .3, A("sun") - .5)]); fall(bd, A("radiative"), 6); k.sound("wood", A("radiative")); k.dust(A("radiative"), (-8.1, 11, 0), .8, "#CFE6EE"); flash(boardm, A("radiative"), A("cooling", end=True) - .1)
    th = k.group([k.box((.62, .08, 2.5), (0, 0, 1.45), white, .04), k.cyl(.17, .06, (0, -.06, .55), red, .01), k.box((.09, .05, .78), (0, -.06, .95), red, .01), k.box((.1, .03, 1.3), (0, -.045, 1.6), steel, .01), k.box((.08, .08, .8), (0, .05, .1), wood)] + [k.box((.14 if q % 5 else .22, .02, .02), (.17, -.045, .85 + q * .11), ink, 0) for q in range(14)] + [k.text("+1°C", .3, (0, -.05, 2.42), red)], (-5.7, 8.4, -.35), "thermo"); th.rotation_euler[2] = math.radians(18)
    t = A("above"); vis([th], [(A("air") - .32, A("sun") - .5)]); fall(th, A("air"), 5); k.sound("wood", A("air")); k.dust(A("air"), (-5.7, 8.4, 0), .6, "#CFE6EE"); flash(red, t, t + .45)

    # ------------------------------------------------------------ ten meter wall
    t0, t1 = A("build") - .1, A("wall") - .05; NW = 20; wx = PX[0] - 1.25
    for c in range(NW):
        z, it = c * .5, []; th_ = .75 - .3 * c / NW
        for lay in (-1, 1):
            y = 1 - (.45 if c % 2 else 0)
            while y < 19: a, b = max(1, y), min(19, y + .9); (it.append(cube8(wx + lay * th_ / 2, (a + b) / 2, z, th_ - .02, b - a - .03, .475 + R.uniform(-.012, .012), R.uniform(-.012, .012))) if b - a > .1 else None); y += .9
        if c < NW - 3:
            for q in range(5): it.append(cube8(wx - 1.0 + .03 * c, 1.6 + q * 4.2, z, 1.0 - .035 * c, 1.0, .47))
        o = blocks("wall", it, wallm); t = t0 + (t1 - t0) * (c / (NW - 1)) ** .85; k.hide(o, t - .3); fall(o, t, 6)
        if c % 3 == 0: k.sound("rock", t, -3)
    wc = k.box((.9, 17.9, 9.9), (wx, 10, 4.95), core, 0); wc.scale.z = .01; wc.location.z = 0; k.hide(wc, t0); k.key(wc, "scale", t0, (.75, 1, .01), "LINEAR"); k.key(wc, "scale", t1, (.6, 1, .99)); k.key(wc, "location", t0, (wx, 10, .05), "LINEAR"); k.key(wc, "location", t1, (wx, 10, 4.9))
    flash(wallm, A("wall"), A("wall") + .42); k.dust(t1, (wx + .5, 2, .2), 2.4); k.dust(t1 + .02, (wx + 1, 12, .2), 2.4); k.sound("impact", A("wall"), -3)
    r10 = rule(10, (wx + 1.3, .8, 0), "z", .3); b10 = board("10 M", 4.0, 1.9, (wx + 3.6, -.4, 0), 14, 1.3, 1.6); vis([r10, b10], [(A("meter") - .3, A("Now"))]); fall(r10, A("meter"), 6); fall(b10, A("meter") + .1, 6); k.sound("wood", A("meter"))

    # ------------------------------------------------------------ harvested slabs beside the pool, then summer
    stack = []
    for q in range(12):
        z, i = q // 4, q % 4; o = blocks("slab", [cube8(0, 0, 0, 1.15 + R.uniform(-.1, .1), .85 + R.uniform(-.06, .06), .33, R.uniform(-.08, .08))], ice, .035); o.location = (-2.9 + (i % 2) * 1.22 + R.uniform(-.04, .04), 7.6 + (i // 2) * .92, z * .335 + .01); stack.append(o); t = HARV + q * .055; vis([o], [(t - .28, CUTS[0][0])])
        p = tuple(o.location); k.key(o, "location", t - .28, (CX + 1, p[1] + 1, .1), "SINE", "EASE_OUT"); k.key(o, "location", t - .1, ((CX + 1 + p[0]) / 2, p[1] + .4, 2.6), "QUAD", "EASE_IN"); k.key(o, "location", t, p)
        s0 = A("summer"); k.key(o, "scale", s0, (1, 1, 1), "SINE"); k.key(o, "scale", CUTS[0][0], (.72, .72, .42)); k.key(o, "location", s0, p, "SINE"); k.key(o, "location", CUTS[0][0], (p[0] * .75 + -2.3 * .25, p[1] * .75 + 8.06 * .25, z * .14 + .01))
        if q % 3 == 0: k.sound("glass", t, -6)
    pud = k.cyl(1.9, .02, (-2.3, 8.06, .004), wat, 0, 64); k.hide(pud, A("summer")); k.key(pud, "scale", A("summer"), (.4, .4, 1), "SINE"); k.key(pud, "scale", CUTS[0][0], (1.1, .85, 1)); vis([pud], [(A("summer"), CUTS[0][0])]); k.sound("drip", A("summer") + .3); k.sound("drip", A("coming"))

    # ------------------------------------------------------------ pit: slabs, lump, layers
    r5 = rule(5, (DX - 3.75, .5, -PIT_D), "z", .24); b5 = board("5 M", 2.5, 1.4, (DX - 2.1, .8, -PIT_D), 0, 1.0, 1.9); vis([r5, b5], [(A("five") - .1, A("But", 3) - .02)]); fall(r5, A("meters") - .05, 7); fall(b5, A("meters"), 7); k.sound("wood", A("meters"))
    LUMP = A("lump") - .28; t0 = A("throw") - .1; t1 = A("all", 2) + .45
    for i in range(34):
        z = i // 12; a = R.uniform(-.35, .35); o = blocks("fall", [cube8(0, 0, -.18, 1.15, .85, .36)], ice, .04); x, y = DX - 2.6 + (i % 4) * 1.6 + R.uniform(-.25, .25), .75 + (i // 4 % 3) * 1.05 + R.uniform(-.12, .12); zz = -PIT_D + .22 + z * .5 + R.uniform(0, .1)
        t = t0 + (t1 - t0) * i / 33; vis([o], [(t - .5, LUMP)]); k.key(o, "location", t - .5, (DX + 6.5 + R.uniform(-.5, .5), y + .3, 1.2), "SINE"); k.key(o, "location", t - .28, ((x + DX + 6) / 2, y, 2.2), "QUAD", "EASE_IN"); k.key(o, "location", t, (x, y, zz))
        k.key(o, "rotation_euler", t - .5, (R.uniform(-2, 2), R.uniform(-2, 2), 0), "LINEAR"); k.key(o, "rotation_euler", t, (R.uniform(-.16, .16), R.uniform(-.16, .16), a))
        q = A("freezes"); k.key(o, "location", q, (x, y, zz), "SINE"); k.key(o, "location", LUMP, (DX + (x - DX) * .72, 1.9 + (y - 1.9) * .72, zz + .12))
        if i % 5 == 0: k.sound("glass", t, -5); k.sound("thud", t, -6)
    LZ = -PIT_D + 1.5; rl = random.Random(5); it = [cube8(-.3, -.15, .9, 1.9, 1.5, .61)]  # the flat top slab carries the builder
    for lz, rx, ry in ((-1.5, 2.5, 1.75), (-.95, 2.75, 1.95), (-.4, 2.55, 1.85), (.15, 2.1, 1.5), (.62, 1.45, 1.05)):
        for q in range(15):
            aa = q * 2.4 + lz; d_ = math.sqrt((q + .5) / 15); cx, cy = rx * .78 * d_ * math.cos(aa), ry * .72 * d_ * math.sin(aa)
            m3 = Euler((rl.uniform(-.24, .24), rl.uniform(-.24, .24), rl.uniform(-.6, .6))).to_matrix(); it.append([tuple(m3 @ Vector(c) + Vector((cx, cy, lz + .3))) for c in cube8(0, 0, -.3, 1.15, .85, .6)])
    lumpm = k.mats["lump"] = bpy.data.materials.new("lump"); lumpm.use_nodes = True; q_, w_ = lumpm.node_tree.nodes, lumpm.node_tree.links; bs = q_["Principled BSDF"]
    geo, vo, cr, mxc, nz, bp = (q_.new("ShaderNode" + t) for t in ("TexCoord", "TexVoronoi", "MapRange", "Mix", "TexNoise", "Bump")); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.5; nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 6
    w_.new(geo.outputs["Object"], vo.inputs["Vector"]); w_.new(geo.outputs["Object"], nz.inputs["Vector"]); w_.new(vo.outputs["Distance"], cr.inputs["Value"]); cr.inputs["From Max"].default_value = .035; mxc.data_type = "RGBA"; mxc.inputs[6].default_value, mxc.inputs[7].default_value = (.93, .98, 1, 1), (.40, .68, .80, 1)
    w_.new(cr.outputs[0], mxc.inputs[0]); w_.new(mxc.outputs[2], bs.inputs["Base Color"]); w_.new(nz.outputs["Fac"], bp.inputs["Height"]); bp.inputs["Strength"].default_value = .25; w_.new(bp.outputs[0], bs.inputs["Normal"]); bs.inputs["Roughness"].default_value = .12; bs.inputs["Coat Weight"].default_value = .7; bs.inputs["Subsurface Weight"].default_value = .2; bs.inputs["Subsurface Radius"].default_value = (.08, .16, .2)
    lump = blocks("lump", it, lumpm, 0); lump.location = (DX, 2.35, LZ); rm = lump.modifiers.new("fuse", "REMESH"); rm.mode, rm.voxel_size, rm.use_smooth_shade = "VOXEL", .055, True; sm = lump.modifiers.new("soft", "SMOOTH"); sm.factor, sm.iterations = .5, 5
    vis([lump], [(LUMP, A("put") - .02)]); s = tuple(lump.scale); k.key(lump, "scale", LUMP, tuple(q * .8 for q in s), "CUBIC", "EASE_OUT"); k.key(lump, "scale", LUMP + .16, tuple(q * 1.07 for q in s)); k.key(lump, "scale", LUMP + .28, s); k.sound("glass", LUMP); k.sound("impact", LUMP + .05, -4); k.dust(LUMP, (DX, .6, -3.6), 2.2, "#DDEFF5", 16)

    ICEH, STH, PER = .55, .2, 5; TOP = -PIT_D + .03 + PER * ICEH + (PER - 1) * STH
    st0, st1 = A("put") + .1, A("layers") + .05; seq = []; z = -PIT_D + .03
    for i in range(PER): seq.append(("ice", z)); z += ICEH; (seq.append(("straw", z)) if i < PER - 1 else None); z += STH
    gb, gf = k.group([], (0, 0, -PIT_D), "stackback"), k.group([], (0, 0, -PIT_D), "stackfront")
    def strands(half, zz, seed, n=900):
        r = random.Random(seed); v, f = [], []
        for _ in range(n):
            a, d = r.uniform(0, math.pi), (PIT_R - .15) * math.sqrt(r.random()); x, y = DX + d * math.cos(a), half * d * math.sin(a); L_, b, w_ = r.uniform(.15, .42), r.uniform(0, 6.28), .008; e = r.uniform(-.08, .12)
            if half * (y + math.sin(b) * L_) < 0.0 and r.random() < .5: b = -b
            j = len(v); dx, dy = math.cos(b) * L_, math.sin(b) * L_; q = zz + r.uniform(.0, STH + .05); v += [(x - dy * w_ / L_, y + dx * w_ / L_, q), (x + dy * w_ / L_, y - dx * w_ / L_, q), (x + dx, y + dy, q + e)]; f.append((j, j + 1, j + 2))
        for _ in range(420):  # fringe on the cut face
            x = DX + r.uniform(-PIT_R + .1, PIT_R - .1); j = len(v); q = zz + r.uniform(.0, STH); L_ = r.uniform(.05, .22); e = r.uniform(-.12, .05); s_ = r.uniform(-.1, .1); v += [(x - .008, 0, q), (x + .008, 0, q), (x + s_, -L_ * (1 if half > 0 else -1), q + e)]; f.append((j, j + 1, j + 2))
        return k.add("strands", v, f, strawm)
    for i, (kind, z) in enumerate(seq):
        t = st0 + (st1 - st0) * i / (len(seq) - 1)
        for half, par in ((1, gb), (-1, gf)):
            if kind == "ice":
                it = []; r = random.Random(i * 3 + 1); by = 0
                while by < PIT_R:
                    dy = .78; x = -PIT_R - r.uniform(0, .8)
                    while x < PIT_R:
                        dx = r.uniform(.85, 1.25); lim = math.sqrt(max(0, (PIT_R - .06) ** 2 - (by + dy * .75) ** 2)); a, b = max(-lim, x), min(lim, x + dx)
                        if b - a > .25: c8 = cube8(DX + (a + b) / 2, half * (by + dy / 2), z, b - a - .035, dy - .035, ICEH - r.uniform(.0, .035)); it.append(c8)
                        x += dx
                    by += dy
                o = blocks("icelayer", it, ice, .04)
            else:
                v = [(DX + (PIT_R - .05) * math.cos(a / 40 * math.pi), half * (PIT_R - .05) * math.sin(a / 40 * math.pi), zz) for zz in (z, z + STH - .02) for a in range(41)]
                f = [tuple(range(40, -1, -1)), tuple(range(41, 82))] + [(a, (a + 1) % 41, 41 + (a + 1) % 41, 41 + a) for a in range(41)]
                if half < 0: f = [tuple(reversed(q)) for q in f]
                o = k.group([k.add("straw", v, f, strawt), strands(half, z, i)], (0, 0, 0), "strawlayer")
            o.parent = par; o.location = (0, 0, PIT_D); vis([o], [(t - .3, IN1)] if half > 0 else [(CUTS[0][1], CUTS[1][0]), (IN0, IN1)])
            if half > 0: fall(o, t, 6); k.sound("glass" if kind == "ice" else "dirt", t, -4)
    flash(strawt, A("straw"), A("straw") + .4); flash(strawm, A("straw"), A("straw") + .4)
    m0, m1, m2_ = A("ice", 6), A("puddle", 2), A("faster") + .5
    for g in (gb, gf): k.key(g, "scale", m0, (1, 1, 1), "SINE"); k.key(g, "scale", m1, (1, 1, .97), "SINE"); k.key(g, "scale", m2_, (1, 1, .86))
    FT = lambda s: -PIT_D + (TOP + PIT_D) * s
    # melt water in the pit and the drain
    pw = k.water((DX - PIT_R - .3, DX + PIT_R + .3), (-.03, PIT_R + .2), 1, 1, color="#5FB4C4", tint=.42, waves=.2, scale=2); pw.location.z = -PIT_D; DR = A("drain") + .25
    vis([pw], [(m0, A("Only", 2) - .05)]); k.move(pw, [(m0, (1, 1, .02)), (m1, (1, 1, .4)), (m2_, (1, 1, 1.05)), (DR, (1, 1, 1.08)), (A("bottom") + .2, (1, 1, .02))], "scale", "SINE")
    for q in range(5): k.sound("drip", m0 + .2 + q * .62)
    ring = k.group([blocks("ring", [cube8(DX + .66 * math.cos(a), .66 * math.sin(a), -PIT_D - .02 - c * .3, .3, .3, .27, a) for a in [math.radians(q) for q in range(8, 180, 27)] for c in range(8)], mudw_ring := island(k.mat("ringstone", "#B59A78", .85, 0, 0, 0, 0, .3, 14), .75, 1.15), .03)], (0, 0, 0), "ring")
    k.hide(ring, A("drain") - .05); fall(ring, A("drain") + .1, 3); flash(mudw_ring, A("drain") + .05, A("drain") + .5); k.sound("rock", A("drain"))
    col = k.cyl(.42, 2.4, (DX, .06, -6.2), wat, 0, 32); cw = k.box((42, .5, .3), (DX + 20.9, .28, -7.68), wat, 0); cw.rotation_euler[1] = .012; vis([col, cw], [(DR, A("Only", 2) - .05)])
    k.key(col, "scale", DR, (1, 1, .05), "QUAD", "EASE_IN"); k.key(col, "scale", DR + .25, (1, 1, 1)); k.key(col, "location", DR, (DX, .06, -5.1), "QUAD", "EASE_IN"); k.key(col, "location", DR + .25, (DX, .06, -6.2)); k.key(cw, "location", DR, (DX - 21, .28, -7.4), "SINE"); k.key(cw, "location", DR + .75, (DX + 20.9, .28, -7.68)); k.sound("splash", DR); k.sound("splash", DR + .6, -4)

    # ------------------------------------------------------------ dome
    t0, t1 = A("Here's") + .3, A("dome") - .1; ch = DH / NC
    def prof(z): u = z / DH; ri = 4.5 * (1 - u ** 1.45) ** .82 + .42 * u; return max(.42, ri), max(.42, ri) + 2.0 - 1.5 * u
    for c in range(NC):
        z = c * ch; ri, ro_ = prof(z + ch * .4); ro_ += .16 * (1 - (c % 4) / 3) if c < NC - 2 else 0; lay = max(1, round((ro_ - ri) / .5)); t = t0 + (t1 - t0) * (c / (NC - 1)) ** .8
        for half, spans in ((1, [(0, 1e9)]), (-1, FRONT)):
            it = []; dr = (ro_ - ri) / lay
            for j in range(lay):
                ra, rb = ri + j * dr, ri + (j + 1) * dr; nb_ = max(9, round(math.pi * (ra + rb) / 2 / .85)); da = math.pi / nb_; e = [0.0] + [((c + j) % 2 * .5 + i) * da for i in range(nb_ + 1)] + [math.pi]; e = sorted({round(min(math.pi, max(0, q)), 5) for q in e})
                for a, b in zip(e, e[1:]):
                    if b - a < .02: continue
                    g_ = .014 / rb; a_, b_ = a + (g_ if a > 0 else 0), b - (g_ if b < math.pi else 0); jt = R.uniform(-.02, .02) if j == lay - 1 else 0; r0, r1 = ra + .012, rb - .012 + jt; ps = [(r0, a_), (r1, a_), (r1, b_), (r0, b_)]
                    it.append([(DX + r_ * math.cos(q), half * r_ * math.sin(q), zz) for zz in (z + .012, z + ch - .012) for r_, q in (ps if half > 0 else ps[::-1])])
            o = blocks("dome", it, mud, .022)
            S_ = 40; ra, rb = ri + .05, ro_ - .16; v = [(DX + r_ * math.cos(q / S_ * math.pi), half * (r_ * math.sin(q / S_ * math.pi) + (.02 if q in (0, S_) else 0)), zz) for zz in (z, z + ch) for r_ in (ra, rb) for q in range(S_ + 1)]; M = S_ + 1; f = []
            for q in range(S_): f += [(q, q + 1, M + q + 1, M + q), (2 * M + q, 3 * M + q, 3 * M + q + 1, 2 * M + q + 1), (q, 2 * M + q, 2 * M + q + 1, q + 1), (M + q, M + q + 1, 3 * M + q + 1, 3 * M + q)]
            f += [(0, M, 3 * M, 2 * M), (S_, 2 * M + S_, 3 * M + S_, M + S_)]; m_ = k.add("domecore", v, f, core); m_.parent = o
            vis([o], cut(spans, t - .3)); fall(o, t, 7)
        if c % 3 == 0: k.sound("rock", t, -2); k.dust(t, (DX - ro_ * .7, -ro_ * .7, z), 1.6)
    flash(mud, A("dome"), A("dome") + .5) ; k.sound("impact", A("dome")); y0 = A("yakhchal")
    n_, l_ = mud.node_tree.nodes, None
    flash(mud, y0, y0 + .6); k.sound("impact", y0); k.sound("thunder", y0, -4)
    plug = k.group([k.cyl(.78, .3, (0, 0, .15), plaster, .05), k.ball(.55, (0, 0, .25), plaster, (1, 1, .5))], (DX, 0, DH), "plug"); HO = A("tiny"); vis([plug], [(t1 - .2, HO + 1.0)]); fall(plug, t1 + .05, 6)
    k.key(plug, "location", HO - .1, (DX, 0, DH), "QUAD", "EASE_OUT"); k.key(plug, "location", HO + .7, (DX + 5, -2, DH + 9)); k.sound("pop", HO - .05, 6); k.sound("impact", HO, -2)
    arch = k.cyl(.575, .1, (0, -1.2, 1.75), darkw, 0, 40); arch.rotation_euler[0] = math.pi / 2
    door = k.group([k.box((2.5, 2.4, 3.0), (0, 0, 1.4), plaster, .12), k.box((2.75, 2.6, .28), (0, 0, 2.95), plaster, .06), k.box((1.15, .1, 1.75), (0, -1.2, .87), darkw, .02), arch, k.box((.5, .06, 1.6), (-.26, -1.25, .82), wood, .015), k.box((.5, .06, 1.6), (.26, -1.25, .82), wood, .015)], (DX + .4, -6.1, 0), "door")
    vis([door], cut([q for q in FRONT if q[0] != IN0], t0 + .7) + [(IN1, 1e9)]); fall(door, t0 + 1.0, 6); k.sound("thud", t0 + 1.0)
    # sunbeams
    def beam(name, r0, r1, L_, el, az, base, alpha):
        m = bpy.data.materials.new(name); m.use_nodes = True; q, w = m.node_tree.nodes, m.node_tree.links; q.remove(q["Principled BSDF"]); em, tr, mx, lw, mu = (q.new("ShaderNode" + x) for x in ("Emission", "BsdfTransparent", "MixShader", "LayerWeight", "Math")); em.inputs[0].default_value = (1, .86, .58, 1); em.inputs[1].default_value = 1.6
        lw.inputs[0].default_value = .5; inv, pw_, st, nz = (q.new("ShaderNode" + x) for x in ("Math", "Math", "MapRange", "TexNoise")); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; w.new(lw.outputs["Facing"], inv.inputs[1]); pw_.operation = "POWER"; pw_.inputs[1].default_value = 2.6; w.new(inv.outputs[0], pw_.inputs[0])
        geo = q.new("ShaderNodeNewGeometry"); nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = .9, 3; w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], st.inputs["Value"]); st.inputs["From Min"].default_value, st.inputs["From Max"].default_value, st.inputs["To Min"].default_value, st.inputs["To Max"].default_value = .3, .7, alpha * .45, alpha
        mu.operation = "MULTIPLY"; w.new(pw_.outputs[0], mu.inputs[0]); w.new(st.outputs[0], mu.inputs[1]); w.new(mu.outputs[0], mx.inputs[0]); w.new(tr.outputs[0], mx.inputs[1]); w.new(em.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
        v = [(r_ * math.cos(a / 48 * math.tau), r_ * math.sin(a / 48 * math.tau), zz) for zz, r_ in ((0, r1), (L_, r0)) for a in range(48)]; o = k.add(name, v, [(a, (a + 1) % 48, 48 + (a + 1) % 48, 48 + a) for a in range(48)], m, True); o.location = base; o.rotation_euler = (math.radians(90 - el), 0, math.radians(az)); o.visible_shadow = o.visible_diffuse = o.visible_glossy = False; return o
    bm = beam("beamday", 3.4, 3.0, 26, 76, -55, (DX, .2, -3.0), .2); vis([bm], [(A("shines"), HERE)]); k.key(bm, "scale", A("shines"), (.2, .2, 1), "SINE"); k.key(bm, "scale", A("right") + .1, (1, 1, 1)); k.sound("whoosh", A("shines"))
    wetm = k.mats["puddle"] = bpy.data.materials.new("puddle"); wetm.use_nodes = True; q_, w_ = wetm.node_tree.nodes, wetm.node_tree.links; q_.remove(q_["Principled BSDF"])
    tc, ln, n1, n2, ad, sb, ed, bp, tr, gl, fr, m1_, m2x, clr = (q_.new("ShaderNode" + t) for t in ("TexCoord", "VectorMath", "TexNoise", "TexNoise", "Math", "Math", "MapRange", "Bump", "BsdfTransparent", "BsdfGlossy", "Fresnel", "MixShader", "MixShader", "BsdfTransparent")); ln.operation = "LENGTH"; w_.new(tc.outputs["Object"], ln.inputs[0])
    n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value, n2.inputs["Scale"].default_value = 1.15, 5, 4.5; w_.new(tc.outputs["Object"], n1.inputs["Vector"]); w_.new(tc.outputs["Object"], n2.inputs["Vector"]); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 4.2; w_.new(n1.outputs["Fac"], ad.inputs[0]); w_.new(ln.outputs["Value"], ad.inputs[2])
    sb.operation = "SUBTRACT"; w_.new(ad.outputs[0], sb.inputs[1]); w_.new(sb.outputs[0], ed.inputs["Value"]); ed.inputs["From Max"].default_value = .12; tr.inputs[0].default_value = (.26, .60, .76, 1); gl.inputs["Roughness"].default_value = .04; bp.inputs["Strength"].default_value = .12; fr.inputs[0].default_value = 1.5
    w_.new(n2.outputs["Fac"], bp.inputs["Height"]); w_.new(bp.outputs[0], gl.inputs["Normal"]); w_.new(bp.outputs[0], fr.inputs["Normal"]); w_.new(fr.outputs[0], m1_.inputs[0]); w_.new(tr.outputs[0], m1_.inputs[1]); w_.new(gl.outputs[0], m1_.inputs[2]); w_.new(ed.outputs[0], m2x.inputs[0]); w_.new(clr.outputs[0], m2x.inputs[1]); w_.new(m1_.outputs[0], m2x.inputs[2]); w_.new(m2x.outputs[0], q_["Material Output"].inputs[0])
    wet = k.add("puddle", [((PIT_R - .1) * math.cos(q / 64 * math.tau), (PIT_R - .1) * math.sin(q / 64 * math.tau), 0) for q in range(64)], [tuple(range(64))], wetm); wet.location = (DX, 0, TOP + .02); wet.visible_shadow = False; vis([wet], [(A("shines"), HERE)]); k.key(sb.inputs[0], "default_value", A("shines"), 2.0, "SINE"); k.key(sb.inputs[0], "default_value", HERE, 5.6); k.sound("drip", A("right"))
    for q in range(5):  # the top layer drips in the sun
        d = k.ball(.05, (DX - 2 + q, -.05, TOP), wat, (1, 1, 1.5)); t = A("right") + .1 + q * .13; k.hide(d, t, t + .55); k.key(d, "location", t, (DX - 2 + q, -.06, TOP - .1), "QUAD", "EASE_IN"); k.key(d, "location", t + .5, (DX - 2 + q, -.06, TOP - 2.6))

    # ------------------------------------------------------------ two meter board, egg whites
    e0 = DX - prof(.9)[1]; r2 = rule(2, (e0 - .05, -.12, 1.05), "x", .24); b2m = k.group([k.box((1.35, .06, .75), (0, 0, 0), boardm, .015), k.text("2 M", .5, (0, -.036, 0), ink)], (e0 + .95, -.14, 1.72), "b2"); sp = [(A("two") - .28, CUTS[1][1])]; vis([r2, b2m], sp); fall(r2, A("two"), 4); fall(b2m, A("meters", 2), 4); flash(rulea, A("two"), A("meters", 2) + .4); k.sound("wood", A("two")); k.sound("wood", A("meters", 2), -4)
    TX, TY = -1.6, -9.4; MS = [(CUTS[1][1], CUTS[2][0])]; tub = k.group([k.model("wooden_bucket_02", (0, 0, 0), 0, 1.9), k.cyl(.535, .06, (0, 0, .5), k.mat("wetmortar", "#9A8260", .35, 0, 0, .4, 0, .8, 9), 0, 48)], (TX, TY, 0), "tub"); vis([tub], MS)
    egg, yolk, goo = k.mat("egg", "#F6EFE2", .35), k.mat("yolk", "#F5A816", .2, 0, 0, .5), k.mat("goo", "#F4F1DA", .08, 0, 0, .8, 0, 0, 1, .6); EG = A("egg")
    for i in range(7):
        x, y = TX + .3 * math.cos(i * 2.4) * (.4 + .12 * i % 1), TY + .3 * math.sin(i * 2.4) * .8; t = EG - .12 + i * .11; e = k.ball(1, (x, y, .6), egg, (.075, .075, .1)); vis([e], [(t - .35, t)]); k.key(e, "location", t - .35, (x, y, 2.6), "QUAD", "EASE_IN"); k.key(e, "location", t, (x, y, .58)); k.key(e, "rotation_euler", t - .35, (0, 0, 0), "LINEAR"); k.key(e, "rotation_euler", t, (2, 1, 0))
        y_ = k.ball(1, (x, y, .55), yolk, (.05, .05, .03)); g_ = k.ball(1, (x, y, .535), goo, (.14, .13, .014)); vis([y_, g_], [(t, CUTS[2][0])])
        for s in (-1, 1): h = k.ball(1, (x + s * .1, y, .57), egg, (.07, .075, .045)); h.rotation_euler = (s * .6, s * .8, i); vis([h], [(t, CUTS[2][0])]); k.key(h, "location", t, (x, y, .57), "EXPO", "EASE_OUT"); k.key(h, "location", t + .3, (x + s * .13, y + .05 * s, .56))
        k.sound("pop", t, -1)
    flash(egg, EG, A("whites", end=True)); k.sound("splash", EG + .1, -6)
    for q in range(9): o = blocks("spare", [cube8(-3.4 + (q % 3) * .55, -8.3 + (q // 3 % 2) * .9, (q // 6) * .3, .5, .8, .27, R.uniform(-.1, .1))], sparem, .025); vis([o], [(HERE, CUTS[1][0]), (CUTS[1][1], CUTS[2][0]), (IN1, 1e9)])

    # ------------------------------------------------------------ fridge
    FX, FY = 7.6, -10.6; inn = k.mat("inner", "#DDE7EA", .4, 0, 0, 0, .25); fr = [k.box((1.25, .52, 2.6), (0, .29, 1.4), white, .06), k.box((1.25, .64, .97), (0, -.23, 2.215), white, .06), k.box((1.25, .64, .14), (0, -.23, .17), white, .04)] + [k.box((.1, .64, 1.6), (s * .575, -.23, 1.0), white, .03) for s in (-1, 1)] + [k.box((1.04, .02, 1.48), (0, .02, .98), inn, 0)] + [k.box((1.04, .5, .025), (0, -.24, z), steel, .005) for z in (.70, 1.18)]
    hinge = k.group([k.box((1.2, .12, 1.55), (.6, -.06, 0), white, .05), k.tube([(1.05, -.13, -.35), (1.05, -.24, -.3), (1.05, -.24, .3), (1.05, -.13, .35)], .028, steel)], (-.6, -.55, .97), "hinge"); fz = k.group([k.box((1.2, .12, .78), (0, -.61, 2.2), white, .05), k.tube([(.45, -.68, 2.0), (.45, -.79, 2.04), (.45, -.79, 2.34), (.45, -.68, 2.38)], .028, steel), k.box((.34, .02, .09), (-.3, -.68, 2.42), steel, .01)], (0, 0, 0), "freezer")
    ins = [blocks("fice", [cube8(-.25 + (q % 2) * .5, -.25, (.245, .715, 1.195)[q // 2], .4, .36, .3, (-.12, .08, .1, -.06, .05, .14)[q])], ice, .03) for q in range(6)]
    fridge = k.group(fr + [hinge, fz] + ins + [k.cyl(.07, .12, (x, y, .06), darkw, .01, 16) for x in (-.48, .48) for y in (-.4, .4)], (FX, FY, 0), "fridge"); fridge.rotation_euler[2] = math.radians(-10); t = A("fridge"); vis([fridge], [(t - .34, 1e9)]); fall(fridge, t, 8, .34); k.dust(t, (FX, FY - .3, .05), 1.6, n=16)
    flash(white, t + .02, t + .4); k.key(hinge, "rotation_euler", t + .3, (0, 0, 0), "SINE"); k.key(hinge, "rotation_euler", t + .85, (0, 0, -1.9)); k.sound("thud", t, 2); k.sound("impact", t); k.sound("glass", t + .5, -6)

    # ------------------------------------------------------------ builder
    J = k.builder((-1.15, -5.55, 0), -22, 1.0); root = J["root"]
    def stand(t, loc, rot): k.key(root, "location", t, loc, "CONSTANT"); k.key(root, "rotation_euler", t, (0, 0, math.radians(rot)), "CONSTANT")
    rest = dict(armR=(0, -9), armL=(0, 9), elbowR=0, elbowL=0, head=(0, 0), body=(0, 0))
    def reset(t): k.pose(J, t, .02, **rest)
    stand(0, (-1.15, -5.55, 0), -22); k.pose(J, None, armR=(-35, -10), elbowR=-30, armL=(-35, 10), elbowL=-30, head=(12, -18)); k.pose(J, A("overnight"), .5, armR=(0, -12), armL=(0, 12), elbowR=0, elbowL=0, head=(26, 0)); k.pose(J, A("sunrise"), .3, head=(-6, 0))
    for q in range(12): s = q % 2 * 2 - 1; k.pose(J, 4.0 + q * .11, .1, body=(5, 5 * s), armR=(-22, -6 - 3 * s), armL=(-22, 6 - 3 * s), elbowR=-70, elbowL=-70)  # shivers in the cold
    k.pose(J, A("But") - .05, .15, body=(0, 0), armR=(0, -12), armL=(0, 12), elbowR=0, elbowL=0)
    k.pose(J, A("all") - .1, .35, body=(24, 0), head=(22, -20), armR=(-30, -16), armL=(-30, 16)); k.pose(J, A("bucket", 2) - .35, .25, body=(0, 0), head=(4, -10), armR=(-28, -52), armL=(-28, 52), elbowR=-75, elbowL=-75)
    t = A("So") - .06; stand(t, (-3.95, 6.0, 0), -90); reset(t); k.pose(J, t + .03, .05, armR=(-72, -4), armL=(-72, 4), elbowR=-18, elbowL=-18, head=(14, 0))
    t = A("clear") - .5; stand(t, (-3.4, 12.5, 0), -60); reset(t); k.pose(J, A("escapes"), .5, head=(-38, 0), armR=(-150, -18))
    t = A("That's") + .1; reset(t); t = A("comes"); k.pose(J, t, .3, head=(-6, 10)); k.pose(J, A("puddle"), .22, armR=(-150, -38), elbowR=-105, armL=(-150, 38), elbowL=-105, head=(14, 0), body=(10, 0))
    t = A("So", 2) + .15; stand(t, (-3.5, 7.5, 0), 20); reset(t); k.pose(J, A("wall"), .2, armR=(-165, -20), armL=(-165, 20), head=(-14, 0)); k.pose(J, A("shade"), .2, armR=(0, -10), armL=(0, 10), head=(0, 0))
    t = A("Now") + .2; stand(t, (-1.15, 9.7, 0), 20); k.pose(J, HARV, .2, armR=(-70, -12), armL=(-70, 12), elbowR=-30, elbowL=-30); k.pose(J, A("Only") + .3, .25, armL=(0, 12), elbowL=0, armR=(-140, -10), elbowR=-95, head=(10, 0), body=(10, 0)); k.pose(J, A("coming"), .3, body=(24, 0), head=(20, 0), armR=(0, -20), elbowR=0)
    t = CUTS[0][0]; stand(t, (DX + 6.2, 1.2, 0), -38); reset(t);
    for q in range(4): k.pose(J, A("throw") - .1 + q * .28, .12, armR=(-150 if q % 2 == 0 else -40, -10), armL=(-150 if q % 2 == 0 else -40, 10), body=(-6 if q % 2 == 0 else 14, 0))
    t = LUMP + .02; stand(A("But", 3) + .2, (DX + 6.2, 1.2, 0), -38); stand(t, (DX - .3, 2.2, -PIT_D + 1.65 + 1.36), 12); reset(t)
    for q in range(3): u = LUMP + .12 + q * .2; k.pose(J, u, .1, armR=(-165, 4), armL=(-165, -4), body=(-8, 0)); k.pose(J, u + .1, .08, armR=(-50, 4), armL=(-50, -4), body=(22, 0)); k.sound("metal", u + .18, -3)
    pick_ = k.group([k.cyl(.022, .95, (0, -.0, -.42), wood, 0, 12), k.tube([(-.34, 0, -.8), (-.12, 0, -.88), (.12, 0, -.88), (.34, 0, -.8)], .03, steel)], (.05, 0, -.28), "pickaxe"); pick_.parent = J["elbowR"]; pick_.rotation_euler = (-.5, 0, 1.57); vis([pick_], [(LUMP + .02, A("put") - .02)])
    t = A("put"); stand(t, (DX + 6.0, 1.4, 0), -35); reset(t); k.pose(J, A("sun", 2), .3, armR=(-150, -10), elbowR=-70, head=(-20, 0))
    t = HERE; stand(t, (-6.5, -13, 0), 60); reset(t); k.pose(J, A("dome"), .2, armR=(-165, -22), armL=(-165, 22), head=(-16, 0))
    t = CUTS[1][0]; stand(t, (-4.6, .7, 0), 25); reset(t); k.pose(J, A("two") - .1, .2, armL=(-85, 30), head=(0, 25))
    t = CUTS[1][1]; stand(t, (TX + .95, TY + .75, 0), -40); reset(t); k.pose(J, t + .05, .1, armR=(-62, 6), armL=(-62, -6), elbowR=-25, elbowL=-25, head=(24, 0), body=(12, 0))
    for q in range(6): k.pose(J, t + .25 + q * .28, .26, body=(12 + 4 * (q % 2), 8 if q % 2 else -8))
    stick = k.cyl(.03, 1.3, (0, -.02, -.75), wood, .005, 14); stick.parent = J["elbowR"]; stick.rotation_euler[0] = .55; vis([stick], MS)
    t = CUTS[2][0]; k.key(root, "location", t, (DX + 1.6, 1.8, FT(1)), "SINE"); k.key(root, "rotation_euler", t, (0, 0, .2), "CONSTANT"); reset(t); k.key(root, "location", m1, (DX + 1.6, 1.8, FT(.97)), "SINE"); k.key(root, "location", m2_, (DX + 1.6, 1.8, FT(.86)), "CONSTANT"); k.pose(J, m1, .3, head=(24, 0), body=(8, 0)); k.pose(J, A("faster"), .2, armR=(-150, -36), elbowR=-100, armL=(-150, 36), elbowL=-100); k.pose(J, A("bottom"), .25, armR=(-165, -20), armL=(-165, 20), elbowR=0, elbowL=0, head=(-8, 0), body=(0, 0))
    FL = FT(.86); HX, HY = DX + 1.15, .8; t = IN0; stand(t, (HX, HY, FL), 0); reset(t); k.pose(J, A("inside"), .3, head=(0, 28)); k.pose(J, A("it's"), .3, head=(0, -28)); k.pose(J, A("black"), .15, head=(0, 0)); k.pose(J, A("top"), .3, head=(-34, 0)); k.pose(J, A("daylight"), .25, armR=(-160, -24), armL=(-160, 24), head=(-14, 0))
    glow = k.mat("eyeglow", "#FFFFFF", .5, 0, 0, 0, 1.4); E0, E1 = A("pitch") + .15, HO
    for s in (-1, 1):
        e = k.ball(1, (s * .062, -.165, .225), glow, (.034, .012, .042)); p = k.ball(1, (s * .062, -.178, .225), k.mat("eye", "#120F0E", .08), (.014, .006, .018))
        for q in (e, p): q.parent = J["head"]; vis([q], [(E0, A("black") + .35), (A("black") + .47, A("So", 6) + .35), (A("So", 6) + .47, E1)])
    t = IN1; stand(t, (-3.4, -13.5, 0), 25); reset(t); k.pose(J, A("Congrats") + .2, .3, armR=(-165, -22), head=(0, 0));
    for q in range(6): k.pose(J, A("Congrats") + .6 + q * .3, .28, armR=(-165, -38 if q % 2 else -8))
    t = A("And", 6) + .2; stand(t, (FX - 2.25, FY + .2, 0), 12); reset(t); k.pose(J, A("Iran") - .1, .22, head=(-14, -42), armR=(-20, 88)); k.pose(J, A("still"), .2, armR=(-20, 74), head=(-10, -36), body=(4, 0)); k.pose(J, A("word") - .1, .2, armR=(0, -10), head=(-26, 22), body=(0, 0)); k.pose(J, A("fridge") - .25, .15, armR=(-20, -40), armL=(-20, 40), body=(-10, 0), head=(-18, 20)); k.pose(J, A("fridge") + .35, .25, armL=(-95, 34), armR=(0, -10), body=(0, 0), head=(0, 25))

    # ------------------------------------------------------------ light inside the closed dome
    def area(loc, size, e, col, keys):
        d = bpy.data.lights.new("fill", "AREA"); d.size, d.color = size, col; o = bpy.data.objects.new("fill", d); k.s.collection.objects.link(o); o.location = loc
        for t, v in keys: k.key(d, "energy", t, v * e, "SINE")
        return o
    a = area((DX, -1.0, 6.5), 4, 1, (1, .9, .76), ((0, 0), (IN0 - .02, 0), (IN0, 620), (A("it's") - .1, 560), (A("pitch") + .3, 9), (A("black") + .35, 9), (A("So", 6) + .2, 22), (HO - .02, 26), (HO + .35, 420), (IN1 - .02, 420), (IN1, 0)))
    rimf = area((DX - 3.2, 2.6, 2.6), 1.5, 1, (.45, .6, 1), ((0, 0), (IN0 - .02, 0), (IN0, 60), (A("pitch") + .25, 85), (A("So", 6) + .2, 130), (HO, 130), (IN1 - .02, 60), (IN1, 0))); rimf.rotation_euler = (math.radians(40), 0, math.radians(-130))
    look(IN0 - .06, "day", "CONSTANT"); look(IN0, "noon", "CONSTANT"); el = 84.5
    k.key(sun, "rotation_euler", IN0, (math.radians(90 - el), 0, math.radians(-55)), "CONSTANT"); k.key(sun.data, "energy", IN0, 9.0, "CONSTANT")
    look(IN1, "day")
    bh = beam("beamhole", .42, .62, DH - FL, el, -55, (HX, HY, FL), .17); vis([bh], [(HO, IN1)]); k.sound("thud", A("black"))
    mote = k.mat("mote", "#FFE9C0", .6, 0, 0, 0, 2.2); rm_ = random.Random(8)
    for q in range(46):  # dust drifting in the light
        a_, d_, h_ = rm_.uniform(0, 6.28), .5 * math.sqrt(rm_.random()), rm_.uniform(.15, 4.2); x, y = HX + d_ * math.cos(a_), HY + d_ * math.sin(a_); o = k.ball(rm_.uniform(.005, .011), (x, y, FL + h_), mote); vis([o], [(HO + .15, IN1)]); k.key(o, "location", HO, (x, y, FL + h_), "LINEAR"); k.key(o, "location", IN1, (x + rm_.uniform(-.15, .15), y + rm_.uniform(-.1, .1), FL + h_ - rm_.uniform(.1, .35)))

    # ------------------------------------------------------------ camera
    W0, WW = .14, "whip"
    k.shots([
        (0, (-2.35, -10.6, 1.25), (-1.72, -6, .78), 40),
        (A("But") - .1, (-3.0, -8.7, 1.75), (-1.62, -5.9, .72), 40, WW),
        (A("So") - .06, (-1.2, -4.6, 7.6), (-6.2, 9.2, -.2), 34, "cut"),
        (A("On") - .1, (-1.7, -.2, 2.3), (-6.6, 10.5, .5), 32, WW),
        (A("space", end=True), (-1.7, -.8, 2.0), (-7.4, 13.5, 12.5), 26, "glide"),
        (A("That's") + .02, (-3.6, 2.6, 1.9), (-6.9, 10.2, .55), 33, WW),
        (A("when") - .05, (-4.1, 3.6, 1.35), (-5.75, 8.4, .85), 38, WW),
        (A("But", 2) - .1, (-1.2, -2.6, 4.6), (-6.0, 9.5, .3), 34, WW),
        (A("So", 2) - .1, (10.5, -18, 9.5), (-6.3, 8, 3.6), 34, WW),
        (A("pool", 2) - .25, (-1.5, 2.5, 19), (-6.6, 10.6, 0), 32, WW),
        (A("Now") - .1, (2.2, .6, 4.6), (-4.2, 9.4, .4), 33, WW),
        (A("Only") - .12, (-.3, 2.6, 2.2), (-2.0, 8.4, .75), 38, WW),
        (CUTS[0][0], (DX + .3, -22, 2.2), (DX, 0, -1.4), 35, "cut"),
        (A("But", 3) - .1, (DX - .8, -12.5, -.4), (DX, 1.5, -2.9), 35, WW),
        (A("So", 4) - .1, (DX + 2.4, -12.5, .6), (DX, 1, -3.1), 36, WW),
        (A("Now", 2) - .1, (DX - 5, -12, 9.5), (DX, 1.4, -1.6), 34, WW),
        (HERE, (-3.6, -34, 6.0), (2.0, 0, 4.2), 36, "cut"),
        (CUTS[1][0], (-3.6, -13.5, 2.5), (-2.55, 0, 1.3), 38, "cut"),
        (CUTS[1][1], (TX - .5, -12.3, 1.75), (TX + .25, TY, .72), 42, "cut"),
        (CUTS[2][0], (DX - .6, -15, -.6), (DX, 1, -2.7), 36, "cut"),
        (A("So", 5) - .1, (DX + 1.4, -13.5, -3.6), (DX + .5, 0, -5.3), 36, WW),
        (IN0, (DX - .5, -3.6, FL + 1.35), (HX - .1, HY, FL + 1.15), 26, "cut"),
        (A("So", 6) + .1, (DX - .35, -2.7, FL + 1.35), (HX - .05, HY, FL + 1.2), 27, "glide"),
        (HO - .1, (DX - .3, -3.5, FL + 1.3), (DX + .2, .2, 8.5), 22, "glide"),
        (A("for", 1) - .12, (DX - .6, -3.7, FL + 1.8), (HX, HY, FL + 1.35), 24, WW),
        (IN1, (22, -42, 17), (0, 1, 3.6), 38, "cut"),
        (A("yakhchal") - .1, (11, -35, 9), (.9, 1, 4.1), 40, "glide"),
        (A("And", 6) - .1, (FX - 2.6, -16.4, 1.7), (FX - 2.35, FY, 1.75), 34, WW),
        (A("word") - .2, (FX - .5, -20.5, 2.4), (FX - 1.0, FY, 1.75), 36, WW)])
