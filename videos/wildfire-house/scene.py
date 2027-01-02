"""Wildfire house: why houses burn from embers, and how to stop it. One ranch house, front wall y = 0, x -6.5..6.5, depth 8, ridge along x at y = 4, attic vent in the right gable.
The hill with the fire lies behind (+y), the lawn, the street and the camera in front (-y), the wood fence runs to the right along y = 1, the driveway is on the left.
The short loops: everything that moves by a formula uses C(t), which is t in the first half and t - END in the second, so frame N + 1 is frame 1."""
import bpy, bmesh, functools, math, os, random
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
LITE = bool(os.environ.get("LITE")); HW, HD, WT, SL, OV, GX = 6.5, 8.0, 2.7, .55, .6, 6.85     # half width, depth, wall top, roof slope, eave overhang, half roof length
ZE = WT + .12; RZ = ZE + SL * HD / 2                                                             # roof height above the front wall, ridge
def Euler3(r): return Matrix.Rotation(r.uniform(0, 6.28), 4, V3(r))
def V3(r): return Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1) + .01)).normalized()
def roofz(b): return ZE + SL * min(b, HD - b)

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(14); V = Vector; tr, vis, boxes, beams, bake, flash, inst = x.track, x.vis, x.boxes, x.beams, x.bake, x.flash, x.inst
    END = k.end; SW = 44.6; C = lambda t: t if t < SW else t - END; w = lambda n: math.tau * n / END; gm = k.s.collection.objects; BACK = A("skip")          # BACK: everything returns to its first state
    k.grade = ("AgX - Medium High Contrast", .12)
    def sm(a, b, v): u = max(0.0, min(1.0, (v - a) / (b - a))); return u * u * (3 - 2 * u)
    N = lambda a, b=0, c=0: noise.noise(V((a, b, c)))
    def keys(o, prop, pts, interp="LINEAR"): [k.key(o, prop, t, v, interp) for t, v in pts]
    # ================================================================ times
    QUIT, ROOFFIRE, OUT, NEXT = A("quits"), A("now") - .05, A("So") - .05, A("Next"); FLAM, EMB = A("flames"), A("embers"); NINE, TEN = A("nine"), A("ten"); RIP, STEEL = A("rip"), A("steel"); GUT, LEAF = A("gutter"), A("dry")
    SCOOP, COVER, MULCH, CAMP = A("scoop"), A("cover"), A("mulch"), A("campfire"); DIG, FIVE, LAY, STONE, ZONE, FIZ = A("dig"), A("five"), A("lay"), A("stone"), A("zone"), A("fizzle"); SUCK, VENT, BURNS = A("sucked"), A("vents"), A("burns"); MESH = A("mesh")
    FENCE, FUSE, STRAIGHT, SWAP, GATE = A("fence"), A("fuse"), A("straight"), A("swap"), A("gate"); CON, HARD, LAH, ROUND, BURNED, THERE = A("Congrats"), A("harder"), A("Lahaina"), A("around"), A("burned"), A("there", 2); THOSE, TERM = A("stones", 2), A("termites")

    # ================================================================ sky and light
    k.sky("kloofendal_48d_partly_cloudy_puresky", 140, 1.0, 4.6, 40, -38); n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; hs = n.new("ShaderNodeHueSaturation"); l.new(env.outputs[0], hs.inputs["Color"]); l.new(hs.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0])
    def look(t, m):
        sun, sc, sat, col, st = m
        for o, p, v in ((k.sun.data, "energy", sun), (k.sun.data, "color", sc), (hs.inputs["Saturation"], "default_value", sat), (tint.inputs[7], "default_value", (*col, 1)), (bg.inputs[1], "default_value", st)): k.key(o, p, t, v, "SINE")
    DAY, FIRE, DUSK, STORM = (4.6, (1, .90, .76), 1.0, (1, 1, 1), 1.0), (3.5, (1, .74, .50), .8, (1.0, .84, .70), .86), (.9, (1, .60, .40), .55, (.62, .52, .52), .52), (2.0, (1, .62, .38), .6, (.92, .66, .50), .66)
    for t, m in ((0, FIRE), (OUT + 1.1, FIRE), (NEXT + .3, DAY), (BURNS - .55, DAY), (BURNS + .05, DUSK), (A("cover", 2) - .1, DUSK), (A("cover", 2) + .35, DAY), (CON - .1, DAY), (CON + .6, STORM), (64.0, STORM), (64.9, DAY), (ROUND - .2, DAY), (ROUND + .5, FIRE), (THERE - .5, FIRE), (THERE + .2, DAY), (BACK + .3, DAY), (76.9, FIRE), (END + .5, FIRE)): look(t, m)

    # ================================================================ shader helpers
    def M(nt, op, a, b=None, c=None, clamp=False):
        q = nt.nodes.new("ShaderNodeMath"); q.operation, q.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[0]
    def mixc(nt, f, a, b, mode="MIX"):
        q = nt.nodes.new("ShaderNodeMix"); q.data_type, q.blend_type = "RGBA", mode
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            elif isinstance(v, tuple): q.inputs[i].default_value = (*v[:3], 1)
            else: nt.links.new(v, q.inputs[i])
        return q.outputs[2]
    def rng(nt, v, a, b, c=0.0, d=1.0):
        q = nt.nodes.new("ShaderNodeMapRange"); nt.links.new(v, q.inputs["Value"])
        for i, u in zip((1, 2, 3, 4), (a, b, c, d)): q.inputs[i].default_value = u
        return q.outputs[0]
    def nz(nt, P, scale, detail=4):
        q = nt.nodes.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, detail; nt.links.new(P, q.inputs["Vector"]); return q.outputs["Fac"]
    def xyz(nt, P): q = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(P, q.inputs[0]); return q.outputs
    def pos(nt): return nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    def val(nt, pts=None, v=0.0):
        q = nt.nodes.new("ShaderNodeValue").outputs[0]; q.default_value = v
        if pts: keys(q, "default_value", pts)
        return q
    def clock(nt): return val(nt, [(0, 0.0), (SW - .02, SW - .02), (SW, SW - END), (END + 1, 1.0)])
    def black_to(m, mask, rim=None, dark=(.012, .010, .009)):
        """Burnt where mask = 1, glowing where rim = 1."""
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; i = b.inputs["Base Color"]; src = i.links[0].from_socket if i.links else tuple(i.default_value); nt.links.new(mixc(nt, mask, src, dark), i)
        if rim is not None: b.inputs["Emission Color"].default_value = (1, .22, .01, 1); nt.links.new(M(nt, "MULTIPLY", rim, 2.2), b.inputs["Emission Strength"])
        return m
    def front(m, axis, pts, edge=3.0, width=.6, scale=.5, sign=1, rim=.5):
        """Burnt beyond a ragged line that travels: sign * position > value."""
        nt = m.node_tree; P = pos(nt); q = M(nt, "SUBTRACT", M(nt, "ADD", M(nt, "MULTIPLY", xyz(nt, P)[axis], sign), M(nt, "MULTIPLY", M(nt, "SUBTRACT", nz(nt, P, scale, 5), .5), edge * 2)), val(nt, pts)); mask = rng(nt, q, 0, width); r = M(nt, "MULTIPLY", rng(nt, q, -width * .6, 0), rng(nt, q, 0, width * 1.5, 1, 0)); return black_to(m, mask, M(nt, "MULTIPLY", r, rim))

    def grain(name, lo, hi):
        """Sawn boards that stand upright: long streaks along z."""
        m = k.mat(name, "#8A5A34", .8); nt = m.node_tree; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (26, 26, 1.3); nt.links.new(pos(nt), mp.inputs[0]); g = nz(nt, mp.outputs[0], 1.6, 6); b = nt.nodes["Principled BSDF"]; nt.links.new(mixc(nt, rng(nt, g, .32, .68), lo, hi), b.inputs["Base Color"]); bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .5, .01; nt.links.new(g, bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); return m
    # ================================================================ materials
    siding = x.island(k.mat("siding", "#EDE4CF", .6, 0, 0, 0, 0, .06, 60), .93, 1.05); trim, dark, black = k.mat("trim", "#F7F5EF", .4), k.mat("darkm", "#2A2D31", .5), k.mat("blackm", "#17181A", .7); shut = k.mat("shutter", "#2F6468", .5); doorm = k.mat("door", "#B23A26", .35, 0, 0, .5); brass = k.mat("brass", "#D9A441", .25, 1)
    wood = k.tex("wood_planks", 1.4, tint=(1.5, 1.15, .78)); ply = k.tex("wood_planks", 2.6, tint=(1.7, 1.35, .95)); steelg, chrome = k.mat("galv", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .1, 1); red, white, blue, yel = k.mat("red", "#C3261C", .3, 0, 0, .6), k.mat("whitep", "#F4F3EE", .4), k.mat("bluep", "#234E9C", .35, 0, 0, .5), k.mat("yelp", "#F4BC12", .3, 0, 0, .5)
    conc = k.tex("brushed_concrete", 2.4, tint=(1.7, 1.66, 1.56), bump=.8, spec=.2, sat=.5); asph = x.patchy(x.twoscale(k.tex("asphalt_02", 3.0, tint=(.78, .78, .8), bump=.8, spec=.2).copy(), .37), .15, .8, 1.15); dirtm = k.tex("brown_mud_dry", 1.2, tint=(.80, .60, .42), bump=1.5, spec=.08, sat=.8); clodm = k.tex("brown_mud_dry", .6, tint=(.5, .36, .25), bump=1.2, spec=.08, sat=.8)
    glass = k.mat("glass", "#2C434F", .05, .1, 0, .9); winm = k.mat("win", "#2C434F", .05, .1, 0, .9); wb = winm.node_tree.nodes["Principled BSDF"].inputs; wb["Emission Color"].default_value = (1, .28, .025, 1); keys(wb["Emission Strength"], "default_value", [(0, 0), (BURNS - .1, 0), (BURNS + .5, 1.1), (49.6, .8), (50.0, 1.25), (50.6, .9), (50.95, 0)])
    lawnm = x.patchy(x.twoscale(k.tex("leafy_grass", 2.4, tint=(.80, .86, .36), bump=.8, spec=.1, sat=.85).copy(), .31), .12, .72, 1.18); hillm = x.patchy(x.twoscale(k.tex("leafy_grass", 3.2, tint=(.88, .84, .33), bump=1.0, spec=.08, sat=.8).copy(), .29), .09, .58, 1.3)
    # the line of the fire on the hill: burnt above it. It rewinds uphill at "Next time", rolls down again at "flames", is gone for Lahaina, comes back at the end
    LINE = [(0, 17.5), (7.9, 16.4), (8.9, 70), (10.4, 62), (12.3, 40), (FLAM + .7, 20.0), (59.9, 19.0), (61.2, 14.2), (64.0, 13.6), (64.9, 92), (BACK, 92), (BACK + .25, 74), (77.0, 18.2), (END, 17.5)]; line = tr(*LINE, ease=False)
    front(hillm, 1, LINE, 3.0, 1.0, .35, 1, .16)

    # ================================================================ flames: flat cards that always turn to the camera; the fire itself is drawn by the shader
    def flamemat(name, speed=1.5, hot=1.0, rough=1.0):
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"]); m.cycles.emission_sampling = "NONE"; tc, oi = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeObjectInfo"); X, _, Z = xyz(nt, tc.outputs["Object"]); T = clock(nt); rd = oi.outputs["Random"]
        cv = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(M(nt, "MULTIPLY_ADD", rd, 91.0, M(nt, "MULTIPLY", X, 2.0)), cv.inputs[0]); nt.links.new(M(nt, "MULTIPLY_ADD", T, -speed, M(nt, "MULTIPLY", Z, 1.5)), cv.inputs[1]); nt.links.new(M(nt, "MULTIPLY_ADD", rd, 37.0, M(nt, "MULTIPLY", T, .35)), cv.inputs[2]); P = cv.outputs[0]
        n0, n1 = nz(nt, P, 1.1, 1), nz(nt, P, 2.3 * rough, 4); u = M(nt, "ABSOLUTE", M(nt, "ADD", X, M(nt, "MULTIPLY", M(nt, "MULTIPLY", M(nt, "SUBTRACT", n0, .5), 1.5), Z))); half = M(nt, "MULTIPLY_ADD", M(nt, "POWER", M(nt, "SUBTRACT", 1.0, Z, clamp=True), .75), .40, .03)
        d = M(nt, "SUBTRACT", 1.0, M(nt, "DIVIDE", u, half)); f = M(nt, "ADD", M(nt, "MULTIPLY", d, .75), M(nt, "MULTIPLY", M(nt, "SUBTRACT", n1, .52), M(nt, "MULTIPLY_ADD", Z, 2.6, .9))); f = M(nt, "SUBTRACT", f, M(nt, "MULTIPLY", Z, .22)); al = M(nt, "MULTIPLY", M(nt, "MULTIPLY", rng(nt, f, .0, .20), rng(nt, Z, 0, .15)), rng(nt, Z, 1.0, .9)); al = M(nt, "MULTIPLY", al, rng(nt, M(nt, "ABSOLUTE", X), .5, .44))
        heat = M(nt, "MULTIPLY", f, M(nt, "MULTIPLY_ADD", Z, -.75, 1.25)); ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(heat, ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position, e[1].position = .02, .92; e[0].color, e[1].color = (.55, .035, .002, 1), (1, .76, .20, 1)
        for p_, c_ in ((.22, (.95, .13, .004, 1)), (.50, (1, .42, .02, 1))): q = e.new(p_); q.color = c_
        em, tp, mx = (nt.nodes.new("ShaderNode" + s) for s in ("Emission", "BsdfTransparent", "MixShader")); nt.links.new(ramp.outputs[0], em.inputs[0]); nt.links.new(M(nt, "MULTIPLY_ADD", heat, 1.5 * hot, .95 * hot), em.inputs[1]); nt.links.new(al, mx.inputs[0]); nt.links.new(tp.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0]); return m
    flm, flsm = flamemat("flame", 1.5), flamemat("flamesmall", 1.9, 1.05)
    card = bpy.data.meshes.new("card"); card.from_pydata([(-.5, 0, 0), (.5, 0, 0), (.5, 0, 1), (-.5, 0, 1)], [], [(0, 1, 2, 3)]); card.materials.append(flm); cards = card.copy(); cards.materials[0] = flsm
    def flame(p, wd, h, spans=None, small=True, parent=None, grow=.35):
        o = bpy.data.objects.new("flame", cards if small else card); gm.link(o); o.location = p; o.scale = (wd, 1, h); o.parent = parent; o.visible_shadow = False; c = o.constraints.new("LOCKED_TRACK"); c.target, c.track_axis, c.lock_axis = k.cam, "TRACK_NEGATIVE_Y", "LOCK_Z"
        if spans:
            vis([o], spans)
            for a, b in spans:
                if a > 0: keys(o, "scale", [(a, (wd * .3, 1, h * .05)), (a + grow, (wd, 1, h))], "SINE")
                if b < END: keys(o, "scale", [(b - .35, (wd, 1, h)), (b, (wd * .4, 1, h * .04))], "SINE")
        return o
    def glow(loc, pts, size=.6, col=(1, .42, .12), seed=0):
        """Flickering firelight. pts: (time, watts)."""
        d = bpy.data.lights.new("glow", "POINT"); d.color, d.shadow_soft_size = col, size; o = bpy.data.objects.new("glow", d); gm.link(o); o.location = loc; p = tr(*pts); a, b = pts[0][0], pts[-1][0]
        bake(d, "energy", lambda t: p(t) * (1 + .16 * math.sin(C(t) * 17 + seed) + .12 * math.sin(C(t) * 29 + seed * 2) + .10 * math.sin(C(t) * 7.3 + seed * 3)), t0=a, t1=b); return o

    # ================================================================ ground, hill, street
    def hz(a, b): return sm(13, 64, b) * (17 + 7 * N(a * .018, b * .018, 1)) + sm(13, 26, b) * (1.0 * N(a * .08, b * .08, 2) + .35 * N(a * .3, b * .3, 5)) + max(0, b - 64) * .10 + 3.2 * sm(40, 95, abs(a)) * sm(10, 40, b)
    gx = [-95, -70, -50, -38, -28, -20, -13, -8, 8, 13, 20, 28, 38, 50, 70, 95]; x.grid("lawn", gx, [-90, -60, -40, -30, -22, -14, -8, -1.5, 9.5, 12.5], lambda a, b: 0, lawnm, lambda a, b: abs(a) < 8 and -1.5 < b < 9.5)
    st = 2.2 if LITE else 1.1; x.grid("hill", [-95 + i * st for i in range(int(190 / st) + 1)], [12.5 + i * st for i in range(int(118 / st) + 1)], lambda a, b: hz(a, b) if b > 12.6 else 0, hillm)
    for (a, b), z, mt in (((-95, 95), .012, asph),): k.add("street", [(a, -21.5, z), (b, -21.5, z), (b, -15, z), (a, -15, z)], [(0, 1, 2, 3)], mt)
    boxes("lines", [((0, -18.25 + s * .13, .016), (190, .11, .006)) for s in (-1, 1)], k.mat("lineyel", "#E8B21A", .6)); boxes("curb", [((0, -14.9, .05), (190, .18, .16)), ((0, -21.6, .05), (190, .18, .16)), ((0, -13.2, .02), (190, 1.4, .09))] + [((-95 + i * 1.5, -13.2, .066), (.03, 1.4, .004)) for i in range(0)], conc, .02)
    boxes("drive", [((-11.0, -6.2 - i * 3.0 + 6.0, .02), (4.4, 2.94, .08)) for i in range(5)], conc, .015); boxes("walk", [((-1.25, -2.1 - i * 1.5, .02), (1.4, 1.42, .09)) for i in range(7)] + [((-1.25, -.7, .02), (1.5, 1.5, .1))], conc, .015)
    # ring of 5 feet round the house: a pit that holds mulch, then stones
    k.add("pit", [(-8, -1.5, -.22), (8, -1.5, -.22), (8, 9.5, -.22), (-8, 9.5, -.22), (-8, -1.5, 0), (8, -1.5, 0), (8, 9.5, 0), (-8, 9.5, 0)], [(0, 1, 2, 3), (4, 5, 1, 0)[::-1], (5, 6, 2, 1)[::-1], (6, 7, 3, 2)[::-1], (7, 4, 0, 3)[::-1]], dirtm)
    segs = [(-8 + i, -7 + i, -1.5, 0) for i in range(6)] + [(-.5 + i * 1.0625, .5625 + i * 1.0625, -1.5, 0) for i in range(8)] + [(6.5, 8, i * 1.1875, (i + 1) * 1.1875) for i in range(8)] + [(-8, -6.5, i * 2.375, (i + 1) * 2.375) for i in range(4)] + [(-6.5, 6.5, 8, 9.5)]
    chipm = [x.island(k.mat(f"chip{i}", c, .9, 0, 0, 0, 0, .4, 40), .7, 1.3) for i, c in enumerate(("#6E3F26", "#583220", "#7F5234", "#4A2B1C"))]; chips = bpy.data.collections.new("chips"); k.lib.children.link(chips)
    for i in range(8): r = random.Random(i); o = k.box((r.uniform(.07, .15), r.uniform(.025, .05), r.uniform(.012, .022)), (0, 0, 0), chipm[i % 4], .004); o.rotation_euler = [r.uniform(-.3, .3) for _ in range(3)]; gm.unlink(o); chips.objects.link(o)
    rivm = [k.mat(f"river{i}", c, .5, 0, 0, .25, 0, .1, 9) for i, c in enumerate(("#8F8D88", "#B9B3A6", "#6F7478", "#A79A88", "#D0CBC0"))]; river = x.stones("river", .075, rivm, 9)
    under, stonebase = k.mat("mulchbase", "#4A2C1D", .95), k.mat("stonebase", "#55524C", .95); mulch, rock_ = [], []; flash(under, MULCH, MULCH + .28); [flash(m, MULCH, MULCH + .28) for m in chipm]
    def patch(name, s, z, mat, coll, dens, scale, seed, tilt):
        a, b, c, d = s; n_ = 4; v = [(a + (b - a) * i / n_, c + (d - c) * j / n_, z + .03 * N(i * .9 + a * 3, j * .9 + c * 3, seed)) for j in range(n_ + 1) for i in range(n_ + 1)]; o = k.add(name, v, [(j * (n_ + 1) + i, j * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i + 1, (j + 1) * (n_ + 1) + i) for j in range(n_) for i in range(n_)], mat, True); k.scatter(o, coll, dens, scale, seed, tilt=tilt); return o
    flatm = [m for m in rivm]; digt = lambda s: DIG - .1 + 1.15 * (abs((s[0] + s[1]) / 2 - 4.5) / 13 if s[2] < 0 else .8); layt = lambda s: LAY - .02 + (.75 * (8 - (s[0] + s[1]) / 2) / 16 if s[2] < -.1 else .8 + .5 * s[3] / 9.5)
    for i, s in enumerate(segs):
        near = s[2] < 0 or s[0] > 6; o = patch("mulch", s, .0, under, chips, (230 if LITE else 620) if near else 120, (.8, 1.35), i, .5); mulch.append(o); t = digt(s); b = BACK + .05 + .45 * R.random(); vis([o], [(0, t + .25), (b, 1e9)]); keys(o, "location", [(0, (0, 0, 0)), (t, (0, 0, 0)), (t + .25, (0, 0, -.3)), (b, (0, 0, -.3)), (b + .2, (0, 0, 0))])
        o = patch("rocks", s, -.07, stonebase, river, (90 if LITE else 190) if near else 70, (.75, 1.45), i + 50, 3.0); rock_.append(o); t = layt(s); b = BACK + .02 + .35 * R.random(); vis([o], [(t, b + .22)]); keys(o, "location", [(t, (0, 0, -.25)), (t + .22, (0, 0, .015)), (t + .3, (0, 0, 0)), (b, (0, 0, 0)), (b + .22, (0, 0, -.35))])
    for m in rivm + [stonebase]: flash(m, STONE, STONE + .3); flash(m, ZONE, A("zero", end=True) + .05); flash(m, A("stones"), A("stones", end=True))
    boxes("edging", [((-8 + .25 + i * .5, -1.56, .03), (.47, .13, .13)) for i in range(32) if not 11.9 < i < 15] + [((8.06, -1.4 + i * .5, .03), (.13, .47, .13)) for i in range(22)] + [((-8.06, -1.4 + i * .5, .03), (.13, .47, .13)) for i in range(22)], x.island(k.tex("brushed_concrete", 1.2, tint=(1.35, 1.2, 1.05), bump=1.2, spec=.15, sat=.6).copy(), .8, 1.15), .02)

    # ================================================================ the house
    def rows(x0, x1, y0, top, face, holes=(), step=.19):
        """Lap siding as boxes: rows along x (front) or y (gable)."""
        out = []; z = .28
        while z < top(0)[2] - .02:
            a, b, _ = top(z + step * .5)
            if b - a > .1:
                spans_ = [(a, b)]
                for h0, h1, z0, z1 in holes:
                    if z0 < z + step * .5 < z1: spans_ = [q for p_, r_ in spans_ for q in ((p_, min(r_, h0)), (max(p_, h1), r_)) if q[1] - q[0] > .05]
                for p_, r_ in spans_: out.append((((p_ + r_) / 2, y0, z + step / 2), (r_ - p_, .045, step * 1.04)) if face == "x" else ((y0, (p_ + r_) / 2, z + step / 2), (.045, r_ - p_, step * 1.04)))
            z += step
        return out
    WIN = [(-4.5, 1.9), (1.7, 1.6), (4.5, 1.7)]; DX = -1.25; flat_ = lambda z: (-HW, HW, WT); gab = lambda z: ((0 if z < WT else (z - WT) / SL), (HD if z < WT else HD - (z - WT) / SL), RZ - .1)
    wallf = siding.copy(); nt = wallf.node_tree; P = pos(nt); X_, _, Z_ = xyz(nt, P); d_ = M(nt, "SQRT", M(nt, "ADD", M(nt, "POWER", M(nt, "MULTIPLY", M(nt, "SUBTRACT", X_, 3.1), .85), 2.0), M(nt, "POWER", M(nt, "MULTIPLY", M(nt, "SUBTRACT", Z_, .2), .52), 2.0))); d_ = M(nt, "ADD", d_, M(nt, "MULTIPLY", M(nt, "SUBTRACT", nz(nt, P, 2.2, 5), .5), .9)); rad = val(nt, [(0, -1), (CAMP - .3, -1), (CAMP + 1.9, 1.25), (A("trick") + .2, 1.25), (A("trick") + .7, -1), (END, -1)]); q_ = M(nt, "SUBTRACT", rad, d_); black_to(wallf, rng(nt, q_, 0, .45), M(nt, "MULTIPLY", M(nt, "MULTIPLY", rng(nt, q_, -.03, .02), rng(nt, q_, .02, .12, 1, 0)), .6))
    boxes("sidef", rows(0, 0, 0, flat_, "x"), wallf, .006); boxes("sideb", rows(0, 0, HD, flat_, "x"), siding); boxes("gabr", rows(0, 0, HW, gab, "y", [(3.45, 4.55, 3.4, 4.2)]), siding, .006); boxes("gabl", rows(0, 0, -HW, gab, "y"), siding)
    k.add("inwall", [(s * (HW - .06), b, c) for s in (-1, 1) for b, c in ((0, .2), (HD, .2), (HD, WT), (HD / 2, RZ - .12), (0, WT))], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)], ply)
    boxes("found", [((0, HD / 2, .0), (2 * HW + .06, HD + .06, .56))], conc, .01); boxes("corner", [((s * HW, b, 1.5), (.16, .16, 2.5)) for s in (-1, 1) for b in (0, HD)], trim, .01)
    def window(cx, wd, h_=1.35, cz=1.65): return [((cx, -.04, cz), (wd, .05, h_), 0)] + [((cx + s * wd / 2, -.07, cz), (.1, .12, h_ + .12), 1) for s in (-1, 1)] + [((cx, -.07, cz + s * h_ / 2), (wd + .24, .14, .11), 1) for s in (-1, 1)] + [((cx, -.08, cz), (.05, .05, h_), 1), ((cx, -.08, cz), (wd, .044, .05), 1)] + [((cx + s * (wd / 2 + .27), -.06, cz - .03), (.38, .05, h_ - .02), 2) for s in (-1, 1)] + [((cx + s * (wd / 2 + .27), -.09, cz - .6 + j * .1), (.32, .03, .05), 2) for s in (-1, 1) for j in range(13)]
    boxes("windows", [b for c, wd in WIN for b in window(c, wd)] + [((HW + .04, 2.0, 1.65), (.05, 1.3, 1.2), 0), ((HW + .072, 2.0, 2.27), (.13, 1.51, .1), 1), ((HW + .072, 2.0, 1.03), (.13, 1.51, .1), 1), ((HW + .07, 1.33, 1.65), (.12, .1, 1.3), 1), ((HW + .07, 2.67, 1.65), (.12, .1, 1.3), 1)], [winm, trim, shut], .008)
    boxes("doorset", [((DX, -.05, 1.33), (1.0, .07, 2.1), 0), ((DX - .58, -.07, 1.36), (.14, .12, 2.25), 1), ((DX + .58, -.07, 1.36), (.14, .12, 2.25), 1), ((DX, -.07, 2.46), (1.32, .13, .14), 1), ((DX, -.10, 1.95), (.6, .02, .5), 2), ((DX - .2, -.10, .85), (.3, .02, .7), 0), ((DX + .2, -.10, .85), (.3, .02, .7), 0), ((DX, -.5, .12), (1.7, 1.0, .24), 3), ((DX + 1.0, -.1, 2.0), (.14, .16, .3), 4)], [doorm, trim, winm, conc, black], .012); k.ball(.045, (DX + .38, -.15, 1.28), brass)
    boxes("fascia", [((0, -OV + .0, roofz(-OV) - .10), (2 * GX, .05, .2)), ((0, HD + OV, roofz(-OV) - .10), (2 * GX, .05, .2)), ((0, -.3, roofz(-OV) - .17), (2 * GX - .1, .62, .03))], trim, .006); beams("rake", [((s * GX, a, roofz(-OV) - .07 if a != 4 else RZ - .07), (s * GX, 4, RZ - .07), .06, .22) for s in (-1, 1) for a in (-OV, HD + OV)], trim); beams("frieze", [((s * (HW + .045), a, WT - .02 - .0), (s * (HW + .045), 4, RZ - .24), .05, .34) for s in (-1, 1) for a in (0, HD)], trim); boxes("apex", [((s * GX, 4, RZ - .10), (.075, .34, .34)) for s in (-1, 1)] + [((s * (HW + .05), 4, RZ - .34), (.07, .62, .40)) for s in (-1, 1)], trim)
    # attic: floor, pink insulation, boxes, rafters
    boxes("attic", [((0, 4, WT - .05), (2 * HW - .1, HD - .1, .08), 0)] + [((-6 + i * .6, 4, WT + .04), (.05, HD - .3, .12), 0) for i in range(21)] + [((-5.7 + i * .6, 4, WT + .05), (.5, HD - .5, .10), 1) for i in range(20)], [ply, k.mat("insul", "#E79AA6", .95, 0, 0, 0, 0, .6, 18)]); attic = [k.model("cardboard_box_01", (a, b, WT + .1), r, s) for a, b, r, s in ((-3.6, 3.4, 10, 1.6), (-2.7, 4.2, 40, 1.5), (-.4, 3.2, -15, 1.7), (.5, 4.0, 20, 1.5), (2.4, 3.1, 5, 1.6), (3.3, 3.9, -30, 1.7), (-3.3, 3.8, 70, 1.3))]
    sf = math.hypot(1, SL)
    def slab(name, y0, y1, dz, th, mat, x0=-GX, x1=GX): return k.add(name, [(a, b, roofz(b) + dz + e) for a in (x0, x1) for b in (y0, y1) for e in (0, -th)], [(0, 4, 6, 2), (1, 3, 7, 5), (0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3)], mat)
    HOOD = x.empty("hood", (0, 4, RZ)); h_ = tr((0, 0), (BURNS - .45, 0), (BURNS + .05, -56), (BURNS + .3, -50), (A("cover", 2) - .25, -50), (A("cover", 2) + .05, 2), (A("cover", 2) + .14, 0)); bake(HOOD, "rotation_euler", lambda t: (RAD(h_(t)), 0, 0), t0=BURNS - .5, t1=A("cover", 2) + .2); HOOD.matrix_parent_inverse.identity()
    def hood(o): o.parent = HOOD; o.matrix_parent_inverse = Matrix.Translation((0, -4, -RZ)); return o
    hood(slab("deckf", -OV, 4, 0, .07, ply)); slab("deckb", 4, HD + OV, 0, .07, ply); hood(beams("raftf", [((-6.4 + i * .8, -OV + .1, roofz(-OV + .1) - .15), (-6.4 + i * .8, 3.95, roofz(3.95) - .15), .05, .15) for i in range(17)], wood)); beams("raftb", [((-6.4 + i * .8, HD + OV - .1, roofz(HD + OV - .1) - .15), (-6.4 + i * .8, 4.05, roofz(4.05) - .15), .05, .15) for i in range(17)], wood)
    # wood shingles: every one is its own object on the front slope
    shm = x.island(k.tex("wood_planks", .9, tint=(1.05, .74, .50), bump=1.3, spec=.1, sat=.85).copy(), .7, 1.25); nt = shm.node_tree; oi = nt.nodes.new("ShaderNodeObjectInfo"); b_ = nt.nodes["Principled BSDF"].inputs["Base Color"]; hsv = nt.nodes.new("ShaderNodeHueSaturation"); nt.links.new(b_.links[0].from_socket, hsv.inputs["Color"]); nt.links.new(rng(nt, oi.outputs["Random"], 0, 1, .55, 1.35), hsv.inputs["Value"]); nt.links.new(hsv.outputs[0], b_)
    front(shm, 1, [(0, 9), (ROOFFIRE, 5.4), (OUT + .2, .9), (8.3, .2), (8.9, 9), (END, 9)], .9, .4, 1.2); NX, NY = 30, 12; dx, dy = 2 * GX / NX, (4 + OV) / NY; sh = k.box((dx * .96, dy * 1.45 * sf, .035), (0, 0, 0), shm, .005); gm.unlink(sh); sme = sh.data; ang = math.atan(SL)
    for j in range(NY):
        for i in range(NX + j % 2):
            a = -GX + (i + .5 - .5 * (j % 2)) * dx; a = max(-GX + dx * .3, min(GX - dx * .3, a)); b = -OV + (j + .55) * dy; o = bpy.data.objects.new("shingle", sme); gm.link(o); p = (a + R.uniform(-.01, .01), b, roofz(b) + .035 + R.uniform(0, .01)); o.location = p; o.rotation_euler = (ang - .05, 0, R.uniform(-.025, .025)); m_ = o.modifiers.new("b", "BEVEL"); m_.width, m_.segments = .006, 1
            r0 = tuple(o.rotation_euler); t = RIP - .02 + 1.05 * (a + GX) / (2 * GX) + R.uniform(0, .18); b2 = BACK + .12 + .55 * (GX - a) / (2 * GX) + R.uniform(0, .1); fly = R.random() < (.42 if not LITE else .3); hood(o)
            if fly: x.throw(o, t, p, (R.uniform(-2.5, 1), R.uniform(-5.5, -1.5), R.uniform(3, 7)), .05, (R.uniform(-9, 9), R.uniform(-9, 9), 4), 1.6)
            vis([o], [(0, t + (2.2 if fly else 0)), (b2 - .2, 1e9)]); keys(o, "location", ([(t + 2.3, tuple(o.location))] if 0 else [] if fly else [(0, p), (t + .1, p)]) + [(b2 - .22, (p[0], p[1] - .6, p[2] + 2.2)), (b2 - .2, (p[0], p[1] - .6, p[2] + 2.2)), (b2, p)]); k.key(o, "rotation_euler", b2 - .2, r0, "LINEAR") if fly else None
    shb = []; [shb.append(((-GX + (i + .5) * dx, b, roofz(b) + .04), (dx * .96, dy * 1.3, .03))) for j in range(NY) for i in range(NX) for b in (4 + (j + .5) * dy,)]; bm = bmesh.new()
    for c, s in shb: bmesh.ops.create_cube(bm, size=1, matrix=Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, "X") @ Matrix.Diagonal((*s, 1)))
    me = bpy.data.meshes.new("shb"); bm.to_mesh(me); bm.free(); me.materials.append(shm); SB = bpy.data.objects.new("shb", me); gm.link(SB); vis([SB], [(0, RIP + .8), (BACK + .5, 1e9)])
    # steel roof: panels with standing seams, one after another; turns red for Lahaina
    stm = k.mat("steelroof", "#A9B3BA", .32, .55, 0, .35, 0, .02, 3); sb_ = stm.node_tree.nodes["Principled BSDF"].inputs; grey, redc = (.38, .43, .47, 1), (.50, .030, .018, 1); keys(sb_["Base Color"], "default_value", [(0, grey), (LAH - .35, grey), (LAH + .25, redc), (END, redc)], "SINE"); keys(sb_["Metallic"], "default_value", [(0, .55), (LAH - .35, .55), (LAH + .25, .15), (END, .15)]); NP = 9; pw = 2 * GX / NP; flash(stm, STEEL, STEEL + .3); flash(stm, A("steel", 2), A("steel", 2, end=True)); SP = []
    for i in range(NP):
        a = -GX + (i + .5) * pw; o = [slab("pan", -OV - .05, 4.02, .05, .03, stm, a - pw / 2, a + pw / 2), beams("seams", [((a + (q - 1) * pw / 3 - pw / 6, -OV - .05, roofz(-OV - .05) + .075), (a + (q - 1) * pw / 3 - pw / 6, 4.0, roofz(4) + .075), .028, .06) for q in range(3)], stm, .004)]
        t = A("bolt") + .05 + (STEEL - A("bolt") + .1) * i / (NP - 1); b = BACK + .02 + .5 * (NP - 1 - i) / NP
        for q in o: hood(q); vis([q], [(t - .3, b + .35)]); keys(q, "location", [(t - .3, (0, -2.5, 6))], "QUAD"); keys(q, "location", [(t, (0, 0, 0)), (t + .06, (0, 0, .06)), (t + .13, (0, 0, 0)), (b, (0, 0, 0)), (b + .35, (1.5, 3, 7))], "LINEAR")
        SP.append(t); [k.dust(t, (a, 1.5, roofz(1.5) + .15), .9, "#D8D4CC", 5)]
    o = [slab("panb", 3.98, HD + OV + .05, .05, .03, stm), boxes("ridge", [((0, 4, RZ + .09), (2 * GX, .34, .05))], stm, .01)]; vis(o, [(STEEL, BACK + .45)])
    boltm = k.mat("boltm", "#5D666C", .3, .9); BL = [k.cyl(.035, .03, (-GX + (i + .5) * pw + s * .5, b, roofz(b) + .07), boltm, .006, 8) for i in range(NP) for s in (-1, 0, 1) for b in (-.3, 1.6)]
    for i, o in enumerate(BL): hood(o); o.rotation_euler[0] = ang; vis([o], [(SP[i // 6] + .12, BACK + .1)])

    # ================================================================ gutter, leaves, covers
    yg, zg = -OV - .13, roofz(-OV) - .17; gp = [(.11, .15), (.11, .0), (.07, -.045), (-.07, -.045), (-.13, .03), (-.13, .15), (-.115, .15), (-.115, .035), (-.065, -.03), (.06, -.03), (.095, .01), (.095, .15)]
    ng = len(gp); gtm = k.mat("gutterm", "#F2EFE6", .35, .1, 0, .3); k.add("gutter", [(a, yg + p, zg + q) for a in (-GX, GX) for p, q in gp], [(i, (i + 1) % ng, ng + (i + 1) % ng, ng + i) for i in range(ng)] + [(0, ng, 2 * ng - 1, ng - 1)], gtm); boxes("gcaps", [((s * GX, yg - .01, zg + .05), (.02, .25, .21)) for s in (-1, 1)] + [((-GX + .5 + i * 1.1, yg, zg + .14), (.03, .24, .015)) for i in range(13)], gtm); flash(gtm, GUT, GUT + .32)
    for s in (-1, 1): k.tube([(s * (GX - .25), yg, zg - .03), (s * (GX - .25), yg, zg - .25), (s * (HW - .2), -.1, zg - .55), (s * (HW - .2), -.1, .3), (s * (HW - .2), -.45, .12)], .05, gtm)
    leafm = [x.island(k.mat(f"dry{i}", c, .7, 0, 0, 0, 0, .2, 30), .8, 1.3) for i, c in enumerate(("#A8672B", "#C58A3A", "#7E4A22", "#B9772C"))]; lme = []
    for i in range(8):
        r = random.Random(i); L_, W_ = r.uniform(.05, .075), r.uniform(.02, .032); cu = r.uniform(.01, .03); v = [(-L_, 0, cu), (-L_ * .3, -W_, cu * .4), (-L_ * .3, W_, cu * .5), (0, 0, 0), (L_ * .4, -W_ * .8, cu * .5), (L_ * .4, W_ * .8, cu * .3), (L_ * 1.2, 0, cu * 1.2)]; me = bpy.data.meshes.new("leaf"); me.from_pydata(v, [], [(0, 1, 3), (0, 3, 2), (1, 4, 3), (2, 3, 5), (3, 4, 6), (3, 6, 5)]); me.materials.append(leafm[i % 4]); lme.append(me)
    def leaf(p, s=1.0): o = bpy.data.objects.new("leaf", lme[R.randrange(8)]); gm.link(o); o.location = p; o.rotation_euler = [R.uniform(-.9, .9), R.uniform(-.9, .9), R.uniform(0, 6.28)]; o.scale = (s,) * 3; return o
    for i in range(420 if LITE else 900):
        a = R.uniform(-GX + .1, GX - .1); a = a if i % 3 else R.uniform(-.5, 4.5); o = leaf((a, yg + R.uniform(-.09, .07), zg + R.uniform(.0, .15)), R.uniform(.8, 1.25)); t = SCOOP - .1 + 1.15 * abs(a + 2.6) / 9 + R.uniform(0, .1); p = tuple(o.location); vis([o], [(0, t), (BACK + .5, 1e9)])
    for i in range(130 if LITE else 240):
        t = SCOOP - .05 + 1.1 * i / (130 if LITE else 240); a = -2.6 + R.uniform(-1, 1) * (.5 + 7.5 * (t - SCOOP)); a = max(-6.6, min(6.6, a)); o = leaf((a, yg, zg + .15), R.uniform(1.0, 1.9)); x.throw(o, t, (a, yg, zg + .15), (R.uniform(-1.5, 2.2), R.uniform(-3.2, -.6), R.uniform(1.5, 4.5)), .03, (R.uniform(-8, 8), R.uniform(-8, 8), 5), 1.7, 6.0, .1); vis([o], [(t, A("trick"))])
    per_ = k.mat("perf", "#4A5258", .35, .7); nt = per_.node_tree; P = pos(nt); X_, Y_, _ = xyz(nt, P); ho = lambda q: M(nt, "SUBTRACT", M(nt, "FRACT", M(nt, "MULTIPLY", q, 34.0)), .5); r_ = M(nt, "SQRT", M(nt, "ADD", M(nt, "POWER", ho(X_), 2.0), M(nt, "POWER", ho(Y_), 2.0))); tp, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); nt.links.new(M(nt, "GREATER_THAN", r_, .29), mx.inputs[0]); nt.links.new(tp.outputs[0], mx.inputs[1]); nt.links.new(nt.nodes["Principled BSDF"].outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    covm = k.mat("coverrim", "#5D676D", .3, .8); flash(per_, COVER, COVER + .28); flash(covm, COVER, COVER + .28); NC = 9; cw = 2 * GX / NC; CV = []
    for i in range(NC):
        j = (i * 1) % NC; a = -GX + (j + .5) * cw; o = k.group([k.add("cov", [(-cw / 2, .13, .235), (cw / 2, .13, .235), (cw / 2, -.15, .165), (-cw / 2, -.15, .165)], [(3, 2, 1, 0)], per_), boxes("covr", [((0, -.15, .16), (cw - .02, .025, .03)), ((0, .12, .235), (cw - .02, .025, .02)), ((-cw / 2 + .012, -.01, .2), (.02, .26, .02)), ((cw / 2 - .012, -.01, .2), (.02, .26, .02))], covm)], (a, yg, zg), "cover"); t = A("snap") + (COVER + .05 - A("snap")) * i / (NC - 1); b = BACK + .05 + .03 * i; CV.append(t); vis([o], [(t - .25, b + .3)]); x.slide(o, t, (0, -1.4, 1.8), .25); keys(o, "location", [(b, (a, yg, zg)), (b + .3, (a, yg - 3, zg + 4))])

    # ================================================================ attic vent in the right gable
    VX, VY, VZ = HW, 4.0, 3.80; boxes("vent", [((VX - .05, VY, VZ), (.02, 1.06, .78), 1)] + [((VX + .05, VY + s * .58, VZ), (.13, .1, .96), 0) for s in (-1, 1)] + [((VX + .052, VY, VZ + s * .43), (.14, 1.27, .1), 0) for s in (-1, 1)], [trim, k.mat("ventdark", "#0B0A0A", .9)], .01); ventm = k.mat("slats", "#F2EFE6", .45); flash(ventm, VENT, VENT + .32)
    for i in range(6): o = k.box((.13, 1.08, .018), (VX + .03, VY, VZ - .33 + i * .132), ventm, .003); o.rotation_euler[1] = RAD(38)
    wire = k.mat("wirem", "#B9C2C7", .25, .9); W2 = [((0, -.56 + i * .04, -.42), (0, -.56 + i * .04, .42), .009) for i in range(29)] + [((0, -.56, -.42 + i * .04), (0, .56, -.42 + i * .04), .009) for i in range(22)]; MS = k.group([beams("wires", W2, wire), boxes("msf", [((0, s * .58, 0), (.05, .07, .93)) for s in (-1, 1)] + [((0, 0, s * .44), (.05, 1.2, .07)) for s in (-1, 1)] + [((.03, s * .58, q), (.02, .04, .04)) for s in (-1, 1) for q in (-.4, 0, .4)], wire, .008)], (VX + .15, VY, VZ), "mesh"); flash(wire, MESH, MESH + .32); vis([MS], [(MESH - .42, BACK + .3)]); x.slide(MS, MESH - .05, (4.0, -1.2, .8), .36); keys(MS, "location", [(BACK, (VX + .15, VY, VZ)), (BACK + .3, (VX + 4, VY, VZ + 2))])

    # ================================================================ fence and gate
    fm = grain("fencewood", (.30, .155, .065), (.52, .30, .145)); x.island(fm, .72, 1.22); FX = tr((0, 40), (FUSE - .05, 21.5), (STRAIGHT, 16.5), (A("house", 5) + .05, 7.0), (99, 7.0)); HOLD = A("swap") + .2
    front(fm, 0, [(0, 60), (FUSE - .1, 22.5), (STRAIGHT, 17.2), (A("house", 5), 8.7), (A("house", 5) + .4, 8.15), (64.3, 8.15), (64.7, 30), (END, 60)], .5, .25, 3.0); flash(fm, FENCE, FENCE + .35)
    def pickets(a0, a1): return [((a, 1.0 + .012 * math.sin(a * 40), .98 + .02 * N(a * 3)), (.138, .025, 1.8)) for a in [a0 + .075 + i * .15 for i in range(round((a1 - a0) / .15))]]
    SP_ = 8.15; fr_ = pickets(SP_, 23.0) + [((15.6, 1.06, z), (14.9, .05, .1)) for z in (.4, 1.6)] + [((a, 1.1, 1.0), (.11, .11, 2.0)) for a in [SP_ + .06 + i * 2.1 for i in range(8)]]; boxes("fence", fr_, fm, .006)
    last = k.group([boxes("fencelast", [((a - 7.35, b - 1, c), s) for (a, b, c), s in pickets(6.6, SP_)] + [((0, .06, z), (1.5, .05, .1)) for z in (.4, 1.6)] + [((-.72, .1, 1.0), (.09, .09, 2.0))], fm, .006)], (7.35, 1, 0), "lastpiece"); tq = A("last") - .05; vis([last], [(0, tq + 1.5), (BACK + .1, 1e9)]); keys(last, "location", [(0, (7.35, 1, 0)), (tq, (7.35, 1, 0)), (tq + .18, (7.4, .6, .9)), (tq + .5, (8.6, -2.2, 3.4)), (tq + .95, (11, -7, 2.2)), (tq + 1.3, (13, -12, .2)), (BACK + .1, (7.35, 1, 5)), (BACK + .45, (7.35, 1, 0))]); keys(last, "rotation_euler", [(0, (0, 0, 0)), (tq + .05, (0, 0, 0)), (tq + 1.3, (5, 2, 3)), (BACK + .09, (5, 2, 3)), (BACK + .1, (0, 0, 0))])
    gatem = k.mat("gatem", "#8E9AA1", .28, .85, 0, .2); flash(gatem, GATE, GATE + .35); gt = [beams("gbars", [((-.66 + i * .11, 0, .18), (-.66 + i * .11, 0, 1.72), .028) for i in range(13)], gatem)] + [boxes("gframe", [((0, 0, z), (1.46, .06, .07)) for z in (.16, .95, 1.74)] + [((s * .71, 0, .95), (.07, .06, 1.65)) for s in (-1, 1)] + [((.56, -.06, 1.0), (.22, .05, .1))], gatem, .008)] + [k.cyl(.05, 2.05, (s * .80, 0, 1.0), gatem, .01, 20) for s in (-1, 1)] + [k.ball(.065, (s * .80, 0, 2.05), gatem) for s in (-1, 1)]
    GT = k.group(gt, (7.38, 1, 0), "gate"); tg = A("metal", 3) - .0; vis([GT], [(tg - .35, BACK + .35)]); x.fall(GT, tg, 6, .35, .07); k.dust(tg, (7.4, .8, .05), 1.2, "#B79A78", 12); keys(GT, "location", [(BACK, (7.38, 1, 0)), (BACK + .35, (9, -1, 7))])

    # ================================================================ neighbors: whole, then ash
    TREES = [x.tree(s, 7.5, 3.2, 1500 if LITE else 5200) for s in (31, 32, 33)]; PINES = [x.pine(s, 9 + s % 3, 2.1, "#3D5A30") for s in (61, 62, 63)]; front(k.mats["pine#3D5A30"], 1, [(t, v + 2.5) for t, v in LINE], 2.0, 2.0, .5, 1, .04); drym = x.island(k.mat("drybush", "#8C7A3A", .7), .6, 1.3); front(drym, 1, LINE, 2.0, 1.0, .5, 1, .08); DRY = [x.tree(s, 1.2, .8, 260 if LITE else 800, drym) for s in (43, 44)]; BUSH = [x.tree(s, 1.3, .8, 260 if LITE else 900) for s in (41, 42)]
    cols = [("#B9C7CC", "#6C5A4C"), ("#D9B98E", "#5A5E63"), ("#A9B79A", "#70493A"), ("#D8D2C4", "#55483F")]; HC = []
    for i, (c, rc) in enumerate(cols):
        m_ = k.mat("nb" + c, c, .7); rm = x.island(k.tex("wood_planks", 1.0, tint=tuple(v_ * 1.6 for v_ in bpy.data.materials["nb" + c].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]) if 0 else (.75, .62, .55), bump=1, spec=.1, sat=.5).copy(), .8, 1.2); it = [((0, 3.6, 1.45), (11, 7.2, 2.9), 0), ((0, 3.6, .1), (11.1, 7.3, .3), 2)] + [b for c_, wd in ((-3.6, 1.8), (1.8, 1.8), (4.1, 1.4)) for b in window(c_, wd)[:5]]
        it = [(q[0], q[1], {0: 1, 1: 3, 2: 2}[q[2]] if j > 1 else q[2]) for j, q in enumerate(it)] + [((-1.0, -.05, 1.25), (1.0, .07, 2.1), 4)]; z1 = 2.95 + .5 * 4.1; rf = k.add("nroof", [(s * 5.9, b, z) for s in (-1, 1) for b, z in ((-.5, 2.9), (3.6, z1), (7.7, 2.9), (7.7, 2.72), (3.6, z1 - .18), (-.5, 2.72))], [(0, 1, 7, 6), (1, 2, 8, 7), (3, 4, 10, 9), (4, 5, 11, 10), (0, 6, 11, 5), (2, 3, 9, 8), (0, 5, 4, 1), (1, 4, 3, 2), (6, 7, 10, 11), (7, 8, 9, 10)], rm); gb_ = k.add("ngab", [(s * 5.5, b, z) for s in (-1, 1) for b, z in ((0, 2.85), (7.2, 2.85), (3.6, z1 - .25))], [(0, 1, 2)[::-1], (3, 4, 5)], m_)
        HC.append(x.coll(f"neighbor{i}", [boxes("nhouse", it, [m_, glass, conc, trim, doorm], .01), rf, gb_, k.box((.9, .9, 2.4), (3.2, 5.2, 4.6), k.tex("brushed_concrete", 1.2, tint=(1.2, .8, .65), sat=.7), .03)]))
    ashm = k.tex("brushed_concrete", 1.1, tint=(.62, .60, .58), bump=2.5, spec=.05, sat=.2); charm = k.mat("charw", "#1B1816", .95); ash = bpy.data.collections.new("x")
    AH = []
    for i in range(2):
        r = random.Random(80 + i); o = [k.box((11.1, 7.3, .3), (0, 3.6, .1), conc, .02), k.box((.9, .9, 4.6), (3.2, 5.2, 2.3), k.tex("brushed_concrete", 1.2, tint=(.75, .52, .44), sat=.6), .03)] + [k.mound((r.uniform(-4.5, 4.5), r.uniform(.8, 6.4), .2), r.uniform(.9, 2.1), r.uniform(.2, .7), q, ashm) for q in range(9)]; o.append(beams("charbeams", [((a, b, .25), (a + r.uniform(-1.6, 1.6), b + r.uniform(-1.6, 1.6), r.uniform(.3, 1.9)), .13) for a, b in [(r.uniform(-5, 5), r.uniform(.3, 6.8)) for _ in range(34)]], charm)); AH.append(x.coll(f"ash{i}", o))
    NBS = [(-25, 2, 0), (25.5, 3.4, 0), (-44, 1, 0), (48, 2, 0), (-29, -27, 180), (-12.5, -27, 180), (4, -27, 180), (20.5, -27, 180), (44, -27, 180), (-24, -50, 0), (-4, -50, 0), (16, -50, 0), (36, -50, 0)]; BL_ = []
    for i, (a, b, r_) in enumerate(NBS):
        o = inst(HC[i % 4], (a, b, 0), r_); q = inst(AH[i % 2], (a, b, 0), r_ + 180 * (i % 2 == 9)); tb = ROUND - .45 + .5 * ((i * 5) % 13) / 13; BL_.append(tb); e_ = A("burned") + .15 + .3 * ((i * 7) % 13) / 13; vis([o], [(0, e_), (BACK + .15, 1e9)]); vis([q], [(e_ - .05, BACK + .15)]); keys(o, "scale", [(e_ - .25, (1, 1, 1)), (e_, (1.02, 1.02, .25)), (BACK + .14, (1, 1, .3)), (BACK + .4, (1, 1, 1))])
        cb = Matrix.Rotation(RAD(r_), 4, "Z")
        for q_ in range(5 if LITE else 8): p = cb @ V((R.uniform(-4.5, 4.5), R.uniform(0, 7), 0)); flame((a + p.x, b + p.y, 1.0), R.uniform(5.5, 8), R.uniform(6.5, 11), [(tb + R.uniform(0, .25), THERE - .55 + R.uniform(-.2, .25))], False, None, .3)

    # ================================================================ trees, yard things
    sway = []
    for a, b, i, s in ((-16.5, 7.5, 0, 1.05), (17.5, 9.0, 1, 1.0), (-19, -6.5, 2, .9), (19.5, -7.0, 0, .95), (-37, 9, 1, 1.1), (39, 10, 2, 1.1), (-31, -11, 1, .8), (36, -11.5, 2, .85), (-3, -38, 0, 1), (-22, -37, 2, .9), (17, -38, 1, 1)): o = inst(TREES[i], (a, b, 0), a * 40, s); sway.append(o)
    for i in range(46 if LITE else 84):
        a, b = R.uniform(-88, 88), R.uniform(21, 108)
        if abs(a) < 15 and b < 34: continue
        o = inst(PINES[i % 3], (a, b, hz(a, b) - .2), R.uniform(0, 360), R.uniform(.7, 1.25)); sway.append(o) if b < 40 else None
    for i, o in enumerate(sway): r0 = o.rotation_euler[2]; bake(o, "rotation_euler", lambda t, i=i, r0=r0: (.016 * math.sin(w(19) * t + i), .013 * math.sin(w(23) * t + i * 2), r0))
    rk = [k.rock(.8, i, k.tex("brushed_concrete", 2, tint=(1.1, .95, .8), bump=2, sat=.6)) for i in range(3)]; rc_ = [x.coll(f"hrock{i}", [o]) for i, o in enumerate(rk)]; [inst(rc_[i % 3], (a, b, hz(a, b) - .1), R.uniform(0, 360), R.uniform(.4, 1.6)) for i, (a, b) in enumerate([(R.uniform(-60, 60), R.uniform(15, 60)) for _ in range(45)])]
    [inst(DRY[i % 2], (a, b, hz(a, b) - .1), a * 50, R.uniform(.7, 1.8)) for i, (a, b) in enumerate([(R.uniform(-60, 60), 15 + 50 * R.random() ** 1.5) for _ in range(90 if LITE else 200)])]
    # shrubs in the bed, pulled out at "dig"
    for i, (a, kind, s) in enumerate(((1.15, 0, .85), (2.15, 1, 1.0), (4.2, 0, .95), (5.3, 1, .9), (6.9, 0, .9), (-3.2, 1, .9), (-4.4, 0, 1.0), (-5.6, 1, .95), (-7.1, 0, .9), (7.3, 1, .9))):
        mk = lambda: (k.model("shrub_04", (a, -.72, 0), a * 77, 1.35 * s) if kind else inst(BUSH[i % 2], (a, -.72, 0), a * 50, s * .85)); o = mk(); t = DIG + .03 + 1.0 * abs(a - 4.5) / 13; x.throw(o, t, (a, -.72, 0), (R.uniform(-5.0, -3.0), R.uniform(-2.2, -.8), R.uniform(5, 7)), .1, (R.uniform(-6, 6), R.uniform(-5, 5), 3), 1.5); sc_ = tuple(o.scale); vis([o], [(0, LAY + .3)]); keys(o, "scale", [(0, sc_), (LAY - .05, sc_), (LAY + .3, tuple(q * .02 for q in sc_))]); o = mk(); b = BACK + .35 + .04 * i; vis([o], [(b - .2, 1e9)]); x.fall(o, b, 3, .2, .05)
    clod = x.stones("clod", .07, [clodm, chipm[0], chipm[2]], 6, True)
    for i in range(150 if LITE else 300): t = DIG - .1 + 1.3 * R.random(); a = 4.5 - 11 * (t - DIG + .1) / 1.3 * R.random() + R.uniform(-1, 2.5); a = max(-7.8, min(7.8, a)); e = inst(clod, (0, 0, 0), 0, R.uniform(.3, 1.4)); x.throw(e, t, (a, R.uniform(-1.3, -.3), .05), (R.uniform(-1.6, 1.6), R.uniform(-3.6, -.8), R.uniform(2.5, 6)), .03, (6, 5, 3), 1.3); vis([e], [(t, 41.9)])
    for i in range(120 if LITE else 260):
        t = LAY - .15 + 1.0 * i / (120 if LITE else 260); a = 8 - 16 * (t - LAY + .15) / 1.0 + R.uniform(-.7, .7); e = inst(river, (0, 0, 0), 0, R.uniform(.8, 1.5)); a = max(-7.8, min(7.8, a))
        if not -2.1 < a < -.4: x.throw(e, t, (a, -.75 + R.uniform(-.5, .5), R.uniform(2.2, 3.2)), (R.uniform(-.8, .8), R.uniform(-.5, .5), -2), .0, (6, 5, 3), .8, 9.8, .2); vis([e], [(t, t + 1.1)])
    kr = k.rule if hasattr(k, "rule") else x.rule; RU = x.rule(1.524, (3.35, -1.524, .10), "x", .15, .254, 90); vis([RU], [(FIVE - .3, A("zone") + .1)]); x.fall(RU, FIVE, 3, .28, .04); S5 = x.sign("5 FEET", 1.25, .46, (4.75, -2.0, 0), 8, .30, .35); vis([S5], [(A("feet") - .32, A("zone") + .1)]); x.fall(S5, A("feet") - .03, 4, .28, .05); flash(k.mats["rulea"], FIVE, A("feet", end=True))
    SZ = x.sign("ZONE 0", 2.1, .8, (2.3, -3.1, 0), 6, .52, .5, mat=k.mat("boardZ", "#F4F1E6", .6)); vis([SZ], [(ZONE - .32, 52.0)]); x.fall(SZ, ZONE, 5, .3, .06); flash(k.mats["boardZ"], A("zero"), A("zero", end=True))
    # scoreboard
    sbm = k.mat("score", "#16422F", .6); ink = k.mat("chalk", "#FFF7E0", .5, 0, 0, 0, .35); sc = [k.box((2.5, .12, 1.35), (0, 0, 1.45), sbm, .03), boxes("sframe", [((0, -.01, 1.45 + s * .7), (2.66, .18, .09)) for s in (-1, 1)] + [((s * 1.29, -.01, 1.45), (.09, .18, 1.48)) for s in (-1, 1)] + [((s * .95, .08, .7), (.12, .12, 1.5)) for s in (-1, 1)] + [((0, -.01, 1.45), (2.5, .15, .03))], white, .01), k.text("HOUSE", .37, (-.35, -.07, 1.78), ink), k.text("FIRE", .37, (-.35, -.07, 1.11), ink), k.text("1", .46, (.88, -.07, 1.11), ink)]; s0, s1 = k.text("0", .46, (.88, -.07, 1.78), ink), k.text("1", .46, (.88, -.07, 1.78), k.mat("win1", "#FFC91F", .5, 0, 0, 0, .9))
    SCB = k.group(sc + [s0, s1], (-4.6, -4.7, 0), "scoreboard"); SCB.rotation_euler[2] = RAD(9); vis([SCB], [(NEXT - .05, BACK + .35)]); vis([s0], [(NEXT - .05, THERE)]); vis([s1], [(THERE, BACK + .35)]); x.fall(SCB, NEXT + .25, 6, .3, .06); k.key(s1, "scale", THERE, (.2, .2, .2)); k.key(s1, "scale", THERE + .12, (1.5, 1.5, 1.5)); k.key(s1, "scale", THERE + .3, (1, 1, 1)); keys(SCB, "location", [(BACK, (-4.6, -4.7, 0)), (BACK + .35, (-6, -9, 7))])
    # mailbox, flag, gnome, poles
    k.group([k.box((.11, .11, 1.1), (0, 0, .55), wood, .01), k.box((.26, .5, .2), (0, 0, 1.2), blue, .04), k.cyl(.13, .5, (0, 0, 1.3), blue, .02, 24), k.box((.02, .05, .24), (.15, -.05, 1.4), red, .004)], (-3.0, -12.2, 0), "mailbox"); [setattr(q, "rotation_euler", (math.pi / 2, 0, 0)) for q in bpy.data.objects if q.type == "MESH" and q.parent and q.parent.name == "mailbox" and q.data.name.startswith("Cylinder")]
    fl = boxes("flag", [((.75, 0, -.05 - i * .07), (1.5, .012, .07), i % 2) for i in range(13)] + [((.31, -.001, -.26), (.62, .018, .49), 2)] + [((.07 + .1 * i + .05 * (j % 2), -.012, -.06 - .08 * j), (.035, .006, .035), 1) for i in range(6) for j in range(6) if .07 + .1 * i + .05 * (j % 2) < .6], [red, white, blue]); fg = k.group([fl, k.cyl(.02, 1.9, (.55, 0, .02), trim, .004, 10)], (.35, -.10, 1.55), "flagg"); fg.children[1].rotation_euler[1] = math.pi / 2; fg.children[1].location[0] = .93; bake(fg, "rotation_euler", lambda t: (.05 * math.sin(w(31) * t), RAD(-32), RAD(-60) + .07 * math.sin(w(40) * t)))
    GN = k.model("garden_gnome", (.6, -2.3, 0), 10, 1.9)
    pw_ = k.tex("wood_planks", 1.3, tint=(.9, .72, .55)); PX_ = (-34, -14, 12, 38); boxes("poles", [((a, -23.3, 4.4), (.28, .28, 9), 0) for a in PX_] + [((a, -23.3, 8.3), (.13, 2.4, .15), 0) for a in PX_], [pw_], .01); beams("wires2", [((a + (b - a) * i / 8, -23.3 + s, 8.5 - 4.8 * (i / 8) * (1 - i / 8)), (a + (b - a) * (i + 1) / 8, -23.3 + s, 8.5 - 4.8 * ((i + 1) / 8) * (1 - (i + 1) / 8)), .028) for a, b in zip(PX_, PX_[1:]) for s in (-1.05, 0, 1.05) for i in range(8)], black)
    # dry tufts on the lawn and the hill
    dens = 30 if LITE else 150; bc, hc_ = bpy.data.collections.new("yblades"), bpy.data.collections.new("hblades"); [k.lib.children.link(c) for c in (bc, hc_)]; gb1, gb2 = k.grass_mat("yardblade", "#5F7024", "#A3A244"), front(k.grass_mat("hillblade", "#9A7B35", "#D9B564"), 1, LINE, 3.0, 1.0, .35, 1, .3); [k._blades(bc, 10 + i, 46, .075, .09, gb1) for i in range(4)]; [k._blades(hc_, 20 + i, 40, .42, .22, gb2) for i in range(3)]
    def turf(name, x0, x1, y0, y1, keep, coll, d, z=lambda a, b: .003, s=.5, seed=1):
        v, f = [], []
        for i in range(int((x1 - x0) / s)):
            for j in range(int((y1 - y0) / s)):
                a, b = x0 + i * s, y0 + j * s
                if keep(a + s / 2, b + s / 2): n_ = len(v); v += [(a, b, z(a, b)), (a + s, b, z(a + s, b)), (a + s, b + s, z(a + s, b + s)), (a, b + s, z(a, b + s))]; f.append((n_, n_ + 1, n_ + 2, n_ + 3))
        o = k.add(name, v, f, lawnm if coll is bc else hillm); k.scatter(o, coll, d, (.6, 1.3), seed, keep=False); return o
    turf("lawnf", -8.5, 14, -12.3, -1.5, lambda a, b: not -2.1 < a < -.45, bc, dens); turf("lawnr", 8.1, 16, -1.5, 12, lambda a, b: True, bc, dens * .4, seed=2); turf("lawnl", -16, -13.3, -12, 8, lambda a, b: True, bc, dens * .25, seed=3); turf("hillt", -24, 26, 13, 40, lambda a, b: True, hc_, 2.5 if LITE else 9, hz, 1.0, 4)

    # ================================================================ fire on the hill, smoke behind it
    HT = tr((0, 1.9), (NEXT - .5, 1.7), (NEXT + .2, .35), (10.4, .6), (FLAM + .3, 1.15), (13.6, .9), (14.6, .42), (CON - .1, .42), (CON + .9, 1.9), (64.0, 1.8), (64.7, 0), (BACK + .2, 0), (76.9, 1.9), (END, 1.9))
    marks = sorted({*[t for t, _ in LINE], 9.3, 9.8, 11, 11.6, 12.7, 13.1, 14.6, 60.1, 60.8, CON - .1, 64.3, 64.6, 64.7, 76.0, 76.3, 76.6, 76.9, NEXT - .5, 8.3, NEXT + .2, BACK + .1})
    for i in range(44 if LITE else 84):
        a = -62 + 124 * (i + .5) / (44 if LITE else 84) + R.uniform(-.8, .8); near = abs(a) < 30; off = R.uniform(-.8, 3.5) + (5 * R.random() if i % 3 == 0 else 0); hh = R.uniform(5.0, 9.5) * (1.25 if i % 3 == 0 else .85) * (1 if near else .9); wd = hh * R.uniform(.62, .85); o = flame((a, 0, 0), wd, hh, None, False); wob = R.uniform(-1.2, 1.2)
        keys(o, "location", [(t, (a, line(t) + off + wob, hz(a, line(t) + off + wob) - .25)) for t in marks]); keys(o, "scale", [(t, (max(.001, wd * (.5 + .5 * HT(t)) * (HT(t) > .01)), 1, max(.001, hh * HT(t)))) for t in marks])
    HL = bpy.data.lights.new("hilllight", "AREA"); HL.shape, HL.size, HL.size_y, HL.color = "RECTANGLE", 50, 7, (1, .40, .10); o = bpy.data.objects.new("hilllight", HL); gm.link(o); o.location = (0, 15.5, 6.5); o.rotation_euler = (RAD(80), 0, 0); o.visible_camera = False; bake(HL, "energy", lambda t: 2600 * (HT(t) * (1 - sm(20, 45, line(t)))) ** 1.3 * (1 + .1 * math.sin(C(t) * 13) + .08 * math.sin(C(t) * 21)))
    # smoke: lumpy balls with soft edges, lit orange from below
    def smokemat(name, lo, hi, al, orange):
        """Cloud drawn on a card that faces the camera: soft ragged edge, light from the upper left, glow from below."""
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"]); m.cycles.emission_sampling = "NONE"; tc, oi = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeObjectInfo"); X, _, Z = xyz(nt, tc.outputs["Object"]); rd = oi.outputs["Random"]; T = clock(nt)
        def cloud(dx, dz):
            cv = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(M(nt, "MULTIPLY_ADD", rd, 77.0, M(nt, "ADD", X, dx)), cv.inputs[0]); nt.links.new(M(nt, "MULTIPLY_ADD", rd, 31.0, M(nt, "ADD", Z, dz)), cv.inputs[1]); nt.links.new(M(nt, "MULTIPLY_ADD", rd, 13.0, M(nt, "MULTIPLY", T, .035 if orange > .2 else .12)), cv.inputs[2]); return nz(nt, cv.outputs[0], 3.4, 6)
        c0, c1 = cloud(0, 0), cloud(-.045, .07); r = M(nt, "SQRT", M(nt, "ADD", M(nt, "POWER", X, 2.0), M(nt, "POWER", Z, 2.0))); dn = M(nt, "ADD", M(nt, "MULTIPLY", M(nt, "SUBTRACT", c0, .5), 1.7), M(nt, "MULTIPLY_ADD", r, -2.6, .98)); a_ = rng(nt, dn, 0, .42); a_ = M(nt, "MULTIPLY", a_, rng(nt, r, .5, .42)); a_ = M(nt, "MULTIPLY", M(nt, "MULTIPLY", a_, al), oi.outputs["Alpha"], clamp=True)
        lit = M(nt, "ADD", M(nt, "MULTIPLY_ADD", M(nt, "SUBTRACT", c0, c1), 4.2, .38), M(nt, "MULTIPLY", Z, .5), clamp=True); col = mixc(nt, lit, lo, hi); hg = xyz(nt, pos(nt))[2]; em, tp, mx = (nt.nodes.new("ShaderNode" + s) for s in ("Emission", "BsdfTransparent", "MixShader")); ok_ = val(nt, [(0, 1.0), (8.2, 1.0), (9.2, .25), (12.6, .3), (13.2, .6), (15, .25), (CON, .25), (CON + .9, 1.0), (64, 1.0), (65, .3), (BACK, .3), (76.9, 1.0), (END, 1.0)]); g = M(nt, "MULTIPLY", M(nt, "MULTIPLY", M(nt, "MULTIPLY", rng(nt, hg, 6, 30, 1, 0), rng(nt, c0, .35, .65)), orange), ok_); nt.links.new(mixc(nt, g, col, (1.0, .22, .018)), em.inputs[0]); br = val(nt, [(0, 1.0), (BURNS - .5, 1.0), (BURNS, .5), (A("cover", 2), .5), (A("cover", 2) + .4, 1.0)]); nt.links.new(br, em.inputs[1]); nt.links.new(a_, mx.inputs[0]); nt.links.new(tp.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0]); return m
    bigs, smalls, whites = smokemat("bigsmoke", (.030, .025, .023), (.30, .245, .205), 1.15, .85), smokemat("smallsmoke", (.05, .043, .04), (.27, .24, .22), .85, .0), smokemat("whitesmoke", (.38, .36, .34), (.85, .83, .80), .75, .0); pcard = bpy.data.meshes.new("pcard"); pcard.from_pydata([(-.5, 0, -.5), (.5, 0, -.5), (.5, 0, .5), (-.5, 0, .5)], [], [(0, 1, 2, 3)]); PM_ = {}
    def puff(m, i=0):
        if m.name not in PM_: PM_[m.name] = pcard.copy(); PM_[m.name].materials.append(m)
        o = bpy.data.objects.new("puff", PM_[m.name]); gm.link(o); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False; c = o.constraints.new("TRACK_TO"); c.target, c.track_axis, c.up_axis = k.cam, "TRACK_NEGATIVE_Y", "UP_Z"; return o
    SA = tr((0, 1), (8.2, .9), (9.2, .35), (12.2, .5), (13.5, .7), (15, .42), (60.2, .42), (61.2, 1), (64.1, 1), (65, 0), (THERE - .9, 0), (THERE, .55), (THERE + 1.2, .25), (BACK, .12), (76.9, 1), (END, 1))
    for i in range(40 if LITE else 64):
        o = puff(bigs, i); o.visible_diffuse = False; o.visible_glossy = False; a = R.uniform(-75, 75); b0 = R.uniform(30, 58); per, ph = END / 3, R.random(); s = R.uniform(17, 30); ts = sorted({*[j * END / 36 for j in range(37)], 8.2, 9.2, 61.2, 64.1, 65, THERE - .9, THERE, 76.9}); rise, dr = R.uniform(24, 38), R.uniform(-14, -4); rows_ = []; wr = [(j + 1 - ph) * per for j in range(-1, 4) if 0 < (j + 1 - ph) * per < END]
        for t in sorted({*ts, *wr, *[q - .03 for q in wr]}):
            u = ((t + .001 if t in wr else t) / per + ph) % 1; rows_.append((t, (a + dr * u, b0 - 6 * u, hz(a, b0) * .8 + 2 + rise * u), s * (.45 + .9 * u), SA(t) * sm(0, .15, u) * (1 - sm(.6, 1, u))))
        keys(o, "location", [(t, p) for t, p, _, _ in rows_]); keys(o, "scale", [(t, (q,) * 3) for t, _, q, _ in rows_]); keys(o, "color", [(t, (1, 1, 1, q)) for t, _, _, q in rows_])
    def smoke(t0, t1, loc, rate=.1, size=.35, rise=2.4, m=None, a=.6, spread=.3, drift=(-.5, -.3), life=1.5):
        t = t0; i = 0
        while t < t1:
            o = puff(m or smalls, i); o.visible_diffuse = False; i += 1; L_ = life * R.uniform(.8, 1.2); p = V(loc) + V((R.uniform(-1, 1) * spread, R.uniform(-.3, .3) * spread, 0)); s = size * 2.6 * R.uniform(.7, 1.3); vis([o], [(t, t + L_)]); keys(o, "location", [(t, tuple(p)), (t + L_, tuple(p + V((drift[0] * L_, drift[1] * L_, rise * L_ * R.uniform(.7, 1.2)))))]); keys(o, "scale", [(t, (s * .5,) * 3), (t + L_, (s * 2.4,) * 3)]); keys(o, "color", [(t, (1, 1, 1, 0)), (t + L_ * .15, (1, 1, 1, a)), (t + L_, (1, 1, 1, 0))]); t += rate

    for i, (a, b, r_) in enumerate(NBS[:9]): smoke(BL_[i] + .2, THERE - .3, (a, b + (3 if r_ == 0 else -3), 5), .16, 2.2, 4.5, None, .6, 3.0, (-1.2, -.4), 1.6)
    # ================================================================ embers
    def nearfade(m, a=.9, b=1.5):
        nt = m.node_tree; cd = nt.nodes.new("ShaderNodeCameraData"); tp, mx = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeMixShader"); out = nt.nodes["Material Output"]; src = out.inputs[0].links[0].from_socket; nt.links.new(rng(nt, cd.outputs["View Distance"], a, b), mx.inputs[0]); nt.links.new(tp.outputs[0], mx.inputs[1]); nt.links.new(src, mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0])
    def embermat(name, s): m = k.mat(name, "#FF5A10", .6, 0, 0, 0, s); m.cycles.emission_sampling = "NONE"; b = m.node_tree.nodes["Principled BSDF"].inputs; b["Base Color"].default_value = (.04, .008, .002, 1); b["Emission Color"].default_value = (1, .27, .006, 1); nearfade(m, 2.0, 3.2); return m
    em1, em2, cold = embermat("ember", 1.9), embermat("emberhot", 2.7), k.mat("cold", "#2B2725", .95); eme = []
    em3 = k.mats["embertex"] = bpy.data.materials.new("embertex"); em3.use_nodes = True; em3.cycles.emission_sampling = "NONE"; nt = em3.node_tree; b = nt.nodes["Principled BSDF"]; tc, oi, ad = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeObjectInfo"), nt.nodes.new("ShaderNodeVectorMath"); nt.links.new(tc.outputs["Object"], ad.inputs[0]); cv = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(M(nt, "MULTIPLY", oi.outputs["Random"], 50.0), cv.inputs[0]); nt.links.new(cv.outputs[0], ad.inputs[1]); g = nz(nt, ad.outputs[0], 1.5, 5)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(rng(nt, g, .33, .68), ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position, e[1].position = 0, 1; e[0].color, e[1].color = (.05, .003, .0005, 1), (1, .52, .06, 1)
    for p_, c_ in ((.28, (.45, .025, .001, 1)), (.58, (1, .17, .004, 1))): q = e.new(p_); q.color = c_
    b.inputs["Base Color"].default_value = (.025, .012, .008, 1); b.inputs["Roughness"].default_value = .9; nt.links.new(ramp.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 2.6; nearfade(em3)
    for i in range(6):
        r = random.Random(200 + i); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); kx, ky, kz = r.uniform(1.0, 1.5), r.uniform(.5, .85), r.uniform(.30, .55)
        for q in bm.verts: d = 1 + .45 * noise.noise(q.co * 1.6 + V((i * 7, 0, 0))) + .2 * noise.noise(q.co * 4 + V((0, i * 5, 0))); q.co = V((q.co.x * kx, q.co.y * ky, q.co.z * kz)) * d
        me = bpy.data.meshes.new("em"); bm.to_mesh(me); bm.free(); me.materials.append(em3); eme.append(me)
    def ember(s=.02, mat=None):
        o = bpy.data.objects.new("ember", eme[R.randrange(6)]); gm.link(o); o.scale = (s,) * 3; o.visible_shadow = False
        if mat: o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mat
        return o
    sw = []
    for i in range(5):      # a swarm is one mesh: many sparks spread over a big box
        r = random.Random(300 + i); bm = bmesh.new()
        for q in range(150 if not LITE else 90): s = r.choice((.014, .018, .024, .034)); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=s, matrix=Matrix.Translation((r.uniform(-13, 13), r.uniform(-6, 6), r.gauss(0, 2.0))) @ Euler3(r) @ Matrix.Diagonal((1.6, .9, .5, 1)))
        me = bpy.data.meshes.new("swarm"); bm.to_mesh(me); bm.free(); me.materials.append(em2); sw.append(me)
    EA = [(0, 8.6), (FLAM, 64.3), (ROUND + .1, THERE + .6), (76.2, 1e9)]; nsw = 16; cyc = 11; per = END / cyc
    for i in range(nsw):
        o = bpy.data.objects.new("swarm", sw[i % 5]); gm.link(o); o.visible_shadow = False; ph = i / nsw + .03; zz = R.uniform(4.5, 9.5); xx = R.uniform(-4, 4); rows_ = []
        for c_ in range(-1, cyc + 1):
            t0, t1 = (c_ - ph + .0) * per, (c_ + 1 - ph) * per
            for q in range(7): u = q / 6; t = t0 + (t1 - t0 - .034) * u; rows_.append((t, (xx + 5 - 12 * u + 1.2 * math.sin(u * 7 + i), 30 - 48 * u, zz + 3 - 3.5 * u + 1.0 * math.sin(u * 9 + i * 2))))
        rows_ = [q for q in rows_ if -.5 - per < q[0] < END + per]; keys(o, "location", [q for q in rows_ if q[0] >= -.1 or True]); o.rotation_euler = (0, 0, R.uniform(-.5, .5)); vis([o], EA if i % 4 else [(0, 7.6), (CON + .2, 64.2), (76.4, 1e9)])
    # the one ember in front of the lens
    ET0, ET1 = EMB - .9, 17.25; EP = lambda t: V((6.0 - 4.6 * (t - ET0) / 2.9 + .16 * math.sin(t * 5), 13.5 - 15.2 * (t - ET0) / 2.9, 7.3 - 1.0 * (t - ET0) / 2.9 + .13 * math.sin(t * 7) - 5.6 * (max(0, t - 16.35) / .9) ** 1.6))
    HE = k._mesh("bigember", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.045), None, (0, 0, 0), 0, True)
    for q in HE.data.vertices: d = q.co.normalized(); q.co = V((q.co.x * 1.5, q.co.y * .8, q.co.z * .55)) * (1 + .35 * noise.noise(d * 2.5) + .15 * noise.noise(d * 7))
    hm = k.mats["bigember"] = bpy.data.materials.new("bigember"); hm.use_nodes = True; nt = hm.node_tree; b = nt.nodes["Principled BSDF"]; tc = nt.nodes.new("ShaderNodeTexCoord"); vz = nz(nt, tc.outputs["Object"], 42, 5); b.inputs["Base Color"].default_value = (.03, .018, .012, 1); b.inputs["Emission Color"].default_value = (1, .27, .008, 1); nt.links.new(M(nt, "MULTIPLY", rng(nt, vz, .45, .72), 2.6), b.inputs["Emission Strength"]); b.inputs["Roughness"].default_value = .9; HE.data.materials.append(hm); hm.cycles.emission_sampling = "NONE"
    bake(HE, "location", EP, t0=ET0, t1=ET1); bake(HE, "rotation_euler", lambda t: (t * 3.1, t * 2.3, t * 4), t0=ET0, t1=ET1); vis([HE], [(ET0, ET1)]); hf = flame((0, 0, 0), .10, .17, [(ET0, ET1)], True, None, .1); bake(hf, "location", lambda t: EP(t) + V((.0, .02, -.02)), t0=ET0, t1=ET1)
    for i in range(46):
        o = ember(R.uniform(.006, .022)); d = V((R.uniform(-1.3, 1.6), R.uniform(-.5, 2.6), R.uniform(-.8, .9))); d = d if d.length > .35 else d * 3; p_ = R.uniform(0, 6); bake(o, "location", lambda t, d=d, p_=p_: EP(t) + d + V((.1 * math.sin(t * 6 + p_), .2 * math.sin(t * 2 + p_), .1 * math.sin(t * 5 + p_ * 2))), t0=ET0, t1=ET1); vis([o], [(ET0, ET1)])
    def shower(t0, t1, n_, src, vel, rest, life=1.2, size=(.014, .034), stay=.6, g=6.0, mat=None, bounce=.3):
        """Single embers that fly, bounce and come to rest."""
        for i in range(n_ if not LITE else n_ // 2 + 1):
            t = t0 + (t1 - t0) * (i + R.random()) / (n_ if not LITE else n_ // 2 + 1); o = ember(R.uniform(*size), mat); x.throw(o, t, src(), vel(), rest, (R.uniform(-9, 9), R.uniform(-9, 9), 5), life, g, bounce); vis([o], [(t, min(t + life + stay * R.random(), END))])
    U = R.uniform; roofrest = lambda a, b: roofz(b) + .09 if -OV - .05 < b < HD + OV and abs(a) < GX else (zg + .17 if yg - .1 < b < yg + .12 and abs(a) < GX else .05)
    shower(A("embers", 2) - .7, 26.6, 150, lambda: (U(-5.5, 6.5), U(1.5, 3.9), U(5.6, 7.5)), lambda: (U(-1, .6), U(-3.4, -1.6), U(-2.5, 0)), roofrest, 1.5, stay=.8); shower(23.9, 26.4, 220, lambda: (U(-.5, 4.6), U(.6, 2.0), U(4.0, 4.6)), lambda: (U(-.5, .5), U(-2.8, -1.8), U(-1, .6)), roofrest, 1.2, (.022, .05), 1.6)
    shower(A("Now") + .05 if 0 else 29.8, 32.2, 170, lambda: (U(-4, 6.5), U(-.2, 1.2), U(3.4, 4.6)), lambda: (U(-.4, .4), U(-2.3, -1.3), U(-1, .5)), lambda a, b: roofz(b) + .09 if b > -OV else (zg + .24 if b > yg - .15 else (.06 if b > -1.5 else .03)), 1.5, (.016, .036), 3.0)
    shower(30.4, 33.4, 120, lambda: (U(1.4, 4.8), U(-1.0, -.45), U(2.3, 2.5)), lambda: (U(-.3, .3), U(.1, .6), U(-1, 0)), .07, 1.0, (.03, .06), 2.5)
    for i in range(130 if LITE else 260): a, b = 3.0 + R.gauss(0, .9), -abs(R.gauss(.12, .24)); t = 30.9 + 2.2 * R.random(); o = ember(U(.03, .062)); hp = .07 + .22 * math.exp(-((a - 3.0) / .9) ** 2 + b * 3.0) * R.random(); keys(o, "location", [(t, (a + U(-.2, .2), b - .25, 2.3)), (t + .5, (a, b, hp)), (t + .58, (a, b - .02, hp + .06)), (t + .66, (a, b - .02, hp))]); vis([o], [(t, CAMP + 1.5)])
    for a in range(7): smoke(31.2 + a * .1, CAMP + .3, (1.9 + a * .4, -.7, .12), .28, .14, 1.0, whites, .5, .15)
    shower(CON + .2, 64.0, 220, lambda: (U(-7, 7), U(0, 6), U(5.8, 8)), lambda: (U(-2.5, 0), U(-5.5, -2.5), U(-2, 1)), lambda a, b: roofz(b) + .09 if -OV < b < HD + OV and abs(a) < GX else .05, 1.5, stay=.3, bounce=.55)
    # on the stones they die: glow first, then a cold crumb and a puff
    for i in range(110 if LITE else 190):
        t = FIZ - 2.6 + 3.1 * i / (110 if LITE else 190); a, b = (U(1.9, 4.4), U(-1.35, -.2)) if i % 4 else (U(-7, 7), U(-1.3, -.2)); s = U(.028, .052); p0 = V((a + U(-.3, .5), b + U(.3, .9), U(1.3, 2.2))); T_ = .45; c_ = t + T_ + U(.25, .6); o = ember(s); q = ember(s * .6, cold)
        keys(o, "location", [(t, tuple(p0)), (t + T_ * .5, tuple(p0.lerp(V((a, b, .1)), .42))), (t + T_, (a, b, .085)), (t + T_ + .1, (a - .03, b - .04, .15)), (t + T_ + .2, (a - .05, b - .06, .08))]); vis([o], [(t, c_)]); q.location = (a - .05, b - .06, .08); vis([q], [(c_, 52)])
        if i % 2 == 0: smoke(c_, c_ + .05, (a - .05, b - .06, .1), .1, .075, .36, whites, .8, .01, (-.03, -.02), .9)
    # sucked into the vent
    for i in range(300 if LITE else 650):
        t = 45.4 + 5.2 * i / (300 if LITE else 650); T_ = U(.8, 1.3); p0 = V((VX + U(.5, 3.4), VY + U(.8, 5.5) * (1 if i % 3 else -.7), VZ + U(-.6, 2.8))); p1 = V((VX + .02, VY + U(-.45, .45), VZ + U(-.3, .3))); o = ember(U(.024, .052)); an = U(0, 6.28)
        rows_ = [(t + T_ * u, tuple(p0.lerp(p1, u ** 1.5) + V((0, math.cos(an + u * 9), math.sin(an + u * 9))) * .5 * (1 - u) * u * 2)) for u in [q / 9 for q in range(10)]]; keys(o, "location", rows_); vis([o], [(t, t + T_)])
    shower(MESH - .1, MESH + 1.6, 90, lambda: (VX + U(.5, 1.2), VY + U(-.5, .5), VZ + U(-.2, .5)), lambda: (U(.6, 2.2), U(-1.2, 1.2), U(.2, 1.8)), .05, 1.0, stay=0)

    # ================================================================ fires close by
    for i in range(18 if LITE else 34):
        a = U(-5.8, 6.3); b = U(.3, 3.8) if i % 3 else U(3.6, 4.2); t = ROOFFIRE + .05 + .9 * (1 - b / 4.2) * .9 + U(0, .25); h = U(1.0, 2.3); flame((a, b, roofz(b) - .05), h * .75, h, [(t, NEXT - .35 + U(0, .25))], True, None, .22)
    glow((1.5, 1.0, 6.4), [(ROOFFIRE - .1, 0), (ROOFFIRE + .7, 420), (OUT + 1, 500), (NEXT - .1, 0)], .8); smoke(ROOFFIRE + .2, NEXT - .5, (1, 3, 5.6), .07, .7, 3.4, None, .55, 4.0)
    for i in range(16 if LITE else 30): a = -6 + 12 * (i + .5) / (16 if LITE else 30); a = a * .5 + 1.6 if i % 2 else a; t = LEAF + .05 + .07 * abs(a - 1.6); flame((a, yg, zg + .08), U(.28, .5), U(.35, .75), [(t, SCOOP + .05 + .1 * abs(a + 2.6))], True, None, .2)
    glow((1.6, yg - .5, zg + .7), [(LEAF, 0), (LEAF + .4, 60), (SCOOP + .1, 50), (SCOOP + .7, 0)], .3)
    CE = A("trick") + .1
    for i in range(16 if LITE else 30): a = 3.1 + R.gauss(0, .95); b = U(-1.0, -.12); h = U(.9, 2.3) * math.exp(-((a - 3.1) / 1.7) ** 2) + .3; t = MULCH + 1.0 + .5 * abs(a - 3.1) + U(0, .3); t = min(t, CAMP + .5); flame((a, b, .02), h * .62, h, [(t, CE + U(0, .3))], True, None, .6)
    glow((3.1, -1.3, 1.0), [(MULCH + .9, 0), (CAMP, 160), (CE, 200), (CE + .3, 0)], .4); smoke(CAMP - .4, CE, (3.1, -.5, 2.2), .11, .32, 2.2, None, .5, .5)
    logm = x.bark if hasattr(x, "bark") else wood; lg = [k.cyl(.075, .95, (3.1, -.62, .2), logm, .01, 14) for _ in range(5)]
    for i, o in enumerate(lg): o.rotation_euler = (RAD(58), 0, i * 1.257); vis([o], [(CAMP - .25, CE + .35)]); x.fall(o, CAMP + .02 * i, 3, .25, .03)
    for i in range(14 if LITE else 30): a, b = U(-5.6, 5.9), U(1.2, 4.6); h = U(1.0, 2.1); flame((a, b, WT + .1), h * .7, h, [(BURNS - .35 + U(0, .5), A("cover", 2) + U(-.1, .1))], True, None, .3)
    for c, wd in WIN:
        for q in range(3): flame((c + (q - 1) * wd * .32, -.12, 1.5 + .2 * q), .65, U(1.0, 1.5), [(A("inside") - .1 + U(0, .4), A("cover", 2) + U(-.1, .15))], True, None, .25)
    glow((0, 2.6, 3.9), [(BURNS - .4, 0), (BURNS + .2, 330), (A("cover", 2) - .1, 380), (A("cover", 2) + .15, 0)], .6, seed=2); glow((1.7, -1.4, 2.0), [(A("inside"), 0), (A("inside") + .5, 130), (A("cover", 2), 130), (A("cover", 2) + .2, 0)], .5, seed=4); smoke(BURNS, A("cover", 2), (0, 3, 5.5), .08, .6, 3.0, None, .5, 3.5)
    # fence: a spark races along the top, the fire follows it
    for i in range(36 if LITE else 74):
        a = SP_ + .15 + (23 - SP_) * i / (36 if LITE else 74); tt = next(t for t in [FUSE - .1 + q * .03 for q in range(120)] if FX(t) <= a or t > 58); h = U(.9, 2.0) * (1 if a > 9 else .8); flame((a, .93 + U(0, .15), 1.62 if i % 2 else -.05), h * .55, h, [(tt + .08, 62 + U(0, 1.8) if a > 9 else GATE + .5 + U(0, .5))], True, None, .25)
    for i in range(5): flame((6.8 + i * .30, .95, 1.6 if i % 2 else 0), .6, 1.0 + .25 * (i % 3), [(A("house", 5) - .05 + i * .02, tq + .05)], True, None, .2)
    SPK = k.ball(.045, (0, 0, 0), k.mat("sparkcore", "#FFF1C0", .4, 0, 0, 0, 30)); bake(SPK, "location", lambda t: (FX(t), 1.0, 1.93), t0=FUSE - .1, t1=A("house", 5) + .1); vis([SPK], [(FUSE - .05, A("house", 5) + .1)]); sf = [flame((.1 + .22 * q, 0, -.35), .55, .95 - .2 * q, [(FUSE - .05, A("house", 5) + .1)], True, SPK, .1) for q in range(3)]; ld = bpy.data.lights.new("sparkl", "POINT"); ld.energy, ld.color, ld.shadow_soft_size = 120, (1, .7, .35), .1; lo_ = bpy.data.objects.new("sparkl", ld); gm.link(lo_); lo_.parent = SPK; lo_.location = (0, -.3, .2); keys(ld, "energy", [(0, 0), (FUSE - .06, 0), (FUSE - .05, 120), (A("house", 5) + .1, 120), (A("house", 5) + .11, 0)])
    for i in range(150 if LITE else 380): t = FUSE - .05 + (A("house", 5) + .05 - FUSE) * i / (150 if LITE else 380); o = ember(U(.012, .03)); x.throw(o, t, (FX(t), 1.0, 1.93), (U(-1.5, 5.5), U(-2.6, 2.6), U(-.5, 4.5)), -9, (9, 9, 0), .5); vis([o], [(t, t + .45)])
    glow((11, -.6, 1.6), [(STRAIGHT, 0), (A("house", 5), 170), (60, 170), (62, 0)], .5, seed=6); smoke(FUSE + .5, 61.5, (13, 1.1, 2.4), .11, .45, 2.4, None, .45, 4.0)
    # the storm passes on both sides
    for i in range(14 if LITE else 26): s = -1 if i % 2 else 1; a, b = s * U(9.8, 16), U(-5, 12); h = U(2.0, 4.0); flame((a, b, 0), h * .7, h, [(CON + .2 + .7 * (12 - b) / 21 + U(0, .2), 63.9 + U(0, .5))], False, None, .4)

    for i in range(34 if LITE else 64):
        u = i / (34 if LITE else 64); a = -8.5 + 20 * u + U(-.3, .3); b = -6.6 - 1.5 * math.sin(u * 3.1) + U(-.5, .5); h = U(.55, 1.25)
        if not -6.6 < a < -3.0: flame((a, b, -.05), h * .9, h, [(61.0 + 1.3 * abs(u - .5) + U(0, .2), 63.95 + U(0, .5))], True, None, .4)
    # ================================================================ ten little houses
    MH = HC[2]; spots = [(-2.35 + 1.2 * (i % 5) + .5 * (i // 5), -5.0 - 1.45 * (i // 5)) for i in range(10)]; order = [3, 7, 1, 9, 5, 0, 8, 2, 6]; T0 = A("start")
    for i, (a, b) in enumerate(spots):
        o = inst(MH, (a, b, .02), 0, .088); vis([o], [(T0 - .3, A("rip") + .05)]); x.fall(o, T0 + .04 * i - .02, 2.6, .25, .05); keys(o, "scale", [(A("fires") + .25, (.088,) * 3), (A("rip") + .05, (.004,) * 3)])
        if i in order:
            t = NINE - .03 + .105 * order.index(i)
            for q in range(3): flame((a + (q - 1) * .3, b + .1 + .12 * q, .12 + .08 * q), .55, U(.75, 1.15), [(t + .05 * q, A("fires") + .45)], True, None, .15)
    glow((.1, -6.6, 1.1), [(NINE, 0), (TEN + .2, 90), (A("fires") + .3, 90), (A("fires") + .6, 0)], .6)
    S9 = x.sign("9 OUT OF 10", 1.9, .5, (.3, -7.6, 0), 2, .27, .18); vis([S9], [(TEN - .3, A("rip") + .1)]); x.fall(S9, TEN, 4, .28, .05)

    # ================================================================ Lahaina: palms and a sign
    pm = x.island(k.mat("palml", "#5B8A34", .5), .65, 1.35); x.leafmats()
    def palm(seed, h, lean):
        r = random.Random(seed); o = [k.tube([(lean * (u ** 1.8), 0, h * u) for u in [i / 6 for i in range(7)]], .15, x.bark), k.ball(.24, (lean, 0, h), x.bark)]; v, f = [], []; c = V((lean, 0, h + .1))
        for i in range(24):
            a = i * 2.4 + r.uniform(-.2, .2); up = r.uniform(-.25, 1.15); Lf = r.uniform(2.0, 2.7); d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0)); pv = c
            for j in range(1, 19):
                u = j / 18; p = c + d * Lf * (u * math.cos(up * .7)) + V((0, 0, Lf * (math.sin(up) * u - 1.0 * u * u))); ww = .62 * math.sin(min(1, u * 1.15 + .08) * math.pi) ** .7 * (1 - .3 * u)
                for sg in (-1, 1): n0 = len(v); tp_ = p + s * sg * ww + (p - pv) * 1.6 - V((0, 0, ww * r.uniform(.35, .65))); wd = (p - pv) * .34; v += [tuple(p - wd), tuple(p + wd), tuple(tp_)]; f.append((n0, n0 + 1, n0 + 2))
                pv = p
        o.append(k.add("fronds", v, f, pm)); return x.coll(f"palm{seed}", o)
    PM = [palm(1, 6.4, 1.1), palm(2, 7.8, -.9)]
    for i, (a, b, s) in enumerate(((-7.9, -3.4, 1.0), (10.2, -3.0, 1.0), (-9.6, 6.5, 1.15), (10.6, 7.5, 1.1), (5.6, 12.0, 1.15), (-4.5, 12.5, 1.2), (12.8, -7.5, .95))):
        o = inst(PM[i % 2], (a, b, 0), R.uniform(0, 360), s); t = LAH - .1 + .07 * i; vis([o], [(t - .3, BACK + .4)]); x.fall(o, t, 7, .3, .08); k.dust(t, (a, b, .05), 1.2, "#B79A78", 7); keys(o, "location", [(BACK + .02 * i, (a, b, 0)), (BACK + .4, (a * 1.3, b, 9))])
    LS = x.sign("LAHAINA", 2.1, .62, (2.2, -4.2, 0), 7, .40, .5); vis([LS], [(LAH - .33, 69.6)]); x.fall(LS, LAH, 5, .3, .06); flash(k.mats["board"], LAH, A("Lahaina", end=True)); keys(LS, "location", [(69.1, (2.2, -4.2, 0)), (69.6, (2.2, -4.2, -1.3))])

    # ================================================================ termites on a plank
    PLK = k.box((1.9, .2, .07), (2.75, -2.02, .11), wood, .008); vis([PLK], [(THERE + .25, BACK + .25)]); keys(PLK, "location", [(BACK, (2.75, -2.02, .11)), (BACK + .25, (4, -5, 3))])
    tb1, tb2, tb3 = k.mat("termb", "#E3C79A", .35, 0, 0, .4), k.mat("termh", "#B5652A", .3, 0, 0, .5), k.mat("terml", "#9C5B2C", .5)
    def termite(s, lx, t_in, y_, flag=False):
        root = x.empty("termite"); body = [k.ball(1, (.0, 0, 0), tb1, (.034, .021, .019)), k.ball(1, (.040, 0, .003), tb1, (.016, .015, .014)), k.ball(1, (.062, 0, .006), tb2, (.016, .015, .013))] + [k.ball(1, (-.030 + i * .013, 0, .0), k.mat("ring", "#C9A673", .5), (.0026, .0195 - .0016 * abs(i - 2), .0178 - .0016 * abs(i - 2))) for i in range(5)] + [k.ball(.0028, (.070, q * .009, .012), black) for q in (-1, 1)] + [k.tube([(.074, q * .006, .010), (.088, q * .012, .018), (.100, q * .020, .014)], .0014, tb3) for q in (-1, 1)] + [k.tube([(.074, q * .004, .0), (.086, q * .005, -.002), (.088, q * .001, -.002)], .0018, tb3) for q in (-1, 1)]; x.par(body, root); legs = []
        for i in range(3):
            for q in (-1, 1): e = x.empty("tl", (.022 + .013 * i, q * .012, -.004), root); x.par([k.tube([(0, 0, 0), ((i - 1) * .010, q * .016, .006), ((i - 1) * .018, q * .028, -.018)], .0019, tb3)], e); legs.append((e, i, q))
        root.scale = (s,) * 3; rot = math.pi / 2; stop = t_in + 1.0; path = lambda t: (lx + .012 * math.sin(t * 9), y_ - .0 - .0 + (-.5 + .5 * sm(t_in, stop, t)) * 0 + 0, 0)
        def loc(t): u = sm(t_in, stop, t); v_ = 0; return (lx + (1 - u) * 1.1 * (1 if lx > 2.75 else -1) + v_ * .5 * (1 if lx > 2.75 else -1), y_, .165 + .024 * (s - 1) * .8 + .002 * abs(math.sin(t * 22)))
        def ro(t): u = sm(stop - .15, stop + .12, t); v_ = sm(TERM - .12, TERM + .14, t); d_ = math.pi if lx > 2.75 else 0; return (0, -.10 * u * (1 - v_), d_ + (rot - d_) * u + (1 - u) * 0 + v_ * (math.pi * (1 if lx > 2.75 else -1) + .25 * math.sin(t * 13 + lx * 9)))
        bake(root, "location", loc, t0=THERE, t1=BACK + .3); bake(root, "rotation_euler", ro, t0=THERE, t1=BACK + .3); [bake(e, "rotation_euler", lambda t, i=i, q=q: (0, 0, .5 * math.sin(t * 24 + (i % 2) * math.pi + q)), t0=THERE, t1=BACK + .3) for e, i, q in legs]
        if flag: f_ = k.group([k.cyl(.0022, .12, (.03, .02, .06), wood, 0, 8), k.add("wf", [(.03, .02, .12), (.03, .02, .075), (-.03, .022, .08), (-.03, .018, .118)], [(0, 1, 2, 3)], white)], (0, 0, 0), "wflag"); f_.parent = root; bake(f_, "rotation_euler", lambda t: (.35 * math.sin(t * 8), 0, 0), t0=THERE, t1=BACK + .3)
        vis([root], [(THERE + .5, BACK + .25)])
    for i, (lx, s) in enumerate(((2.30, 1.9), (2.52, 2.1), (2.76, 2.3), (3.00, 2.0), (3.22, 1.8))): termite(s, lx, A("They", 2) - .75 + .06 * i, -2.02, i == 2)

    # ================================================================ pickup
    seat, lamp, amber, tail, whitep, orangep = k.mat("seat", "#4A3B32", .8), k.mat("lamp", "#F5F1DC", .1, 0, 0, 1, .4), k.mat("amber", "#F08A1C", .2, 0, 0, .8), k.mat("tail", "#B0120E", .2, 0, 0, .8, .3), white, k.mat("orangep", "#E8641B", .35, 0, 0, .5)
    steel = steelg
    def wheel(r, w, parent, loc):
        e = x.empty("wheel", loc, parent); o = [k.cyl(r, w, (0, 0, 0), black, .05, 40), k.cyl(r * .6, w + .02, (0, 0, 0), steel, .02, 28), k.cyl(r * .2, w + .07, (0, 0, 0), chrome, .02, 16)]
        for q in o: q.rotation_euler[0] = math.pi / 2
        bm = bmesh.new(); s = 26
        for q in range(s):
            a = q / s * math.tau
            for sg in (-1, 1):
                vs = [bm.verts.new((math.cos(a + sg * .03 + d) * u, sg * w * .27 + y * w * .2, math.sin(a + sg * .03 + d) * u)) for u in (r - .02, r + .022) for d, y in ((-.07, -1), (.07, -1), (.07, 1), (-.07, 1))]
                for fc in ((4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): bm.faces.new([vs[c] for c in fc])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); t_ = k.add("tread", [], [], black); bm.to_mesh(t_.data); bm.free(); o += [t_, boxes("spokes", [((math.cos(q / 6 * math.tau) * r * .4, sg * (w / 2 + .012), math.sin(q / 6 * math.tau) * r * .4), (.09, .02, .09)) for q in range(6) for sg in (-1, 1)], dark)]; x.par(o, e); return e
    def pickup(name, col, load=True):
        """Front looks to +x, origin on the ground, 5.5 m long. Returns truck, wheels, side windows, paint."""
        T = x.empty(name); m = k.mat("paint" + name, col, .22, .15, 0, 1); o = []; add = o.append
        add(x.side("low", [(-2.7, .48), (-2.72, .88), (2.72, .88), (2.76, .48)], -.95, .95, m, .05)); add(x.side("hood", [(.98, .84), (.98, 1.27), (2.4, 1.19), (2.68, 1.08), (2.74, .84)], -.93, .93, m, .06))
        add(boxes("bedw", [((-1.72, s * .9, 1.08), (1.95, .09, .44)) for s in (-1, 1)] + [((-2.67, 0, 1.08), (.09, 1.88, .44)), ((-.78, 0, 1.08), (.08, 1.88, .44))] + [((.1, s * .91, 1.06), (1.78, .07, .42)) for s in (-1, 1)], m, .02)); add(boxes("bedin", [((-1.72, 0, .9), (1.86, 1.72, .03))] + [((-1.72, q * .22, .925), (1.86, .05, .03)) for q in range(-3, 4)], dark))
        add(beams("pill", [((.98, s * .88, 1.25), (.46, s * .74, 1.9), .075) for s in (-1, 1)] + [((-.74, s * .88, 1.25), (-.64, s * .74, 1.9), .11) for s in (-1, 1)], m, .01)); add(k.box((1.24, 1.56, .08), (-.09, 0, 1.92), m, .035))
        add(k.add("ws", [(.97, -.84, 1.27), (.97, .84, 1.27), (.47, .7, 1.89), (.47, -.7, 1.89)], [(0, 1, 2, 3)], glass)); add(k.add("rw", [(-.75, -.84, 1.27), (-.75, .84, 1.27), (-.65, .7, 1.89), (-.65, -.7, 1.89)], [(3, 2, 1, 0)], glass))
        win = [k.add("sw", [(-.68, s * .885, 1.25), (.92, s * .885, 1.25), (.44, s * .75, 1.88), (-.6, s * .75, 1.88)], [(0, 1, 2, 3)], glass) for s in (-1, 1)]; o += win
        add(boxes("seat", [((-.42, 0, 1.0), (.5, 1.6, .22)), ((-.6, 0, 1.3), (.14, 1.6, .5)), ((.82, 0, 1.18), (.22, 1.66, .16))], seat, .04)); sw = k.tube([(.17 * math.cos(q / 12 * math.tau), .17 * math.sin(q / 12 * math.tau), 0) for q in range(13)], .016, dark); sw.location = (.6, .42, 1.36); sw.rotation_euler[1] = RAD(62); add(sw)
        add(boxes("trim", [((2.78, 0, .6), (.14, 1.98, .2), 0), ((-2.76, 0, .6), (.14, 1.98, .18), 0), ((2.73, 0, .98), (.07, 1.14, .26), 1), ((0, .97, .5), (2.3, .07, .08), 1), ((0, -.97, .5), (2.3, .07, .08), 1), ((-2.83, 0, .78), (.02, .34, .17), 2)] + [((2.77, 0, .9 + q * .055), (.02, 1.1, .018), 0) for q in range(4)] + [((-2.72, 0, 1.16), (.02, .3, .07), 1)], [chrome, dark, whitep], .012))
        for s in (-1, 1):
            add(k.box((.09, .36, .21), (2.72, s * .74, .98), lamp, .03)); add(k.box((.07, .1, .21), (2.69, s * .95, .98), amber, .02)); add(k.box((.06, .16, .32), (-2.72, s * .86, 1.04), tail, .02)); add(k.box((.1, .2, .17), (.9, s * 1.08, 1.34), m, .03)); add(beams("marm", [((.9, s * .9, 1.28), (.9, s * 1.06, 1.3), .03)], dark))
            add(boxes("door", [((-.72, s * .956, .9), (.014, .012, .7)), ((.94, s * .956, .9), (.014, .012, .7)), ((.11, s * .956, .56), (1.66, .012, .014)), ((-.5, s * .965, 1.12), (.17, .03, .045))], dark))
            for c in (-1.72, 1.72): ar = [(c + .5 * math.cos(q / 14 * math.pi), .44 + .5 * math.sin(q / 14 * math.pi)) for q in range(15)]; add(x.side("arch", ar, s * .93, s * .972, dark, .01))
        if load: add(k.box((.62, .4, .36), (-1.2, .45, 1.11), red, .04)); add(k.box((.64, .42, .09), (-1.2, .45, 1.32), whitep, .03)); add(k.cyl(.13, .36, (-2.3, -.5, 1.1), orangep, .02, 20)); g = k.box((.7, .32, .3), (-1.5, -.45, 1.07), dark, .03); add(g)
        x.par(o, T); W = [wheel(.42, .27, T, (c, s * .84, .42)) for c in (-1.72, 1.72) for s in (-1, 1)]; return T, W, win, m
    TK, TW, _, _ = pickup("blue", "#1E5FA8"); TK.rotation_euler[2] = RAD(-90); G0 = A("there") - .15; py = lambda t: -4.6 - 15 * max(0, t - G0) ** 1.9 if t < 30 else -4.6 - 13 * (1 - sm(BACK + .5, BACK + 1.15, t)); bake(TK, "location", lambda t: (-11.0, py(t), .06), cuts=(30,)); [bake(w_, "rotation_euler", lambda t: (0, -py(t) / .42, 0), cuts=(30,)) for w_ in TW]; vis([TK], [(0, G0 + 1.1), (BACK + .5, 1e9)]); [smoke(G0 + .02 * i, G0 + .5, (-11 + s, -3.4, .25), .05, .3, .7, whites, .7, .3, (0, 1.2), .8) for i, s in enumerate((-.9, .9))]

    # ================================================================ the builder: on the roof with the hose, later with tools
    J = k.builder((0, 0, 0)); EL = J["elbowR"]; REST, CH, HD_ = x.REST, x.CHEER, x.HEAD; BXY = (1.75, 1.35); onroof = lambda a, b: (a, b, roofz(b) + .07); AIM = 128
    def run(t):
        u = t - OUT - .03
        if u < .38: q = max(0, u / .38); b = BXY[1] + (-OV - .25 - BXY[1]) * q ** 1.4; return (BXY[0] - .5 * q, b, roofz(b) + .05)
        if u < .68: q = (u - .38) / .30; return (1.25 - .7 * q, -.85 - 1.1 * q, 2.35 * (1 - q * q) + .25 * q * (1 - q) + .03)
        q = min(1, (u - .68) / .62); return (.55 - 10.3 * q, -1.95 - 2.2 * q, .05 + .10 * abs(math.sin(q * 22)))
    TS = [(0, OUT + .03, lambda t: onroof(*BXY), AIM), (OUT + .03, OUT + .71, run, 5), (OUT + .71, OUT + 1.36, run, -78), (OUT + 1.36, RIP - .25, lambda t: (0, 0, -60), 0), (RIP - .25, 21.5, lambda t: onroof(-3.9 + 2.9 * sm(RIP, 21.3, t), 2.3), 20), (21.5, 24.0, lambda t: onroof(-5.6, 2.9), 50), (24.0, SCOOP - .35, lambda t: (0, 0, -60), 0), (SCOOP - .35, 30.3, lambda t: (-2.6, -1.22, 1.16), 180), (30.3, MULCH + .95, lambda t: (0, 0, -60), 0), (MULCH + .95, A("trick") + .25, lambda t: (1.35, -2.75, -.36), 140), (A("trick") + .25, 40.1, lambda t: (5.7, -2.35, .02), 150), (40.1, 41.75, lambda t: (-3.1, -2.6, .02), 60), (41.75, A("swap") - .25, lambda t: (0, 0, -60), 0), (A("swap") - .25, GATE + .12, lambda t: (9.0, -.35, .02), 165), (GATE + .12, CON + .35, lambda t: (9.0, -.45, .02), 15), (CON + .35, BURNED + .9, lambda t: (0, 0, -60), 0), (BURNED + .9, BACK + .1, lambda t: (-2.6, -4.1, .02), 20), (BACK + .1, 76.35, lambda t: (0, 0, -60), 0), (76.35, 99, lambda t: (BXY[0], BXY[1], roofz(BXY[1]) + .07 + 4 * (1 - sm(76.35, 76.72, t)) ** 2), AIM)]
    Bp = lambda t: next(q for q in TS if q[0] <= t < q[1]); cuts = [q[0] for q in TS if q[0] > 0]; bake(J["root"], "location", lambda t: tuple(Bp(t)[2](t)), cuts); bake(J["root"], "rotation_euler", lambda t: (0, 0, RAD(Bp(t)[3])), cuts); J["root"].scale = (1.12,) * 3
    stand = lambda t, **p: k.pose(J, t, .03, **{**REST, **p}); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **p)
    HOSEP = dict(armR=(-74, 12), armL=(-66, -16), elbowR=-34, elbowL=-44, body=(-8, 0), legL=-24, legR=16, kneeL=14, head=(-6, 0))
    def spray_(t0, n_, flip=0): [P_(t0 + i * .32, .3, body=(-8 + 3 * (-1) ** i, 7 * (-1) ** (i + flip)), head=(-6, -5 * (-1) ** (i + flip))) for i in range(n_)]
    k.pose(J, None, **{**REST, **HOSEP}); stand(-.1, **HOSEP); spray_(.0, 11); P_(QUIT - .7, .2, body=(4, 0), head=(18, 0)); P_(QUIT - .1, .2, armR=(-112, 6), elbowR=-70, head=(26, 0), body=(6, 0)); P_(QUIT + .35, .12, armR=(-96, 6)); P_(ROOFFIRE + .1, .15, **{**REST, "head": (-10, 60), "body": (-4, 24), "armR": (-60, -40), "armL": (-60, 40)}); P_(A("roof's") - .05, .15, **{**REST, **HD_, "head": (6, 30)}); [P_(6.25 + i * .15, .14, body=(8 * (-1) ** i, 12 * (-1) ** i), legL=-24 * (i % 2), legR=-24 * ((i + 1) % 2)) for i in range(4)]
    stand(OUT + .03, armR=(-150, -45), armL=(-150, 45), legL=-62, legR=-50, body=(-22, 0)); P_(OUT + .45, .1, armR=(-165, -60), armL=(-165, 60), legL=-30, legR=20)
    stand(OUT + .71, armR=(-150, -30), armL=(-150, 30), body=(16, 0), legL=-45, legR=40); [P_(OUT + .75 + i * .09, .085, legL=-55 * (-1) ** i, legR=55 * (-1) ** i, kneeL=30, kneeR=30, armR=(-150, -30 - 20 * (-1) ** i), armL=(-150, 30 - 20 * (-1) ** i)) for i in range(7)]
    stand(RIP - .24, armR=(-50, -12), armL=(-50, 12), body=(30, 0), legL=-25, kneeL=30); [P_(RIP - .2 + i * .17, .16, body=(34 - 26 * (i % 2), 8 * (-1) ** i), armR=(-45 - 70 * (i % 2), -12), armL=(-45 - 70 * (i % 2), 12)) for i in range(9)]
    stand(21.51, armR=(-60, -8), armL=(-20, 20), body=(26, 0)); [P_(21.6 + i * .13, .12, armR=(-60 - 9 * (-1) ** i, -8)) for i in range(7)]; P_(STEEL + .15, .2, **{**REST, **CH})
    stand(SCOOP - .34, armR=(-118, -14), armL=(-120, 20), elbowL=-30, body=(8, 0)); [P_(SCOOP - .3 + i * .17, .16, armR=(-118 - 34 * (i % 2), -14 - 48 * (i % 2)), elbowR=-40 * ((i + 1) % 2), body=(8, -14 * (i % 2)), head=(0, -18 * (i % 2))) for i in range(8)]; P_(COVER - .9, .2, **{**REST, "armR": (-130, -10), "armL": (-130, 10)}); [P_(28.75 + i * .2, .18, armR=(-130 + 22 * (-1) ** i, -10)) for i in range(5)]
    SIT = dict(legL=-84, legR=-84, kneeL=72, kneeR=72, body=(6, 0)); stand(MULCH + .96, **SIT, armR=(-62, 6), elbowR=-12, armL=(-30, 12), elbowL=-50); [P_(33.0 + i * .36, .34, head=(4 - 5 * (-1) ** i, 9 * (-1) ** i), armR=(-62 + 3 * (-1) ** i, 6), body=(6, 4 * (-1) ** i)) for i in range(10)]
    stand(A("trick") + .26, armR=(-50, -6), armL=(-62, 14), elbowL=-40, body=(18, 0)); [P_(36.9 + i * .24, .23, body=(34 - 30 * (i % 2), 26 * (i % 2)), armR=(-42 - 46 * (i % 2), -6), armL=(-52 - 46 * (i % 2), 14), legL=-26, kneeL=20) for i in range(10)]; P_(39.45, .2, **{**REST, "armR": (-70, -20), "head": (16, 0)})
    stand(40.11, armR=(-30, -12), armL=(-30, 12), body=(10, 0)); P_(40.5, .2, **{**REST, **CH}); [P_(40.8 + i * .2, .19, armR=(-165, -20 - 14 * (-1) ** i), armL=(-165, 20 - 14 * (-1) ** i), legL=-16 * (i % 2)) for i in range(4)]
    stand(A("swap") - .24, armR=(-60, -30), armL=(-60, 30), body=(18, 0)); P_(tq - .02, .15, **{**REST, "armR": (-165, -30), "armL": (-165, 30), "body": (-14, 0)}); P_(tq + .6, .2, **{**REST, "armR": (-20, -25), "armL": (-20, 25), "head": (-12, 0)}); P_(tg, .12, **{**REST, "body": (14, 0), "armR": (-80, -12), "armL": (-80, 12)}); P_(GATE + .13, .15, **{**REST, **CH})
    stand(BURNED + .91, armR=(-10, -20), armL=(-10, 20), head=(0, 30)); P_(THERE - .1, .15, **{**REST, "armR": (-100, -70), "head": (-8, 40)}); P_(THERE + .25, .2, **{**REST, **CH}); [P_(THERE + .5 + i * .2, .19, armR=(-165, -20 - 14 * (-1) ** i), armL=(-165, 20 - 14 * (-1) ** i), legL=-18 * (i % 2), legR=-18 * ((i + 1) % 2)) for i in range(5)]
    stand(76.36, **HOSEP); spray_(76.75, 2, 1); P_(END - .28, .28, **HOSEP)
    vis([J["root"]], [(0, OUT + 1.36), (RIP - .25, 24.0), (SCOOP - .35, 30.3), (MULCH + .95, 41.75), (A("swap") - .25, CON + .35), (BURNED + .9, BACK + .1), (76.35, 1e9)])
    def tool(objs, spans, loc=(0, -.02, -.3)): g = k.group(objs, loc, "tool"); g.parent = EL; vis([g], spans); return g
    WETS = [(0, OUT), (76.4, 1e9)]; hosem = k.mat("hose", "#3C8A3F", .4, 0, 0, .3); NZ = tool([k.cyl(.034, .34, (0, 0, -.10), brass, .008, 16), k.cyl(.05, .09, (0, 0, -.29), brass, .01, 16), k.cyl(.045, .14, (0, 0, .07), black, .01, 14)], [(0, ROOFFIRE + .08), (76.4, 1e9)]); HTS = []
    for tp_ in (0, 5.1):
        k.s.frame_set(round(k.f(tp_))); bpy.context.view_layer.update(); mi = (EL.matrix_world @ NZ.matrix_basis).inverted(); dh = V((math.sin(RAD(AIM)), -math.cos(RAD(AIM)), 0)); ph = mi.inverted() @ V((0, 0, .1)); gp_ = [ph, ph - dh * .22 - V((0, 0, .06)), ph - dh * .34 - V((0, 0, .45)), V((BXY[0] + .22, BXY[1] - .30, roofz(BXY[1] - .3) + .35)), V((BXY[0] + .30, BXY[1] - .42, roofz(BXY[1] - .42) + .09)), V((BXY[0] + .22, BXY[1] - .52, roofz(BXY[1] - .52) - .02)), V((BXY[0] + .12, BXY[1] - .58, roofz(BXY[1] - .58) - .2))]; HTS.append(k.tube([tuple(mi @ q) for q in gp_], .032, hosem)); HTS[-1].parent = NZ
        NT2 = mi.inverted() @ V((0, 0, -.33)); NTIP = NT2 if tp_ == 0 else NTIP
    vis([HTS[0]], [(0, QUIT - .1), (76.4, 1e9)]); vis([HTS[1]], [(QUIT - .1, ROOFFIRE + .08)]); DRP = [k.tube([(1.6, .73, roofz(.73) + .09), (1.95, .85, roofz(.85) + .09), (2.35, 1.2, roofz(1.2) + .09), (2.95, 1.1, roofz(1.1) + .10)], .032, hosem), k.cyl(.04, .34, (3.1, 1.07, roofz(1.07) + .11), brass, .008, 16)]; DRP[1].rotation_euler = (0, RAD(90), RAD(-12)); vis(DRP, [(ROOFFIRE + .08, OUT + 1.2)])
    tool([k.cyl(.018, .9, (0, 0, -.1), steelg, .004, 10), k.box((.07, .02, .14), (0, 0, -.58), steelg, .004)], [(RIP - .25, 21.5)]); tool([k.box((.1, .22, .09), (0, -.06, -.04), yel, .02), k.cyl(.02, .2, (0, -.06, -.17), dark, .004, 10), k.box((.07, .1, .07), (0, .03, .06), dark, .01)], [(21.5, 24.0)]); tool([k.box((.1, .03, .18), (0, 0, -.12), red, .01), k.cyl(.016, .12, (0, 0, 0), wood, .003, 8)], [(SCOOP - .35, COVER - .9)])
    tool([k.cyl(.009, 1.5, (0, 0, -.62), wood, .002, 8), k.cyl(.036, .075, (0, 0, -1.33), k.mat("marsh", "#F7EBD6", .7), .012, 18)], [(MULCH + .95, A("trick") + .25)]); tool([k.cyl(.02, 1.15, (0, 0, -.25), wood, .004, 10), k.box((.24, .03, .32), (0, 0, -.95), steelg, .012)], [(A("trick") + .25, 40.1)])
    chair = k.group([k.box((.55, .5, .05), (0, 0, .42), red, .02), k.box((.55, .05, .55), (0, .26, .72), red, .02)] + [beams("cl", [((s * .26, -.22, 0), (s * .26, .22, .44), .035) for s in (-1, 1)] + [((s * .26, .22, 0), (s * .26, -.22, .44), .035) for s in (-1, 1)], steelg)], (1.30, -2.80, 0), "chair"); chair.rotation_euler[2] = RAD(140); vis([chair], [(MULCH + .7, A("trick") + .3)])
    LD = [beams("ladder", [((-2.6 + s * .24, -1.75, 0), (-2.6 + s * .24, -.92, 3.1), .06) for s in (-1, 1)] + [((-2.84, -1.75 + .83 * q / 10, 3.1 * q / 10), (-2.36, -1.75 + .83 * q / 10, 3.1 * q / 10), .045) for q in range(1, 10)], k.mat("alu", "#C9CED2", .3, .8), .006)]; vis(LD, [(SCOOP - .4, 30.35)])
    # hose over the eave to the faucet, and the jet
    HS = [k.tube([(BXY[0] + .27, BXY[1] - .45, roofz(BXY[1] - .45) + .02), (BXY[0] + .20, BXY[1] - .50, roofz(BXY[1] - .50) + .08), (1.72, .77, roofz(.77) + .085), (1.40, .62, roofz(.62) + .085), (1.30, .40, roofz(.40) + .085), (1.50, .12, roofz(.12) + .085), (2.0, -.15, roofz(-.15) + .085), (2.5, -.5, roofz(-.5) + .10), (2.85, -.86, 2.5), (2.9, -.55, 1.6), (2.95, -.25, .9), (2.95, -.14, .62)], .032, hosem), k.cyl(.03, .14, (2.95, -.1, .66), brass, .005, 12)]; vis(HS, WETS); k.model("garden_hose_wall_mounted_01", (.35, -.08, .95), 0, 1.2)
    jw = x.runwater("jet", (.45, .72, .82), (.95, .98, 1), .78, (3.0, 3.0, 1.2), (-7, -5, -2), 3.2); d_ = V((math.sin(RAD(AIM)), -math.cos(RAD(AIM)), 0)); tip = NTIP; JT = x.empty("jet", tip)
    arc = lambda L_, h_: [tuple(d_ * L_ * u + V((0, 0, h_ * 4 * u * (1 - u) * .9 + .3 * u))) for u in [i / 12 for i in range(13)]]; full = [k.tube(arc(8.5, 1.5), .050, jw), k.tube(arc(8.2, 1.7), .024, jw), k.tube(arc(8.7, 1.25), .020, jw)]; x.par(full, JT); vis(full, [(0, QUIT - .55), (76.75, 1e9)]); weak = [k.tube([tuple(d_ * L_ * u + V((0, 0, -h_ * u * u))) for u in [i / 8 for i in range(9)]], .032, jw) for L_, h_ in ((3.2, 1.0), (1.5, 1.1), (.55, .9))]; x.par(weak, JT); [vis([o], [(QUIT - .55 + i * .18, QUIT - .37 + i * .18)]) for i, o in enumerate(weak)]
    TPE = x.empty("tip", (0, 0, -.33)); TPE.parent = NZ; cl = JT.constraints.new("COPY_LOCATION"); cl.target = TPE; bake(JT, "rotation_euler", lambda t: (0, 0, RAD(5) * math.sin(w(40) * t))); dropm = k.mat("dropw", "#CFEAF2", .06, 0, 0, .9, .25)
    for i in range(70 if LITE else 200):
        for a_, b_ in ((-.5, QUIT - .5), (76.7, END + .5)):
            t = a_ + (b_ - a_) * R.random(); u = U(.08, .95); o = k.ball(.02 * U(.6, 1.9), (0, 0, 0), dropm); p = V(arc(8.5, 1.5)[int(u * 12)]) + tip; x.throw(o, t, tuple(p), (d_.x * 5 + U(-.9, .9), d_.y * 5 + U(-.9, .9), U(-1, 2.2)), -30, (0, 0, 0), .5); vis([o], [(max(0, t), min(t + .45, END + 1))])
    for i in range(5): t = QUIT + .16 + i * .16; o = k.ball(.026, (0, 0, 0), dropm, (1, 1, 1.5)); x.throw(o, t, tuple(NT2 + V((0, 0, .02))), (0, 0, 0), roofz(tip.y) + .05, (0, 0, 0), .5, bounce=.15); vis([o], [(t, t + .5)])
    for i in range(6): smoke(-.3 + i * .35, 4.4, tuple(tip + d_ * 8.5 + V((0, 0, .2))), 1.1, .9, 2.0, whites, .55, .8)

    # ================================================================ camera
    runner = lambda t: V((run(t)[0], run(t)[1], .9)) if t < OUT + 1.3 else V((-10.4, -5.5 - 9 * (t - OUT - 1.3) ** 1.4, 1.0)); spark = lambda t: V((FX(t) - .5, 1, 1.55))
    k.fly([
        (0, (3.5, -.95, 4.15), (2.15, 1.75, 5.0), 24, "cut", 25), (.55, (4.3, -3.4, 4.5), (1.8, 2.4, 5.1), 24, 1.1, 20), (1.75, (-5.0, -12.0, 5.2), (.6, 6, 4.4), 24, 1.3), (3.45, (4.3, -.1, 4.3), (2.5, 1.8, 4.9), 26, 1.1), (4.95, (4.9, -4.0, 5.4), (1.5, 2.4, 4.7), 24, 1.1), (6.1, (.2, -4.9, 3.7), (1.4, 1.6, 4.5), 24, 1.0), (7.05, (-4.6, -11.5, 1.9), runner, 24, 1.1),
        (8.45, (1.5, -13.5, 3.0), (-1.6, 0, 2.2), 24, 1.3), (10.2, (10, -30, 15), (0, 8, 5.5), 24, 1.4), (12.1, (11.5, -8.0, 3.6), (4.5, 15, 5.2), 24, 1.3), (13.3, tuple(EP(14.35) + V((.20, -.30, -.07))), EP, 26, 1.0), (15.75, (3.4, -9.6, 2.3), (.1, -5.3, .6), 25, 1.45), (18.05, (-1.6, -10.4, 3.9), (.2, -5.2, .5), 25, 1.1),
        (19.45, (-.4, -4.9, 5.4), (-2.4, 1.8, 4.1), 24, 1.1), (21.25, (5.8, -6.8, 6.6), (.4, 1.4, 3.7), 24, 1.2), (23.35, (5.3, -2.9, 3.9), (2.3, -.4, 2.8), 25, 1.2), (25.1, (2.7, -1.75, 3.15), (1.5, -.66, 2.5), 26, 1.1), (27.0, (.2, -5.2, 3.1), (-2.5, -.5, 2.6), 25, 1.2), (28.4, (4.2, -2.6, 3.5), (1.3, -.6, 2.5), 25, 1.2), (30.15, (4.5, -3.3, 1.15), (3.0, -.4, .55), 25, 1.3), (32.2, (4.4, -6.3, 1.25), (2.35, -1.3, 1.05), 24, 1.2), (34.5, (.1, -5.3, 1.2), (2.45, -1.0, 1.25), 24, 1.2),
        (36.5, (7.1, -5.6, 2.2), (4.1, -1.2, .6), 24, 1.2), (38.6, (3.0, -4.1, 2.4), (4.0, -1.0, .15), 25, 1.1), (40.1, (7.2, -4.9, 2.0), (2.6, -.8, .3), 24, 1.1), (41.5, (7.6, -10.2, 9.4), (1.1, 1.5, .7), 24, 1.3), (43.3, (3.9, -2.5, 1.0), (3.15, -.78, .08), 27, 1.3), (45.35, (12.2, -2.2, 4.9), (6.7, 3.6, 3.6), 24, 1.3), (46.85, (9.0, 2.1, 4.25), (6.55, 4, 3.8), 26, 1.1), (47.95, (4.8, -10.2, 7.6), (.7, 2.4, 3.9), 24, 1.2), (49.5, (2.4, -8.6, 4.2), (.6, 1.4, 3.3), 24, 1.1), (50.85, (9.5, 1.5, 4.5), (6.6, 4, 3.8), 26, 1.2),
        (52.45, (13.5, -4.6, 2.3), (12.0, 1, 1.0), 24, 1.2), (54.45, tuple(spark(55.55) + V((-1.0, -3.3, .7))), spark, 25, 1.1), (56.9, (8.9, -5.6, 2.3), (7.8, 1, 1.25), 24, 1.2), (58.9, (9.7, -3.6, 1.6), (7.7, 1, 1.05), 25, 1.0), (60.25, (7.0, -15.0, 5.6), (.2, 2.0, 2.3), 24, 1.4), (62.3, (5.2, -10.2, 1.9), (.7, 1.5, 2.7), 24, 1.3),
        (64.25, (-2.6, -13.5, 3.3), (.7, 1, 3.0), 24, 1.4), (66.7, (5.6, -7.2, 4.9), (1.8, .2, 1.9), 24, 1.2), (68.85, (13, -56, 44), (0, -9, 0), 24, 1.5), (70.95, (-2.2, -12.0, 2.7), (-2.5, 0, 2.1), 24, 1.5), (72.65, (4.1, -3.8, 1.1), (2.85, -1.55, .2), 25, 1.2), (73.9, (3.2, -2.95, .50), (2.78, -1.95, .22), 24, 1.1), (75.15, (4.9, -8.6, 4.3), (1.2, 1.0, 3.3), 24, 1.1)])
