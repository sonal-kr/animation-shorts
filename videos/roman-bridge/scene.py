"""Roman bridge (Trier). The river runs to +x, the bridge along y, the working pier stands at 0,0. Water level z = 0, riverbed BED, firm rock ROCK.
Order of the story: loose stack, box of posts, second wall + clay, screw pump, bulging walls + beams, dry box, sinking stone, digging, blocks, ice + nose, more piers + road, today."""
import bpy, bmesh, math, os, random, sys
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
BED, ROCK, HW = -3.0, -5.2, 36.0              # riverbed, firm ground, half width of the river
IX, IY, OX, OY = 5.2, 3.6, 6.5, 4.9           # inner and outer wall, half sizes
PX, PY, TOP, NOSE = 3.4, 1.9, 4.9, 2.7        # pier half sizes, top of the piers, length of the pointed nose
PIERS = (-28, -14, 14, 28)
LITE = bool(os.environ.get("LITE"))           # quick looks on the small PC: fewer leaves

def build(k):
    x = Extras(k); A = k.at; R = random.Random(11); V = Vector; tr = x.track; vis = x.vis; S = k.s.collection.objects; END = x.END
    k.grade = ("AgX - Medium High Contrast", .30)
    WIN, SPR, MOD = 37.5, 43.75, A("years") - .75   # winter, spring, today
    def smooth(a, b, v): u = max(0, min(1, (v - a) / (b - a))); return u * u * (3 - 2 * u)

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
    def solid(name, texname, metres, tint=(1, 1, 1), lo=.72, hi=1.2, dist=.05, spec=.3, rough=None):
        """Texture that sticks to the object; every object gets its own piece of it and its own brightness."""
        m, nt, b = new(name); co = nt.nodes.new("ShaderNodeTexCoord"); inf = nt.nodes.new("ShaderNodeObjectInfo"); ad = nt.nodes.new("ShaderNodeVectorMath"); ad.operation = "ADD"
        sc = nt.nodes.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; sc.inputs[0].default_value = (17.3, 9.1, 13.7); nt.links.new(inf.outputs["Random"], sc.inputs["Scale"]); nt.links.new(co.outputs["Object"], ad.inputs[0]); nt.links.new(sc.outputs[0], ad.inputs[1])
        c, r, h = sockets(nt, texname, metres, ad.outputs[0]); c = mix(nt, 1.0, c, tint, "MULTIPLY"); hs = nt.nodes.new("ShaderNodeHueSaturation"); nt.links.new(c, hs.inputs["Color"]); nt.links.new(rng(nt, inf.outputs["Random"], 0, 1, lo, hi), hs.inputs["Value"])
        nt.links.new(hs.outputs[0], b.inputs["Base Color"]); b.inputs["Specular IOR Level"].default_value = spec
        if rough is not None: b.inputs["Roughness"].default_value = rough
        elif r: nt.links.new(r, b.inputs["Roughness"])
        if h: bump(nt, b, h, 1, dist)
        return m
    SNOW = []
    def snowcap(m, up=True, amount=1.0, col=(.86, .90, .96)):
        """White on everything that points up, only in winter."""
        nt = m.node_tree; out = nt.nodes["Material Output"] if "Material Output" in nt.nodes else next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL"); src = out.inputs[0].links[0].from_socket; w = nt.nodes.new("ShaderNodeBsdfPrincipled"); w.inputs["Base Color"].default_value = (*col, 1); w.inputs["Roughness"].default_value = .7
        v = nt.nodes.new("ShaderNodeValue"); f = v.outputs[0]; f.default_value = 0; SNOW.append(f); mx = nt.nodes.new("ShaderNodeMixShader")
        if up:
            g = nt.nodes.new("ShaderNodeNewGeometry"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Normal"], sp.inputs[0]); q = mth(nt, "MULTIPLY", rng(nt, sp.outputs["Z"], .35, .75), f)
        else: q = mth(nt, "MULTIPLY", f, amount)
        nt.links.new(q, mx.inputs[0]); nt.links.new(src, mx.inputs[1]); nt.links.new(w.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m
    stone = snowcap(solid("stone", "worn_rock_natural_01", 2.6, (.86, .85, .84), .68, 1.18, .07)); stonewet = solid("stonewet", "worn_rock_natural_01", 2.2, (.50, .50, .47), .7, 1.15, .07, .5)
    bark = snowcap(solid("bark", "bark_brown_02", .9, (1.25, 1.1, .95), .7, 1.35, .03)); cut = k.mat("cutwood", "#C99B62", .7, 0, 0, 0, 0, .3, 14); beam = solid("beam", "brown_planks_09", 1.6, (.95, .78, .58), .75, 1.2, .015); plank = solid("plank", "weathered_brown_planks", 1.9, (1.5, 1.25, 1.02), .7, 1.25, .012)
    oldplank = solid("oldplank", "brown_planks_09", 1.3, (.62, .50, .40), .75, 1.2, .012); clay = solid("clay", "dirt_floor", 1.8, (1.15, .78, .52), .85, 1.1, .08, .4); clod = solid("clod", "brown_mud_03", .7, (1.3, 1.1, .95), .6, 1.3, .06, .4)
    foamm = k.mat("spray", "#EAF4F5", .35, 0, 0, 0, .12); jetm = x.runwater("jet", (.42, .62, .64), (.92, .98, 1.0), .82, (1.4, 1.4, 1.4), (0, 0, 9), 2.2); iron = k.mat("iron", "#3B3734", .5, .8); rope = k.mat("rope", "#B99A67", .9, 0, 0, 0, 0, .5, 60)

    # ---------------- river water: moving waves, streaks, foam where something stands in the way
    wm, nt, b = new("river"); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; n1 = nz(nt, P, .5, 6, (.35, 1, 1), (3.0, 0, .15)); n2 = nz(nt, P, 2.4, 6, (.45, 1, 1), (3.6, 0, .4)); n3 = nz(nt, P, 1.0, 7, (.28, 1.2, 1), (3.4, 0, .2)); big = nz(nt, P, .045, 3)
    base = mix(nt, rng(nt, n1, .32, .68), (.030, .062, .050), (.098, .150, .110)); base = mix(nt, rng(nt, big, .4, .62), base, (.050, .100, .095)); fsum = None; FOAM = {}
    for nm in ("fA", "fB", "fP", "fQ", "edge"):
        a_ = nt.nodes.new("ShaderNodeAttribute"); a_.attribute_name = nm; v = nt.nodes.new("ShaderNodeValue"); v.outputs[0].default_value = 1 if nm == "edge" else 0; FOAM[nm] = v.outputs[0]; q = mth(nt, "MULTIPLY", a_.outputs["Fac"], v.outputs[0]); fsum = q if fsum is None else mth(nt, "ADD", fsum, q)
    ruf = nt.nodes.new("ShaderNodeValue"); ruf.outputs[0].default_value = 0; FOAM["storm"] = ruf.outputs[0]; need = mth(nt, "SUBTRACT", .70, mth(nt, "ADD", mth(nt, "MULTIPLY", fsum, .36), mth(nt, "MULTIPLY", ruf.outputs[0], .10))); fm = mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", mth(nt, "ADD", mth(nt, "MULTIPLY", n3, .62), mth(nt, "MULTIPLY", n2, .38)), need), 5.5, clamp=True); n4 = nz(nt, P, 5.5, 8, (.6, 1, 1), (3.2, 0, .5)); fm = mth(nt, "MULTIPLY", fm, rng(nt, n4, .36, .62, .12, .96))
    nt.links.new(mix(nt, fm, base, (.80, .87, .88)), b.inputs["Base Color"]); nt.links.new(rng(nt, fm, 0, 1, .05, .6), b.inputs["Roughness"]); b.inputs["Specular IOR Level"].default_value = .55; bump(nt, b, mth(nt, "ADD", mth(nt, "MULTIPLY", n1, 1.0), mth(nt, "MULTIPLY", n2, .45)), .55, .35)

    # ---------------- ground: pebbles at the water, grass above, vineyards on the hills
    gm, nt, b = new("land"); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(P, sp.inputs[0]); z = sp.outputs["Z"]; gc, gr, gh = sockets(nt, "leafy_grass", 3.4, P); pc, pr, ph = sockets(nt, "ganges_river_pebbles", 3.0, P)
    nn = nz(nt, P, .35, 6); f = rng(nt, mth(nt, "ADD", z, mth(nt, "MULTIPLY", mth(nt, "SUBTRACT", nn, .5), 1.6)), .55, 1.0); gcol = mix(nt, 1.0, gc, mix(nt, rng(nt, nz(nt, P, .06, 5), .35, .65), (1.15, 1.35, .55), (2.1, 2.0, .85)), "MULTIPLY")
    rows = mth(nt, "SINE", mth(nt, "ADD", mth(nt, "MULTIPLY", z, 2.4), mth(nt, "MULTIPLY", nn, 1.2))); vine = mix(nt, rng(nt, rows, -.25, .25), (.235, .175, .105), (.075, .155, .030)); gcol = mix(nt, mth(nt, "MULTIPLY", rng(nt, z, 9, 12), rng(nt, nz(nt, P, .018, 3), .44, .48)), gcol, vine)
    nt.links.new(mix(nt, f, mix(nt, 1.0, pc, (1.0, .95, .85), "MULTIPLY"), gcol), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .2; bump(nt, b, mix(nt, f, ph, gh), 1, .12); snowcap(gm)
    cm, nt, b = new("cliff"); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; c, r, h = sockets(nt, "cliff_side", 14, P); nt.links.new(mix(nt, 1.0, c, (1.05, .92, .86), "MULTIPLY"), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .9; bump(nt, b, h, 1, .8); snowcap(cm)

    # ================================================================ land and river
    bend = lambda a: .0022 * max(0, abs(a) - 45) ** 2
    def land(a, c):
        v = c - bend(a); d = abs(v); q = noise.noise(V((a * .05, c * .05, 3))); z = BED - .3 * q + smooth(HW - 6, HW + 1.5, d) * (4.3 + .5 * q) + .12 * noise.noise(V((a * .4, c * .4, 0)))
        if v > 0: z += smooth(105, 300, v) * (62 + 30 * noise.noise(V((a * .008, c * .008, 1)))) + smooth(44, 100, d) * 1.6
        else: z += smooth(58, 230, d) * (50 + 34 * noise.noise(V((a * .009, c * .009, 7)))) + smooth(44, 60, d) * 1.2
        return z
    xs = sorted({-320 + i * 8 for i in range(31)} | {-72 + i * 1.8 for i in range(81)} | {74 + i * 8 for i in range(32)}); ys = sorted({-330 + i * 8 for i in range(35)} | {-52 + i * 1.3 for i in range(81)} | {54 + i * 4 for i in range(22)} | {142 + i * 8 for i in range(26)})
    GX, GY = IX + .5, IY + .5; xs = sorted({q for q in xs if abs(abs(q) - GX) > .4} | {-GX, GX}); ys = sorted({q for q in ys if abs(abs(q) - GY) > .4} | {-GY, GY}); ground = x.grid("land", xs, ys, land, gm, lambda a, c: abs(a) < GX and abs(c) < GY); x.hills(400, 55, "#5E7F5A", 3, base=52, step=20, rough=.0032); x.hills(620, 60, "#7E9AA6", 4, base=86, step=26, rough=.0022)
    HX, HY = OX - .6, OY - .6
    def wake(a, c, hx, hy, cx=0.0, cy=0.0, L=13.0):
        a, c = a - cx, abs(c - cy)
        if hx > 6 and abs(a) < hx - .3 and c < hy - .3: return .12
        d = math.hypot(max(0, abs(a) - hx), max(0, c - hy)); w = max(0, 1 - d / 1.5) * (1.5 if a < 0 else 1.0)
        if a > -hx: u = max(0, a + hx * .6); w = max(w, 1.15 * math.exp(-u / L) * math.exp(-((c - hy - .1 * u) / (.7 + .09 * u)) ** 2)); w = max(w, .75 * math.exp(-max(0, a - hx) / (L * .5)) * (1 if c < hy and a > hx else 0))
        return w
    def river(name, gx, gy, skip=None):
        o = x.grid(name, gx, gy, lambda a, c: 0, wm, skip); vs = o.data.vertices
        tab = {"fA": lambda a, c: wake(a, c, 1.7, 1.2), "fB": lambda a, c: wake(a, c, OX, OY), "fP": lambda a, c: wake(a, c, PX, PY), "fQ": lambda a, c: max(wake(a, c, PX + 1, PY, 0, p) for p in PIERS), "edge": lambda a, c: .75 * smooth(HW - 6.5, HW - 3.2, abs(c - bend(a)))}
        for nm, fn in tab.items(): at = o.data.attributes.new(nm, "FLOAT", "POINT"); at.data.foreach_set("value", [fn(v.co.x, v.co.y) for v in vs])
        m = o.modifiers.new("waves", "DISPLACE"); m.texture, m.texture_coords, m.texture_coords_object, m.direction, m.mid_level, m.strength = wavet, "OBJECT", drift, "Z", .5, .42; o.visible_shadow = False; return o, m
    wavet = bpy.data.textures.new("waves", "CLOUDS"); wavet.noise_scale, wavet.noise_depth = 2.3, 2; drift = x.empty("drift"); k.key(drift, "location", 0, (0, 0, 0), "LINEAR"); k.key(drift, "location", END + 1, (2.6 * (END + 1), 0, .5 * (END + 1)), "LINEAR")
    near = [-30 + i * .62 for i in range(98)]; gx = sorted({-300 + i * 9 for i in range(30)} | {q for q in near if abs(abs(q) - HX) > .3} | {-HX, HX} | {33 + i * 9 for i in range(31)}); gy = sorted({-40 + i * 2.0 for i in range(9)} | {q for q in [-22 + i * .62 for i in range(72)] if abs(abs(q) - HY) > .3} | {-HY, HY} | {24.5 + i * 2.0 for i in range(9)} | {44 + i * 9 for i in range(18)})
    outer, mo = river("river", gx, gy, lambda a, c: abs(a) < HX and abs(c) < HY); inner, mi = river("pool", [-HX + i * HX / 11 for i in range(23)], [-HY + i * HY / 8 for i in range(17)])
    flood = tr((4.15, 0), (4.9, .55), (6.6, .6), (8.6, 0)); lev = tr((8.9, 0), (10.0, -1.55), (10.45, -1.55), (11.7, -.05), (19.4, -.05), (23.2, -3.25), (24.0, -3.9), (25.0, -9), (WIN - .01, -9), (WIN, 0), ease=True)
    x.bake(outer, "location", lambda t: (0, 0, flood(t))); x.bake(inner, "location", lambda t: (0, 0, flood(t) + lev(t)), cuts=(WIN,))
    for t, v in ((0, .55), (4.2, .55), (4.7, 1.25), (6.6, 1.2), (8.0, .42), (22.0, .42), (23.6, .95), (26.0, .95), (27.5, .42), (END, .42)): k.key(mo, "strength", t, v); k.key(mi, "strength", t, v if t < 8.5 else .12)
    def fkey(nm, *keys):
        for t, v in keys: k.key(FOAM[nm], "default_value", t, v, "LINEAR")
    fkey("fA", (0, 1.15), (5.7, 1.4), (6.6, .5), (7.3, 0)); fkey("fB", (7.4, 0), (9.2, .9), (WIN - .04, .9), (WIN, 0)); fkey("fP", (WIN - .04, 0), (WIN, 1)); fkey("fQ", (46.9, 0), (47.6, 1)); fkey("storm", (0, .35), (4.2, .35), (4.7, 1), (6.8, .9), (8, .15), (22, .15), (23.6, .8), (26, .8), (27.5, .1), (END, .1))

    # ================================================================ sky, weather
    k.sky("kloofendal_48d_partly_cloudy_puresky", 140, .95, 5.0, 44, -38); n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT"); hs = n.new("ShaderNodeHueSaturation"); tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1
    l.new(env.outputs[0], hs.inputs["Color"]); l.new(hs.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0]); day = (5.0, (1, .90, .74), 1.0, (1, 1, 1), .95)
    def light(t, st, how="SINE"):
        for o, p, v in zip((k.sun.data, k.sun.data, hs.inputs["Saturation"], tint.inputs[7], bg.inputs[1]), ("energy", "color", "default_value", "default_value", "default_value"), (st[0], st[1], st[2], (*st[3], 1), st[4])): k.key(o, p, t, v, how)
    night = (.35, (.5, .65, 1), .6, (.13, .18, .32), .75); dawn = (3.6, (1, .56, .30), .75, (1.0, .74, .58), .85); cloudy = (1.6, (1, .95, .88), .4, (.62, .67, .74), .9); winter = (2.6, (.86, .92, 1), .45, (.80, .87, .98), 1.05)
    for t, st in ((0, day), (4.1, day), (4.38, night), (4.72, night), (5.05, dawn), (6.8, dawn), (7.7, day), (21.6, day), (22.8, cloudy), (26.0, cloudy), (27.6, day), (WIN - .04, day), (WIN, winter), (SPR - .1, winter), (SPR + .45, day), (END, day)): light(t, st)
    for t in (4.42, 4.6): k.key(bg.inputs[1], "default_value", t - .034, .75, "CONSTANT"); k.key(bg.inputs[1], "default_value", t, 5.0, "CONSTANT"); k.key(bg.inputs[1], "default_value", t + .07, .75, "CONSTANT")
    k.sound("thunder", 4.4, 0); x.rain(4.15, 6.9, ((-24, 24), (-20, 14), (-1, 16)), 5200, (7, 1, -24), .012); x.rain(22.6, 26.6, ((-18, 18), (-16, 12), (-1, 14)), 3800, (6, 1, -24), .010, 6)
    for f in SNOW + []: pass
    # snow in the air
    rr = random.Random(8); v_, f_ = [], []; T0, T1 = WIN - .1, SPR + .3; W = V((2.4, .5, -2.6))
    for _ in range(5200):
        p = V((rr.uniform(-32, 26), rr.uniform(-26, 22), rr.uniform(-1, 30))); s = rr.uniform(.025, .06); i = len(v_); v_ += [(p.x - s, p.y, p.z), (p.x, p.y - s, p.z + s), (p.x + s, p.y, p.z), (p.x, p.y + s, p.z - s)]; f_.append((i, i + 1, i + 2, i + 3))
    sn = k.add("flakes", v_, f_, k.mat("flake", "#FFFFFF", .8, 0, 0, 0, .35)); sn.visible_shadow = False; vis([sn], [(WIN, SPR + .2)]); k.key(sn, "location", T0, (0, 0, 0), "LINEAR"); k.key(sn, "location", T1, tuple(W * (T1 - T0)), "LINEAR")

    # ================================================================ plants, rocks, houses, boats, birds
    def noisy(o, amp, scale, axes=(0, 1)):
        """Endless gentle movement, the same on every machine."""
        for i in axes:
            o.rotation_euler[i] += 0; fc = o.driver_add("rotation_euler", i); w1, w2, p1, p2 = R.uniform(1.0, 1.7), R.uniform(2.1, 3.3), R.uniform(0, 6), R.uniform(0, 6); fc.driver.expression = f"{o.rotation_euler[i]:.4f}+{amp}*(sin(frame/30*{w1:.3f}*{scale}+{p1:.3f})+.5*sin(frame/30*{w2:.3f}*{scale}+{p2:.3f}))"
    trees = []
    if LITE: trees = [(x.tree(s, 7, 2.6, 900), 7) for s in (1, 2)]
    else:
        q = k.model("island_tree_02"); bpy.data.objects.remove(q); src = k.ph / "models/island_tree_02/island_tree_02.blend"
        with bpy.data.libraries.load(str(src)) as (a, d): d.objects = ["island_tree_02_LOD1"]
        o = d.objects[0]; o.location = (0, 0, 0); c = bpy.data.collections.new("realtree"); k.lib.children.link(c); c.objects.link(o); trees = [(c, o.dimensions.z)]
        for m in o.data.materials: snowcap(m, False, .8 if ("leaves" in m.name or "branches" in m.name) else .3)
    for m in x.leafmats(): snowcap(m, False, .8)
    far = [x.tree(s, 7.5, 3.0, 700) for s in (11, 12, 13)]; bushes = [x.tree(s, 1.6, 1.5, 420) for s in (21, 22)]
    def plant(c, a, y, h=1.0, tilt=0, sway=True):
        e = x.inst(c, (a, y, land(a, y) - .1), R.uniform(0, 360), h); e.scale = (h, h, h * R.uniform(.9, 1.2)); return e
    spots = [(a, s * (HW + R.uniform(5, 15)) + bend(a)) for s in (-1, 1) for a in range(-96, 100, 9) if s < 0 or not -14 < a < 14 or R.random() < .3]
    for a, y in spots:
        if abs(a) < 7: continue
        c, h0 = trees[R.randrange(len(trees))]; e = plant(c, a + R.uniform(-3, 3), y, R.uniform(7.0, 11) / h0); noisy(e, .012, 1.0)
    for i in range(230):
        s = R.choice((-1, -1, 1)); a = R.uniform(-190, 190); y = s * R.uniform(HW + 16, HW + (120 if s < 0 else 95)) + bend(a)
        if s > 0 and abs(a) < 75 and y < 118: continue
        if abs(a) < 6: continue
        plant(far[i % 3], a, y, R.uniform(.8, 1.35))
    for i in range(120):
        s = R.choice((-1, 1)); a = R.uniform(-80, 80);
        if abs(a) < 6: continue
        plant(bushes[i % 2], a, s * R.uniform(HW + 2.2, HW + 12) + bend(a), R.uniform(.7, 1.4))
    reedm = k.grass_mat("reed", "#6E7A2C", "#C2B45A"); snowcap(reedm, False, .7); rc = bpy.data.collections.new("reeds"); k.lib.children.link(rc)
    for i in range(4): k._blades(rc, 90 + i, 34, 1.9, .5, reedm)
    for q in rc.objects:
        for v in q.data.vertices: pass
    tuft = bpy.data.collections.new("tufts"); k.lib.children.link(tuft); tm = k.grass_mat("tuft", "#4C7A22", "#A9BE4A"); snowcap(tm, False, .8)
    for i in range(3): k._blades(tuft, 70 + i, 40, .5, .3, tm)
    for s in (-1, 1):
        rows_ = [-74 + i * 2 for i in range(75)]; o = x.grid("reedbed", rows_, [0, 1, 2, 3], lambda a, c: 0, None); o.data.vertices.foreach_set("co", [q for c in range(4) for a in rows_ for q in (a, s * (HW - 3.9 + c * .75) + bend(a), land(a, s * (HW - 3.9 + c * .75) + bend(a)))]); k.scatter(o, rc, 1.5, (.6, 1.25), 5 + s, keep=False)
        o = x.grid("bankgrass", rows_, list(range(8)), lambda a, c: 0, None); o.data.vertices.foreach_set("co", [q for c in range(8) for a in rows_ for q in (a, s * (HW - .4 + c * 1.6) + bend(a), land(a, s * (HW - .4 + c * 1.6) + bend(a)))]); k.scatter(o, tuft, 1.3 if LITE else 3.0, (.6, 1.5), 15 + s, keep=False)
    for i in range(46):
        s = R.choice((-1, 1)); a = R.uniform(-60, 60); y = s * (HW - R.uniform(1.6, 4.2)) + bend(a); e = k.model("boulder_01" if i % 2 else "namaqualand_boulder_02", (a, y, land(a, y) + .1), R.uniform(0, 360), R.uniform(.6, 1.9)); e.rotation_euler[0] = R.uniform(-.4, .4)
    # red cliffs over the river
    for j, (cx, cy, w, h) in enumerate(((-120, 138, 105, 21), (105, 146, 120, 25), (20, 196, 90, 18))):
        vs, fs, C, Rr = [], [], 60, 16
        for a in range(C + 1):
            for c in range(Rr + 1): u = a / C - .5; p = V((cx + u * w, cy, 0)); d = 7 * noise.fractal(V((p.x * .05, c * .35, j * 9)), .8, 2, 5); vs.append((p.x, cy + d + c / Rr * 12, land(p.x, cy) - 4 + c / Rr * (h + 4) * (1 - (2 * u) ** 6 * .9) * (1 + .22 * noise.noise(V((p.x * .045, 1, j)))) + 2 * noise.noise(V((p.x * .1, 3, j)))))
        fs = [(a * (Rr + 1) + c, (a + 1) * (Rr + 1) + c, (a + 1) * (Rr + 1) + c + 1, a * (Rr + 1) + c + 1) for a in range(C) for c in range(Rr)]; k.add("cliff", vs, fs, cm, True)
    for cx, cy, w, h in ((-120, 138, 105, 21), (105, 146, 120, 25), (20, 196, 90, 18)):   # bushes and trees along the cliff edge
        for i in range(26): a = cx + R.uniform(-.44, .44) * w; e = x.inst(far[i % 3], (a, cy + R.uniform(9, 16), land(a, cy) + h * R.uniform(.80, .92)), R.uniform(0, 360), R.uniform(.7, 1.15)); a = cx + R.uniform(-.5, .5) * w; x.inst(far[i % 3], (a, cy - R.uniform(4, 11), land(a, cy - 7) - .3), R.uniform(0, 360), R.uniform(.7, 1.2))
    # Roman town on the far bank
    white = k.mat("plaster", "#E9DFCB", .85, 0, 0, 0, 0, .15, 9); ochre = k.mat("plaster2", "#D9B57C", .85, 0, 0, 0, 0, .15, 9); redp = k.mat("plaster3", "#A9482F", .85); roofm = snowcap(k.tex("grey_roof_tiles", 1.8, tint=(3.3, 1.25, .72))); dark = k.mat("window", "#231F1D", .3); shut = k.mat("shutter", "#5B3A22", .7)
    def house(seed, w, d, h, wall):
        r = random.Random(seed); g = [x.boxes("walls", [((0, 0, h / 2), (w, d, h)), ((0, 0, .5), (w + .12, d + .12, 1.0), 1)], [wall, redp], .03)]; wi, sh = [], []
        for zz in ([1.9] if h < 5 else [1.9, h - 1.5]):
            for i in range(int(w / 2.1)):
                cx = -w / 2 + 1.2 + i * 2.1
                for s in (-1, 1): wi.append(((cx, s * d / 2, zz), (.8, .1, 1.1))); sh += [((cx + q * .62, s * (d / 2 + .03), zz), (.42, .07, 1.15)) for q in (-1, 1)]
            for i in range(int(d / 2.4)): wi += [((s * w / 2, -d / 2 + 1.4 + i * 2.4, zz), (.1, .8, 1.1)) for s in (-1, 1)]
        wi.append(((w * .1, -d / 2 - .02, 1.05), (1.1, .12, 2.1))); g += [x.boxes("win", wi, dark), x.boxes("shut", sh, shut)]; o, rh = .55, d * .27; W2, D2 = w / 2 + o, d / 2 + o; t = .16
        g.append(k.add("roof", [(-W2, -D2, h - .1), (W2, -D2, h - .1), (W2, 0, h + rh), (-W2, 0, h + rh), (-W2, D2, h - .1), (W2, D2, h - .1)] + [(-W2, -D2, h - .1 - t), (W2, -D2, h - .1 - t), (W2, 0, h + rh - t), (-W2, 0, h + rh - t), (-W2, D2, h - .1 - t), (W2, D2, h - .1 - t)], [(0, 1, 2, 3), (3, 2, 5, 4), (7, 6, 9, 8), (8, 9, 10, 11), (0, 6, 7, 1), (4, 5, 11, 10), (1, 7, 8, 2), (2, 8, 11, 5), (0, 3, 9, 6), (3, 4, 10, 9)], roofm))
        g.append(k.add("gable", [(s * w / 2, q * d / 2, h - .05) if q else (s * w / 2, 0, h + rh - t) for s in (-1, 1) for q in (-1, 0, 1)], [(0, 1, 2), (5, 4, 3)], wall)); return x.coll(f"house{seed}", g)
    hs_ = [house(1, 10, 7, 4.0, white), house(2, 8, 7, 6.6, ochre), house(3, 13, 8, 6.4, white), house(4, 7, 6, 3.8, ochre), house(5, 16, 9, 4.6, white)]
    for j, y in enumerate((56, 68, 80, 93, 106)):
        a = -70 + j * 3
        while a < 72:
            i = R.randrange(5); w = (10, 8, 13, 7, 16)[i]
            if not -w / 2 - 5 < a < w / 2 + 5: x.inst(hs_[i], (a, y + R.uniform(-1.5, 1.5), land(a, y) - .15), R.choice((0, 0, 180, 90)) + R.uniform(-5, 5))
            a += w + R.uniform(1.5, 6)
    for a, y in ((-34, -58), (-22, -66), (26, -57), (40, -64), (55, -60)): x.inst(hs_[R.randrange(5)], (a, y, land(a, y) - .15), 180 + R.uniform(-12, 12))
    col = [k.cyl(.55, 7, (-7 + i * 2.8, -5, 6.0), white, .03, 20) for i in range(6)]; tz = land(-30, 128); x.coll("temple", col + [x.boxes("tb", [((0, 0, .9 + .4 * i), (20 - 1.4 * i, 16 - 1.4 * i, .5 + .4 * i)) for i in range(4)], white, .03), x.boxes("tc", [((0, 0, 5.9), (13, 8, 7)), ((0, -.5, 9.9), (17, 12.5, 1.0))], white, .04), k.add("ped", [(-8.8, -7, 10.4), (8.8, -7, 10.4), (0, -7, 13.6), (-8.8, 6.2, 10.4), (8.8, 6.2, 10.4), (0, 6.2, 13.6)], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (2, 1, 4, 5)], roofm)]); x.inst(bpy.data.collections["temple"], (-30, 128, tz - .5), 6, 1.5)
    gate = x.coll("gate", [x.boxes("g", [((s * 4.6, 0, 5.5), (4.6, 6, 11)) for s in (-1, 1)] + [((0, 0, 8.6), (5, 5, 4.4)), ((0, 0, 11.3), (14.6, 6.6, .6))] + [((-6.6 + i * 1.88, s * 2.9, 12.1), (1.0, .7, 1.1)) for i in range(8) for s in (-1, 1)], k.tex("mossy_sandstone", 3.2, tint=(1.5, 1.35, 1.15)), .05), x.boxes("gw", [((s * (3.6 + q * 2), -3.02, zz), (.8, .1, 1.5)) for s in (-1, 1) for q in (0, 1) for zz in (4.5, 8.4)], dark)]); x.inst(gate, (0, 51, land(0, 51) - .3), 0)
    for s in (-1, 1): wl = x.boxes("citywall", [((s * (41), 51, 3.6), (68, 1.6, 6))] + [((s * (7.6 + i * 1.9), 50.4, 7.0), (1.0, .5, 1.0)) for i in range(35)], k.tex("mossy_sandstone", 3.2, tint=(1.5, 1.35, 1.15)), .04)
    def boat(L=9.0, sail=True, hull=oldplank):
        v, f, N = [], [], 14
        for i in range(N + 1):
            u = i / N; a = (u - .5) * L; w = 1.25 * math.sin(math.pi * min(.999, max(.001, u * .94 + .03))) ** .55; zt = .75 + 1.0 * abs(2 * u - 1) ** 3; v += [(a, w * q, zz) for q, zz in ((-1, zt), (-.82, .1), (-.35, -.35), (.35, -.35), (.82, .1), (1, zt), (.86, zt - .05), (.6, .1), (-.6, .1), (-.86, zt - .05))]
        for i in range(N): f += [(i * 10 + j, i * 10 + (j + 1) % 10, i * 10 + 10 + (j + 1) % 10, i * 10 + 10 + j) for j in range(10)]
        g = [k.add("hull", v, f, hull, False)] + [k.box((.3, 2.0, .08), (a, 0, .55), plank) for a in (-2.4, 0, 2.4)]
        if sail:
            g += [k.cyl(.08, 6.4, (.4, 0, 3.4), beam), k.tube([(.4, -2.7, 5.9), (.4, 0, 6.1), (.4, 2.7, 5.9)], .06, beam)]; sv = [(.45 + .9 * math.sin(a / 8 * math.pi) * math.sin(c / 8 * math.pi * .8 + .2), -2.5 + a / 8 * 5, 2.2 + c / 8 * 3.7) for c in range(9) for a in range(9)]; sf = [(c * 9 + a, c * 9 + a + 1, c * 9 + a + 10, c * 9 + a + 9) for c in range(8) for a in range(8)]; sm = k.mat("sail", "#EFE3C6", .9); so = k.add("sail", sv, sf, sm, True); so.data.materials.append(k.mat("sailred", "#B23A25", .9)); so.data.polygons.foreach_set("material_index", [1 if i % 8 in (1, 4, 6) else 0 for i in range(64)]); g.append(so); g += [k.model("wine_barrel_01", (a, .3 * (-1) ** i, .15), 0, 1.0) for i, a in enumerate((-2.9, -1.9, 1.9, 2.8))]
        return k.group(g, name="boat")
    B1 = boat(); x.bake(B1, "location", lambda t: (-42 + 1.9 * t, 17.5 + 1.2 * math.sin(t * .2), .1 + .13 * math.sin(t * 1.9))); noisy(B1, .03, 1.6); vis([B1], [(0, WIN)])
    B2 = boat(5.5, False); B2.location = (-17, -HW + 5.0, .05); B2.rotation_euler[2] = .3; noisy(B2, .03, 1.4)
    for i in range(3): q = boat(6, False); q.location = (14 + i * 6.5, HW - 4.6, .05); q.rotation_euler[2] = 1.3 + .1 * i; noisy(q, .03, 1.3)
    wing = k.mat("bird", "#2B2B30", .8)
    for i in range(13):
        p = k.add("body", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fl = R.uniform(8, 11); ph0 = R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.65*sin(frame/30*{fl:.2f}+{ph0:.2f})+{s}*.1"
        r0, h0, w0, a0 = R.uniform(12, 30), R.uniform(9, 17), R.uniform(.22, .34), R.uniform(0, 6); x.bake(p, "location", lambda t, r0=r0, h0=h0, w0=w0, a0=a0: (r0 * math.cos(w0 * t + a0), 6 + r0 * math.sin(w0 * t + a0), h0 + math.sin(t + a0))); x.bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (1.5,) * 3

    # ================================================================ effects
    drops = []
    for i in range(5):
        r = random.Random(60 + i); bm = bmesh.new()
        for _ in range(26): bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r.uniform(.006, .028) if _ else .04, matrix=Matrix.Translation((r.gauss(0, .24), r.gauss(0, .24), r.gauss(0, .24))) @ Matrix.Diagonal((1, 1, r.uniform(1, 2.2), 1)))
        me = bpy.data.meshes.new("drops"); bm.to_mesh(me); bm.free(); me.shade_smooth(); me.materials.append(foamm); drops.append(me)
    def splash(t, loc, size=1.0, n=14, push=(0, 0, 0), sound=True, gain=0):
        """Water thrown up: clusters of drops, a crown of mist."""
        for i in range(n):
            o = bpy.data.objects.new("drops", drops[i % 5]); S.link(o); a = i / n * math.tau + R.uniform(-.3, .3); sp_ = size * R.uniform(1.0, 3.0); o.scale = (max(.7, min(1.7, size * R.uniform(.7, 1.2))),) * 3
            x.throw(o, t, V(loc) + V((math.cos(a), math.sin(a), 0)) * .3 * size, (math.cos(a) * sp_ + push[0], math.sin(a) * sp_ + push[1], R.uniform(3.2, 7.2) * size ** .5 + push[2]), -2.0, (3, 2, 4), 1.15, bounce=0); k.hide(o, t, t + 1.1)
        k.dust(t, loc, size * .75, "#E3EDEE", 11)
        if sound: k.sound("splash", t, gain)
    def burst(t, loc, mat, n=14, speed=4.0, r=(.05, .16), rest=BED, up=4.0, life=1.4, push=(0, 0, 0)):
        for i in range(n):
            o = k.rock(R.uniform(*r), R.randrange(40), mat); a = R.uniform(0, math.tau); s = R.uniform(.3, 1) * speed; x.throw(o, t, V(loc) + V((R.uniform(-.3, .3), R.uniform(-.3, .3), 0)), (math.cos(a) * s + push[0], math.sin(a) * s + push[1], R.uniform(.4, 1) * up + push[2]), rest, (7, 5, 3), life); k.hide(o, t, t + life)
    def fallfn(t0, h=7.0, T=.3, b=.05):
        def f(t):
            if t < t0: u = max(0, (t0 - t) / T); return h * (1 - (1 - min(1, u)) ** 2) if u < 1 else h
            q = (t - t0) / .17; return b * 4 * q * (1 - q) if q < 1 else 0
        return f
    def block(size, seed, mat=stone, rough=.05, chamfer=.09):
        """Hand cut stone: slightly bent faces, worn edges."""
        r = V((seed * 3.7, seed * 1.3, 0))
        def make(bm):
            bmesh.ops.create_cube(bm, size=1)
            for v in bm.verts: v.co = V((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=chamfer * .55, segments=1, affect="EDGES"); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .5], cuts=4, use_grid_fill=True)
            for v in bm.verts: v.co += noise.noise_vector(v.co * 1.5 + r) * rough + noise.noise_vector(v.co * 5 + r) * rough * .3
        return k._mesh("block", make, mat, (0, 0, 0), 0, False)

    # ================================================================ A: the loose stack
    tK = A("knocks") + .02; hit = V((tK, 0, 0)); stackb = []
    lay = [((-.95, .05, -2.43), (1.8, 2.5, 1.12), 0), ((.95, -.1, -2.43), (1.8, 2.3, 1.12), 0), ((-.05, -.62, -1.28), (3.5, 1.25, 1.12), 0), ((.1, .62, -1.28), (3.3, 1.2, 1.12), 0), ((-.92, 0, -.13), (1.75, 2.4, 1.12), 0), ((.95, .1, -.13), (1.8, 2.2, 1.12), 0), ((-.85, 0, 1.02), (1.7, 2.3, 1.12), 0), ((.9, .05, 1.02), (1.75, 2.2, 1.12), 0),
           ((-.85, .05, 2.17), (1.75, 2.1, 1.12), A("stack") + .02), ((.92, 0, 2.17), (1.7, 2.0, 1.12), A("stones") + .1), ((.8, .05, 3.32), (1.6, 1.9, 1.12), 2.02), ((-.85, 0, 3.32), (1.65, 1.85, 1.12), 3.02)]
    lean = tr((4.35, 0), (4.75, 2), (5.1, 6), (5.4, 8.5), (tK, 11)); stackflash = stone.copy(); stackflash.name = "stoneA"
    for i, (p, sz, t0) in enumerate(lay):
        o = block(sz, i + 1, stackflash if i > 5 else stone); dz = fallfn(t0, 9, .34) if t0 else (lambda t: 0); rz = R.uniform(-.08, .08); r = random.Random(300 + i); up = max(0, (p[2] + 1) / 4.2); vel = V((3.2 + 5.5 * up + r.uniform(-1, 2), -3.2 - 4.2 * up * r.random() + (1.5 if p[1] > .3 else 0), 1.5 + 4.6 * up * r.uniform(.5, 1))); spn = V((r.uniform(1, 3), r.uniform(2, 5), r.uniform(-2, 2)))
        def pose_(t, p=V(p), dz=dz, rz=rz, vel=vel, spn=spn, i=i):
            a = RAD(lean(min(t, tK))) if i > 3 else 0; piv = V((1.4, 0, -.7)); q = V((p.x, p.y, p.z + dz(t))) - piv; q = V((q.x * math.cos(a) + q.z * math.sin(a), q.y, -q.x * math.sin(a) + q.z * math.cos(a))) + piv; rot = V((0, a, rz))
            if i > 3 and t > tK: d = t - tK; q = q + vel * d - V((0, 0, 4.9 * d * d)); q.z = max(q.z, BED + .3); rot = rot + spn * min(d, 1.3)
            if i == 4 and 4.35 < t < tK: q.y -= .35 * smooth(4.4, 4.6, t)
            return q, rot
        x.bake(o, "location", lambda t, f=pose_: tuple(f(t)[0]), t1=8.8); x.bake(o, "rotation_euler", lambda t, f=pose_: tuple(f(t)[1]), t1=8.8); vis([o], [(max(0, t0 - .34) if t0 else 0, 8.8)])
        if t0: k.sound("thud", t0, 1); k.dust(t0, (p[0], p[1], p[2] - .5), .8, n=16); splash(t0 + .02, (p[0] * 1.4, -1.6, 0), .7, 6, sound=False)
        if i > 3:
            a, bb, cc = -4.9, vel.z, pose_(tK)[0].z; tw = (-bb - math.sqrt(max(0, bb * bb - 4 * a * cc))) / (2 * a) if cc > 0 else .05; q = pose_(tK + tw)[0]; splash(tK + tw, (q.x, q.y, .3), 1.5 + .5 * up, 13, sound=i % 3 == 0)
    x.flash(stackflash, A("stones"), A("stones", end=True)); hero = block((2.3, 1.7, 1.4), 33); hx = lambda t: (2.7, -3.4, .9 - 7.5 * t - 2 * t * t if t < .5 else -4); x.bake(hero, "location", hx, t1=1.2); x.bake(hero, "rotation_euler", lambda t: (.3 + t * 2, .2 + t, .4), t1=1.2); vis([hero], [(0, .8)])
    for t in (0.02, .1): splash(t, (2.7, -3.3, .1), 2.1, 24, sound=t < .05, gain=3)
    for i in range(16):  # first frame: the water is already in the air
        o = bpy.data.objects.new("drops", drops[i % 5]); S.link(o); a = i / 16 * math.tau; o.scale = (1.5,) * 3; x.throw(o, 0, (2.7 + 1.3 * math.cos(a), -3.4 + 1.1 * math.sin(a), R.uniform(.4, 2.0)), (3 * math.cos(a), 3 * math.sin(a), R.uniform(2, 4.5)), -2, (2, 3, 1), 1.0, bounce=0); vis([o], [(0, .95)])
    k.sound("impact", 0, 0); k.sound("rock", 4.45, 0); k.sound("wood", 5.0, -4); k.sound("impact", tK, 4); k.sound("rock", tK + .05, 3); k.sound("impact", tK + .35, 0)
    burst(4.45, (-1.5, -1.5, .1), stone, 9, 3, (.05, .16), -2); splash(4.45, (-1.6, -1.6, .2), 1.0, 9, sound=False); burst(tK, (-1.2, -.4, 1.6), stone, 36, 8, (.06, .26), -2.5, 7, 1.5, (4, -3, 0)); k.dust(tK, (-.5, -.6, 1.4), 3.4, n=18); splash(tK, (-2, -.6, .4), 2.4, 26, (3, -2, 1), gain=3)
    def trunk_at(t): return V((-24 + 13.6 * (t - 4.0), -.35, .75 + .12 * math.sin(t * 9))) if t < tK else V((-24 + 13.6 * (tK - 4.0), -.35, .75)) + V((3.2 * (t - tK), -1.8 * (t - tK), .4 * math.sin((t - tK) * 5)))
    tk = k.model("dead_tree_trunk", (0, 0, 0), 0, 2.0); x.bake(tk, "location", lambda t: tuple(trunk_at(t)), t1=9); x.bake(tk, "rotation_euler", lambda t: (t * .8, .03 * math.sin(t * 7), .06 * math.sin(t * 3) - (1.1 * smooth(tK, tK + 1.2, t))), t1=9); vis([tk], [(3.9, 9)]); k.sound("splash", 5.2, -2)
    for i in range(9): t = 4.9 + i * .1; splash(t, tuple(trunk_at(t) + V((2.6, 0, -.4))), .8, 5, (6, 0, 0), sound=False)
    for i in range(7):  # driftwood
        o = k.model("dead_tree_trunk", (0, 0, 0), 0, R.uniform(.35, .8)); t0, y0, sp_ = R.uniform(-6, 0), R.choice((-1, 1)) * R.uniform(6.5, 15), R.uniform(3.4, 4.6); L = 62 / sp_; x.bake(o, "location", lambda t, t0=t0, y0=y0, sp_=sp_, L=L: (-31 + ((t - t0) % L) * sp_, y0, .02 + .08 * math.sin(t * 2.1 + y0)), cuts=[t0 + L * j for j in range(1, 8) if 0 < t0 + L * j < END]); x.bake(o, "rotation_euler", lambda t, y0=y0: (t * .3, 0, y0 + .25 * math.sin(t * .7 + y0)))
    o = k.model("dead_tree_trunk", (0, 0, 0), 0, .7); x.bake(o, "location", lambda t: (-9 + 5.8 * t, -2.0 - max(0, t - 1.2) * 1.6, .15 + max(0, 1.2 * math.sin(max(0, min(1, (t - 1.2) / .6)) * math.pi))), t1=5); x.bake(o, "rotation_euler", lambda t: (t, 0, .3 + max(0, t - 1.2) * 4), t1=5); vis([o], [(0, 5)])

    # ================================================================ B, C: posts and clay
    def postmesh(seed, L=8.0):
        r = random.Random(seed); v, f, N, rings = [], [], 12, [(-1.7, .02), (-.9, .16), (0, .2), (1.5, .215), (3, .21), (4.4, .205), (5.6, .2), (5.68, .16)]
        for i, (h, q) in enumerate(rings): ox, oy = r.uniform(-.02, .02), r.uniform(-.02, .02); v += [(ox + q * (1 + .1 * noise.noise(V((j * .9, h, seed)))) * math.cos(j / N * math.tau), oy + q * (1 + .1 * noise.noise(V((j * .9, h, seed + 5)))) * math.sin(j / N * math.tau), h) for j in range(N)]
        for i in range(len(rings) - 1): f += [(i * N + j, i * N + (j + 1) % N, i * N + N + (j + 1) % N, i * N + N + j) for j in range(N)]
        f.append(tuple((len(rings) - 1) * N + j for j in range(N))); o = k.add("post", v, f, None, True); o.data.materials.append(postm); o.data.materials.append(cut); o.data.polygons.foreach_set("material_index", [1 if i >= (len(rings) - 2) * N else 0 for i in range(len(f))]); o.data.set_sharp_from_angle(angle=.8); me = o.data; bpy.data.objects.remove(o); return me
    postm = bark.copy(); postm.name = "posts"; PM = [postmesh(s) for s in range(6)]; BASE = -4.4
    bendk = tr((24.15, 0), (24.75, .55), (25.05, .5), (25.75, 1.0), (26.2, .95), (26.95, .25), (27.4, .08), (30, .08)); posts = []; T_IN, T_OUT = (A("hammer"), 9.35), (A("second") - .25, 14.15)
    def ring(hx, hy, times, order0, inner_):
        per = [(hx - .43 * i, -hy, "S") for i in range(int(2 * hx / .43) + 1)] + [(-hx, -hy + .43 * i, "W") for i in range(1, int(2 * hy / .43) + 1)] + [(-hx + .43 * i, hy, "N") for i in range(int(2 * hx / .43) + 1)] + [(hx, hy - .43 * i, "E") for i in range(1, int(2 * hy / .43) + 1)]; n = len(per)
        for i, (a, c, side) in enumerate(per):
            o = bpy.data.objects.new("post", PM[R.randrange(6)]); S.link(o); u = ((i / n + order0) % 1); t = times[0] + (times[1] - times[0]) * u + R.uniform(-.05, .05); z = BASE + R.uniform(-.12, .16); o.rotation_euler[2] = R.uniform(0, 6); o.scale = (R.uniform(.95, 1.12),) * 2 + (1,); p = (a + R.uniform(-.02, .02), c + R.uniform(-.02, .02))
            for tt, h, e in ((t - .32, 11, "EASE_IN"), (t, 1.7, "EASE_OUT"), (t + .16, 1.65, "EASE_IN"), (t + .2, .8, "EASE_OUT"), (t + .36, .78, "EASE_IN"), (t + .4, 0, "EASE_OUT")): k.key(o, "location", tt, (*p, z + h), "QUAD", e)
            vis([o], [(t - .32, WIN)]); posts.append((o, t, p, side))
            if i % 6 == 0: k.sound("wood", t, -3); splash(t, (p[0] * 1.03, p[1] * 1.04, .1), .75, 6, sound=False)
            if side in "SN":
                w = math.cos(max(-1, min(1, a / hx)) * math.pi / 2) ** .8 * R.uniform(.9, 1.08); sg = 1 if side == "N" else -1; amp = RAD(16 if inner_ else 15) * w * sg
                m = Matrix.Rotation(o.rotation_euler[2], 3, "Z"); rz = o.rotation_euler[2]
                for tt in (24.15, 24.45, 24.75, 25.05, 25.4, 25.75, 26.2, 26.45, 26.7, 26.95, 27.4): e = (Matrix.Rotation(amp * bendk(tt), 3, "X") @ m).to_euler("XYZ"); e.z = rz + ((e.z - rz + math.pi) % math.tau - math.pi); k.key(o, "rotation_euler", tt, tuple(e), "SINE")
    ring(IX, IY, T_IN, .1, True); ring(OX, OY, T_OUT, .35, False); x.flash(postm, A("posts"), A("posts", end=True)); x.flash(postm, A("cofferdam") + .05, A("cofferdam", end=True) - .35); k.sound("impact", A("cofferdam"), 0)
    mal = []
    for i, (t0, idx) in enumerate(((7.25, 3), (7.6, 9), (7.95, 15), (8.45, 23), (8.8, 30), (9.1, 37))):  # flying mallets
        o_, tp, p, s_ = posts[min(idx * 2, 78)]; g = k.group([k.cyl(.42, 1.0, (0, 0, 0), beam, .04), k.cyl(.44, .1, (0, 0, .34), iron), k.cyl(.44, .1, (0, 0, -.34), iron), k.cyl(.07, 2.2, (1.2, 0, 0), beam)], (p[0], p[1], 2.3)); g.children[3].rotation_euler[1] = math.pi / 2
        for tt, h in ((tp - .1, 4.4), (tp + .2, 2.55), (tp + .26, 3.6), (tp + .4, 1.85), (tp + .6, 6.5)): k.key(g, "location", tt, (p[0], p[1], h + .1), "QUAD", "EASE_IN")
        vis([g], [(tp - .15, tp + .6)])
    # clay
    clayf = clay.copy(); clayf.name = "clayring"; ga, gb = (IX + OX) / 2, (IY + OY) / 2; CT = tr((14.45, .3), (14.9, .62), (15.35, .86), (15.9, 1.0))
    for (cx, cy, lx, ly, side) in ((0, -gb, 2 * OX - .3, OY - IY - .25, "S"), (0, gb, 2 * OX - .3, OY - IY - .25, "N"), (-ga, 0, OX - IX - .25, 2 * IY + .3, "W"), (ga, 0, OX - IX - .25, 2 * IY + .3, "E")):
        nx, ny = max(3, int(lx / .22)), max(3, int(ly / .22)); H = 5.9 - .1; vs = [(-lx / 2 + lx * i / nx, -ly / 2 + ly * j / ny, H + .16 * noise.fractal(V((cx + i * .3, cy + j * .3, 2)), .8, 2, 4)) for j in range(ny + 1) for i in range(nx + 1)]; m0 = len(vs); vs += [(-lx / 2 + lx * i / nx, -ly / 2 + ly * j / ny, 0) for j in range(ny + 1) for i in range(nx + 1)]; W_ = nx + 1
        fs = [(j * W_ + i, j * W_ + i + 1, (j + 1) * W_ + i + 1, (j + 1) * W_ + i) for j in range(ny) for i in range(nx)] + [(m0 + i, m0 + i + 1, i + 1, i) for i in range(nx)] + [(ny * W_ + i + 1, ny * W_ + i, m0 + ny * W_ + i, m0 + ny * W_ + i + 1)[::-1] for i in range(nx)]; o = k.add("clay", vs, fs, clayf, True); o.location = (cx, cy, -5.0)
        for tt in (14.45, 14.6, 14.75, 14.9, 15.1, 15.35, 15.6, 15.9): k.key(o, "scale", tt, (1, 1, .34 + .66 * CT(tt)), "LINEAR")
        vis([o], [(14.42, WIN)])
        if side in "SN":
            o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="bend"); sg = 1 if side == "N" else -1
            for i, v in enumerate(o.data.vertices): w = math.cos(max(-1, min(1, v.co.x / OX)) * math.pi / 2) ** .8; sk.data[i].co = (v.co.x, v.co.y - sg * v.co.z * math.tan(RAD(15.5)) * w, v.co.z)
            for tt in (24.15, 24.45, 24.75, 25.05, 25.4, 25.75, 26.2, 26.45, 26.7, 26.95, 27.4): k.key(sk, "value", tt, bendk(tt), "SINE")
    x.flash(clayf, A("clay"), A("clay", end=True) - .1)
    for i in range(84):
        t = 14.45 + i / 84 * 1.6; s = R.choice("SSSWNE"); u = R.uniform(-1, 1); p = {"S": (u * OX * .9, -gb), "N": (u * OX * .9, gb), "W": (-ga, u * IY), "E": (ga, u * IY)}[s]; o = k.rock(R.uniform(.12, .3), i % 30, clay); zt = -5 + 5.8 * (.34 + .66 * CT(t)); o.location = (p[0] + R.uniform(-.25, .25), p[1] + R.uniform(-.2, .2), max(-.1, zt)); x.fall(o, t, R.uniform(3, 5), .34, .03); vis([o], [(t - .34, WIN if s in "SN" and t > 16 else t + .3)])
    for i, (a, c) in enumerate(((-3.6, -gb), (.4, -gb), (3.9, -gb), (-ga, 1.4), (ga, -1.2), (2.2, gb), (-2.6, gb))):  # tipping baskets
        t = 14.45 + i * .17; g = k.model("wicker_basket_01", (a, c, 3.1), 0, 3.4); k.key(g, "rotation_euler", t - .1, (0, 0, i), "SINE"); k.key(g, "rotation_euler", t + .3, (2.3, 0, i), "SINE"); k.key(g, "location", t - .3, (a, c - .6, 5.6), "SINE"); k.key(g, "location", t, (a, c, 3.1), "SINE"); k.key(g, "location", t + 1.2, (a, c, 3.0), "SINE"); k.key(g, "location", t + 1.6, (a, c - 1, 7), "SINE"); vis([g], [(t - .3, t + 1.6)])
        for j in range(16): tt = t + .15 + j * .055; o = k.rock(R.uniform(.07, .17), j, clay); o.location = (a + R.uniform(-.3, .3), c + R.uniform(-.25, .25), .2); x.fall(o, tt + .3, 2.7, .3, .02); vis([o], [(tt, tt + .32)])
    for t in (14.55, 15.0, 15.45, 15.9): k.sound("dirt", t, 0)
    # leaks
    tL = A("leaks") - .22
    for i, (a, c, dx, dy) in enumerate([(-4 + 1.55 * i + .2, -IY + .2, 0, 1) for i in range(6)] + [(-3.4 + 1.7 * i, IY - .2, 0, -1) for i in range(5)] + [(-IX + .2, -1.6 + 1.6 * i, 1, 0) for i in range(3)] + [(IX - .2, -1.9 + 1.7 * i, -1, 0) for i in range(3)]):
        t = tL + (i * .37 % .5); z0 = -.25 - .35 * (i % 3) * .6; L = 1.7 + .5 * (i % 3); pts = [(a + dx * L * u + dy * .12 * (i % 2) * u, c + dy * L * u, z0 + .3 * u - 1.5 * u * u) for u in (0, .15, .35, .6, .85, 1)]; o = k.tube(pts, R.uniform(.05, .1), jetm); vis([o], [(t, 11.75)]); w = o.data; k.key(w, "bevel_factor_end", t, 0, "LINEAR"); k.key(w, "bevel_factor_end", t + .16, 1, "LINEAR")
        for j in range(3): splash(t + .18 + j * .33, pts[4], .55, 5, sound=False)
    k.sound("splash", tL, 2); k.sound("splash", tL + .3, 1); k.sound("wood", tL, 0); raft = k.group([k.cyl(.17, 2.6, (0, -.6 + i * .33, 0), bark, .02, 14) for i in range(5)] + [k.cyl(.05, 1.9, (q, 0, .15), rope) for q in (-.8, .8)], name="raft")
    for c in raft.children: c.rotation_euler = (0, math.pi / 2, 0) if c.location.x == 0 else (math.pi / 2, 0, 0)
    RP = lambda t: V((-1.5 + .25 * math.sin(t * 3), .4, lev(t) + .12)); x.bake(raft, "location", lambda t: tuple(RP(t)), t0=8.9, t1=19); vis([raft], [(9.2, 19)]); noisy(raft, .05, 2.0)

    # ================================================================ D: screw pump
    s0, s1 = V((.7, 0, -2.75)), V((7.7, 0, 2.75)); ax = (s1 - s0).normalized(); LS = (s1 - s0).length; SC0, SC1 = 19.75, 33.9; G = x.empty("screw"); G.rotation_mode = "QUATERNION"; G.rotation_quaternion = ax.to_track_quat("Z", "Y"); rot = x.empty("turn", parent=G); vs, fs, TURNS, N, RS = [], [], 9, 26, .66
    for i in range(TURNS * N + 1): a = i / N * math.tau; zz = i / (TURNS * N) * LS; vs += [(.13 * math.cos(a), .13 * math.sin(a), zz), (RS * math.cos(a), RS * math.sin(a), zz), (RS * math.cos(a), RS * math.sin(a), zz + .07), (.13 * math.cos(a), .13 * math.sin(a), zz + .07)]
    for i in range(TURNS * N): fs += [(i * 4 + j, i * 4 + 4 + j, i * 4 + 4 + (j + 1) % 4, i * 4 + (j + 1) % 4) for j in range(4)]
    helm = beam.copy(); helm.name = "helix"; hel = k.add("helix", vs, fs, helm); hel.parent = rot; sh = k.cyl(.14, LS + 1.4, (0, 0, LS / 2 + .3), oldplank, .01); sh.parent = rot
    x.flash(helm, A("screw"), A("screw", end=True)); up_ = G.rotation_quaternion.inverted() @ V((0, 0, 1)); au = math.atan2(up_.y, up_.x); st = []
    for i in range(13): a = au + math.pi + (i - 6) * RAD(17.5); o = k.box((.06, .235, LS - .1), (.75 * math.cos(a), .75 * math.sin(a), LS / 2), oldplank, .012); o.rotation_euler[2] = a; o.parent = G
    for i in range(6): o = x.boxes("band", [((.8 * math.cos(au + math.pi + q * .2), .8 * math.sin(au + math.pi + q * .2), .5 + i * (LS - 1) / 5), (.07, .19, .12)) for q in range(-8, 9)], iron); o.parent = G
    wat = k.mat("pocket", "#7FC4C4", .04, 0, 0, .9, 0, .2, 5, .92); PITCH = LS / TURNS; SPD = tr((20.0, 0), (20.4, 1), ease=False)
    turn = lambda t: 0 if t < 20 else (t - 20) * 1.35 * math.tau
    x.bake(rot, "rotation_euler", lambda t: (0, 0, -turn(min(t, 28.0))), t0=19.5, t1=34)
    for i in range(TURNS): o = k.ball(1, (0, 0, 0), wat, (.40, .50, .30)); o.parent = G; o.rotation_euler[2] = au; x.bake(o, "location", lambda t, i=i: (-.36 * math.cos(au), -.36 * math.sin(au), (i * PITCH + (turn(min(t, 28)) / math.tau * PITCH)) % LS), t0=19.5, t1=34, cuts=[20 + ((TURNS - i) + j * TURNS) / 1.35 for j in range(2) if 20 + ((TURNS - i) + j * TURNS) / 1.35 < 28]); vis([o], [(20.35, 28)])
    cr = [k.box((.16, .9, .12), (0, .42, LS + .75), beam), k.cyl(.06, .7, (0, .82, LS + 1.1), beam)]; x.par(cr, rot); out = k.tube([tuple(s1 + ax * -.25 + V((0, 0, -.35))), tuple(s1 + V((.55, 0, -.55))), tuple(s1 + V((1.0, 0, -1.4))), tuple(s1 + V((1.2, 0, -3.0)))], .27, jetm); vis([out], [(20.9, 28.2)])
    fr = x.beams("frame", [((OX + .1, s * .95, -3), (OX + .1, s * .95, 1.9), .2) for s in (-1, 1)] + [((OX + .1, -1.05, 1.0), (OX + .1, 1.05, 1.0), .2)] + [((OX - 1.3, s * 2.1, 1.35), (OX + 3.0, s * 2.1, 1.35), .16) for s in (-1, 1)], beam, .01); deckp = [k.box((.42, 1.7, .08), (OX + .2 + i * .46, -1.85, 1.47), plank, .01) for i in range(6)]
    k.key(G, "location", SC0, tuple(s0 + V((2.5, -2, 9))), "SINE"); k.key(G, "location", 20.25, tuple(s0 + V((0, 0, .25))), "QUAD", "EASE_IN"); k.key(G, "location", 20.33, tuple(s0)); k.key(G, "location", 33.45, tuple(s0), "QUAD", "EASE_IN"); k.key(G, "location", SC1, tuple(s0 + V((3, 0, 12)))); vis([G, fr, *deckp], [(SC0, SC1)]); k.sound("wood", 20.25, 1); k.sound("impact", 20.27, -4)
    for i in range(23): t = 21.0 + i * .3; splash(t, tuple(s1 + V((1.25, 0, -2.6))), .75, 5, (1, 0, 0), sound=i % 4 == 0, gain=-4)
    # waves against the wall, bulging, cracks, beams
    for i, t in enumerate((22.9, 23.3, 23.75, 24.05, 24.5, 24.95, 25.5)): splash(t, ((-4, 1, -2, 3, -.5, 2, -3)[i], -OY - .3, .3), 2.1, 20, (.5, 2.4, 1.5), gain=1);
    for t in (24.2, 24.8, 25.4): k.sound("wood", t, 3); k.sound("rock", t + .1, -4)
    for i in range(8): t = 24.4 + i * .18; a = -3.6 + i; s = (-1) ** i; o = k.tube([(a, s * (IY - .5), -.5), (a, s * (IY - 1.2), -.55), (a, s * (IY - 1.9), -1.2), (a, s * (IY - 2.3), -2.6)], .06, jetm); vis([o], [(t, 26.8)]); burst(t, (a, s * (IY - .6), -.3), bark, 5, 2.5, (.03, .09), BED, 2)
    bt = A("brace") + .02; braces = []
    beamf = beam.copy(); beamf.name = "braces"
    for i, a in enumerate((0, -2.1, 2.1, -4.1, 4.1)):
        t = bt + (0, .22, .42, .62, .8)[i]; o = k._mesh("brace", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=.23, radius2=.21, depth=2 * IY - .4), beamf, (a, 0, .55), .02, True, True); o.rotation_euler = (math.pi / 2, 0, 0); o.data.materials.append(cut); x.fall(o, t, 8, .32, .06); vis([o], [(t - .32, 37.05)]); braces.append(o); k.sound("thud", t, 2); k.dust(t, (a, -IY + .4, .6), .9); k.dust(t, (a, IY - .4, .6), .9)
    for s in (-1, 1): o = k.box((2 * IX - .5, .24, .3), (0, s * (IY - .36), .5), beamf, .02); x.fall(o, bt - .1, 7, .3); vis([o], [(bt - .4, 37.1)])
    x.flash(beamf, A("brace") + .1, A("beams", end=True) - .75)

    # ================================================================ E: dry box, mud, digging
    mud, nt, b = new("mud"); geo = nt.nodes.new("ShaderNodeNewGeometry"); P = geo.outputs["Position"]; c, r, h = sockets(nt, "brown_mud_03", 2.4, P); wet = rng(nt, nz(nt, P, .9, 4), .42, .56); nt.links.new(mix(nt, wet, mix(nt, 1.0, c, (1.5, 1.2, .95), "MULTIPLY"), mix(nt, 1.0, c, (.7, .58, .46), "MULTIPLY")), b.inputs["Base Color"]); nt.links.new(rng(nt, wet, 0, 1, .7, .1), b.inputs["Roughness"]); bump(nt, b, h, 1, .1)
    q_ = [-IX + .1 + i * .2 for i in range(52)]; w_ = [-IY + .1 + i * .2 for i in range(36)]; holes = [V((-.6, .2))]
    floor = x.grid("floor", q_, w_, lambda a, c: BED + .22 * noise.fractal(V((a * .5, c * .5, 1)), .8, 2, 4), mud); floor.shape_key_add(name="Basis"); sk = floor.shape_key_add(name="bulge")
    for i, v in enumerate(floor.data.vertices): d = math.hypot(v.co.x + .6, (v.co.y - .2) * 1.15); sk.data[i].co = v.co + V((0, 0, .42 * math.exp(-((d - 1.95) / .45) ** 2) - .5 * (1 if d < 1.3 else 0)))
    s2 = floor.shape_key_add(name="dug")
    for i, v in enumerate(floor.data.vertices): s2.data[i].co = v.co + V((0, 0, .5 * noise.fractal(V((v.co.x * .9, v.co.y * .9, 5)), .8, 2, 4)))
    tS = A("sink"); dig = tr((A("dig") - .15, 0), (34.8, -2.75)); x.bake(floor, "location", lambda t: (0, 0, dig(t)))  # before the shape keys: object and shape keys share one action, bake only sees the first owner
    k.key(sk, "value", tS, 0, "SINE"); k.key(sk, "value", A("mud") + .15, 1, "SINE"); k.key(sk, "value", 33.95, 1, "SINE"); k.key(sk, "value", 34.3, 0, "SINE"); k.key(s2, "value", 33.95, 0, "SINE"); k.key(s2, "value", 34.4, 1, "SINE"); vis([floor], [(9, 35.2)]); mudf = x.flash(mud, A("mud"), A("mud", end=True) - .1)
    rk, nt, b = new("bedrock"); geo = nt.nodes.new("ShaderNodeNewGeometry"); c, r, h = sockets(nt, "dry_riverbed_rock", 3.4, geo.outputs["Position"]); nt.links.new(mix(nt, 1.0, c, (1.35, 1.25, 1.15), "MULTIPLY"), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .55; bump(nt, b, h, 1, .16)
    x.grid("rock", q_, w_, lambda a, c: ROCK - .02 + .16 * noise.fractal(V((a * .7, c * .7, 9)), .8, 2, 4), rk); x.flash(rk, A("firm") + .02, A("firm") + .2)
    soilm = k.tex("brown_mud_03", 2.4, tint=(1.0, .82, .66)); pit = x.boxes("pit", [((0, s * (IY + .28), -5.2), (2 * IX + 1, .2, 4.4)) for s in (-1, 1)] + [((s * (IX + .28), 0, -5.2), (.2, 2 * IY + 1, 4.4)) for s in (-1, 1)], soilm)
    fishm = k.mat("fish", "#8FA3A8", .18, .35, 0, .8); fin = k.mat("fin", "#C4683C", .4); fish = []
    for i, (a, c) in enumerate(((1.2, -1.5), (-2.9, 1.5), (2.6, 1.8), (-2.6, -2.3))):
        g = k.group([k.ball(1, (0, 0, 0), fishm, (.34, .075, .13)), k.add("tail", [(-.28, 0, 0), (-.52, 0, .15), (-.46, 0, 0), (-.52, 0, -.15)], [(0, 1, 2), (0, 2, 3)], fin), k.add("fin", [(-.1, 0, .1), (.12, 0, .11), (-.06, 0, .22)], [(0, 1, 2)], fin), k.ball(.018, (.25, -.06, .03), k.mat("eye", "#120F0E", .08))], name="fish"); g.scale = (1.35,) * 3
        x.bake(g, "location", lambda t, a=a, c=c, i=i: (a, c, BED + .2 + .55 * abs(math.sin(t * 5.2 + i)) ** 1.5), t0=23, t1=35); x.bake(g, "rotation_euler", lambda t, i=i: (1.45, .9 * math.sin(t * 10.4 + i), i + .3 * math.sin(t * 4)), t0=23, t1=35); vis([g], [(23.2, 34.15)])
    # the stone that sinks
    tq = [(A("stone") - .02, BED + .62), (A("stone") + .22, BED + 1.76), (A("pier", 2) + .02, BED + 2.9)]; sinkz = tr((tS - .1, 0), (tS + .25, -.35), (A("mud"), -2.0), (A("mud") + .3, -2.15)); ST = x.empty("sinker", (-.6, .2, 0)); x.bake(ST, "location", lambda t: (-.6, .2, sinkz(t) + (max(0, t - 33.75) * 34 if t > 33.75 else 0)), t0=30, t1=34.4); x.bake(ST, "rotation_euler", lambda t: (RAD(-5) * smooth(tS, A("mud"), t), RAD(9) * smooth(tS, A("mud"), t), 0), t0=30, t1=34.4)
    for i, (t, z) in enumerate(tq): o = block((2.0, 1.7, 1.12), 50 + i); o.location = (0, 0, z); o.rotation_euler[2] = R.uniform(-.07, .07); o.parent = ST; x.fall(o, t, 7, .32, .04); vis([o], [(t - .32, 34.15)]); k.sound("thud", t, 2); burst(t, (-.6, .2, BED + .2), clod, 7, 3.5, (.04, .12), BED)
    for t in (tS, tS + .35, tS + .7, A("mud")): burst(t, (-.6, -1.0, BED + .15), clod, 9, 2.6, (.05, .14), BED, 3); k.sound("dirt", t, 1)
    # digging
    for i in range(110): t = A("dig") - .1 + i / 110 * 1.0; a, c = R.uniform(-4.4, 4.4), R.uniform(-3, 3); o = k.rock(R.uniform(.09, .3), i % 40, clod); x.throw(o, t, (a, c, BED + dig(t) + .2), (R.uniform(-2, 2) + a * .5, -2 + R.uniform(-2.5, 1.5), R.uniform(6, 10.5)), ROCK, (6, 5, 4), 1.4); k.hide(o, t, t + 1.4)
    for i in range(5): t = 34.15 + i * .16; a, c = -3.4 + i * 1.7, (-1) ** i * 1.4; g = k.group([k.model("wicker_basket_01", (0, 0, 0), i * 40, 3.0)] + [k.rock(.24, 5 + j, clod) for j in range(3)] + [k.cyl(.03, 14, (0, 0, 7.3), rope)]); [setattr(q, "location", (R.uniform(-.25, .25), R.uniform(-.2, .2), .28)) for q in g.children[1:4]]; k.key(g, "location", t, (a, c, -4.4), "SINE"); k.key(g, "location", t + .9, (a, c, 8), "SINE"); vis([g], [(t, t + .9)])
    for t in (34.15, 34.4, 34.7): k.sound("dirt", t, 2)
    k.sound("rock", A("firm"), 1)

    # ================================================================ F: the pier
    def courses(cx=0, cy=0, seed=0, lo=-5.2):
        """Block positions of the finished pier, bottom course first."""
        out_ = []; r = random.Random(seed); H = 1.2; n = 8
        for c in range(n):
            z = lo + H * (c + .5); nx = 4 if c % 2 else 3; ws = [2 * PX / nx] * nx
            for i in range(nx):
                for j in range(2): out_.append((c, (cx - PX + (i + .5) * 2 * PX / nx, cy + (j - .5) * PY, z), (2 * PX / nx - .03, PY - .03, H - .03)))
        return out_
    rows_ = courses(); fast = [b_ for b_ in rows_ if b_[0] < 4]; t0s, t1s = A("and", 3) + .12 if len([w for w in k.words if w["w"] == "and"]) > 2 else 35.6, 37.25; stonep = stone.copy(); stonep.name = "stoneP"
    for i, (c, p, sz) in enumerate(fast): t = 35.62 + (t1s - 35.62) * i / len(fast); o = block(sz, 100 + i % 14, stonep, .04, .07); o.location = p; x.fall(o, t, 9, .36, .04); vis([o], [(t - .36, 1e9)]); [k.sound("thud", t, 0) for _ in (1,) if i % 3 == 0]; [k.dust(t, (p[0], p[1], p[2] - .5), 1.0, n=7) for _ in (1,) if i % 2 == 0]
    x.flash(stonep, A("blocks"), A("blocks") + .28)
    def merged(items, name, mat, seed=0):
        """Many blocks in one mesh, for the parts nobody sees arrive."""
        vs, fs = [], []
        for i, (c, p, sz) in enumerate(items):
            o = block(sz, seed + i % 23, None, .04, .07); n0 = len(vs); vs += [tuple(v.co + V(p)) for v in o.data.vertices]; fs += [tuple(n0 + q for q in f.vertices) for f in o.data.polygons]; bpy.data.objects.remove(o)
        o = k.add(name, vs, fs, mat, True); o.data.set_sharp_from_angle(angle=.7); return o
    pierm = snowcap(x.island(solid("pierstone", "worn_rock_natural_01", 2.6, (.84, .83, .82), .95, 1.02, .07), .72, 1.22)); nt = pierm.node_tree; g_ = nt.nodes.new("ShaderNodeNewGeometry"); s_ = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g_.outputs["Position"], s_.inputs[0]); wetf = rng(nt, mth(nt, "ADD", s_.outputs["Z"], mth(nt, "MULTIPLY", nz(nt, g_.outputs["Position"], 1.1, 5), 1.3)), 1.25, 2.5); bs = nt.nodes["Principled BSDF"].inputs["Base Color"]; nt.links.new(mix(nt, wetf, mix(nt, 1.0, bs.links[0].from_socket, (.30, .36, .22), "MULTIPLY"), bs.links[0].from_socket), bs)
    main = merged([b_ for b_ in rows_ if b_[0] > 3], "pierup", pierm); vis([main], [(WIN, 1e9)]); capb = [(9, (0, 0, TOP - .3), (2 * PX + .5, 2 * PY + .5, .5))]; cap1 = merged(capb, "cap", pierm, 7); vis([cap1], [(WIN, MOD)])
    def nosecourse(z, i, mat):
        v, f = [], []
        for half in (-1, 1):
            n0 = len(v); pts = [(-PX, 0), (-PX, half * PY), (-PX - NOSE * .5, half * PY * .56), (-PX - NOSE, 0)]; pts = pts if half < 0 else pts[::-1]
            for zz, sh_ in ((z - .585, .03), (z - .54, 0), (z + .54, 0), (z + .585, .03)): cx_ = sum(p[0] for p in pts) / 4; cy_ = sum(p[1] for p in pts) / 4; v += [(cx_ + (p[0] - cx_) * (1 - sh_), cy_ + (p[1] - cy_) * (1 - sh_) + half * .012, zz) for p in pts]
            f += [tuple(n0 + q for q in (0, 1, 2, 3)), tuple(n0 + 12 + q for q in (3, 2, 1, 0))] + [(n0 + r_ * 4 + (q + 1) % 4, n0 + r_ * 4 + q, n0 + r_ * 4 + 4 + q, n0 + r_ * 4 + 4 + (q + 1) % 4) for r_ in range(3) for q in range(4)]
        o = k.add("nose", v, f, mat); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if e.calc_length() > .8], cuts=3, use_grid_fill=True); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for q in bm.verts: q.co += noise.noise_vector(q.co * 1.4 + V((i * 5, 0, 0))) * .035
        bm.to_mesh(o.data); bm.free(); return o
    nosem = pierm.copy(); nosem.name = "nosestone"; SNOW.append(next(q for q in nosem.node_tree.nodes if q.type == "VALUE").outputs[0]); noses = []
    for c in range(8): o = nosecourse(-5.2 + 1.2 * (c + .5), c, nosem); t = 40.95 + max(0, c - 4) * .24 + (.12 if c == 4 else 0) if c > 3 else 40.9; x.fall(o, t, 8, .34, .04); vis([o], [(t - .34, 1e9)]); noses.append(o); [(k.sound("thud", t, 2), k.dust(t, (-PX - 1.4, 0, -5.2 + 1.2 * c), 1.8, "#D5DADD"), splash(t, (-PX - 1.6, -1.5, .1), 1.1, 8, sound=False)) for _ in (1,) if c > 3]
    x.flash(nosem, A("cutwater"), A("cutwater", end=True) - .3)
    pm = [o_ for o_ in SNOW];
    # ice
    icem = k.mat("ice", "#E3EFF4", .45, 0, 0, .2, 0, .5, 2.2); iceb = k.mat("icedge", "#8FC3D6", .15, 0, 0, .7); floes = []; tI = A("ice") - .02
    def floemesh(seed, r_):
        r = random.Random(seed); n = r.randint(13, 18); pts = []
        for j in range(n): a = (j + r.uniform(-.3, .3)) / n * math.tau; q = r_ * (.86 + .3 * noise.noise(V((math.cos(a) * 1.4, math.sin(a) * 1.4, seed * 3.1)))) * r.uniform(.9, 1.06); pts.append((q * math.cos(a), .8 * q * math.sin(a)))
        h = .13 + .05 * r_; vs = [(a * .93, c * .93, h + r.uniform(-.015, .025)) for a, c in pts] + [(a, c, h - .06) for a, c in pts] + [(a * 1.03, c * 1.03, -.05) for a, c in pts] + [(a * .9, c * .9, -h * 1.9) for a, c in pts] + [(0, 0, h + .04)]
        fs = [(j, (j + 1) % n, 4 * n) for j in range(n)] + [(q * n + j, (q + 1) * n + j, (q + 1) * n + (j + 1) % n, q * n + (j + 1) % n) for q in range(3) for j in range(n)] + [tuple(range(4 * n - 1, 3 * n - 1, -1))]
        o = k.add("floe", vs, fs, icem); o.data.materials.append(iceb); o.data.polygons.foreach_set("material_index", [0] * (2 * n) + [1] * (2 * n + 1)); return o
    heroF = None
    def flow(t, x0, y0, r_, tin, sp_, hitt=None):
        a = x0 + sp_ * (t - tin); y = y0; rx = 0; front = -PX - r_ * .85
        if hitt is not None:                                  # these run into the flat wall and pile up, then slide off the new nose
            if t < 41.05:
                if a > front: d = a - front; a = front + .15 * math.sin(min(d, 3)); rx = -min(.75, d * .22)
            else: u = t - 41.05; sg = 1 if y0 >= 0 else -1; a = front + sp_ * max(0, u - .15) * .9; y = y0 + sg * (PY + 1.1 + r_) * smooth(0, .75, u); rx = -.75 * (1 - smooth(0, .4, u))
        else:
            sg = 1 if y0 >= 0 else -1; edge = PY + r_ * .95 + .35; y = y0 + sg * max(0, edge - abs(y0)) * smooth(-PX - NOSE - 3.2, -PX - .2, a);
        return a, y, rx
    r = random.Random(77)
    for i in range(64):
        big_ = i < 5; r_ = (2.1, 1.9, 1.7, 1.5, 1.8)[i] if big_ else r.uniform(.45, 1.5); sp_ = 7.4 if big_ else r.uniform(4.6, 6.0); y0 = (0.1, -1.1, 1.2, -.4, .8)[i] if big_ else r.choice((-1, 1)) * r.uniform(.3, 19) ** 1.0; hitt = tI + (0, .22, .38, .62, .85)[i] if big_ else None
        if big_: tin = hitt; x0 = -PX - r_ * .85
        else:
            tin = WIN; x0 = r.uniform(-52, 14)
            if abs(y0) < PY + r_ + .4 and x0 + sp_ * (41.3 - WIN) > -PX - NOSE - 3: x0 = -PX - NOSE - 4 - sp_ * (41.3 - WIN) - r.uniform(0, 9)
        o = floemesh(i, r_); ph1 = r.uniform(0, 6); x.bake(o, "location", lambda t, q=(x0, y0, r_, tin, sp_, hitt), ph1=ph1: (*flow(t, *q)[:2], .02 + .07 * math.sin(t * 2.4 + ph1) + max(0, -flow(t, *q)[2]) * .9), t0=WIN, t1=SPR + 1.2); x.bake(o, "rotation_euler", lambda t, q=(x0, y0, r_, tin, sp_, hitt), ph1=ph1: (.03 * math.sin(t * 2 + ph1), flow(t, *q)[2] + .04 * math.sin(t * 1.7 + ph1), ph1 + .25 * (t - WIN) * (0 if q[5] else 1)), t0=WIN, t1=SPR + 1.2); vis([o], [(WIN, SPR + .5)])
        if big_: burst(hitt, (-PX - .1, y0, .7), icem, 18, 5, (.06, .24), -1.5, 6, 1.3, (-3, -1, 0)); burst(hitt + .02, (-PX - .1, y0, 1.6), stone, 7, 4, (.05, .16), -2, 4, 1.3, (-3, 0, 0)); splash(hitt, (-PX - .6, y0, .2), 1.9, 16, (-2, 0, 1.5), gain=1); k.sound("impact", hitt, 2 if i == 0 else -1)
        if i == 0: heroF = lambda t, q=(x0, y0, r_, tin, sp_, hitt): V((*flow(t, *q)[:2], .5))
    k.sound("glass", tI + .02, -5); k.sound("rock", tI + .05, 1)
    for i in range(7): t = 42.1 + i * .22; splash(t, (-PX - NOSE - .1, 0, .15), 1.0, 7, (1.5, (-1) ** i * 2.4, .5), sound=i % 3 == 0, gain=-3)
    for f in SNOW:
        for t, v in ((0, 0), (WIN - .04, 0), (WIN, 1), (SPR - .1, 1), (SPR + .5, 0)): k.key(f, "default_value", t, v, "LINEAR")

    # ================================================================ G: more piers, wooden road, today
    c_ = x.coll("fullpier", [merged(rows_, "p", pierm, 3)] + [nosecourse(-5.2 + 1.2 * (c + .5), c, pierm) for c in range(8)]); capc = x.coll("capc", [merged(capb, "pc", pierm, 9)])
    for i, y in enumerate((14, -14, 28, -28)): t = A("do") + .02 + i * .21; e = x.inst(c_, (0, y, 0)); x.fall(e, t, 17, .42, .12); vis([e], [(t - .42, 1e9)]); e2 = x.inst(capc, (0, 0, 0)); e2.parent = e; vis([e2], [(t - .42, MOD)]); k.sound("impact", t, 0); k.sound("splash", t + .02, 1); [splash(t, (a, y + s * 2.4, .2), 2.2, 13, sound=False) for a in (-4.5, 3.4) for s in (-1, 1)]; k.dust(t, (0, y, 0), 3.5, "#E3EDEE", 10)
    x.flash(pierm, A("Five") + .02, A("piers", end=True) - .1); x.flash(nosem, A("Five") + .02, A("piers", end=True) - .1)
    abut = []; abm = solid("abutstone", "mossy_sandstone", 3.4, (1.5, 1.36, 1.2), .98, 1.02, .1); waym = solid("waystone", "ganges_river_pebbles", 2.4, (1, .95, .88), .98, 1.02)
    for s in (-1, 1):
        ze = land(0, s * 66); pts = [(s * 35.5, -4), (s * 35.5, TOP - .1), (s * 46, TOP - .1), (s * 66, ze - .2), (s * 66, -4)]; o = x.side("abut", [(p, z) for p, z in pts], -3.6, 3.6, abm); o.rotation_euler[2] = math.pi / 2; o2 = x.side("way", [(s * 35.5, TOP - .1), (s * 46, TOP - .1), (s * 66, ze - .2), (s * 66, ze + .08), (s * 46, TOP + .12), (s * 35.5, TOP + .12)], -3.2, 3.2, waym); o2.rotation_euler[2] = math.pi / 2; vis([o, o2], [(47.05, 1e9)]); abut += [o, o2]
    DZ = TOP + .55; roman = []; L0, L1 = A("lay") - .22, A("top") + .1; along = lambda t: -36 + 72 * smooth(L0, L1 + .2, t) ** 1.0
    when = lambda y: next((L0 + i * .01 for i in range(400) if along(L0 + i * .01) >= y), L1 + .2)
    edges = [-37, -28, -14, 0, 14, 28, 37]
    for a, b_ in zip(edges, edges[1:]):
        t = when(a + 2) - .1; o = x.beams("girder", [((q, a, DZ - .2), (q, b_, DZ - .2), .34, .42) for q in (-2.6, -1.3, 0, 1.3, 2.6)] + [((q, m_ + s * (abs(b_ - a) / 2 - 1.95), 2.7), (q, m_ + s * 1.9, DZ - .35), .26, .3) for m_ in ((a + b_) / 2,) for q in (-2.6, 0, 2.6) for s in (-1, 1)] + [((q, (a + b_) / 2 - 2.2, DZ - .46), (q, (a + b_) / 2 + 2.2, DZ - .46), .26, .3) for q in (-2.6, 0, 2.6)], beam, .012); x.fall(o, t, 6, .32, .05); vis([o], [(t - .32, MOD)]); roman.append(o); k.sound("wood", t, 1); k.sound("thud", t + .03, -1)
    roadm = plank.copy(); roadm.name = "road"; y = -37.0; i = 0
    while y < 37: t = when(y) + R.uniform(0, .05); o = k.box((6.7 + R.uniform(-.15, .15), .46, .11), (R.uniform(-.05, .05), y, DZ + .07), roadm, .015); x.fall(o, t, R.uniform(3, 5), .28, .04); vis([o], [(t - .28, MOD)]); y += .485; i += 1; [k.sound("wood", t, -6) for _ in (1,) if i % 9 == 0]
    rail = [];
    for s in (-1, 1):
        for a, b_ in zip(edges, edges[1:]): t = when(b_) + .12; o = x.beams("rail", [((s * 3.15, a + (b_ - a) * q / 5, DZ), (s * 3.15, a + (b_ - a) * q / 5, DZ + 1.15), .15) for q in range(5)] + [((s * 3.15, a, DZ + h), (s * 3.15, b_, DZ + h), .1, .13) for h in (.55, 1.1)], beam, .01); x.fall(o, t, 3, .26); vis([o], [(t - .26, MOD)])
    x.flash(roadm, A("road") + .02, A("road", end=True) - .02)
    # one plank that is far too short
    o = k.box((.5, 5.2, .1), (0, 0, 0), plank, .012); tp0 = 45.35; x.bake(o, "location", lambda t: (-.6, -1.2 - 2.6 * smooth(tp0, tp0 + .45, t) - 1.2 * max(0, t - tp0 - .45), TOP + .08 - (4.9 * max(0, t - tp0 - .5) ** 2)), t0=44, t1=47); x.bake(o, "rotation_euler", lambda t: (1.6 * max(0, t - tp0 - .42) ** 1.3, 0, 0), t0=44, t1=47); vis([o], [(44.2, tp0 + 1.55)]); splash(tp0 + 1.5, (-.6, -6.2, .1), 1.5, 14)
    # people and carts
    skinm = k.mat("skin", "#F0B592", .45); tun = [k.mat(f"tunic{i}", c, .85) for i, c in enumerate(("#F1EADB", "#B4402C", "#D9A441", "#6F8F4E", "#4E6E9E"))]; hairm = [k.mat(f"hair{i}", c, .7) for i, c in enumerate(("#3A2618", "#7A4A25", "#C9B79A"))]
    def person(i):
        g = x.empty("person"); m = tun[i % 5]; o = [k._mesh("tunic", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.33, radius2=.17, depth=.95), m, (0, 0, .98), .06, True), k.ball(1, (0, 0, 1.38), m, (.24, .17, .14)), k.ball(.17, (0, 0, 1.72), skinm), k.ball(1, (0, .03, 1.77), hairm[i % 3], (.185, .17, .15)), k.cyl(.19, .05, (0, 0, 1.0), k.mat("belt", "#5B3A22", .6))]; x.par(o, g); sw = []
        for s in (-1, 1):
            for z_, L_, r_, mm in ((.55, .5, .065, skinm), (1.42, .55, .055, skinm)): e = x.empty("limb", (s * (.11 if z_ < 1 else .27), 0, z_), g); q = k.cyl(r_, L_, (0, 0, -L_ / 2), mm, .02, 14); q.parent = e; sw.append((e, s if z_ < 1 else -s)); [setattr(k.ball(1, (0, -.05, -L_), k.mat("boot", "#5B3A25", .5), (.075, .13, .05)), "parent", e) for _ in (1,) if z_ < 1]
        for e, s in sw: fc = e.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.55*sin(frame/30*6.4+{i})"
        return g
    def cart(i):
        g = x.empty("cart"); o = [k.box((1.5, 2.3, .14), (0, 0, .95), plank, .02)] + [k.box((.08, 2.3, .5), (s * .74, 0, 1.25), plank, .02) for s in (-1, 1)] + [k.box((1.5, .08, .5), (0, s * 1.12, 1.25), plank, .02) for s in (-1, 1)] + [k.tube([(s * .5, -1.1, .95), (s * .45, -2.6, 1.0)], .05, beam) for s in (-1, 1)]; x.par(o, g)
        for s in (-1, 1): w = x.empty("wheel", (s * .9, .1, .62), g); q = k.cyl(.62, .12, (0, 0, 0), beam, .02, 28); q.rotation_euler[1] = math.pi / 2; q.parent = w; q = k.cyl(.12, .3, (0, 0, 0), iron); q.rotation_euler[1] = math.pi / 2; q.parent = w; [setattr(k.box((.15, .09, 1.1), (0, 0, 0), oldplank, .01), "parent", w) for _ in (1,)]; fc = w.driver_add("rotation_euler", 0); fc.driver.expression = "frame/30*2.6"
        for j in range(3): q = k.model("wine_barrel_01" if i % 2 else "wooden_crate_01", (-.35 + .35 * (j % 2) * 2, -.6 + .55 * j, 1.02), 0, .8); q.parent = g
        return g
    walkers = []
    for i in range(15):
        g = cart(i) if i in (2, 7, 11) else person(i); s = 1 if i % 2 else -1; y0, sp_ = -36 + i * 5.1, R.uniform(1.35, 1.7); xx = s * (1.0 if i in (2, 7, 11) else R.uniform(.8, 2.4))
        if s > 0: y0 = 40 - i * 4.6
        g.rotation_euler[2] = 0 if s > 0 else math.pi; x.bake(g, "location", lambda t, y0=y0, s=s, sp_=sp_, xx=xx: (xx, y0 - s * sp_ * (t - 49), DZ + .13), t0=49, t1=MOD + .1); vis([g], [(49.35, MOD)])
        if i in (2, 7, 11): q = person(i + 3); q.rotation_euler[2] = g.rotation_euler[2]; x.bake(q, "location", lambda t, y0=y0, s=s, sp_=sp_, xx=xx: (xx, y0 - s * sp_ * (t - 49) - s * 2.5, DZ + .13), t0=49, t1=MOD + .1); vis([q], [(49.35, MOD)])
    # today: stone arches, road, cars
    archm = solid("archstone", "mossy_sandstone", 3.2, (1.9, 1.35, 1.08), .98, 1.02, .1); pts = [(-37, 3.2), (-37, 7.2), (37, 7.2), (37, 3.2)]; low = []
    for a, b_ in zip(edges[::-1], edges[::-1][1:]):
        m_ = (a + b_) / 2; hw = abs(a - b_) / 2 - (1.95 if abs(a) < 37 and abs(b_) < 37 else 1.0); low += [(m_ + hw * math.cos(q / 14 * math.pi), 3.2 + 3.0 * math.sin(q / 14 * math.pi)) for q in range(15)]
    body = x.side("arches", pts[:3] + [(37, 3.2)] + low, -3.5, 3.5, archm); body.rotation_euler[2] = math.pi / 2; par = [k.box((.45, 76, 1.05), (s * 3.45, 0, 7.75), archm, .04) for s in (-1, 1)] + [k.box((.75, 76, .2), (s * 3.45, 0, 8.32), stone, .04) for s in (-1, 1)]; asp = k.tex("asphalt_02", 2.4); walk = k.mat("walk", "#A9A39A", .85, 0, 0, 0, 0, .2, 20)
    mod = [body, *par, k.box((4.9, 150, .1), (0, 0, 7.25), asp, 0), *[k.box((.95, 150, .22), (s * 2.75, 0, 7.31), walk, .02) for s in (-1, 1)], x.boxes("dash", [((0, -70 + i * 3, 7.31), (.13, 1.5, .012)) for i in range(48)], k.mat("paint", "#F4F4EE", .6))] + [x.side("ramp", [(s * 36, 3), (s * 36, 7.2), (s * 58, 7.2), (s * 75, 1), (s * 36, 1)], -3.6, 3.6, archm) for s in (-1, 1)]
    for o in mod[-2:]: o.rotation_euler[2] = math.pi / 2
    lampm, glow = k.mat("lamppost", "#2E3A38", .4, .6), k.mat("lampglass", "#FFF3D0", .3, 0, 0, 0, .8)
    for i in range(8):
        for s in (-1, 1): y = -35 + i * 10; mod += [k.cyl(.07, 3.6, (s * 3.45, y, 10.1), lampm), k.box((.34, .34, .5), (s * 3.45, y, 12.05), glow, .05), k.box((.44, .44, .09), (s * 3.45, y, 12.35), lampm, .02)]
    vis(mod, [(MOD, 1e9)]); glass = k.mat("carglass", "#1B2830", .05, 0, 0, .8); tire = k.mat("tire", "#1C1C1E", .8); hub = k.mat("hub", "#C9CCD0", .3, .8); lightw, lightr = k.mat("headlamp", "#FFF8E0", .2, 0, 0, 0, .8), k.mat("tail", "#C3150F", .3, 0, 0, 0, .3)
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
    for i, (c, kind) in enumerate((("#C8261D", "car"), ("#F2C21B", "bus"), ("#2F6DB3", "car"), ("#F1F1EC", "car"), ("#3C7D4B", "car"), ("#C8261D", "bus"), ("#D9782B", "car"), ("#2B2F36", "car"), ("#7FB6C9", "car"))):
        g = car(c, kind); s = 1 if i % 2 else -1; y0 = s * (32 - i * 7.5) if i < 5 else s * (-10 + (i - 5) * 13); g.rotation_euler[2] = 0 if s > 0 else math.pi; x.bake(g, "location", lambda t, y0=y0, s=s: (s * 1.2, y0 - s * 7.0 * (t - 57), 7.3), t0=MOD - .2); vis([g], [(MOD, 1e9)])
    k.sound("car", A("traffic"), 1); k.sound("car", A("crosses") - .1, -2)

    # ================================================================ the builder
    J = k.builder(scale=1.3); HID = (0, 0, -60); gz = lambda a, c: DZ + .13
    plk = k.box((2.7, .75, .1), (0, 0, 0), plank, .015); tf = tK + .06; land_t = tK + .72; fly0, fly1 = V((.4, 0, 3.95)), V((6.2, -3.2, .32))
    def surf(t): return fly1 + V((5.4 * (t - land_t), -.9 * (t - land_t), .12 * math.sin(t * 11)))
    path = [(0, 0, (.75, -.1, 1.6), 25, 0), (.86, 1.14, (-.85, 0, 2.75), 20, .8), (2.22, 2.55, (.75, 0, 3.9), 15, .9)]
    def Bpos(t):
        """Where the builder stands: position, heading."""
        if t < tK:
            p, rz = V(path[0][2]), path[0][3]
            for a, b_, q, r_, arc in path[1:]:
                if t >= b_: p, rz = V(q), r_
                elif t > a: u = (t - a) / (b_ - a); p = p.lerp(V(q), u) + V((0, 0, arc * 4 * u * (1 - u))); rz = rz + (r_ - rz) * u
            if t > 3.02: h_ = max(0, .45 * math.sin(max(0, min(1, (t - 3.04) / .34)) * math.pi)) + sum(max(0, .3 * math.sin(max(0, min(1, (t - q) / .26)) * math.pi)) for q in (3.5, 3.8)); p = p + V((0, 0, h_))
            a = RAD(lean(t)); piv = V((1.4, 0, -.7)); q = p - piv; return V((q.x * math.cos(a) + q.z * math.sin(a), q.y, -q.x * math.sin(a) + q.z * math.cos(a))) + piv, rz, a
        if t < land_t: u = (t - tK) / (land_t - tK); s0_ = Bpos(tK - .001)[0]; return s0_.lerp(fly1, u) + V((0, 0, 2.6 * u * (1 - u) * 2)), 15 + 60 * u, u * math.tau
        if t < 7.75: return surf(t), 75, .12 * math.sin(t * 7)
        for a, b_, fn in sched:
            if a <= t < b_: return fn(t)
        return V(HID), 0, 0
    fix = lambda p, r_, l=0: (lambda t: (V(p), r_, l)); sway = lambda t: BED + .02
    sched = [(9.2, 11.9, lambda t: (RP(t) + V((0, 0, .16)), -35 + 50 * math.sin(t * 3) * (1 if t > tL else 0), .08 * math.sin(t * 9) if t > tL else 0)),
             (14.9, 18.35, lambda t: (V((-1.3 - .35 * math.sin((t - 15) * 1.8), -gb - .05, -4.87 + 5.8 * (.34 + .66 * CT(t)) + .28 * abs(math.sin((t - 15) * 6.6)))), 10, 0)),
             (19.9, 23.55, fix((8.35, -1.6, 1.52), 180)), (23.55, 26.1, lambda t: (V((-.5, IY - 1.25 - .85 * bendk(t), BED + .1)), 0, -.16 - .1 * bendk(t))), (26.1, 27.9, fix((-1.2, .8, BED + .1), 25)),
             (27.9, 31.2, lambda t: (V((.35, .9, BED + .1 + .2 * abs(math.sin((t - 28) * 5)) * (1 if 30.5 < t < 31.1 else 0))), -20 + 35 * smooth(28.6, 30.4, t), 0)), (31.2, 33.95, fix((1.7, 1.2, BED + .06), -30)),
             (33.95, 35.3, lambda t: (V((-2.6, 1.7, BED + .1 + dig(t))), 35, .12)),
             (WIN, 40.6, lambda t: (V((-1.0 + (.25 * math.sin(t * 24) * math.exp(-3 * (t - tI)) if t > tI else 0), -.6, TOP - .04)), -45, .10 * math.sin(t * 17) * math.exp(-1.8 * (t - tI)) if t > tI else 0)), (40.6, SPR - .1, fix((-1.6, -.5, TOP - .04), -80)),
             (SPR - .1, 46.75, fix((.8, .2, TOP - .04), 10)), (46.75, 49.35, fix((.8, .2, TOP - .04), 10)), (49.35, MOD, lambda t: (V((-2.0, -1.5, DZ + .13 + .38 * abs(math.sin((t - 49.5) * 5.2)) * (1 if t < 52.6 else 0))), -50, 0)), (MOD, 99, lambda t: (V((-2.75, -9, 7.43 + .2 * abs(math.sin(t * 5)))), -60, 0))]
    cuts = [q for a, b_, _ in sched for q in (a, b_) if 0 < q < END] + [7.75]; x.bake(J["root"], "location", lambda t: tuple(Bpos(t)[0]), cuts); x.bake(J["root"], "rotation_euler", lambda t: (Bpos(t)[2] if t > 7.75 else 0, 0 if t > 7.75 else Bpos(t)[2], RAD(Bpos(t)[1])), cuts)
    x.bake(plk, "location", lambda t: tuple(surf(max(t, tf)) - V((0, 0, .1))) if t > tf else (-1, 1.9, .4), t1=8.5); x.bake(plk, "rotation_euler", lambda t: (.1 * math.sin(t * 8), -.12, -.16), t1=8.5); vis([plk], [(tf, 7.75)]); splash(land_t, (6.4, -3.3, .3), 1.8, 16, (3, 0, 0)); [splash(land_t + .12 * i, tuple(surf(land_t + .12 * i) + V((-1.2, 0, 0))), .9, 6, (2, 0, 0), sound=False) for i in range(1, 8)]
    REST, CH = x.REST, x.CHEER
    def side(p):
        """Arms below the shoulder open the other way than raised arms."""
        return {n: (v[0], -v[1]) if n[:3] == "arm" and isinstance(v, tuple) and abs(v[0]) < 90 and abs(v[1]) >= 20 else v for n, v in p.items()}
    stand = lambda t, **p: k.pose(J, t, .03, **side({**REST, **p})); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **side(p))
    stand(0, armR=(-20, -95), armL=(10, 100), legL=(-18, 0), body=(8, 6)); [P_(.05 + i * .2, .2, armR=(-20, -95 - 30 * (-1) ** i), armL=(10, 100 - 30 * (-1) ** i), body=(9 * (-1) ** i, 8 * (-1) ** i)) for i in range(4)]
    P_(.86, .12, legL=-40, legR=25, kneeL=50, kneeR=30, armR=(-140, -30), armL=(-140, 30)); P_(1.12, .15, **{**REST, "armR": (0, -70), "armL": (0, 70)}); P_(2.2, .12, legL=-45, legR=25, kneeL=55, armR=(-140, -30), armL=(-140, 30)); P_(2.55, .15, **{**REST, "armR": (-60, -40), "armL": (-60, 40)}); P_(3.05, .15, **{**REST, **CH}); x.wave(J, 3.4, 3, .22)
    P_(4.2, .15, **{**REST, "armR": (-110, -20), "armL": (-110, 20), "head": (15, 0)}); [P_(4.6 + i * .17, .17, armR=(-10 - 50 * (i % 2), -90), armL=(-60 + 50 * (i % 2), 90), legL=(-20 * (i % 2), 0), body=(6, 14 * (-1) ** i)) for i in range(7)]; P_(tK, .15, armR=(-170, -40), armL=(-170, 40), legL=(-50, 0), legR=(30, 0), kneeL=60); P_(land_t - .08, .15, **{**REST, "armR": (0, -95), "armL": (0, 95), "legL": (-35, 0), "legR": (30, 0), "kneeL": 45, "kneeR": 30}); [P_(6.75 + i * .22, .2, armR=(-25 * (-1) ** i, -95), armL=(25 * (-1) ** i, 95), body=(0, 10 * (-1) ** i)) for i in range(5)]
    stand(9.2, armR=(-60, -20), armL=(-60, 20)); [P_(tL + .05 + i * .18, .18, armR=(-150 + 40 * (i % 2), -30), armL=(-110 - 40 * (i % 2), 30), head=(-10, 40 * (-1) ** i)) for i in range(7)]
    stand(14.9); [P_(14.95 + i * .238, .22, legL=-55 if i % 2 else 0, kneeL=70 if i % 2 else 0, legR=0 if i % 2 else -55, kneeR=0 if i % 2 else 70, armR=(-40 if i % 2 else 30, -35), armL=(30 if i % 2 else -40, 35)) for i in range(11)]; P_(17.45, .2, **{**REST, **CH})
    stand(19.9); [P_(20.0 + i * .185, .185, armR=(-70 - 35 * math.cos(i * math.pi / 2), -8), armL=(-70 - 35 * math.cos(i * math.pi / 2 + .5), 8), elbowR=-35 - 25 * math.sin(i * math.pi / 2), elbowL=-35 - 25 * math.sin(i * math.pi / 2), body=(8 + 8 * math.sin(i * math.pi / 2), 0)) for i in range(19)]
    stand(23.55, armR=(150, -25), armL=(150, 25), legL=(-35, 0), kneeL=30, legR=(-15, 0)); [P_(24 + i * .16, .16, head=(12, 25 * (-1) ** i), body=(-6 - 3 * (i % 2), 0)) for i in range(12)]; stand(26.1, **x.HEAD); P_(27.2, .3, **REST)
    stand(27.9, armR=(0, -20), armL=(0, 20), head=(-25, -30)); P_(28.7, .6, head=(-22, 35), armR=(-10, -60), armL=(-10, 60)); P_(30.4, .2, **{**REST, **CH}); stand(31.2, armR=(-15, -45), armL=(-15, 45)); P_(32.5, .25, head=(25, -25)); P_(33.0, .2, **x.HEAD)
    stand(33.95, armR=(-50, -8), armL=(-70, 8), elbowR=-30, elbowL=-20, body=(20, 0)); [P_(34.0 + i * .16, .15, armR=(-30 - 70 * (i % 2), -8), armL=(-50 - 70 * (i % 2), 8), body=(28 - 26 * (i % 2), 14 * (i % 2))) for i in range(8)]; sp_ = k.model("rusted_spade_01", (0, -.12, -.25), 0, 1.0); sp_.parent = J["elbowL"]; sp_.rotation_euler = (2.7, 0, 0); vis([sp_], [(33.95, 35.3)])
    stand(WIN, armR=(-55, 25), armL=(-55, -25), elbowR=-100, elbowL=-100); [P_(37.6 + i * .15, .15, body=(3, 5 * (-1) ** i)) for i in range(12)]; P_(tI - .02, .12, armR=(-40, -100), armL=(-40, 100), legL=(-30, 0), body=(-18, 0)); [P_(tI + .15 + i * .15, .15, armR=(-20 - 50 * (i % 2), -90), armL=(-70 + 50 * (i % 2), 90), body=(12 * (-1) ** i, 0)) for i in range(4)]; stand(40.6, armR=(-85, -5)); P_(42.4, .2, **{**REST, **CH})
    stand(SPR - .1); P_(44.6, .25, armR=(-25, -60), armL=(-25, 60), elbowR=-50, elbowL=-50, head=(0, -30)); P_(45.2, .2, armR=(-70, -5), armL=(-70, 5), elbowR=0, elbowL=0, body=(16, 0), head=(20, 0)); P_(46.2, .2, **{**REST, **x.HEAD}); P_(47.1, .2, **{**REST, **CH}); stand(49.35, **CH); x.wave(J, 50.2, 9, .28); stand(MOD, **CH); x.wave(J, MOD + .2, 9, .28)

    # ================================================================ camera: one flight
    dy = lambda t: V((0, max(-30, min(30, along(t) - 3)), DZ)); sf = lambda t: surf(max(t, land_t)) + V((.4, 0, 1.2)) if t > land_t else Bpos(t)[0] + V((0, 0, 1)); tka = lambda t: trunk_at(min(t, tK)) + V((3.0, 0, .9)); fa = lambda t: heroF(min(t, tI)) + V((2.5, 0, .7)); rel = lambda fn, t, o: tuple(fn(t) + V(o))
    k.fly([
        (0, (4.6, -8.0, 1.0), (.5, -.3, 2.3), 25, "cut", -20), (.42, (-5.2, -6.6, 1.0), (0, 0, 2.9), 25, .75), (1.42, (-7.5, -9.5, 8.2), (.4, 1.0, 1.0), 25, .7, -14), (2.45, (3.4, -5.4, 7.4), (0, 0, 3.8), 26, .5), (3.2, (-3.6, -4.4, 5.3), (.1, 0, 4.4), 26, .55, 24),
        (3.98, (-4.9, -6.0, .75), (-.2, 0, 1.4), 26, .45), (4.72, (8.6, -6.6, 1.3), (.6, 0, 2.7), 26, .55), (5.12, rel(tka, 5.5, (-5.6, -2.0, 1.7)), tka, 26, .38, 0), (tK - .1, (5.4, -10.4, 2.6), (1.6, -.6, 1.9), 25, .3, 14), (6.35, rel(sf, 6.85, (3.4, -5.6, 1.5)), sf, 27, .5, 16),
        (7.1, (9.5, -9.0, 3.2), (.6, -.8, .7), 25, .65), (8.0, (-6.2, -7.0, 1.7), (-2.6, -3.4, 1.0), 26, .6, 9), (8.9, (-2.5, -9.5, 13.5), (0, 0, -.4), 27, .7), (9.75, (3.9, 1.9, .75), (-1.5, .1, -.7), 23, .6, 7), (11.0, (-12.5, -11, 7.5), (0, 0, .2), 27, .85),
        (12.4, (11.5, -9.5, 2.6), (.5, -.6, .8), 25, .85), (13.75, (3.5, -9.2, 4.4), (.6, -4.2, .8), 26, .7), (14.75, (-4.4, -7.7, 5.0), (-1.1, -4.25, .9), 26, .7, 10), (16.6, (13.5, -13.5, 8.6), (0, 0, .2), 28, .8, 9),
        (18.5, (12.5, -9.0, 4.4), (4.0, -.2, .9), 27, .8), (19.75, (11.8, 3.4, 4.3), (7.9, -.7, 2.5), 27, .65, 9), (20.45, (-.6, -2.6, 3.6), (3.9, 0, .1), 26, .6, 9), (21.3, (14, -5.2, 1.2), (7.0, -.2, .8), 27, .7), (22.2, (-9.5, -8.6, 4.2), (-.6, -.2, -1.1), 26, .75, 8), (23.3, (-5.5, -10.5, 1.3), (-.5, -4.6, .9), 25, .6, 10),
        (24.05, (-4.5, -1.9, .9), (.9, 1.9, -.9), 21, .6, 5), (25.95, (-7.4, -8.4, 7.2), (0, 0, .1), 26, .5, 9), (27.3, (3.5, -7.4, 9.0), (0, 0, -1.6), 25, .7), (28.15, (-3.7, -2.2, -1.9), (.3, .8, -1.3), 23, .75, 9), (29.75, (-9.5, -10.5, 7.8), (0, 0, -1.3), 26, .85, 10), (31.0, (-4.2, -2.5, -.4), (-.3, .3, -1.5), 24, .55, 8),
        (32.3, (-3.6, -2.6, -2.1), (-.4, .2, -2.2), 25, .55, 10), (33.65, (-5.0, -5.4, 6.4), (0, .2, -3.4), 25, .5, 12), (34.5, (-3.9, -2.5, -3.3), (.4, .3, -4.9), 24, .5, 10), (35.2, (-2.3, -3.2, 8.2), (.2, .1, -3.4), 25, .6, 10), (36.35, (-4.0, -2.6, 1.7), (.2, .1, -2.6), 23, .6, 9),
        (WIN, (9.5, -12.0, 2.2), (-.6, 0, 2.6), 26, "cut", -9), (38.4, rel(fa, 39.0, (-7.0, -2.6, 2.7)), lambda t: fa(t) + V((1.5, .4, 0)), 27, .7, 0), (tI - .12, (-9.4, -7.6, 1.6), (-3.2, -.3, 1.5), 25, .32, 12), (40.45, (-12.5, -5.5, 4.4), (-3.8, 0, 2.0), 26, .6, 10), (41.75, (-14.0, 1.8, 2.0), (-4.6, 0, 1.6), 28, .6, 8), (42.75, (-10.6, -3.5, 9.5), (-4.6, 0, .2), 27, .65, 8),
        (43.6, (-11.5, -13.0, 5.0), (0, 0, 2.6), 27, .8, 8), (44.75, (3.2, -4.0, 7.0), (-.1, -.6, 5.3), 25, .65, 10), (45.95, (-23, -25, 11), (0, 1, 1.4), 27, .85, 9), (47.65, rel(dy, 48.3, (-9.0, -6.5, 3.4)), dy, 25, .6, 0), (49.4, (-6.6, -7.2, 7.8), (-1.6, -.8, 6.4), 25, .7, 9), (50.85, (-30, -27, 13), (0, 2, 3.4), 27, .95, 9),
        (52.25, (-44, -40, 23), (0, 14, 4), 28, .95, 7), (53.35, (-13.5, -34, 2.2), (-1.8, -4, 2.2), 27, .8, -5), (54.75, (-10.6, -3.2, 1.5), (-5.2, 0, 1.5), 27, .8, 6), (MOD + .12, (9.5, -8.4, 3.4), (0, -.5, 5.4), 24, .75, 10), (57.2, (7.8, -13, 11.4), (0, -1, 7.7), 26, .7, 10), (58.2, (44, -46, 24), (0, 0, 4), 28, 1.3, 6)])
