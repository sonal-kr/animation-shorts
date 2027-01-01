"""Niagara Falls shut off in 1969. Crest of the American Falls at z = 0, y about 0; gorge in front (-y), river behind (+y), river below at z = POOL.
x: New York shore < -46 < American Falls < 46 < Goat Island < 86 < Horseshoe Falls < 146. A slice of cliff ("plug", x -26 to -8) sinks away to show the section at x = -8."""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
POOL, PAD, DOLO, SHALE = -24.0, -22.55, -10.6, -19.5     # river below, work bench, under side of the hard rock, under side of the shale
XA, XB, DEEP = -26.0, -8.0, 24.0                         # the slice that opens, and how deep it goes
DY = 42.0                                                # the dam
LITE = bool(os.environ.get("LITE"))

def build(k):
    x = Extras(k); A = k.at; R = random.Random(12); V = Vector; tr = x.track; vis = x.vis; S = k.s.collection.objects; END = x.END; bake, boxes, beams, flash = x.bake, x.boxes, x.beams, x.flash
    k.grade = ("AgX - Medium High Contrast", .34)
    def smooth(a, b, v): u = max(0, min(1, (v - a) / (b - a))); return u * u * (3 - 2 * u)
    def hs(a, b=0, c=0): return (math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453) % 1
    def N(a, b=0, c=0): return noise.noise(V((a, b, c)))
    OPEN = ((A("under") - .05, 28.35), (A("cracks") + .25, 47.95), (A("twist") + .1, 66.1))      # when the slice is gone
    # ================================================================ materials
    def sockets(nt, name, metres, vec):
        """Colour, roughness and height of a Poly Haven texture."""
        n, l = nt.nodes, nt.links; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / metres,) * 3; l.new(vec, mp.inputs[0]); out = []
        for part, data in (("diff", False), ("rough", True), ("disp", True)):
            p = next((k.ph / "textures" / name).glob(part + ".*"), None)
            if not p: out.append(None); continue
            t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(p), check_existing=True); t.projection, t.projection_blend = "BOX", .25
            if data: t.image.colorspace_settings.name = "Non-Color"
            l.new(mp.outputs[0], t.inputs[0]); out.append(t.outputs[0])
        return out
    def mth(nt, op, a, b=None, c=None, clamp=False):
        q = nt.nodes.new("ShaderNodeMath"); q.operation, q.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    def mix(nt, f, a, b, mode="MIX"):
        q = nt.nodes.new("ShaderNodeMix"); q.data_type, q.blend_type = "RGBA", mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif isinstance(v, tuple): q.inputs[i].default_value = (*v[:3], 1)
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[2]
    def rng(nt, v, a, b, c=0.0, d=1.0):
        q = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(v, q.inputs[0])
        for i, w in zip((1, 2, 3, 4), (a, b, c, d)): q.inputs[i].default_value = w
        return q.outputs[0]
    def nz(nt, vec, scale, detail=5, stretch=None, flow=None):
        if stretch or flow:
            mp = nt.nodes.new("ShaderNodeMapping"); s = stretch or (1, 1, 1); mp.inputs["Scale"].default_value = s; nt.links.new(vec, mp.inputs[0]); vec = mp.outputs[0]
            if flow:
                L = mp.inputs["Location"]; L.default_value = (0, 0, 0); L.keyframe_insert("default_value", frame=1); L.default_value = tuple(-f * 80 * q for f, q in zip(flow, s)); L.keyframe_insert("default_value", frame=1 + 80 * k.fps)
                for c in nt.animation_data.action.fcurves:
                    for p in c.keyframe_points: p.interpolation = "LINEAR"
        q = nt.nodes.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, detail; nt.links.new(vec, q.inputs["Vector"]); return q.outputs["Fac"]
    def new(name):
        m = k.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes["Principled BSDF"]
    def bump(nt, b, h, strength, dist):
        q = nt.nodes.new("ShaderNodeBump"); q.inputs["Strength"].default_value, q.inputs["Distance"].default_value = strength, dist; nt.links.new(h, q.inputs["Height"]); nt.links.new(q.outputs[0], b.inputs["Normal"]); return q
    def grey(nt, c, v=.45): q = nt.nodes.new("ShaderNodeHueSaturation"); q.inputs["Saturation"].default_value = v; nt.links.new(c, q.inputs["Color"]); return q.outputs[0]
    def solid(name, texname, metres, tint=(1, 1, 1), lo=.72, hi=1.2, dist=.05, spec=.3, rough=None):
        """Texture that sticks to the object; every object gets its own piece of it and its own brightness."""
        m, nt, b = new(name); co = nt.nodes.new("ShaderNodeTexCoord"); inf = nt.nodes.new("ShaderNodeObjectInfo"); ad = nt.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"
        sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[0].default_value = (17.3, 9.1, 13.7); nt.links.new(inf.outputs["Random"], sc.inputs["Scale"]); nt.links.new(co.outputs["Object"], ad.inputs[0]); nt.links.new(sc.outputs[0], ad.inputs[1])
        c, r, h = sockets(nt, texname, metres, ad.outputs[0]); c = grey(nt, c); c = mix(nt, 1.0, c, tint, "MULTIPLY"); hs = nt.nodes.new("ShaderNodeHueSaturation"); nt.links.new(c, hs.inputs["Color"]); nt.links.new(rng(nt, inf.outputs["Random"], 0, 1, lo, hi), hs.inputs["Value"])
        nt.links.new(hs.outputs[0], b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = spec
        if rough is not None: b.inputs["Roughness"].default_value = rough
        elif r: nt.links.new(r, b.inputs["Roughness"])
        if h: bump(nt, b, h, 1, dist)
        return m
    # ---------------- wet and dry rock: WET 1 = dark and shiny
    wv = []
    def wetness(m):
        nt = m.node_tree; n, l = nt.nodes, nt.links; b = n["Principled BSDF"]; v = n.new("ShaderNodeValue"); wv.append(v.outputs[0]); v.outputs[0].default_value = 1; c = b.inputs["Base Color"]; src = c.links[0].from_socket
        geo = n.new("ShaderNodeNewGeometry"); pt = rng(nt, nz(nt, geo.outputs["Position"], .5, 4), .25, .55); f = mth(nt, "MULTIPLY", v.outputs[0], pt); l.new(mix(nt, f, src, mix(nt, 1.0, src, (.36, .40, .38), "MULTIPLY")), c)
        r = b.inputs["Roughness"]; l.new(mth(nt, "SUBTRACT", .86, mth(nt, "MULTIPLY", f, .58)), r); return m
    def rockmat(name, texname, metres, tint, patch=(.7, 1.25), dist=.5, strata=None):
        """World-projected rock with big soft patches; strata = (scale along z, dark, light) adds thin layers."""
        m, nt, b = new(name); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; c, r, h = sockets(nt, texname, metres, P); c = grey(nt, c); c = mix(nt, 1.0, c, tint, "MULTIPLY")
        if strata:
            s1 = nz(nt, P, 1.0, 5, (.10, .10, strata[0])); c = mix(nt, .55, c, mix(nt, rng(nt, s1, .36, .62), strata[1], strata[2])); h = mth(nt, "ADD", mth(nt, "MULTIPLY", h, .4), mth(nt, "MULTIPLY", s1, 1.2))
        hv = nt.nodes.new("ShaderNodeHueSaturation"); nt.links.new(c, hv.inputs["Color"]); nt.links.new(rng(nt, nz(nt, P, .16, 5), .33, .66, *patch), hv.inputs["Value"]); nt.links.new(hv.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .88; b.inputs["Specular IOR Level"].default_value = .3; bump(nt, b, h, 1, dist); return m
    dolo = wetness(rockmat("dolo", "cliff_side", 11, (1.02, 1.06, 1.06), (.72, 1.3), .55)); shale = rockmat("shale", "worn_rock_natural_01", 5, (.42, .36, .33), (.75, 1.2), .30, (2.6, (.040, .034, .032), (.150, .122, .105)))
    dolos = rockmat("dolosec", "cliff_side", 7, (.88, .93, .90), (.7, 1.25), .4); bedm = wetness(rockmat("bed", "worn_rock_natural_01", 9, (.36, .36, .33), (.5, 1.45), .6)); rubble = wetness(rockmat("rubble", "gravel_ground_01", 4.5, (.58, .55, .52), (.6, 1.25), .45))
    pale = rockmat("shalepale", "worn_rock_natural_01", 5, (1.0, .88, .76), (.8, 1.2), .30, (2.6, (.20, .165, .135), (.40, .34, .28)))
    def swapin(m, other, keys):
        """Blend a whole material into another one over time."""
        nt = m.node_tree; out = nt.nodes["Material Output"]; src = out.inputs[0].links[0].from_socket; g = nt.nodes.new("ShaderNodeMixShader"); b2 = nt.nodes.new("ShaderNodeBsdfPrincipled"); geo = nt.nodes.new("ShaderNodeNewGeometry"); c, r, h = sockets(nt, "worn_rock_natural_01", 5, geo.outputs["Position"])
        s1 = nz(nt, geo.outputs["Position"], 1.0, 5, (.10, .10, 2.6)); nt.links.new(mix(nt, .5, mix(nt, 1.0, c, (1.0, .88, .76), "MULTIPLY"), mix(nt, rng(nt, s1, .36, .62), (.20, .165, .135), (.42, .36, .30))), b2.inputs["Base Color"]); b2.inputs["Roughness"].default_value = .95; bump(nt, b2, s1, 1, .25)
        nt.links.new(src, g.inputs[1]); nt.links.new(b2.outputs[0], g.inputs[2]); nt.links.new(g.outputs[0], out.inputs[0]); [k.key(g.inputs[0], "default_value", t, v, "SINE") for t, v in keys]
    TD = A("dry"); swapin(shale, pale, ((0, 0), (TD - .05, 0), (A("out", 1), .85), (A("sprinklers") + .2, .85), (A("sprinklers") + 1.6, 0), (END, 0)))
    boulder = wetness(solid("boulder", "cliff_side", 4.5, (.95, 1.0, 1.0), .62, 1.25, .30)); blockm = wetness(solid("blockm", "cliff_side", 7, (1.05, 1.09, 1.09), .75, 1.2, .35)); damrock = solid("damrock", "worn_rock_natural_01", 2.6, (.66, .62, .58), .5, 1.25, .12)
    gravel = k.tex("gravel_ground_01", 3.0, tint=(.80, .73, .65), bump=1.2, spec=.2, sat=.7); gravel = x.patchy(gravel, .3, .75, 1.15)
    for v in wv: [k.key(v, "default_value", t, q, "SINE") for t, q in ((0, 1), (19.0, 1), (21.0, .12), (29.9, .05), (31.4, .55), (50.0, .5), (53.0, .15), (72.6, .1), (74.2, 1), (END, 1))]
    # land: grass with paths of dirt
    land_, nt, b = new("land"); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; gc, gr, gh = sockets(nt, "leafy_grass", 3.4, P); nt.links.new(mix(nt, 1.0, gc, mix(nt, rng(nt, nz(nt, P, .07, 5), .35, .65), (.36, .72, .20), (.80, 1.12, .34)), "MULTIPLY"), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .2; bump(nt, b, gh, 1, .12)
    glass, steel, chrome = k.mat("glass", "#2C424D", .06, .1, 0, .8), k.mat("steel", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .12, 1); lamp, amber, tail = k.mat("lampm", "#FFF6DC", .2, 0, 0, .6, .4), k.mat("amberm", "#F59A14", .3, 0, 0, .5), k.mat("tailm", "#B3161B", .25, 0, 0, .6)
    dark, black, white = k.mat("darkm", "#2A2C2F", .5), k.mat("blackm", "#161617", .7), k.mat("whitem", "#F1F0EA", .5); red, blue, yel = k.mat("redm", "#C8201A", .25, 0, 0, .8), k.mat("bluem", "#2460A8", .3, 0, 0, .7), k.mat("yelm", "#F2B010", .35, 0, 0, .5); binm = k.mat("binm", "#E8E3D4", .4, 0, 0, .4); rope = k.mat("rope", "#C9A66B", .85); lightw, lightr, tire, hub = lamp, tail, black, chrome
    crackm = k.mat("crackm", "#0B0908", .95); pink = k.mat("dye", "#FF1E8C", .25, 0, 0, .6, .55); grout = k.mat("grout", "#B9B7B0", .8, 0, 0, 0, 0, .4, 12); wood = k.tex("wood_planks", 1.6, tint=(1.5, 1.22, .95)); conc = k.tex("brushed_concrete", 3.0, tint=(1.7, 1.66, 1.56), bump=.8, spec=.2, sat=.5); asph = k.tex("asphalt_02", 3.0, tint=(1.2, 1.2, 1.2))

    # ---------------- water: river sheets and falling curtains
    def river(name, vel, deep=(.020, .085, .085), light=(.085, .235, .215), foam=.60, scale=1.0):
        m, nt, b = new(name); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; fl = (vel[0], vel[1], .2); st = (1, .34, 1) if abs(vel[1]) >= abs(vel[0]) else (.34, 1, 1)
        n1 = nz(nt, P, .55 * scale, 6, st, fl); n2 = nz(nt, P, 2.6 * scale, 6, st, tuple(q * 1.15 for q in fl)); n3 = nz(nt, P, 1.05 * scale, 7, st, tuple(q * 1.06 for q in fl)); fv = nt.nodes.new("ShaderNodeValue"); fv.outputs[0].default_value = foam
        base = mix(nt, rng(nt, n1, .32, .68), deep, light); q = mth(nt, "ADD", mth(nt, "MULTIPLY", n3, .62), mth(nt, "MULTIPLY", n2, .38)); fm = rng(nt, mth(nt, "SUBTRACT", q, fv.outputs[0]), -.03, .07); nt.links.new(mix(nt, fm, base, (.84, .91, .92)), b.inputs["Base Color"]); nt.links.new(rng(nt, fm, 0, 1, .06, .6), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .55
        bump(nt, b, mth(nt, "ADD", n1, mth(nt, "MULTIPLY", n2, .45)), .6, .4); return m, fv.outputs[0]
    def curtain_mat(name, seed, speed=13.0):
        """Falling water: streaks that race down. Values: flow 0..1.2, lo and hi = only visible between these heights."""
        m, nt, b = new(name); n, l = nt.nodes, nt.links; geo = n.new("ShaderNodeNewGeometry"); ad = n.new("ShaderNodeVectorMath"); ad.operation = "ADD"; ad.inputs[1].default_value = (seed * 13.7, seed * 5.1, 0); l.new(geo.outputs["Position"], ad.inputs[0]); P = ad.outputs[0]
        a = nz(nt, P, 1.0, 4, (.55, .55, .055), (0, 0, -speed)); c = nz(nt, P, 1.0, 7, (2.6, 2.6, .20), (0, 0, -speed * 1.15)); d = mth(nt, "ADD", mth(nt, "MULTIPLY", a, .55), mth(nt, "MULTIPLY", c, .45)); val = []
        for v0 in (1.0, -40.0, 40.0): v = n.new("ShaderNodeValue"); v.outputs[0].default_value = v0; val.append(v.outputs[0])
        sp = n.new("ShaderNodeSeparateXYZ"); l.new(geo.outputs["Position"], sp.inputs[0]); zz = mth(nt, "ADD", sp.outputs["Z"], mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", a, .5), 9.0)); need = mth(nt, "SUBTRACT", .70, mth(nt, "MULTIPLY", val[0], .37)); al = rng(nt, mth(nt, "SUBTRACT", d, need), -.035, .075)
        al = mth(nt, "MULTIPLY", al, rng(nt, mth(nt, "SUBTRACT", zz, val[1]), 0, 2.0)); al = mth(nt, "MULTIPLY", al, rng(nt, mth(nt, "SUBTRACT", val[2], zz), 0, 2.0)); al = mth(nt, "MULTIPLY", al, .96)
        col = mix(nt, rng(nt, mth(nt, "ADD", mth(nt, "MULTIPLY", c, .7), mth(nt, "MULTIPLY", a, .3)), .40, .60), (.045, .215, .225), (.80, .90, .92)); col = mix(nt, rng(nt, sp.outputs["Z"], -3.2, -.3), col, mix(nt, .72, col, (.035, .24, .20)))
        l.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .42; b.inputs["Specular IOR Level"].default_value = .4; l.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .04; l.new(al, b.inputs["Alpha"]); bump(nt, b, d, .8, .5); return m, val

    # ================================================================ the land
    def lip(a):
        v = 1.9 * N(a * .05, 3, 1) + .7 * N(a * .21, 9, 1)
        if 86 < a < 146: v += 32 * math.sin(math.pi * (a - 86) / 60) ** .55
        if a > 146: v -= (a - 146) * .9
        if a < -46: v -= (-46 - a) * .22
        return v
    def H(a, v):
        n = N(a * .05, v * .05, 7); bed = -1.15 + .42 * N(a * .22, v * .22, 2) + .30 * N(a * .8, v * .8, 4) - (.9 * smooth(46, 54, v) if a < 90 else .9); e = 1.6 * N(a * .15, v * .15, 5)
        left = smooth(-44.5, -48.5, a + e); isl = smooth(-1.0, 3.5, min(a - 46, 86 - a, 66 - v) + e) if 40 < a < 92 else 0; right = smooth(145, 150, a); far = smooth(250, 275, v); g = max(left, isl, right, far)
        return bed * (1 - g) + g * (1.7 + .9 * n + (3.2 * smooth(0, 30, min(a - 46, 86 - a, 66 - v) * 1.6) if isl else 0) + 6 * far * (1 + n))
    def off(a, z):
        """Cliff face: joints and blocks in the hard rock, thin set-back layers below."""
        if z > DOLO: j = math.floor(z / 2.1); i = math.floor(a / 2.7 + .5 * hs(j, 3)); return .95 * hs(i, j, 1) - .45 + .25 * N(a * .9, z * .9, 1)
        if z > SHALE: return 1.75 + .55 * hs(math.floor(z / .55), 7) + .7 * N(a * .28, z * .3, 9)
        return .1 + 1.0 * hs(math.floor(z / 1.7), math.floor(a / 4), 5) + .6 * N(a * .3, z * .3, 2)
    def tal(a): return -14.2 + 2.8 * N(a * .085, 5, 5) - 5.0 * smooth(44, 54, abs(a))
    def pad(a, d): return smooth(-35, -30, a) * smooth(31, 27, a) * smooth(33.5, 30.0, d)
    def Zm(a, d):
        s = min(1, d / 16.5); t = tal(a); z = t + (-22.7 - t) * s ** .85 + .45 * N(a * .4, d * .4, 3) * (1 - smooth(13, 17, d)); w = smooth(15, 20, d)
        return z * (1 - w) + w * (PAD * pad(a, d) + (1 - pad(a, d)) * (-22.7 - 4.6 * smooth(16, 30, d)))
    gx = sorted({-260 + i * 7 for i in range(30)} | {-50 + i * .75 for i in range(135)} | {51.5 + i * 2 for i in range(51)} | {158 + i * 9 for i in range(24)}); gv = sorted({0, .5, 1.2, 2} | {3 + i * 1.0 for i in range(48)} | {52 + i * 2.5 for i in range(14)} | {90 + i * 12 for i in range(30)})
    PLUG = []; zbot = -28.0; NZ = 74
    def patch(name, P_, W, mats, pick, inplug):
        """Grid of points, split into the world and the slice that can sink away."""
        rows = len(P_) // W
        for part in (0, 1):
            f, mi = [], []
            for j in range(rows - 1):
                for i in range(W - 1):
                    a = j * W + i; q = (a, a + 1, a + W + 1, a + W); c = sum((V(P_[w]) for w in q), V()) / 4
                    if inplug(i, j, c) == bool(part): f.append(q); mi.append(pick(c))
            if not f: continue
            o = k.add(name + "AB"[part], P_, f, None, False); [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set("material_index", mi); o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=RAD(38)); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(o.data); bm.free()
            if part: PLUG.append(o)
    inx = lambda i, j, c: XA < c.x < XB
    ground = [(a, lip(a) + v, H(a, v)) for v in gv for a in gx]; patch("top", ground, len(gx), [bedm, land_], lambda c: 1 if c.z > .55 else 0, lambda i, j, c: inx(i, j, c) and gv[j] < DEEP)
    cliff = []
    for j in range(NZ + 1):
        for a in gx: t = H(a, 0); z = t + (zbot - t) * j / NZ; cliff.append((a, lip(a) + (off(a, z) if j else 0), z))
    patch("cliff", cliff, len(gx), [dolo, shale], lambda c: 1 if SHALE < c.z < DOLO else 0, inx)
    md = [0, .6] + [1.5 + i * .95 for i in range(36)]; mx = [q for q in gx if -130 <= q <= 200]; mound = [(a, lip(a) + 1.6 - d, Zm(a, d)) for d in md for a in mx]; patch("mound", mound, len(mx), [rubble, gravel], lambda c: 1 if pad(c.x, -c.y) > .5 and c.y < -16.5 and abs(c.z - PAD) < .5 else 0, lambda i, j, c: inx(i, j, c) and md[j] < 17)
    # the cut faces
    vs = [v for v in gv if v <= DEEP]
    def wall(a, flip):
        P_ = []
        for j in range(NZ + 1):
            for v in vs: t = H(a, v); z = t + (zbot - t) * j / NZ; P_.append((a, lip(a) + v + (off(a, z) if j else 0) * max(0, 1 - v / 3), z))
        W = len(vs); f = [(j * W + i, j * W + i + 1, j * W + W + i + 1, j * W + W + i)[::-1 if flip else 1] for j in range(NZ) for i in range(W - 1)]; o = k.add("section", P_, f); [o.data.materials.append(m) for m in (dolos, shale)]; o.data.polygons.foreach_set("material_index", [1 if SHALE < sum(P_[q][2] for q in g) / 4 < DOLO else 0 for g in f]); return o
    SEC = [wall(XB, True), wall(XA, False)]; bx = [q for q in gx if XA <= q <= XB]; P_ = [(a, lip(a) + DEEP, H(a, DEEP) + (zbot - H(a, DEEP)) * j / 20) for j in range(21) for a in bx]; W = len(bx); o = k.add("section", P_, [(j * W + i, j * W + i + 1, j * W + W + i + 1, j * W + W + i) for j in range(20) for i in range(W - 1)]); [o.data.materials.append(m) for m in (dolos, shale)]; o.data.polygons.foreach_set("material_index", [1 if SHALE < (j + .5) / 20 * zbot < DOLO else 0 for j in range(20) for i in range(W - 1)]); SEC.append(o)
    for a, fl in ((XB, False), (XA, True)):
        ds = [-3.5, -1.5] + [d for d in md if d <= 17.5]; P_ = [(a + (.03 if a == XB else -.03), lip(a) + 1.6 - d, z) for d in ds for z in (Zm(a, max(0, d)) - (.6 if d < 0 else 0), zbot)]; f = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)[::-1 if fl else 1] for i in range(len(ds) - 1)]; SEC.append(k.add("section", P_, f, rubble))
    SEC.append(k.add("section", [(XA, -16, PAD - .5), (XB, -16, PAD - .5), (XB, DEEP + 3, PAD - .5), (XA, DEEP + 3, PAD - .5)], [(0, 1, 2, 3)], rubble)); vis(SEC, [(a - .1, b) for a, b in OPEN])
    plug = x.empty("plug"); x.par(PLUG, plug); CUTST = []
    def plugz(t):
        for a, b in OPEN:
            if a <= t < b: return -46 * min(1, ((t - a) / .55)) ** 1.6
        return 0
    bake(plug, "location", lambda t: (0, 0, plugz(t)), cuts=[b for _, b in OPEN])
    for a, _ in OPEN: k.sound("rock", a, 2); k.sound("dirt", a + .1, 2); [k.dust(a + .1 + .03 * i, (XA + 2 + i * 2.3, lip(-15) - 1.5, -3 - 2.2 * (i % 4)), 2.2, "#B9AC99", 6) for i in range(8)]

    # ---------------- boulders of the rock pile (talus): each one can fly off and come back
    shapes = []
    for i in range(11):
        o = k.rock(1, 300 + i, None); o.data.materials.append(boulder); me = o.data; sc = o.scale; me.transform(Matrix.Diagonal((sc.x, sc.y, sc.z, 1)))
        for v in me.vertices: v.co += noise.noise_vector(v.co * 1.7 + V((i * 5, 0, 0))) * .10
        me.set_sharp_from_angle(angle=RAD(32)); shapes.append(me); bpy.data.objects.remove(o)
    def stone(r, loc, mat=None, seed=None):
        q = R.randrange(11) if seed is None else seed % 11; o = bpy.data.objects.new("stone", shapes[q]); S.link(o); o.location = loc; o.scale = (r,) * 3; o.rotation_euler = (R.uniform(0, 6), R.uniform(0, 6), R.uniform(0, 6))
        if mat: o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mat
        return o
    TOFF, TBACK = A("haul", 3), A("called") - .45; PILE = []
    for i in range(980):
        a = R.uniform(-47, 47); d = 17.2 * R.random() ** .9; r = min(2.6, .5 * math.exp(R.gauss(.18, .58))); r *= 1 - .35 * smooth(12, 17, d)
        for e in (XA, XB):
            if abs(a - e) < r * .85: a = e + math.copysign(r * .85, a - e)
        o = stone(r, (a, lip(a) + 1.2 - d, Zm(a, d) + r * .18)); PILE.append((o, a, d, r))
        if XA < a < XB: o.parent = plug
        elif XB < a < 36:
            p = V(o.location); t0 = TOFF + .02 + .016 * abs(a - 2) + R.uniform(0, .12); u = V((R.uniform(-7, 7) + (a - 8) * .7, R.uniform(-12, -3), R.uniform(16, 26))); k.key(o, "location", t0, tuple(p), "QUAD", "EASE_IN"); k.key(o, "location", t0 + .75, tuple(p + u * 1.6), "CONSTANT"); k.key(o, "location", TBACK - .02, tuple(p + u), "QUAD", "EASE_OUT"); k.key(o, "location", TBACK + .36 + R.uniform(0, .1), tuple(p))
    k.sound("whoosh", TOFF, 3); k.sound("rock", TOFF + .1, 3); k.sound("whoosh", TBACK, 3); k.sound("rock", TBACK + .36, 4); k.sound("impact", TBACK + .4, 2)
    for i in range(95): d = 15.5 * R.random(); z0_, z1_ = Zm(XB, d) - .3, PAD - .2; CUTST.append(stone(R.uniform(.35, 1.25), (XB + .25, lip(XB) + 1.2 - d, z0_ + (z1_ - z0_) * R.random())))
    for i in range(60): a, b = R.uniform(XA + 1, XB - .5), R.uniform(-15, DEEP - 1); CUTST.append(stone(R.uniform(.2, .8), (a, b, PAD - .4)))
    vis(CUTST, [(a - .1, b) for a, b in OPEN])
    for i in range(150): a = R.choice((R.uniform(-125, -47), R.uniform(47, 86), R.uniform(86, 146))); d = R.uniform(2, 20); stone(R.uniform(.5, 2.6), (a, lip(a) + 1.2 - d, Zm(a, d)))
    for i in range(46): a = R.uniform(-44, 44); stone(R.uniform(.25, .8), (a, R.uniform(-36.5, -32.4), POOL - .15))
    for i in range(230): a = R.uniform(-44, 44); v = R.uniform(2, 36); e = stone(min(1.5, .22 * math.exp(R.gauss(.5, .6))), (a, lip(a) + v, H(a, v) + .02)); e.parent = plug if XA - .8 < a < XB + .8 and v < DEEP + .8 else None

    # ---------------- jointed blocks at the crest: the part that breaks
    def slabm(size, seed, mat=blockm, rough=.16):
        def make(bm):
            bmesh.ops.create_cube(bm, size=1); [setattr(v, "co", V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))) for v in bm.verts]; bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True); r = V((seed * 3.7, seed * 1.3, 2))
            for v in bm.verts: v.co += noise.noise_vector(v.co * .8 + r) * rough * 1.6 + noise.noise_vector(v.co * 2.6 + r) * rough * .7
        o = k._mesh("slab", make, mat, (0, 0, 0), 0, True); o.data.set_sharp_from_angle(angle=RAD(30)); return o
    TC = A("down", 2); BROW = []
    for i in range(12):
        for j in range(5):
            a = .6 + i * 2.06
            if i < 3 and j < 2: continue                 # place of the piece that hits the truck
            o = slabm((2.0, 2.7 + hs(i, j), 2.04), i * 7 + j); p = V((a + .12 * (hs(i, j, 4) - .5), lip(a) - .9 - .7 * hs(i, j, 2), -1.1 - j * 2.06)); o.location = p; o.rotation_euler = (.03 * (hs(i, j, 5) - .5), 0, .06 * (hs(i, j, 6) - .5)); BROW.append((o, p, i, j)); rt = tuple(o.rotation_euler)
            t0 = A("even") + .10 + .045 * abs(i - 5) + .07 * (4 - j); x.throw(o, t0, tuple(p), (R.uniform(-2, 2), R.uniform(-5.5, -2.5), R.uniform(-3, 0)), lambda q, w: Zm(max(-50, min(50, q)), max(0, lip(0) - w + 1)) + .8, (R.uniform(-3, -.5), R.uniform(-1, 1), R.uniform(-.6, .6)), 1.25, 15, .25)
            k.key(o, "location", TBACK - .02, tuple(o.location), "QUAD", "EASE_IN_OUT"); k.key(o, "location", TBACK + .30, tuple(p)); k.key(o, "rotation_euler", TBACK - .02, tuple(o.rotation_euler), "QUAD"); k.key(o, "rotation_euler", TBACK + .30, rt)
    # ================================================================ water
    TX, TW, TR = A("turn"), A("waterfall"), A("dam")                       # first try, its end, water comes back
    flow = tr((0, 1.0), (TX + .05, 1.0), (TW - .05, .16), (TW + .28, .05), (TW + .42, .05), (TW + .62, 1.25), (9.4, 1.0), (12.6, 1.0), (16.6, .72), (17.6, .50), (18.7, .22), (19.4, .0), (TR + 1.05, 0), (TR + 1.35, 1.1), (END, 1.05))
    level = tr((0, 0), (12.2, 0), (14.5, -.55), (17.5, -.95), (20.0, -1.12), (TR + .55, -1.12), (TR + 1.2, .05), (END, 0))
    up = tr((0, 0), (12.5, 0), (16, .30), (66, .40), (68.5, 1.35), (TR, 1.35), (TR + 1.5, .1), (END, 0))
    wm, wf = river("riverm", (0, -6.5, 0), foam=.62, scale=1.6); um, uf = river("upm", (2.2, -3.0, 0), foam=.66, scale=.7); pm, pf = river("poolm", (-2.4, -.6, 0), (.018, .095, .080), (.065, .240, .195), .60, .55)
    for t, v in ((0, .595), (17, .60), (20, .80), (TR, .80), (TR + .3, .46), (TR + 2.2, .57), (END, .595)): k.key(wf, "default_value", t, v)
    wtex = bpy.data.textures.new("waves", "CLOUDS"); wtex.noise_scale, wtex.noise_depth = 2.4, 2; drift = x.empty("drift"); k.key(drift, "location", 0, (0, 0, 0), "LINEAR"); k.key(drift, "location", END + 1, (.4 * END, -6.0 * (END + 1), .5 * END), "LINEAR")
    def waves(o, st, e=drift, d="Z"): m = o.modifiers.new("waves", "DISPLACE"); m.texture, m.texture_coords, m.texture_coords_object, m.direction, m.mid_level, m.strength = wtex, "OBJECT", e, d, .5, st; o.visible_shadow = False; return m
    cxs = [-50 + i * .9 for i in range(112)]; cvs = [-.45, -.1, .4] + [1.2 + i * 1.0 for i in range(41)]
    chan = k.add("channel", [(a, lip(a) + v, -.22 - .25 * smooth(1.2, -.4, v)) for v in cvs for a in cxs], [(j * 112 + i, j * 112 + i + 1, j * 112 + 113 + i, j * 112 + 112 + i) for j in range(len(cvs) - 1) for i in range(111) if not (XA < -50 + (i + .5) * .9 < XB and cvs[j] < DEEP)], wm, True); pxs = [XA + i * .9 for i in range(21)]; chp = k.add("channelplug", [(a, lip(a) + v, -.22 - .25 * smooth(1.2, -.4, v)) for v in cvs if v <= DEEP + 1 for a in pxs], [(j * 21 + i, j * 21 + i + 1, j * 21 + 22 + i, j * 21 + 21 + i) for j in range(len([v for v in cvs if v <= DEEP + 1]) - 1) for i in range(20)], wm, True); chp.parent = plug; chp.visible_shadow = False; bake(chp, "location", lambda t: (0, 0, level(t))); cwv = waves(chan, .5); [k.key(cwv, "strength", t, v) for t, v in ((0, .5), (17, .4), (20, .04), (TR + .4, .04), (TR + 1.0, .9), (TR + 2.5, .5), (END, .5))]; bake(chan, "location", lambda t: (0, 0, level(t)))
    uxs = [-260 + i * 5 for i in range(118)]; uvs = [41.2 + i * 3 for i in range(16)] + [92 + i * 10 for i in range(20)]
    ups = k.add("upriver", [(a, v, -.2) for v in uvs for a in uxs], [(j * 118 + i, j * 118 + i + 1, j * 118 + 119 + i, j * 118 + 118 + i) for j in range(len(uvs) - 1) for i in range(117)], um, True); waves(ups, .45); bake(ups, "location", lambda t: (0, 0, up(t)))
    hx = [85 + i * 1.5 for i in range(42)]; hv = [-.4, 0, 1, 2.5, 5, 9, 14, 20, 27, 35, 46]; hc = k.add("hschannel", [(a, lip(a) + v if v < 40 else max(lip(a) + 10, 44), -.2) for v in hv for a in hx], [(j * 42 + i, j * 42 + i + 1, j * 42 + 43 + i, j * 42 + 42 + i) for j in range(len(hv) - 1) for i in range(41)], wm, True); waves(hc, .5)
    px_ = [-270 + i * 6 for i in range(100)]; py = [34 - i * 5 for i in range(50)]; pool = k.add("pool", [(a, b, POOL) for b in py for a in px_], [(j * 100 + i + 1, j * 100 + i, j * 100 + 100 + i, j * 100 + 101 + i) for j in range(49) for i in range(99)], pm, True); waves(pool, .5)
    falldrift = x.empty("falldrift"); falldrift.scale = (1, 1, 3.4); k.key(falldrift, "location", 0, (0, 0, 0), "LINEAR"); k.key(falldrift, "location", END + 1, (0, 0, -12.0 * (END + 1)), "LINEAR")
    def curtain(name, xs, mat, out=0.0, zb=None, rows=36, seed=0):
        P_, w = [], len(xs)
        for j in range(rows + 1):
            s = j / rows
            for a in xs: top = -.28; bot = zb(a); z = top + (bot - top) * s; push = 2.1 * smooth(-1.5, 1.0, a) * smooth(26.5, 24, a) if abs(a) < 46 else 0; P_.append((a, lip(a) - .30 - out * smooth(0, .12, s) - (1.25 + push) * math.sqrt(max(0, s)) ** (.5 if push else 1) - .45 * N(a * .35, s * 1.3, seed) * smooth(0, .2, s), z))
        o = k.add(name, P_, [(j * w + i, j * w + i + 1, j * w + w + i + 1, j * w + w + i) for j in range(rows) for i in range(w - 1)], mat, True); waves(o, .75, falldrift, "Y"); return o
    fa, va = curtain_mat("fallA", 1); fb, vb = curtain_mat("fallB", 2, 15); ca = [-46.5 + i * .8 for i in range(117)]; CA = [curtain("curtain", ca, fa, 0, lambda a: tal(a) - 1.6), curtain("curtain2", ca, fb, .8, lambda a: tal(a) - 2.6, seed=4)]
    for o in CA: vis([o], [(0, 20.0), (TR + .95, 1e9)])
    bake(va[0], "default_value", lambda t: flow(t)); bake(vb[0], "default_value", lambda t: flow(t) - .30)
    lo = tr((0, -40), (TR + .9, -40), (TR + .95, -1), (TR + 1.75, -19), (TR + 2.0, -40), (END, -40), ease=False); hi = tr((0, 40), (17.2, 40), (19.4, 40), (END, 40)); [bake(v[1], "default_value", lo) for v in (va, vb)]
    # water running over the rock pile
    casc, vc = curtain_mat("cascade", 3, 7); cw = [-46 + i * 1.0 for i in range(93)]; cd = [i * .8 for i in range(20)]; cs = k.add("cascade", [(a, lip(a) - .4 - d, Zm(a, d) + .75 + .5 * N(a * .5, d * .5)) for d in cd for a in cw], [(j * 93 + i, j * 93 + i + 1, j * 93 + 94 + i, j * 93 + 93 + i) for j in range(19) for i in range(92)], casc, True); waves(cs, .5, falldrift); vis([cs], [(0, 20.0), (TR + 1.4, 1e9)]); bake(vc[0], "default_value", lambda t: flow(t) - .52)
    # Horseshoe Falls: always running, more when it gets all the water
    fh, vh = curtain_mat("fallH", 5, 16); hs_x = [85.5 + i * .75 for i in range(82)]; HC = [curtain("horseshoe", hs_x, fh, 0, lambda a: POOL - .5, 30, 7)]; fh2, vh2 = curtain_mat("fallH2", 8, 16); HC.append(curtain("horseshoe2", hs_x, fh2, 1.1, lambda a: POOL - .5, 30, 9))
    hf = tr((0, .95), (13.5, .95), (16.0, 1.3), (TR, 1.3), (TR + 2, .95), (END, .95)); bake(vh[0], "default_value", hf); bake(vh2[0], "default_value", lambda t: hf(t) - .25)
    # mist: soft balls that rise and fade
    mm = bpy.data.materials.new("mist"); mm.use_nodes = True; nt = mm.node_tree; n, l = nt.nodes, nt.links; n.remove(n["Principled BSDF"]); lw = n.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .30; inf = n.new("ShaderNodeObjectInfo"); geo = n.new("ShaderNodeNewGeometry"); sc_ = n.new("ShaderNodeVectorMath"); sc_.operation = "ADD"; l.new(geo.outputs["Position"], sc_.inputs[0]); l.new(mth(nt, "MULTIPLY", inf.outputs["Random"], 90), sc_.inputs[1])
    fz = rng(nt, nz(nt, sc_.outputs[0], .38, 5), .34, .66); fc_ = mth(nt, "POWER", mth(nt, "SUBTRACT", 1, lw.outputs["Facing"]), 1.6); al = mth(nt, "MULTIPLY", mth(nt, "MULTIPLY", fc_, fz), inf.outputs["Alpha"]); df, em, ad_, tp, mx_ = (n.new("ShaderNode" + q) for q in ("BsdfDiffuse", "Emission", "AddShader", "BsdfTransparent", "MixShader")); df.inputs[0].default_value = (.80, .84, .86, 1); em.inputs[0].default_value = (.80, .88, .95, 1); em.inputs[1].default_value = .22
    l.new(df.outputs[0], ad_.inputs[0]); l.new(em.outputs[0], ad_.inputs[1]); l.new(al, mx_.inputs[0]); l.new(tp.outputs[0], mx_.inputs[1]); l.new(ad_.outputs[0], mx_.inputs[2]); l.new(mx_.outputs[0], n["Material Output"].inputs[0]); mball = k.ball(1, (0, 0, -900), mm).data; mm2 = mm.copy(); mball2 = mball.copy(); mball2.materials[0] = mm2; nt2 = mm2.node_tree; mixn = next(q for q in nt2.nodes if q.type == "MIX_SHADER"); src_ = mixn.inputs[0].links[0].from_socket; mfv = nt2.nodes.new("ShaderNodeValue"); nt2.links.new(mth(nt2, "MULTIPLY", src_, mfv.outputs[0]), mixn.inputs[0]); bake(mfv.outputs[0], "default_value", lambda t: min(1, max(0, flow(t - .12))) ** .8)
    def mist(cnt, place, size, rise, amt, spans, seed, period=(3.2, 5.2), mb=None):
        r = random.Random(seed)
        for i in range(cnt):
            o = bpy.data.objects.new("mist", mb or mball); S.link(o); o.visible_shadow = False; per = r.uniform(*period); t = -r.uniform(0, per)
            while t < END:
                p = V(place(r)); q = p + V((r.uniform(-2.5, 2.5), r.uniform(-4, -.5), rise * r.uniform(.6, 1.3))); s = size * r.uniform(.75, 1.3); pk = amt(t + per * .35) * r.uniform(.7, 1.1); te = t + per - .05
                if te > 0:
                    k.key(o, "location", t, tuple(p), "LINEAR"); k.key(o, "location", te, tuple(q), "CONSTANT"); k.key(o, "scale", t, (s * .45,) * 3, "LINEAR"); k.key(o, "scale", te, (s * 1.5,) * 3, "CONSTANT"); k.key(o, "color", t, (1, 1, 1, 0), "LINEAR"); k.key(o, "color", t + per * .25, (1, 1, 1, pk), "LINEAR"); k.key(o, "color", te, (1, 1, 1, 0), "CONSTANT")
                t += per
            vis([o], spans)
    wet = [(0, 19.0), (TR + 1.3, 1e9)]
    def foot(r): a = r.uniform(-44, 44); d = r.uniform(1, 9); return a, lip(a) - d, Zm(a, d) + .5
    mist(52, foot, 4.2, 7.5, lambda t: .42, wet, 1, mb=mball2); mist(26, lambda r: (r.uniform(-34, 34), r.uniform(-30, -16), -22), 4.0, 5, lambda t: .13, wet, 2, mb=mball2)
    def hfoot(r): a = r.uniform(90, 142); return a, lip(a) - r.uniform(2, 9), POOL + 1
    mist(44, hfoot, 6.5, 15, lambda t: .30 * hf(t), [(0, 1e9)], 3, (4, 6.5))
    drops = []; dropm = k.mat("dropm", "#DDEFF2", .12, 0, 0, .8, .06)
    for i in range(5):
        r = random.Random(60 + i); bm = bmesh.new()
        for q in range(26): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(.006, .028) if q else .04, matrix=Matrix.Translation((r.gauss(0, .24), r.gauss(0, .24), r.gauss(0, .24))) @ Matrix.Diagonal((1, 1, r.uniform(1, 2.2), 1)))
        me = bpy.data.meshes.new("drops"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(dropm); drops.append(me)
    def splash(t, loc, size=1.0, n=14, push=(0, 0, 0), sound=True, gain=0):
        for i in range(n):
            o = bpy.data.objects.new("drops", drops[i % 5]); S.link(o); a = i / n * math.tau + R.uniform(-.3, .3); sp_ = size * R.uniform(1.0, 3.0); o.scale = (size * R.uniform(.8, 1.3),) * 3
            x.throw(o, t, V(loc) + V((math.cos(a), math.sin(a), 0)) * .3 * size, (math.cos(a) * sp_ + push[0], math.sin(a) * sp_ + push[1], R.uniform(3.2, 7.2) * size ** .5 + push[2]), -60, (3, 2, 4), 1.1, bounce=0); vis([o], [(t, t + 1.0)])
        k.dust(t, loc, size * .7, "#E3EDEE", 8)
        if sound: k.sound("splash", t, gain)
    def debris(t, loc, n_, sp, up_, r=(.1, .45), rest=None, mat=None, life=1.5, push=(0, 0, 0)):
        for i in range(n_):
            o = stone(R.uniform(*r), loc, mat); a = R.uniform(0, math.tau); s = R.uniform(.3, 1) * sp; x.throw(o, t + R.uniform(0, .08), V(loc) + V((R.uniform(-.6, .6), R.uniform(-.6, .6), R.uniform(-.3, .3))), (math.cos(a) * s + push[0], math.sin(a) * s + push[1], R.uniform(.3, 1) * up_ + push[2]), PAD + .1 if rest is None else rest, (7, 5, 3), life, 13); vis([o], [(t, t + life + .3)])

    # ================================================================ sky, land around
    k.sky("kloofendal_48d_partly_cloudy_puresky", 150, .95, 5.2, 46, -34)
    if LITE: trees = [(x.tree(s, 7, 2.6, 900), 7) for s in (1, 2)]
    else:
        q = k.model("island_tree_02"); bpy.data.objects.remove(q); src = k.ph / "models/island_tree_02/island_tree_02.blend"
        with bpy.data.libraries.load(str(src)) as (a_, d_): d_.objects = ["island_tree_02_LOD1"]
        o = d_.objects[0]; o.location = (0, 0, 0); c = bpy.data.collections.new("realtree"); k.lib.children.link(c); c.objects.link(o); trees = [(c, o.dimensions.z)]
    far = [x.tree(s, 7.5, 3.0, 800) for s in (11, 12, 13)]; pines = [x.pine(s, 9 + s % 3, 2.0) for s in (31, 32)]; bushes = [x.tree(s, 1.6, 1.5, 420) for s in (21, 22)]
    def plant(c, a, v, h, sink=.15): e = x.inst(c, (a, lip(a) + v, H(a, v) - sink), R.uniform(0, 360), h); e.scale = (h, h, h * R.uniform(.9, 1.2)); return e
    for i in range(150):
        a, v = (R.uniform(48.5, 84), R.uniform(3.5, 64)) if i < 78 else (R.uniform(-130, -52), R.uniform(3, 60))
        if H(a, v) < 1.3 or (-64 < a and v < 20) or (a < -46 and 34 < v < 50): continue
        if i % 4 == 3: plant(pines[i % 2], a, v, R.uniform(.7, 1.15))
        else: c, h0 = trees[i % len(trees)]; plant(c, a, v, R.uniform(6.5, 10) / h0)
    for i in range(460):
        s = R.random(); a, v = (R.uniform(-240, -60), R.uniform(20, 240)) if s < .5 else (R.uniform(150, 330), R.uniform(3, 240)) if s < .8 else (R.uniform(-200, 300), R.uniform(262, 330)); plant(far[i % 3], a, v, R.uniform(.9, 1.6))
    for i in range(110): a = R.choice((R.uniform(-110, -49.5), R.uniform(48, 84))); v = R.uniform(.8, 9); plant(bushes[i % 2], a, v, R.uniform(.5, 1.2), .05) if H(a, v) > 1.0 and not (-62 < a < -46) else None
    for i in range(90): a = R.choice((R.uniform(-125, -50), R.uniform(50, 84))); d = R.uniform(6, 24); e = x.inst(bushes[i % 2] if i % 3 else far[i % 3], (a, lip(a) + 1.6 - d, Zm(a, d) - .1), R.uniform(0, 360), R.uniform(.5, 1.1))
    for a in range(-58, -47, 3): x.inst(bushes[0], (a, lip(a) + 15, H(a, 15)), a, .8)
    x.hills(360, 16, "#6F8F72", 3, base=9, step=14, rough=.004); x.hills(560, 30, "#8AA3A2", 5, base=16, step=20, rough=.003)
    tuft = bpy.data.collections.new("tufts"); k.lib.children.link(tuft); tm = k.grass_mat("tuft", "#4C7A22", "#A9BE4A"); [k._blades(tuft, 70 + i, 40, .42, .3, tm) for i in range(3)]
    for a0, a1, v0, v1 in ((-68, -49, .6, 14), (49, 84, .8, 12)):
        g_ = [a0 + (a1 - a0) * i / 16 for i in range(17)]; h_ = [v0 + (v1 - v0) * i / 10 for i in range(11)]; o = k.add("turf", [(a, lip(a) + v, H(a, v)) for v in h_ for a in g_], [(j * 17 + i, j * 17 + i + 1, j * 17 + 18 + i, j * 17 + 17 + i) for j in range(10) for i in range(16)]); k.scatter(o, tuft, 1.6 if LITE else 4, (.5, 1.2), int(a0) + 90, keep=False)
    # far bank of the gorge (Canada), behind the camera
    o = x.grid("farbank", [-260 + i * 12 for i in range(50)], [-250 + i * 8 for i in range(19)], lambda a, b: (1.5 if b < -128 else -26) + 1.5 * N(a * .05, b * .05), land_); [x.inst(far[i % 3], (R.uniform(-240, 300), R.uniform(-240, -134), 1.0), R.uniform(0, 360), R.uniform(1, 1.7)) for i in range(70)]
    # New York shore: observation tower, hotels, rail, flag; arch bridge down the gorge
    OT = x.empty("tower", (-72, lip(-72) - 7, POOL)); tw = k.mat("towerm", "#DDE3DF", .5, .1); green = k.mat("towerg", "#5E8F7E", .4, .2); x.par([boxes("towerm", [((0, 0, 17), (5.5, 4.5, 34)), ((0, 2, 27), (7, 11, 1.2)), ((0, 9, 26.6), (5, 12, .8)), ((0, 0, 36), (8.5, 7.5, 3.2)), ((0, 0, 38.2), (9.2, 8.2, .6))], tw, .05), boxes("towerw", [((0, 0, 36.2), (8.7, 7.7, 1.5))] + [((q * 1.5, -2.3, 4 + z * 4), (.7, .1, 2.6)) for q in (-1, 0, 1) for z in range(8)], glass), boxes("towerr", [((s * 4.5, 0, 40), (.1, 8, 1.1)) for s in (-1, 1)] + [((0, s * 4, 40), (9, .1, 1.1)) for s in (-1, 1)] + [((s * 2.5, 9, 27.6), (.08, 12, 1.1)) for s in (-1, 1)], green)], OT)
    brick = k.mat("hotel", "#9C7F70", .8); cream = k.mat("hotel2", "#D9D2C0", .8)
    for i, (a, v, w, d, h) in enumerate(((-92, 46, 22, 14, 30), (-122, 60, 26, 16, 22), (-100, 86, 18, 18, 40), (-145, 90, 30, 16, 26), (-76, 92, 24, 14, 20), (-170, 60, 24, 14, 34), (-128, 110, 20, 20, 46))): z = H(a, v) - .5; boxes("hotel", [((a, v, z + h / 2), (w, d, h), i % 2), ((a, v, z + h + .5), (w + .8, d + .8, 1), 1)] + [((a - w / 2 + 2 + q * 3.1, v - d / 2 - .02, z + 3 + f * 3.3), (1.7, .12, 1.8), 2) for q in range(int((w - 1) / 3.1)) for f in range(int((h - 3) / 3.3))], [brick, cream, glass])
    br = k.mat("bridgem", "#7E9A94", .5, .3); arc = lambda u: 2 - 4 * 17 * (u - .5) ** 2 + (0 - 1.5); seg = []
    for s in (-3, 3):
        pt = [(-190 + s, 2 - 130 * i / 26, arc(i / 26) - 3) for i in range(27)]; seg += [(p, q, 1.3) for p, q in zip(pt, pt[1:])] + [(p, (p[0], p[1], 3.2), .35) for p in pt]
    beams("archbridge", seg + [((-190, 8, 3.6), (-190, -136, 3.6), 9, 1.0)], br)
    railm = k.mat("railm", "#3E4A46", .5, .6)
    def rail(a0, a1, v): n_ = int(abs(a1 - a0) / 1.5); P_ = [(a0 + (a1 - a0) * i / n_, lip(a0 + (a1 - a0) * i / n_) + v) for i in range(n_ + 1)]; P_ = [(a, b, H(a, b - lip(a))) for a, b in P_]; beams("rail", [((a, b, z - .2), (a, b, z + 1.1), .07) for a, b, z in P_] + [((*p[:2], p[2] + h_), (*q[:2], q[2] + h_), .05) for p, q in zip(P_, P_[1:]) for h_ in (.35, .7, 1.1)], railm)
    rail(-69, -52.5, .8); rail(51, 80, 1.0); fl_ = x.empty("flag", (-51.8, lip(-51.8) + 8, H(-51.8, 8))); pole = k.cyl(.07, 9, (0, 0, 4.5), chrome, .01, 12); pole.parent = fl_; FV = []
    stripes = [k.mat("fr", "#B22234", .8), k.mat("fw", "#F3F1EA", .8), k.mat("fb", "#2E3A78", .8)]; W_ = 20; fo = k.add("flagcloth", [(.1 + 3.4 * i / W_, .0, 8.8 - 1.95 * j / 13) for j in range(14) for i in range(W_ + 1)], [(j * (W_ + 1) + i, j * (W_ + 1) + i + 1, j * (W_ + 1) + W_ + 2 + i, j * (W_ + 1) + W_ + 1 + i) for j in range(13) for i in range(W_)]); [fo.data.materials.append(m) for m in stripes]; fo.data.polygons.foreach_set("material_index", [2 if j < 7 and i < 8 else j % 2 for j in range(13) for i in range(W_)]); fo.parent = fl_
    wv_ = fo.modifiers.new("wave", "WAVE"); wv_.use_normal = False; wv_.use_y = False; wv_.height, wv_.width, wv_.narrowness, wv_.speed = .30, 1.2, 1.6, .09; fo.rotation_euler[0] = 0; fo.modifiers.remove(wv_); ftx = bpy.data.textures.new("flagw", "CLOUDS"); ftx.noise_scale = 1.1; fe = x.empty("flagd"); k.key(fe, "location", 0, (0, 0, 0), "LINEAR"); k.key(fe, "location", END, (3.4 * END, 0, 0), "LINEAR"); dm = fo.modifiers.new("d", "DISPLACE"); dm.texture, dm.texture_coords, dm.texture_coords_object, dm.direction, dm.strength = ftx, "OBJECT", fe, "Y", .8
    # visitors in ponchos
    def tourist(col, seed):
        m = k.mat("poncho" + col, col, .35, 0, 0, .5); sk = k.mat("skin", "#F0B592", .45); r = random.Random(seed); o = [k._mesh("poncho", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.42, radius2=.13, depth=.95), m, (0, 0, 1.0), .03, True), k.ball(.155, (0, -.02, 1.60), sk), k.ball(.18, (0, .03, 1.63), m)] + [k.cyl(.075, .6, (s * .12, 0, .3), k.mat("jeans", "#33477A", .8), .01, 12) for s in (-1, 1)] + [k.tube([(s * .2, 0, 1.3), (s * .42, -.15, 1.2), (s * .30, -.36, 1.45)], .06, m) for s in (-1, 1)]
        return x.coll(f"tourist{seed}", o)
    TS = [tourist(c, i) for i, c in enumerate(("#F2C21B", "#2B7FD0", "#E2482D", "#F4F1E6", "#49A35A"))]
    for i in range(26):
        a = R.uniform(-69, -62.5) if i < 16 else R.uniform(52, 76); v = 1.7 + R.uniform(0, 1.6); e = x.inst(TS[i % 5], (a, lip(a) + v, H(a, v)), R.uniform(-35, 50) if a < 0 else R.uniform(-50, 30), R.uniform(.9, 1.1)); w1, p1 = R.uniform(1.5, 3), R.uniform(0, 6); z = e.location.z; fc = e.driver_add("location", 2); fc.driver.expression = f"{z:.3f}+.05*abs(sin(frame/30*{w1:.2f}+{p1:.2f}))"
    wing = k.mat("bird", "#F4F6F6", .7, 0, 0, 0, .15)
    for i in range(16):                                  # gulls
        p = k.add("body", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fl = R.uniform(6, 9); ph0 = R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.5*sin(frame/30*{fl:.2f}+{ph0:.2f})+{s}*.1"
        r0, h0, w0, a0, cx = R.uniform(8, 26), R.uniform(-14, 8), R.uniform(.25, .45), R.uniform(0, 6), R.uniform(-30, 110); bake(p, "location", lambda t, r0=r0, h0=h0, w0=w0, a0=a0, cx=cx: (cx + r0 * math.cos(w0 * t + a0), -4 + .4 * r0 * math.sin(w0 * t + a0), h0 + math.sin(t + a0))); bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (1.15,) * 3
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
            pass
            full = []; ax = (2.7, -1.95, -3.15)
        else:
            add(boxes("towdeck", [((-.9, 0, 1.1), (4.7, 2.3, .22)), ((.9, 0, 1.6), (.9, 2.3, .8)), ((-.6, 1.05, 1.4), (1.7, .2, .4)), ((-.6, -1.05, 1.4), (1.7, .2, .4))], cabm, .04)); add(beams("boom", [((.6, s * .35, 1.4), (-3.7, s * .16, 3.1), .16) for s in (-1, 1)] + [((-1.6, s * .28, 1.2), (-2.3, s * .24, 2.5), .13) for s in (-1, 1)] + [((-3.7, -.3, 3.1), (-3.7, .3, 3.1), .2)], dark, .015)); add(k.cyl(.3, .8, (.1, 0, 1.55), rope, .02)); o[-1].rotation_euler[0] = math.pi / 2
            add(boxes("beacon", [((2.6, 0, 3.1), (.35, 1.5, .16)), ((2.6, 0, 3.02), (.2, 1.0, .06), 1)], [amber, dark], .03)); add(boxes("hazard", [((-.9 + q * .5, -1.16, 1.1), (.24, .02, .2)) for q in range(-4, 5)], dark)); ax = (2.7, -2.1)
        x.par(o, T); W = [wheel(.52, .32, T, (q, s * 1.09, .52)) for q in ax for s in (-1, 1)]; W += [wheel(.52, .3, T, (q, s * .74, .52)) for q in ax[1:] for s in (-1, 1)]; x.par(full, T); return T, W, full, o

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
    # ================================================================ machines
    smk = None; k.dust(0, (0, 0, -900), .1, "#4A4644", 1); smk = k.mats["dust#4A4644"]; L0y = lambda a: lip(a)
    def digger(name, loc, rot, tgt, spans):
        """Excavator, looks to -x before rot. tgt: (t, reach in front of the boom foot, height above its ground, bucket angle[, swing])."""
        g = x.empty(name, loc); g.rotation_euler[2] = RAD(rot); up_ = x.empty("turret", (0, 0, 0), g); ey = yel; eo, lo_ = [], []
        for s in (-1, 1): lo_ += [x.side("track", [(-1.75 + .38 * math.cos(q), .40 + .38 * math.sin(q)) for q in [math.pi / 2 + i / 10 * math.pi for i in range(11)]] + [(1.75 + .38 * math.cos(q), .40 + .38 * math.sin(q)) for q in [-math.pi / 2 + i / 10 * math.pi for i in range(11)]], s * .72, s * 1.2, black, .02), boxes("pads", [((-1.8 + i * .2, s * .96, z), (.13, .52, .04)) for i in range(19) for z in (.80, .015)] + [((-1.5 + i * .6, s * 1.215, .38), (.34, .03, .34)) for i in range(6)], dark, .01)]
        x.par(lo_, g); eo += [boxes("house", [((0, 0, .62), (1.6, 1.3, .3), 1), ((.45, 0, 1.45), (2.3, 2.3, 1.1), 0), ((1.62, 0, 1.35), (.35, 2.3, .9), 0), ((.9, -1.16, 1.5), (1.0, .02, .5), 1), ((.9, 1.16, 1.5), (1.0, .02, .5), 1), ((.8, .6, 2.1), (.12, .12, .5), 1)], [ey, dark], .06), x.side("cabx", [(-1.0, 1.0), (.35, 1.0), (.35, 2.75), (-.55, 2.75), (-1.0, 2.0)], -1.12, -.1, ey, .05), x.side("cabg", [(-.85, 1.35), (.2, 1.35), (.2, 2.6), (-.5, 2.6), (-.85, 1.98)], -1.14, -.08, glass, .02), k.add("cabw", [(-1.02, -1.0, 1.2), (-1.02, -.2, 1.2), (-1.02, -.2, 1.98), (-1.02, -1.0, 1.98)], [(0, 1, 2, 3)], glass)]; x.par(eo, up_)
        L1, L2, PV = 4.0, 2.75, V((-1.0, 0, 1.6)); boom = x.empty("boom", tuple(PV), up_); stick = x.empty("stick", (-L1, 0, 0), boom); buck = x.empty("bucket", (-L2, 0, 0), stick)
        x.par([x.side("boomm", [(.15, -.18), (-1.9, .42), (-L1 - .1, -.12), (-L1 - .05, .16), (-1.95, .95), (.0, .22)], -.17, .17, ey, .03), beams("cyl", [((.1, s * .27, -.75), (-1.9, s * .27, .55), .12) for s in (-1, 1)] + [((-1.7, 0, 1.05), (-L1 + .3, 0, .62), .13)], chrome)], boom); x.par([x.side("stickm", [(.65, .22), (.5, -.12), (-L2, -.10), (-L2, .10), (0, .28)], -.13, .13, ey, .03), beams("cyl2", [((.1, 0, .42), (-L2 + .5, 0, .25), .10)], chrome)], stick)
        bp = [(.05, .2), (-.28, .12), (-.80, -.12), (-.95, -.55), (-.62, -.98), (-.52, -.92), (-.80, -.52), (-.68, -.2), (-.25, .0)]; bkm = k.mat("bucketm", "#4B4F52", .5, .5, 0, 0, 0, .2, 9); x.par([x.side("bshell", bp, -.46, .46, bkm, .01)] + [x.side("bside", [(.05, .2), (-.28, .12), (-.80, -.12), (-.95, -.55), (-.62, -.98), (-.1, -.35)], s * .44, s * .48, bkm, .01) for s in (-1, 1)] + [boxes("teeth", [((-.57, -.36 + i * .24, -1.05), (.07, .09, .22)) for i in range(4)], steel, .01)], buck)
        fs, fz_, fa_, sw = (tr(*[(q[0], (q[i] if len(q) > i else 0)) for q in tgt]) for i in (1, 2, 3, 4))
        def ik(t):
            f_, z_ = fs(t), fz_(t) - PV.z; r_ = max(1.6, min(L1 + L2 - .02, math.hypot(f_, z_))); a1 = math.atan2(z_, f_) + math.acos(max(-1, min(1, (L1 ** 2 + r_ ** 2 - L2 ** 2) / (2 * L1 * r_)))); a2 = math.atan2(z_ - L1 * math.sin(a1), f_ - L1 * math.cos(a1)); return a1, a2 - a1, RAD(-fa_(t)) - a2
        for o, i in ((boom, 0), (stick, 1), (buck, 2)): bake(o, "rotation_euler", lambda t, i=i: (0, ik(t)[i], 0), t0=max(0, tgt[0][0]), t1=tgt[-1][0])
        bake(up_, "rotation_euler", lambda t: (0, 0, RAD(sw(t))), t0=max(0, tgt[0][0]), t1=tgt[-1][0]); vis([g], spans); return g, buck
    BX, BY = 4.0, -23.5                                                   # the truck on the bench
    def truckat(name, cab, loc, rot): T, W_, _, parts = truck(name, cab, binm); T.location = loc; T.rotation_euler[2] = RAD(rot); return T, W_, parts
    def load(T, n_, t0, t1, seed, fall_=True):
        r = random.Random(seed); out = []
        for i in range(n_):
            u = i / n_; t = t0 + (t1 - t0) * u; o = stone(r.uniform(.34, .62), (0, 0, 0)); o.parent = T; p = (r.uniform(-3.8, 1.1), r.uniform(-.75, .75), 1.55 + .95 * u); o.location = p; out.append(o)
            if fall_ and t0 > 0: k.key(o, "location", t - .34, (p[0], p[1], p[2] + 4.5), "QUAD", "EASE_IN"); k.key(o, "location", t, p); vis([o], [(t - .34, 1e9)])
        return out

    # ================================================================ 0-6.6 s: loading, and the block that flattens the truck
    HIT = A("flattens") + .03; RK = A("rocks"); T1, W1, P1 = truckat("truck1", red, (BX, BY, PAD), 180); flat = x.empty("flat", (0, 0, 0), T1); [setattr(o, "parent", flat) for o in P1]; L1_ = load(flat, 9, 0, 0, 1) + load(flat, 15, A("haul") - .1, RK + .12, 2)
    k.key(flat, "scale", HIT - .01, (1, 1, 1), "LINEAR"); k.key(flat, "scale", HIT + .07, (1.10, 1.22, .13)); k.key(flat, "scale", HIT + .2, (1.10, 1.22, .17)); k.key(flat, "scale", HIT + .32, (1.10, 1.22, .15))
    vis(W1, [(0, HIT)])
    for i, (a, b) in enumerate(((1.3, -1.3), (6.4, -1.3), (1.3, 1.3), (6.8, 1.3), (5.2, -1.4))):
        w = wheel(.52, .32, None, (0, 0, 0)); x.throw(w, HIT, (BX - 2.4 + a, BY + b, PAD + .6), ((a - 3.5) * 1.6 + R.uniform(-1, 1), (-5.5 if b < 0 else 3), R.uniform(5, 9)), PAD + .28, (3, 4, 2), 1.9, 13, .4); k.key(w, "rotation_euler", HIT + 1.95, (math.pi / 2, .0, R.uniform(0, 3)), "LINEAR"); vis([w], [(HIT, 1e9)])
    for t, loc in ((A("haul"), 0), (2.95, 0), (RK, 2)): k.sound("thud", t, loc)
    for i in range(34): e = k.box((R.uniform(.1, .7), R.uniform(.05, .4), .03), (0, 0, 0), (red, binm, glass, steel)[i % 4], .01); x.throw(e, HIT, (BX + R.uniform(-3.5, 3.5), BY + R.uniform(-1, 1), PAD + 1.2), (R.uniform(-6, 6), R.uniform(-8, 3), R.uniform(3, 10)), PAD + .05, [R.uniform(-9, 9) for _ in range(3)], 1.6, 13); vis([e], [(HIT, 1e9)])
    CH = slabm((6.0, 4.0, 3.9), 77, blockm, .30); c0 = V((3.6, lip(3.6) - 1.5, -2.2)); BT = A("But"); DT = A("chunk") + .14                      # the big block
    rest_ = V((BX + 1.0, BY + .2, PAD + 2.45)); end_ = V((BX + 5.0, BY + 7.6, PAD + 3.6))
    def chpos(t):
        if t < BT: return c0
        if t < DT: return c0 + V((.05 * math.sin(t * 70), -.55 * ((t - BT) / (DT - BT)) ** 2, -.12 * ((t - BT) / (DT - BT))))
        if t < HIT: u = (t - DT) / (HIT - DT); p = c0 + V((0, -.55, -.12)); return V((p.x + (rest_.x - p.x) * u, p.y + (rest_.y - p.y) * u, p.z + (rest_.z - p.z) * u ** 1.9))
        u = min(1, max(0, (t - HIT - .10) / .46)); q = rest_.lerp(end_, x.ease(u)); q.z += 2.6 * math.sin(math.pi * u) * .55; return q
    def chrot(t):
        if t < BT: return (0, 0, 0)
        if t < DT: return (.20 * ((t - BT) / (DT - BT)) ** 2, 0, 0)
        if t < HIT: u = (t - DT) / (HIT - DT); return (.20 + 1.37 * u, .25 * u, .1 * u)
        u = min(1, max(0, (t - HIT - .10) / .46)); return (1.57 - 1.2 * x.ease(u), .25, .1)
    bake(CH, "location", lambda t: tuple(chpos(t)), t1=HIT + 1); bake(CH, "rotation_euler", chrot, t1=HIT + 1); k.sound("rock", BT, 3); k.sound("thunder", DT, -2); k.sound("whoosh", DT + .2, 1); k.sound("impact", HIT, 6); k.sound("glass", HIT + .03, 3); k.sound("metal", HIT + .06, 4); k.sound("crash", HIT, 2); k.sound("horn", A("truck") + .05, -4)
    [k.dust(HIT, (BX + R.uniform(-4, 5), BY + R.uniform(-2, 2), PAD + .3), 2.2, "#B9AC99", 8) for _ in range(5)]; debris(HIT, (BX, BY - 1, PAD + .6), 26, 7, 8, (.12, .42)); debris(BT + .1, (3.6, lip(3.6) - 3, -3.5), 16, 2, 2, (.08, .30), life=1.4); debris(DT, (3.6, lip(3.6) - 3, -3.5), 16, 3, 2, (.1, .5), life=1.3); debris(HIT + .55, tuple(end_ - V((0, 0, 2))), 14, 5, 5, (.1, .35))
    for o in P1:
        for sl in o.material_slots:
            if sl.material in (red, binm): m = k.mats.get("t1" + sl.material.name) or sl.material.copy(); k.mats["t1" + sl.material.name] = m; sl.material = m
    tt = A("truck"); [flash(k.mats[q], tt, tt + .42) for q in ("t1redm", "t1binm") if q in k.mats]
    # the first slab: already in the air on frame 1
    SA = slabm((5.6, 3.4, 3.1), 55, blockm, .30); p = V((-2.6, -20.5, -12.2)); x.throw(SA, 0, tuple(p), (-2.9, -1.0, -3.2), PAD + 1.3, (-1.1, .7, .3), 1.9, 12, .12); SL = .95
    for i in range(16): o = stone(R.uniform(.2, .8), (0, 0, 0)); x.throw(o, 0, (p.x + R.uniform(-5, 7), p.y + R.uniform(-3, 2), p.z + R.uniform(-5, 6)), (R.uniform(-1.5, 1.5), R.uniform(-7, -3), R.uniform(-6, -1)), PAD + .25, (5, 3, 4), 2.0, 12, .3)
    k.sound("thunder", 0, 2); k.sound("rock", 0, 4); k.sound("impact", SL, 4); k.sound("splash", SL, 1); [k.dust(SL, (-7 + R.uniform(-2, 2), -17.5 + R.uniform(-2, 1), PAD + .3), 1.9, "#C9C2B6", 8) for _ in range(3)]; debris(SL, (-7, -18, PAD + .4), 18, 6, 7, (.1, .35)); splash(.05, (-5, -12, -12), 2.2, 12, (0, -4, 0), False)
    # digger: loads, later tugs at the pile
    SPOT = (14.2, -21.2, PAD); TU = A("twist"); DG = [(-.1, 5.0, 3.6, 20, -14), (.7, 4.2, 1.0, 10, 52), (1.2, 3.6, .5, 60, 52), (1.75, 3.6, 3.8, 88, 30), (2.35, 5.5, 4.4, 84, 10), (2.7, 5.5, 4.2, 0, 10), (3.3, 4.6, 3.4, 20, -20), (BT, 4.6, 4.2, 20, -26), (6.5, 4.2, 4.0, 40, -30), (50.2, 4.2, 4.0, 40, -30), (51.0, 4.8, 1.0, 10, -66), (51.5, 3.8, .7, 60, -66), (52.1, 3.8, 3.9, 88, -40), (52.7, 5.3, 4.3, 84, 8), (53.1, 5.4, 4.2, 5, 8), (55.6, 4.6, 3.0, 20, -50), (56.5, 5.9, 2.4, 10, -78), (TU, 4.9, 2.0, 66, -78), (TU + .5, 4.0, 2.6, 88, -78), (TOFF, 4.0, 2.6, 88, -78), (TOFF + .6, 4.4, 4.8, 60, -40), (66.2, 4.4, 4.4, 60, -40), (67.3, 3.2, 3.0, 80, 0), (END, 3.2, 3.0, 80, 0)]
    E1, B1 = digger("digger1", SPOT, 0, DG, [(0, 1e9)]); k.sound("engine", .3, -2); k.sound("engine", 2.0, -2); k.sound("engine", 51.0, 0); k.sound("engine", 56.3, 1)
    def inbucket(t0, t1, r=.55): o = stone(r, (0, 0, 0)); o.parent = B1; o.location = (-.55, 0, -.45); vis([o], [(t0, t1)]); return o
    inbucket(1.2, 2.55); inbucket(51.5, 53.0); k.move(E1, [(65.9, SPOT), (67.4, (19.5, -22.5, PAD))]); k.sound("engine", 65.9, -1)

    # ================================================================ 6.6-8.6 s: the giant valve
    VX = -50.5; VY = lip(VX) + 3.6; VZ = H(VX, 3.6); vg = x.empty("valve", (VX, VY, VZ)); wh = x.empty("handwheel", (0, -1.05, 2.3), vg); vr = k.mat("valver", "#D2201A", .2, 0, 0, 1)
    ring_ = k.tube([(1.45 * math.cos(i / 32 * math.tau), 0, 1.45 * math.sin(i / 32 * math.tau)) for i in range(33)], .13, vr); x.par([ring_, beams("spokes", [((0, 0, 0), (1.42 * math.cos(q / 5 * math.tau), 0, 1.42 * math.sin(q / 5 * math.tau)), .16) for q in range(5)], vr, .03), k.ball(.26, (0, 0, 0), chrome)], wh); pc = k.cyl(.55, 5, (0, .9, .8), k.mat("pipeg", "#2F7F86", .35, 0, 0, .6), .03); pc.rotation_euler[1] = math.pi / 2; bb = k.cyl(.75, 1.5, (0, .2, 2.2), k.mats["pipeg"], .05); bb.rotation_euler[0] = math.pi / 2; x.par([pc, bb, k.cyl(.14, 1.2, (0, -.7, 2.3), chrome, .01)] + [k.cyl(.75, .18, (s * 1.6, .9, .8), k.mats["pipeg"], .02) for s in (-1, 1)], vg); [setattr(o, "rotation_euler", (0, math.pi / 2, 0)) for o in vg.children if o.name.startswith("Cylinder") and abs(o.location.x) > 1]; vg.children[3].rotation_euler = (math.pi / 2, 0, 0)
    bake(wh, "rotation_euler", lambda t: (0, -7.5 * x.ease((t - TX + .1) / (TW + .25 - TX)), 0), t1=TW + .33); POP = TW + .36
    w0 = Matrix.Translation((VX, VY, VZ)) @ V((0, -1.05, 2.3)); wf_ = x.empty("wheelfly", tuple(w0)); o2 = [k.tube([(1.45 * math.cos(i / 32 * math.tau), 0, 1.45 * math.sin(i / 32 * math.tau)) for i in range(33)], .13, vr), beams("spokes", [((0, 0, 0), (1.42 * math.cos(q / 5 * math.tau), 0, 1.42 * math.sin(q / 5 * math.tau)), .16) for q in range(5)], vr, .03)]; x.par(o2, wf_); x.throw(wf_, POP, tuple(w0), (9, -7, 7), -40, (4, 7, 2), 1.6, 12); vis([wf_], [(POP, POP + 1.6)]); vis([wh], [(0, POP)]); vis([vg], [(0, 19.0)])
    k.sound("squeal", TX, 1); k.sound("metal", POP, 4); k.sound("pop", POP, 2); k.sound("splash", TW + .55, 4); k.sound("thunder", TW + .5, 0); [splash(TW + .5 + .03 * i, (-40 + i * 9, lip(-40 + i * 9) - 1.5, -1), 2.4, 9, (0, -4, 0), False) for i in range(9)]; splash(POP, tuple(w0), 1.3, 14, (0, -5, 1), False)

    # ================================================================ 8.8-13.9 s: the dam
    D0, D1, CO = A("dump") + .05, A("river") + .15, A("cofferdam"); TOP_ = 1.75; BRK = A("dam") + .05; gap = lambda a: smooth(4, 7, a) * smooth(19, 16, a)        # the opening later
    tda = lambda a: D0 + (D1 - D0) * (a + 48) / 97; DIGA = A("dig") - .15
    dxs = [-50 + i * 1.5 for i in range(67)]
    def dseg(i):
        a, b = dxs[i], dxs[i + 1]; pr = [(-8.5, -4.2), (-5.2, -.5), (-2.9, TOP_ - .1), (2.9, TOP_ - .1), (5.2, -.5), (8.5, -4.2)]; P_ = [(q, DY + u * (1 + .06 * N(q, u)), z + .18 * N(q * .7, u, z)) for q in (a, b) for u, z in pr]; return k.add("damcore", P_, [(j, j + 6, j + 7, j + 1) for j in range(5)] + [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)], gravel)
    def opened(o, a, seed_=0):
        """Dug out and washed away."""
        if gap(a) > .3: p = tuple(o.location); t = DIGA + .15 + .7 * abs(hs(a, seed_)) if seed_ % 3 == 0 else BRK + .25 * hs(a, seed_, 2); k.key(o, "location", t, p, "QUAD", "EASE_IN"); k.key(o, "location", t + .55, (p[0], p[1] - (9 if seed_ % 3 else 2), p[2] - 5)); return True
    for i in range(66):
        o = dseg(i); a = (dxs[i] + dxs[i + 1]) / 2; t = tda(a); k.key(o, "location", t - .1, (0, 0, -7), "QUAD", "EASE_OUT"); k.key(o, "location", t + .28, (0, 0, 0)); vis([o], [(t - .1, 1e9)])
        if gap(a) > .3: k.key(o, "location", DIGA + .2, (0, 0, 0), "SINE"); k.key(o, "location", BRK - .1, (0, 0, -.9), "QUAD", "EASE_IN"); k.key(o, "location", BRK + .35, (0, -4, -7))
    for i in range(900):
        a = R.uniform(-50, 50); u = R.uniform(-7.4, 7.4); z = TOP_ - .05 - max(0, abs(u) - 2.9) * .95; r = R.uniform(.45, 1.45) * (1 if abs(u) > 3 else .0) + (.0 if abs(u) > 3 else .24)
        if abs(u) < 2.3: continue
        o = stone(r, (a, DY + u, z - r * .15), damrock); t = tda(a) + R.uniform(0, .25); p = V(o.location); k.key(o, "location", t - .3, tuple(p + V((-2.5, 0, 5.5))), "QUAD", "EASE_IN"); k.key(o, "location", t, tuple(p)); vis([o], [(t - .3, 1e9)]); opened(o, a, i)
    DAMM = [damrock]; flash(damrock, CO, CO + .45)
    for i in range(12): t = D0 + .1 + i * (D1 - D0) / 12; a = -48 + 97 * i / 12; k.sound("rock" if i % 2 else "dirt", t, 1); splash(t + .12, (a + 1.5, DY - 3, 0), 1.7, 8, (2, -1, 0), i % 3 == 0); k.dust(t + .1, (a, DY, 1), 1.8, "#C7B79D", 6)
    T3, W3, P3 = truckat("truck3", yel, (0, 0, 0), 0); load(T3, 22, 0, 0, 6); tc = x.coll("trk", [T3, *T3.children_recursive])
    def fleet(off_, t0, t1, fn): e = x.inst(tc, (0, 0, 0), 180); bake(e, "location", fn, t0=t0, t1=t1); vis([e], [(t0, t1)]); return e
    frontx = lambda t: -48 + 97 * max(0, min(1, (t - D0) / (D1 - D0)))
    for i in range(7): fleet(i, 8.4, 20.0, lambda t, i=i: (min(frontx(t) - 7 - i * 11.5, 42 - i * 11.5) if True else 0, DY + .1, max(TOP_ - .05, 0) if min(frontx(t) - 7 - i * 11.5, 42 - i * 11.5) > -47 else 1.9))
    k.sound("engine", 8.9, 2); k.sound("engine", 10.2, 0); k.sound("horn", 11.4, -8); tn = A("tons"); bt = x.sign("28,000 TONS", 9.5, 2.3, (-25, DY - 9.5, -1.0), -8, 1.35, 3.0); vis([bt], [(A("twenty-eight") - .1, 20)]); x.fall(bt, A("twenty-eight") + .2, 9); k.sound("wood", A("twenty-eight") + .2, 3); flash(k.mats["board"], tn - .3, tn + .25)
    bc = x.sign("COFFERDAM", 10, 2.4, (2, DY - 7.2, -1.2), 0, 1.45, 3.2, mat=k.mat("board2", "#F4F1E6", .6)); vis([bc], [(CO - .35, 20)]); x.fall(bc, CO, 9); k.sound("impact", CO, 2)
    # small floats that show where the water goes
    PTH = [V(q) for q in ((-34, 60, 0), (0, 68, 0), (40, 76, 0), (76, 78, 0), (104, 68, 0), (116, 48, 0), (118, 33, 0))]
    def along(u): u = max(0, min(.9999, u)) * (len(PTH) - 1); i = int(u); f_ = u - i; P0, P1_, P2_, P3_ = PTH[max(0, i - 1)], PTH[i], PTH[i + 1], PTH[min(len(PTH) - 1, i + 2)]; return .5 * ((2 * P1_) + (-P0 + P2_) * f_ + (2 * P0 - 5 * P1_ + 4 * P2_ - P3_) * f_ ** 2 + (-P0 + 3 * P1_ - 3 * P2_ + P3_) * f_ ** 3)
    GO = A("goes") - .9; OVER = A("Falls", 2) - .12; barrel = x.empty("barrel"); bo = [k._mesh("staves", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=18, radius1=1.2, radius2=1.2, depth=3.4), wood, (0, 0, 0), .03)] + [k.cyl(1.24, .16, (0, 0, z), dark, .01) for z in (-1.1, -.4, .4, 1.1)]
    hj = [k.ball(1, (0, 0, 1.75), k.mats["skin"], (.62, .6, .66)), k.ball(1, (0, 0, 2.08), k.mat("hat", "#F4F3EE", .22, 0, 0, .6), (.80, .82, .55)), k.ball(.10, (-.22, -.58, 1.85), black), k.ball(.10, (.22, -.58, 1.85), black), k.ball(1, (0, -.58, 1.55), k.mat("hair", "#7A3E1D", .6), (.34, .1, .1))]; x.par(bo + hj, barrel); BL = V((118, lip(118) - .4, 0))
    def barpos(t):
        if t < OVER: return along((t - GO) / (OVER - GO)) + V((0, 0, .3 + .25 * math.sin(t * 7)))
        u = t - OVER; return V((118 - 1.0 * u, lip(118) - .5 - 5.0 * u, .2 + 1.5 * u - 14 * u * u))
    barrel.scale = (1.7,) * 3; bake(barrel, "location", lambda t: tuple(barpos(t)), t0=GO, t1=OVER + 1.4); bake(barrel, "rotation_euler", lambda t: (.15 * math.sin(t * 5), .2 * math.sin(t * 6), 0) if t < OVER else (-.15 + 1.9 * (t - OVER), 0, .3), t0=GO, t1=OVER + 1.4); vis([barrel], [(GO, OVER + 1.28)]); k.sound("splash", OVER, 2); k.sound("whoosh", OVER + .1, 2); splash(OVER + 1.28, (116, lip(118) - 7, POOL), 2.5, 14, (0, -2, 2))
    boatg = x.empty("boat"); bw = k.mat("boatw", "#F3F4F2", .3, 0, 0, .5); bh = [x.side("hull", [(-7.5, .3), (-7.2, 1.9), (7.0, 1.9), (9.2, 2.4), (7.6, .3), (6.5, -.6), (-6.8, -.6)], -2.5, 2.5, blue, .12), boxes("deck", [((-1, 0, 2.7), (10, 4.4, 1.7)), ((-1.2, 0, 3.7), (11, 5.2, .18)), ((3.4, 0, 4.7), (2.6, 2.8, 1.8)), ((3.4, 0, 5.7), (3.2, 3.4, .15))], bw, .05), boxes("bwin", [((-4.5 + q * 1.6, s * 2.22, 2.8), (1.1, .06, .8)) for q in range(6) for s in (-1, 1)] + [((4.72, 0, 4.9), (.06, 2.3, .8))], glass), beams("brail", [((a, s * 2.5, 3.8), (a, s * 2.5, 4.8), .06) for a in (-6.5, -4, -1.5, 1) for s in (-1, 1)] + [((-6.6, s * 2.5, 4.8), (1.4, s * 2.5, 4.8), .07) for s in (-1, 1)], bw)]; x.par(bh, boatg); [x.inst(TS[i % 2], (-6 + i * .62, (-1.7, 1.7, 0)[i % 3], 3.8), i * 50, 1.0, boatg) for i in range(12)]
    bake(boatg, "location", lambda t: (88 + .9 * t if t < 30 else 100 + 6 * math.sin(t * .1), -6 + .5 * math.sin(t * .5), POOL + .2 + .3 * math.sin(t * 1.8))); bake(boatg, "rotation_euler", lambda t: (.05 * math.sin(t * 1.5), .06 * math.sin(t * 1.9), .25))

    # ================================================================ 18.6-23 s: last drop, a hundred feet
    DR = A("drip"); lx, lz = -3.4, -9.3; ly = lip(lx) - 3.3; bigdrop = k.mat("bigdrop", "#6FCBF5", .02, 0, .45, 1, .30); ld = slabm((3.4, 5.0, .9), 91, blockm, .16); ld.location = (lx, ly + 2.2, lz + .55); vis([ld], [(16.5, 23.2)])
    for t0, big in ((18.0, .11), (18.55, .11), (DR, .20), (20.1, .1), (20.9, .1)): o = k._mesh("teardrop", lambda bm, r=big: (bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=24, radius=r), [setattr(v, "co", V((v.co.x * max(0, 1 - v.co.z / r) ** .75, v.co.y * max(0, 1 - v.co.z / r) ** .75, v.co.z * 2.3))) for v in bm.verts if v.co.z > 0]), bigdrop, (lx, ly - .42, lz), 0, True); vis([o], [(t0 - .45, t0 + .9)]); k.key(o, "scale", t0 - .45, (.05, .05, .05), "QUAD", "EASE_IN"); k.key(o, "scale", t0, (1, 1, 1)); k.key(o, "location", t0, (lx, ly - .42, lz), "QUAD", "EASE_IN"); k.key(o, "location", t0 + .9, (lx, ly - .5, lz - 8)); k.sound("drip", t0 + .05, 4 if big > .15 else 0)
    HF = A("hundred"); RX = 12.5; ry = lip(RX) - 4.2; rz = -14.8; ru = x.rule(14.7, (RX, ry, rz), "z", .75, 1.47); b1 = x.sign("100 FEET", 6.6, 2.0, (RX + 4.6, ry - .2, -7.0), 0, 1.25, 0); [(vis([o], [(HF - .32, 28.4)]), x.fall(o, HF + d, 13)) for o, d in ((ru, 0), (b1, .28))]; k.sound("wood", HF, 3); k.sound("impact", HF, 1); k.sound("wood", HF + .28, 2); flash(k.mats["rulea"], HF + .05, HF + .75)

    # ================================================================ 23-28 s: section, shale crumbles
    l0 = lip(XB); SH = A("shale"); flash(shale, SH, SH + .36); bs = x.sign("SHALE", 6.4, 2.1, (XB - .25, l0 + 8.0, -15.9), -90, 1.6, 0, mat=k.mat("board3", "#F4F1E6", .6)); vis([bs], [(SH - .3, 28.3)]); x.fall(bs, SH, 7); k.sound("wood", SH, 3)
    bh_ = x.sign("HARD ROCK", 8.2, 2.0, (XB - .25, l0 + 8.0, -6.2), -90, 1.25, 0, mat=k.mats["board3"]); HT = A("hard"); vis([bh_], [(HT - .3, 28.3)]); x.fall(bh_, HT, 7); k.sound("wood", HT, 2); FP = A("falls", 3)
    facey = lambda a, z: lip(a) + off(a, z)
    for i in range(230):                                 # shale flakes: trickle first, then whole lumps
        t = TD + .35 + 1.0 * R.random() if i < 44 else FP - .05 + .85 * R.random(); a = XB + .1 + R.uniform(0, 7) * (R.random() ** 1.3); z = R.uniform(SHALE + 4.0, DOLO - .3); s = R.uniform(.12, .35) if i < 44 else R.uniform(.35, 1.5); o = k._mesh("flake", lambda bm: bmesh.ops.create_cube(bm, size=1), shale, (0, 0, 0), .02); o.data.transform(Matrix.Diagonal((1, .8, .28, 1))); o.scale = (s,) * 3; x.throw(o, t, (a, facey(a, z) - .1, z), (R.uniform(-3.2, 1.2), R.uniform(-4.5, -1.2), R.uniform(-.5, 1.6)), lambda q, w: Zm(max(-50, min(50, q)), max(0, l0 - w + 1)) + .3 if q > XB else PAD - .3, [R.uniform(-6, 6) for _ in range(3)], 1.5, 13, .2); vis([o], [(t - .02, 30.2)])
    for i, (a, z, s) in enumerate(((-5.6, -9.2, (3.4, 2.2, 1.8)), (-3.2, -8.8, (2.6, 2.0, 2.2)))): o = slabm(s, 120 + i); t = FP + .35 + .2 * i; x.throw(o, t, (a, lip(a) - .9, z), (-1.5, -3.5, 0), lambda q, w: Zm(-4, max(0, l0 - w + 1)) + .9 if q > XB else PAD, (-1.5, .8, .2), 1.5, 13, .2); vis([o], [(t - .5, 30.2)])
    [k.dust(FP + .08 * i, (-7 + i * .7, l0 - 1.0, -13 - .4 * i), 1.5, "#A89684", 7) for i in range(9)]; k.sound("dirt", TD + .4, 2); k.sound("rock", FP, 5); k.sound("dirt", FP + .3, 3); k.sound("rock", FP + .6, 3)

    # ================================================================ 28-35 s: sprinklers, watering can
    SP = A("sprinklers"); S0 = A("run") + .1; pipem = k.mat("pipem", "#3E8FD6", .3, .2, 0, .7); HD = []
    jet, nt_, b_ = new("jetm"); gq = nt_.nodes.new("ShaderNodeNewGeometry"); nq = nz(nt_, gq.outputs["Position"], 5.5, 3, (1, 1, .55), (0, -2.0, -5.0)); b_.inputs["Base Color"].default_value = (.86, .95, 1, 1); b_.inputs["Roughness"].default_value = .15; b_.inputs["Emission Color"].default_value = (.8, .92, 1, 1); b_.inputs["Emission Strength"].default_value = .25; nt_.links.new(mth(nt_, "MULTIPLY", rng(nt_, nq, .47, .53), .85), b_.inputs["Alpha"]); SPEND = 35.2; PEND = 50.6
    for i in range(24):
        a, b = -46 + i * 4, -42 + i * 4; z = .55; pts = [(q, lip(q) + 1.7, z) for q in (a, (a + b) / 2, b)]; PE_ = 41.1 if i in (8, 9, 10, 11) else A("basically") + .02 if 11 < i < 18 else PEND; t = S0 + (SP - .12 - S0) * (23 - i) / 23; o = [k.tube(pts, .17, pipem), k.cyl(.24, .3, pts[2], chrome, .02, 20), k.cyl(.07, .55, (pts[1][0], pts[1][1], z + .35), chrome, .01, 12), k.ball(.15, (pts[1][0], pts[1][1], z + .66), red), k.cyl(.07, 2.2, (pts[1][0], pts[1][1], z - 1.0), steel, .01, 10)]; o[1].rotation_euler[1] = math.pi / 2; g = k.group(o, (0, 0, 0), "pipe"); vis([g], [(t - .3, PE_)]); x.fall(g, t, 7)
        if XA < (a + b) / 2 < XB: g.parent = plug
        if i % 3 == 0: k.sound("metal", t, -5)
        seg = []
        for q in range(34):
            an = RAD(-80 + 160 * hs(q, i)); hp = V((pts[1][0], pts[1][1], z + .7)); u_ = .55 + .65 * hs(q, i, 3); v0 = V((math.sin(an) * 3.3 * u_, (-math.cos(an) * 3.2 - 1.7) * u_, 2.4 + 1.3 * hs(q, i, 5))); pr = hp
            for w in range(1, 12): tt_ = w * .13; nw = hp + v0 * tt_ + V((0, 0, -4.9 * tt_ * tt_)); seg.append((tuple(pr), tuple(nw), .012 + .0035 * w)); pr = nw
        j = beams("jets", seg, jet); j.visible_shadow = False; vis([j], [(SP + .02 * (23 - i), 33.0 if 11 <= i <= 15 else SPEND)]); HD.append(hp)
        if XA < (a + b) / 2 < XB: j.parent = plug
    flash(pipem, SP, SP + .42); k.sound("whoosh", SP, 1); k.sound("splash", SP + .1, -4); b8 = x.sign("800 FEET", 6.0, 1.8, (20, lip(20) + 1.6, .2), 14, 1.1, 1.2, mat=k.mat("board4", "#F4F1E6", .6)); vis([b8], [(A("eight") - .3, 35.2)]); x.fall(b8, A("eight") + .02, 7); k.sound("wood", A("eight"), 2)
    mist(20, lambda r: (lambda a: (a, lip(a) - 2.4, -3.5))(r.uniform(-44, 44)), 1.8, -4, lambda t: .30, [(SP + .1, SPEND)], 9, (1.6, 2.6))

    # ================================================================ 35-47.9 s: cracks, dye, slab on a thread, bolts, cement
    def poly(pts, r, mat, grow=None, name="crack"):
        c = bpy.data.curves.new(name, "CURVE"); c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 2, True; sp = c.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts): p.co = (*q, 1); p.radius = .75 + .6 * hs(q[1], q[2])
        o = bpy.data.objects.new(name, c); S.link(o); c.materials.append(mat)
        if grow: c.bevel_factor_mapping_end = "SPLINE"; k.key(c, "bevel_factor_end", grow[0], 0.0, "LINEAR"); k.key(c, "bevel_factor_end", grow[1], 1.0, "LINEAR"); vis([o], [(grow[0], grow[2])])
        return o
    def jag(pts, n_=5, am=.22, seed=0):
        out = []; r = random.Random(seed)
        for p, q in zip(pts, pts[1:]): out += [V(p).lerp(V(q), i / n_) + (V((0, r.uniform(-am, am), r.uniform(-am, am))) if i else V()) for i in range(n_)]
        return [tuple(q) for q in out + [V(pts[-1])]]
    sec = lambda y, z: (XB - .04, l0 + y, z); CR = [[(5, .2), (4.6, -2), (5.4, -4), (4.2, -6.5), (4.8, -9), (3.6, -11.2), (1.95, -12.6)], [(5.4, -4), (3, -4.9), (1.2, -4.4)], [(4.2, -6.5), (2.4, -7.6), (1.2, -8.0)], [(4.8, -9), (7.5, -10.0), (10, -10.4)], [(4.6, -2), (8, -3.2), (11, -3.0), (13.5, -4.8), (15, -7.8)], [(9.5, .2), (8.8, -1.6), (8, -3.2)], [(11, -3), (11.6, -6.2), (10, -8.8)]]
    CS_ = OPEN[1][0]; PO = A("pour"); DY_ = A("dye"); LK = A("leaks"); DE = OPEN[1][1]
    CK = [poly(jag([sec(*q) for q in c], 5, .2, i), .13 if i == 0 else .09, crackm) for i, c in enumerate(CR)]; vis(CK, [(CS_ - .1, DE)])
    tm_ = [(DY_ - .15, LK - .1), (DY_ + .35, LK - .2), (DY_ + .7, LK), (DY_ + .9, LK + .2), (DY_ + .15, LK + .1), (DY_ + .1, DY_ + .5), (DY_ + .8, LK + .2)]; DYE = [poly(jag([(q[0] - .05, q[1], q[2]) for q in [sec(*w) for w in c]], 5, .2, i), .16 if i == 0 else .115, pink, (*tm_[i], DE), "dye") for i, c in enumerate(CR)]
    topc = [(XB - .5 + q * 1.5, l0 + 5 + .5 * N(q * 2.0, 3), H(XB + q, 5) + .12) for q in range(7)]; tk_ = poly(topc, .13, crackm); vis([tk_], [(35, DE)]); poly(topc[::-1], .15, pink, (PO, PO + .5, DE), "dye")
    fr_ = lambda a, z: (a, (lip(a) - 2.35 - .6 * hs(a) if .0 < a < 25 and z > -10.8 else facey(a, z) - .10), z); FC = [[(7.5, -.6), (6.8, -2.6), (8.2, -4.4), (7.0, -6.8), (7.9, -9.6)], [(6.8, -2.6), (4.6, -4.4), (3.9, -6.6), (2.2, -8.6)], [(8.2, -4.4), (10.6, -5.2), (12.4, -7.6)], [(12.4, -.8), (11.5, -3.0), (10.6, -5.2)], [(14.5, -2), (13.6, -4.2), (12.4, -7.6), (13.3, -9.9)]]
    for i, c in enumerate(FC): vis([poly([(q[0], q[1] - .25, q[2]) for q in jag([fr_(*w) for w in c], 6, .18, 40 + i)], .10, crackm)], [(0, TC - 1.2), (TBACK + .4, 1e9)])
    fface = lambda a, z: fr_(a, z)[1] - .28
    for i, (a, z, ln) in enumerate(((6.8, -2.6, 5.2), (8.2, -4.4, 5.4), (3.9, -6.0, 4.2), (10.6, -5.2, 4.8), (12.4, -7.2, 3.2), (4.9, -4.1, 3.0))): t = LK - .2 + .12 * i; n_ = 9; vis([k.ball(.2, (a, fface(a, z) - .1, z), pink)], [(t, DE + 2)]); poly([(a + .07 * N(i, q * .5), fface(a, z - ln * q / n_) - .14, z - ln * q / n_) for q in range(n_ + 1)], .13, pink, (t, t + .9, 52), "dye"); poly([(a + .35 + .07 * N(i + 9, q * .5), fface(a, z - ln * q / n_) - .12, z - .4 - ln * .6 * q / n_) for q in range(n_ + 1)], .08, pink, (t + .2, t + 1.1, 52), "dye")
    k.sound("splash", PO, -3); k.sound("drip", LK, 3); k.sound("drip", LK + .3, 2); k.sound("drip", LK + .6, 2)
    drum = x.empty("drum", (-5.4, l0 + 6.2, H(-5.4, 6) + 1.5)); dmm = k.mat("drumm", "#F4BC12", .35, .1, 0, .5); x.par([k.cyl(.45, 1.15, (0, 0, .2), dmm, .03)] + [k.cyl(.47, .05, (0, 0, z), dark, .01) for z in (-.15, .2, .55)] + [k.cyl(.40, .02, (0, 0, .785), pink, 0)], drum); vis([drum], [(36.2, DE)]); k.key(drum, "rotation_euler", PO - .35, (0, 0, 0), "SINE"); k.key(drum, "rotation_euler", PO, (1.95, 0, 0), "SINE"); k.key(drum, "rotation_euler", LK, (2.05, 0, 0)); st_ = k.tube([(-5.4, l0 + 5.5, H(-5.4, 6) + 1.5), (-5.4, l0 + 5.15, H(-5.4, 6) + 1.1), (-5.4, l0 + 5.02, H(-5.4, 6) + .1)], .16, pink); vis([st_], [(PO, LK + .2)]); flash(dmm, DY_, DY_ + .4)
    # the slab
    SX = -4.85; pv = V((SX, lip(SX) - .55, -8.9)); sg = x.empty("leaner", tuple(pv)); ss = slabm((6.2, 1.9, 8.1), 200, blockm, .22); ss.parent = sg; ss.location = (0, -.55, 4.15); HG, TH, BO = A("hanging"), A("thread"), A("bolts")
    bake(sg, "rotation_euler", lambda t: (0 if t < HG - .25 else RAD(15.5) * x.ease((t - HG + .25) / .4) * (1 + .16 * math.sin((t - HG) * 5) * math.exp(-.35 * max(0, t - HG))) if t < BO + .1 else RAD(15.5) * (1 - x.ease((t - BO - .1) / .35)), 0, 0)); k.sound("rock", HG - .2, 4); k.sound("squeal", TH, -4); k.sound("impact", BO + .42, 3); debris(HG - .1, (SX, lip(SX) - 2, -2), 14, 2, 2, (.07, .25), -30)
    nail = k.group([k.cyl(.10, .9, (0, 0, .35), steel, .01, 14), k.cyl(.26, .09, (0, 0, .82), steel, .02, 18)], (SX + .6, lip(SX) + 2.2, .2), "nail"); eye = V((.6, -.4, 8.2)); thr = []
    for i in range(6):                                   # the thread: six short pieces from the nail to the slab
        o = k.cyl(.035, 1, (0, 0, 0), k.mat("thread", "#E3231B", .6), 0, 10); thr.append(o)
        def ends(t, i=i): r_ = Matrix.Translation(pv) @ Matrix.Rotation((RAD(15.5) * (1 + .16 * math.sin((t - HG) * 5) * math.exp(-.35 * max(0, t - HG))) if t < BO + .1 else 0), 4, "X"); e = r_ @ eye; a_ = V((SX + .6, lip(SX) + 2.2, .85)); return a_.lerp(e, i / 6) - V((0, 0, .12 * math.sin(math.pi * i / 6))), a_.lerp(e, (i + 1) / 6) - V((0, 0, .12 * math.sin(math.pi * (i + 1) / 6)))
        bake(o, "location", lambda t, e=ends: tuple((e(t)[0] + e(t)[1]) / 2), t0=HG, t1=BO + .3); bake(o, "rotation_euler", lambda t, e=ends: tuple((e(t)[1] - e(t)[0]).to_track_quat("Z", "Y").to_euler()), t0=HG, t1=BO + .3); bake(o, "scale", lambda t, e=ends: (1, 1, (e(t)[1] - e(t)[0]).length), t0=HG, t1=BO + .3)
    bow = k.ball(.13, (0, 0, 0), k.mats["thread"]); bow.parent = sg; bow.location = tuple(eye); vis(thr + [nail, bow], [(HG, BO + .25)])
    # platform, drill
    pf = x.empty("platform", (SX + 4.6, lip(SX) - 4.6, -7.0)); x.par([boxes("planks", [((0, q * .36, 0), (4.4, .33, .1)) for q in range(-2, 3)], wood, .01), beams("prail", [((s * 2.1, .85, 0), (s * 2.1, .85, 1.1), .06) for s in (-1, 1)] + [((-2.1, -.85, 1.1), (2.1, -.85, 1.1), .06)] + [((s * 2.1, -.85, 0), (s * 2.1, -.85, 1.1), .06) for s in (-1, 1)], dark), beams("pcable", [((s * 1.9, 0, 0), (s * 1.9, 3.4, 8.2), .05) for s in (-1, 1)], rope)], pf); DRL = A("drill"); vis([pf], [(DRL - .5, 50.4)])
    dl = x.empty("drillm", (SX + 4.1, lip(SX) - 3.9, -5.95)); bit = k.cyl(.055, 1.7, (0, 1.05, 0), steel, .01, 12); bit.rotation_euler[0] = math.pi / 2; bd = k.cyl(.17, .75, (0, -.15, 0), yel, .03, 20); bd.rotation_euler[0] = math.pi / 2; x.par([bit, bd, k.box((.62, .09, .09), (0, -.42, 0), dark, .02), k.tube([(0, -.5, -.05), (.3, -.9, -.9), (1.4, -.8, -1.0), (2, .6, -.9)], .05, k.mat("hose", "#C8501E", .5))], dl); bake(dl, "location", lambda t: (SX + 4.1 + .02 * math.sin(t * 190), lip(SX) - 3.9 + .55 * x.ease((t - DRL) / .9) + .03 * math.sin(t * 150), -5.95), t0=DRL - .5, t1=50.4); vis([dl], [(DRL - .5, 50.4)]); k.sound("engine", DRL, 1); k.sound("squeal", DRL + .1, -5); [k.dust(DRL + .12 * i, (SX + 4.1, lip(SX) - 1.9, -5.9), .55, "#D8D0C2", 5) for i in range(12)]
    silver = k.mat("silver", "#E4E8EB", .30, .25, 0, .6); boltm = k.mat("boltm", "#D5DADE", .28, .35, 0, .5); BK = []
    for i, z in enumerate((-2.1, -4.7, -7.2)):           # seen in the cut face
        o = k.cyl(.17, 13.5, (XB - .16, l0 + 4.3, z), boltm, .01, 18); o.rotation_euler[0] = math.pi / 2; n_ = boxes("plate", [((XB - .16, l0 - 2.45, z), (.9, .14, .9)), ((XB - .16, l0 - 2.65, z), (.42, .3, .42))], boltm, .03); t = BO + .02 + .14 * i
        for q in (o, n_): vis([q], [(t - .22, DE)]); p = tuple(q.location); k.key(q, "location", t - .22, (p[0], p[1] - 15, p[2]), "QUAD", "EASE_IN"); k.key(q, "location", t, (p[0], p[1] + .15, p[2])); k.key(q, "location", t + .08, p)
        k.sound("metal", t, 4); CE = A("cement"); g_ = poly([(XB - .10, l0 - 2.2 + q * 1.0, z) for q in range(14)], .40, grout, (CE - .45 + .1 * i, CE + .25 + .1 * i, DE), "grout"); BK.append(o)
    for i in range(3):
        for j in range(3):
            a, z = SX + (-1.9, .2, 2.1)[i], (-2.1, -4.7, -7.2)[j]; n_ = boxes("plate", [((a, lip(SX) - 2.22, z), (.9, .16, .9)), ((a, lip(SX) - 2.5, z), (.42, .42, .42)), ((a, lip(SX) - 2.8, z), (.2, .5, .2))], boltm, .03); t = BO - .05 + .06 * (i + 3 * j); vis([n_], [(t - .2, TC - 1.2), (TBACK + .4, 1e9)]); k.key(n_, "location", t - .2, (0, -12, 0), "QUAD", "EASE_IN"); k.key(n_, "location", t, (0, 0, 0))
    flash(boltm, BO + .02, BO + .5); gr2 = poly(jag([(XB - .10, *sec(*w)[1:]) for w in CR[0]], 5, .2, 0), .24, grout, (CE - .2, CE + .55, DE), "grout"); k.sound("dirt", CE - .2, 3); k.sound("splash", CE, -3)
    vis([poly([(XB - .8, l0 + 4.9, 3.4), (XB - .5, l0 + 5.0, 2.0), (XB - .2, l0 + 5.0, .3)], .28, k.mat("chose", "#2C2F33", .6))], [(A("pack") - .1, DE)])
    # the giant stapler
    SB = A("basically"); ST = A("stapled"); stz = H(9, 2.5); sr = k.mat("stapler", "#D31F1B", .18, 0, 0, 1); sgp = x.empty("staplerg", (13.5, lip(9) + 2.6, stz + .25)); x.par([x.side("sbase", [(-8.2, 0), (-8.2, .55), (3.6, .55), (4.4, 1.9), (4.9, 1.9), (4.9, 0)], -1.15, 1.15, k.mat("sbase", "#23262A", .35, .2, 0, .5), .1), k.box((1.5, 1.5, .12), (-7.2, 0, .62), chrome, .03)], sgp); arm_ = x.empty("sarm", (4.2, 0, 1.75), sgp); x.par([x.side("sarmm", [(-12.6, -.75), (-12.7, .55), (-12.0, 1.25), (-4, 1.9), (.5, 1.5), (.75, .2), (.3, -.5), (-11.3, -.75)], -1.25, 1.25, sr, .22), x.side("smag", [(-12.35, -1.15), (-12.35, -.7), (.1, -.7), (.1, -1.0)], -.75, .75, chrome, .05)], arm_); HITS = [ST, ST + .42, A("Niagara", 4), A("Falls", 5)]
    def arma(t):
        v = RAD(27)
        for h_ in HITS:
            if h_ - .13 <= t < h_: v = RAD(27) * (1 - (t - h_ + .13) / .13)
            elif h_ <= t < h_ + .24: v = RAD(27) * x.ease((t - h_ - .04) / .2)
        return v
    bake(arm_, "rotation_euler", lambda t: (0, arma(t), 0), t0=47.9, t1=51.5); vis([sgp], [(SB - .35, 51.6)]); x.fall(sgp, SB + .02, 12); k.sound("impact", SB, 3); k.dust(SB, (9, lip(9) + 1.5, stz), 2.5)
    for h_ in HITS: k.sound("metal", h_, 5); k.sound("impact", h_, 2)
    for i, (a, z, ro) in enumerate(((3.6, -3.0, .2), (7.6, -5.4, -.3), (11.9, -3.6, .1), (15.5, -6.6, .5), (5.6, -8.4, -.1), (19.5, -3.4, -.2), (-4.9, -5.9, .12), (11.0, -9.0, .3))):
        st__ = beams("staple", [((-2.0, 0, 0), (2.0, 0, 0), .46), ((-1.8, -.0, 0), (-1.8, 2.0, 0), .44), ((1.8, 0, 0), (1.8, 2.0, 0), .44)], silver, .09); st__.location = (a, lip(a) - (2.85 if a > 0 else 2.55), z); st__.rotation_euler[1] = ro; t = HITS[min(3, i // 2)] + .05 * (i % 2); x.slide(st__, t, (0, -9, 0), .2); vis([st__], [(t - .2, TC - 1.2), (TBACK + .4, 1e9)]); k.dust(t, (a, lip(a) - 2.4, z), .9, "#CFC6B8", 6)

    # ================================================================ 50.8-60 s: the ugly pile, ten stories, the twist
    T2, W2_, P2 = truckat("truck2", blue, (BX - 1.0, BY - 2.6, PAD + .55), 180); load(T2, 6, 0, 0, 5); load(T2, 9, 52.9, 53.6, 9); vis([T2], [(50.3, 66.9)]); AR = A("haul", 2) - .05; bake(T2, "location", lambda t: (BX - 1.0 + 26 * (1 - x.ease((t - AR + 1.1) / 1.1)) if t < 60 else BX - 1 - 60 * x.ease((t - 64.7) / 2.2), BY - 5.2, PAD), t0=50.2, t1=67.2); k.sound("engine", 50.7, 2)
    for o in P1: pass
    fly_ = [(R.uniform(-9, 5), R.uniform(-14, -9), R.uniform(-16, -12)) for _ in range(20)]
    for i, p in enumerate(fly_): o = k.ball(.07, p, black); w1, w2 = R.uniform(4, 8), R.uniform(3, 7); bake(o, "location", lambda t, p=p, w1=w1, w2=w2: (p[0] + 1.1 * math.sin(w1 * t), p[1] + .7 * math.cos(w2 * t), p[2] + .8 * math.sin(w2 * t + 1)), t0=51.5, t1=54); vis([o], [(51.6, 54)])
    TN = A("ten"); BXX, BYY = -33.0, -24.0; fl_h = 1.34; z0 = PAD - .2; towerp = [k.mat("bld1", "#C98F62", .8), cream, glass, k.mat("bld2", "#A85F45", .8)]
    for i in range(10): o = boxes("storey", [((0, 0, .6), (7.0, 5.4, 1.2), 3 if i % 2 else 0), ((0, 0, 1.27), (7.4, 5.8, .14), 1)] + [((-2.7 + q * 1.35, s * 2.71, .62), (.8, .06, .72), 2) for q in range(5) for s in (-1, 1)] + [((s * 3.51, -1.7 + q * 1.7, .62), (.06, .9, .72), 2) for q in range(3) for s in (-1, 1)], towerp, .02); o.location = (BXX, BYY, z0 + i * fl_h); t = A("spots") + .1 + i * .115; vis([o], [(t - .28, TOFF + .1)]); x.fall(o, t, 9, .28, .06); k.sound("thud", t, -1)
    fb = k.box((8.2, 6.6, 4.0), (BXX, BYY, z0 - 2.0), conc, .05); vis([fb], [(A("spots") - .2, TOFF + .1)]); x.fall(fb, A("spots"), 8); rf = boxes("roof", [((0, 0, .5), (2.2, 2, 1.0), 1), ((2.2, 1, .4), (1, 1, .8), 1)], towerp, .03); rf.location = (BXX, BYY, z0 + 10 * fl_h); vis([rf], [(TN, TOFF + .1)]); x.fall(rf, TN + .38, 6); b10 = x.sign("10 STORIES", 7.2, 1.9, (BXX, BYY - 3.6, z0 + 10 * fl_h - 3.3), 0, 1.15, 0, mat=k.mat("board5", "#F4F1E6", .6)); vis([b10], [(TN - .3, TOFF + .1)]); x.fall(b10, TN + .05, 8); flash(k.mats["board5"], TN + .1, TN + .55); k.sound("impact", TN + .05, 3)
    HU = A("up", 1); debris(TU + .1, (9, -12, -17), 20, 3, 4, (.1, .4), lambda a, b: Zm(a, max(0, -b)) + .2); debris(TU + .2, (4, lip(4) - 2.5, -4), 14, 2, 1, (.08, .3)); k.sound("rock", TU, 4); k.sound("thunder", TU + .1, 0); [k.dust(TU + .1 * i, (2 + 3 * i, lip(2) - 4, -4 - 2 * i), 1.3, "#B9AC99", 6) for i in range(5)]
    am_ = k.mat("arrow", "#F2B010", .4, 0, 0, .3, .2); HO = A("holding"); arr = x.side("arrowm", [(-.55, 0), (.55, 0), (.55, 3.2), (1.35, 3.2), (0, 5.0), (-1.35, 3.2), (-.55, 3.2)], -.25, .25, am_, .05); arr.rotation_euler[2] = RAD(-90); arr.location = (XB - .9, l0 + 1.3, -14.6); vis([arr], [(HO - .05, TOFF)]); k.key(arr, "scale", HO - .05, (.05,) * 3, "CUBIC", "EASE_OUT"); k.key(arr, "scale", HO + .2, (1.15,) * 3); k.key(arr, "scale", HO + .3, (1,) * 3); bake(arr, "location", lambda t: (XB - .9, l0 + 1.3, -14.6 + .45 * abs(math.sin((t - HO) * 5))), t0=HO, t1=TOFF); k.sound("pop", HO, 3); k.sound("thud", HU, 3)
    wl = A("down", 2); k.sound("thunder", A("even"), 3); k.sound("crash", A("even") + .15, 4); k.sound("rock", A("even") + .2, 5); k.sound("impact", wl - .2, 5); k.sound("rock", wl, 4)
    for i in range(12): k.dust(A("even") + .25 + .09 * i, (R.uniform(0, 24), lip(8) - R.uniform(3, 12), R.uniform(-22, -10)), 3.0, "#B9AC99", 8)
    for i in range(54): a = R.uniform(-1, 25); z = R.uniform(-17, -1); t = A("even") + .12 + R.uniform(0, .8); o = stone(R.uniform(.3, 1.3), (0, 0, 0), blockm); x.throw(o, t, (a, lip(a) + .2, z), (R.uniform(-2, 2), R.uniform(-8, -3), R.uniform(-2, 2)), PAD + .4, (5, 3, 4), 1.3, 14, .3); vis([o], [(t, TBACK + .1)])
    TL = A("talus"); flash(boulder, TL, TL + .5); bt2 = x.sign("TALUS", 7.0, 2.6, (1.0, -19.4, PAD - .1), 0, 1.6, 1.9, mat=k.mat("board7", "#F4F1E6", .6)); vis([bt2], [(TL - .3, 68)]); x.fall(bt2, TL, 9); k.sound("impact", TL, 3)
    FR = A("free"); tag = x.sign("FREE!", 4.6, 1.9, (XB - 1.6, l0 - 6.0, -13.6), -58, 1.3, 0, mat=k.mat("tagm", "#F2B010", .45)); vis([tag], [(FR - .3, 66.1)]); x.fall(tag, FR, 7); k.sound("pop", FR, 3); k.sound("wood", FR, 2)
    LV = A("alone"); ko = x.sign("LEAVE IT ALONE", 7.2, 1.9, (-1.0, -19.6, PAD - .1), 0, .92, 2.0, mat=k.mat("board8", "#F4F1E6", .6)); vis([ko], [(LV - .3, 79.3)]); vis([bt2], [(TL - .3, LV - .3)]); x.fall(ko, LV, 9); k.sound("wood", LV, 4); k.sound("impact", LV, 1)

    # ================================================================ 67.6-74 s: the river comes back
    RV = A("river", 2); dgt = [(69.9, 4.6, 3.0, 20, 0), (DIGA, 5.2, .4, 15, 0), (DIGA + .25, 4.2, -.5, 62, 0), (DIGA + .5, 4.0, 3.0, 88, 40), (DIGA + .62, 5.0, 3.0, 10, 60), (DIGA + .8, 5.4, .0, 15, 0), (BRK - .05, 4.2, -.9, 66, 0), (BRK + .25, 3.9, 3.2, 88, -20), (74.5, 3.6, 3.6, 88, -30)]
    E2, B2 = digger("digger2", (23.0, DY, TOP_ - .08), 0, dgt, [(67.0, 76.0)]); k.move(E2, [(67.0, (40, DY, TOP_ - .08)), (69.8, (23.0, DY, TOP_ - .08)), (BRK - .05, (23.0, DY, TOP_ - .08)), (BRK + .9, (31, DY, TOP_ - .08))]); k.sound("engine", 69.9, 1); k.sound("engine", DIGA, 2); k.sound("dirt", DIGA + .2, 4); k.sound("rock", DIGA + .6, 3); [debris(t, (16, DY - 1, TOP_), 14, 4, 5, (.1, .4), lambda a, b: -1, damrock) for t in (DIGA + .25, DIGA + .8)]
    for i in range(7):                                   # leaks squirt through the dam
        a = -12 + i * 5.2; t = A("catch") + .35 + i * .22; h_ = V((a, DY - 4.4, .1)); sg_ = []; pr = h_
        for q in range(3):
            pr = h_; v0 = V((R.uniform(-.8, .8), -4.6 - q * .7, 1.5 + .5 * q))
            for w in range(1, 10): tt_ = w * .09; nw = h_ + v0 * tt_ + V((0, 0, -4.9 * tt_ * tt_)); sg_.append((tuple(pr), tuple(nw), .09 + .012 * w)); pr = nw
        o = beams("leak", sg_, jet); o.visible_shadow = False; vis([o], [(t, BRK + .2)]); k.sound("splash", t, -6)
    tng = []; tw_ = 40                               # the flood: a tongue of white water that runs down the dry bed
    for j in range(46):
        v = -1.5 + j; c_ = 12 * max(0, v / 42); w_ = 8.5 + 37 * (1 - v / 43.5) ** .8
        for i in range(tw_ + 1): u = i / tw_ * 2 - 1; e_ = smooth(1, .72, abs(u)) * smooth(-1.5, 2.5, v); tng.append((c_ + u * w_, v, -1.9 + 1.75 * e_ + .55 * e_ * N(c_ + u * w_ * .7, v * .7, 3)))
    tg = k.add("tongue", tng, [(j * 41 + i, j * 41 + i + 1, j * 41 + 42 + i, j * 41 + 41 + i) for j in range(45) for i in range(tw_)], wm, True); waves(tg, 1.0); k.key(tg, "location", BRK - .05, (0, 47, 0), "QUAD", "EASE_IN_OUT"); k.key(tg, "location", BRK + 1.0, (0, 0, 0)); vis([tg], [(BRK - .03, TR + 1.5)])
    k.sound("splash", BRK, 6); k.sound("thunder", BRK, 3); k.sound("crash", BRK + .05, 1); k.sound("whoosh", BRK + .2, 2)
    for i in range(16): u = i / 15; t = BRK + .05 + 1.0 * u; yy = DY - 5 - u * (DY - 5); [splash(t, (12 + q * (4 + 16 * u), yy, -.6), 2.6, 7, (0, -6, 1), False) for q in (-1, 0, 1)]
    mist(14, lambda r: (r.uniform(-2, 24), r.uniform(20, 38), 0), 3.0, 4, lambda t: .22, [(BRK + .1, 75.5)], 21, (1.0, 1.8)); k.sound("splash", TR + 1.3, 6); k.sound("thunder", TR + 1.35, 3); [splash(TR + 1.25 + .02 * i, (-40 + i * 7, lip(-40 + i * 7) - 2, -1.5), 2.6, 8, (0, -6, 0), False) for i in range(12)]

    # ================================================================ 74-83 s: congrats, five months, 1969
    rb = []
    for i, c in enumerate(("#FF3B30", "#FF9F1C", "#FFE14D", "#3DDC68", "#2F9BFF", "#8B4DFF")):
        m = k.mat(f"rain{i}", c, .6, 0, 0, 0, .9); m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = .0; k.key(m.node_tree.nodes["Principled BSDF"].inputs["Alpha"], "default_value", A("congrats") - .1, 0.0); k.key(m.node_tree.nodes["Principled BSDF"].inputs["Alpha"], "default_value", A("congrats") + .7, .26)
        r0 = 30 - i * .85; P_ = [(18 + (r0 - q) * math.cos(w / 60 * math.pi), -14, POOL + 2 + (r0 - q) * math.sin(w / 60 * math.pi)) for w in range(61) for q in (0, .87)]; o = k.add("rainbow", P_, [(2 * w, 2 * w + 1, 2 * w + 3, 2 * w + 2) for w in range(60)], m); o.visible_shadow = False; rb.append(o)
    vis(rb, [(A("congrats") - .1, 1e9)]); FV_ = A("five"); CXX = -57.5
    for i, mo in enumerate(("JUN", "JUL", "AUG", "SEP", "OCT")): a = CXX - 3.9 + i * 1.95; b = x.sign(mo, 1.75, 1.5, (a, lip(a) + 4.0, H(a, 4)), 0, .62, 2.35, mat=k.mat("calm", "#F7F4EA", .6), ink=k.mat("calink", "#C8201A", .5)); t = FV_ - .15 + i * .16; vis([b], [(t - .3, 1e9)]); x.fall(b, t, 5); k.sound("wood", t, 1)
    flash(k.mats["calm"], FV_ + .55, FV_ + .95); Y9 = A("1969") + .05; wg = k.mat("wagon", "#2E8C87", .2, .1, 0, 1); W9 = x.empty("wagon", (-63.0, lip(-62) + 9.2, H(-62, 9.2))); wd = k.tex("wood_planks", .9, tint=(1.1, .72, .42)); x.par([x.side("wbody", [(-2.9, .45), (-2.95, 1.05), (-2.6, 1.15), (1.5, 1.15), (2.75, 1.0), (2.9, .8), (2.9, .45)], -.98, .98, wg, .07), x.side("wcab", [(-2.75, 1.1), (-2.45, 1.75), (.35, 1.8), (1.25, 1.12)], -.88, .88, wg, .05), boxes("wglass", [((-1.95, s * .89, 1.45), (.8, .03, .42)) for s in (-1, 1)] + [((-.95, s * .89, 1.45), (.9, .03, .44)) for s in (-1, 1)] + [((.05, s * .89, 1.43), (.8, .03, .40)) for s in (-1, 1)], glass, .01), boxes("wwood", [((-.6, s * .99, .80), (4.2, .02, .36)) for s in (-1, 1)], wd), boxes("wtrim", [((2.95, 0, .52), (.14, 2.0, .16)), ((-3.0, 0, .52), (.14, 2.0, .16)), ((2.92, 0, .84), (.05, 1.3, .22)), ((-1.0, 0, 1.92), (2.4, 1.5, .05))], chrome, .02)] + [k.ball(.14, (2.90, s * .78, .84), lamp) for s in (-1, 1)] + [wheel(.38, .24, None, (c, s * .9, .38)) for c in (-1.85, 1.85) for s in (-1, 1)], W9); W9.rotation_euler[2] = RAD(-24); vis([W9], [(74, 1e9)]); k.key(W9, "location", 76.6, (-84, lip(-62) + 12, H(-62, 9.2)), "SINE", "EASE_OUT"); k.key(W9, "location", 78.1, (-58.4, lip(-58) + 5.6, H(-58, 5.6))); k.sound("car", 76.9, -2)
    b9 = x.sign("1969", 5.2, 2.0, (-57.0, lip(-57) + 10.5, H(-57, 10.5)), 0, 1.55, 4.6, mat=k.mat("board9", "#F4F1E6", .6)); vis([b9], [(Y9 - .3, 1e9)]); x.fall(b9, Y9, 8); k.sound("impact", Y9, 3); k.sound("wood", Y9 + .02, 3)
    NT = A("not"); dn = x.sign("DO NOT TOUCH", 7.2, 2.0, (-1.0, -19.6, PAD - .1), 0, 1.0, 2.0, mat=k.mat("board10", "#F4F1E6", .6), ink=k.mat("redink", "#C8201A", .5)); vis([dn], [(79.3, 1e9)]); flash(k.mats["board10"], NT, A("touching", end=True)); k.sound("pop", NT, 2); k.sound("thud", A("touching") + .25, 2)

    # ================================================================ the builder
    J = k.builder((8.6, -28.4, PAD), 20); st = lambda t, loc, rot, **p: x.stand(J, t, loc, rot, **p); g_ = lambda a, v: (a, lip(a) + v, H(a, v) + .02)
    st(0, (2.5, -29.3, PAD), -12, **x.HEAD); k.pose(J, 1.2, .25, **x.REST); k.pose(J, 1.9, .25, armR=(-120, -30), elbowR=-10, head=(-5, -25)); k.pose(J, 2.9, .25, armR=(-165, -14), elbowR=-5, armL=(-20, 20)); k.pose(J, A("rocks"), .25, armR=(-165, -20), armL=(-165, 20)); k.pose(J, BT + .2, .2, armR=(0, -9), armL=(0, 9), head=(-28, 0)); k.pose(J, HIT - .1, .12, **x.HEAD); k.key(J["root"], "location", HIT, (2.5, -29.3, PAD), "QUAD", "EASE_OUT"); k.key(J["root"], "location", HIT + .14, (2.1, -30.0, PAD + .9), "QUAD", "EASE_IN"); k.key(J["root"], "location", HIT + .3, (1.7, -30.4, PAD))
    st(6.66, (VX, VY - 1.95, VZ + .02), 180, armR=(-95, -24), armL=(-95, 24), elbowR=-25, elbowL=-25); [k.pose(J, 6.95 + i * .24, .22, armR=(-95 - (22 if i % 2 else -10), -28), armL=(-95 - (-10 if i % 2 else 22), 28), body=(6, 12 if i % 2 else -12)) for i in range(5)]; k.pose(J, POP + .05, .15, **x.HEAD); k.pose(J, POP + .1, .2, body=(-22, 0))
    st(8.75, (-50.5, DY - 3, H(-50.5, 42)), 60, armR=(-165, -20)); x.wave(J, 9.0, 12, .3); st(13.1, (-2.5, DY - 1.2, TOP_ + .05), 0, **x.CHEER); st(14.2, (-3, -27, PAD), 200, head=(-20, 0)); st(19.9, (5, -28, PAD), 200, armR=(-140, -40), elbowR=-80, head=(-25, 0))
    st(23.0, g_(-6.6, 3.2), 35, armR=(-90, -20), elbowR=-60); [k.pose(J, 23.4 + i * .2, .18, kneeL=40 if i % 2 else 0, legL=-40 if i % 2 else 0) for i in range(6)]; k.pose(J, TD + .7, .2, armR=(0, -9), body=(18, 0), head=(20, 0)); k.pose(J, FP + .1, .2, **x.HEAD)
    WX = 10.0; st(28.4, g_(WX, .75), 0, armR=(-62, -6), elbowR=-25, armL=(-58, -14), elbowL=-30, body=(8, 0)); can = k.model("watering_can_metal_01", (0, 0, 0), 0, 2.0); can.location = (WX - .05, lip(WX) + .02, H(WX, .75) + 1.12); can.rotation_euler = (RAD(28), 0, 0); vis([can], [(28.4, 35.25)]); WT = A("watering")
    st(35.5, g_(-5.4, 7.1), 0, armR=(-70, -10), armL=(-70, 10), elbowR=-20, elbowL=-20); k.pose(J, PO - .3, .3, armR=(-95, -10), armL=(-95, 10)); k.pose(J, DY_ + .2, .25, body=(16, 0), head=(18, 0))
    st(41.0, g_(-.6, 1.4), 40, head=(12, 20)); k.pose(J, HG, .25, body=(14, 20), head=(20, 20)); k.pose(J, TH - .05, .2, armR=(-120, -10), elbowR=-125, armL=(-120, 10), elbowL=-125); st(44.3, (SX + 4.1, lip(SX) - 4.85, -6.93), 180, armR=(-80, -14), armL=(-80, 14), elbowR=-18, elbowL=-18, body=(8, 0)); st(47.95, g_(19.6, 1.6), -20); k.pose(J, ST, .15, **x.CHEER); k.pose(J, ST + .6, .2, **x.REST); k.pose(J, A("Falls", 5) - .1, .15, **x.CHEER)
    st(50.55, (10.2, -28.0, PAD), 15, armR=(-165, -18)); k.pose(J, 52.0, .25, armR=(-100, -60), head=(0, -30)); k.pose(J, 55.9, .2, **x.REST); k.pose(J, TU, .15, **x.HEAD); k.pose(J, 57.6, .2, armR=(-70, -20), armL=(-70, 20)); st(60.1, (17.5, -31.0, PAD), 20, armR=(-160, -15)); k.pose(J, A("even"), .15, **x.HEAD); k.walk(J, A("even") + .25, TBACK - .05, (17.5, -31.0, PAD), (24.5, -33, PAD - .1)); st(TBACK + .2, (10.0, -28, PAD), 10, **x.CHEER); k.pose(J, TL + .5, .25, **x.REST)
    k.pose(J, 65.9, .1, armR=(-60, -20), elbowR=-60, armL=(-60, 20), elbowL=-60); k.walk(J, 66.1, 67.5, (3.4, -20.6, PAD), (4.6, -27.0, PAD), .38)
    st(67.62, (4.0, DY - .8, TOP_ + .05), 10, head=(0, -30)); k.pose(J, 68.6, .25, **x.HEAD); k.pose(J, 69.9, .25, armR=(-100, -50), elbowR=0, armL=(0, 9), elbowL=0); k.walk(J, BRK, BRK + 1.35, (2.0, DY - .5, TOP_ + .05), (-13, DY + .2, TOP_ + .05), .5)
    st(74.0, (8.4, -28.2, PAD), 15, **x.CHEER); [k.pose(J, 74.3 + i * .35, .3, armR=(-165, -36 if i % 2 else -10), armL=(-165, 36 if i % 2 else 10), kneeL=35 if i % 2 else 0, legL=-30 if i % 2 else 0) for i in range(6)]
    st(76.5, g_(CXX + 4.8, 2.6), 20, armR=(-100, 20), elbowR=-20); st(79.5, (4.9, -20.9, PAD), 168, armR=(-30, -9)); k.pose(J, NT - .25, .3, armR=(-95, -6), elbowR=0, body=(14, 0)); k.pose(J, A("touching") + .25, .1, armR=(-150, -50), elbowR=-60, body=(-14, 0)); k.pose(J, 81.9, .25, **x.CHEER)
    # water from the can
    sp0 = V((WX - .05, lip(WX) - .80, H(WX, .75) + 1.22)); sgw = []
    for q in range(34):
        h_ = sp0 + V((.05 * math.cos(q), 0, .05 * math.sin(q))); pr = h_; v0 = V((.55 * math.cos(q * 2.4) * hs(q), -1.6 + .5 * math.sin(q * 2.4) * hs(q, 2), .5))
        for w in range(1, 13): tt_ = w * .08; nw = h_ + v0 * tt_ + V((0, 0, -4.9 * tt_ * tt_)); sgw.append((tuple(pr), tuple(nw), .016)); pr = nw
    cw_ = beams("canwater", sgw, jet); cw_.visible_shadow = False; vis([cw_], [(33.4, 35.25)]); k.sound("splash", WT, -5); k.sound("drip", WT + .2, 2)

    # ================================================================ the flight
    k.fly([
        (0.0, (5.0, -34.6, -21.4), (.9, -20, -16.6), 24, "cut", 34),
        (0.85, (-6.0, -32.0, -18.6), (4.6, -22.5, -20.4), 25, 1.3, 27),
        (2.3, (10.5, -32.0, -16.4), (4.8, -22.5, -20.4), 26, 1.2, 14),
        (3.75, (13.5, -16.0, -6.0), (3.6, -3.0, -3.8), 24, .95, -5),
        (4.5, (11.5, -36.0, -18.0), lambda t: chpos(min(t, HIT + .1)) + V((0, 0, .6)), 24, .92, 5),
        (5.85, (-4.0, -33.5, -18.6), (4.0, -23.5, -21.4), 27, .85, 5),
        (6.3, (-56.0, -12.5, 4.8), (-49.6, 2.2, 1.3), 24, .95, -4),
        (7.85, (-45.0, -21.0, -.5), (-43.5, 1.0, -2.2), 24, .9, -4),
        (8.7, (-52.0, 8.0, 21.0), (-22.0, DY, -1.0), 24, 1.2, 6),
        (10.15, (-32.0, 23.0, 7.0), (-17.0, DY, 1.4), 25, 1.1, 6),
        (11.9, (16.0, 9.0, 21.0), (4.0, DY, .5), 24, 1.25, -7),
        (14.0, (30.0, -24.0, 50.0), (52.0, 52.0, 0), 24, 1.3, 7),
        (15.45, (112.0, -32.0, -3.0), (116.0, 24.0, -8.0), 24, 1.3, 7),
        (17.1, (26.0, -43.0, -6.0), (2.0, 0, -9.5), 24, 1.35, -7),
        (18.5, (-4.9, -8.6, -10.9), (-3.4, -3.8, -9.4), 36, 1.1, 6),
        (19.75, (26.0, -45.0, -12.5), (0, 0, -9.8), 24, 1.3, -7),
        (21.35, (17.5, -23.0, -15.0), (13.5, -1.0, -6.8), 24, 1.1, 7),
        (22.95, (-27.0, -18.0, -4.5), (-8.0, 5.0, -8.0), 24, 1.2, 7),
        (24.45, (-22.5, -7.0, -13.0), (-8.0, 4.5, -13.6), 25, 1.0, 7),
        (26.2, (-16.5, -12.5, -17.5), (-6.5, 0.5, -12.6), 25, 1.1, 6),
        (28.0, (29.0, -13.0, 5.0), (15.0, 1.0, .2), 24, 1.3, 7),
        (31.0, (-32.0, -42.0, -7.0), (0, 0, -9.5), 24, 1.35, 7),
        (33.1, (12.7, -4.3, 1.9), (9.85, -.3, .55), 29, 1.3, -7),
        (35.1, (1.5, -14.5, -7.0), (7.6, -1.0, -5.0), 25, 1.1, 7),
        (36.25, (-23.5, -8.5, -3.0), (-8.0, 6.0, -5.6), 25, 1.15, 7),
        (37.55, (-14.0, -5.2, 5.2), (-5.9, 5.2, .5), 25, 1.0, 7),
        (38.85, (-20.5, -4.0, -5.5), lambda t: V((-8.0, 4.5, -3.5 - 6.0 * smooth(38.9, 40.4, t))), 25, 1.0, 7),
        (40.2, (-1.5, -15.5, -9.0), (7.0, -1.0, -6.2), 25, 1.0, 6),
        (41.35, (5.5, -14.5, -2.6), (-4.0, -1.0, -4.0), 24, 1.2, -7),
        (43.15, (-8.6, -4.6, 2.5), (-4.3, -.2, .15), 28, 1.05, 6),
        (44.3, (7.5, -11.0, -4.8), (-1.5, -3.0, -5.8), 25, 1.1, 7),
        (45.5, (-20.5, -12.0, -5.0), (-7.4, 2.0, -5.2), 25, 1.1, 7),
        (47.95, (4.0, -16.5, 4.2), (10.0, 1.5, 2.4), 24, 1.2, 7),
        (49.45, (17.0, -21.0, .5), (9.0, 0, -2.4), 24, 1.2, 7),
        (50.85, (19.5, -39.0, -17.0), (4.0, -18.0, -18.6), 24, 1.25, 7),
        (53.6, (-44.0, -45.0, -19.5), (-30.0, -18.0, -14.2), 24, 1.25, 6),
        (56.1, (19.5, -34.0, -18.0), (8.5, -12.0, -15.6), 24, 1.35, 7),
        (57.55, (-26.0, -19.5, -10.5), (-7.6, -1.0, -13.0), 24, 1.25, 7),
        (59.95, (-13.0, -38.0, -13.5), (7.0, -3.0, -11.0), 24, 1.3, 7),
        (61.55, (27.0, -39.0, -19.0), (9.0, -6.0, -11.5), 24, 1.2, 4),
        (63.0, (-12.5, -38.5, -17.0), (-2.0, -12.0, -16.4), 24, 1.2, 7),
        (64.35, (-25.0, -21.0, -12.0), (-8.0, -3.0, -14.4), 24, 1.1, 7),
        (66.1, (9.0, -35.0, -19.0), (.5, -20.0, -19.8), 25, 1.25, -7),
        (67.35, (-12.0, 19.0, 9.5), (7.0, DY + 2, .2), 24, (2.0, 13), 7),
        (69.6, (4.0, 26.0, 4.6), (16.0, DY, 1.2), 24, 1.2, 7),
        (72.0, (-6.0, 6.0, 9.5), (8.0, 34.0, -1.0), 24, 1.1, 7),
        (73.15, (-20.0, -33.0, -9.0), (2.0, 0, -7.0), 24, 1.05, 7),
        (74.3, (14.0, -37.0, -20.2), (6.0, -16.0, -14.0), 24, 1.2, 7),
        (76.35, (-52.0, -8.5, 4.6), (-57.6, 5.0, 2.6), 24, 1.3, 7),
        (79.45, (8.5, -32.5, -19.6), (.8, -19.5, -19.6), 26, 1.3, 7),
        (81.35, (50.0, -126.0, 46.0), (54.0, 8, -11.0), 24, 1.6, 4),
    ], orbit=5)
