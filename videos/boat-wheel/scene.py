"""Boat wheel (Falkirk Wheel). A hillside seen from the side: low canal on the left (z = 0), high canal on the hill at the right (z = TOP).
Cut face at y = 0; the canal runs behind it, y 0 to CW. The land in front (y < 0) is hidden in section shots, on hard cuts."""
import bpy, functools, math, random
from mathutils import Vector, noise
from extras import Extras, RAD

TOP, CW, DP = 24.0, 7.0, 1.7                 # height of the hill canal, canal width, water depth
SX0, SX1, NL = 4.0, 92.0, 11                 # stairs of locks between these x, number of locks
WX, WZ, ARM = -4.0, 12.3, 11.7               # wheel centre (x, z) and arm length
WY = 11.0                                    # middle of the wheel along y: it turns in front of the hill in the xz plane
STEP = TOP / NL; LEN = (SX1 - SX0) / NL; RX = SX1 + 14   # RX = Roman wall
def soft(u, w): return 0 if u < -w else u if u > w else (u + w) ** 2 / (4 * w)
def slope(x): return TOP / (SX1 - SX0) * (soft(x - SX0, 3) - soft(x - SX1, 3))


def build(k):
    x = Extras(k); A, R, END = functools.lru_cache(None)(k.at), x.R, x.END; vis, flash, boxes, beams, ease, track = x.vis, x.flash, x.boxes, x.beams, x.ease, x.track
    # ------------------------------------------------------------ the important moments
    LK = A("So", 2) - .06                       # steps and the first lock (section)
    EL = A("But", 2) - .06                   # eleven locks
    TB = A("So", 5) - .06                    # bathtub
    WH = A("Here's") - .06                   # the wheel
    FL0, FL1 = A("floating") - .18, A("Now", 3) - .06
    ST = A("But", 3) - .06; GE = A("So", 7) - .06; RO = A("Only", 2) - .06; HERO = A("Congrats") - .06
    SECT = [(LK, EL), (RO + .0, HERO)]; FRONT = [(0, LK), (EL, RO), (HERO, 1e9)]
    def cut(spans, a, b=1e9): return [(max(s, a), min(e, b)) for s, e in spans if min(e, b) > max(s, a)]
    k.sky(elev=46, azim=-48, turn=150); x.weather([])

    # ------------------------------------------------------------ materials
    conc = k.tex("brushed_concrete", 3.4, tint=(1.75, 1.72, 1.64), bump=.6, spec=.25, sat=.5); stonew = x.island(k.tex("brushed_concrete", 2.4, tint=(1.35, 1.2, 1.0), bump=1.0, spec=.15, sat=.7).copy(), .72, 1.18); roman = x.island(k.tex("brushed_concrete", 1.9, tint=(1.6, 1.32, .98), bump=1.2, spec=.1, sat=.85).copy(), .7, 1.2)
    white, dark, steel, chrome, ink = k.mat("white", "#EFEEE8", .4, 0, 0, .3), k.mat("darkm", "#22262B", .5), k.mat("steel", "#A7AEB4", .32, .9), k.mat("chrome", "#E3E7EA", .08, 1), k.mat("ink", "#23211F", .6); wood = k.tex("wood_planks", 1.6, tint=(1.6, 1.3, 1.0)); gatem = k.mat("gatem", "#2A2C2E", .55, 0, 0, .15, 0, .15, 20); gatew = k.mat("gatew", "#F0EEE6", .5)
    red, green, cream, brass, blackm = k.mat("boatred", "#B3201C", .3, 0, 0, .6), k.mat("boatgreen", "#1F6B45", .3, 0, 0, .6), k.mat("cream", "#F1E3BE", .4, 0, 0, .4), k.mat("brass", "#D9A441", .2, 1), k.mat("hull", "#1E2226", .4, 0, 0, .4); glass = k.mat("glass", "#2C3E48", .05, .1, 0, .9); wheelm = k.mat("wheelm", "#8FA3B2", .34, .55, 0, .3); wheel2 = k.mat("wheel2", "#C9D3DA", .3, .5, 0, .3)
    grassm = x.patchy(x.twoscale(k.tex("leafy_grass", 6.0, tint=(.46, .98, .34), bump=.9, spec=.08, sat=1.05).copy(), .31), .03, .68, 1.18); soilm = x.soil(((-16, (.44, .37, .32)), (-6, (.54, .45, .37)), (4, (.62, .5, .4)), (14, (.6, .48, .38)), (27, (.52, .42, .34))), 2.5, 8.0, .7, -16, 28)
    clay = k.mat("clay", "#6B5644", .9, 0, 0, 0, 0, .4, 8); foam = k.mat("foam", "#F4FBFC", .6, 0, 0, 0, .15); wfall = x.runwater("wfall", (.10, .40, .50), (.88, .97, 1.0), .9, (.28, 1.6, .28), (3.2, 0, 1.2), 1.7); spill = x.runwater("spill", (.12, .45, .6), (.8, .95, 1.0), .82, (2, 2, .6), (0, 0, 5), 1.6)
    WCOL = "#3F8F98"; rulea = k.mat("rulea", "#F2C41C", .45)

    # ------------------------------------------------------------ land: grid with the canal corridor cut out
    def side_(y): return 1.6 * noise.noise(Vector((y * .05, 1, 1))) if abs(y) > 14 else 0
    def land(a, b):
        u = max(0, b - CW - 8) if b > 0 else max(0, -b - 9); w = ease(u / 40); n = 7 * noise.noise(Vector((a * .013, b * .013, 2))) + 1.5 * noise.noise(Vector((a * .05, b * .05, 7)))
        z = slope(a) + w * n
        if b > CW and a < 22: basin = ease((24 - b) / 6) * ease((14 - a) / 8); z = z * (1 - basin) - .0 * basin
        return z
    fx = [-420, -340, -270, -210, -165, -130, -105, -85, -70, -58, -48, -40] + [-34 + i * 2 for i in range(75)] + [120, 126, 133, 142, 152, 160, 185, 215, 250, 300, 360, 420]
    yb, yf = [CW, 8, 9, 10, 11, 12, 13, 14, 15.5, 17, 19, 21, 24, 27, 31, 36, 42, 50, 60, 72, 86, 104, 126, 152, 185, 225, 280, 340, 420], [-420, -330, -260, -200, -155, -120, -92, -72, -56, -44, -35, -28, -22, -17, -13, -10, -7, -5, -3, -1.6, 0]
    BX0, BX1, BY0, BY1 = -36.0, 6.0, CW, 19.0      # round basin area under the wheel, cut out later
    WHEEL = WH
    backA = x.grid("landback", fx, yb, land, grassm); vis([backA], [(0, WHEEL)]); hole = lambda a, b: BX0 < a < BX1 and BY0 < b < BY1
    fx2 = sorted(set(fx + [BX0, BX1])); yb2 = sorted(set(yb)); backB = x.grid("landback2", fx2, yb2, land, grassm, hole); vis([backB], [(WHEEL, 1e9)])
    front = x.grid("landfront", fx, yf, land, grassm); vis([front], FRONT)
    x.hills(430, 120, "#4F7347", 3, base=46, step=20, rough=.004); x.hills(700, 230, "#6E8C9C", 4, base=80, step=26, rough=.003)

    # ------------------------------------------------------------ corridor y 0..CW: soil body with a changing canal bed
    XS = [-60 + i * 1.0 for i in range(0, 226)]
    def body(name, bed, a, b, xs=XS, liner=True):
        o = [x.strip(name, xs, bed, -16, 0.0, CW, soilm, clay)]; vis(o, [(a, b)]); return o
    natural = lambda q: slope(q); bedslope = lambda q: slope(q) - DP - .25
    def lvl(i): return i * STEP                                  # water level of step i (0 = low canal, NL = top canal)
    LX = [SX0 + i * LEN for i in range(NL + 1)]
    # shot 1: the channel digs itself up the hill
    DG0, DG1 = .55, A("hill") + .12; grass0 = x.strip("uncut", XS, natural, -16, 0.0, CW, soilm, grassm); vis([grass0], [(0, DG1 + .05)])
    def rev(o, keys, less=False):
        g_ = bpy.data.node_groups.new("rev", "GeometryNodeTree"); n, l = g_.nodes, g_.links; g_.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g_.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); i, out, pos, sep, c, dele, val = (n.new(q) for q in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeInputPosition", "ShaderNodeSeparateXYZ", "FunctionNodeCompare", "GeometryNodeDeleteGeometry", "ShaderNodeValue")); dele.domain = "FACE"; c.operation = "LESS_THAN" if less else "GREATER_THAN"
        l.new(pos.outputs[0], sep.inputs[0]); l.new(sep.outputs[0], c.inputs[0]); l.new(val.outputs[0], c.inputs[1]); l.new(i.outputs[0], dele.inputs[0]); l.new(c.outputs[0], dele.inputs[1]); l.new(dele.outputs[0], out.inputs[0]); m = o.modifiers.new("rev", "NODES"); m.node_group = g_
        for t, w in keys: k.key(val.outputs[0], "default_value", t, w, "LINEAR")
    rev(grass0, ((0, -10), (DG0, -10), (DG1, 166)), True); body("dug", bedslope, 0, LK)
    # banks: stone edging along both sides of the sloping canal
    def edging(h, y, xs, m=None): return x.strip("edging", xs, lambda q: h(q) + .14, lambda q: h(q) - .5, y - .28, y + .28, m or stonew)
    for y, sp in ((0.0, [(0, LK)]), (CW, [(0, LK)])): o = edging(natural, y, XS); vis([o], sp); rev(o, ((0, -10), (DG0 + .1, -10), (DG1 + .1, 166)))
    sideback = x.strip("sideback", XS, natural, lambda q: slope(q) - DP - .3, CW - .02, CW + .3, clay); clod = x.stones("clod", .22, [clay], 5, True)
    for i in range(90):
        t = DG0 + (DG1 - DG0) * i / 90; q = -10 + 116 * i / 90; e = x.inst(clod, (0, 0, 0), 0, R.uniform(.6, 2.0)); x.throw(e, t, (q, R.uniform(1, CW - 1), slope(q)), (R.uniform(-7, 2), R.uniform(-5, 7), R.uniform(5, 12)), lambda a, b: slope(a), life=1.5); vis([e], [(t, t + 1.4)])
    for i in range(9): t = DG0 + (DG1 - DG0) * i / 9; q = -10 + 116 * i / 9; k.dust(t, (q, 2, slope(q)), 4.5); (k.sound("dirt", t, 0) if i % 2 == 0 else None)
    flash(clay, A("canal") + .05, A("canal") + .45)

    # ------------------------------------------------------------ water
    def pool(a, b, z, depth=DP, y0=.02, y1=CW - .02, color=WCOL): return k.water((a, b), (y0, y1), z, depth, color=color, waves=.22, scale=.9, tint=.5)
    low1, top1 = pool(-60, SX0 + 1.0, -.35), pool(SX1 + .5, 165, TOP - .35); vis([low1], [(0, WHEEL)]); vis([top1], [(A("hill"), RO), (HERO, 1e9)]); top2 = pool(SX1 + 45.6, 165, TOP - .35); vis([top2], [(RO, HERO)])
    flat = [SX0 - 4 + i * 1.0 for i in range(int(SX1 - SX0) + 9)]; rush = x.strip("rush", flat, lambda q: slope(q) - 1.05 + .16 * math.sin(q * 2.1) + .1 * math.sin(q * 5.3), lambda q: slope(q) - DP - .2, .02, CW - .02, wfall); vis([rush], [(A("water") - .1, LK)]); rev(rush, ((A("water") - .1, 96), (A("downhill") - .1, 0)), True)
    fo = bpy.data.collections.new("foamc"); k.lib.children.link(fo); [k.ball(r_, (0, 0, 0), foam) for r_ in ()]
    for i, r_ in enumerate((.035, .055, .08)): b_ = k.ball(r_, (0, 0, 0), foam); k.s.collection.objects.unlink(b_); fo.objects.link(b_)
    def froth(a, b, z, y0, y1, n, t0, t1, size=1.0, jump=1.2):
        """Restless foam balls where water lands."""
        for i in range(n):
            e = x.inst(fo, (0, 0, 0), 0, R.uniform(.5, 1.5) * size); p = (R.uniform(a, b), R.uniform(y0, y1), z); ph = R.uniform(0, .5); vis([e], [(t0, t1)]); t = t0 - ph
            while t < t1: k.key(e, "location", max(0, t), (p[0], p[1], p[2] - .2), "QUAD", "EASE_OUT"); k.key(e, "location", max(0, t + .24), (p[0] + R.uniform(-.5, .2), p[1], p[2] + jump * R.uniform(.2, 1)), "QUAD", "EASE_IN"); t += .5
    froth(-4, 6, -.4, .3, CW - .3, 170, A("downhill") + .1, LK, 1.7, 1.8); froth(20, 60, 0, 1, 6, 0, 0, 0)
    for i in range(120):  # white caps racing down the slope
        e = x.inst(fo, (0, 0, 0), 0, R.uniform(.6, 1.5)); y = R.uniform(.6, CW - .6); t0 = A("runs") + R.uniform(-.2, 2.6); T_ = R.uniform(1.1, 1.6); vis([e], [(t0, min(LK, t0 + T_))])
        for j in range(12): u = j / 11; q = SX1 + 1 - (SX1 - SX0) * u ** 1.3; k.key(e, "location", t0 + T_ * u, (q, y + .2 * math.sin(j), slope(q) - .85), "LINEAR")
    k.sound("splash", A("water"), 0); k.sound("splash", A("downhill"), 2); k.sound("splash", A("waterfall"), 2)
    flash(wfall, A("waterfall"), A("waterfall", end=True))

    # ------------------------------------------------------------ the boat
    def boat(name):
        """Narrowboat, 13 m long, bow to +x. z = 0 is the water line."""
        L = 7.0; hull = []; v, f = [], []; N = 26; prof = lambda u: 1.0 * min(1, max(0, 1 - ((u - .82) / .18) ** 2) ** .5 if u > .82 else 1) * (1 if u > .06 else .75 + u * 4)
        for i in range(N + 1):
            u = i / N; a = -L / 2 + L * u; w = max(.03, prof(u)); s = .28 * max(0, (u - .78) / .22) ** 2 + .12 * max(0, (.12 - u) / .12); v += [(a, -w * .8, -.62), (a, -w, .1), (a, -w * 1.04, .52 + s), (a, w * 1.04, .52 + s), (a, w, .1), (a, w * .8, -.62)]
        for i in range(N):
            for j in range(6): p, q = i * 6 + j, i * 6 + (j + 1) % 6; f.append((p, p + 6, q + 6, q))
        f += [tuple(range(6)), tuple(N * 6 + j for j in range(5, -1, -1))]; h_ = k.add("hull", v, f, blackm); o = [h_]
        band = x.strip("band", [-L / 2 + .3 + i * .5 for i in range(13)], .5, .32, -1.055, 1.055, red); o += [band, x.side("cabin", [(-1.95, .45), (2.15, .45), (2.0, 1.42), (-1.85, 1.42)], -.82, .82, green, .05), k.box((4.15, 1.82, .09), (.08, 0, 1.46), red, .03), boxes("panel", [((q * 1.3 + .1, s * .835, .98), (1.1, .02, .62)) for q in (-1, 0, 1) for s in (-1, 1)], red, .01)]
        o += [boxes("roofline", [((.1, s * .84, 1.4), (3.95, .03, .06)) for s in (-1, 1)] + [((.1, s * .84, .5), (3.95, .03, .05)) for s in (-1, 1)], cream)]
        for q in (-1.2, 1.4):
            for s in (-1, 1): a = k.cyl(.21, .05, (q, s * .85, 1.0), brass, .01, 28); a.rotation_euler[0] = math.pi / 2; b = k.cyl(.165, .06, (q, s * .852, 1.0), glass, .005, 28); b.rotation_euler[0] = math.pi / 2; o += [a, b]
        o += [k.cyl(.075, .62, (1.5, .35, 1.8), blackm, .01, 20), k.cyl(.095, .06, (1.5, .35, 2.06), brass, .01, 20), k.box((1.3, 1.6, .06), (-2.65, 0, .3), wood, .01), k.box((.7, 1.3, .06), (2.45, 0, .42), wood, .01), k.tube([(-3.55, 0, .3), (-3.5, 0, .95), (-3.3, 0, 1.05), (-2.75, 0, 1.02)], .03, brass), k.box((.5, .06, .85), (-3.72, 0, -.1), blackm, .02), k.tube([(3.2, 0, .8), (3.38, 0, .72), (3.46, 0, .5), (3.4, 0, .3)], .07, cream)]
        for q in (-.9, -.2, .5): pt = k.cyl(.13, .2, (q, -.45, 1.6), k.mat("potm", ("#C65A32", "#2F6FA8")[q > -1], .5), .01, 20); o.append(pt); o += [k.ball(.045, (q + .07 * math.cos(a), -.45 + .07 * math.sin(a), 1.76 + .03 * (a % 2)), k.mat(f"fl{int(a) % 3}", ("#E8447A", "#F6D13B", "#F4F1EA")[int(a) % 3], .5)) for a in (0, 1.05, 2.1, 3.15, 4.2, 5.25)]
        ring = k.tube([(.24 * math.cos(a / 16 * math.tau), .24 * math.sin(a / 16 * math.tau), 0) for a in range(17)], .05, k.mat("lifer", "#F0641E", .5)); ring.location = (-1.4, .3, 1.56); o.append(ring); t_ = k.text("SCENIC ROUTE", .17, (.1, -.862, .97), cream); o.append(t_); g_ = x.empty(name); x.par(o, g_); return g_
    B = boat("boat")

    # ------------------------------------------------------------ first lock, close up in the section
    CX0, CX1 = LX[1], LX[2]; w0, w1 = lvl(1), lvl(2)                           # chamber between gate 1 and gate 2
    def bedstep(q):
        i = max(0, min(NL, math.floor((q - SX0) / LEN + 1e-6))) if q >= SX0 else 0
        return lvl(max(0, i)) - DP - .35 if q >= SX0 else -DP - .35
    SXS = sorted(set([-60 + i * 2.0 for i in range(31)] + [q + d for q in LX for d in (-.01, .01)] + [SX1 + 2 + i * 3.0 for i in range(24)] + [SX0 - 1]))
    WT, BC0 = A("steps") + .3, A("chamber") - .32                       # water comes in, boat drops in
    for i in range(NL):  # wedges of soil above each step are lifted out, one after the other
        t = A("cut") + .05 + min(i, 3) * .36; m_ = [LX[i] + LEN * j / 8 for j in range(9)]; w_ = x.side("wedge", [(LX[i] + .02, lvl(i) - DP - .36), (LX[i + 1] - .02, lvl(i) - DP - .36)] + [(min(q, LX[i + 1] - .02), max(lvl(i) - DP - .34, bedslope(q))) for q in m_[::-1]], -.02, CW - .02, soilm); vis([w_], [(LK, t + .34)]); k.key(w_, "location", t, (0, 0, 0), "QUAD", "EASE_IN"); k.key(w_, "location", t + .34, (0, 0, 15))
        if i < 3:
            k.dust(t + .05, (LX[i] + LEN * .7, -.4, lvl(i) - .6), 2.4); k.sound("dirt", t, 0); k.sound("thud", t, -2)
            for j in range(14): e = x.inst(clod, (0, 0, 0), 0, R.uniform(.5, 1.5)); x.throw(e, t + .04, (LX[i] + LEN * R.uniform(.3, 1), R.uniform(0, 4), lvl(i) - .5), (R.uniform(-4, 4), R.uniform(-4, 1), R.uniform(3, 8)), lvl(i) - DP - .3, life=1.1); vis([e], [(t + .04, t + 1.1)])
    body("stairs", bedstep, LK, 1e9, SXS)                               # the locks stay, the wheel later stands beside them
    topline = lambda q: slope(q) if q < SX0 or q > SX1 else max(slope(q), bedstep(q) + DP + .35 + .55)
    wl0 = [x.strip("lockwall", SXS, lambda q: bedstep(q) + DP + .9, lambda q: bedstep(q) - 1.2, CW - .07, CW + .7, stonew)]; vis(wl0, [(LK, 1e9)]); cop = x.strip("coping", SXS, lambda q: bedstep(q) + DP + 1.02, lambda q: bedstep(q) + DP + .82, CW - .1, CW + .9, conc); vis([cop], [(LK, 1e9)])
    wf0 = [x.strip("lockwallf", SXS, lambda q: bedstep(q) + DP + .9, lambda q: bedstep(q) - 1.2, -.7, 0, stonew), x.strip("copingf", SXS, lambda q: bedstep(q) + DP + 1.02, lambda q: bedstep(q) + DP + .82, -.9, .1, conc)]; vis(wf0, cut(FRONT, EL)); k.sound("rock", LK + .3, 2); k.sound("dirt", A("cut"))
    def gate(q, z0, h, name="gate"):
        """Pair of mitre gates with white balance beams; swings about the walls."""
        g_ = x.empty(name, (q, 0, z0)); lv = []
        for s in (0, 1):
            y0 = 0.0 if s == 0 else CW; hinge = x.empty("hinge", (0, y0, 0), g_); d = 1 if s == 0 else -1; L = CW / 2 + .12; o = [k.box((.26, L, h), (0, d * L / 2, h / 2), gatem, .02), boxes("bat", [((.15, d * L / 2, h * (j + .5) / 5), (.08, L - .1, .16)) for j in range(5)] + [((-.15, d * L / 2, h * (j + .5) / 5), (.08, L - .1, .16)) for j in range(5)], gatem, .01), k.box((.3, .3, h + .5), (0, d * .1, h / 2 + .2), gatem, .02), k.box((.34, L + 2.6, .34), (0, d * (L / 2 - 1.3), h + .55), gatem, .03), k.box((.36, .7, .36), (0, -d * 2.4, h + .55), gatew, .02)]
            x.par(o, hinge); lv.append((hinge, d))
        return g_, lv
    def swing(lv, keys, inwards=1):
        for hinge, d in lv:
            for t, a in keys: k.key(hinge, "rotation_euler", t, (0, 0, RAD(a) * -d * inwards), "SINE")
    GH = STEP + DP + .75; gates = []; shut = 18
    t2 = A("gates"); TE = A("eleven")
    for i in range(NL + 1):
        g_, lv = gate(LX[i], (lvl(i - 1) if i else 0) - DP - .3 if i else -DP - .3, GH if i else DP + .7 + .0); gates.append((g_, lv)); swing(lv, ((0, shut),), 1)
        if i in (1, 2): t = t2 - .32 if i == 1 else t2; vis([g_], [(t - .3, 1e9)]); x.fall(g_, t, 9); k.sound("thud", t, 1); k.sound("wood", t); k.dust(t, (LX[i], -.2, lvl(i - 1) + 1), 1.6)
        else: t = EL + .25 + (TE - EL - .25) * i / NL; vis([g_], [(t - .3, 1e9)]); x.fall(g_, t, 14); (k.sound("thud", t, -1), k.sound("wood", t, -2)); k.dust(t, (LX[i], -1, lvl(max(0, i - 1)) + 1.5), 2.2, n=6)
    flash(gatem, t2, t2 + .4); flash(gatem, A("lock"), A("lock") + .35); flash(gatem, TE, TE + .5)
    # water levels: chamber 1 is the working one
    RI0, RI1 = A("rises") - .35, A("boat") - .05
    pools = []
    for i in range(NL):
        w_ = pool(LX[i] + .05, LX[i + 1] - .05, lvl(i) - .0 - .35 + .0, DP); pools.append(w_)
        if i == 1:
            k.move(w_, [(0, (0, 0, 0)), (RI0, (0, 0, 0)), (RI1, (0, 0, STEP))], interp="SINE"); extra = k.water((LX[1] + .05, LX[2] - .05), (.02, CW - .02), lvl(1) - .36, .1, color=WCOL, tint=.5); bpy.data.objects.remove(extra); vis([w_], [(WT, EL)]); w2 = pool(LX[1] + .05, LX[2] - .05, lvl(1) - .35); vis([w2], [(EL, 1e9)])
            deep = k.water((LX[1] + .05, LX[2] - .05), (.02, CW - .02), 0, 1, color=WCOL, tint=.5); k.move(deep, [(0, (1, 1, .02)), (RI0, (1, 1, .02)), (RI1, (1, 1, STEP))], "scale", "SINE"); k.move(deep, [(0, (0, 0, lvl(1) - .35 - DP + .02)), (RI0, (0, 0, lvl(1) - .35 - DP + .02)), (RI1, (0, 0, lvl(1) - .35 - DP + STEP))], interp="SINE"); vis([deep], [(RI0, EL)])
        else: vis([w_], [(WT, 1e9)])
    k.sound("splash", RI0 + .1, 1); k.sound("splash", RI0 + .7, -2); jets = [k.tube([(LX[2] - .1, y, lvl(1) + .4), (LX[2] - .7, y, lvl(1) + .35), (LX[2] - 1.4, y, lvl(1) - .1), (LX[2] - 1.7, y, lvl(1) - .9)], .16, spill) for y in (.6, 1.5, 5.4)]; vis(jets, [(RI0, RI1 - .1)]); froth(LX[2] - 2.6, LX[2] - 1.0, lvl(1) - .1, .1, 5, 26, RI0, RI1 - .1, .8, .7)
    nm = x.rule(STEP, (LX[1] - .7, -.25, lvl(1) - .35), "z", .2, STEP / 4); vis([nm], [(RI0, EL)]); x.fall(nm, RI0 + .3, 5); k.sound("wood", RI0 + .3, -3)

    # ------------------------------------------------------------ a day for the trip: the sun races, the boat creeps
    DY0, DY1 = A("trip") - .25, A("day", end=True) + .1; sun = k.sun; s0 = tuple(sun.rotation_euler)
    for t, el, az, en, col in ((DY0 - .05, 46, -48, 4.2, (1, .88, .72)), (DY0 + .1, 14, -100, 2.6, (1, .62, .34)), ((DY0 + DY1) / 2, 68, -20, 4.6, (1, .93, .82)), (DY1 - .12, 9, 74, 2.2, (1, .5, .22)), (DY1 + .15, 46, -48, 4.2, (1, .88, .72))): k.key(sun, "rotation_euler", t, (RAD(90 - el), 0, RAD(az)), "SINE"); k.key(sun.data, "energy", t, en, "SINE"); k.key(sun.data, "color", t, col, "SINE")
    for t, c in ((DY0 - .05, (1, 1, 1, 1)), (DY0 + .1, (1.15, .82, .62, 1)), ((DY0 + DY1) / 2, (1, 1, 1, 1)), (DY1 - .12, (1.2, .72, .5, 1)), (DY1 + .15, (1, 1, 1, 1))): k.key(x.skytint, "default_value", t, c, "SINE")
    clock = k.group([k.cyl(1.9, .3, (0, 0, 0), blackm, .05, 64), k.cyl(1.75, .32, (0, 0, 0), cream, .02, 64)], (0, 0, 0), "clockf"); clock.rotation_euler[0] = math.pi / 2; ck = x.empty("clock", (LX[2] + 6.4, -2.6, 11.6)); ck.scale = (1.5,) * 3; clock.parent = ck; x.par([boxes("ticks", [((1.5 * math.sin(i / 12 * math.tau), -.18, 1.5 * math.cos(i / 12 * math.tau)), (.12, .03, .3 if i % 3 == 0 else .14)) for i in range(12)], ink), k.box((.18, .2, 7.0), (0, .1, -5.2), blackm, .03)], ck)
    hands = []
    for L, w_, turns in ((1.25, .11, 9), (.85, .16, .75)): h_ = x.empty("hand", (0, -.2, 0), ck); x.par([k.box((w_, .04, L), (0, 0, L / 2 - .1), ink, .01)], h_); k.key(h_, "rotation_euler", DY0, (0, 0, 0), "LINEAR"); k.key(h_, "rotation_euler", DY1, (0, turns * math.tau, 0), "LINEAR")
    vis([ck], [(DY0 - .3, A("thirty-five") - .1)]); x.fall(ck, DY0, 12); k.sound("thud", DY0); flash(cream, A("day"), A("day") + .4)
    b11 = x.sign("11", 9, 7, (LX[5] + 1, -5.0, slope(LX[5])), -8, 5.4, 1.5); vis([b11], [(TE - .3, A("hundred") - .3)]); x.fall(b11, TE, 12); k.sound("impact", TE, 1); bt = x.sign("3,500 TONS\nOF WATER", 14.5, 6.6, (LX[5] - 2, -5.0, slope(LX[5]) - .6), -8, 2.15, 1.6); t = A("thirty-five"); vis([bt], [(t - .3, TB)]); x.fall(bt, t, 14); k.sound("impact", t); k.dust(t, (LX[5], -4, slope(LX[5])), 3); flash(k.mats["board"], t, A("tons", end=True))
    cas = []
    for i in range(NL):  # water tumbling from step to step while the locks empty
        c_ = k.tube([(LX[i] + .2, CW / 2, lvl(i) + .2), (LX[i] - .5, CW / 2, lvl(i) + .1), (LX[i] - 1.1, CW / 2, lvl(i) - .8), (LX[i] - 1.3, CW / 2, lvl(i) - 1.9)], .55, spill) if i else k.tube([(LX[0] + .2, 3, -.1), (LX[0] - .8, 3, -.3)], .4, spill); c_.scale = (1, 2.4, 1); c_.location.y = -CW / 2 * 1.4; cas.append(c_)
    vis(cas, [(A("thirty-five") - .2, TB)]); k.sound("splash", A("thirty-five"), 2); k.sound("splash", A("tons") - .3, 1); k.move(top1, [(0, (0, 0, 0)), (A("thirty-five") - .2, (0, 0, 0)), (TB, (0, 0, -1.1)), (TB + .1, (0, 0, 0))], interp="SINE")

    # ------------------------------------------------------------ bathtub on a crane
    def bath():
        v, f = [], []; S = 64; Lx, Ly = 4.9, 1.95; prof = [(.62, -1.35), (.84, -1.25), (.93, -.6), (1.0, .55), (1.045, .68), (1.03, .76), (.985, .72), (.95, .5), (.88, -.6), (.8, -1.08), (.5, -1.15)]
        for r_, z in prof:
            for i in range(S): a = i / S * math.tau; c, s = math.cos(a), math.sin(a); e = .55; v.append((Lx * r_ * math.copysign(abs(c) ** e, c), Ly * r_ * math.copysign(abs(s) ** e, s), z + (.35 * max(0, -c) ** 6 if z > .4 else 0)))
        for j in range(len(prof) - 1): f += [(j * S + i, j * S + (i + 1) % S, (j + 1) * S + (i + 1) % S, (j + 1) * S + i) for i in range(S)]
        f += [tuple(range(S - 1, -1, -1)), tuple((len(prof) - 1) * S + i for i in range(S))]; m = k.mat("enamel", "#F7F7F3", .12, 0, 0, .9); o = [k.add("bath", v, f, m, True)]
        for a in (-3.3, 3.3):
            for b in (-1.1, 1.1): o += [k.ball(1, (a, b * 1.12, -1.42), brass, (.3, .26, .3)), k.ball(1, (a, b * 1.3, -1.72), brass, (.24, .3, .14))]
        o += [k.cyl(.12, 1.0, (-4.75, 0, 1.4), chrome, .02), k.tube([(-4.75, 0, 1.8), (-4.75, 0, 2.3), (-4.4, 0, 2.5), (-4.1, 0, 2.3), (-4.08, 0, 1.95)], .13, chrome), k.ball(.2, (-4.75, .45, 1.75), red), k.ball(.2, (-4.75, -.45, 1.75), k.mat("cold", "#2F6FA8", .3))]
        w_ = k.add("bathwater", [(Lx * .93 * math.copysign(abs(math.cos(i / S * math.tau)) ** .55, math.cos(i / S * math.tau)), Ly * .93 * math.copysign(abs(math.sin(i / S * math.tau)) ** .55, math.sin(i / S * math.tau)), .38) for i in range(S)], [tuple(range(S))], k.mat("bathw", "#4FA3AE", .05, 0, 0, .9, 0, .25, 3)); return k.group([*o, w_], (0, 0, 0), "bath")
    BT = bath(); BP = Vector((-10, -5.4, 0)); tb = A("bathtub"); lift0, lift1, SN = A("full") - .55, A("tub") + .35, A("three") - .02
    bz = track((TB, 1.86), (lift0, 1.86), (lift1, 7.6), (SN, 7.4)); acc = 26
    def bathz(t): return bz(t) if t < SN else max(1.35, 7.4 - .5 * acc * (t - SN) ** 2)
    vis([BT], [(TB, WH)]); x.bake(BT, "location", lambda t: (BP.x, BP.y, bathz(t)), t0=TB - .1, t1=WH + .1); LND = SN + math.sqrt(2 * 6.05 / acc); k.sound("metal", lift0, 0); k.sound("engine", lift0, -3); k.sound("metal", SN, 3); k.sound("impact", LND, 4); k.sound("splash", LND, 3); k.sound("thud", tb, 0); k.key(BT, "rotation_euler", LND - .02, (0, 0, 0), "QUAD", "EASE_OUT"); k.key(BT, "rotation_euler", LND + .1, (.06, .05, 0), "SINE"); k.key(BT, "rotation_euler", LND + .3, (.02, .035, 0)); flash(k.mats["enamel"], tb, tb + .4)
    for i in range(6): k.dust(LND + i * .03, (BP.x - 6 + i * 2.4, BP.y - 1.2, .2), 2.6)
    for i in range(70): e = x.inst(fo, (0, 0, 0), 0, R.uniform(.3, .9)); a = R.uniform(0, 6.28); x.throw(e, LND + R.uniform(0, .08), (BP.x + 4 * math.cos(a), BP.y + 1.6 * math.sin(a), 2.0), (4 * math.cos(a), 4 * math.sin(a), R.uniform(3, 8)), .1, life=1.1); vis([e], [(LND, WH)])
    ccol = k.mat("cranem", "#F2B50C", .35, 0, 0, .4); mast = beams("mast", [((s * .7, q, 0), (s * .7, q, 19), .2) for s in (-1, 1) for q in (-.7, .7)] + [((-.7 if i % 2 else .7, q, i * 1.05), (.7 if i % 2 else -.7, q, (i + 1) * 1.05), .1) for i in range(18) for q in (-.7, .7)] + [((q, -.7 if i % 2 else .7, i * 1.05), (q, .7 if i % 2 else -.7, (i + 1) * 1.05), .1) for i in range(18) for q in (-.7, .7)], ccol, .01); jibc = beams("jibc", [((0, s * .6, 18.2), (0, s * .6 - 9.5, 18.6), .2) for s in (-1, 1)] + [((0, 0, 20.4), (0, -9.5, 19.0), .14), ((0, 0, 19), (0, 3.6, 18.4), .3)] + [((-.0, .6 - i * .9, 18.2 + i * .035), (0, .15 - i * .9, 19.9 - i * .1), .09) for i in range(10)], ccol, .01); cw_ = k.box((1.6, 1.6, 1.8), (0, 3.6, 17.7), conc, .05); base_ = k.box((3.4, 3.4, .6), (0, 0, .3), conc, .06); cr = k.group([mast, jibc, cw_, base_], (BP.x, BP.y + 9.0 + 5.4 - 5.4, 0), "crane"); cr.location = (BP.x, BP.y - 0 + 9.3 + 7.0, 0); cr.location.y = BP.y + 9.0
    cr.location = (BP.x + 10.2, BP.y - .3, 0); cr.rotation_euler[2] = RAD(-90); vis([cr], [(TB, WH)]); HK = Vector((BP.x + .7, BP.y - .3, 18.5))
    sl = [k.cyl(.05, 1, (0, 0, 0), dark, 0, 10) for _ in range(5)]
    def span_(o, p, q): d = Vector(q) - Vector(p); return (Vector(p) + Vector(q)) / 2, d.to_track_quat("Z", "Y"), d.length
    def ropes(i, t):
        z = bathz(min(t, SN)); hk = Vector((BP.x, BP.y, z + 4.8)); jerk = max(0, t - SN); hk.z += min(5.2, jerk * 22)
        return (HK, hk) if i == 0 else (hk, Vector((BP.x + (3.9 if i % 2 else -3.9), BP.y + (1.3 if i > 2 else -1.3), z + .6)) if t < SN else hk + Vector(((2 if i % 2 else -2), 0, -3.6)))
    for i, o in enumerate(sl): o.rotation_mode = "QUATERNION"; vis([o], [(TB, WH)]); [x.bake(o, pr, lambda t, i=i, j=j: tuple(span_(o, *ropes(i, t))[j]) if j < 2 else (1, 1, span_(o, *ropes(i, t))[2]), t0=TB - .1, t1=WH + .1) for j, pr in enumerate(("location", "rotation_quaternion", "scale"))]
    b3 = x.sign("300 TONS", 5.6, 2.0, (BP.x - .6, BP.y - 4.6, 0), 0, 1.05, 4.7); t = LND + .06; vis([b3], [(t - .3, WH)]); x.fall(b3, t, 10); k.sound("wood", t); flash(k.mats["board"], t, A("tons", 2, end=True))

    # ------------------------------------------------------------ the wheel
    AX = x.empty("axle", (WX, WY, WZ)); TL = 14.0; arms = []            # y = depth; two arm discs at both ends of the tubs, tubs lie along y? no: along x is the view, so tubs lie along y
    HALF = 7.4                                                          # tub half length along y
    # the wheel turns in the xz plane (axis along y): tubs point away from the viewer, their round ends face the camera
    def arm_shape(r_in=1.9):
        """Double axe with a beak, outline in XZ, one arm; the other one is the same turned by half."""
        p = []
        for i in range(25): a = RAD(-62 + i * 5.17); p.append((ARM + 4.0 * math.cos(a) * 1.0, 4.0 * math.sin(a)))
        beak = [(ARM - .6, 4.6), (ARM - 3.6, 3.5), (4.4, 2.15), (1.2, 2.3)]; tail_ = [(1.2, -2.0), (4.6, -1.7), (ARM - 4.2, -2.4), (ARM - 1.2, -3.9)]; return p + beak + tail_
    ang = lambda a, p: (p[0] * math.cos(a) - p[1] * math.sin(a), p[0] * math.sin(a) + p[1] * math.cos(a))
    def armset(y, m):
        o = []
        for s in (0, math.pi):
            pts = [ang(s, p) for p in arm_shape()]; o.append(x.side("arm", pts, y - .35, y + .35, m, .08)); o.append(x.side("armin", [ang(s, (ARM + (p[0] - ARM) * .8 if p[0] > 6 else p[0] * 1.04, p[1] * .72)) for p in arm_shape()], y - .42, y + .42, wheel2, .05))
            c, z_ = ang(s, (ARM, 0)); r1 = k.cyl(3.35, .98, (c, y, z_), m, .06, 72); r2 = k.cyl(3.05, 1.04, (c, y, z_), dark, .02, 72); r1.rotation_euler[0] = r2.rotation_euler[0] = math.pi / 2; o += [r1, r2]
            for i in range(26): a = i / 26 * math.tau; b = k.cyl(.07, .1, (c + 3.2 * math.cos(a), y - .52, z_ + 3.2 * math.sin(a)), chrome, .01, 6); b.rotation_euler[0] = math.pi / 2; o.append(b)
        h_ = k.cyl(2.5, 1.0, (0, y, 0), m, .08, 64); h_.rotation_euler[0] = math.pi / 2; o.append(h_); return o
    wo = armset(-HALF + 1.2, wheelm) + armset(HALF - 1.2, wheelm); ax_ = k.cyl(1.9, 2 * HALF + 3, (0, 1.2, 0), wheel2, .06, 64); ax_.rotation_euler[0] = math.pi / 2; wo.append(ax_)
    for i in range(6): q = k.cyl(2.02, .22, (0, -4.5 + i * 1.8, 0), wheelm, .04, 64); q.rotation_euler[0] = math.pi / 2; wo.append(q)
    x.par(wo, AX)
    def tub(name):
        """Open trough along y with round-bottomed ends, water inside; origin at its pivot."""
        g_ = x.empty(name); W = 2.55; r_ = [(-W, 1.15), (-W, -.8), (-W + .5, -1.6), (-W + 1.2, -2.0), (W - 1.2, -2.0), (W - .5, -1.6), (W, -.8), (W, 1.15), (W - .22, 1.15), (W - .22, -.7), (W - .62, -1.38), (W - 1.3, -1.74), (-W + 1.3, -1.74), (-W + .62, -1.38), (-W + .22, -.7), (-W + .22, 1.15)]
        o = [x.side("trough", r_, -HALF, HALF, wheel2, .03)]; end = [(-W, .75), (-W, -.8), (-W + .5, -1.6), (-W + 1.2, -2.0), (W - 1.2, -2.0), (W - .5, -1.6), (W, -.8), (W, .75)]; o += [x.side("endgate", end, s * HALF - .1, s * HALF + .1, wheelm, .03) for s in (-1, 1)]
        o.append(boxes("tubribs", [((s * (W + .04), -HALF + .5 + i * 1.3, .1), (.14, .16, 2.0)) for i in range(12) for s in (-1, 1)] + [((s * (W - .1), 0, 1.18), (.42, 2 * HALF, .12)) for s in (-1, 1)], wheelm, .02)); o.append(beams("tubrail", [((s * (W - .05), -HALF + i * 1.85, 1.2), (s * (W - .05), -HALF + i * 1.85, 2.1), .06) for i in range(9) for s in (-1, 1)] + [((s * (W - .05), -HALF, z), (s * (W - .05), HALF, z), .05) for z in (1.65, 2.1) for s in (-1, 1)], rulea))
        wt = k.water((-W + .24, W - .24), (-HALF + .12, HALF - .12), .45, 1.9, color=WCOL, tint=.55, waves=.2, scale=1.2); x.par(o + [wt], g_); return g_, wt, o
    T1, W1, o1 = tub("tub1"); T2, W2, o2 = tub("tub2"); tubm = wheel2
    # turning: angle of tub 1 (starts at the bottom), as a function of time
    APP = [A("hang") - .45, A("second") - .02]; TU0, TU1 = A("Now", 3) + .1, A("kettles") + .1
    SB0, SB1 = A("But", 3) + .1, A("halfway") + .1; GT0, GT1 = A("gears") + .75, A("level") + 1.0; HT = HERO + .3
    def turn(t):  # radians, 0 = tub 1 at the bottom
        if t < TU0: return .04 * math.sin((t - A("second")) * 5) * math.exp(-max(0, t - A("second")) * 1.6) if t > A("second") else 0
        if t < ST: return math.pi * ease((t - TU0) / (TU1 - TU0))
        if t < GE: return math.pi * .47 * ease((t - SB0) / (SB1 - SB0))
        if t < RO: return math.pi * (.04 + .34 * ease((t - GT0 + .4) / (GT1 - GT0)))
        return math.pi * (.10 + .72 * (t - HERO) / (END - HERO)) if t > HERO else 0
    CTS = (ST, GE, RO, HERO); hang_ = lambda t, s: (WX + ARM * math.sin(turn(t) + s) * 1.0, WY, WZ - ARM * math.cos(turn(t) + s))
    x.bake(AX, "rotation_euler", lambda t: (0, -turn(t) + math.pi / 2, 0), CTS)
    x.bake(T1, "location", lambda t: hang_(t, 0), CTS); x.bake(T2, "location", lambda t: hang_(t, math.pi), CTS)
    def tiltof(t): return -(math.pi * .47) * ease((t - SB0) / (SB1 - SB0)) * .92 if ST < t < GE else 0     # stuck: the tub turns with the arm
    x.bake(T1, "rotation_euler", lambda t: (0, tiltof(t), 0), CTS)
    tw = track((0, 9), (1, 9)); W_ON = [(A("trick") - .2, RO), (HERO, 1e9)]; vis([AX], W_ON); vis([T1], [(A("trick") - .05, RO), (HERO, 1e9)]); vis([T2], [(APP[1] - .3, RO), (HERO, 1e9)])
    k.key(AX, "delta_location", A("trick") - .2, (0, 0, 22), "QUAD", "EASE_IN"); k.key(AX, "delta_location", A("trick") + .12, (0, 0, 0)); k.key(T1, "delta_location", A("trick") - .05, (0, 0, 24), "QUAD", "EASE_IN"); k.key(T1, "delta_location", A("trick") + .3, (0, 0, 0)); k.key(T2, "delta_location", APP[1] - .3, (0, 0, 16), "QUAD", "EASE_IN"); k.key(T2, "delta_location", APP[1], (0, 0, 0)); k.sound("impact", A("trick") + .12, 3); k.sound("metal", A("trick") + .3, 1); k.sound("impact", APP[1], 2); k.sound("metal", APP[1], 0); k.dust(A("trick") + .12, (WX, WY - 8, 1), 4)
    flash(tubm, APP[1], APP[1] + .4)
    # supports, basin, aqueduct with its ring gate
    sup = []
    for y in (WY + HALF + 1.6,): sup += [x.side("pylon", [(WX - 3.4, -2), (WX + 3.4, -2), (WX + 2.1, WZ + 2.2), (WX - 2.1, WZ + 2.2)], y - .9, y + .9, conc, .1)]
    fr_ = [x.side("foot", [(WX - 2.2, -2), (WX - 1.0, -2), (WX - .3, WZ - 1.2), (WX - 1.2, WZ - .2)], WY - HALF - 1.0, WY - HALF - .2, conc, .06), x.side("foot2", [(WX + 1.0, -2), (WX + 2.2, -2), (WX + 1.2, WZ - .2), (WX + .3, WZ - 1.2)], WY - HALF - 1.0, WY - HALF - .2, conc, .06)]; sup += fr_
    AQZ = WZ + ARM; aq = [x.side("aq", [(WX - 2.9, AQZ - 2.4), (WX + 2.9, AQZ - 2.4), (WX + 2.9, AQZ + 1.2), (WX + 2.5, AQZ + 1.2), (WX + 2.5, AQZ - 1.9), (WX - 2.5, AQZ - 1.9), (WX - 2.5, AQZ + 1.2), (WX - 2.9, AQZ + 1.2)], WY + HALF + .3, 78, conc, .05)]; aw = k.water((WX - 2.5, WX + 2.5), (WY + HALF + .35, 78), AQZ + .45, 2.0, color=WCOL, tint=.5, waves=.2)
    for y in range(26, 78, 13): t_ = k.tube([(3.9 * math.cos(a / 28 * math.tau), 0, 3.9 * math.sin(a / 28 * math.tau)) for a in range(29)], .42, conc); t_.location = (WX, y, AQZ - .6); aq += [t_, k.box((2.0, 1.5, AQZ + 3), (WX, y, (AQZ - 8) / 2), conc, .1)]
    aq.append(beams("aqrail", [((WX + s * 2.7, WY + HALF + .4 + i * 2, AQZ + 1.2), (WX + s * 2.7, WY + HALF + .4 + i * 2, AQZ + 2.2), .07) for i in range(28) for s in (-1, 1)] + [((WX + s * 2.7, WY + HALF + .4, AQZ + z), (WX + s * 2.7, 76, AQZ + z), .06) for s in (-1, 1) for z in (1.7, 2.2)], steel)); vis(sup + aq + [aw], W_ON)
    for o in sup + aq + [aw]: p = o.location.copy(); k.key(o, "location", A("trick") - .25, (p.x, p.y, p.z - 30), "QUAD", "EASE_OUT"); k.key(o, "location", A("trick") + .05, tuple(p))
    bas = [k.add("basinfloor", [(BX0, BY0, -3.2), (BX1, BY0, -3.2), (BX1, BY1, -3.2), (BX0, BY1, -3.2)], [(0, 1, 2, 3)], clay), boxes("basinwall", [((BX0 + .1, (BY0 + BY1) / 2, -1.4), (.5, BY1 - BY0, 3.4)), ((BX1 - .1, (BY0 + BY1) / 2, -1.4), (.5, BY1 - BY0, 3.4)), (((BX0 + BX1) / 2, BY1 - .1, -1.4), (BX1 - BX0, .5, 3.4)), (((BX0 + BX1) / 2 + 13, BY0 + .1, -1.4), (BX1 - BX0 - 26, .5, 3.4))], conc, .03)]; bw = k.water((BX0, BX1), (BY0 - .0, BY1), -.35, 2.4, color=WCOL, tint=.52, waves=.2, scale=.8); low2 = pool(-60, SX0 + 1.0, -.35); vis(bas + [bw, low2], [(WH, 1e9)])
    # ground cover between canal and basin where needed
    # the boat floats in a tub: water runs over the edge, exactly its own weight
    LD = A("floating") + .22; SPL0, SPL1 = A("pushes") - .15, A("exactly") + .4
    for s in (-1, 1): c_ = k.tube([(s * 2.4, 0, .5), (s * 2.75, 0, 1.28), (s * 3.0, 0, .8), (s * 3.05, 0, -1.4), (s * 3.05, 0, -8)], .16, spill); c_.scale = (1, 26, 1); c_.parent = T1; vis([c_], [(SPL0, SPL1 + .1)])
    k.sound("splash", LD, 2); k.sound("splash", SPL0 + .1, 1)
    def scale_():
        """Balance pointer on the hub: stays exactly level."""
        g_ = x.empty("balance", (WX, WY - HALF - 1.4, WZ)); o = [k.box((9.0, .25, .32), (0, 0, 0), brass, .04), k.cyl(.55, .4, (0, 0, 0), brass, .04, 40), x.side("needle", [(-.22, 0), (.22, 0), (0, 2.6)], -.12, .12, red, .02)] + [k.box((3.0, .3, 1.5), (s * 4.0, -.1, -1.2), white, .04) for s in (-1, 1)] + [k.text("300 T", .85, (s * 4.0, -.27, -1.2), ink) for s in (-1, 1)] + [beams("chains", [((s * 4.0 + d, 0, 0), (s * 4.0 + d, 0, -.45), .06) for s in (-1, 1) for d in (-.6, .6)], dark)]; o[1].rotation_euler[0] = math.pi / 2; x.par(o, g_); return g_
    BA = scale_(); t = A("both") - .05; vis([BA], [(t - .3, FL1)]); x.fall(BA, t, 9); k.sound("metal", t, 0); k.key(BA, "rotation_euler", t, (0, .10, 0), "SINE"); k.key(BA, "rotation_euler", t + .3, (0, -.08, 0), "SINE"); k.key(BA, "rotation_euler", t + .6, (0, .04, 0), "SINE"); k.key(BA, "rotation_euler", A("same") + .1, (0, 0, 0)); flash(brass, A("weight"), A("weight") + .4)
    # eight kettles
    km = [k.mat(f"ket{i}", c, .2, 0, 0, .8) for i, c in enumerate(("#C8281E", "#2F6FA8", "#F2B50C", "#2E8B57"))]; steam = "#FFFFFF"; kts = []
    for i in range(8):
        m = km[i % 4]; g_ = k.group([k.ball(1, (0, 0, .52), m, (.58, .58, .5)), k.cyl(.5, .14, (0, 0, .08), chrome, .03, 40), k.ball(1, (0, 0, .92), m, (.34, .34, .14)), k.ball(.09, (0, 0, 1.1), dark), k.tube([(-.42, 0, .55), (-.75, 0, .72), (-.92, 0, 1.0)], .09, chrome), k.tube([(-.35, 0, .85), (-.25, 0, 1.45), (.3, 0, 1.45), (.45, 0, .8)], .055, dark)], (WX - 11.5 + i * 2.0 + 3.6, -3.2 - (i % 2) * 1.3, 0), "kettle"); g_.scale = (1.25,) * 3; t = A("eight") - .3 + i * .1; vis([g_], [(t - .28, ST)]); x.fall(g_, t, 7, .28); k.sound("metal", t, -3); kts.append(g_)
        for j in range(4): k.dust(t + .25 + j * .22, (g_.location.x - 1.2, g_.location.y, 1.4 + j * .1), .38, steam, 4)
    for m in km: flash(m, A("kettles"), A("kettles") + .35)
    # stuck: everything falls out
    PO = A("pours") - .12; p0 = lambda t: Vector(hang_(t, 0)); vis([W1], [(A("trick") - .05, PO + .35), (GE, RO), (HERO, 1e9)]); srcx = p0(PO + .1)
    for i in range(260): e = x.inst(fo, (0, 0, 0), 0, R.uniform(.5, 1.7)); t = PO + R.uniform(0, .8); x.throw(e, t, (srcx.x + R.uniform(-1, 3.0), WY + R.uniform(-HALF + .5, HALF - .5), srcx.z + R.uniform(-1, 1)), (R.uniform(1, 6), R.uniform(-1, 1), R.uniform(-2, 1.5)), -.3, life=1.6, bounce=.2); vis([e], [(t, GE)])
    sh = [k.tube([(srcx.x + 1.4, y, srcx.z + .2), (srcx.x + 3.2, y, srcx.z - .6), (srcx.x + 4.4, y, srcx.z - 5), (srcx.x + 4.8, y, -.4)], .75, wfall) for y in (WY - 5, WY - 2, WY + 1, WY + 4)]; vis(sh, [(PO + .12, GE - .25)]); froth(srcx.x + 2.5, srcx.x + 7, -.3, WY - 6, WY + 6, 120, PO + .7, GE, 2.2, 2.4); k.sound("splash", PO + .1, 4); k.sound("splash", PO + .8, 4); k.sound("metal", A("stuck"), 3); k.sound("impact", A("out", 2), 2)
    jam = k.box((2.2, .5, .9), (0, 0, 0), k.mat("jamm", "#D8452C", .6), .05); bpy.data.objects.remove(jam)

    # ------------------------------------------------------------ gears that keep the tubs level
    GY = WY - HALF - .15; gm, gi, gf = k.mat("gearm", "#E0A21B", .35, .5, 0, .3), k.mat("gearidle", "#C9452B", .35, .3, 0, .4), k.mat("gearfix", "#5B6670", .4, .5, 0, .3); RG, RI = 3.55, (ARM - 2 * 3.55) / 2
    TN = 44; TI = max(8, round(TN * RI / RG)); gc = x.gear(RG, .5, TN, gf, .34, 1.4); gc.location = (WX, GY, WZ); g1, g2 = x.gear(RG, .5, TN, gm, .34, 2.4), x.gear(RG, .5, TN, gm, .34, 2.4); i1, i2 = x.gear(RI, .5, TI, gi, .34, .5), x.gear(RI, .5, TI, gi, .34, .5)
    GS = [(gc, None, None), (i1, 0, RG + RI), (i2, math.pi, RG + RI), (g1, 0, ARM), (g2, math.pi, ARM)]
    for j, (o, s, r_) in enumerate(GS):
        t = A("gears") - .1 + j * .12; vis([o], [(t - .3, RO), (HERO, 1e9)]); k.sound("metal", t, 1 if j == 0 else -1); hub = k.cyl(.55, .7, (0, 0, 0), chrome, .04, 32); hub.rotation_euler[0] = math.pi / 2; hub.parent = o; vis([hub], [(t - .3, RO), (HERO, 1e9)])
        if s is not None:
            x.bake(o, "location", lambda t, s=s, r_=r_: (WX + r_ * math.sin(turn(t) + s), GY, WZ - r_ * math.cos(turn(t) + s)), CTS)
            if j in (1, 2): x.bake(o, "rotation_euler", lambda t: (0, -turn(t) * (1 + RG / RI), 0), CTS)
        k.key(o, "delta_location", t - .3, (0, -9, 0), "QUAD", "EASE_IN"); k.key(o, "delta_location", t, (0, 0, 0))
    for m in (gm, gi, gf): flash(m, A("gears") + .35, A("gears") + .75)
    lev = k.group([k.box((4.6, .3, .5), (0, 0, 0), rulea, .06), k.box((1.1, .32, .3), (0, 0, .02), k.mat("vial", "#B9F28A", .1, 0, 0, .8, .5), .1), k.ball(1, (0, -.17, .04), white, (.16, .04, .1)), boxes("lm", [((s * .3, -.17, .02), (.04, .03, .3)) for s in (-1, 1)], ink)], (0, -HALF - .55, 2.0), "level"); lev.parent = T1; t = A("level"); vis([lev], [(t - .3, RO)]); x.fall(lev, t, 6); k.sound("wood", t); flash(rulea, t, t + .5)

    # ------------------------------------------------------------ boat journey
    tq = track((A("under") + .1, RX - 10), (A("bit"), RX + 8), (A("two", 2) + .25, RX + 17.6))
    HV = track((A("matter") - .4, 36), (A("matter"), WZ + ARM - 1.0), (A("which") + .1, WZ + ARM - 1.0), (A("boat", 3) - .1, WZ - ARM + 3.0)); k.sound("whoosh", A("matter") - .3, 0); k.sound("whoosh", A("which") + .15, 0)
    def bpos(t):
        """Boat position, heading (deg about z) and nose up/down (deg)."""
        if t < A("boats") - .3: return (SX1 + 40, 3.5, TOP - .3), 180, 0
        if t < A("downhill") + .1: u = max(0, t - A("boats") + .3); return (SX1 + 20 - 4 * max(0, t - A("boats")), 3.5, TOP - .3 + max(0, 7 * (1 - u / .3) ** 1)), 180, 0
        if t < LK:
            u = min(1, (t - A("downhill") - .1) / (A("waterfall") - A("downhill") + .15)); q = SX1 + 16 - (SX1 + 19) * u ** 1.5; v_ = max(0, t - A("waterfall") - .25); return (q - 9 * (1 - math.exp(-v_ * 2)), 3.5, slope(q) - .72 + .12 * math.sin(t * 17) - .5 * math.exp(-v_ * 3) * (v_ > 0) * math.sin(v_ * 9)), 180, (15.3 if 6 < q < SX1 else 0) - 9 * math.exp(-v_ * 4) * (v_ > 0)
        if t < EL: return (LX[1] + LEN / 2 - 9.5 * (1 - ease((t - LK) / (A("chamber") - LK + .3))) * 0, 3.0, lvl(1) - .3 + STEP * ease((t - RI0) / (RI1 - RI0)) + .02 * math.sin(t * 3) + max(0, BC0 + .32 - t) / .32 * 10), 0, 0
        if t < TB: u = max(0, min(1, (t - TE - .2) / (TB - TE - .2))); return (LX[2] + 1 + LEN * 3.2 * u, 3.0, lvl(int((LEN * 3.2 * u + 1) / LEN) + 2) - .3), 0, 0
        if t < WH:
            d = A("boat", 2); return (BP.x + .2, BP.y, (bathz(t) + .32 if t >= d else 1.86 + .32 + 9 * (1 - (1 - (d - t) / .35 if d - t < .35 else 0)) if t > d - .35 else 30)), 0, 0
        if A("matter") - .4 < t < LD - .3: return (WX - 8.4, WY - HALF - 4, HV(t) + .12 * math.sin(t * 5)), 0, 0
        if t < LD: return (WX, WY, (hang_(t, 0)[2] + .5 + max(0, LD - t) / .3 * 9) if t > LD - .3 else 60), 90, 0
        if t < ST: p = hang_(t, 0); return (p[0], p[1], p[2] + .5 + .05 * math.sin((t - LD) * 9) * math.exp(-(t - LD) * 2)), 90, 0
        if t < GE:
            if t < PO + .1: p = hang_(t, 0); a = tiltof(t); return (p[0] - math.sin(a) * .5, p[1], p[2] + math.cos(a) * .5), 90, 0
            u = t - PO - .1; p = hang_(PO + .1, 0); return (p[0] + 2.2 + 6.2 * u, p[1] - 5.5 * u, max(-.5, p[2] + .8 - 4.9 * u * u)), 90 + min(75, 170 * u), 0
        if t < RO: p = hang_(t, 0); return (p[0], p[1], p[2] + .5), 90, 0
        if t < HERO: q = tq(t); return (q, -1.25, TOP - 5.6 - .28 + 2.05 * ease((t - A("normal") - .1) / .5)), 0, 0
        p = hang_(t, 0); return (p[0], p[1], p[2] + .5), 90, 0
    BC = (LK, BC0, LD - .3, EL, TB, WH, ST, GE, RO, HERO); x.bake(B, "location", lambda t: bpos(t)[0], BC)
    def roll_(t):
        if ST < t < GE: return -tiltof(t) if t < PO + .1 else max(.35, -tiltof(PO + .1) - (t - PO - .1) * 2.2)
        return 0
    x.bake(B, "rotation_euler", lambda t: (roll_(t), RAD(bpos(t)[2]) * (1 if bpos(t)[1] == 0 else -1), RAD(bpos(t)[1])), BC)
    BT_ = A("under") - .1; vis([B], [(A("boats") - .3, LK), (BC0, A("So", 7) - .06), (GE, RO), (BT_, 1e9)]); k.sound("splash", A("boats"), 2); k.sound("splash", A("waterfall") + .25, 3); k.sound("splash", A("boat", 2), 1); k.sound("splash", BC0 + .32, 2); k.sound("splash", WT, 0)
    for t, p, n in ((A("boats"), (SX1 + 20, 1.0, TOP), 60), (A("waterfall") + .2, (-1, 1.5, 0), 90), (LD, (WX, WY - 4, WZ - ARM + 1), 26)):
        for i in range(n): e = x.inst(fo, (0, 0, 0), 0, R.uniform(.3, 1.0)); a = R.uniform(0, 6.28); x.throw(e, t, (p[0] + 5 * math.cos(a), p[1] + 2 * math.sin(a), p[2]), (4 * math.cos(a), 3 * math.sin(a), R.uniform(3, 9)), p[2] - .6, life=1.0); vis([e], [(t, t + 1.0)])

    # ------------------------------------------------------------ Roman wall, tunnel, two more locks at the top
    blocks_ = []; NW = 9; r = random.Random(3)
    def rock_wall(xa, xb, ya, yb, z0, rows, s=(1.1, .62), broken=True):
        it = []
        for j in range(rows):
            y = ya - (s[0] / 2 if j % 2 else 0)
            while y < yb:
                if not (broken and j > rows - 3 and r.random() < .35 + .3 * (j - rows + 2)): it.append((((xa + xb) / 2, y + s[0] / 2, z0 + s[1] * (j + .5)), (xb - xa + r.uniform(-.08, .08), s[0] - .05, s[1] - .04)))
                y += s[0]
        return it
    rw = [boxes("roman", rock_wall(RX - 1.2, RX + 1.2, 0, 90, TOP - .1, 7), roman, .05)]; tw_ = boxes("tower", rock_wall(RX - 3.4, RX + 3.4, 8.5, 15.3, TOP - .1, 14, broken=False) + [((RX + a, 8.7, TOP + 9.1), (1.0, .7, .9)) for a in (-2.9, -1, 1, 2.9)] + [((RX + a, 15.1, TOP + 9.1), (1.0, .7, .9)) for a in (-2.9, -1, 1, 2.9)], roman, .05); rw += [tw_, k.box((1.7, .2, 2.6), (RX - 3.45, 11.9, TOP + 1.3), dark, .02), k.box((.2, 1.6, 2.6), (RX - 3.45, 11.9, TOP + 1.3), dark, .02)]; ROW = A("Roman"); vis(rw, [(ROW - .3, 1e9)])
    rwf = boxes("romanf", rock_wall(RX - 1.2, RX + 1.2, -60, 0, TOP - .1, 7), roman, .05); vis([rwf], [(HERO, 1e9)])
    for i, o in enumerate(rw): x.fall(o, ROW + (0 if i == 0 else .1), 16)
    k.sound("rock", ROW, 3); k.sound("impact", ROW, 1); [k.dust(ROW + .02 * i, (RX - 2, -5 + i * 3, TOP), 3) for i in range(6)]; flash(roman, ROW, A("wall", end=True))
    flag = k.group([k.cyl(.07, 5, (0, 0, 2.5), brass, .01), k.box((.06, 1.5, 2.0), (0, .85, 3.7), k.mat("romanred", "#A81E22", .7), .01), k.ball(.2, (0, 0, 5.05), brass)], (RX, 9.3, TOP + 8.6), "flag"); t_ = k.text("SPQR", .5, (-.05, .85, 3.8), brass); t_.rotation_euler[2] = -math.pi / 2; t_.parent = flag; vis([flag], [(ROW, 1e9)])
    # section at the top: hill body in front of which the tunnel is dug
    TN0, TN1 = A("tunnel") - .1, A("under") + .35; mound_ = lambda q: TOP + (.02 if abs(q - RX) < 9 else -DP - .35) if q > SX1 + 3 else TOP - DP - .35
    capz = [SX1 + 3 + i * .5 for i in range(49)]; cap = x.strip("cap", capz, lambda q: TOP + .02 + .3 * ease(1 - abs(q - RX) / 9), TOP - DP - .5, -.012, CW, soilm, grassm); vis([cap], [(RO, HERO)])
    for a, b, t in ((SX1 + 27, SX1 + 36.4, A("two", 2) - .05), (SX1 + 36.4, SX1 + 45.7, A("two", 2) + .25)): c2 = x.strip("cap2", [a + (b - a) * i / 12 for i in range(13)], TOP + .02, TOP - DP - .5, -.012, CW, soilm, grassm); vis([c2], [(RO, t)])
    def tunnelpts(ro_, n=20): return [(ro_ * math.cos(a / n * math.pi), ro_ * math.sin(a / n * math.pi)) for a in range(n + 1)]
    # the canal goes through as a brick tube, seen cut open: it slides through the hill
    tz = TOP - 5.6; tnA = [SX1 + 3 + i for i in range(40)]; tube_ = x.strip("tunnelvoid", [RX - 13 + i for i in range(27)], tz + 2.1, tz - 2.4, -.02, .0, k.tex("factory_brick", 2.0, tint=(.75, .6, .5))); vis([tube_], [(TN0, HERO)]); inner = x.strip("tunnelin", [RX - 13 + i for i in range(27)], tz + 2.4, tz + 2.1, -.06, CW, k.tex("factory_brick", 2.4, tint=(1.7, 1.4, 1.2))); inner2 = x.strip("tunnelin2", [RX - 13 + i for i in range(27)], tz - 2.4, tz - 2.7, -.06, CW, k.tex("factory_brick", 2.4, tint=(1.7, 1.4, 1.2))); tww = k.water((RX - 13, RX + 13), (-.08, -.03), tz - .3, 2.1, color=WCOL, tint=.8); vis([inner, inner2, tww], [(TN0, HERO)])
    for o in (tube_, inner, inner2, tww): rev(o, ((TN0, RX - 14), (TN1, RX + 14)))
    for i in range(6): t = TN0 + (TN1 - TN0) * i / 6; k.sound("dirt", t, 0); k.dust(t, (RX - 12 + i * 4.6, -.6, tz), 2.2)
    for i in range(50): t = TN0 + (TN1 - TN0) * i / 50; e = x.inst(clod, (0, 0, 0), 0, R.uniform(.7, 1.8)); x.throw(e, t, (RX - 13 + 26 * i / 50, -.3, tz + R.uniform(-1.5, 1.5)), (R.uniform(-6, 0), R.uniform(-5, -2), R.uniform(0, 5)), -20, life=1.0); vis([e], [(t, t + 1.0)])
    lamps = [k.ball(.16, (RX - 11 + i * 4.4, -.1, tz + 1.8), k.mat("tl", "#FFE2A8", .4, 0, 0, 0, 4)) for i in range(6)]; vis(lamps, [(TN1 - .1, HERO)])
    lk = []; t = A("locks")
    for j, q in enumerate((RX + 13.4, RX + 22.4)):
        zz = tz - 2.0 + j * 3.45; g_ = k.group([k.box((9.0, .5, .5), (4.5, .2, .0), conc, .03), k.box((.6, .6, 6.4), (0, -.05, 3.2), gatem, .04), k.box((.62, .62, .5), (0, -.05, 6.6), gatew, .03), boxes("lb", [((0, -.38, .7 + i * .9), (.7, .08, .2)) for i in range(5)], gatew), k.box((9.0, .2, TOP - zz - .1), (4.5, .05, .15 + (TOP - zz - .1) / 2), stonew, .02)], (q, 0, zz), "toplock"); w_ = k.water((q + .35, q + 8.95), (-.14, -.02), zz + 3.6 + .2, 3.2, color=WCOL, tint=.8); tt = A("two", 2) - .05 + j * .3; vis([g_, w_], [(tt - .3, HERO)]); x.fall(g_, tt, 12); x.fall(w_, tt, 12); k.sound("thud", tt, 2); k.sound("wood", tt); k.dust(tt, (q, -.6, zz + 1), 2)

    # ------------------------------------------------------------ sheep, trees, village
    wool, face = k.mat("wool", "#F3EEE2", .95, 0, 0, 0, 0, .9, 14), k.mat("face", "#2B2724", .6)
    def sheep():
        o = [k.ball(1, (0, 0, .72), wool, (.62, .38, .38))]; r2 = random.Random(5)
        for i in range(46): a, b = r2.uniform(0, 6.28), r2.uniform(-1.2, 1.4); o.append(k.ball(r2.uniform(.1, .17), (.56 * math.cos(a) * math.cos(b), .33 * math.sin(a) * math.cos(b), .72 + .33 * math.sin(b)), wool))
        o += [k.ball(1, (.74, 0, .92), face, (.2, .13, .15)), k.ball(1, (.6, 0, 1.06), wool, (.15, .15, .11))] + [k.ball(1, (.66, s * .16, .98), face, (.05, .1, .03)) for s in (-1, 1)] + [k.ball(.028, (.86, s * .09, .98), white) for s in (-1, 1)] + [k.cyl(.05, .5, (a, b, .25), face, .01, 12) for a in (-.33, .33) for b in (-.17, .17)]; return x.coll("sheep", o)
    SH = sheep(); fr = []
    def put(e, y):
        if y < 0: fr.append(e)
        return e
    for a, b, r_ in ((12, -4.2, 200), (30, -7, 60), (33, -5.4, 150), (52, -6, -20), (75, -5, 190), (20, 16, 240), (46, 14, 260), (60, 19, 200), (-22, -9, 40), (77, 13, 220), (40, 24, 300), (64, 12.5, 150)): put(x.inst(SH, (a, b, land(a, b)), r_, 1.35), b)
    trees = [x.tree(1, 8, 2.9, 2400), x.tree(2, 10, 3.2, 2800), x.tree(3, 6.5, 2.4, 2000), x.tree(4, 9, 2.4, 2400)]; pines = [x.pine(1, 13, 2.6), x.pine(2, 10, 2.2, "#3F6B35")]; bush = [x.tree(5, 1.5, .95, 600), x.tree(6, 1.1, .95, 600)]
    n = 0
    while n < 620:
        a, b = R.uniform(-300, 320), (R.uniform(14, 330) if R.random() < .8 else R.uniform(-260, -24))
        if (b > 0 and b < 34 and -44 < a < 14) or (b < 0 and b > -60 and -70 < a < 130) or (WX - 9 < a < WX + 9 and b < 84) or abs(a - RX) < 7: continue
        if noise.noise(Vector((a * .016, b * .016, 5))) < -.05 and R.random() < .86: continue
        put(x.inst((trees + pines)[R.randrange(6)], (a, b, land(a, b) - .1), R.uniform(0, 360), R.uniform(.8, 1.35)), b); n += 1
    for _ in range(150):
        a, b = R.uniform(-60, 125), R.choice((R.uniform(CW + 1.6, 26), R.uniform(-22, -1.6)))
        if (b > 0 and -40 < a < 10) or (b < 0 and -26 < a < 8): continue
        put(x.inst(bush[R.randrange(2)], (a, b, land(a, b)), R.uniform(0, 360), R.uniform(.4, 1.0)), b)
    for i in range(18):
        a, b = R.uniform(10, 120), R.choice((R.uniform(12, 30), R.uniform(-18, -4))); put(k.model(("namaqualand_boulder_02", "namaqualand_boulder_05")[i % 2], (a, b, land(a, b) - .1), R.uniform(0, 360), R.uniform(.7, 1.8)), b)
    roofm = k.mat("slate", "#4A5560", .6, 0, 0, 0, 0, .2, 20)
    def cottage(seed):
        r3 = random.Random(seed); w_, h_ = r3.uniform(7, 10), r3.uniform(2.6, 3.4); m = (white, k.mat("harl", "#E6DCC4", .8), stonew)[seed % 3]; o = [k.box((w_, 5, h_ + 1), (0, 0, h_ / 2 - .5), m, .04), x.side("cr", [(-2.9, 0), (2.9, 0), (0, 2.5)], -w_ / 2 - .2, w_ / 2 + .2, roofm, .04)]; o[1].location.z = h_; o[1].rotation_euler[2] = math.pi / 2; o += [k.box((.8, .8, 1.7), (s * (w_ / 2 - .5), 0, h_ + 2.4), m, .03) for s in (-1, 1)] + [k.box((.9, .1, 1.1), (a, -2.52, h_ * .55), glass, .02) for a in (-w_ * .3, w_ * .3)] + [k.box((1.0, .1, 2.0), (0, -2.52, 1.0), red, .02)]; return x.coll(f"cottage{seed}", o)
    cot = [cottage(i) for i in range(4)]
    for i, (a, b, r_) in enumerate(((-30, 34, 8), (-44, 30, -14), (-56, 40, 20), (-20, 44, -6), (-38, 52, 4), (-66, 24, 40), (-78, 46, 10), (26, 44, -20), (40, 52, 10), (SX1 + 26, 24, -10), (SX1 + 42, 34, 16))): x.inst(cot[i % 4], (a, b, land(a, b)), r_, 1.15)
    gc_ = bpy.data.collections.new("tufts"); k.lib.children.link(gc_); [k._blades(gc_, 70 + i, 56, .24, .2, k.grass_mat("wild", "#3F6A1C", "#83A83A")) for i in range(4)]
    for xa, xb, ya, yb_, d_, sp in ((-30, 124, -12, -.8, 14, FRONT), (8, 130, CW + 1.0, 20, 9, None)): pl = x.grid("tuftpl", [xa + i * 2 for i in range(int((xb - xa) / 2) + 1)], [ya + (yb_ - ya) * j / 6 for j in range(7)], lambda a, b: land(a, b) + .015, grassm); k.scatter(pl, gc_, d_, (.7, 1.7), 3, keep=False); (vis([pl], sp) if sp else None)
    vis(fr, FRONT); path = x.strip("towpath", [-60 + i * 2 for i in range(33)], lambda q: slope(q) + .05, lambda q: slope(q) - .2, -3.4, -1.2, k.tex("gravel_ground_01", 2.2, tint=(1.15, 1.02, .84), spec=.1, sat=.6)); vis([path], FRONT)
    edgeL = [x.strip("quay", [-60 + i * 2 for i in range(33)], .12, -.6, y - .3, y + .3, conc) for y in (0,)]; vis(edgeL, cut(FRONT, LK)); q2 = x.strip("quayb", [-60, BX0], .12, -2.4, CW - .02, CW + .5, conc); vis([q2], [(WH, 1e9)])

    # ------------------------------------------------------------ builder: he steers, or suffers beside it
    J = k.builder((0, 0, 0), 0, 1.0); J["root"].parent = None; rt = J["root"]; stand = lambda t, loc, rot, **p: x.stand(J, t, loc, rot, **p); pose = lambda t, d=.25, **p: k.pose(J, t, d, **p)
    STEER = dict(armR=(-60, -14), elbowR=-20, armL=(-50, 14), elbowL=-20)
    def ride(a, b, off=(-2.75, 0, .33)):
        """Builder stands at the tiller and moves with the boat."""
        def m(t):
            (px, py, pz), h_, tl = bpos(t); c, s = math.cos(RAD(h_)), math.sin(RAD(h_)); tl = RAD(tl) * (1 if h_ == 0 else -1); ox = off[0] * math.cos(tl) + off[2] * math.sin(tl); oz = off[2] * math.cos(tl) - off[0] * math.sin(tl); return (px + ox * c, py + ox * s, pz + oz)
        for fr_ in range(round(k.f(a)), round(k.f(b))): u = max(a + 1e-4, (fr_ - 1) / k.fps); rt.location = m(u); rt.keyframe_insert("location", frame=fr_); rt.rotation_euler = (0, 0, RAD(bpos(u)[1] + 90)); rt.keyframe_insert("rotation_euler", frame=fr_)
        for c in rt.animation_data.action.fcurves:
            for p in c.keyframe_points:
                if round(k.f(a)) <= p.co.x < round(k.f(b)) - 1: p.interpolation = "LINEAR"
                elif abs(p.co.x - round(k.f(b)) + 1) < .5: p.interpolation = "CONSTANT"
    stand(0, (-7.5, -3.4, .05), -150, armR=(-120, -20), head=(-8, 0)); pose(.5, .3, **x.CHEER, head=(-12, 0)); t = A("boats") - .3; ride(t, LK); k.pose(J, t, .02, **{**x.REST, **STEER}); pose(A("downhill"), .25, **x.CHEER, head=(-6, 0)); pose(A("waterfall") - .1, .2, **x.HEAD, head=(-4, 0))
    stand(LK, (LX[1] + LEN * .45, CW + 1.7, land(LX[1] + LEN * .45, CW + 1.7)), 20, body=(24, 0), armR=(-60, -8), armL=(-60, 8)); pose(A("cut") + .1, .2, body=(4, 0), armR=(-120, -10), armL=(-120, 10)); ride(BC0, EL); ride(EL, TB); k.pose(J, BC0, .02, **{**x.REST, **STEER}); pose(A("does"), .25, armL=(-165, 20), elbowL=0, head=(-6, 0)); pose(EL + .1, .2, **STEER, head=(-16, 0)); pose(A("most"), .5, armR=(-140, -10), elbowR=-120, armL=(0, 9), elbowL=0, head=(24, 0), body=(16, 0))
    t = TB; stand(t, (BP.x + 3.4, BP.y - 3.6, .05), -150, armR=(-150, -14), head=(-10, 0)); pose(A("bathtub"), .22, **x.CHEER); pose(SN, .16, **x.HEAD, head=(-14, 0)); k.key(rt, "location", SN + .1, (BP.x + 3.4, BP.y - 3.6, .05), "QUAD"); k.key(rt, "location", LND, (BP.x + 6.0, BP.y - 5.4, .05), "CONSTANT")
    stand(WH, (WX - 6.5, -2.4, .06), 170); pose(A("second") - .1, .25, armR=(-150, -14), head=(-22, 0)); t = LD - .3; ride(t, ST); k.pose(J, t, .02, **{**x.REST, **STEER}); pose(LD, .15, **x.CHEER); pose(LD + .6, .3, **STEER); pose(TU0 + .3, .3, **x.CHEER, head=(-10, 0))
    stand(ST, (WX - 7.6, -2.0, .06), 150, armR=(0, -10), head=(-20, -20)); pose(A("pours"), .15, **x.HEAD, head=(-14, -20)); stand(GE, (WX - 5.6, -2.0, .06), 160); pose(A("gears") + .2, .25, armR=(-150, -14), head=(-20, 0)); pose(A("level") + .1, .25, **x.CHEER, head=(-20, 0))
    stand(RO, (RX - 6.5, 1.1, TOP + .08), 60, head=(-10, 0)); pose(A("ancient"), .22, **x.HEAD, head=(-14, 0)); ride(BT_, HERO); k.pose(J, BT_, .02, **{**x.REST, **STEER}); ride(HERO, END + .2); k.pose(J, HERO, .02, **{**x.REST, **STEER}); pose(HERO + .4, .3, **x.CHEER); x.wave(J, HERO + .9, 14)

    # ------------------------------------------------------------ camera
    w, g = "whip", "glide"; h0 = lambda t: Vector(hang_(t, 0)); L1 = (LX[1] + LX[2]) / 2
    k.shots([
        (0, (-27, -32, 9), (26, 3, 13.0), 35),
        (A("shortcut") - .05, (SX1 + 4, -13, TOP + 4.6), (SX1 + 18, 3, TOP + 1.6), 35, w),
        (A("runs") - .15, (-20, -9.5, 4.4), (22, 3.2, 7.6), 32, w),
        (LK, (L1 - 3.0, -21, lvl(1) + 4.2), (L1 + .2, 2, lvl(1) + .9), 31, "cut"),
        (RI0 - .3, (L1 + 2.2, -18.5, lvl(1) + 3.0), (L1, 2, lvl(1) + .9), 31, w),
        (EL, (-12, -46, 13), (38, 2, 14), 35, "cut"),
        (A("Now", 2) - .1, (LX[2] - 7, -19, 9.5), (LX[3] + 4, 2, 9.4), 31, w),
        (A("thirty-five") - .3, (6, -40, 12), (LX[5] - 1, 0, 13.5), 34, w),
        (TB, (BP.x - 5.5, BP.y - 16.5, 5.0), (BP.x + .3, BP.y, 2.7), 33, "cut"),
        (lift0 - .1, (BP.x - 7, BP.y - 23.5, 3.0), (BP.x + .6, BP.y, 5.6), 30, w),
        (WH, (WX - 17, -30, 8.5), (WX, WY, 12.6), 31, "cut"),
        (A("floating") - .35, (WX - 16.5, WY - 5.5, 7.8), (WX, WY - .3, WZ - ARM + .7), 33, w),
        (A("both") - .12, (WX - 5, -23.5, 12.5), (WX, WY, 12.4), 28, w),
        (A("Now", 3) - .06, (WX + 12, -28, 5.0), (WX, WY, 12.4), 30, w),
        (A("eight") - .4, (WX - 9.5, -15.5, 3.2), (WX - 1.3, -1, 2.0), 29, w),
        (ST, (WX + 19, -31, 5.0), (WX + 10.8, WY, 6.6), 33, "cut"),
        (GE, (WX - 7, -25, 12.5), (WX + .3, WY, 11.6), 25, "cut"),
        (RO, (RX - 23, -27, TOP + 7.5), (RX + 1, 5, TOP + 2.6), 32, "cut"),
        (A("So", 8) - .1, (RX - 5, -33, TOP + 1.0), (RX - 1.0, 0, TOP - 1.0), 32, w),
        (A("climb") - .1, (RX + 14, -30, TOP + 1.5), (RX + 18, 0, TOP - 1.2), 31, "cut"),
        (HERO, (WX - 25, -31, 4.6), (WX + 1.4, WY, 11.6), 28, "cut"),
        (A("only", 3) - .3, (WX - 19, -27, 9.0), (WX, WY, 11.8), 25, g),
        (END, (WX - 13, -30, 10.5), (WX, WY, 11.8), 25, g)])
