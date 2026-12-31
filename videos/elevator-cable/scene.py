"""What if your elevator cable snaps? One tower in an American downtown, elevator shaft open to the street side.
The box runs at x = BX, the counterweight at x = WX, the drive wheel sits between them on the roof (z 157). The building with its open rooms is on the right (x > 2.9),
the city is on the left and behind the steel frame. The front (-y) is open. Floor n is at z = 3.6 n. The 1854 fair hall is a separate set at x = X0."""
import bpy, bmesh, functools, math, os, random, sys
from mathutils import Vector, noise
from extras import Extras, RAD
LITE = os.environ.get("LITE") == "1"
BX, WX, WR, ZS, FH, NF, DECK = -1.25, 1.35, 1.3, 157.0, 3.6, 43, 155.0   # box, weight, wheel radius, wheel height, floor height, floors, roof
SX, SY = .05, 1.25                                                      # drive wheel axis, middle of the shaft
RL, RR_ = -2.55, .05                                                    # rails of the box
GX, GY, GZ, GR = -3.6, .15, 156.45, .55                                 # governor wheel
FZ = 150.0                                                              # where the single rope frays
X0 = 3000.0                                                             # fair hall
def sm(a, b, v): u = max(0.0, min(1.0, (v - a) / (b - a))); return u * u * (3 - 2 * u)

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(31); V = Vector; vis, flash, boxes, beams, inst, bake, tr = x.vis, x.flash, x.boxes, x.beams, x.inst, x.bake, x.track; END = x.END
    k.grade = ("AgX - Medium High Contrast", .30)
    # ================================================================ the clock
    SNAP = A("snaps"); HIT = A("go") + .06; BACK = 7.3; SIX = A("six"); ONE = A("snaps", 2); HEAVY = A("heavy"); SMOKE = A("motor") + .1
    STACK = A("stack") - .1; DOWN0, DOWN1 = A("Only") - .1, A("matches") + .5; HALF = A("half"); ALONE = A("alone") - .35; QUIT = A("quits"); UP0 = A("fall") - .12; UP1 = A("up", 2) + .16
    BRK = A("brake"); DIES = A("dies"); SHUT = A("slams") + .1; ALL = A("six", 2) - .1; GONE = A("go", 2); TOAST = A("toast"); REW0, REW1 = A("Here's") - .3, A("trick") + .1
    JAW = A("brakes", 2); THIN = A("thin"); GOV = A("wheel"); FALL = A("Fall", 1) if False else A("fast") - .4; SWING = A("swing"); LOCK = A("lock"); YANK = A("yanks"); WEDGE = A("wedges"); STOP = A("rails") + .25; PANC = A("pancake")
    CATCH = A("Only", 2); PIT = A("pit"); SHOCK = A("giant") + .08; LAND = A("absorber") + .15; CON = A("Congrats"); HALL = A("In", 4) - .1; CHOP = A("ax") + .04; DROP = CHOP + .12
    # height of the box floor
    def H(t):
        if t < SNAP + .04: return 144.0
        if t < HIT: return 144.0 * (1 - ((t - SNAP - .04) / (HIT - SNAP - .04)) ** 2)
        if t < BACK: return .12 * abs(math.sin((t - HIT) * 16)) * math.exp(-(t - HIT) * 7)
        if t < BACK + 1.05: return 144.0 - 3.6 * (1 - sm(BACK - .3, BACK + 1.05, t))
        if t < DOWN0:
            v = 144.0
            for i in range(6): v -= .05 * math.exp(-max(0, t - SIX - i * .1) * 9) * (t > SIX + i * .1)
            if t > ONE: v -= .32 * math.exp(-(t - ONE) * 2.6) * abs(math.sin((t - ONE) * 7))
            v -= .75 * sm(HEAVY - .5, HEAVY + .15, t) * (1 - sm(STACK + .9, STACK + 2.0, t)); v -= .10 * math.sin((t - HEAVY) * 22) * math.exp(-(t - HEAVY) * 3) if t > HEAVY else 0
            if t > A("Now"): v += .42 * math.sin((t - A("Now")) * 3.1) * math.exp(-(t - A("Now")) * .55)
            return v
        if t < UP0: return 144.0 - 3.6 * sm(DOWN0, DOWN1, t) + (.62 * sm(A("counterweight's") + .1, A("heavier") + .2, t) + .03 * math.sin(t * 19) * sm(QUIT - 1.2, QUIT, t))
        if t < UP1: return 141.0 + 10.55 * ((t - UP0) / (UP1 - UP0)) ** 1.8
        if t < UP1 + .9: return 151.55 - .12 * abs(math.sin((t - UP1) * 15)) * math.exp(-(t - UP1) * 6)
        if t < GONE: return 151.55 - 7.55 * sm(UP1 + .9, UP1 + 2.0, t) - (.06 * abs(math.sin((t - ALL) * 25)) if t > ALL else 0)
        if t < REW0: return 144.0 - 5.2 * (t - GONE) ** 2
        if t < REW1: return H(REW0 - 1e-4) + (144.0 - H(REW0 - 1e-4)) * sm(REW0, REW1, t)
        if t < FALL: return 144.0 - (.05 * math.exp(-(t - JAW) * 8) if t > JAW else 0)
        if t < A("The", 5) - .2 if False else t < 54.6: return 144.0 - 30.0 * ((t - FALL) / (54.6 - FALL)) ** 1.4
        if t < WEDGE + .2: return 114.0 - 17.0 * (t - 54.6)
        z1 = 114.0 - 17.0 * (WEDGE + .2 - 54.6); d = STOP - WEDGE - .2
        if t < CATCH - .05: u = min(1, (t - WEDGE - .2) / d); return z1 - 17.0 * d * (u - u * u / 2) + (.07 * math.sin((t - STOP) * 26) * math.exp(-(t - STOP) * 6) if t > STOP else 0)
        zs = z1 - 17.0 * d / 2
        if t < CATCH + 1.25: return zs + (15.5 - zs) * sm(CATCH - .05, CATCH + 1.25, t)
        a, b = CATCH + 1.25, LAND
        if t < b: return 15.5 - 15.85 * sm(a - .8, b + .5, t) / sm(a - .8, b + .5, b) if False else 15.5 + (-.35 - 15.5) * ((t - a) / (b - a)) ** 1.25
        if t < CON: return -.35 - .55 * math.sin(min(1, (t - b) / .75) * math.pi) * (1 if t < b + .75 else 0)
        if t < CON + .95: return -.35 + .35 * sm(CON - .1, CON + .3, t)
        return 46.0 * sm(CON + .95, HALL + 1.9, t)
    # height of the counterweight
    W = lambda t: 288.2 - H(t) if t < GONE else 144.2 - 5.2 * (t - GONE) ** 2 if t < REW0 else 144.2 if t < CATCH - .1 else 151.0 - max(0, H(t))
    C = lambda t: V((BX, 1.15, H(t) + 1.3))
    GW = [SY + (i - 2.5) * .16 for i in range(6)]
    SPIN = []; th = 0.0; prev = H(0)                      # drive wheel angle, one value per frame
    for i in range(x.LAST + 2):
        t = i / k.fps; h = H(t); free = (SNAP < t < BACK) or (GONE < t < REW1) or (FALL < t < CATCH + .3)
        th += (h - prev) / WR if not free and abs(h - prev) < 5 else 0; prev = h; SPIN.append(th)
    spin = lambda t: SPIN[min(len(SPIN) - 1, int(t * k.fps + .5))]

    # ================================================================ sky, haze, night
    k.sky("kloofendal_48d_partly_cloudy_puresky", 215, 1.0, 5.2, 46, 40); n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; l.new(env.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0])
    hz = bpy.data.node_groups.new("haze", "ShaderNodeTree"); hz.interface.new_socket("S", in_out="INPUT", socket_type="NodeSocketShader"); hz.interface.new_socket("S", in_out="OUTPUT", socket_type="NodeSocketShader")
    hn, hl = hz.nodes, hz.links; hi, ho, cd, mr, em, mx = (hn.new(q) for q in ("NodeGroupInput", "NodeGroupOutput", "ShaderNodeCameraData", "ShaderNodeMapRange", "ShaderNodeEmission", "ShaderNodeMixShader"))
    mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Max"].default_value = 90, 1100, .84; em.inputs[0].default_value = (.50, .64, .82, 1); HAZE = em.inputs[1]
    hl.new(cd.outputs["View Distance"], mr.inputs["Value"]); hl.new(mr.outputs[0], mx.inputs[0]); hl.new(hi.outputs[0], mx.inputs[1]); hl.new(em.outputs[0], mx.inputs[2]); hl.new(mx.outputs[0], ho.inputs[0])
    ng = bpy.data.node_groups.new("night", "ShaderNodeTree"); ng.interface.new_socket("V", in_out="OUTPUT", socket_type="NodeSocketFloat"); nv, no = ng.nodes.new("ShaderNodeValue"), ng.nodes.new("NodeGroupOutput"); ng.links.new(nv.outputs[0], no.inputs[0]); NIGHT = nv.outputs[0]
    def haze(m):
        q, w = m.node_tree.nodes, m.node_tree.links; out = q["Material Output"]; src = out.inputs[0].links[0].from_socket; g = q.new("ShaderNodeGroup"); g.node_tree = hz; w.new(src, g.inputs[0]); w.new(g.outputs[0], out.inputs[0]); return m
    def look(t, sun, sc, col, st, h_, w_):
        for o, p, v in ((k.sun.data, "energy", sun), (k.sun.data, "color", sc), (tint.inputs[7], "default_value", (*col, 1)), (bg.inputs[1], "default_value", st), (HAZE, "default_value", h_), (NIGHT, "default_value", w_)): k.key(o, p, t, v, "SINE")
    DAY, DSK, OFF = (5.2, (1, .88, .72), (1, 1, 1), 1.0, .95, 0), (1.5, (1, .52, .28), (.42, .40, .62), .62, .30, 1.0), (1.2, (1, .52, .28), (.30, .33, .58), .50, .20, 0)
    look(0, *DAY); look(A("When") - .35, *DAY); look(A("When") + .2, *DSK); look(DIES - .02, *DSK); look(DIES + .08, *OFF); look(DIES + .16, *DSK); look(DIES + .24, *OFF); look(A("Pretty") + .1, *OFF); look(A("Pretty") + .7, *DAY)

    # ================================================================ materials
    white, dark, black = k.mat("white", "#F1EFE8", .45), k.mat("darkm", "#2A2D31", .5), k.mat("tirem", "#1B1C1E", .8, 0, 0, 0, 0, .2, 60); steel, chrome = k.mat("steel", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .14, 1); glass = k.mat("glass", "#2B4350", .06, .1, 0, .8)
    brushed = k.mat("brushed", "#AEB6BC", .30, .85, 0, 0, 0, .06, 90); red, yel, ink = k.mat("red", "#C3261C", .32, 0, 0, .7), k.mat("yelp", "#F4BC12", .35, 0, 0, .5), k.mat("ink", "#1F1E1D", .6); orange = k.mat("orange", "#EE6A12", .35, 0, 0, .5); blue = k.mat("blue", "#1F5FA8", .3, 0, 0, .7)
    wood = k.tex("wood_planks", 1.5, tint=(1.9, 1.5, 1.05)); conc = x.patchy(k.tex("brushed_concrete", 2.8, tint=(1.45, 1.4, 1.3), bump=1.0, spec=.2, sat=.6).copy(), .5, .75, 1.08); brick = x.patchy(k.tex("factory_brick", 2.4, tint=(1.35, .92, .78), bump=1).copy(), .25, .8, 1.1)
    walk = haze(x.patchy(k.tex("concrete_pavement", 2.4, tint=(1.35, 1.3, 1.2), bump=.8, spec=.2, sat=.7).copy(), .06, .82, 1.1)); asph = haze(x.patchy(x.twoscale(k.tex("asphalt_02", 6.0, tint=(1.15, 1.15, 1.2), spec=.2).copy(), .3), .03, .8, 1.12)); paint = haze(k.mat("paint", "#E8E7E0", .6)); painty = haze(k.mat("painty", "#E3AE18", .6))
    grass = haze(x.patchy(x.twoscale(k.tex("leafy_grass", 3.0, tint=(.55, .84, .32), bump=.8, spec=.1, sat=.85).copy(), .31), .06, .7, 1.15)); roofm = haze(x.patchy(k.tex("brushed_concrete", 5, tint=(1.25, 1.2, 1.12), spec=.15, sat=.5).copy(), .07, .8, 1.12))
    frame_ = x.island(k.mat("framem", "#39655F", .45, .2, 0, .3, 0, .1, 12), .85, 1.12); slabm = k.mat("slab", "#D8D2C5", .7, 0, 0, 0, 0, .12, 14); railm = k.mat("railm", "#C3CACE", .22, 1)
    soil = x.twoscale(x.soil(((-9, (.55, .47, .38)), (-5.0, (.58, .46, .33)), (-2.2, (.60, .40, .25)), (-.9, (.42, .30, .21)), (-.35, (.45, .43, .40)), (.5, (.50, .48, .45))), 2.4, 4.0, .6, -9, .5), .37)
    def ropemat(name, col, f=60, dk=.35):
        """Twisted strands: slanting dark lines round the rope."""
        m = k.mat(name, col, .42, .75); q, w = m.node_tree.nodes, m.node_tree.links; tc, sp, at, a1, a2, s1, mr_, hs = (q.new("ShaderNode" + p) for p in ("TexCoord", "SeparateXYZ", "Math", "Math", "Math", "Math", "MapRange", "HueSaturation")); g = q.new("ShaderNodeNewGeometry"); s2 = q.new("ShaderNodeSeparateXYZ")
        w.new(tc.outputs["Object"], sp.inputs[0]); at.operation = "ARCTAN2"; w.new(sp.outputs[1], at.inputs[0]); w.new(sp.outputs[0], at.inputs[1]); a1.operation = "MULTIPLY"; a1.inputs[1].default_value = 6; w.new(at.outputs[0], a1.inputs[0]); w.new(g.outputs["Position"], s2.inputs[0])
        a2.operation = "MULTIPLY_ADD"; a2.inputs[1].default_value = f; w.new(s2.outputs[2], a2.inputs[0]); w.new(a1.outputs[0], a2.inputs[2]); s1.operation = "SINE"; w.new(a2.outputs[0], s1.inputs[0]); mr_.inputs["From Min"].default_value, mr_.inputs["To Min"].default_value = -1, dk; w.new(s1.outputs[0], mr_.inputs["Value"])
        hs.inputs["Color"].default_value = q["Principled BSDF"].inputs["Base Color"].default_value; w.new(mr_.outputs[0], hs.inputs["Value"]); w.new(hs.outputs[0], q["Principled BSDF"].inputs["Base Color"]); return m
    ropem, ropet, ropeh = ropemat("ropem", "#B9BEC0", 70), ropemat("ropet", "#F07A1E", 90, .55), ropemat("ropeh", "#C29A5B", 40)
    ropem.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = .6; [m.node_tree.nodes["Principled BSDF"].inputs.__getitem__("Metallic").__setattr__("default_value", 0) for m in (ropet, ropeh)]
    def facade(name, wall, gl, fw, fh, mu, m0, m1, rough=.75):
        """Endless window grid on any box, in its own coordinates. Lit at night."""
        m = k.mat(name, wall, rough); q, w = m.node_tree.nodes, m.node_tree.links; b = q["Principled BSDF"].inputs; tc, sp, sn, oi = (q.new("ShaderNode" + p) for p in ("TexCoord", "SeparateXYZ", "SeparateXYZ", "ObjectInfo")); w.new(tc.outputs["Object"], sp.inputs[0]); w.new(tc.outputs["Normal"], sn.inputs[0])
        def M(op, a, c=None, d=None):
            e = q.new("ShaderNodeMath"); e.operation = op
            for i, v in enumerate((a, c, d)):
                if v is None: continue
                if isinstance(v, (int, float)): e.inputs[i].default_value = v
                else: w.new(v, e.inputs[i])
            return e.outputs[0]
        side = M("GREATER_THAN", M("ABSOLUTE", sn.outputs[0]), .5); top = M("LESS_THAN", M("ABSOLUTE", sn.outputs[2]), .5); u = M("ADD", M("MULTIPLY", sp.outputs[1], side), M("MULTIPLY", sp.outputs[0], M("SUBTRACT", 1, side))); uu, zz = M("DIVIDE", M("ADD", u, 500), fw), M("DIVIDE", sp.outputs[2], fh); fu, fz = M("FRACT", uu), M("FRACT", zz)
        win = M("MULTIPLY", M("MULTIPLY", M("MULTIPLY", M("GREATER_THAN", fu, mu), M("LESS_THAN", fu, 1 - mu)), M("MULTIPLY", M("GREATER_THAN", fz, m0), M("LESS_THAN", fz, m1))), top); cb, wn = q.new("ShaderNodeCombineXYZ"), q.new("ShaderNodeTexWhiteNoise")
        w.new(M("FLOOR", uu), cb.inputs[0]); w.new(M("FLOOR", zz), cb.inputs[1]); w.new(M("ADD", M("MULTIPLY", oi.outputs["Random"], 97), side), cb.inputs[2]); w.new(cb.outputs[0], wn.inputs[0]); rn = wn.outputs["Value"]
        gm, cm = q.new("ShaderNodeMix"), q.new("ShaderNodeMix"); gm.data_type = cm.data_type = "RGBA"; c_ = k.mat("tmp" + gl, gl).node_tree.nodes["Principled BSDF"].inputs[0].default_value; gm.inputs[6].default_value = c_; gm.inputs[7].default_value = (.55, .56, .52, 1); w.new(M("MULTIPLY", M("GREATER_THAN", rn, .74), .75), gm.inputs[0])
        hs = q.new("ShaderNodeHueSaturation"); hs.inputs["Color"].default_value = b["Base Color"].default_value; w.new(M("ADD", M("MULTIPLY", oi.outputs["Random"], .5), .72), hs.inputs["Value"]); w.new(hs.outputs[0], cm.inputs[6]); w.new(gm.outputs[2], cm.inputs[7]); w.new(win, cm.inputs[0]); w.new(cm.outputs[2], b["Base Color"]); w.new(M("SUBTRACT", rough, M("MULTIPLY", win, rough - .10)), b["Roughness"])
        g = q.new("ShaderNodeGroup"); g.node_tree = ng; b["Emission Color"].default_value = (1, .72, .36, 1); w.new(M("MULTIPLY", M("MULTIPLY", win, M("LESS_THAN", rn, .55)), M("MULTIPLY", g.outputs[0], .75)), b["Emission Strength"]); return haze(m)
    FAC = [facade(*a) for a in (("f0", "#B9A78E", "#22323E", 3.0, 3.6, .24, .25, .80), ("f1", "#8A5C49", "#1D2A33", 2.6, 3.4, .28, .22, .74), ("f2", "#D9D6CD", "#27414F", 2.2, 3.6, .14, .18, .86), ("f3", "#4C5B66", "#46606E", 1.8, 3.8, .07, .10, .94, .4), ("f4", "#C9C2B2", "#2A3B46", 4.2, 3.6, .10, .34, .82), ("f5", "#6E5A4A", "#1F2B33", 2.8, 3.5, .30, .20, .78), ("f6", "#46555F", "#64808F", 1.6, 4.0, .05, .06, .96, .3))]

    # ================================================================ helpers
    def lathe(name, prof, mat, seg=56, axis="y", loc=(0, 0, 0), smooth=True):
        """Closed outline (radius, position along the axis) turned round the axis."""
        m = len(prof); v = []; f = []
        for i in range(seg):
            a = i / seg * math.tau; c, s = math.cos(a), math.sin(a); v += [(r * c, p, r * s) if axis == "y" else (r * c, r * s, p) for r, p in prof]
        for i in range(seg):
            j = (i + 1) % seg; f += [(i * m + q, i * m + (q + 1) % m, j * m + (q + 1) % m, j * m + q) for q in range(m)]
        o = k.add(name, v, f, mat, smooth); o.data.set_sharp_from_angle(angle=.6); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.location = loc; return o
    ring = lambda name, r0, r1, w, mat, loc=(0, 0, 0), seg=56, axis="y": lathe(name, [(r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2)], mat, seg, axis, loc)
    def par(o, p): o.parent = p; return o
    k.dust(.0, (0, 0, -500), .1, "#4A4644", 1); k.dust(.0, (0, 0, -500), .1, "#CDB9A0", 1); smk, dst = k.mats["dust#4A4644"], k.mats["dust#CDB9A0"]
    def smoke(t0, t1, loc, rate=.09, size=.5, rise=3.4, m=smk, seed=1, drift=(-1.2, .8), a=.55):
        r = random.Random(seed); t = t0; rate *= .55; a *= .5; size *= 1.15
        while t < t1:
            q = k.ball(.3, (0, 0, 0), m); q.visible_shadow = False; p = V(loc) + V((r.uniform(-.3, .3), r.uniform(-.3, .3), 0)); L = r.uniform(1.2, 1.9); vis([q], [(t, t + L)]); s = size * r.uniform(.8, 1.3)
            k.key(q, "location", t, tuple(p), "SINE", "EASE_OUT"); k.key(q, "location", t + L, tuple(p + V((drift[0] * L * r.uniform(.5, 1.3), drift[1] * L, rise * r.uniform(.7, 1.2))))); k.key(q, "scale", t, (s * 1.1,) * 3, "LINEAR"); k.key(q, "scale", t + L, (s * 3.4,) * 3); k.key(q, "color", t, (1, 1, 1, a), "LINEAR"); k.key(q, "color", t + L, (1, 1, 1, 0)); t += rate
    sparkm = k.mat("spark", "#FFC04A", .4, 0, 0, 0, 14)
    def sparks(t, loc, n_=14, dir_=(0, -2, 2), spread=2.6, life=.55, seed=0, follow=None):
        r = random.Random(seed + int(t * 100))
        for i in range(n_):
            q = k.box((.008, .008, .062), loc, sparkm, 0); q.name = "sparkbit"; vis([q], [(t, t + life)]); v_ = V(dir_) + V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))) * spread; q.rotation_euler = V((0, 0, 1)).rotation_difference(v_.normalized()).to_euler(); x.throw(q, t, loc, tuple(v_), -900, (0, 0, 0), life)
    def swap(J, shirt, pants, hair="#4A2E1C", hat=None, skin=None):
        """The kit's figure in other clothes."""
        tag = f"{shirt}{pants}{hair}"; new = {"teal": k.mat("s" + shirt, shirt, .8, 0, 0, 0, 0, .2, 160), "navy": k.mat("p" + pants, pants, .85, 0, 0, 0, 0, .2, 200), "stripe": k.mat("s" + shirt, shirt), "hair": k.mat("h" + hair, hair, .6)}
        if skin: new["skin"] = k.mat("k" + skin, skin, .45)
        for o in [*J["hat"].children]: bpy.data.objects.remove(o)
        for o in J["root"].children_recursive:
            for s in o.material_slots:
                if s.material and s.material.name in new: m = new[s.material.name]; s.link = "OBJECT"; s.material = m
        if hat == "top": h = k.mat("tophat", "#17171A", .5); par(k.cyl(.17, .30, (0, .01, .19), h, .02), J["hat"]); par(k.cyl(.27, .025, (0, .01, .04), h, .008), J["hat"]); par(k.cyl(.173, .05, (0, .01, .075), k.mat("hatband", "#5B1F1C", .6), 0), J["hat"])
        if hat == "bowler": h = k.mat("bowler", "#4B3A2C", .6); par(k.ball(1, (0, .01, .03), h, (.185, .195, .17)), J["hat"]); par(k.cyl(.26, .022, (0, .01, .04), h, .008), J["hat"])
        if hat == "bonnet": par(k.ball(1, (0, .05, .0), k.mat("bonnet", "#E9DFCB", .8), (.215, .20, .20)), J["hat"])
        return J
    def person(name, shirt, pants, hair, hat=None, skin=None, skirt=None, **pose):
        J_ = swap(k.builder(), shirt, pants, hair, hat, skin); k.pose(J_, None, **pose)
        if skirt: s_ = lathe("skirt", [(.02, .86), (.19, .86), (.30, .55), (.44, .02), (.02, .02)], k.mat("sk" + skirt, skirt, .85), 40, "z"); s_.parent = J_["root"]
        return x.coll(name, [J_["root"], *J_["root"].children_recursive])

    # ================================================================ the city
    CS = []
    for i in range(16 if not LITE else 12):
        r = random.Random(50 + i); f_ = FAC[i % 7]; o = []; w_, d_ = r.uniform(17, 30), r.uniform(16, 26); h_ = 40.0; z = 0; it = []
        lv = r.choice((1, 2, 3)); hs = [h_] if lv == 1 else [h_ * .62, h_ * .38] if lv == 2 else [h_ * .5, h_ * .3, h_ * .2]
        for j, q in enumerate(hs): s = 1 - .2 * j; o.append(k.box((w_ * s, d_ * s, q), (0, 0, z + q / 2), f_, 0)); o[-1].data.transform(__import__("mathutils").Matrix.Translation((0, 0, z + q / 2))); o[-1].location = (0, 0, 0); z += q; it += [((0, 0, z + .10), (w_ * s + .7, d_ * s + .7, .55)), ((0, 0, z + .42), (w_ * s - .8, d_ * s - .8, .1))]
        s = 1 - .2 * (lv - 1); it += [((r.uniform(-.25, .25) * w_ * s, r.uniform(-.25, .25) * d_ * s, z + .9), (r.uniform(2, 6), r.uniform(2, 5), r.uniform(1.0, 2.2))) for _ in range(5)]; o.append(boxes("rooftop", it, [roofm]))
        if i % 3 == 0: tk = k.cyl(1.9, 2.0, (w_ * .2, d_ * .15, z + 3.0), haze(k.mat("tank", "#7A5638", .85)), 0, 20); o += [tk, lathe("tankroof", [(0.01, 1.0), (2.1, 0), (0.01, 0)], haze(k.mat("tankr", "#5A4636", .8)), 20, "z", (w_ * .2, d_ * .15, z + 4.0))]
        if i % 4 == 1: o.append(k.cyl(.25, 15, (0, 0, z + 7.5), haze(k.mat("mast", "#B8BDC0", .5)), 0, 8))
        CS.append(x.coll(f"bld{i}", o))
    PX, PY = 84.0, 66.0; ground = k.add("ground", [(-1900, -1900, -.02), (1900, -1900, -.02), (1900, 1900, -.02), (-1900, 1900, -.02)], [(0, 1, 2, 3)], asph)
    HX0, HX1, HY = -9.0, 9.0, -14.0                      # the piece of ground in front of the shaft that opens for the pit
    ground.data.clear_geometry(); L_ = 1900; gx, gy = [-L_, HX0, HX1, L_], [-L_, HY, 0.0, 2.75, L_]; gv = [(a, b, -.02) for b in gy for a in gx]; ground.data.from_pydata(gv, [], [(j * 4 + i, j * 4 + i + 1, j * 4 + i + 5, j * 4 + i + 4) for j in range(4) for i in range(3) if not (i == 1 and j in (1, 2))]); ground.data.update()
    blocks, lawnb, marks = [], [], []
    N = 10 if not LITE else 8
    for i in range(-N, N + 1):
        for j in range(-N + 2, N + 2):
            cx, cy = -28 + PX * (i + .5), -18 + PY * (j + .5); own = i == 0 and j == 0; park = i == 0 and j == -1 or (i, j) in ((-2, 1), (3, 2), (-4, -2)); far = math.hypot(cx, cy)
            if own: continue
            blocks.append(((cx, cy, .06), (PX - 13, PY - 13, .16)))
            if park: lawnb.append(((cx, cy, .10), (PX - 19, PY - 19, .12))); continue
            for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                r = random.Random(i * 971 + j * 37 + a * 5 + b * 3); core = math.exp(-(far / 420) ** 2); h_ = 12 + 95 * core * r.uniform(.35, 1.25) + (95 * core if r.random() < .14 else 0) + 16 * r.random()
                if j < 0: h_ = min(h_, 62)                # nothing tall between the far camera and the tower
                if i == -1 and j in (0, 1): h_ = min(h_, (74, 96)[j])
                if j == 0 and i == 1: h_ = min(h_, 105)
                inst(CS[r.randrange(len(CS))], (cx + a * 17.6, cy + b * 13.0, .1), r.choice((0, 180)), (r.uniform(.92, 1.08), r.uniform(.84, .92), h_ / 40.0))
    boxes("blocks", blocks, walk); boxes("parks", lawnb, grass)
    for i in range(-4, 5):                               # lane marks on the near streets
        cx = -28 + PX * i; marks += [((cx, y_, .0), (.22, 3.2, .02), 1) for y_ in range(-330, 330, 9) if abs((y_ + 18 + 33) % PY - 33) > 8]
    for j in range(-4, 6): cy = -18 + PY * j; marks += [((x_, cy, .0), (3.2, .22, .02), 1) for x_ in range(-330, 330, 9) if abs((x_ + 28 + 42) % PX - 42) > 8]
    for i in range(-2, 3):
        for j in range(-1, 3):
            cx, cy = -28 + PX * i, -18 + PY * j
            for s in (-1, 1): marks += [((cx - 4.4 + q * 1.25, cy + s * 8.0, .0), (.62, 2.6, .022)) for q in range(8)] + [((cx + s * 8.0, cy - 4.4 + q * 1.25, .0), (2.6, .62, .022)) for q in range(8)]
    boxes("marks", marks, [paint, painty])
    x.hills(1250, 210, "#7F9C8E", 3, 200, 8, 60, base=10, mat=haze(k.mat("hillm", "#5E7F62", .95)))
    T_ = [x.tree(200 + i, (8, 9.5, 7.5)[i], (3.0, 3.4, 2.6)[i], 2600 if not LITE else 900) for i in range(3)]
    for _ in range(70 if not LITE else 45): inst(T_[R.randrange(3)], (R.uniform(-15, 44), R.uniform(-74, -30), .1), R.uniform(0, 360), R.uniform(.8, 1.35))
    for a in range(-20, 48, 9): inst(T_[a % 3], (a + 1.5, -10.6, .1), a * 7, .62) if not HX0 - 2 < a + 1.5 < HX1 + 2 else None
    for b in range(-6, 40, 9): inst(T_[b % 3], (-20, b, .1), b * 9, .66)
    for i in (-1, 1):
        for b in range(-70, 160, 12): inst(T_[(b // 12) % 3], (-28 + i * 8.6 + (PX if i > 0 and b > 60 else 0), b, .1), b, .6)
    # cars: only seen from far above or in the street
    lamp, tail = k.mat("lampm", "#FFF6DC", .2, 0, 0, .6, .5), k.mat("tailm", "#B3161B", .25, 0, 0, .6, .2)
    def car(col):
        m = k.mat("car" + col, col, .22, .2, 0, 1); o = [x.side("body", [(-2.1, .34), (-2.16, .80), (-2.0, .98), (-1.1, 1.08), (-.52, 1.55), (.85, 1.58), (1.62, 1.14), (2.06, 1.06), (2.12, .55), (2.05, .34)], -.88, .88, m, .06), x.side("cwin", [(-.92, 1.12), (-.46, 1.48), (.80, 1.50), (1.36, 1.14)], -.895, .895, glass, .02), k.add("cws", [(-1.10, -.72, 1.12), (-1.10, .72, 1.12), (-.55, .62, 1.55), (-.55, -.62, 1.55), (1.60, -.70, 1.17), (1.60, .70, 1.17), (.92, .62, 1.58), (.92, -.62, 1.58)], [(0, 1, 2, 3), (7, 6, 5, 4)], glass)]
        o.append(boxes("ctrim", [((-2.15, 0, .52), (.12, 1.76, .2), 0), ((2.12, 0, .54), (.12, 1.76, .2), 0)] + [((-2.08, q * .66, .82), (.12, .34, .15), 2) for q in (-1, 1)] + [((2.09, q * .68, .92), (.08, .34, .14), 3) for q in (-1, 1)], [chrome, dark, lamp, tail], .01))
        for c_ in (-1.32, 1.32):
            for q in (-1, 1): e = k.cyl(.33, .22, (c_, q * .78, .33), black, .04, 24); e.rotation_euler[0] = math.pi / 2; o.append(e)
        return x.coll("car" + col, o)
    CARS = [car(c) for c in ("#F1F1EC", "#C8261D", "#2F6DB3", "#E9B51E", "#2B2F36", "#8A949B", "#E9B51E", "#3C7D4B")]
    for i in range(46 if not LITE else 34):
        r = random.Random(900 + i); along = i % 2; ln = r.choice((-2.2, 2.2)); v_ = r.uniform(8, 13) * (1 if ln > 0 else -1); s0 = r.uniform(-260, 260)
        if along: cx = -28 + PX * r.choice((-1, 0, 0, 0, 1)); e = inst(CARS[i % 8], (cx + ln, 0, .0), 90 if v_ < 0 else -90, 1.15); p0, p1 = (cx + ln, s0, 0), (cx + ln, s0 + v_ * 82, 0)
        else: cy = -18 + PY * r.choice((-1, 0, 0, 0, 1)); e = inst(CARS[i % 8], (0, cy - ln, .0), 180 if v_ > 0 else 0, 1.15); p0, p1 = (s0, cy - ln, 0), (s0 + v_ * 82, cy - ln, 0)
        k.key(e, "location", 0, p0, "LINEAR"); k.key(e, "location", 82, p1, "LINEAR")

    # ================================================================ our tower: open rooms on the right of the shaft
    TX0, TX1, RD, TF = 2.95, 13.2, 5.2, -1.0
    ppl = [person("p0", "#B8432F", "#2C3340", "#2B1B12", armR=(-25, -9), armL=(-60, 9), elbowL=-70), person("p1", "#E2B33C", "#46536B", "#7A4A22", skin="#8D5A3C", armR=(0, -12), armL=(0, 12)), person("p2", "#3F6FB0", "#3A3330", "#C9A15A", armR=(-40, -8), elbowR=-80, armL=(0, 10)), person("p3", "#6E4A8C", "#262A33", "#1D1512", skin="#C98B62", armR=(0, -10), armL=(-30, 12), elbowL=-60)]
    wallc = [k.mat(f"wall{i}", c, .8, 0, 0, 0, 0, .05, 20) for i, c in enumerate(("#E8D9BC", "#9FB9B0", "#D98F6C", "#C9CDD3", "#E3C66E", "#7F97B2"))]; floorm = [k.tex("wood_planks", 1.6, tint=(1.5, 1.1, .8)), k.mat("carpet", "#6C7A83", .95, 0, 0, 0, 0, .3, 200), k.mat("tiles", "#DAD7CE", .35)]; picm = [k.mat(f"pic{i}", c, .5) for i, c in enumerate(("#2F6DB3", "#C8621D", "#3C7D4B"))]; warm = k.mat("lampw", "#FFE2A8", .4, 0, 0, 0, 3.0)
    def room(i):
        r = random.Random(70 + i); w_ = TX1 - TX0; o = [boxes("shell", [((w_ / 2, RD - .1 - .0, 1.75), (w_, .2, 3.3), 0), ((w_ - .1, RD / 2 - .5, 1.75), (.2, RD, 3.3), 0), ((w_ / 2, RD / 2 + TF / 2, .02), (w_ - .02, RD - TF - .04, .05), 1)], [wallc[i % 6], floorm[i % 3]])]
        o.append(boxes("roomtrim", [((w_ / 2, RD - .22, .16), (w_, .04, .18), 0), ((w_ * .3, RD - .24, 1.9), (1.4, .05, 1.0), 1), ((w_ * .3, RD - .27, 1.9), (1.2, .05, .8), 2), ((w_ * .72, RD - .22, 1.25), (1.1, .06, 2.4), 3), ((w_ * .72 + .42, RD - .28, 1.15), (.06, .06, .16), 1), ((w_ * .35, 2.0, 3.32), (1.8, .3, .08), 4), ((w_ * .75, 2.0, 3.32), (1.8, .3, .08), 4)], [white, dark, picm[i % 3], wood, warm], .008)); M_ = lambda n_, a, b, rt, s=1.0, z=.05, **kw: o.append(k.model(n_, (a, b, z), rt, s, **kw))
        if i % 6 == 0: M_("sofa_02", 4.6, 3.6, 0, 1.0); M_("potted_plant_02", 1.6, 3.8, 0, 1.3); M_("WoodenTable_01", 4.6, 1.6, 0, .8); o.append(k.box((3.4, 2.4, .03), (4.6, 1.8, .07), red, .01)); o.append(inst(ppl[1], (7.4, 1.2, .05), -30))
        if i % 6 == 1:
            for q in (2.2, 5.4): o.append(boxes("desk", [((q, 2.2, .74), (1.9, .85, .05), 0), ((q - .85, 2.2, .37), (.05, .8, .72), 0), ((q + .85, 2.2, .37), (.05, .8, .72), 0), ((q, 2.4, 1.15), (.8, .05, .5), 1), ((q, 2.36, 1.15), (.74, .01, .44), 2), ((q, 2.45, .85), (.1, .1, .25), 1)], [wood, dark, picm[0]], .008))
            M_("Shelf_01", 8.4, 4.6, 0, 1.0); o.append(inst(ppl[0], (3.9, 1.5, .05), 20)); o.append(inst(ppl[3], (7.4, 1.9, .05), -40))
        if i % 6 == 2: M_("electric_stove", 2.0, 4.4, 0, 1.0); o.append(boxes("counter", [((4.4, 4.5, .45), (3.6, .7, .9), 0), ((4.4, 4.48, .93), (3.7, .78, .06), 1), ((4.4, 4.7, 2.2), (3.6, .4, .8), 0)], [white, dark], .01)); M_("WoodenTable_01", 5.2, 1.6, 20, 1.0); o.append(inst(ppl[2], (2.6, 2.4, .05), 10))
        if i % 6 == 3: [M_("cardboard_box_01", 1.6 + (q % 5) * .95, 3.6 - (q // 5) * .3, q * 23, 1.5, .05 + (q // 5) * .62) for q in range(9)]; M_("Shelf_01", 7.6, 4.6, 0, 1.0); M_("ArmChair_01", 7.6, 1.6, -30, 1.0)
        if i % 6 == 4: M_("ArmChair_01", 2.4, 2.6, 30, 1.0); M_("ArmChair_01", 5.6, 2.6, -30, 1.0); M_("potted_plant_02", 8.0, 3.8, 90, 1.5); M_("potted_plant_02", 4.0, 4.2, 10, 1.2); o.append(inst(ppl[3], (4.0, 1.3, .05), 0))
        if i % 6 == 5: o.append(boxes("meet", [((4.6, 2.2, .74), (4.6, 1.5, .07), 0), ((3.0, 2.2, .37), (.3, .9, .7), 1), ((6.2, 2.2, .37), (.3, .9, .7), 1), ((4.6, 4.85, 1.9), (2.6, .06, 1.4), 1), ((4.6, 4.81, 1.9), (2.5, .02, 1.3), 2)], [wood, dark, picm[2]], .01)); o.append(inst(ppl[2], (1.4, 1.8, .05), 30)); o.append(inst(ppl[0], (8.2, 2.6, .05), -60))
        return x.coll(f"room{i}", o)
    ROOMS = [room(i) for i in range(6)]
    for f in range(NF): inst(ROOMS[(f * 5 + f // 6) % 6], (TX0, 0, f * FH + .0))
    bodym = facade("fbody", "#C8B79B", "#24343F", 2.6, 3.6, .22, .24, .80); boxes("towerbody", [((14.0 + 5, 10.6, DECK / 2 - .1), (21.0, 21.2, DECK - .2)), ] if False else [((16.1, 13.2, DECK / 2 - .1), (26.3, 16.0, DECK - .2)), ((21.3, 2.1, DECK / 2 - .1), (16.0, 6.2, DECK - .2))], bodym)
    boxes("slabs", [(((TX0 + TX1) / 2 + .05, (RD + TF) / 2, f * FH - .17), (TX1 - TX0 + .3, RD - TF, .34)) for f in range(1, NF + 1)] + [((TX0 + .11, TF + .11, DECK / 2), (.25, .28, DECK)), ((TX0 + .11, RD - .11, DECK / 2), (.25, .28, DECK)), ((TX1 + .12, TF + .1, DECK / 2), (.36, .3, DECK))], slabm, .01)
    boxes("signs", [((TX0 + .72, TF - .04, f * FH + .52 - .17 - .35), (.86, .06, .50)) for f in range(1, NF)], ink, .01)
    signs = {f: k.text(str(f), .42, (TX0 + .72, TF - .08, f * FH), white) for f in range(1, NF)}
    big40 = k.group([k.box((1.9, .10, 1.25), (0, 0, 0), k.mat("b40", "#1F5FA8", .35, 0, 0, .5), .03), k.text("40", 1.05, (0, -.06, -.02), white, .02)], (TX0 + 1.25, TF - .12, 144.95), "big40"); lob = k.group([k.box((3.4, .14, .62), (0, 0, 0), ink, .02), k.text("ELEVATOR", .42, (0, -.08, 0), yel, .01)], (TX0 + 2.4, TF - .16, 3.1), "lobbysign")
    # steel frame of the shaft
    FL, FR_, FB = -4.75, 2.62, 2.75; seg = [((a, b, -4.2), (a, b, DECK - .1), .20, .20) for a in (FL, FR_) for b in (0.0, FB)]
    for f in range(0, NF + 1):
        z = min(f * FH, DECK - .15) - .02; seg += [((FL, FB, z), (FR_, FB, z), .13, .20), ((FL, 0, z), (FL, FB, z), .13, .20), ((FR_, 0, z), (FR_, FB, z), .13, .20)]
        if f < NF: a, b = (FL, FR_) if f % 2 else (FR_, FL); seg += [((a, FB, z), (b, FB, z + FH), .055, .055), ((FL, 0 if f % 2 else FB, z), (FL, FB if f % 2 else 0, z + FH), .055, .055)]; seg += [((rx, FB, z), (rx, SY + .10, z), .09, .09) for rx in (RL, RR_, .72, 1.98)]
    beams("frame", seg, frame_, .008); boxes("rails", [((rx, SY, DECK / 2 - 2.1), (.09, .16, DECK + 4.0)) for rx in (RL, RR_)] + [((rx, SY + .07, DECK / 2 - 2.1), (.20, .03, DECK + 4.0)) for rx in (RL, RR_)] + [((rx, SY, DECK / 2 - 2.1), (.06, .10, DECK + 4.0)) for rx in (.72, 1.98)], railm, .004)
    boxes("clips", [((rx, SY + .03, f * FH - .035), (.25, .23, .19)) for f in range(NF + 1) for rx in (RL, RR_)], steel, .01)

    # ================================================================ the roof
    boxes("deck", [((14.6, 10.1, DECK - .15), (23.4, 22.4, .30)), ((-1.18, 4.05, DECK - .15), (8.14, 2.5, .30)), ((-5.0, 1.0, DECK - .15), (.6, 3.7, .30))], roofm, .02); boxes("parapet", [((14.6, 21.1, DECK + .4), (23.4, .3, .8)), ((26.1, 10.1, DECK + .4), (.3, 22.4, .8)), ((15.6, -1.0, DECK + .35), (21.3, .25, .7)), ((-1.05, 5.2, DECK + .30), (8.4, .2, .6))], slabm, .02)
    tk = [k.cyl(2.1, 3.0, (0, 0, 4.6), x.island(k.tex("wood_planks", 1.2, tint=(1.3, .9, .62)).copy(), .9, 1.1), .02, 40), lathe("tr", [(.01, 1.3), (2.35, 0), (.01, -.02)], k.mat("trm", "#5F6B70", .5, .3), 40, "z", (0, 0, 6.1)), beams("tl", [((a, b, 0), (a * .85, b * .85, 3.1), .16) for a in (-1.6, 1.6) for b in (-1.6, 1.6)] + [((-1.6, b, .4), (1.6, b, 2.6), .07) for b in (-1.55, 1.55)], dark)] + [ring("hoop", 2.10, 2.14, .08, dark, (0, 0, 3.5 + q * .7), 40, "z") for q in range(4)]; k.group(tk, (12.5, 13.5, DECK), "watertank")
    boxes("hvac", [((8.2, 9.0, DECK + .8), (3.0, 2.2, 1.6), 0), ((8.2, 7.88, DECK + .8), (2.6, .05, 1.2), 1), ((19, 6, DECK + 1.2), (3.6, 3.6, 2.4), 0), ((6.0, 14.5, DECK + 1.4), (3.2, 3.2, 2.8), 2)] + [((8.2, 7.84, DECK + .35 + q * .15), (2.5, .04, .05), 0) for q in range(7)], [k.mat("hvacm", "#B9BEBE", .5, .3), dark, brick], .03)
    for a, b in ((8.2, 9.0), (19, 6)): fan = boxes("fan", [((0, 0, 0), (1.6, .22, .03)), ((0, 0, 0), (.22, 1.6, .03))], dark); fan.location = (a, b, DECK + (1.68 if a < 10 else 2.46)); k.spin(fan, 0, 81, 170); ring("fanr", .85, .95, .2, steel, (a, b, DECK + (1.66 if a < 10 else 2.44)), 32, "z")
    pole = k.cyl(.06, 7, (24.8, 1.0, DECK + 3.5), white, 0, 12); fv, ff, fm = [], [], []                          # flag
    for i in range(25):
        for j in range(14): fv.append((i * .15, 0, j * .145))
    for i in range(24):
        for j in range(13): a = i * 14 + j; ff.append((a, a + 14, a + 15, a + 1)); fm.append(2 if i < 10 and j >= 6 else j % 2)
    fl = k.add("flag", fv, ff, None, True); [fl.data.materials.append(m) for m in (k.mat("flr", "#B22234", .7), white, k.mat("flb", "#2F3A6B", .7))]; fl.data.polygons.foreach_set("material_index", fm); fl.location = (24.86, 1.0, DECK + 5.0); fl.shape_key_add(name="Basis")
    for q in range(2):
        s = fl.shape_key_add(name=f"w{q}", from_mix=False)
        for p, d in zip(fl.data.vertices, s.data): a = p.co.x; d.co.y += .32 * min(1, a) * math.sin(a * 2.3 + q * math.pi / 2); s.slider_min = -1
        dr = s.driver_add("value"); dr.driver.expression = f"{'sin' if q else 'cos'}(frame*.21)"

    # ================================================================ drive wheel, motor
    prof = [(1.02, SY - .52), (1.38, SY - .52), (1.38, SY - .46)]
    for y_ in GW: prof += [(1.34, y_ - .055), (WR - .03, y_ - .016), (WR - .03, y_ + .016), (1.34, y_ + .055)]
    prof += [(1.38, SY + .46), (1.38, SY + .52), (1.02, SY + .52)]; WH = x.empty("drivewheel", (SX, 0, ZS)); redw = k.mat("redw", "#C8331F", .35, .1, 0, .6); par(lathe("rim", prof, redw, 96), WH); par(ring("hub", .02, .24, 1.15, steel, (0, SY, 0), 32), WH)
    par(boxes("spokes", [], redw), WH) if False else None; sp_ = beams("spokes", [((math.cos(a) * .2, SY, math.sin(a) * .2), (math.cos(a) * 1.06, SY, math.sin(a) * 1.06), .15, .50) for a in [i / 6 * math.tau for i in range(6)]], redw, .02); par(sp_, WH); par(boxes("rimbolts", [((math.cos(a) * 1.18, SY - .53, math.sin(a) * 1.18), (.06, .04, .06)) for a in [i / 18 * math.tau for i in range(18)]], chrome, .006), WH)
    par(ring("axle", .0101, .10, 4.6, chrome, (0, 1.9, 0), 24), WH); drumm = k.mat("drumm", "#AEB4B8", .25, 1); par(ring("drum", .02, .66, .34, drumm, (0, -.12, 0), 64), WH); par(boxes("drumholes", [((math.cos(a) * .42, -.30, math.sin(a) * .42), (.13, .02, .13)) for a in [i / 6 * math.tau for i in range(6)]] + [((.42, -.31, 0), (.13, .02, .13), 1)], [dark, yel], .03), WH)
    bake(WH, "rotation_euler", lambda t: (0, spin(t), 0))
    boxes("machbeams", [((SX - 1.0, y_, DECK + .16), (8.4, .24, .32)) for y_ in (.42, 2.10)] + [((SX - 1.0, y_, DECK + .32), (8.4, .34, .035)) for y_ in (.42, 2.10)] + [((SX, y_, ZS), (.34, .22, .34)) for y_ in (.42, 2.10)], frame_, .02)
    beams("stand", [((SX + s * .62, y_, DECK + .3), (SX + s * .10, y_, ZS - .1), .13, .16) for s in (-1, 1) for y_ in (.42, 2.10)] + [((SX - .40, y_, DECK + .95), (SX + .40, y_, DECK + .95), .08, .10) for y_ in (.42, 2.10)], frame_, .01)
    MO = x.empty("motor", (SX, 2.45, ZS)); motm = k.mat("motm", "#2E6E8E", .4, .2, 0, .5); mp = [(.02, 0), (.50, 0), (.72, .16)] + [q for i in range(9) for q in ((.72, .22 + i * .16), (.82, .24 + i * .16), (.82, .30 + i * .16), (.72, .32 + i * .16))] + [(.72, 1.75), (.50, 1.92), (.02, 1.92)]
    par(lathe("motorbody", mp, motm, 64), MO); par(boxes("motorbits", [((0, .95, -1.35), (1.5, 1.5, 1.3), 1), ((0, .95, -.80), (1.2, 1.3, .3), 0), ((.70, .95, .45), (.45, .6, .4), 2), ((.94, .95, .45), (.03, .4, .25), 3)] + [((s * .7, y_, -.66), (.12, .12, .1), 4) for s in (-1, 1) for y_ in (.4, 1.5)], [motm, conc, dark, yel, chrome], .02), MO)
    par(k.tube([(.75, .95, .3), (1.5, .95, .1), (1.9, .95, -1.2), (2.6, 1.2, -1.95), (6, 4, -1.98)], .045, black), MO); shake = lambda t: sm(SMOKE - .5, SMOKE + .1, t) * (1 - sm(STACK - .1, STACK + .6, t)) + sm(QUIT - .5, QUIT - .1, t) * (1 - sm(QUIT, QUIT + .15, t)); bake(MO, "location", lambda t: (SX + .035 * shake(t) * math.sin(t * 71), 2.45, ZS + .03 * shake(t) * math.sin(t * 97)), t0=12, t1=31)
    e_ = motm.node_tree.nodes["Principled BSDF"].inputs; e_["Emission Color"].default_value = (1, .10, .01, 1); [k.key(e_["Emission Strength"], "default_value", t, v, "SINE") for t, v in ((0, 0), (SMOKE - .4, 0), (SMOKE + .6, .55), (STACK, .5), (STACK + 1.2, 0), (QUIT - .3, 0), (QUIT, 2.0), (QUIT + .5, 0))]
    smoke(SMOKE + .2, STACK + 1.6, (SX, 3.3, ZS + .7), .055, .62, 3.6, seed=3, a=.75); smoke(QUIT - .55, QUIT + 1.8, (SX, 3.3, ZS + .7), .07, .6, 3.4, seed=4, a=.7); [sparks(t, (SX + .75, 3.0, ZS + .5), 14, (1.5, -2, 2.5)) for t in (SMOKE + .35, SMOKE + .8, QUIT - .35, QUIT - .15, QUIT, QUIT + .12)]
    fire = [lathe("flame", [(.01, 0), (.16, .05), (.20, .22), (.10, .55), (.01, .85)], k.mat("fl" + str(i % 2), ("#FF7A12", "#FFC21F")[i % 2], .5, 0, 0, 0, 5.0), 16, "z", (SX + (-.35, 0, .35, -.15, .2)[i], 2.9 + i * .22, ZS + .62)) for i in range(5)]
    for i, o in enumerate(fire): vis([o], [(A("smoking") - .1, STACK + .5), (QUIT - .3, QUIT + 1.0)]); bake(o, "scale", lambda t, i=i: (1 + .2 * math.sin(t * 23 + i), 1, (.8 + .45 * math.sin(t * 17 + i * 2)) * sm(A("smoking") - .1, A("smoking") + .3, t) + .02), t0=A("smoking") - .1, t1=QUIT + 1.1)

    # ================================================================ the brake
    BK = x.empty("brake", (SX, -.12, ZS)); brm = k.mat("brm", "#F09A13", .35, .1, 0, .6); padm = k.mat("padm", "#3A2B24", .9); ARM = []
    for s in (-1, 1):
        pv = x.empty("shoearm", (s * .82, 0, -1.55), BK); ARM.append((pv, s)); arc = lambda r0, r1, a0, a1, y0, y1, m: x.side("shoe", [(s * r0 * math.cos(q) - s * .82, r0 * math.sin(q) + 1.55) for q in [a0 + (a1 - a0) * i / 14 for i in range(15)]] + [(s * r1 * math.cos(q) - s * .82, r1 * math.sin(q) + 1.55) for q in [a1 + (a0 - a1) * i / 14 for i in range(15)]], y0, y1, m, .008)
        par(arc(.67, .74, -.72, .72, -.15, .15, padm), pv); par(arc(.74, .92, -.80, .80, -.17, .17, brm), pv); par(beams("lever", [((0, -.0, -.02), (s * .16, 0, .9), .16, .14), ((s * .16, 0, .9), (s * .14, 0, 2.62), .15, .14)], brm, .02), pv); par(k.cyl(.10, .34, (0, 0, 0), chrome, .01, 20), pv).rotation_euler[0] = math.pi / 2
    par(boxes("brakebase", [((0, .05, -1.66), (2.3, .5, .16)), ((-.82, .05, -1.55), (.3, .44, .2)), ((.82, .05, -1.55), (.3, .44, .2))], frame_, .02), BK); cl = [(-.86 + 1.72 * i / 120, .13 * math.cos(i / 120 * math.tau * 11), 1.0 + .13 * math.sin(i / 120 * math.tau * 11)) for i in range(121)]; spr = par(k.tube(cl, .026, chrome), BK)
    opn = tr((0, 1), (BRK + .10, 1), (BRK + .16, 0), (BRK + .28, .2), (BRK + .36, 0), (A("When") + .1, 0), (A("When") + .5, 1), (DIES + .15, 1), (SHUT, 0), (SHUT + .08, .12), (SHUT + .16, 0)); [bake(pv, "rotation_euler", lambda t, s=s: (0, s * .13 * opn(t), 0), t0=BRK - .2, t1=SHUT + .4) for pv, s in ARM]; bake(spr, "scale", lambda t: (1 + .13 * opn(t), 1, 1), t0=BRK - .2, t1=SHUT + .4)
    vis([BK], [(BRK - .32, 1e9)]); x.slide(BK, BRK + .02, (0, -5, 2.6), .33); flash(brm, BRK, BRK + .5); k.sound("impact", BRK + .02, 2); k.sound("metal", BRK + .16, 3); k.sound("impact", SHUT, 4); k.sound("metal", SHUT + .05, 3); [sparks(SHUT, (SX + s * .66, -.3, ZS + .1), 16, (s * 1.5, -2.5, 1.5)) for s in (-1, 1)]; [sparks(SHUT + .12, (SX + s * .66, -.3, ZS - .2), 10, (s * 1.5, -2, -1)) for s in (-1, 1)]

    # ================================================================ the box
    CAR = x.empty("CAR"); o = []; w2, dp, ht = 1.0, .9, 2.5; cy = SY; litm = k.mat("litm", "#FFF3D6", .4, 0, 0, 0, 2.2)
    o.append(boxes("shell", [((0, cy, -.05), (2 * w2, 2 * dp, .10), 0), ((0, cy + dp - .03, ht / 2), (2 * w2, .06, ht), 0), ((-w2 + .03, cy, ht / 2), (.06, 2 * dp, ht), 0), ((w2 - .03, cy, ht / 2), (.06, 2 * dp, ht), 0), ((0, cy, ht + .04), (2 * w2 + .06, 2 * dp + .06, .10), 0)], brushed, .012))
    o.append(boxes("panels", [((-.62 + i * .62, cy + dp - .075, 1.45), (.56, .03, 1.7), 0) for i in range(3)] + [((s * (w2 - .075), cy - .42 + i * .84, 1.45), (.03, .76, 1.7), 0) for s in (-1, 1) for i in range(2)] + [((0, cy, .012), (1.86, 1.66, .02), 1), ((0, cy - dp - .015, -.04), (2.04, .05, .14), 2)] + [((-.9 + i * .2, cy - dp - .045, -.04), (.09, .012, .13), 3) for i in range(10)] + [((s * w2, cy - dp - .02, ht / 2), (.10, .06, ht), 4) for s in (-1, 1)] + [((0, cy - dp - .03, ht - .10), (2.12, .07, .30), 4), ((0, cy, ht - .03), (1.2, 1.0, .03), 5)] + [((.90, cy - .55, 1.25), (.03, .24, .55), 4)], [k.mat("wallp", "#8C5A34", .4, 0, 0, .4), k.mat("floorp", "#3B4046", .7), yel, ink, chrome, litm], .006))
    o.append(boxes("buttons", [((.88, cy - .61 + (i % 2) * .11, 1.08 + (i // 2) * .09), (.02, .05, .05)) for i in range(8)], litm, .01)); o.append(k.tube([(-.86, cy + dp - .16, .95), (0, cy + dp - .16, .95), (.86, cy + dp - .16, .95)], .022, chrome)); o.append(k.box((.62, .03, .22), (0, cy - dp - .06, ht - .10), ink, .01)); o40 = k.text("40", .17, (0, cy - dp - .078, ht - .10), k.mat("led", "#FF5A1F", .5, 0, 0, 0, 4)); o.append(o40)
    slingm = k.mat("sling", "#C3261C", .4, .1, 0, .5); o.append(boxes("sling", [((s * (w2 + .07), cy, 1.28), (.10, .26, 3.3)) for s in (-1, 1)] + [((0, cy + s * .10, 2.82), (2.3, .06, .24)) for s in (-1, 1)] + [((0, cy + s * .10, -.24), (2.3, .06, .26)) for s in (-1, 1)] + [((0, cy, 2.95), (.40, 1.06, .06)), ((0, cy, -.38), (.9, .5, .04))], slingm, .01)); o.append(boxes("shoes", [((s * 1.30, cy, z), (.16, .34, .22)) for s in (-1, 1) for z in (2.95, -.08)] + [((s * 1.15, cy, z), (.3, .12, .08)) for s in (-1, 1) for z in (2.95, -.08)], dark, .01))
    o.append(boxes("roofbits", [((-.6, cy + .45, 2.2 + .0 + .45), (.5, .5, .22), 0), ((.62, cy - .35, 2.62), (.45, .35, .10), 1), ((.62, cy + .5, 2.66), (.3, .3, .16), 2)], [dark, steel, yel], .02)); o.append(beams("roofrail", [((s * .92, cy - .82, 2.6), (s * .92, cy - .82, 3.0), .035) for s in (-1, 1)] + [((s * .92, cy + .82, 2.6), (s * .92, cy + .82, 3.0), .035) for s in (-1, 1)] + [((s * .92, cy - .82, 3.0), (s * .92, cy + .82, 3.0), .035) for s in (-1, 1)], yel))
    for i in range(6): o.append(k.cyl(.022, .18, (0, GW[i], 3.05), chrome, .004, 12)); o.append(k.cyl(.036, .10, (0, GW[i], 3.14), dark, .004, 12))
    x.par(o, CAR); cuts = (BACK + 1.15,)
    sway = lambda t: (.045 * math.sin(t * 2.3) * (1 - sm(4.2, 5.0, t)) if t < SNAP else .25 * sm(SNAP, HIT, t) * math.sin((t - SNAP) * 5) if t < HIT else .14 * math.exp(-(t - HIT) * 1.0) * (1 - sm(BACK, BACK + .8, t)) if t < SIX else .10 * math.sin((t - ONE) * 8) * math.exp(-(t - ONE) * 2.4) if ONE < t < DOWN0 else .06 * math.sin((t - UP1) * 30) * math.exp(-(t - UP1) * 5) if UP1 < t < UP1 + 2 else .07 * math.sin((t - GONE) * 6) * min(1, (t - GONE) * 2) if GONE < t < REW0 else .05 * math.sin(t * 13) if FALL < t < STOP else .05 * math.exp(-(t - STOP) * 4) * math.sin((t - STOP) * 22) if STOP < t < CATCH else 0)
    jit = lambda t: .02 * math.sin(t * 60) if (WEDGE + .1 < t < STOP) else 0
    bake(CAR, "location", lambda t: (BX + jit(t), 0, H(t)), cuts=(BACK,)); bake(CAR, "rotation_euler", lambda t: (0, sway(t), 0))
    # numbers on the display
    vis([o40], [(0, SNAP + .8), (BACK, WEDGE)])
    for tx, sp in (("1", [(SNAP + .8, BACK), (PIT, 1e9)]), ("14", [(WEDGE, CATCH + .6)]), ("4", [(CATCH + .6, PIT)])): q = k.text(tx, .17, (0, cy - dp - .078, ht - .10), k.mats["led"]); q.parent = CAR; vis([q], sp)
    hb_ = k.group([k.box((2.0, .09, .52), (0, 0, 0), ink, .03), k.box((2.08, .06, .60), (0, .03, 0), yel, .03), k.text("HALF FULL", .30, (0, -.055, 0), yel, .01)], (0, cy - dp - .12, 3.05), "halfboard"); hb_.parent = CAR; vis([hb_], [(A("almost", 2) - .1, ALONE + 1.0)]); x.slide(hb_, HALF - .05, (0, -2.5, 1.5), .3); k.sound("pop", HALF - .05, 1)

    # ================================================================ ropes
    def hang(name, a, y_, r_, m, L=1.0): o = k.cyl(r_, L, (0, 0, 0), m, 0, 14); o.data.transform(__import__("mathutils").Matrix.Translation((0, 0, -L / 2))); o.name = name; o.location = (a, y_, ZS); return o
    rmats = [ropem.copy() for _ in range(6)]; [flash(rmats[i], A("other") - .1 + i * .19, A("other") + .12 + i * .19) for i in range(1, 6)]; k.sound("pop", A("other") + .1, -6)
    hc = lambda t: H(t) + 3.12; hw = lambda t: W(t) + 3.30; CR = []
    spansC = lambda i: [(SIX + i * .11, ONE if i == 0 else ALL + i * .11), (REW1 - .1, FALL), (CATCH, 1e9)] if i else [(SIX, ONE), (SMOKE - .1, ALL), (REW1 - .1, FALL), (CATCH, 1e9)]
    for i in range(6):
        o = hang("rope", BX, GW[i], .030, rmats[i]); bake(o, "scale", lambda t: (1, 1, max(.01, ZS - hc(t))), t0=8, t1=END); vis([o], spansC(i)); CR.append(o); t = SIX + i * .11
        x.fall(o, t, 5, .2, .03) if i < 6 else None; k.sound("metal", t, -3)
    solo = hang("rope", BX, SY, .05, ropem); bake(solo, "scale", lambda t: (1, 1, max(.01, ZS - hc(t))), cuts=(BACK,), t0=HIT, t1=SIX + .3); vis([solo], [(BACK, SIX + .05)])
    arcs = [k.tube([(SX + WR * math.cos(a), GW[i], ZS + WR * math.sin(a)) for a in [math.pi * q / 24 for q in range(25)]], .030, ropem) for i in range(6)]; [vis([o], [(SIX + i * .11, GONE + .35), (REW1 - .1, FALL), (CATCH, 1e9)]) for i, o in enumerate(arcs)]
    solarc = k.tube([(SX + (WR + .02) * math.cos(a), SY, ZS + (WR + .02) * math.sin(a)) for a in [math.pi * q / 24 for q in range(25)]], .05, ropem); vis([solarc], [(0, SIX + .05)])
    ws = STACK - .55; wr_ = [hang("wrope", WX, GW[i], .024, ropem) for i in range(6)]
    for o in wr_: bake(o, "scale", lambda t: (1, 1, max(.01, ZS - hw(t))), t0=ws, t1=END); vis([o], [(ws, GONE + .25), (REW1 - .1, FALL), (CATCH, 1e9)])
    # the one rope that frays: seven strands between two solid pieces
    a_ = hang("ropeup", BX, SY, .05, ropem, ZS - FZ - .6); b_ = hang("ropelow", BX, SY, .05, ropem, FZ - .6 - 147.05); b_.location.z = FZ - .6; vis([a_], [(0, SNAP)]); low = x.empty("lowrope", (0, 0, 0)); b_.parent = low; bake(low, "location", lambda t: (0, 0, H(t) - 144.0), t0=SNAP - .1, t1=HIT + .2); vis([b_], [(0, SNAP)])
    pops = (.28, .85, 1.45, 2.3, A("rope") - .15, A("But") + .02, SNAP); strm = [k.mat(f"str{i}", c, .35, .75) for i, c in enumerate(("#C9CED0", "#A9AFB2"))]
    for s in range(7):
        ph = s / 6 * math.tau; rr = .034 if s < 6 else 0
        o = k.tube([(BX + rr * math.cos(ph + q * .55), SY + rr * math.sin(ph + q * .55), FZ - .62 + q * 1.24 / 24) for q in range(25)], .0165, strm[s % 2]); vis([o], [(0, pops[s])])
        for up in (1, -1):
            pts = []; d = V((math.cos(ph + 2.2), math.sin(ph + 2.2) - .35, 0)).normalized() if s < 6 else V((.4 * up, -.5, 0))
            for q in range(14): u = q / 13; a = u * (4.2 + s * .35); rad = .07 + .16 * u; pts.append(tuple(V((0, 0, up * (.55 - .42 * u + .10 * math.sin(a * 1.3)))) + d * (.03 + rad * abs(math.sin(a * .8)) + .10 * u) + V((-d.y, d.x, 0)) * .09 * math.sin(a * 1.7)))
            c_ = k.tube(pts, .0155, strm[s % 2]); c_.location = (BX, SY, FZ); vis([c_], [(pops[s], SNAP + .05)]); k.key(c_, "scale", pops[s], (.15, .15, 1), "BACK", "EASE_OUT"); k.key(c_, "scale", pops[s] + .22, (1, 1, 1)); c_.parent = None
        if s < 6: k.sound("metal", pops[s], 0); sparks(pops[s], (BX, SY - .05, FZ), 7, (0, -.6, .3), 1.1, .4, s)
    def whip(t, a, y_, L, r_, seed, t1, lift=None):
        """Upper end of a snapped rope: recoils, lashes about, hangs limp."""
        r = random.Random(seed); n_ = 12; sh = [[(0, 0, -L * i / (n_ - 1)) for i in range(n_)]]
        for amp, sq in ((.55, .70), (-.75, .52), (.60, .66), (-.35, .84), (.14, .95)): p = r.uniform(0, 1); sh.append([(amp * math.sin(i * .95 + p) * (i / (n_ - 1)) ** .8 * 1.2, -abs(amp) * .8 * (i / (n_ - 1)) * math.cos(i * .8 + p), -L * sq * i / (n_ - 1)) for i in range(n_)])
        o = k.tube(sh[0], r_, ropem); o.name = "whip"; o.location = (a, y_, ZS); o.shape_key_add(name="Basis"); vis([o], [(t, t1)])
        for j, pts in enumerate(sh[1:], 1):
            s = o.shape_key_add(name=f"k{j}", from_mix=False)
            for d, p in zip(s.data, pts): d.co = p
            c0 = t + (0, .07, .20, .36, .56, .9)[j]; pr = t + (0, .07, .20, .36, .56, .9)[j - 1] if j > 1 else t; nx = t + (.07, .20, .36, .56, .9, 9)[j]
            for tt, v in ((pr, 0), (c0, 1)) + (((nx, 0),) if j < 5 else ()): k.key(s, "value", tt, v, "SINE")
        if lift: k.key(o, "location", lift[0], (a, y_, ZS), "QUAD", "EASE_IN"); k.key(o, "location", lift[1], (a + .6, y_, ZS + L * .9))
        return o
    def stub(t, i, L, t1): o = k.tube([(0, 0, 0), (0, 0, L * .4), (.10, -.12, L * .72), (.32, -.22, L * .80), (.45, -.30, L * .55)], .05 if i is None else .024, ropem); o.location = (0, SY if i is None else GW[i], 3.12); o.parent = CAR; vis([o], [(t, t1)]); return o
    whip(SNAP, BX, SY, ZS - FZ + .2, .05, 3, BACK); stub(SNAP, None, 1.7, BACK); whip(ONE, BX, GW[0], 6.2, .024, 5, SMOKE); stub(ONE, 0, 1.0, SMOKE)
    for i in range(6): whip(ALL + i * .11, BX, GW[i], 5.0 + i * .4, .024, 20 + i, GONE + .45, (GONE - .02, GONE + .42)); stub(ALL + i * .11, i, .7 + .1 * i, REW1 - .1); k.sound("metal", ALL + i * .11, 3); sparks(ALL + i * .11, (BX, GW[i], 148.6), 8, (0, -1.5, 1), 2.0, .5, i); stub(FALL, i, .6 + .1 * i, CATCH)
    k.sound("impact", SNAP, 5); k.sound("metal", SNAP + .02, 5); k.sound("whoosh", SNAP + .15, 3); sparks(SNAP, (BX, SY, FZ), 26, (0, -1.2, .5), 2.6, .6); k.sound("impact", ONE, 2); k.sound("metal", ONE + .02, 4); sparks(ONE, (BX, GW[0], 148.4), 16, (0, -1.5, .5), 2.2, .5)

    # crash at the bottom
    for i, (a, s_) in enumerate(((0, 2.6), (.05, 3.6), (.12, 2.2))): k.dust(HIT + a, (BX, -.2, .3), s_, n=16)
    sparks(HIT, (BX, 0, .3), 22, (0, -3, 4), 4, .7); k.sound("impact", HIT, 6); k.sound("crash", HIT + .02, 3); bits = [steel, dark, yel, slingm, conc, chrome]
    for i in range(30 if not LITE else 20): b = k.box((R.uniform(.05, .42), R.uniform(.04, .2), R.uniform(.03, .10)), (BX, 0, .3), bits[i % 6], .006); b.name = "debris"; vis([b], [(HIT, BACK)]); x.throw(b, HIT, (BX + R.uniform(-1, 1), R.uniform(-.4, .6), .4), (R.uniform(-5, 5), R.uniform(-6, -.5), R.uniform(3, 9)), .10, (R.uniform(-9, 9), R.uniform(-9, 9), 3), 1.4)
    k.sound("whoosh", BACK, -3)

    # ================================================================ counterweight
    CW = x.empty("CW"); bake(CW, "location", lambda t: (WX, 0, W(t)), cuts=(CATCH - .1,)); cwf = k.mat("cwf", "#E8A914", .4, .1, 0, .5); plm = k.mat("cwplate", "#59646C", .45, .6, 0, 0, 0, .15, 30)
    fr = boxes("cwframe", [((s * .47, SY, 1.55), (.09, .56, 3.1)) for s in (-1, 1)] + [((0, SY, 3.12), (1.04, .60, .16)), ((0, SY, 3.18), (.34, 1.0, .06)), ((0, SY, .06), (1.04, .60, .14))] + [((s * .57, SY, z), (.12, .22, .2)) for s in (-1, 1) for z in (.1, 3.0)], cwf, .012); fr.parent = CW
    for i in range(6): h_ = k.cyl(.03, .16, (0, GW[i], 3.27), chrome, .003, 10); h_.parent = CW; vis([h_], [(ws, 1e9)])
    vis([fr], [(ws, FALL), (CATCH, 1e9)]); x.slide(fr, ws + .35, (0, -5, .5), .35); k.sound("impact", ws + .35, 0)
    for i in range(14):
        p = boxes("plate", [((0, 0, 0), (.80, .50, .185)), ((-.25, -.255, 0), (.05, .02, .09)), ((.25, -.255, 0), (.05, .02, .09))], [plm], .012); p.location = (0, SY, .24 + i * .195); p.parent = CW; t = STACK + i * .115; vis([p], [(t - .24, FALL), (CATCH, 1e9)]); x.slide(p, t, (.0, -4.6, 1.2), .24); k.sound("metal", t, -4 if i % 2 else -2)
    flash(plm, A("counterweight"), A("counterweight", end=True)); flash(cwf, A("counterweight"), A("counterweight", end=True)); k.sound("impact", A("counterweight"), 0); vis([o for o in ()], [(0, 1)])

    # ================================================================ passengers
    seats = [(-.62, 1.62), (.02, 1.75), (.62, 1.45), (-.12, .92)]
    for i, (a, b) in enumerate(seats):
        e = inst(ppl[(i * 3 + 1) % 4], (0, 0, 0), 0); t = A("almost", 2) - .75 + i * .30; go = ALONE + i * .13
        def pos(t_, a=a, b=b, t=t, go=go, i=i):
            base = V((BX + a, b, H(t_))); land = V((TX0 + 1.6 + i * .75, .6 + (i % 2) * .8, 140.45))
            if t_ < t - .55: return tuple(land)
            if t_ < t: u = (t_ - t + .55) / .55; p = land.lerp(base, sm(0, 1, u)); return (p.x, p.y - 2.3 * math.sin(u * math.pi) ** .8, p.z + .55 * abs(math.sin(u * math.pi * 2)))
            if t_ < go: return (base.x, base.y, base.z + .06 * abs(math.sin((t_ - t) * 14)) * math.exp(-(t_ - t) * 6))
            u = min(1, (t_ - go) / .6); p = base.lerp(land, sm(0, 1, u)); return (p.x, p.y - 2.4 * math.sin(u * math.pi) ** .8, p.z + .55 * abs(math.sin(u * math.pi * 2)))
        bake(e, "location", pos, t0=t - .7, t1=go + .8); bake(e, "rotation_euler", lambda t_, t=t, go=go: (0, 0, RAD(-70 if t_ < t - .15 else 0 if t_ < go else 80)), cuts=(t - .15, go), t0=t - .7, t1=go + .8); vis([e], [(DOWN0, A("If") + 1.0)]); k.sound("thud", t, 0); k.sound("whoosh", go, -5)

    # ================================================================ fall up: slam under the roof
    k.sound("whoosh", UP0, 4); k.sound("impact", UP1, 5); k.sound("crash", UP1 + .02, 0); [k.dust(UP1, (BX + a, .3, 154.6), 1.5, n=10) for a in (-.8, .8)]; sparks(UP1, (BX, .3, 154.5), 24, (0, -3, -2), 3, .7); boxes("stopbeam", [((BX + s * .6, SY, DECK - .16), (.22, 2.6, .24)) for s in (-1, 1)], frame_, .01)

    # ================================================================ brakes on the box, thin rope, governor
    jawm, wedm = k.mat("jawm", "#3E4850", .4, .5, 0, .2), k.mat("wedm", "#F09A13", .35, .2, 0, .5); wz = tr((0, 0), (WEDGE - .15, 0), (WEDGE + .22, 1), (CATCH - .06, 1), (CATCH + .3, 0)); fid = lambda t: .10 * abs(math.sin((t - A("wedges", 2)) * 9)) if A("wedges", 2) < t < A("fire") + .1 else 0
    for j, (rx, t) in enumerate(((RL, JAW), (RR_, JAW + .42))):
        g = x.empty("jaw", (rx - BX, SY, -.55), CAR); body = [x.side("jawh", [(s * .285, -.36), (s * .44, -.36), (s * .44, .36), (s * .175, .36)], -.21, .21, jawm, .012) for s in (-1, 1)] + [boxes("jawb", [((0, .26, 0), (.88, .08, .72)), ((-(1 if rx < BX else -1) * -.38, 0, .42), (.36, .34, .14))] + [((s * .36, -.22, z), (.07, .03, .07)) for s in (-1, 1) for z in (-.24, .24)], [jawm], .01)]; x.par(body, g)
        for s in (-1, 1):
            w_ = x.side("wedge", [(0, -.30), (s * .215, -.30), (s * .115, .30), (0, .30)], -.17, .17, wedm, .008); w_.parent = g; bake(w_, "location", lambda t_, s=s: (s * (.10 - .050 * wz(t_)), 0, -.24 + .26 * wz(t_) + fid(t_)), t0=JAW - .3, t1=71); te = boxes("teeth", [((s * .012, 0, -.26 + q * .065), (.02, .30, .03)) for q in range(9)], steel); te.parent = w_
        g["n"] = 1; vis([g], [(t - .35, 1e9)]); x.slide(g, t, (0, -3.0, -2.2), .32); k.sound("impact", t, 1); k.sound("metal", t + .04, 2)
    flash(jawm, JAW, JAW + .5)
    LV = x.empty("lever", (-w2 - .10, .55, 1.15), CAR); lo = [beams("levera", [((.10, 0, 0), (-.80, -.40, 0), .09, .09)], wedm, .012), k.cyl(.09, .16, (0, 0, 0), chrome, .01, 20), k.box((.14, .14, .24), (-.80, -.40, 0), dark, .015)]; lo[1].rotation_euler[0] = math.pi / 2; x.par(lo, LV); rod = k.cyl(.022, 1.62, (-w2 - .34, .62, .30), chrome, .003, 12); rod.parent = CAR; pull = tr((0, 0), (YANK, 0), (YANK + .16, 1), (CATCH - .06, 1), (CATCH + .3, 0))
    bake(LV, "rotation_euler", lambda t: (0, .42 * pull(t), 0), t0=YANK - .2, t1=CATCH + .5); bake(rod, "location", lambda t: (-w2 - .34, .62, .30 + .22 * pull(t)), t0=YANK - .2, t1=CATCH + .5); vis([LV, rod], [(THIN - .35, 1e9)]); x.slide(LV, THIN - .05, (-2.5, -2, 0), .28)
    k.sound("metal", YANK, 4); k.sound("impact", YANK + .1, 2); k.sound("impact", WEDGE + .2, 3); [k.sound("metal", WEDGE + .25 + i * .22, 4) for i in range(4)]; flash(wedm, WEDGE, WEDGE + .35)
    for i in range(22 if not LITE else 14):                  # sparks while the wedges bite: they stay behind the falling box
        t = WEDGE + .12 + i * (STOP - WEDGE - .1) / 22 * (22 / (22 if not LITE else 14)); z = H(t) - .45; [sparks(t, (rx + R.uniform(-.06, .06), SY - .20, z), 8, (R.uniform(-1, 1), -2.0, 7), 2.4, .5, i) for rx in ((RL,) if i % 3 else (RL, RR_))]
    z1_, z2_ = H(WEDGE + .2), H(STOP + .5); sc = boxes("scorch", [((rx + s * .047, SY - .02, (z1_ + z2_) / 2), (.004, .13, z1_ - z2_)) for rx in (RL, RR_) for s in (-1, 1)], k.mat("scorch", "#3A3532", .6, .5)); vis([sc], [(STOP - .3, 1e9)])
    g1 = GX + GR; g0 = H(JAW) + 1.15; ga = hang("grope", g1, GY, .018, ropet); ga.location.z = g0; ga.rotation_euler[0] = math.pi; gup = tr((THIN, .01), (A("around"), GZ - g0)); bake(ga, "scale", lambda t: (1, 1, gup(t)), t0=THIN - .1, t1=GOV); vis([ga], [(THIN, GOV - .1)])
    gl2 = [boxes("gropes", [], ropet)] if False else [hang("grope", a, GY, .018, ropet, GZ + 3.6) for a in (g1, GX - GR)]; [o.__setattr__("location", (o.location.x, GY, GZ)) for o in gl2]; gl2.append(k.tube([(GX + GR * math.cos(a), GY, GZ + GR * math.sin(a)) for a in [math.pi * q / 20 for q in range(21)]], .018, ropet)); vis(gl2, [(GOV - .1, 1e9)])
    tags = boxes("tags", [((g1, GY, 155.35 - z * 1.5), (.075, .075, .20)) for z in range(0, 105)], yel, .008); dg0 = min(LOCK + .1, 54.6); run_ = lambda t: (H(min(t, dg0)) - 144.0); wr2 = [i / k.fps for i in range(int(FALL * k.fps), int(dg0 * k.fps) + 2) if math.floor(run_(i / k.fps) / 1.5) != math.floor(run_((i - 1) / k.fps) / 1.5)]; bake(tags, "location", lambda t: (0, 0, run_(t) % 1.5 - 1.5), cuts=tuple(wr2), t0=GOV - .2, t1=60); vis([tags], [(FALL - .1, CATCH)])
    GG = x.empty("governor", (GX, GY, GZ)); gvm = k.mat("gvm", "#1F6FB5", .32, .15, 0, .7); rim = lathe("grim", [(.40, -.07), (.60, -.07), (.60, -.045), (.545, -.008), (.545, .008), (.60, .045), (.60, .07), (.40, .07)], gvm, 72); GS = x.empty("govspin", (0, 0, 0), GG); par(rim, GS); par(beams("gsp", [((math.cos(a) * .05, .03, math.sin(a) * .05), (math.cos(a) * .43, .03, math.sin(a) * .43), .08, .05) for a in [i / 5 * math.tau for i in range(5)]], gvm, .008), GS); par(ring("ghub", .01, .10, .36, chrome, (0, -.04, 0), 24), GS)
    flm = k.mat("flym", "#D8301F", .3, .1, 0, .8); FW = []
    for s in (0, 1):
        a0 = s * math.pi; pv = x.empty("flyp", (.30 * math.cos(a0), -.14, .30 * math.sin(a0)), GS); pv.rotation_euler[1] = -a0; FW.append((pv, a0)); body = [(-.02, -.06), (.07, -.02), (.055, .10), (-.03, .22), (-.16, .30), (-.27, .30), (-.30, .22), (-.20, .17), (-.09, .08), (-.07, -.03)]; w_ = x.side("flyw", body, -.045, .045, flm, .010); w_.parent = pv; b = k.cyl(.035, .13, (0, 0, 0), chrome, .004, 16); b.rotation_euler[0] = math.pi / 2; b.parent = pv
    # toothed ring that does not turn
    nt = 14; v_, f_ = [], []
    for y_ in (-.05, .05):
        for i in range(nt * 4): a = i / (nt * 4) * math.tau; r_ = .50 + (.0, .035, .07, .085)[i % 4]; v_.append((r_ * math.cos(a), y_, r_ * math.sin(a)))
        for i in range(nt * 4): a = i / (nt * 4) * math.tau; v_.append((.72 * math.cos(a), y_, .72 * math.sin(a)))
    m_ = nt * 4
    for i in range(m_): j = (i + 1) % m_; f_ += [(i, j, m_ + j, m_ + i), (2 * m_ + j, 2 * m_ + i, 3 * m_ + i, 3 * m_ + j), (j, i, 2 * m_ + i, 2 * m_ + j), (m_ + i, m_ + j, 3 * m_ + j, 3 * m_ + i)]
    tr_ = k.add("toothring", v_, f_, k.mat("trm2", "#C9CFD2", .28, .9)); tr_.location = (0, -.17, 0); tr_.parent = GG
    par(boxes("govframe", [((0, .22, -.50), (.16, .10, 1.7), 0), ((0, .10, -1.32), (1.5, .55, .12), 0), ((-.66, .05, -.55), (.07, .14, 1.5), 0), ((.66 + .10, .05, -.75), (.07, .14, 1.1), 0), ((-.70, -.10, 0), (.12, .24, .12), 1), ((.70, -.10, 0), (.12, .24, .12), 1)], [frame_, dark], .012), GG); boxes("govshelf", [((GX - .2, .25, DECK + .02), (2.3, .7, .14)), ((-4.85, .3, DECK - .1), (.5, .9, .2))], frame_, .015)
    JB = [k.box((.16, .22, .30), (GR + s * .30, 0, -.86), flm, .02) for s in (-1, 1)]; x.par(JB, GG); jc = tr((0, 0), (LOCK + .22, 0), (LOCK + .30, 1)); [bake(o, "location", lambda t, s=s: (GR + s * (.30 - .195 * jc(t)), 0, -.86), t0=LOCK - .1, t1=LOCK + .6) for o, s in zip(JB, (-1, 1))]
    def gang(t):
        """Turning angle of the governor: slow, then faster and faster, then it stops dead."""
        if t < FALL: return 0
        q = min(t, LOCK + .06) - FALL; return -(3.0 * q + 2.6 * q * q) - (.10 * math.sin((t - LOCK) * 40) * math.exp(-(t - LOCK) * 9) if t > LOCK + .06 else 0)
    bake(GS, "rotation_euler", lambda t: (0, -gang(t), 0), t0=FALL - .1, t1=LOCK + 1.2); fo = tr((0, 0), (A("weights"), .06), (SWING - .05, .15), (SWING + .4, 1), (99, 1)); [bake(pv, "rotation_euler", lambda t, a0=a0: (0, -a0 + .62 * fo(t) * (1 if t < CATCH else 0), 0), t0=A("weights") - .1, t1=CATCH + .1) for pv, a0 in FW]
    vis([GG], [(GOV - .3, 1e9)]); x.fall(GG, GOV, 5, .3, .05); k.sound("impact", GOV, 2); k.dust(GOV, (GX, 0, DECK + .1), .9); k.sound("impact", LOCK + .06, 4); k.sound("metal", LOCK + .08, 4); k.sound("metal", LOCK + .3, 3); sparks(LOCK + .06, (GX + .45, -.1, GZ + .25), 22, (1, -2.5, 1), 2.4, .6); sparks(LOCK + .28, (g1, GY - .1, GZ - .86), 14, (0, -2, .5), 1.8, .5); flash(gvm, A("governor"), A("governor", end=True)); flash(flm, A("weights"), A("weights") + .35)

    # ================================================================ pancake, toast, dial
    pm = k.mat("pancake", "#E0A24C", .7, 0, 0, 0, 0, .25, 30); pe = k.mat("pedge", "#F3D595", .8); sym = k.mat("syrup", "#7A3410", .1, 0, 0, 1); PCO = []
    for q in range(3): a_, b_ = ((0, 0), (.025, -.015), (-.02, .02))[q]; PCO += [k.cyl(.31 + .012 * q, .072, (a_, b_, -.064 * q), pm, .026, 48), k.cyl(.318 + .012 * q, .022, (a_, b_, -.064 * q), pe, .008, 48)]
    PCO += [k.cyl(.20, .014, (0, 0, .040), sym, .006, 40), k.box((.13, .13, .055), (.01, -.02, .072), k.mat("butter", "#FFE27A", .3, 0, 0, .5), .014)] + [k.ball(1, (.30 * math.cos(q), .30 * math.sin(q), -.03), sym, (.035, .035, .085)) for q in (-1.2, -2.1, -.4, 1.1)] + [k.box((.05, .16, .012), (.25 * math.cos(q), .25 * math.sin(q), .038), sym, .004) for q in (-1.57,)]; PC = k.group(PCO, (0, 0, 0), "pancakeg")
    ph_ = tr((PANC - .42, 1), (PANC, 0), ease=False); bake(PC, "location", lambda t: (BX + .05, .72, H(t) + 2.06 + 3.0 * ph_(t) ** 1.6), t0=PANC - .5, t1=CATCH + 1.6); bake(PC, "rotation_euler", lambda t: (.05 + 5 * ph_(t), .08, 0), t0=PANC - .5, t1=PANC + .1); vis([PC], [(PANC - .42, CATCH + 1.4)]); k.sound("splat", PANC, 0); k.sound("pop", PANC, 2)
    tm, cr = k.mat("toastm", "#D8A050", .9, 0, 0, 0, 0, .5, 60), k.mat("crust", "#6E3C16", .8)
    for i, (a, d) in enumerate(((-.42, 0), (.42, .07))):
        out = [(-.52, 0), (.52, 0), (.52, .72), (.62, .86), (.58, 1.06), (.40, 1.14), (-.40, 1.14), (-.58, 1.06), (-.62, .86), (-.52, .72)]; g = k.group([x.side("toast", out, -.075, .075, cr, .04), x.side("toastf", [(p * .88, .06 + q * .89) for p, q in out], -.09, .09, tm, .02)], (0, 0, 0), "toastg"); g.parent = CAR; g.scale = (.78,) * 3
        th_ = tr((TOAST - .12 + d, 0), (TOAST + .08 + d, 1.0), (TOAST + .22 + d, .82), (TOAST + .5 + d, .88)); bake(g, "location", lambda t, a=a, i=i, th_=th_: (a, SY - .62 + .02 * i, 1.75 + 1.02 * th_(t)), t0=TOAST - .3, t1=REW0 + .4); vis([g], [(TOAST - .12 + d, REW0 + .25)])
    k.sound("ding", TOAST + .02, 0); k.sound("pop", TOAST, 3)
    DL = x.empty("dial", (0, SY - dp - .16, 3.15), CAR); dm = [k.mat("dg", "#4FA65A", .5), k.mat("dy", "#F4BC12", .5), k.mat("dr", "#C8301F", .5)]; dd = [k.cyl(.62, .10, (0, 0, 0), white, .02, 56), ring("dring", .60, .68, .16, chrome, (0, 0, 0), 56)]; dd[0].rotation_euler[0] = math.pi / 2
    for m_, a0, a1 in ((dm[0], 210, 95), (dm[1], 93, 52), (dm[2], 50, -30)): st_ = [RAD(a0 + (a1 - a0) * i / 16) for i in range(17)]; dd.append(x.side("dseg", [(.54 * math.cos(q), .54 * math.sin(q)) for q in st_] + [(.38 * math.cos(q), .38 * math.sin(q)) for q in st_[::-1]], -.066, -.05, m_))
    dd.append(k.text("SPEED", .13, (0, -.075, -.36), ink)); nd = x.side("needle", [(-.03, -.12), (.03, -.12), (.012, .50), (-.012, .50)], -.11, -.085, ink, .003); hb = k.cyl(.06, .10, (0, -.09, 0), red, .01, 20); hb.rotation_euler[0] = math.pi / 2; x.par(dd + [nd, hb], DL); na = tr((CATCH, -60), (CATCH + .9, 0), (A("little") - .1, 4), (A("little") + .35, 24)); bake(nd, "rotation_euler", lambda t: (0, RAD(na(t) + 1.6 * math.sin(t * 17)), 0), t0=CATCH, t1=70); vis([DL], [(CATCH + .3, PIT + .4)]); x.slide(DL, CATCH + .72, (0, -3, 2.5), .32); k.sound("pop", CATCH + .72, 2); flash(dm[1], A("little"), A("fast", 2))

    # ================================================================ pit
    PZ = -4.2; OPEN = A("So", 7) - .1 if False else PIT - .95; SHUT_ = CON + .02; FG = x.empty("frontground"); bake(FG, "location", lambda t: (0, 0, 0) if t < OPEN else (0, -5 * ((t - OPEN) / .5) ** 2, -15 * ((t - OPEN) / .5) ** 2) if t < OPEN + .5 else (0, 0, -90) if t < SHUT_ else (0, 0, -13 * (1 - sm(SHUT_, SHUT_ + .5, t))), cuts=(OPEN + .5, SHUT_), t0=OPEN - .1, t1=SHUT_ + .8); k.sound("dirt", OPEN, 3); k.sound("impact", OPEN + .05, 1)
    fgb = [boxes("plaza", [((0, HY / 2, -.45), (HX1 - HX0 - .01, -HY - .01, 1.12))], walk), boxes("plazal", [((-7.4, -3.2, .28), (1.8, 1.8, .5)), ((7.4, -3.2, .28), (1.8, 1.8, .5))], conc, .03)]; x.par(fgb, FG)
    for s in (-1, 1): e = inst(T_[1], (s * 7.4, -3.2, .5), 30 * s, .42); e.parent = FG
    boxes("ownblock", [(((a + b) / 2, (c + d) / 2, .06), (b - a, d - c, .16)) for a, b, c, d in ((-21.7, -9, -11.5, 41.5), (15, 49, -11.5, 41.5), (-9, 15, 23, 41.5), (-9, -4.92, 0, 23), (-4.92, 15, 3.12, 23), (2.94, 15, 0, 3.12), (9, 15, -11.5, 0))], walk); boxes("lobby", [((TX0 + 5.2, 2.1, .12), (10.4, 6.1, .10))], k.mat("lobbyf", "#C9BFAE", .2, 0, 0, .3))
    P0, P1 = FL - .1, FR_ + .3; sec = [((HX0 + P0) / 2, P0 - HX0), ((P1 + HX1) / 2, HX1 - P1)]; [k.add("cutface", [(c - w_ / 2, .0, -9), (c + w_ / 2, .0, -9), (c + w_ / 2, .0, .0), (c - w_ / 2, .0, .0)], [(0, 1, 2, 3)], soil) for c, w_ in sec]; k.add("cutface", [(P0, 0, -9), (P1, 0, -9), (P1, 0, PZ - .5), (P0, 0, PZ - .5)], [(0, 1, 2, 3)], soil)
    k.add("voidwalls", [(HX0, HY, 0), (HX0, 0, 0), (HX0, 0, -9), (HX0, HY, -9), (HX1, HY, 0), (HX1, 0, 0), (HX1, 0, -9), (HX1, HY, -9)], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (3, 7, 6, 2)], soil)
    boxes("pitbox", [((P0 + .15, 1.4, PZ / 2 - .2), (.35, 2.9, -PZ + .4)), ((P1 - .15, 1.4, PZ / 2 - .2), (.35, 2.9, -PZ + .4)), (((P0 + P1) / 2, 2.95, PZ / 2 - .2), (P1 - P0, .3, -PZ + .4)), (((P0 + P1) / 2, 1.4, PZ - .25), (P1 - P0, 2.9, .5))], conc, .01); lid = boxes("pitlid", [(((P0 + P1) / 2, 1.4, -.24), (P1 - P0 - .4, 2.7, .2))], conc, .01); vis([lid], [(0, CATCH)])
    boxes("ladder", [((P1 - .42, 1.8 + s * .2, PZ / 2), (.05, .05, -PZ)) for s in (-1, 1)] + [((P1 - .42, 1.8, PZ + .3 + i * .33), (.04, .4, .04)) for i in range(12)], yel, .005); stc = x.stones("soilstone", .09, [k.mat(f"stone{i}", c, .85, 0, 0, 0, 0, .3, 25) for i, c in enumerate(("#6E655A", "#574F46", "#7F7466"))], 6); [inst(stc, (a, -.01, z), R.uniform(0, 360), R.uniform(.5, 2.2)) for a, z in [(R.uniform(HX0, HX1), -.8 - 8 * R.random()) for _ in range(150)] if not (P0 - .1 < a < P1 + .1 and z > PZ - .7)]
    k.tube([(HX0, -.05, -2.2), (P0 - .1, -.05, -2.2)], .22, k.mat("pipe", "#7B4B2E", .7, .2, 0, 0, 0, .3, 14)); k.tube([(P1 + .1, -.05, -1.5), (HX1, -.05, -1.5)], .12, blue); k.tube([(P1 + .1, -.05, -3.4), (HX1, -.05, -3.3)], .16, k.mat("pipe2", "#9AA0A0", .5, .4))
    # shock absorber
    BF = x.empty("buffer", (BX, SY, PZ)); shm = k.mat("shm", "#D0281C", .25, .1, 0, .9); x.par([boxes("bbase", [((0, 0, .06), (1.5, 1.4, .12), 0)] + [((a, b, .16), (.12, .12, .1), 1) for a in (-.6, .6) for b in (-.55, .55)], [dark, chrome], .015), lathe("bcyl", [(.01, .1), (.50, .1), (.50, .22), (.42, .26), (.42, 1.75), (.48, 1.79), (.48, 1.95), (.01, 1.95)], shm, 56, "z")] + [ring("bband", .42, .445, .07, chrome, (0, 0, z), 56, "z") for z in (.55, 1.45)] + [boxes("oil", [((0, -.43, 1.0), (.16, .05, .62), 0), ((0, -.46, .92), (.10, .02, .42), 1)], [chrome, k.mat("oilm", "#E5A51C", .1, 0, 0, 1, .4)], .01)], BF)
    comp = lambda t: max(0.0, -.35 - H(t)) if LAND - .1 < t < CON + .4 else 0; pis = lathe("piston", [(.01, -1.4), (.20, -1.4), (.20, -.12), (.01, -.12)], chrome, 40, "z", (0, 0, 3.45)); pad = lathe("pad", [(.01, -.14), (.44, -.14), (.46, -.08), (.44, 0), (.01, 0)], black, 48, "z", (0, 0, 3.45)); pls = lathe("padpl", [(.01, -.2), (.5, -.2), (.5, -.14), (.01, -.14)], shm, 48, "z", (0, 0, 3.45)); x.par([pis, pad, pls], BF)
    for o in (pis, pad, pls): bake(o, "location", lambda t: (0, 0, 3.45 - comp(t)), t0=LAND - .2, t1=CON + .5)
    coil = k.tube([(.33 * math.cos(i / 16 * math.tau), .33 * math.sin(i / 16 * math.tau), 1.30 * i / 112) for i in range(113)], .045, k.mat("coil", "#F0B21A", .3, .2, 0, .6)); coil.location = (0, 0, 1.95); coil.parent = BF; bake(coil, "scale", lambda t: (1, 1, 1 - comp(t) / 1.30), t0=LAND - .2, t1=CON + .5)
    vis([BF], [(SHOCK - .4, 1e9)]); x.fall(BF, SHOCK, 7, .32, .05); k.sound("impact", SHOCK, 4); k.dust(SHOCK, (BX, .4, PZ + .2), 1.6, n=16); flash(shm, A("shock"), A("absorber") + .3); k.sound("thud", LAND, 3); k.sound("whoosh", LAND + .05, -3)

    # ================================================================ payoff: confetti, ding
    cfm = [k.mat(f"cf{i}", c, .5) for i, c in enumerate(("#C8261D", "#2F6DB3", "#F4BC12", "#FFFFFF", "#3C7D4B"))]; k.sound("ding", A("elevator"), 2); k.sound("impact", A("elevator"), 0)
    for i in range(90 if not LITE else 45): b = k.box((.07, .008, .05), (0, 0, 0), cfm[i % 5], 0); b.name = "confetti"; t = CON + .75 + R.uniform(0, .25); vis([b], [(t, t + 2.0)]); s = -1 if i % 2 else 1; x.throw(b, t, (BX + s * 1.6, -1.2, .4), (-s * R.uniform(-.5, 2.6), R.uniform(-2.2, .4), R.uniform(5, 9)), .12, (R.uniform(-8, 8), R.uniform(-8, 8), 4), 1.9)

    # ================================================================ birds, blimp
    wing = k.mat("bird", "#39404A", .8)
    for i in range(13):
        p = k.add("bird", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fl_ = R.uniform(8, 11); p0 = R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.65*sin(frame/30*{fl_:.2f}+{p0:.2f})+{s}*.1"
        r0, hh, w0, a0 = R.uniform(9, 26), R.uniform(141, 163), R.uniform(.22, .36), R.uniform(0, 6); bake(p, "location", lambda t, r0=r0, hh=hh, w0=w0, a0=a0: (-24 + r0 * math.cos(w0 * t + a0), 22 + r0 * math.sin(w0 * t + a0), hh + math.sin(t + a0))); bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (.9,) * 3
    BL = k.group([k.ball(1, (0, 0, 0), k.mat("blimp", "#E9EDF0", .4, 0, 0, .3), (17, 4.6, 4.6)), k.ball(1, (0, 0, -.0), red, (17.05, 4.62, 1.0)), k.box((5, 1.8, 1.6), (0, 0, -5.0), blue, .3), k.box((4, .2, 7.5), (-15, 0, 0), red, .1), k.box((4, 7.5, .2), (-15, 0, 0), red, .1)], (0, 0, 0), "blimpg"); k.key(BL, "location", 0, (-190, 210, 176), "LINEAR"); k.key(BL, "location", 81, (40, 250, 190), "LINEAR"); BL.rotation_euler[2] = .15

    # ================================================================ 1854: the fair in New York
    HS = x.empty("hall", (X0, 0, 0)); ho_ = []; irn = k.mat("hiron", "#E7DDC6", .5, .1, 0, .3); irb = k.mat("hblue", "#3F6E86", .5, .1); fw_ = k.tex("wood_planks", 2.2, tint=(1.5, 1.15, .82)); k.box((60, 90, .2), (X0, 15, -.1), fw_, 0); k.add("hallground", [(X0 - 900, -900, -.12), (X0 + 900, -900, -.12), (X0 + 900, 900, -.12), (X0 - 900, 900, -.12)], [(0, 1, 2, 3)], grass)
    gls = k.mat("hglass", "#CFE4EA", .08, 0, 0, .5, alpha=.16); segs, sb = [], []
    HW, HB = 13.0, 9.5
    for y_ in range(-18, 55, 6):
        for s in (-1, 1): segs += [((X0 + s * HW, y_, 0), (X0 + s * HW, y_, HB), .28), ((X0 + s * 8.6, y_, 0), (X0 + s * 8.6, y_, 4.4), .20), ((X0 + s * 8.6, y_, 4.4), (X0 + s * HW, y_, 4.4), .18), ((X0 + s * 8.6, y_, 4.4), (X0 + s * 8.6, y_, 5.4), .10)]
        segs += [((X0 + HW * math.cos(q / 18 * math.pi), y_, HB + HW * .82 * math.sin(q / 18 * math.pi)), (X0 + HW * math.cos((q + 1) / 18 * math.pi), y_, HB + HW * .82 * math.sin((q + 1) / 18 * math.pi)), .24) for q in range(18)]
        segs += [((X0 + (HW - 1.1) * math.cos(q / 18 * math.pi), y_, HB + (HW - 1.1) * .82 * math.sin(q / 18 * math.pi)), (X0 + HW * math.cos((q + 1) / 18 * math.pi), y_, HB + HW * .82 * math.sin((q + 1) / 18 * math.pi)), .09) for q in range(18)]
    for q in range(0, 19): a = q / 18 * math.pi; sb.append(((X0 + HW * math.cos(a), -18, HB + HW * .82 * math.sin(a)), (X0 + HW * math.cos(a), 54, HB + HW * .82 * math.sin(a)), .12))
    for s in (-1, 1): sb += [((X0 + s * HW, -18, z), (X0 + s * HW, 54, z), .12) for z in (2.2, 4.4, 6.8, HB)] + [((X0 + s * 8.6, -18, z), (X0 + s * 8.6, 54, z), .12) for z in (4.4, 5.4)] + [((X0 + s * 8.6, -18 + i * .75, 4.4), (X0 + s * 8.6, -18 + i * .75, 5.4), .035) for i in range(96)]; boxes("gallery", [((X0 + s * 10.8, 18, 4.36), (4.4, 72, .12))], fw_)
    segs += [((X0 + a, 54, 0), (X0 + a, 54, HB + .82 * math.sqrt(max(0, HW ** 2 - a ** 2))), .14) for a in range(-12, 13, 2)] + [((X0 - HW, 54, z), (X0 + HW, 54, z), .14) for z in (3, 6, 9.5)]; beams("arches", segs, irn); beams("purlins", sb, irb)
    vg = [(X0 + (HW + .1) * math.cos(q / 18 * math.pi), y_, HB + (HW + .1) * .82 * math.sin(q / 18 * math.pi)) for y_ in (-18, 54) for q in range(19)]; k.add("hallglass", vg, [(q, q + 1, q + 20, q + 19) for q in range(18)], gls).visible_shadow = False
    bcol = [red, white, k.mat("bnavy", "#23356B", .7)]
    for y_ in range(-12, 50, 6):
        for s in (-1, 1): g = boxes("banner", [((X0 + s * 8.55, y_ + 3 + (q - 1) * .55, 3.0), (.03, .52, 2.4), q) for q in range(3)], bcol); 
        if y_ < 6: continue
        gar = [(X0 - 8.6 + 17.2 * q / 40, y_, 8.6 - 1.9 * math.sin(q / 40 * math.pi)) for q in range(41)]; v_, f_, mi = [], [], []
        for q in range(0, 40): p, r_ = V(gar[q]), V(gar[q + 1]); j = len(v_); v_ += [tuple(p), tuple(r_), tuple((p + r_) / 2 - V((0, 0, .55)))]; f_.append((j, j + 1, j + 2)); mi.append(q % 3)
        g = k.add("bunting", v_, f_); [g.data.materials.append(m) for m in bcol]; g.data.polygons.foreach_set("material_index", mi)
    fp = [person("f0", "#3B2F2A", "#5A5147", "#3A2517", "top", armR=(0, -8), armL=(0, 8), head=(-18, 0)), person("f1", "#5B6B4A", "#3C3733", "#7A4A22", "bowler", armR=(-150, -14), head=(-22, 10)), person("f2", "#7D2F3A", "#7D2F3A", "#5B371D", "bonnet", skirt="#8E3A47", armR=(-30, -9), elbowR=-70, head=(-20, -10)), person("f3", "#3D5F7D", "#3D5F7D", "#C9A15A", "bonnet", skirt="#4B7294", armL=(-35, 9), elbowL=-70, head=(-20, 8)), person("f4", "#26262B", "#4A4A52", "#1D1512", "top", skin="#8D5A3C", armL=(-160, 16), head=(-20, -6)), person("f5", "#8A6A3E", "#40362C", "#2B1B12", "bowler", armR=(-155, -20), armL=(-155, 20), head=(-20, 0))]
    cr_ = 0
    for ring_, (rad, cnt) in enumerate(((5.4, 11), (6.7, 14), (8.0, 16))):
        for i in range(cnt):
            a = RAD(-14 + 208 * (i + .5 * (ring_ % 2)) / cnt); p = V((X0 + rad * math.cos(a) * 1.15, 1.0 + rad * math.sin(a), 0))
            e = inst(fp[(i * 5 + ring_ * 2) % 6], tuple(p), math.degrees(math.atan2(X0 - p.x, -(1.0 - p.y) * -1)) + 0, R.uniform(.94, 1.06)); d = V((X0, 1.0, 0)) - p; e.rotation_euler[2] = math.atan2(d.x, -d.y); ph = R.uniform(0, 6); z0 = p.z; bake(e, "location", lambda t, p=p, ph=ph: (p.x, p.y, .10 * abs(math.sin(t * 7 + ph)) * sm(DROP + .3, DROP + .5, t) + .012 * math.sin(t * 3 + ph)), t0=HALL - .1, t1=END)
    # the hoist: two posts with iron teeth, platform, wagon spring, rope over a pulley
    HP, PW, HT = 4.0, 1.55, 10.4; tw = k.tex("wood_planks", 1.3, tint=(1.7, 1.2, .78)); iron = k.mat("hoistiron", "#4A4F55", .45, .7); boxes("posts", [((X0 + s * (PW + .16), 1.0, HT / 2), (.30, .42, HT)) for s in (-1, 1)] + [((X0, 1.0, HT + .1), (4.3, .5, .34))] + [((X0 + s * (PW + .16), 1.0, .15), (.9, 1.8, .3)) for s in (-1, 1)], tw, .02); beams("braces", [((X0 + s * (PW + .16), 1.0 + d * .85, .25), (X0 + s * (PW + .16), 1.0 + d * .15, 3.0), .16) for s in (-1, 1) for d in (-1, 1)], tw, .01)
    TS = .16; boxes("rack", [((X0 + s * (PW - .02), 1.0, 5.2), (.05, .20, 10.0)) for s in (-1, 1)], iron)
    for s in (-1, 1): z_ = [.5 + i * TS for i in range(60)]; k.add("rackteeth", [q for z in z_ for q in ((X0 + s * (PW - .04), .90, z), (X0 + s * (PW - .17), .90, z), (X0 + s * (PW - .04), .90, z + TS * .85), (X0 + s * (PW - .04), 1.10, z), (X0 + s * (PW - .17), 1.10, z), (X0 + s * (PW - .04), 1.10, z + TS * .85))], [f for i in range(60) for f in ((i * 6, i * 6 + 1, i * 6 + 2), (i * 6 + 5, i * 6 + 4, i * 6 + 3), (i * 6, i * 6 + 3, i * 6 + 4, i * 6 + 1), (i * 6 + 1, i * 6 + 4, i * 6 + 5, i * 6 + 2))], iron)
    PL = x.empty("platform", (X0, 1.0, HP)); dz = tr((HALL, 0), (DROP, 0), (DROP + .16, -.30), (DROP + .22, -.24), (DROP + .30, -.27), ease=False); hup = tr((HALL - .1, -.9), (A("one", 3) if False else A("stood"), 0)); pz = lambda t: HP + hup(t) + dz(t); bake(PL, "location", lambda t: (X0, 1.0, pz(t)), t0=HALL - .1, t1=END)
    lo = [boxes("plat", [((0, 0, -.10), (2 * PW - .42, 1.9, .18), 0), ((0, -.985, -.11), (2 * PW - .46, .07, .24), 0), ((-PW + .32, 0, 1.45), (.14, .20, 3.0), 0), ((PW - .32, 0, 1.45), (.14, .20, 3.0), 0), ((0, 0, 2.95), (2 * PW - .5, .24, .22), 0)] + [((s * (PW - .32), -.11, z), (.18, .02, .12), 1) for s in (-1, 1) for z in (.4, 1.5, 2.6)], [tw, iron], .012)]; x.par(lo, PL)
    bar = k.model("wine_barrel_01", (.80, .45, 0), 0, .85); bar.parent = PL; crt = k.model("wooden_crate_01", (-.75, .5, 0), 12, .9); crt.parent = PL
    def leaf(fl_): return [(-(PW - .20 - .10 * (1 - fl_)) + 2 * (PW - .20 - .10 * (1 - fl_)) * i / 20, 0, 3.12 + .42 * (1 - fl_) * math.sin(i / 20 * math.pi) + .04) for i in range(21)]
    spm = k.mat("springm", "#E2581B", .35, .3, 0, .5); LFs = []
    for q in range(3):
        c0, c1 = leaf(0), leaf(1); s_ = 1 - .24 * q; o = k.tube([(a * s_, b, z - q * .055) for a, b, z in c0], .042, spm); o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="flat", from_mix=False); [setattr(d, "co", (a * s_, b, z - q * .055)) for d, (a, b, z) in zip(sk.data, c1)]; [k.key(sk, "value", t, v, "QUAD", "EASE_OUT") for t, v in ((CHOP, 0), (CHOP + .15, 1))]; o.parent = PL; LFs.append(o)
    paw = [boxes("pawl", [((0, 0, 0), (.22, .16, .10))], spm, .01) for _ in (0, 1)]; pw_ = tr((CHOP, 0), (CHOP + .15, 1)); [(setattr(o, "parent", PL), bake(o, "location", lambda t, s=s: (s * (PW - .36 + .16 * pw_(t)), 0, 3.14), t0=CHOP - .1, t1=CHOP + .4)) for o, s in zip(paw, (-1, 1))]
    ZP = HT - .15; pu = ring("pulley", .06, .34, .12, iron, (X0 + .34, 1.0, HT + .55), 32); beams("pulst", [((X0 + .34, 1.0 + s * .12, HT + .2), (X0 + .34, 1.0 + s * .12, HT + .6), .08) for s in (-1, 1)], iron); CUTZ = 8.4; hr0 = k.cyl(.045, 1, (0, 0, 0), ropeh, 0, 16); hr0.data.transform(__import__("mathutils").Matrix.Translation((0, 0, -.5))); hr0.location = (X0, 1.0, HT + .55); bake(hr0, "scale", lambda t: (1, 1, HT + .55 - pz(t) - 3.5), t0=HALL - .1, t1=CHOP + .1); vis([hr0], [(HALL - .1, CHOP)]); k.tube([(X0, 1.0, HT + .55), (X0 + .10, 1.0, HT + .79), (X0 + .34, 1.0, HT + .89), (X0 + .58, 1.0, HT + .79), (X0 + .68, 1.0, HT + .55), (X0 + .70, 1.02, HT - .5), (X0 + 2.6, 1.6, 5.0), (X0 + 3.4, 2.2, .1)], .045, ropeh)
    hu = k.tube([(0, 0, 0), (.01, 0, -.6), (.05, -.03, -1.6), (.02, -.05, HT * 0 - 2.45)], .045, ropeh); hu.location = (X0, 1.0, HT + .55); vis([hu], [(CHOP, 1e9)]); [k.key(hu, "rotation_euler", CHOP + i * .16, (0, .32 * (-1) ** i * .72 ** i, 0), "SINE") for i in range(10)]
    hl2 = k.tube([(0, 0, 0), (0, 0, .5), (.12, -.12, .85), (.40, -.25, .8), (.60, -.35, .35), (.66, -.40, -.05)], .045, ropeh); hl2.location = (0, 0, 3.45); hl2.parent = PL; vis([hl2], [(CHOP, 1e9)])
    # Otis on the platform, the man with the ax on a scaffold
    OT = swap(k.builder((0, 0, 0)), "#22232A", "#3B3D46", "#3A2A1E", "top"); OT["root"].parent = PL; OT["root"].location = (0, -.25, 0); par(k.ball(1, (0, -.10, .075), k.mat("h#3A2A1E", "#3A2A1E", .6), (.135, .10, .115)), OT["head"]); par(k.box((.12, .03, .10), (0, -.165, .40), red, .02), OT["body"]); x.R = R
    k.pose(OT, None, armR=(0, -12), armL=(-35, 10), elbowL=-70); k.pose(OT, A("Elisha"), .3, armR=(-165, -18)); [k.pose(OT, A("Elisha") + .35 + i * .28, .26, armR=(-165, -40 if i % 2 else -10)) for i in range(8)]; k.pose(OT, A("had"), .3, armR=(-10, 30), armL=(-10, -30), elbowL=0, head=(-10, 0)); k.pose(OT, DROP, .12, armR=(-60, 50), armL=(-60, -50), kneeL=16, kneeR=16, legL=-8, legR=-8); k.pose(OT, DROP + .55, .22, armR=(-170, -20), armL=(-170, 20), kneeL=0, kneeR=0, legL=0, legR=0)
    [inst(T_[i % 3], (X0 + (1 if i % 2 else -1) * R.uniform(19, 70), R.uniform(-30, 110), -.1), i * 40, R.uniform(.8, 1.5)) for i in range(44 if not LITE else 26)]; SCX, SCZ = -3.0, 7.45; boxes("scaffold", [((X0 + SCX + .30, 1.0, SCZ - .08), (1.9, 1.5, .14))] + [((X0 + SCX + .3 + s * .85, 1.0 + d * .65, SCZ / 2 - .1), (.13, .13, SCZ)) for s in (-1, 1) for d in (-1, 1)], tw, .01); beams("scb", [((X0 + SCX + .3 - .85, 1.0 + d * .65, .4), (X0 + SCX + .3 + .85, 1.0 + d * .65, 3.4), .07) for d in (-1, 1)] + [((X0 + SCX + .3 + .85, 1.0 + d * .65, 3.4), (X0 + SCX + .3 - .85, 1.0 + d * .65, 6.5), .07) for d in (-1, 1)], tw)
    AX = swap(k.builder((X0 - 1.98, .46, SCZ), 106), "#B9A98C", "#5A4632", "#8A5A2C", "bowler"); ah = x.side("axhead", [(-.07, .52), (.08, .54), (.30, .42), (.34, .78), (.08, .70), (-.07, .70)], -.035, .035, k.mat("axh", "#C9CFD2", .2, 1), .006); ah.rotation_euler[2] = -math.pi / 2; ax = k.group([k.cyl(.030, 1.5, (0, 0, .0), tw, .006, 14), ah], (0, 0, 0), "axg"); ax.parent = AX["elbowR"]; ax.location = (.10, -.24, -.80); ax.rotation_euler = (RAD(160), 0, 0)
    RAISE = dict(armR=(-165, 6), armL=(-165, -6), elbowR=-35, elbowL=-35, body=(-10, 0), head=(-10, 0)); HITP = dict(armR=(-68, 10), armL=(-68, -10), elbowR=-6, elbowL=-6, body=(20, 0), head=(6, 0)); k.pose(AX, None, armR=(-60, 4), armL=(-60, -4), elbowR=-50, elbowL=-50); k.pose(AX, A("had") + .1, .5, **RAISE); k.pose(AX, CHOP - .13, .13, **HITP); k.sound("wood", CHOP, 5); k.sound("impact", CHOP, 2); k.sound("whoosh", CHOP - .18, 1)
    for i in range(14): q = k.box((.02, .012, .10), (X0, .95, CUTZ), ropeh, 0); q.name = "debris"; vis([q], [(CHOP, CHOP + 1.0)]); x.throw(q, CHOP, (X0, .95, CUTZ), (R.uniform(-1, 3), R.uniform(-2, 1), R.uniform(0, 3)), .1, (9, 4, 3), 1.0)
    k.sound("impact", DROP + .16, 4); k.sound("metal", DROP + .17, 3); [k.dust(DROP + .16, (X0 + s * (PW - .15), .8, HP + 2.85), .5) for s in (-1, 1)]; ru = x.rule(1.0, (X0 + PW + .16, .74, HP + 2.50), "z", .16, .25); vis([ru], [(DROP + .15, 1e9)]); x.slide(ru, A("few") - .1, (1.5, -2, 0), .3); mk = boxes("dropmark", [((X0 + PW - .32, .86, HP + 3.06), (.42, .02, .03)), ((X0 + PW - .32, .86, HP + 2.79), (.42, .02, .03)), ((X0 + PW - .22, .85, HP + 2.925), (.03, .02, .25))], yel); vis([mk], [(DROP + .3, 1e9)]); k.sound("cheer", DROP + .4, 0); k.sound("pop", A("few") - .1, 0)
    b54 = k.group([k.box((5.2, .12, 1.5), (0, 0, 0), k.mat("b1854", "#7A1F1C", .5, 0, 0, .3), .03), k.box((4.9, .13, 1.22), (0, -.005, 0), k.mat("b1854b", "#EFE3C6", .6), .02), k.text("1854", .95, (0, -.09, -.10), k.mat("ink54", "#3A1A14", .6), .02), k.text("NEW YORK", .30, (0, -.09, .42), k.mat("ink54", "#3A1A14", .6), .01)], (X0, 1.35, HT + 1.9), "board1854"); beams("bst", [((X0 + s * 1.9, 1.35, HT + .2), (X0 + s * 1.9, 1.35, HT + 1.3), .10) for s in (-1, 1)], tw)

    # ================================================================ the builder
    J = k.builder((0, 0, 0)); incar = lambda a, b, r_=0, dz_=None: (lambda t: ((BX + a, b, H(t) + (dz_(t) if dz_ else 0)), r_)); at_ = lambda a, b, z, r_=0: (lambda t: ((a, b, z), r_)); flt = lambda t: .42 * sm(SNAP + .1, SNAP + .5, t) * (1 - sm(HIT - .02, HIT + .02, t)) + .04 * math.sin(t * 9); flt2 = lambda t: .40 * sm(GONE + .1, GONE + .6, t) * (1 - sm(REW0, REW0 + .2, t)); flt3 = lambda t: .30 * (1 - sm(WEDGE + .1, WEDGE + .3, t)); upz = lambda t: .30 * sm(UP1 - .05, UP1 + .02, t) * (1 - sm(UP1 + .25, UP1 + .45, t))
    pos = [(0, incar(.05, .62, 12)), (SNAP, incar(0, .95, 0, flt)), (BACK, incar(0, .9, 0)), (SIX - .1, incar(-.1, .50, 10)), (SMOKE - .75, at_(2.05, .42, DECK + .34, -40)), (STACK - .4, incar(-.2, .75, 30)), (ALONE + .3, incar(0, .85, 0)), (UP0, incar(0, .9, 0, upz)), (UP1 + .95, at_(2.0, .42, DECK + .34, -60)), (A("But", 3) - .05, incar(.1, .8, 0, flt2)), (JAW - .9, incar(.1, .8, 0)), (FALL, incar(0, .9, 0, flt3)), (STOP, incar(.05, .75, 0)), (CON + .45, incar(.05, .62, 0))]
    sch = [(a, pos[i + 1][0] if i + 1 < len(pos) else 999, f_) for i, (a, f_) in enumerate(pos)]; Bp = lambda t: next(f_(t) for a, b, f_ in sch if a <= t < b); cuts = [a for a, _, _ in sch if a > 0]; bake(J["root"], "location", lambda t: Bp(t)[0], cuts); bake(J["root"], "rotation_euler", lambda t: (0, 0, RAD(Bp(t)[1])), cuts)
    side = lambda p: {n_: (v[0], -v[1]) if n_[:3] == "arm" and isinstance(v, tuple) and abs(v[0]) < 90 and abs(v[1]) >= 20 else v for n_, v in p.items()}   # a hanging arm goes outward with the other sign
    REST, CH, HD = x.REST, x.CHEER, x.HEAD; stand = lambda t, **p: k.pose(J, t + .01, .03, **side({**REST, **p})); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **side(p)); AIR = dict(armR=(-160, -45), armL=(-160, 45), legL=-20, legR=14, kneeL=40, kneeR=30, head=(-14, 0)); CLING = dict(armR=(-20, -72), armL=(-20, 72), elbowR=-10, elbowL=-10); OK_ = dict(armR=(-95, -12), elbowR=-60)
    k.pose(J, None, **side(CLING), head=(26, 0), body=(8, 0)); P_(.5, .3, head=(30, 18)); P_(1.05, .3, head=(4, -10), body=(0, 0), legL=-6, legR=6); P_(1.9, .25, head=(34, 0), body=(12, 0)); P_(2.6, .3, head=(-28, 0), body=(-4, 0)); P_(3.2, .2, **HD); stand(SNAP, **AIR); [P_(SNAP + .1 + i * .18, .17, armR=(-150 + 40 * (i % 2), -45), armL=(-110 - 40 * (i % 2), 45), legL=-30 + 40 * (i % 2), legR=10 - 40 * (i % 2)) for i in range(8)]
    P_(HIT, .06, **{**REST, "legL": -84, "legR": -84, "kneeL": 20, "kneeR": 20, "body": (10, 0), "armR": (-20, -40), "armL": (-20, 40)}); stand(BACK, **CLING, head=(-10, 0)); P_(SIX, .2, **{**REST, "head": (-30, 0)}); P_(ONE + .05, .1, **{**CLING, "body": (-10, 0)}); P_(A("other") + .2, .25, **{**REST, "armR": (-160, -14), "head": (-20, 0)}); P_(HEAVY - .4, .2, **{**REST, **HD}); stand(SMOKE - .75, armR=(-120, -30), armL=(-120, 30), head=(-6, 0)); [P_(SMOKE + i * .16, .15, armR=(-100 - 50 * (i % 2), -20), armL=(-100 - 50 * ((i + 1) % 2), 20)) for i in range(10)]
    stand(STACK - .4, armR=(-150, 22), head=(-6, 20)); P_(A("almost") - .1, .3, **{**REST, "armR": (-60, -70), "armL": (-60, 70)}); P_(A("counterweight"), .2, **{**REST, "armR": (-95, 30), "head": (0, 30)}); P_(DOWN0 + .3, .3, **REST); P_(HALF - .2, .2, **{**REST, "body": (0, 0), "head": (0, 20)}); stand(ALONE + .3, armR=(-160, -14)); P_(A("alone") + .3, .2, **{**REST, "armR": (-25, -55), "armL": (-25, 55), "elbowR": -45, "elbowL": -45}); P_(A("heavier"), .2, **{**REST, **CLING, "head": (0, 30)}); P_(QUIT, .15, **{**REST, "head": (-30, 0), "armR": (-20, -40), "armL": (-20, 40)}); P_(UP0 + .05, .15, **{**REST, **CLING, "kneeL": 30, "kneeR": 30, "legL": -25, "legR": -25}); P_(UP1, .06, **{**REST, "armR": (-150, -70), "armL": (-150, 70), "head": (30, 0)}); P_(UP1 + .3, .2, **{**REST, **HD})
    stand(UP1 + .95, armR=(-80, 10), armL=(-80, -10), body=(8, 0)); P_(BRK + .05, .15, **{**REST, "armR": (-92, 4), "armL": (-92, -4), "body": (16, 0)}); P_(A("When") + .1, .3, **{**REST, "head": (-14, 40)}); P_(DIES + .1, .15, **{**REST, **HD}); P_(SHUT + .3, .2, **{**REST, "armR": (-150, -14)}); P_(A("Pretty"), .2, **{**REST, "armR": (-95, -10), "elbowR": -70, "armL": (-20, 40), "elbowL": -70}); stand(A("But", 3) - .05, head=(-34, 0)); P_(ALL, .1, **{**REST, **CLING, "head": (-34, 0)}); P_(GONE + .1, .2, **AIR); [P_(GONE + .3 + i * .2, .19, armR=(-150 + 50 * (i % 2), -45), armL=(-100 - 50 * (i % 2), 45), legL=-30 + 40 * (i % 2), legR=10 - 40 * (i % 2)) for i in range(12)]
    stand(JAW - .9, armR=(-30, -50), armL=(-30, 50), elbowR=-40, elbowL=-40); P_(JAW, .15, **{**REST, "head": (34, 0), "body": (10, 0)}); P_(A("itself"), .2, **{**REST, **OK_}); stand(FALL, **AIR); [P_(54.6 + i * .2, .19, armR=(-150 + 50 * (i % 2), -45), armL=(-100 - 50 * (i % 2), 45), legL=-30 + 40 * (i % 2), legR=10 - 40 * (i % 2)) for i in range(16)]; P_(WEDGE + .25, .15, **{**REST, **CLING, "kneeL": 40, "kneeR": 40, "legL": -34, "legR": -34, "body": (12, 0)}); stand(STOP, **CLING, kneeL=30, kneeR=30, legL=-25, legR=-25); P_(STOP + .4, .25, **{**REST, "armR": (-25, -30), "armL": (-25, 30), "head": (20, 25)}); P_(A("but") + .1 if False else A("not") - .3, .2, **{**REST, "armR": (-70, -20), "elbowR": -80, "armL": (-70, 20), "elbowL": -80}); P_(PANC + .02, .1, **{**REST, "kneeL": 14, "kneeR": 14, "legL": -10, "legR": -10, "armR": (-20, -50), "armL": (-20, 50)}); P_(PANC + .3, .2, **{**REST, "armR": (-30, -50), "armL": (-30, 50), "elbowR": -45, "elbowL": -45})
    P_(CATCH + .8, .2, **{**REST, "armR": (-165, -20), "head": (-20, 0)}); P_(A("wedges", 2), .2, **{**REST, "head": (36, 0), "body": (12, 0)}); P_(LAND, .1, **{**REST, "kneeL": 40, "kneeR": 40, "legL": -30, "legR": -30, "armR": (-30, -50), "armL": (-30, 50)}); P_(LAND + .5, .25, **REST); P_(CON + .5, .2, **{**REST, **CH}); [P_(CON + 1.45 + i * .25, .24, armR=(-165, -40 if i % 2 else -10), armL=(-165, 40 if i % 2 else 10)) for i in range(7)]

    # ================================================================ camera: one flight, about 35 views a minute
    rel = lambda fn, t, o: (fn, o); fly_ = k.fly; k.fly = lambda items, **kw: fly_([(q[0], tuple(V(q[1][0](q[0] + (0 if q[4] == "cut" else q[4][0] if isinstance(q[4], tuple) else q[4]))) + V(q[1][1])) if callable(q[1][0]) else q[1], *q[2:]) for q in items], **kw)  # rel: place is counted from where the moving thing is when the camera arrives
    pt = lambda *p: (lambda t: V(p)); F0 = (BX, SY, FZ); hit_ = lambda t: V((BX, SY, H(t) + 3.1)); hitf = lambda t: hit_(min(t, GONE)); wt = lambda t: V((WX, SY, W(t) + 1.6)); mid = lambda t: (C(t) + wt(t)) / 2; und = lambda t: V((BX, SY, H(t) - .45)); lev = lambda t: V((-2.65, .55, H(t) + 1.1)); wd = lambda t: V((RL, SY, H(t) - .60)); hd = lambda t: V((BX + .1, .8, H(t) + 1.55)); dl = lambda t: V((BX, .2, H(t) + 2.95)); M0, B0, G0 = (SX, 2.0, ZS), (SX, -.12, ZS - .1), (GX + .1, 0, GZ - .1)
    tip = lambda t: V((g1, GY, g0 + min(gup(t), GZ - g0 - .3)))
    k.fly([
        (0, rel(C, 0, (2.0, -3.1, 4.7)), C, 22, "cut", 9), (.85, rel(C, 2, (2.7, -5.4, 1.0)), C, 24, 1.3, 7), (1.95, rel(C, 3, (2.5, -5.0, -1.9)), C, 23, 1.0, 5), (2.8, (BX + .95, SY - 1.75, FZ - .15), F0, 27, 1.35, 6), (4.95, rel(C, 6, (2.7, -5.6, 3.0)), C, 23, 1.0, 4),
        (7.3, rel(hit_, 8, (2.6, -5.2, 1.7)), hit_, 24, "cut", -5), (9.6, rel(hit_, 10.8, (1.3, -3.0, .8)), hit_, 24, 1.3, -5), (10.95, (BX + 1.3, -2.7, 147.7), (BX, SY, 150.6), 23, 1.3), (12.3, rel(C, 13.5, (2.9, -4.9, -2.3)), C, 23, 1.3), (13.25, (4.5, -3.0, 158.6), M0, 23, 1.35), (15.45, rel(wt, 16.8, (1.4, -5.2, 1.2)), wt, 24, 1.4),
        (17.3, (1.8, -5.0, 159.3), (SX, SY, 156.0), 23, 1.35), (18.75, (4.2, -11.6, 151.8), (.1, SY, 150.4), 23, 1.5, 4), (20.7, rel(wt, 21.9, (2.0, -4.4, 1.2)), wt, 24, 1.4), (22.5, rel(C, 23.9, (2.7, -5.6, 1.4)), C, 24, 1.4), (24.2, rel(C, 25.4, (.9, -4.3, .7)), C, 24, 1.3, 5), (27.15, rel(mid, 28.5, (1.8, -8.4, -1.2)), mid, 24, 1.45, 5),
        (28.75, (3.7, -10.2, 149.4), (.0, SY, 150.6), 23, 1.4, 4), (31.5, (1.9, -3.9, 157.8), B0, 24, 1.4), (33.05, (4.6, -5.6, 158.7), (SX, 1.2, 156.8), 23, 1.4), (34.55, (.5, -2.7, 157.2), B0, 25, 1.2), (35.85, (3.3, -3.2, 157.3), (1.6, .3, 156.4), 24, 1.25), (37.0, (2.7, -7.8, 152.6), (-.2, .6, 151.0), 23, 1.4, 4), (38.7, (.9, -4.3, 156.8), B0, 24, 1.3, 4),
        (39.85, rel(C, 40.9, (2.3, -4.6, 3.2)), C, 23, 1.05, 5), (41.4, rel(C, 42.5, (2.8, -6.0, .4)), C, 24, 1.2), (42.8, rel(und, 43.7, (1.2, -4.0, -1.5)), und, 23, 1.25), (44.85, rel(lev, 45.9, (-.3, -3.4, .2)), lev, 24, 1.35), (46.3, rel(tip, 47.6, (-1.3, -3.6, -.3)), tip, 24, 1.3), (47.8, (GX + .5, -2.8, GZ + .35), G0, 25, 1.2), (50.0, (GX - .4, -1.8, GZ + .1), (GX, 0, GZ), 25, 1.3),
        (51.9, (GX + .8, -2.0, GZ - .2), (GX + .2, 0, GZ - .3), 25, 1.2), (54.45, rel(C, 55.8, (-2.4, -5.2, 2.0)), C, 23, 1.35), (56.1, rel(lev, 57.2, (-.9, -2.9, .5)), lev, 24, 1.15), (57.4, rel(wd, 58.3, (.55, -2.4, -.6)), wd, 25, 1.0), (59.0, rel(C, 60.2, (2.5, -6.0, .5)), C, 24, 1.4), (60.6, rel(hd, 61.6, (1.0, -2.8, .6)), hd, 24, 1.2), (62.0, rel(dl, 63.3, (1.2, -3.7, .1)), dl, 24, 1.5, 5),
        (64.6, rel(wd, 65.8, (.8, -2.2, -.3)), wd, 25, 1.3), (66.1, (.6, -6.3, -1.2), (BX, SY, -1.9), 24, (1.55, 3.2), 5), (69.85, (1.5, -5.4, 1.9), (BX, 0, 1.5), 24, (1.4, 2.6)), (71.35, rel(C, 72.9, (4.6, -8.6, -1.6)), C, 23, 1.4, 5), (73.05, (X0 + 5.0, -9.8, 4.4), (X0, 1.0, 6.4), 23, "cut", 5), (74.4, (X0 + 1.9, -3.5, HP + 1.7), (X0, .8, HP + 1.35), 24, 1.4, 5),
        (76.05, (X0 - 1.6, -7.8, 8.4), (X0 - .3, 1.0, 5.8), 23, 1.35), (77.4, (X0 + 1.7, -3.5, 9.9), (X0 - .75, .8, 8.55), 24, 1.25), (78.95, (X0 + .4, -2.9, HP + 3.2), (X0 + .75, 1.0, HP + 2.7), 24, 1.0)], orbit=4.5)
