"""The Can Opener: the low railroad bridge in Durham, North Carolina. One street corner.
Trucks drive toward -x under the bridge (x -5.6 to 0). The camera stays upstream (+x) and in front (-y). Side street at x 5.5 to 13, tracks along y at x = TX.
FRONT = everything with y < CY: it drops away while the road is dug up. The ground rises to track level behind y = -46, where the next crossing is."""
import bpy, bmesh, functools, math, os, random
from mathutils import Vector, noise
from extras import Extras, RAD
LITE = os.environ.get("LITE") == "1"
CY, RW, BZ, DK, RT, CBX, TH, TL, TW, TX, YC = -3.9, 4.0, 3.6, 4.75, 5.3, 1.3, 4.15, 6.4, 1.22, -2.8, -55
PX0, PX1, PD = -8.0, 7.4, 1.05                       # dug pit: ends and depth
NODES = (9, 22, 40, 62, 90, 130, 180, 250)           # the tracks rise in bands along |y|
OTHER = (40, 80, 125, 175)                           # the other railroad bridges in town
def sm(a, b, v): u = max(0.0, min(1.0, (v - a) / (b - a))); return u * u * (3 - 2 * u)
def G(y): return 4.72 * sm(16, 46, -y)
def band(i, y):
    a = abs(y)
    if i == 0: return 1.0 if a <= NODES[0] else max(0.0, 1 - (a - NODES[0]) / (NODES[1] - NODES[0]))
    lo, c = NODES[i - 1], NODES[i]; hi = NODES[i + 1] if i + 1 < len(NODES) else 1e9
    return max(0.0, (a - lo) / (c - lo)) if a <= c else max(0.0, 1 - (a - c) / (hi - c))
def curl(c, n=44):
    """The peeled lid for a truck that is c metres past the beam: (x, z, normal x, normal z, arc) for each row, front to back, in truck coordinates."""
    p0 = min(TL, c + .45 * min(1, c / .5)) if c > 0 else 0; rows = []
    for j in range(n + 1):
        u = j * TL / n
        if u >= p0: rows.append((u, TH, 0, 1, 0.0)); continue
        q, z, a, s, ds = p0, TH, 0.0, 0.0, .02
        while s < p0 - u: q -= math.cos(a) * ds; z += math.sin(a) * ds; uu = p0 - s; a += ds / (.40 if a < 1.3 else .52 + .13 * uu); s += ds
        rows.append((q, z, math.sin(a), math.cos(a), s))
    return rows

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(31); V = Vector; vis, flash, boxes, beams, inst, bake, tr = x.vis, x.flash, x.boxes, x.beams, x.inst, x.bake, x.track; END = x.END
    k.grade = ("AgX - Medium High Contrast", .30)
    # ================================================================ the clock
    CUT0, CUT1 = A("dig") - .45, A("up", 3) - .55; UP = A("up", 3); FALL = A("Here's") - .1; BEAM = A("steel") + .05; TRICK = A("Here's") + .28; JACK = A("twelve"); LIFT0, LIFT1 = A("whole") - .2, A("inches"); HUMP = A("higher")
    DUSK0, DUSK1 = A("By") - .15, A("road", 2) - .1; WEEK = A("Three"); CON = A("Congrats"); LIGHT = A("red")

    def revis(objs, spans):
        """Own times for parts whose parent already got its times."""
        for o in objs:
            if o.animation_data and o.animation_data.action:
                for c_ in [c_ for c_ in o.animation_data.action.fcurves if c_.data_path == "hide_render"]: o.animation_data.action.fcurves.remove(c_)
        return vis(objs, spans)

    # ================================================================ sky
    k.sky("kloofendal_48d_partly_cloudy_puresky", 215, 1.0, 5.2, 46, 40); n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT")
    tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; l.new(env.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0])
    def look(t, sun, sc, col, st):
        for o, p, v in ((k.sun.data, "energy", sun), (k.sun.data, "color", sc), (tint.inputs[7], "default_value", (*col, 1)), (bg.inputs[1], "default_value", st)): k.key(o, p, t, v, "SINE")
    DAY, DSK, NGT = (5.2, (1, .88, .72), (1, 1, 1), 1.0), (5.2, (1, .54, .24), (1.0, .70, .56), .86), (.5, (.55, .65, 1), (.22, .28, .48), .55)
    look(0, *DAY); look(DUSK0 - .15, *DAY); look(DUSK0 + .3, *DSK); look(DUSK1 - .1, *DSK); look(DUSK1 + .3, *DAY)
    for i in range(3): t = WEEK + .12 + i * .42; look(t - .1, *DAY); look(t + .06, *NGT); look(t + .2, *DAY)

    # ================================================================ materials
    white, dark, black = k.mat("white", "#F1EFE8", .45), k.mat("darkm", "#2A2D31", .5), k.mat("tirem", "#1B1C1E", .8, 0, 0, 0, 0, .2, 60); steel, chrome = k.mat("steel", "#8E969C", .35, 1), k.mat("chrome", "#D9DDE0", .12, 1); glass = k.mat("glass", "#2B4350", .06, .1, 0, .8); lamp, amber, tail = k.mat("lampm", "#FFF6DC", .2, 0, 0, .6, .5), k.mat("amberm", "#F59A14", .3, 0, 0, .5), k.mat("tailm", "#B3161B", .25, 0, 0, .6, .2)
    red, yel, ink = k.mat("red", "#C3261C", .3, 0, 0, .7), k.mat("yelp", "#F4BC12", .35, 0, 0, .5), k.mat("ink", "#1F1E1D", .6); wood = k.tex("wood_planks", 1.5, tint=(1.9, 1.5, 1.05)); cardb = x.island(k.mat("cardb", "#B98A55", .8), .8, 1.15); inner = k.mat("inner", "#C9C4B6", .6)
    asph = x.patchy(x.twoscale(k.tex("asphalt_02", 3.4, tint=(1.22, 1.22, 1.26), spec=.2).copy(), .3), .11, .8, 1.12); newasph = k.tex("asphalt_02", 2.6, tint=(.55, .56, .60), spec=.25); lot = x.patchy(k.tex("asphalt_02", 4.2, tint=(1.5, 1.48, 1.45), spec=.15).copy(), .1, .8, 1.15)
    walk = x.patchy(k.tex("concrete_pavement", 2.2, tint=(1.45, 1.4, 1.3), bump=.8, spec=.2, sat=.7).copy(), .4, .85, 1.08); conc = x.patchy(k.tex("brushed_concrete", 2.8, tint=(1.45, 1.4, 1.3), bump=1.0, spec=.2, sat=.6).copy(), .5, .72, 1.08); brick = x.patchy(k.tex("factory_brick", 2.4, tint=(1.35, .92, .78), bump=1).copy(), .25, .8, 1.1); paint = k.mat("paint", "#E8E7E0", .6); painty = k.mat("painty", "#E3AE18", .6)
    grass = x.patchy(x.twoscale(k.tex("leafy_grass", 2.6, tint=(.55, .84, .32), bump=.8, spec=.1, sat=.85).copy(), .31), .1, .7, 1.15); dirtm = k.tex("brown_mud_dry", 1.2, tint=(.95, .74, .54), bump=1.5, spec=.08, sat=.75); ballm = k.tex("gravel_ground_01", 1.5, tint=(1.0, .95, .9), bump=1.2, spec=.1, sat=.4)
    soil = x.twoscale(x.soil(((-9, (.62, .50, .37)), (-3.6, (.60, .47, .33)), (-3.1, (.62, .33, .19)), (-1.2, (.60, .29, .16)), (-.72, (.36, .25, .17)), (-.40, (.40, .37, .33)), (-.16, (.36, .34, .31)), (.0, (.10, .10, .11)), (.5, (.09, .09, .10))), 2.5, 4.0, .6, -9, .5), .37)
    girdm = x.island(k.mat("girder", "#64706A", .55, .25, 0, 0, 0, .25, 9), .82, 1.1); rust = k.mat("rusty", "#7B4B2E", .8, .2, 0, 0, 0, .4, 12); beamm = k.mat("beamy", "#EDB313", .45, 0, 0, .3, 0, .15, 14); tiem = x.island(k.mat("tie", "#5B4636", .9, 0, 0, 0, 0, .4, 14), .75, 1.2)

    # ================================================================ things that rise with the tracks
    FRONT = x.empty("front"); dropf = lambda t: (0, 0, 0) if t < CUT0 or t > CUT1 + .5 else (0, -2.5 * ((t - CUT0) / .5) ** 2, -13 * ((t - CUT0) / .5) ** 2) if t < CUT0 + .55 else (0, 0, -90) if t < CUT1 else (0, 0, -13 * (1 - sm(CUT1, CUT1 + .5, t)))
    bake(FRONT, "location", dropf, cuts=(CUT0 + .55, CUT1), t0=CUT0 - .2, t1=CUT1 + .8); fr = lambda o: (setattr(o, "parent", FRONT), o)[1]
    for t in (CUT0, CUT1 + .4): k.sound("dirt", t, 3); k.sound("impact", t + .05, 0); k.sound("rock", t + .12, -1)
    def risekeys(i):
        t1 = UP - .05 if i == 0 else A("come") - .45 + .30 * i; hop = [(A("every") + (i - 2) * .32, 3.1), (A("every") + (i - 2) * .32 + .16, 4.2), (A("every") + (i - 2) * .32 + .36, 3.1)] if 2 <= i <= 6 else []
        return [(0, 0), (t1, 0), (t1 + .28, 3.6), (t1 + .45, 3.1)] + hop + [(FALL, 3.1), (FALL + .3, 0), (FALL + .38, .06), (FALL + .46, 0), (LIFT0, 0), (LIFT1, .2), (HUMP - .1, .2), (HUMP + .75, .85), (DUSK0 - .1, .85), (DUSK0, .2)]
    KEYS = [risekeys(i) for i in range(len(NODES))]
    def rises(o, lim=4.0):
        """Mesh in world coordinates: every point above lim follows the tracks."""
        o.shape_key_add(name="Basis"); ys = [abs(q.co.y) for q in o.data.vertices]; lo, hi = min(ys), max(ys)
        for i in range(len(NODES)):
            if (i and hi < NODES[i - 1]) or (i + 1 < len(NODES) and lo > NODES[i + 1]): continue
            s = o.shape_key_add(name=f"r{i}", from_mix=False); s.slider_max = 6
            for q, d in zip(o.data.vertices, s.data):
                if q.co.z > lim: d.co.z += band(i, q.co.y)
            for t, v in KEYS[i]: k.key(s, "value", t, v, "SINE")
        return o
    lift = tr(*KEYS[0])                                  # how far the bridge itself is up
    k.sound("impact", UP + .2, 3); k.sound("metal", UP + .1, 2); [k.sound("metal", A("come") - .2 + i * .6, -4) for i in range(3)]; [k.sound("thud", A("every") + i * .32 + .3, 0) for i in range(4)]; k.sound("impact", FALL + .3, 1)

    # ================================================================ ground
    xs = [-260, -200, -150, -110, -80, -60, -45, -34, -26, -20, -14, -10, PX0, -5.6, 0, 5.2, PX1, 13.3, 18, 24, 32, 42, 55, 70, 90, 120, 160, 210, 260]; yb = [CY, 4.0, 6.4, 9, 14, 20, 30, 45, 70, 110, 170, 260]; yf = sorted([-260, -200, -150, -110, -80, -66, -60, YC] + [-52 + i * 3 for i in range(13)] + [-13.5, -9, -6.4, CY])
    pit = lambda a, b: PX0 < a < PX1 and CY < b < 4.0
    x.grid("ground", xs, yb, lambda a, b: -.01, grass, pit); fr(x.grid("groundf", xs, yf, lambda a, b: G(b) - .01, grass)).data.shade_flat()
    def ribbon(name, pts, half, dz, mat, off=0.0, thick=0.0):
        """Strip along a line of (x, y) points, on the ground."""
        v, f = [], []; m = 4 if thick else 2
        for i, p in enumerate(pts):
            a, b = V(pts[max(0, i - 1)]), V(pts[min(len(pts) - 1, i + 1)]); d = (b - a).normalized(); q = V((-d.y, d.x)); p = V(p); r_, l_ = p + q * (off - half), p + q * (off + half); z = G(p.y) + dz; v += [(r_.x, r_.y, z), (l_.x, l_.y, z)] + ([(l_.x, l_.y, z - thick), (r_.x, r_.y, z - thick)] if thick else [])
        for i in range(len(pts) - 1):
            a = i * m
            for j in range(m if thick else 1): f.append((a + j, a + m + j, a + m + (j + 1) % m, a + (j + 1) % m))
        if thick: f += [(0, 1, 2, 3), tuple(len(v) - q for q in (1, 2, 3, 4))]
        return k.add(name, v, f, mat)
    line = lambda a, b, n_: [(a[0] + (b[0] - a[0]) * i / n_, a[1] + (b[1] - a[1]) * i / n_) for i in range(n_ + 1)]
    for a, b in ((-260, PX0), (PX1, 260)): ribbon("road", line((a, .05), (b, .05), 1), 3.95, .02, asph)
    side_ = [ribbon("side", line((9.25, 3.9), (9.25, 240), 8), 3.75, .021, asph)]; fr(ribbon("sidef", line((9.25, -240), (9.25, CY), 90), 3.75, .021, asph))
    fr(ribbon("cross", line((-260, YC), (-7, YC), 1), 4, .03, asph)); fr(ribbon("cross", line((-14, YC), (5.6, YC), 1), 4, .01, asph)); fr(ribbon("cross", line((12.8, YC), (260, YC), 1), 4, .03, asph))
    for yo in OTHER: ribbon("street", line((-260, yo), (260, yo), 1), 4, .012, asph)
    # sidewalks with curbs, lane marks, stop line, crosswalk
    sw = []
    for a, b in ((-120, -6.2), (-6.2, 5.2), (13.3, 110)): sw += [ribbon("walk", line((a, 5.2), (b, 5.2), 1), 1.2, .13, walk, 0, .16)]; fr(ribbon("walk", line((a, -5.2), (b, -5.2), 1), 1.2, .13, walk, 0, .16))
    for a in (4.9, 13.6): sw.append(ribbon("walk", line((a + (-.55 if a < 9 else .55), 6.4), (a + (-.55 if a < 9 else .55), 240), 6), .85, .13, walk, 0, .16)); [fr(ribbon("walk", line((a + (-.55 if a < 9 else .55), y0), (a + (-.55 if a < 9 else .55), y1), 40), .85, .13, walk, 0, .16)) for y0, y1 in ((-140, -59.4), (-50.6, -6.4))]
    mk = [((a, 0, .033), (2.2, .12, .004)) for a in range(-118, 118, 6) if not (-9 < a < 14.5)] + [((14.3, .05, .033), (.45, 7.4, .004))] + [((13.0 - .0, -3.3 + i * .95, .034), (1.3, .48, .004)) for i in range(8)] + [((a, s * 3.72, .032), (100, .1, .004)) for a in (66, -61) for s in (-1, 1)]
    boxes("marks", mk, paint); my = [((9.25 + s * .12, 14 + i * 12, .033), (.09, 11.9, .004)) for i in range(18) for s in (-1, 1)]; boxes("marksy", my, painty); ar = k.add("arrow", [(20.6, -1.75, .036), (20.6, -2.25, .036), (18.6, -2.25, .036), (18.6, -2.6, .036), (17.6, -2.0, .036), (18.6, -1.4, .036), (18.6, -1.75, .036)], [(0, 6, 3, 1), (3, 6, 5, 4)], paint)
    # section, pit, the soil block that is dug out
    top = [(-60, 0), (PX0, 0), (PX0, -PD), (PX1, -PD), (PX1, 0), (60, 0)]; nt = len(top); SEC = (CUT0 - .02, CUT1 + .5)
    face = k.add("cutface", [(a, CY + .002, b) for a, b in top] + [(a, CY + .002, -7) for a, _ in top] + [(a, CY + .002, -60) for a, _ in top], [(j * nt + i, (j + 1) * nt + i, (j + 1) * nt + i + 1, j * nt + i + 1) for j in range(2) for i in range(nt - 1) if i not in (1, 3)], soil)
    k.add("pitwalls", [(PX0, CY, 0), (PX0, 4, 0), (PX1, 4, 0), (PX1, CY, 0), (PX0, CY, -2), (PX0, 4, -2), (PX1, 4, -2), (PX1, CY, -2)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], soil)
    DIG0, DIG1 = A("dig") + .1, A("deeper", end=True); dep = tr((DIG0, 0), (DIG0 + .55, .45), (DIG1, PD)); pf = lambda a, b: (.09 * noise.noise(V((a * 1.1, b * 1.1, 2))) + .05 * noise.noise(V((a * 3.7, b * 3.7, 5)))); gx, gy = [PX0 + .01 + i * (PX1 - PX0 - .02) / 60 for i in range(61)], [CY + .004 + i * (3.99 - CY) / 24 for i in range(25)]
    floor = x.grid("pitfloor", gx, gy, lambda a, b: -.03 + pf(a, b), dirtm); fface = k.add("pitface", [(a, CY + .004, -.03 + pf(a, CY + .004)) for a in gx] + [(a, CY + .004, -4) for a in gx], [(i, i + 61, i + 62, i + 1) for i in range(60)], soil); DUG = (DIG0 - .02, CUT1 + .55)
    for o in (floor, fface): bake(o, "location", lambda t: (0, 0, -dep(t)), t0=DIG0 - .1, t1=DIG1 + .2); vis([o], [(CUT0 - .02, CUT1 + .55)])
    lid = k.box((PX1 - PX0, 7.9, .3), ((PX0 + PX1) / 2, .05, -.13), asph, 0); vis([lid], [(0, DUG[0])]); patch = k.box((PX1 - PX0, 7.9, .3), ((PX0 + PX1) / 2, .05, -.13), newasph, 0); vis([patch], [(DUG[1], 1e9)])
    seal = boxes("seal", [((PX0, .05, .024), (.14, 7.9, .01)), ((PX1, .05, .024), (.14, 7.9, .01))], black); vis([seal], [(DUG[1], 1e9)])
    stc = x.stones("soilstone", .07, [k.mat(f"stone{i}", c, .85, 0, 0, 0, 0, .3, 25) for i, c in enumerate(("#6E655A", "#574F46", "#7F7466"))], 6); ss = []
    for _ in range(150 if not LITE else 80): a, z = R.uniform(-14, 16), -.6 - 5.5 * R.random() ** 1.2; ss += [inst(stc, (a, CY + .02, z), R.uniform(0, 360), R.uniform(.4, 1.7))] if not (-2.3 < z < -.9) else []
    vis(ss, [SEC])

    # ================================================================ embankment, tracks, bridges
    def loft(name, ys, prof, mats, idx):
        n_ = len(prof(ys[0])); v = [(a, y, z) for y in ys for a, z in prof(y)]; f = [(j * n_ + i, j * n_ + i + 1, (j + 1) * n_ + i + 1, (j + 1) * n_ + i) for j in range(len(ys) - 1) for i in range(n_ - 1)]; o = k.add(name, v, f); [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set("material_index", [idx[i % (n_ - 1) % len(idx)] for i in range(len(f))]); return o
    def spread(a, b, st): m = max(1, round((b - a) / st)); return [a + (b - a) * i / m for i in range(m + 1)]
    wallp = lambda y: [(-6.35, -.6), (-6.35, 4.55), (-6.35, 4.85), (-5.95, 4.85), (-5.95, 4.70), (.15, 4.70), (.15, 4.85), (.55, 4.85), (.55, 4.55), (.55, -.6)]; widx = [0, 1, 1, 1, 2, 1, 1, 1, 0]
    for a, b in [(7.12, OTHER[0] - 6)] + [(p + 6, q - 6) for p, q in zip(OTHER, OTHER[1:])] + [(OTHER[-1] + 6, 250)]: o = rises(loft("bank", spread(a, b, 4), wallp, [brick, conc, ballm], widx)); caps = [k.add("bankend", [(-6.35, y, -.6), (.55, y, -.6), (.55, y, 4.7), (-6.35, y, 4.7)], [(0, 1, 2, 3)], conc) for y in (a, b)]; [rises(c) for c in caps]
    fr(rises(loft("bankf", spread(-48, -7.12, 3), wallp, [brick, conc, ballm], widx))); fr(rises(k.add("bankend", [(-6.35, -7.12, -.6), (.55, -7.12, -.6), (.55, -7.12, 4.7), (-6.35, -7.12, 4.7)], [(0, 1, 2, 3)], conc))); fr(loft("bankfar", spread(-250, -48, 20), lambda y: [(-6, 4.68), (.2, 4.76)], [ballm], [0]))
    def tracks(y0, y1, far):
        o = [loft("ballast", spread(y0, y1, 1.5 if not far else 3), lambda y: [(-5.35, 4.69 if abs(y) < 8 else 3.9), (-5.3, 4.69), (-4.75, 5.08), (-.85, 5.08), (-.3, 4.69), (-.25, 4.69 if abs(y) < 8 else 3.9)], [ballm], [0]), boxes("ties", [((TX, y, 5.10), (2.6, .24, .16)) for y in spread(y0 + .15, y1 - .15, .62)], tiem)]
        for s in (-1, 1): o.append(boxes("rail", [((TX + s * .75, (p + q) / 2, 5.27), (.075, q - p, .10)) for p, q in zip(spread(y0, y1, 1.5), spread(y0, y1, 1.5)[1:])] + [((TX + s * .75, (p + q) / 2, 5.20), (.15, q - p, .03)) for p, q in zip(spread(y0, y1, 1.5), spread(y0, y1, 1.5)[1:])], steel))
        return [rises(q) for q in o]
    tracks(CY, 120, False); tracks(120, 250, True); [fr(o) for o in tracks(-120, CY, False)]
    def span(y0, y1, simple=False):
        """The steel of a bridge between y0 and y1."""
        it, sc = [], []
        for i, g in enumerate((-.18, -1.55, -2.8, -4.05, -5.42)):
            if simple and i in (1, 2, 3): continue
            L, c = y1 - y0, (y0 + y1) / 2; it += [((g, c, 4.13), (.05, L, 1.06)), ((g, c, 3.63), (.42, L, .06)), ((g, c, 4.68), (.42, L, .06))]
            if i in (0, 4): it += [((g + s * .11, y, 4.13), (.17, .05, 1.0)) for y in spread(y0 + .1, y1 - .1, 1.0) for s in (-1, 1)] + ([((g + .03, y, z), (.03, .035, .035)) for y in spread(y0 + .1, y1 - .1, .2) for z in (3.74, 4.52)] if not simple else [])
        o = [boxes("girders", it, girdm, .006 if not simple else 0), boxes("deck", [((TX, (y0 + y1) / 2, 4.73), (5.70, y1 - y0, .08))], conc), beams("handrail", [((a, y0, z), (a, y1, z), .05) for a in (-.06, -5.54) for z in (5.25, 5.7)] + [((a, y, 4.75), (a, y, 5.72), .05) for a in (-.06, -5.54) for y in spread(y0, y1, 1.4)], girdm)]
        return [rises(q, 3) for q in o]
    span(CY, 7.3); FB = [fr(o) for o in span(-7.3, CY)]
    for yo in OTHER: span(yo - 6.3, yo + 6.3, True)
    abm = [boxes("abut", [((TX, s * 7.7, 1.5), (6.9, 1.4, 3.6)), ((TX, s * 7.15, 3.35), (6.7, .5, .12))] + [((g, s * 7.2, 3.49), (.5, .4, .17), 1) for g in (-.18, -1.55, -2.8, -4.05, -5.42)], [conc, rust], .02) for s in (1, -1)]; fr(abm[1])
    scr = [((.035 + .002 * i, R.uniform(-1.6, 1.6), 3.64 + R.uniform(0, .25)), (.004, R.uniform(.3, 1.4), R.uniform(.015, .05))) for i in range(9)]; scm = k.mat("scrape", "#C9CCC8", .35, .6); sc_ = rises(boxes("scrapes", scr, scm), 3); vis([sc_], [(1.6, 1e9)])
    # ivy and stains on the walls near the street
    iv = k.mat("ivy", "#3E6B26", .6); ivm = x.island(iv, .6, 1.4)
    for s_ in (1, -1):
        v_, f_ = [], []
        for _ in range(2600 if not LITE else 900):
            y = 8.2 + abs(R.gauss(0, 3.2)); z = 4.8 - abs(R.gauss(0, 1.5)) * (1 + .5 * math.sin(y * 2)); s = R.uniform(.05, .11); j = len(v_); a = R.uniform(0, 6)
            if z < .1: continue
            v_ += [(.60 + R.uniform(0, .1), s_ * y + s * math.cos(a + q * 1.57), z + s * math.sin(a + q * 1.57)) for q in range(4)]; f_.append((j, j + 1, j + 2, j + 3))
        o = k.add("ivy", v_, f_, ivm); (fr(o) if s_ < 0 else None); rises(o)
    # the crash beam
    CBT = BEAM; cb = []
    for y0, y1 in ((CY, 6.3), (-6.3, CY)):
        c, L = (y0 + y1) / 2, y1 - y0; o = boxes("crash", [((CBX, c, 3.80), (.62, L, .07), 0), ((CBX + .31, c, 3.78), (.07, L, .40), 0), ((CBX - .31, c, 3.78), (.07, L, .40), 0)] + [((CBX + .35, y, 3.78), (.012, .30, .39), 1) for y in spread(y0 + .3, y1 - .3, .68)] + [((CBX + .33, y, z), (.04, .04, .04), 2) for y in spread(y0 + .2, y1 - .2, .34) for z in (3.62, 3.94)], [beamm, ink, steel], .008); cb.append(o)
    br = [boxes("bracket", [((.75, s * 6.15, 3.4), (1.5, .35, .35)), ((1.3, s * 6.15, 1.7), (.4, .4, 3.4)), ((1.3, s * 6.15, .14), (.8, .7, .12))], girdm, .015) for s in (1, -1)]; fr(cb[1]); fr(br[1]); [rises(o, 3.3) for o in cb]
    for o in cb: vis([o], [(CBT - .3, 1e9)]); x.fall(o, CBT, 6, .3, .06)
    for o in br: vis([o], [(CBT - .75, 1e9)]); x.fall(o, CBT - .4, 6, .3)
    flash(beamm, A("crash"), A("beam", 2) + .3); k.sound("impact", CBT, 4); k.sound("metal", CBT + .03, 4); k.sound("thud", CBT - .4, 1); [k.dust(CBT, (CBX, s * 5.8, 3.4), 1.3) for s in (-1, 1)]

    # ================================================================ trucks
    def wheel(r, w, parent, loc):
        e = x.empty("wheel", loc, parent); o = [k.cyl(r, w, (0, 0, 0), black, .04, 36), k.cyl(r * .60, w + .02, (0, 0, 0), white, .02, 24), k.cyl(r * .22, w + .07, (0, 0, 0), chrome, .02, 16)]
        for q in o: q.rotation_euler[0] = math.pi / 2
        o.append(boxes("nuts", [((math.cos(q / 6 * math.tau) * r * .4, sg * (w / 2 + .015), math.sin(q / 6 * math.tau) * r * .4), (.045, .03, .045)) for q in range(6) for sg in (-1, 1)] + [((math.cos(q / 8 * math.tau) * r * .5, sg * (w / 2 + .012), math.sin(q / 8 * math.tau) * r * .5), (.05, .01, .05), 1) for q in range(8) for sg in (-1, 1)], [chrome, dark])); x.par(o, e); return e
    YS = [(-TW, .77), (-TW, .43), (-TW, .20), (-TW, 0), (-.9, 0), (-.6, 0), (-.3, 0), (0, 0), (.3, 0), (.6, 0), (.9, 0), (TW, 0), (TW, .20), (TW, .43), (TW, .77)]
    def lidverts(c, seed):
        rr = random.Random(seed); ph = [rr.uniform(0, 6) for _ in range(4)]; out = []; last = 0
        CUR = curl(c)
        for j, (a, z, nx, nz, s) in enumerate(CUR):
            be = RAD(74) * sm(0, .7, s); am = .055 * min(1, s * 1.6)
            for y, h in YS:
                w = am * (math.sin(y * 4.3 + j * .55 + ph[0]) + .7 * math.sin(y * 7.1 - j * .9 + ph[1]) + .5 * math.sin(j * 1.7 + ph[2])); q = (1 if y > 0 else -1); hh = h * (1 + .12 * math.sin(j * 2.3 + ph[3])) if h > .5 and s > 0 else h
                out.append((a + (-.045 if j == 0 and s == 0 else .045 if j == len(CUR) - 1 else 0) + nx * (w - hh * math.cos(be)), y + (q * hh * math.sin(be) if h else 0) + (q * .012 if h else 0), z + nz * (w - hh * math.cos(be))))
        return out
    CS = (0, .3, .7, 1.2, 1.8, 2.4, 3.0, 3.7, 4.4, 5.1, 5.8, 6.4); LF = [(j * 15 + i, j * 15 + i + 1, (j + 1) * 15 + i + 1, (j + 1) * 15 + i) for j in range(44) for i in range(14)] + [tuple(range(15)), tuple(range(44 * 15 + 14, 44 * 15 - 1, -1))]
    def lidmesh(c, seed, mats): o = k.add("lid", lidverts(c, seed), LF, None, True); [o.data.materials.append(m) for m in mats]; o.data.polygons.foreach_set("material_index", [1 if (i % 14) in (1, 12) and i < 44 * 14 else 0 for i in range(len(LF))]); md = o.modifiers.new("s", "SOLIDIFY"); md.thickness, md.offset = .025, -1; return o
    def parts(name, col, stripe, label, seed, hinge=False, driver=True):
        """A moving truck without its roof. Box front wall at x = 0, cab in front (-x), origin on the ground."""
        T = x.empty(name); cm, sm_ = k.mat("t" + col, col, .3, 0, 0, .6), k.mat("t" + stripe, stripe, .3, 0, 0, .6); bm_ = k.mat("boxw", "#EDEBE3", .4, 0, 0, .3); o = []; add = o.append; F = lambda pts: [(-a, z) for a, z in pts]
        add(x.side("cab", F([(.1, .5), (.1, 1.55), (1.95, 1.55), (2.95, 1.38), (3.1, 1.15), (3.1, .5)]), -1.0, 1.0, cm, .06)); add(x.side("cabroof", F([(.1, 2.28), (.1, 2.42), (1.22, 2.44), (1.42, 2.32), (1.3, 2.28)]), -.98, .98, cm, .04)); add(boxes("cabback", [((-.18, 0, 1.92), (.12, 1.94, .76))], cm, .02))
        add(beams("pillars", [((-1.33, s * .93, 2.33), (-1.97, s * .95, 1.52), .09) for s in (-1, 1)] + [((-.62 - .0, s * .96, 1.5), (-.60, s * .95, 2.32), .03) for s in ()], cm, .01)); wsm = k.mat("wshield", "#BFD6DC", .03, 0, 0, .8, alpha=.28); add(k.add("wind", [(-1.36, -.92, 2.30), (-1.36, .92, 2.30), (-1.96, .94, 1.55), (-1.96, -.94, 1.55)], [(0, 1, 2, 3)], wsm))
        add(boxes("trim", [((-3.14, 0, .62), (.14, 2.08, .24), 0), ((-3.09, 0, 1.0), (.06, 1.15, .30), 1), ((-1.05, 0, 1.45), (1.6, 1.8, .06), 1), ((-.45, -.45, 1.75), (.16, .55, .7), 1), ((-.45, .45, 1.75), (.16, .55, .7), 1)] + [((-3.12, 0, .90 + q * .07), (.04, 1.1, .02), 0) for q in range(4)] + [((-3.06, s * .78, 1.02), (.10, .34, .22), 2) for s in (-1, 1)] + [((-3.02, s * .98, 1.0), (.14, .08, .20), 3) for s in (-1, 1)] + [((-.25, s * 1.008, 1.0), (.018, .02, .9), 1) for s in (-1, 1)] + [((-1.62, s * 1.008, 1.05), (.018, .02, .85), 1) for s in (-1, 1)] + [((-.45, s * 1.02, 1.28), (.2, .04, .05), 0) for s in (-1, 1)] + [((-1.72, s * 1.17, 1.78), (.10, .22, .34), 1) for s in (-1, 1)] + [((-1.7, s * 1.05, 1.62), (.05, .2, .04), 1) for s in (-1, 1)] + [((-3.17, 0, .62), (.02, .5, .16), 4)], [chrome, dark, lamp, amber, white], .012))
        for s in (-1, 1):
            for c_ in (-2.3, 4.5): add(x.side("arch", [(c_ + r_ * math.cos(q / 12 * math.pi), .42 + r_ * math.sin(q / 12 * math.pi)) for r_, qs in ((.56, range(13)), (.47, range(12, -1, -1))) for q in qs], s * .86, s * (1.03 if c_ < 0 else 1.24), dark, .006))
        add(boxes("chassis", [((2.9, s * .42, .74), (6.6, .12, .24)) for s in (-1, 1)] + [((TL + .05, 0, .55), (.12, 2.3, .16)), ((3.2, 0, .93), (TL, 2.42, .12))] + [((1.4, -.95, .66), (1.1, .4, .4)), ((1.4, .95, .66), (1.1, .4, .4))], dark, .012)); add(boxes("tail", [((TL + .1, s * 1.0, .82), (.05, .28, .12)) for s in (-1, 1)], tail, .01))
        if driver: skn, cap = k.mat("skin", "#F0B592", .45), sm_; add(k.ball(1, (-.72, -.45, 2.02), skn, (.15, .14, .17))); add(k.ball(1, (-.74, -.45, 2.10), cap, (.165, .155, .12))); add(k.ball(1, (-.66, -.45, 1.66), k.mat("shirt" + str(seed % 3), ("#7A4B8C", "#4E7A3A", "#A6562B")[seed % 3], .8), (.2, .24, .3)))
        # box walls with a torn upper edge
        rr = random.Random(seed); walls = []
        def torn(L, nm, mats=None):
            m = int(L / .12); px = [L * i / m for i in range(m + 1)]; pz = [3.50 + rr.uniform(-.09, .07) for _ in px]; v = [(p, 0, z) for p, z in zip(px, pz)] + [(p, 0, .98) for p in px]; w = k.add(nm, v, [(i, i + m + 1, i + m + 2, i + 1) for i in range(m)], bm_); w.data.materials.append(inner); md = w.modifiers.new("s", "SOLIDIFY"); md.thickness, md.offset, md.material_offset = .05, -1, 1; return w
        for s in (-1, 1):
            w = torn(TL, "wall"); h = x.empty("hinge", (0, s * TW, .98), T); w.parent = h; w.location = (0, 0, -.98)
            if s > 0: w.modifiers["s"].offset = 1; w.modifiers["s"].material_offset = 1
            dec = [k.box((TL - .1, .012, .55), (TL / 2, s * .008, .40), cm, 0), k.box((TL - .1, .012, .13), (TL / 2, s * .008, .78), sm_, 0)] + [boxes("ribs", [((i * TL / 8, s * .012, 1.24), (.05, .03, 2.45)) for i in range(9)], bm_)]
            tx = k.text(label, .62, (TL / 2, s * .036, 1.55), cm); tx.rotation_euler[2] = 0 if s < 0 else math.pi; tx2 = k.text("MOVERS", .30, (TL / 2, s * .036, 1.08), sm_); tx2.rotation_euler[2] = 0 if s < 0 else math.pi
            for q in (*dec, tx, tx2): q.parent = h
            walls.append(h)
        for a, r_ in ((0, 1), (TL, -1)):
            w = torn(2 * TW, "endwall"); h = x.empty("hinge", (a, 0, .98), T); w.parent = h; w.rotation_euler[2] = math.pi / 2; w.location = (0, -TW, -.98); walls.append(h)
            if a: q = boxes("rolldoor", [((.03, 0, .12 + i * .3), (.03, 2.2, .27)) for i in range(8)], bm_, .01); q.parent = h
        x.par(o, T); W = [wheel(.42, .26, T, (c_, s * (.90 if c_ < 0 else 1.08), .42)) for c_ in (-2.3, 4.5) for s in (-1, 1)]; W += [wheel(.42, .24, T, (4.5, s * .78, .42)) for s in (-1, 1)]; return T, W, walls, (bm_, cm)
    def mover(name, col, stripe, label, pose, t0, t1, seed, B=CBX, free=None, toss=None, lidend=None, driver=True):
        """One truck with a roof that peels as the box front passes x = B. pose(t) -> (x, y, turn). free = time the lid lets go."""
        T, W, walls, mats = parts(name, col, stripe, label, seed, driver=driver); win = dict(t0=max(0, t0 - .1), t1=min(END + .3, t1 + .1)); c = lambda t: max(0.0, min(TL, B - pose(t)[0])) if B is not None else 0.0
        hit = next((t0 + i / 60 for i in range(int((min(t1, END) - t0) * 60)) if c(t0 + i / 60) > .02), None) if B is not None else None
        kick = lambda t: math.sin((t - hit) * 24) * math.exp(-(t - hit) * 3.5) if hit is not None and t > hit else 0
        bake(T, "location", lambda t: (pose(t)[0], pose(t)[1], .035 + .05 * abs(kick(t)) + .008 * math.sin(t * 31)), **win); bake(T, "rotation_euler", lambda t: (.012 * kick(t + .05), .035 * kick(t), pose(t)[2]), **win)
        [bake(w, "rotation_euler", lambda t: (0, pose(t)[0] / .42, 0), **win) for w in W]
        L = lidmesh(0, seed, mats); L.shape_key_add(name="Basis")
        if hit is not None:
            for i, cv in enumerate(CS[1:], 1):
                s = L.shape_key_add(name=f"c{cv}"); s.data.foreach_set("co", [q for p in lidverts(cv, seed) for q in p]); lo, hi = CS[i - 1], CS[i + 1] if i + 1 < len(CS) else 99
                bake(s, "value", lambda t, lo=lo, cv=cv, hi=hi: max(0.0, min((c(t) - lo) / (cv - lo), (hi - c(t)) / (hi - cv) if hi < 99 else 1.0)), t0=max(0, hit - .1), t1=min(END + .3, (free or t1) + .05))
            k.sound("impact", hit, 2 if hit > .2 else -5); k.sound("crash-1", hit + .02, 4 if hit > .2 else -3); k.sound("glass", hit + .1, -6); [k.dust(hit + i * .1, (B + .2, R.uniform(-1.2, 1.2), 3.9), .9, "#CFCBC2", 7) for i in range(4)]
            for i in range(70 if not LITE else 26):         # sparks and torn bits
                t = hit + R.random() * .9; e = k.ball(.02, (0, 0, 0), sparkm); x.throw(e, t, (B + .1, R.uniform(-1.2, 1.2), 3.75), (R.uniform(.5, 5), R.uniform(-3, 3), R.uniform(-.5, 3.5)), .05, life=.45); vis([e], [(t, t + .42)])
            for i in range(22): t = hit + R.random() * .7; e = k.box((R.uniform(.08, .3), R.uniform(.05, .2), .015), (0, 0, 0), mats[i % 2], .002); x.throw(e, t, (B + .3, R.uniform(-1.3, 1.3), 4.0), (R.uniform(1, 6), R.uniform(-4.5, 4), R.uniform(1, 5)), lambda a, b: .16 if abs(b) > 4 else .06, [R.uniform(-9, 9) for _ in range(3)], 1.5); vis([e], [(t, max(t1, t + 2))])
        L.animation_data_create().action = bpy.data.actions.new("lidmove")   # own action: the roof curl already uses the first slot of the shared one
        if free:
            p = pose(free); gx_, gy_, ry, gz_ = (*toss, .08)[:4]; M_ = [V(q) for q in lidverts(c(free), seed)]; cen = sum(M_, V()) / len(M_); E_ = __import__("mathutils").Euler((0, ry, .2)); RM = [E_.to_matrix() @ q for q in M_]; low = min(q.z for q in RM); c1 = E_.to_matrix() @ cen; goal = V((gx_ - c1.x, gy_ - c1.y, gz_ - low)); src_ = V((p[0], p[1], .035))
            def lp(t):
                if t < free: return (pose(t)[0], pose(t)[1], .035 + .05 * abs(kick(t)))
                u = min(1.0, (t - free) / .95); q = src_.lerp(goal, u); q.z = src_.z + (goal.z - src_.z) * u * u + 2.2 * u * (1 - u)
                if gz_ > 1 and t > KN: w = t - KN; q += V((5.5 * w, -15 * w, 7.5 * w - 4.9 * w * w))      # the train knocks it off the tracks
                return tuple(q)
            fly_ = gz_ > 1; bake(L, "location", lp, t0=win["t0"], t1=lidend + .1 if fly_ else free + 1.2); bake(L, "rotation_euler", lambda t: (-1.6 * max(0, t - KN) if fly_ else 0, ry * sm(free, free + .95, t), .2 * sm(free, free + .95, t)), t0=win["t0"], t1=lidend + .1 if fly_ else free + 1.2); k.sound("metal", free + .95, 3); k.sound("thud", free + .97, 1); k.dust(free + .98, (gx_, gy_, gz_ + .1), 1.6)
            if fly_: k.sound("impact", KN, 3); k.sound("metal", KN + .03, 4); k.sound("whoosh", KN + .15, 0)
        else: L.parent = T
        vis([T], [(t0, t1)]); vis([L], [(t0, lidend or t1)]); return T, W, walls, L, hit
    sparkm = k.mat("spark", "#FFB648", .4, 0, 0, 0, 14)
    def brake(t0, t1, a, b, y=0, p=2.0): return lambda t: (b + (a - b) * (1 - max(0, min(1, (t - t0) / (t1 - t0)))) ** p, y, 0)
    def path(*ks): f = tr(*ks, ease=False); return lambda t: (f(t), 0, 0)
    RED, ORG, BLU, GRN, PUR, TEA = ("#C8261D", "#F2C21B"), ("#EE7A17", "#1F4E8C"), ("#2563B0", "#F2C21B"), ("#2E7D46", "#F2F0E6"), ("#6B3FA0", "#F2C21B"), ("#158A8A", "#F2F0E6")
    # 1: already under the beam in frame 1; comes out bald
    p1 = path((-1, 2.0), (0, -1.7), (1.45, -6.45), (2.0, -10.5), (3.4, -34)); mover("t1", *RED, "BIG LOAD", p1, 0, 3.4, 1, B=.14, free=1.30, toss=(8.6, 10.6, .35), lidend=17.0)
    # 2: yours
    H2 = A("there") + .02; p2 = lambda t: (.1 + 12.4 * (H2 - t), 0, 0) if t < H2 else (.1 - 4.9 * (1 - (1 - min(1, (t - H2) / .95)) ** 2.3), 0, 0); T2, _, _, _, _ = mover("t2", *ORG, "WILL IT FIT", p2, 1.5, A("eight") - .35, 2, B=.14, driver=False)
    # 3: another truck, full of sardines
    H3 = A("peeled") - .28; BACK = H3 + .84; p3 = lambda t: (.1 + 11.5 * (H3 - t), 0, 0) if t < H3 else (.1 - 6.35 * (1 - (1 - min(1, (t - H3) / .84)) ** 1.6) + 7.6 * sm(BACK + .02, BACK + .85, t), 0, 0); KN = A("trains") + .10; T3, _, _, L3b, _ = mover("t3", *BLU, "FRESH FISH", p3, H3 - 3.2, A("up", 2) + .15, 3, B=.14, free=BACK, toss=(-2.6, .4, 0, 5.4), lidend=KN + .9)

    # 4: into the crash beam, later falls apart
    H4 = A("hits") - .02; p4 = lambda t: (CBX + 12 * (H4 - t), 0, 0) if t < H4 else (CBX - 4.4 * (1 - (1 - min(1, (t - H4) / .9)) ** 2.4), 0, 0); T4, W4, WL4, L4, _ = mover("t4", *GRN, "ON TIME", p4, H4 - 1.4, CUT0 + .2, 4)
    # 5: breaks the laser, stops, turns off
    LZ = 36.0; H5 = A("breaks") + .05; TU = A("must") - .1; s5 = tr((H5, LZ), (H5 + 1.0, 25.2), (LIGHT + .55, 18.3), ease=False)
    def p5(t):
        if t < H5: return (LZ + 11 * (H5 - t), 0, 0)
        if t < TU: u = min(1, (t - H5) / (LIGHT + .7 - H5)); return (18.4 + (LZ - 18.4) * (1 - u) ** 2, 0, 0)
        d = 5.5 * (t - TU) ** 1.35; r_ = 7.0; q = min(d / r_, math.pi / 2); more = max(0, d - r_ * math.pi / 2); return (18.4 - r_ * math.sin(q), r_ * (1 - math.cos(q)) + more, -q)
    mover("t5", *TEA, "TALL ORDER", p5, A("shoot") + .6, A("some") + .2, 5, B=None)
    # 6: floors it and goes right through
    H6 = A("floor") + .28; p6 = lambda t: (CBX + 14.5 * (H6 - t), 0, 0) if t < H6 else (CBX - 6.9 * (t - H6) - 5 * max(0, t - H6 - .9) ** 2, 0, 0); mover("t6", *PUR, "SPEEDY", p6, H6 - 3.2, H6 + 3.4, 6, free=H6 + .92, toss=(8.4, 11.0, .3), lidend=A("inches"))
    # 7: crunch
    H7 = A("crunch") - .0; p7 = lambda t: (CBX + 11.5 * (H7 - t), 0, 0) if t < H7 else (CBX - 4.7 * (1 - (1 - min(1, (t - H7) / 1.0)) ** 2.3), 0, 0); mover("t7", *BLU, "NO SWEAT", p7, H7 - 2.4, A("camera") - .1, 7)
    # 8: the next one; ends where frame 1 begins
    H8 = END - 1.05; p8 = lambda t: (CBX + 9.5 * (H8 - t), 0, 0) if t < H8 else (CBX - 3.2 * (t - H8) ** .9, 0, 0); mover("t8", *RED, "BIG LOAD", p8, H8 - 3.4, 1e9, 8)
    for t in (2.2, H3 - 1.6, H4 - 1.2, H5 - 1.3, TU, H6 - 1.8, H7 - 1.2, H8 - 1.4): k.sound("engine", t, 0)
    for t, g_ in ((H2 - .75, -1), (H5 + .75, -2), (H6 - 2.0, 1), (H7 - .55, -2)): k.sound("squeal", t, g_)
    k.sound("whoosh", H6 - 1.0, 0); [k.dust(H6 - 1.7 + i * .09, (CBX + 14.5 * (1.7 - i * .09) + 5, R.choice((-1, 1)), .2), .9, "#E4E2DC", 6) for i in range(7)]
    # truck 4 falls open like a cardboard box, a wheel rolls away
    OP = A("not") + .05; vis([L4], [(H4 - 1.4, OP + .02)])
    for h, ax_, sg in zip(WL4, (0, 0, 1, 1), (1, -1, -1, 1)):
        if ax_ == 0 or sg == 1:
            i = 0 if ax_ == 0 else 1; r0 = [0, 0, 0]; r1 = [0, 0, 0]; r1[i] = sg * RAD(102 if ax_ == 0 else 96); d = .0 if ax_ else .1 * (sg > 0); k.key(h, "rotation_euler", OP + d, tuple(r0), "QUAD", "EASE_IN"); k.key(h, "rotation_euler", OP + d + .42, tuple(r1), "QUAD", "EASE_OUT"); r1[i] *= .95; k.key(h, "rotation_euler", OP + d + .52, tuple(r1), "QUAD", "EASE_IN"); r1[i] /= .95; k.key(h, "rotation_euler", OP + d + .62, tuple(r1))
    L4b = lidmesh(4.4, 4, [k.mats["boxw"], k.mats["t" + GRN[0]]]); f4 = p4(OP)[0]; L4b.location = (f4, 0, .035); x.throw(L4b, OP, (f4, 0, .035), (1.4, -.5, 1.0), -1.55, (.25, .3, .1), 1.5, bounce=.1); vis([L4b], [(OP + .02, CUT0 + .2)])
    rw = W4[2]; k.key(rw, "location", OP + .1, tuple(rw.location), "LINEAR"); k.key(rw, "location", OP + 1.5, (rw.location.x + 3.6, rw.location.y - 2.6, .42), "LINEAR"); k.sound("impact", OP + .42, 2); k.sound("wood", OP + .45, 2); k.sound("metal", OP + 1.0, 0); [k.dust(OP + .42, (f4 + 1.5 * i, s * 3, .2), 1.3) for i in range(4) for s in (-1, 1)]

    # cargo: sofa, armchair, boxes, plant; sardines
    def cargo(T, items, t0, t1): [setattr(o, "parent", T) for o in items]; vis(items, [(t0, t1)])
    def cbox(a, b, z, s, r_=0): e = k.box((s, s * .85, s * .8), (a, b, z + s * .4), cardb, .012); e.rotation_euler[2] = RAD(r_); t_ = k.box((s * 1.005, .07, .006), (0, 0, s * .402), k.mat("tape", "#D9C08F", .3), 0); t_.parent = e; return e
    def stack(seed, T, t0, t1, n_=14): r = random.Random(seed); cargo(T, [cbox(.5 + (i % 7) * .85 + r.uniform(-.1, .1), (-.65, .6)[i // 7 % 2] + r.uniform(-.1, .1), 1.0 + .0 * i, r.uniform(.55, .85), r.uniform(-12, 12)) for i in range(n_)] + [cbox(.6 + (i % 6) * .95, r.uniform(-.7, .7), 1.62, r.uniform(.45, .65), r.uniform(-20, 20)) for i in range(6)], t0, t1)
    f2 = A("eight") - .35; cargo(T2, [k.model("sofa_02", (4.7, .3, 1.0), 90, 1.0), k.model("ArmChair_01", (3.0, -.5, 1.0), -60, 1.0), k.model("potted_plant_02", (2.0, .6, 1.0), 0, 1.3), cbox(1.0, -.6, 1.0, .75, 8), cbox(1.1, .6, 1.0, .8, -6), cbox(1.0, -.5, 1.62, .55, 20), cbox(2.1, -.7, 1.0, .6, 0), cbox(3.4, .7, 1.0, .7, 12), cbox(5.8, -.7, 1.0, .7, 4), cbox(5.8, -.6, 1.6, .5, 30)], 2.0, f2)
    stack(4, T4, H4 - 1.4, CUT0 + .2)
    for i in range(16):                                 # your things fly out
        t = H2 + .12 + i * .045; e = cbox(0, 0, 0, R.uniform(.3, .6)) if i % 4 else k.model(("ArmChair_01", "potted_plant_02")[i // 4 % 2], (0, 0, 0), 0, .9); x.throw(e, t, (p2(t)[0] + R.uniform(1.5, 4.5), R.uniform(-.8, .8), 2.9), (R.uniform(-1, 4), R.uniform(-4.8, 3.6), R.uniform(3.5, 7)), lambda a, b: .30 if abs(b) > 4 else .18, [R.uniform(-5, 5) for _ in range(3)], 2.0); vis([e], [(t, A("month") if i % 3 else f2 + .5)])
    silver = x.island(k.mat("sardine", "#A9BAC6", .18, .75, 0, .6), .8, 1.15); backm = k.mat("sardb", "#3C5668", .25, .5, 0, .6)
    fb = [k.ball(1, (0, 0, 0), silver, (1.02, .17, .20)), k.ball(1, (.05, 0, .07), backm, (.92, .135, .155)), k.add("ftail", [(.9, 0, 0), (1.38, 0, .24), (1.26, 0, 0), (1.38, 0, -.24)], [(0, 1, 2), (0, 2, 3)], backm), k.ball(.05, (-.78, -.105, .08), black), k.ball(.05, (-.78, .105, .08), black), k.ball(.075, (-.785, -.085, .08), white), k.ball(.075, (-.785, .085, .08), white)]; fb[2].rotation_euler[0] = 1.2; sard = x.coll("sardine", fb); fi = []
    for lay in range(4):
        for i in range(3):
            for j in range(6): e = inst(sard, (1.13 + i * 2.06 + R.uniform(-.03, .03), -.98 + j * .39 + R.uniform(-.03, .03), 1.25 + lay * .64), 180 * ((i + j) % 2) + R.uniform(-3, 3), R.uniform(.80, .84)); e.rotation_euler[0] = R.uniform(-.2, .2); fi.append(e)
    cargo(T3, fi, H3 - 3.2, A("up", 2) + .15); flash(silver, A("sardines"), A("sardines") + .45); k.sound("splash", A("can") + .1, -7)
    for i in range(12): t = H3 + .3 + i * .06; e = inst(sard, (0, 0, 0), 0, .8); x.throw(e, t, (p3(t)[0] + R.uniform(1, 4), R.uniform(-.8, .8), 3.5), (R.uniform(0, 4), R.uniform(-4, 4), R.uniform(3, 6)), .14, [R.uniform(-4, 4) for _ in range(3)], 1.8); vis([e], [(t, A("up", 2) + .15)])

    # ================================================================ corner lot: every victim stays
    boxes("lot", [((29.5, 22, .03), (26, 27, .06))], lot); boxes("lotmarks", [((22, 9.8 + i * 3.5, .065), (8, .1, .006)) for i in range(8)] + [((36, 9.8 + i * 3.5, .065), (8, .1, .006)) for i in range(8)], paint)
    WR = []
    for i, (cols, lab, c_) in enumerate(((RED, "BIG LOAD", 5.6), (ORG, "WILL IT FIT", 4.9), (BLU, "FRESH FISH", 5.2), (GRN, "ON TIME", 3.6), (PUR, "SPEEDY", 4.4), (TEA, "TALL ORDER", 5.0))):
        T, W, wl, m_ = parts(f"wreck{i}", *cols, lab, 20 + i, driver=False); L = lidmesh(c_, 20 + i, m_); L.parent = T; ob = [T, *T.children_recursive]; WR.append(x.coll(f"wreck{i}", ob))
    LOTS = [(21.5, 11.5, 0, 6.6), (21.7, 15.0, 1, f2 + .3), (21.4, 18.5, 2, A("steel")), (21.6, 22.0, 3, CUT1), (21.5, 25.5, 4, A("inches")), (21.6, 29.0, 5, A("inches"))] + [(35.5 + R.uniform(-.2, .2), 11.5 + i * 3.5, (i * 2 + 1) % 6, A("camera") - .9) for i in range(7)] + [(47 + i * 3.4, 6.9 + (i % 2) * .2, (i + 3) % 6, A("camera") - .9) for i in range(0)]
    for a, b, i, t in LOTS: e = inst(WR[i], (a, b, .07), R.uniform(-3, 3)); vis([e], [(t, 1e9)])
    cn = A("hundred"); b1 = x.sign("180+", 8.0, 3.4, (26.5, 33.4, .1), -25, 2.8, 4.4, mat=k.mat("board5", "#F4F1E6", .6)); vis([b1], [(cn - .32, 1e9)]); x.fall(b1, cn, 7); k.sound("impact", cn, 2); k.dust(cn, (26.5, 33, .4), 2.2)

    # ================================================================ signs, calendar, light, laser
    sgm = k.mat("signy", "#FAB900", .5); S0 = A("sign"); sg = x.empty("sign", (2.9, 8.2, 0)); it = [boxes("sgpost", [((s * 2.3, .15, 2.6), (.22, .22, 5.2)) for s in (-1, 1)], steel, .01), k.box((6.2, .12, 3.6), (0, 0, 4.0), ink, .12), k.box((6.0, .14, 3.4), (0, 0, 4.0), sgm, .11), k.text("LOW CLEARANCE", .56, (0, -.08, 5.15), ink)]
    ta, tb = k.text("11'-8\"", 1.75, (0, -.08, 3.72), ink), k.text("12'-4\"", 1.75, (0, -.08, 3.72), ink); x.par([*it, ta, tb], sg); sg.rotation_euler[2] = RAD(34); vis([sg], [(S0 - .34, 1e9)]); SW = A("inches") + .3; revis([tb], [(SW, 1e9)]); revis([ta], [(S0 - .34, SW)]); x.fall(sg, S0, 9, .34, .1); k.sound("impact", S0, 3); k.sound("thud", S0 + .02, 2); [k.dust(S0, (2.9 + s * 1.9, 8.2 + s * 1.3, .15), 1.5) for s in (-1, 1)]; flash(sgm, A("sign", 1) + .02, A("sign", end=True) + .1)
    def small(loc, rot): return k.group([k.box((.07, .05, 2.5), (0, .05, 1.25), steel, .005), k.box((.95, .035, .95), (0, 0, 2.45), ink, .03), k.box((.88, .045, .88), (0, 0, 2.45), sgm, .03), k.text("LOW", .24, (0, -.03, 2.6), ink), k.text("BRIDGE", .19, (0, -.03, 2.32), ink)], loc, "warn")
    for a in (17, 30, 46): g = small((a, 5.9, .13), 0); g.rotation_euler[2] = RAD(62); vis([g], [(S0 + .1, 1e9)])
    def calendar(loc, rot, pages, times, t0, t1):
        g = x.empty("cal", loc); o = [boxes("calb", [((0, .06, 1.75), (1.9, .1, 2.0), 0), ((0, 0, 2.62), (1.9, .16, .36), 1)] + [((s * .75, .1, .4), (.1, .1, .85), 2) for s in (-1, 1)] + [((-.7 + i * .2, -.09, 2.80), (.05, .05, .16), 3) for i in range(8)], [white, red, wood, chrome], .02)]
        for i, p in enumerate(pages):
            h = x.empty("page", (0, -.012 * (len(pages) - i), 2.42)); q = [k.box((1.76, .01, 1.62), (0, 0, -.83), white, .004)] + [k.text(s_, z_, (0, -.012, y_), ink if j else red) for j, (s_, z_, y_) in enumerate(p)]; x.par(q, h); o.append(h)
            if i < len(times): t = times[i]; k.key(h, "rotation_euler", t, (0, 0, 0), "QUAD", "EASE_IN"); k.key(h, "rotation_euler", t + .16, (-1.9, .1, .1), "LINEAR"); k.key(h, "rotation_euler", t + .5, (-4.4, .9, .7)); k.key(h, "location", t + .1, tuple(h.location), "LINEAR"); k.key(h, "location", t + .5, (R.uniform(-1.6, -1), -1.6, 4.4)); vis(q, [(0, t + .5)]); k.sound("whoosh", t, -9)
        x.par(o, g); g.rotation_euler[2] = RAD(rot); vis([g], [(t0 - .3, t1)]); x.fall(g, t0, 5); k.sound("wood", t0); return g
    cg = calendar((5.0, -5.4, .13), 30, [((m, .62, -.55), ("CRUNCH", .30, -1.2)) for m in ("JAN", "FEB", "MAR", "APR", "MAY")], [A("once") + .1 + i * .2 for i in range(4)], A("reads") + .5, A("month", end=True) + 1.0)
    calendar((5.0, -5.4, .13), 30, [(("WEEK", .42, -.40), (str(i), .85, -1.08)) for i in (1, 2, 3)], [WEEK + .42, WEEK + .84], A("back"), H7 + .02)
    # traffic light on a mast arm, message sign
    LG = x.empty("signal", (4.35, 5.6, 0)); arm = [k.cyl(.13, 6.5, (0, 0, 3.25), steel, .02, 24), beams("mast", [((0, 0, 6.05), (0, -8.6, 6.3), .17), ((0, 0, 6.35), (0, -3.0, 6.18), .07)], steel, .02), k.cyl(.3, .25, (0, 0, .2), conc, .03, 24)]; HOUS = k.mat("housing", "#E2A911", .4, 0, 0, .4); hd, L3 = [], {c: k.mat("lens" + c, h_, .3, 0, 0, .5) for c, h_ in (("r", "#FF2A1C"), ("y", "#FFB400"), ("g", "#19D86B"))}
    for y in (-3.2, -7.7):
        hd.append(boxes("head", [((0, y, 5.45), (.3, .48, 1.42), 0), ((.02, y, 5.45), (.06, .78, 1.72), 1)], [HOUS, black], .03))
        for c, z in (("r", 5.9), ("y", 5.45), ("g", 5.0)): q = k.cyl(.17, .05, (.16, y, z), L3[c], .01, 28); q.rotation_euler[1] = math.pi / 2; hd.append(q); hd.append(k.add("visor", [(p, y + .2 * math.cos(a), z + .2 * math.sin(a)) for p in (.15, .40) for a in [i / 12 * math.pi for i in range(13)]], [(i, i + 1, i + 14, i + 13) for i in range(12)], black))
    LED = k.mat("ledt", "#FFB21E", .4, 0, 0, 0, 7); lb = boxes("ledbox", [((0, -5.45, 5.5), (.28, 2.9, 1.5), 0), ((.145, -5.45, 5.5), (.01, 2.7, 1.32), 1)], [black, k.mat("ledoff", "#0B0C0E", .35, 0, 0, .3)], .03); led = []
    for s_, z in (("OVERHEIGHT", 5.83), ("MUST TURN", 5.17)): q = k.text(s_, .60, (.16, -5.45, z), LED); q.rotation_euler[2] = math.pi / 2; led.append(q)
    x.par([*arm, *hd, lb, *led], LG); vis([LG], [(TRICK - .34, 1e9)]); LON = [(LIGHT + .45, TU + .9), (H7 - 1.2, H7 + 1.0)]; revis(led, LON); x.fall(LG, TRICK, 9, .34, .08); k.sound("impact", TRICK, 1); k.sound("metal", TRICK, 1); k.dust(TRICK, (4.3, 5.6, .2), 1.4)
    YL = A("yellow"); st = [(0, "g"), (LIGHT - .55, "y"), (LIGHT, "r"), (A("Only"), "g"), (YL - .05, "y"), (H6 + .35, "r"), (A("whole"), "g"), (H7 - .75, "y"), (H7 - .1, "r"), (CON + 3, "g"), (H8 - .9, "y")]
    for c, m in L3.items():
        p = m.node_tree.nodes["Principled BSDF"]; p.inputs["Emission Color"].default_value = p.inputs["Base Color"].default_value; e = p.inputs["Emission Strength"]
        for t, s_ in st: k.key(e, "default_value", t, 9.0 if s_ == c else .03, "CONSTANT")
    [k.sound("pop", t, 2) for t, s_ in st[1:]]
    # laser
    LS = A("laser"); lm = k.mat("laserm", "#FF1A12", .4, 0, 0, 0, 22); lgm = k.mat("laserg", "#FF3A2A", .4, 0, 0, 0, 3.0, alpha=.22); post = []
    for s in (1, -1):
        g = k.group([boxes("lpost", [((0, 0, 1.75), (.14, .14, 3.5), 0), ((0, 0, 3.62), (.42, .5, .34), 1), ((0, -s * .27, 3.62), (.2, .06, .2), 2), ((0, 0, .08), (.5, .5, .1), 0)], [steel, HOUS, black], .015)], (LZ, s * 5.0, .13), "laserpost"); vis([g], [(A("shoot") - .3 + .1 * (s < 0), 1e9)]); x.fall(g, A("shoot") + .1 * (s < 0), 6); k.sound("metal", A("shoot") + .1 * (s < 0), -1); post.append(g)
    LZH = 3.75; e1 = tr((LS - .02, 0), (LS + .16, 1), ease=False)
    for r_, m in ((.022, lm), (.085, lgm)):
        o = k.cyl(r_, 1, (0, 0, 0), m, 0, 12); o.rotation_euler[0] = math.pi / 2; o.visible_shadow = False; blocked = lambda t: H5 <= t < H5 + 1.25; ln = lambda t: 9.4 * e1(t) if not blocked(t) else 4.7 - TW; bake(o, "scale", lambda t, ln=ln: (1, 1, max(.01, ln(t))), cuts=(H5, H5 + 1.25), t0=LS - .1, t1=H5 + 1.6); bake(o, "location", lambda t, ln=ln: (LZ, -4.7 + ln(t) / 2, LZH), cuts=(H5, H5 + 1.25), t0=LS - .1, t1=H5 + 1.6); vis([o], [(LS, 1e9)])
    dot = k.ball(.10, (LZ, -TW - .03, LZH), lm, (1, .3, 1)); vis([dot], [(H5, H5 + 1.25)]); k.sound("pop", LS, 3); k.sound("whoosh", LS, -2); k.sound("glass", H5, -3); flash(HOUS, LS, LS + .4)
    # fifty seconds board
    F50 = A("fifty"); cd = k.group([k.box((2.3, .3, 1.5), (0, 0, 2.25), black, .06), k.box((2.1, .02, 1.3), (0, -.155, 2.25), k.mats["ledoff"], .02), boxes("cdp", [((s * .8, .05, .75), (.12, .12, 1.5)) for s in (-1, 1)], steel, .01), k.text("SEC", .3, (.72, -.17, 1.86), LED)], (15.2, -4.9, .13), "count"); cd.rotation_euler[2] = RAD(-24); nums = []
    for i in range(6): q = k.text(str(50 - i), 1.0, (-.25, -.17, 2.3), LED); q.parent = cd; nums.append(q)
    vis([cd], [(F50 - .3, TU + 1.4)]); [revis([q], [(F50 - .3 if i == 0 else F50 + .5 + i * .42, F50 + .5 + (i + 1) * .42 if i < 5 else TU + 1.4)]) for i, q in enumerate(nums)]; x.fall(cd, F50, 5); k.sound("thud", F50, 1); [k.sound("pop", F50 + .92 + i * .42, -5) for i in range(5)]

    # ================================================================ digging: excavator, sewer pipe
    exy = x.empty("exy", (9.4, -2.62, .02)); ey = k.mat("exyel", "#EFA915", .35, 0, 0, .5, 0, .05, 20); eo = []
    for s in (-1, 1): eo += [x.side("track", [(-1.75 + .38 * math.cos(q), .40 + .38 * math.sin(q)) for q in [math.pi / 2 + i / 10 * math.pi for i in range(11)]] + [(1.75 + .38 * math.cos(q), .40 + .38 * math.sin(q)) for q in [-math.pi / 2 + i / 10 * math.pi for i in range(11)]], s * .72, s * 1.2, black, .02), boxes("pads", [((-1.8 + i * .2, s * .96, z), (.13, .52, .04)) for i in range(19) for z in (.80, .015)] + [((-1.5 + i * .6, s * 1.215, .38), (.34, .03, .34)) for i in range(6)], dark, .01)]
    eo += [boxes("house", [((0, 0, .62), (1.6, 1.3, .3), 1), ((.45, 0, 1.45), (2.3, 2.3, 1.1), 0), ((1.62, 0, 1.35), (.35, 2.3, .9), 0), ((.9, -1.16, 1.5), (1.0, .02, .5), 1), ((.9, 1.16, 1.5), (1.0, .02, .5), 1), ((.8, .6, 2.1), (.12, .12, .5), 1)], [ey, dark], .06), x.side("cabx", [(-1.0, 1.0), (.35, 1.0), (.35, 2.75), (-.55, 2.75), (-1.0, 2.0)], -1.12, -.1, ey, .05), x.side("cabg", [(-.85, 1.35), (.2, 1.35), (.2, 2.6), (-.5, 2.6), (-.85, 1.98)], -1.14, -.08, glass, .02), k.add("cabw", [(-1.02, -1.0, 1.2), (-1.02, -.2, 1.2), (-1.02, -.2, 1.98), (-1.02, -1.0, 1.98)], [(0, 1, 2, 3)], glass)]; x.par(eo, exy)
    L1, L2, PV = 4.0, 2.75, V((-1.0, 0, 1.6)); boom = x.empty("boom", tuple(PV), exy); stick = x.empty("stick", (-L1, 0, 0), boom); buck = x.empty("bucket", (-L2, 0, 0), stick)
    bo = [x.side("boomm", [(.15, -.18), (-1.9, .42), (-L1 - .1, -.12), (-L1 - .05, .16), (-1.95, .95), (.0, .22)], -.17, .17, ey, .03), beams("cyl", [((.1, s * .27, -.75), (-1.9, s * .27, .55), .12) for s in (-1, 1)] + [((-1.7, 0, 1.05), (-L1 + .3, 0, .62), .13)], chrome)]; x.par(bo, boom); so = [x.side("stickm", [(.65, .22), (.5, -.12), (-L2, -.10), (-L2, .10), (0, .28)], -.13, .13, ey, .03), beams("cyl2", [((.1, 0, .42), (-L2 + .5, 0, .25), .10)], chrome)]; x.par(so, stick)
    bp = [(.05, .2), (-.28, .12), (-.80, -.12), (-.95, -.55), (-.62, -.98), (-.52, -.92), (-.80, -.52), (-.68, -.2), (-.25, .0)]; bkm = k.mat("bucketm", "#4B4F52", .5, .5, 0, 0, 0, .2, 9); bu = [x.side("bshell", bp, -.46, .46, bkm, .01)] + [x.side("bside", [(.05, .2), (-.28, .12), (-.80, -.12), (-.95, -.55), (-.62, -.98), (-.1, -.35)], s * .44, s * .48, bkm, .01) for s in (-1, 1)] + [boxes("teeth", [((-.57, -.36 + i * .24, -1.05), (.07, .09, .22)) for i in range(4)], steel, .01)]; x.par(bu, buck)
    ST = A("dice") - .02; tgt = [(CUT0, 4.2, 1.8, -10), (DIG0, 3.8, .55, 5), (DIG0 + .3, 2.6, .30, 60), (DIG0 + .55, 3.4, 1.9, 95), (DIG0 + .75, 3.6, .45, 5), (DIG1 - .05, 2.4, .05, 60), (DIG1 + .18, 3.2, 1.9, 90), (ST - .16, 3.1, 1.2, 15), (ST, 2.75, .02, 15), (ST + .1, 2.8, .32, 14), (ST + .25, 2.75, .06, 15), (ST + .9, 3.4, 1.7, 20), (CUT1 + .5, 3.8, 2.2, 20)]; fx, fz, fa = (tr(*[(q[0], q[i]) for q in tgt]) for i in (1, 2, 3))
    def ik(t):
        px_, pz = 9.4 + PV.x, PV.z; f_, z_ = px_ - fx(t), fz(t) - pz; r_ = min(L1 + L2 - .02, math.hypot(f_, z_)); a1 = math.atan2(z_, f_) + math.acos(max(-1, min(1, (L1 ** 2 + r_ ** 2 - L2 ** 2) / (2 * L1 * r_)))); a2 = math.atan2(z_ - L1 * math.sin(a1), f_ - L1 * math.cos(a1)); return a1, a2 - a1, RAD(-fa(t)) - a2
    for o, i in ((boom, 0), (stick, 1), (buck, 2)): bake(o, "rotation_euler", lambda t, i=i: (0, ik(t)[i], 0), t0=CUT0 - .1, t1=CUT1 + .6)
    vis([exy], [(CUT0 + .05, CUT1 + .45)]); [k.sound("engine", CUT0 + .1, 0), k.sound("dirt", DIG0 + .15, 3), k.sound("rock", DIG0 + .5, 1), k.sound("dirt", DIG1 - .1, 3), k.sound("metal", ST, 6), k.sound("impact", ST, 1)]
    clod = x.stones("clod", .09, [dirtm, k.mat("clay", "#9A5030", .95, 0, 0, 0, 0, .5, 14)], 6)
    def clods(t, m, p, sp, up, life=1.2, rest=.05):
        for _ in range(m): e = inst(clod, (0, 0, 0), 0, R.uniform(.6, 2.6)); t_ = t + R.uniform(0, .25); x.throw(e, t_, (p[0] + R.uniform(-.6, .6), p[1] + R.uniform(-.4, .4), p[2]), (R.uniform(-sp, sp), R.uniform(-sp, sp), R.uniform(up * .3, up)), rest, (6, 5, 3), life); vis([e], [(t_, t_ + life)])
    clods(DIG0 + .2, 30, (2.6, -3.0, .1), 2.5, 4.5); clods(DIG1 - .2, 34, (2.4, -3.0, -.4), 2.5, 5, rest=-.8); [k.dust(t, (2.5, -3.1, -.1), 1.4, "#A88A66", 9) for t in (DIG0 + .25, DIG1 - .1)]
    for i in range(14): e = k.box((R.uniform(.4, .9), R.uniform(.3, .7), .14), (0, 0, 0), asph, .02); t = DIG0 + .1 + .04 * i; x.throw(e, t, (R.uniform(0, 5), R.uniform(-3.4, 0), .1), (R.uniform(-2, 1), R.uniform(0, 5), R.uniform(2, 5)), lambda a, b: .2 if b > 4 else -PD + .1, [R.uniform(-4, 4) for _ in range(3)], 1.6); vis([e], [(t, DUG[1])])
    heapm = k.mound((4.0, 5.9, .12), 1.5, 1.0, 5); heapm.scale = (1.2, .7, 1); vis([heapm], [(DIG1, DUG[1])])
    pm = x.patchy(k.tex("brushed_concrete", 1.3, tint=(.62, .47, .38), bump=1.4, spec=.3, sat=.8).copy(), 1.6, .6, 1.25); PZ = -1.50; pg = x.empty("sewer", (0, CY + .20, PZ)); po = [k.cyl(.55, 60, (0, 0, 0), pm, 0, 48)] + [k.cyl(.65, .34, (-28.4 + i * 2.6, 0, 0), pm, .03, 48) for i in range(23)] + [k.cyl(.70, .08, (-28.6 + i * 2.6, 0, 0), rust, .02, 48) for i in range(23)]
    for o in po: o.rotation_euler[1] = math.pi / 2
    po.append(boxes("bolts", [((-28.6 + i * 2.6 + s * .07, math.cos(q / 10 * math.tau) * .62, math.sin(q / 10 * math.tau) * .62), (.05, .07, .07)) for i in range(4, 18) for q in range(10) for s in (-1, 1)], steel, .008)); x.par(po, pg); SR = ST - .25; vis([pg], [(SR, CUT1 + .5)]); SM = A("sewer"); flash(pm, SM, A("main", end=True)); [k.dust(SR + .02 * i, (-6 + i * 1.3, CY - .2, -1.3), 1.0, "#7A6248", 6) for i in range(10)]
    for i in range(70 if not LITE else 34): a = R.uniform(-7, 8); e = inst(clod, (0, 0, 0), 0, R.uniform(1, 3.4)); t = SR + R.uniform(-.05, .2); x.throw(e, t, (a, CY - .25, R.uniform(-2.1, -.9)), (R.uniform(-1, 1), R.uniform(-2.5, -.5), R.uniform(0, 1.5)), -30, (6, 5, 3), 1.2); vis([e], [(t, t + 1.1)])
    stink = "#B4BE8C"; [k.dust(SM + .1 + i * .10, (R.uniform(-1.5, 3.8), CY - .1, -.80), R.uniform(.35, .6), stink, 4) for i in range(20)]; dr_ = k.mat("drip", "#5B6B3A", .1, 0, 0, .8)
    for i in range(24): a = -28.6 + 2.6 * R.randrange(9, 15); t = SM - .6 + i * .11; e = k.ball(.035, (a, CY - .2, PZ - .6), dr_, (1, 1, 1.6)); vis([e], [(t, t + .5)]); k.key(e, "location", t, (a, CY - .3, PZ - .66), "QUAD", "EASE_IN"); k.key(e, "location", t + .5, (a, CY - .3, PZ - 2.4))
    ag = x.sign("100 YEARS OLD", 3.6, .8, (1.9, CY - .5, PZ - 1.60), 0, .40, 0); vis([ag], [(A("hundred-year-old") - .3, CUT1 + .3)]); x.fall(ag, A("hundred-year-old") + .02, 4); k.sound("wood", A("hundred-year-old"))
    ru = x.rule(PD - .06, (3.9, CY - .06, -PD + .06), "z", .17, .33); b3 = x.sign("3 FT", 1.3, .55, (4.95, CY - .1, -.95), 0, .38, 0); [(vis([o], [(A("few") - .3, CUT1 + .3)]), x.fall(o, A("few") + d, 4)) for o, d in ((ru, 0), (b3, .12))]; k.sound("wood", A("few"))

    # ================================================================ up: torn rails, price tags, cash
    [k.dust(UP + .1, (-.2, s * 6.8, 4.2), 1.8) for s in (-1, 1)]; [k.dust(FALL + .3, (.2, s * 6.5, 3.6), 1.6) for s in (-1, 1)]
    for i, yo in enumerate(OTHER): b = x.sign("$$$", 7 + i * 2.2, 3.4 + i, (2.6, yo - 1, 0), 28, 2.6 + i * .8, 7.4 + i * .8, mat=sgm); t = A("every") + i * .32 + .2; vis([b], [(t - .3, FALL + .3)]); x.fall(b, t, 14); k.dust(t, (2.6, yo, .3), 3)
    bill = [k.mat(f"bill{i}", c, .7) for i, c in enumerate(("#6FA36B", "#8DBB82", "#4F8555"))]; rc = random.Random(5); v_, f_, mi = [], [], []; MB = A("millions")
    for i in range(1500 if not LITE else 700): p = V((rc.uniform(-6, 14), rc.uniform(-9, 8), rc.uniform(0, 17))); a = V((rc.gauss(0, 1), rc.gauss(0, 1), rc.gauss(0, .5))).normalized() * .17; b = a.cross(V((rc.gauss(0, 1), rc.gauss(0, 1), rc.gauss(0, 1)))).normalized() * .075; j = len(v_); v_ += [tuple(p - a - b), tuple(p + a - b), tuple(p + a + b), tuple(p - a + b)]; f_.append((j, j + 1, j + 2, j + 3)); mi.append(i % 3)
    cs = k.add("cash", v_, f_); [cs.data.materials.append(m) for m in bill]; cs.data.polygons.foreach_set("material_index", mi); cs.visible_shadow = False; vis([cs], [(MB - .5, FALL + .45)]); k.key(cs, "location", MB - .5, (0, 0, 9), "LINEAR"); k.key(cs, "location", FALL + .5, (0, 0, -3), "LINEAR"); k.sound("whoosh", MB - .3, 0); bk = A("bucks"); b4 = x.sign("$ MILLIONS", 6.4, 1.7, (4.6, 6.0, .13), 30, 1.0, 2.0, mat=k.mat("board6", "#F4F1E6", .6)); vis([b4], [(MB - .3, FALL + .3)]); x.fall(b4, MB, 7); k.sound("impact", MB, 2); flash(k.mats["board6"], bk, bk + .4)

    # ================================================================ twelve jacks on timber stacks
    jm = k.mat("jacky", "#F2A60D", .3, 0, 0, .6); JX = [-.45 - i * .95 for i in range(6)]; JL = [(LIFT0, 0), (LIFT1, .2)]; cribm = x.island(k.tex("wood_planks", 1.2, tint=(1.45, 1.22, 1.0), sat=.75).copy(), .75, 1.15)
    for s in (-1, 1):
        for i, a in enumerate(JX):
            tm = [((0, (q - 1) * .3, .08 + j * .16), (.78, .17, .15)) if j % 2 else (((q - 1) * .3, 0, .08 + j * .16), (.17, .78, .15)) for j in range(16) for q in range(3)]; g = k.group([boxes("crib", tm, cribm, .012), k.cyl(.23, .52, (0, 0, 2.83), jm, .03, 28), k.cyl(.26, .06, (0, 0, 2.60), dark, .01, 28)], (a, s * 5.35, .13), "jack"); pi_ = k.group([k.cyl(.14, .34, (0, 0, 3.02), chrome, .01, 24), k.box((.42, .42, .06), (0, 0, 3.42 - .0), dark, .01), k.cyl(.17, .24, (0, 0, 3.28), steel, .01, 24)], (0, 0, 0), "piston"); pi_.parent = g
            [k.key(pi_, "location", t, (0, 0, v), "SINE") for t, v in JL]; t = JACK - .1 + i * .10 + (.05 if s > 0 else 0); vis([g], [(t - .34, A("road", 2) - .1)]); x.slide(g, t, (13, 0, 0), .32); k.sound("thud", t, -8) if s > 0 else None; k.dust(t, (a, s * 5.35, .2), .6, n=5)
            if s < 0: fr(g)
    flash(jm, JACK + .35, A("jacks", end=True) + .1); k.sound("engine", LIFT0, 1); k.sound("metal", LIFT0 + .2, 0); k.sound("rock", LIFT0 + .5, -2)
    shim = boxes("shim", [((g_, 7.2, 3.62), (.46, .38, .16)) for g_ in (-.18, -1.55, -2.8, -4.05, -5.42)] + [((g_, -7.2, 3.62), (.46, .38, .16)) for g_ in (-.18, -1.55, -2.8, -4.05, -5.42)], chrome, .005); vis([shim], [(LIFT1 - .05, 1e9)]); x.slide(shim, LIFT1 + .12, (2.5, 0, 0), .25)
    r8 = x.rule(.80, (.34, 5.0, 3.02), "z", .16, .20, 55); b8 = x.sign("8 INCHES", 1.9, .55, (.45, 4.75, 1.75), 52, .34, 0); [(vis([o], [(A("eight", 2) - .3, A("Any") + .3)]), x.fall(o, A("eight", 2) + d, 3)) for o, d in ((r8, 0), (b8, .1))]; flash(k.mats["rulea"], A("inches"), A("inches", end=True)); k.sound("wood", A("eight", 2))

    # ================================================================ the next crossing: hump and limousine
    hb = lambda a: 1 - sm(1.6, 6.8, abs(a - TX)); hx = [TX - 8 + i * .4 for i in range(41)]; hp = fr(k.add("hump", [(a, YC + s * 4.02, 4.735 + .56 * hb(a)) for s in (-1, 1) for a in hx], [(i, i + 1, i + 42, i + 41) for i in range(40)], asph)); hs = fr(k.add("humpside", [(a, YC - 4.02, 4.735 + .56 * hb(a)) for a in hx] + [(a, YC - 4.02, 4.6) for a in hx], [(i, i + 41, i + 42, i + 1) for i in range(40)], ballm))
    for o in (hp, hs):
        o.shape_key_add(name="Basis"); s_ = o.shape_key_add(name="hump", from_mix=False); s_.slider_max = 3
        for q, d in zip(o.data.vertices, s_.data): d.co.z += hb(q.co.x) if q.co.z > 4.61 or o is hp else 0
        [k.key(s_, "value", t, v, "SINE") for t, v in KEYS[0] if t >= FALL + .4 or t == 0]
    fr(rises(boxes("crossrail", [((TX + s * .75, YC, 5.325), (.08, 8.2, .05)) for s in (-1, 1)], steel))); hz = lambda a, t: 4.735 + .56 * hb(a) + (lift(t) if t > FALL + .4 else 0) * hb(a)
    hy = boxes("humpmark", [((a_, YC, 4.79), (.4, .14, .02)) for a_ in (-11, -13, -15, 3, 5)], painty); fr(hy)
    for a, s in ((3.6, -1), (-9.2, 1)):
        o = [k.box((.12, .12, 4.0), (0, 0, 2.0), steel, .01), k.cyl(.25, .5, (0, 0, .2), conc, .02, 20)] + [k.box((1.7, .05, .24), (0, -.1, 3.55), white, .01) for _ in range(2)] + [boxes("xlamps", [((q * .42, -.06, 2.75), (.5, .1, .5)) for q in (-1, 1)], black, .1)]; o[2].rotation_euler[1], o[3].rotation_euler[1] = .72, -.72
        for q in (-1, 1): c_ = k.cyl(.17, .05, (q * .42, -.13, 2.75), k.mat(f"xl{q}", "#FF2A1C", .3, 0, 0, 0, .1), .01, 24); c_.rotation_euler[0] = math.pi / 2; o.append(c_)
        ga = x.empty("gate", (0, -.12, 1.1)); gb = boxes("gatearm", [((s * (.4 + i * .5), 0, 0), (.5, .05, .13), i % 2) for i in range(8)], [white, tail], .005); gb.parent = ga; o.append(ga); ga.rotation_euler[1] = -s * RAD(82); g = fr(k.group(o, (a, YC + s * 4.7, 4.75), "crossbuck")); g.rotation_euler[2] = RAD(62)
    for q in (-1, 1):
        e = k.mats[f"xl{q}"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        for i in range(12): k.key(e, "default_value", HUMP + i * .28, 9 if (i % 2 == 0) == (q > 0) else .1, "CONSTANT")
    def car(col, s=0.0, taxi=False):
        """Front looks to -x. s = extra length in the middle."""
        g = x.empty("car"); m = k.mat("car" + col, col, .22, .2, 0, 1); f = lambda pts: [(a + (s if a > 0 else 0), z) for a, z in pts]; o = [x.side("body", f([(-2.1, .34), (-2.16, .80), (-2.0, .98), (-1.1, 1.08), (-.52, 1.55), (.85, 1.58), (1.62, 1.14), (2.06, 1.06), (2.12, .55), (2.05, .34)]), -.88, .88, m, .06), x.side("cwin", f([(-.92, 1.12), (-.46, 1.48), (.80, 1.50), (1.36, 1.14)]), -.895, .895, glass, .02), k.add("cws", [(-1.10, -.72, 1.12), (-1.10, .72, 1.12), (-.55, .62, 1.55), (-.55, -.62, 1.55)], [(0, 1, 2, 3)], glass), k.add("crw", [(1.60 + s, -.70, 1.17), (1.60 + s, .70, 1.17), (.92 + s, .62, 1.58), (.92 + s, -.62, 1.58)], [(3, 2, 1, 0)], glass)]
        np = max(1, int(s / 1.1)); o += [boxes("ctrim", [((-2.15, 0, .52), (.12, 1.76, .2), 0), ((2.12 + s, 0, .54), (.12, 1.76, .2), 0), ((-2.12, 0, .78), (.06, .9, .16), 1), ((2.13 + s, 0, .85), (.03, .42, .14), 4)] + [((-2.08, q * .66, .82), (.12, .34, .15), 2) for q in (-1, 1)] + [((2.09 + s, q * .68, .92), (.08, .34, .14), 3) for q in (-1, 1)] + [((-.95, q * .99, 1.16), (.14, .18, .12), 1) for q in (-1, 1)] + [((-.05 + i * (s + .2) / np, q * .888, 1.0), (.03, .03, 1.1), 1) for i in range(np + 1) for q in (-1, 1)] + [((-.75, q * .885, .75), (.015, .012, .6), 1) for q in (-1, 1)], [chrome, dark, lamp, tail, white], .01)]
        x.par(o, g); W = []
        for c_ in (-1.32, 1.32 + s):
            for q in (-1, 1): e = x.empty("cw", (c_, q * .78, .33), g); p = [k.cyl(.33, .22, (0, 0, 0), black, .04, 32), k.cyl(.2, .24, (0, 0, 0), chrome, .02, 20)]; p.append(boxes("spk", [((math.cos(a) * .12, z * .12, math.sin(a) * .12), (.05, .01, .05)) for a in [i / 5 * math.tau for i in range(5)] for z in (-1, 1)], dark)); [setattr(u, "rotation_euler", (math.pi / 2, 0, 0)) for u in p[:2]]; x.par(p, e); W.append(e)
        return g, W
    LIM, LW = car("#F4F4F1", 4.6); LS0, LS1 = A("higher") - .55, A("hump") - .02; lx = lambda t: -5.2 + 21 * (1 - min(1, (t - LS0) / (LS1 - LS0))) ** 1.7
    def limo(t): a = lx(t); f_, r_ = hz(a - 1.32, t), hz(a + 5.92, t); m_ = max(hz(a + q, t) + .0 for q in (0, 1, 2.3, 3.5, 4.6)) - .22; p = math.atan2(r_ - f_, 7.24); z = f_ + (r_ - f_) * 1.32 / 7.24; mid = z + (r_ - f_) * 2.3 / 7.24; up = max(0, m_ - mid); return a, z + up, p - .055 * math.sin((t - LS1) * 5.5) * sm(LS1 - .1, LS1 + .2, t)
    bake(LIM, "location", lambda t: (limo(t)[0], YC, limo(t)[1] + .01), t0=LS0 - .1, t1=DUSK0 + 1); bake(LIM, "rotation_euler", lambda t: (0, -limo(t)[2], 0), t0=LS0 - .1, t1=DUSK0 + 1); vis([LIM], [(LS0 - .05, DUSK0 + 1)]); [bake(w, "rotation_euler", lambda t: (0, lx(t) / .33 - 9 * max(0, t - LS1), 0), t0=LS0 - .1, t1=DUSK0 + 1) for w in LW]; k.sound("metal", LS1 - .1, 2); k.sound("thud", LS1, 1); k.sound("engine", LS0, -2)
    for i in range(36): t = LS1 - .25 + R.uniform(0, .5); e = k.ball(.018, (0, 0, 0), sparkm); x.throw(e, t, (-2.8 + R.uniform(-.6, .6), YC - .9, 6.0), (R.uniform(-3, 3), R.uniform(-3, 0), R.uniform(0, 3)), 5, life=.4); vis([e], [(t, t + .38)])

    # ================================================================ trains
    lc1, lc2 = k.mat("loco", "#1F2A36", .35, .1, 0, .6), k.mat("locos", "#E3B21A", .35, 0, 0, .5); trc, L_ = [], 17.5
    b = [((TX, 0, 1.15), (2.9, L_, .35), 2), ((TX, 1.4, 2.6), (2.0, 11.2, 2.6), 0), ((TX, -5.9, 2.75), (2.95, 2.9, 2.9), 0), ((TX, -8.0, 1.95), (2.6, 1.4, 1.3), 0), ((TX, 0, .75), (2.2, 5.0, .75), 2), ((TX, 0, 1.40), (3.0, L_, .14), 1), ((TX, 1.4, 3.95), (1.4, 9.5, .18), 2), ((TX, -8.72, 1.95), (2.2, .06, .5), 1), ((TX, -7.37, 3.45), (2.5, .05, .75), 3), ((TX, -8.8, .75), (2.8, .3, .7), 2), ((TX, -8.75, 2.8), (.5, .1, .25), 4)] + [((TX + s * 1.49, -5.9, 3.4), (.03, 1.5, .75), 3) for s in (-1, 1)] + [((TX + s * 1.02, -3.4 + i * 1.05, 2.6), (.03, .85, 1.9), 1 if i % 4 == 3 else 2) for i in range(10) for s in (-1, 1)] + [((TX + s * 1.42, -4 + i * 1.6, 1.95), (.04, .04, 1.0), 1) for i in range(8) for s in (-1, 1)] + [((TX + s * 1.42, 1.6, 2.45), (.04, 11.4, .04), 1) for s in (-1, 1)] + [((TX, 2 + i * 2.0, 4.12), (1.1, 1.1, .2), 2) for i in range(4)]
    lo = [boxes("loco", b, [lc1, lc2, dark, glass, lamp], .03)]
    def bogies(ys): return [boxes("bogie", [((TX + s * .95, y, .52), (.16, 2.8, .4)) for y in ys for s in (-1, 1)], dark, .03)]
    def wh(ys):
        o = []
        for y in ys:
            for s in (-1, 1): c_ = k.cyl(.47, .13, (TX + s * .75, y, .47), steel, .02, 28); c_.rotation_euler[1] = math.pi / 2; o.append(c_)
        return o
    LOCO = x.coll("loco", lo + bogies((-5.6, 5.6)) + wh((-6.8, -5.6, -4.4, 4.4, 5.6, 6.8))); hop = []
    for i, c_ in enumerate(("#8C4A2F", "#4F6B73", "#A08A3C")): m = k.mat("hop" + c_, c_, .6, 0, 0, 0, 0, .2, 12); o = x.side("hop", [(-5.2, 3.9), (5.2, 3.9), (5.2, 2.2), (3.9, 1.15), (-3.9, 1.15), (-5.2, 2.2)], -1.45, 1.45, m, .03); o.rotation_euler[2] = math.pi / 2; o.location.x = TX; hop.append(x.coll(f"hop{i}", [o, boxes("hopr", [((TX + s * 1.5, -4.9 + j * 1.09, 2.65), (.1, .1, 2.3)) for j in range(10) for s in (-1, 1)] + [((TX, 0, 3.95), (3.1, 10.6, .12)), ((TX, 0, .95), (.5, 11.4, .3))], m, .01)] + bogies((-4.0, 4.0)) + wh((-4.8, -3.2, 3.2, 4.8))))
    TRN = x.empty("train"); inst(LOCO, (0, 0, 0), 0, 1, TRN); [inst(hop[i % 3], (0, 15.2 + i * 11.8, 0), 0, 1, TRN) for i in range(7)]
    TT = [(A("trains") - .55, A("up", 2) + 1.9, 20, 27), (CUT0 - 3.2, CUT0 + .05, -8, 26), (A("dinner") - .25, DUSK1 + .4, 8, 24), (A("Durham") - 1.2, A("on") + .5, 20, 26)]                # start, end, first y of the nose, speed (toward -y)
    def ty(t): q = next((q for q in TT if q[0] <= t < q[1]), None); return q[2] - q[3] * (t - q[0]) if q else 400
    bake(TRN, "location", lambda t: (0, ty(t) + 8.9, 5.32 + (lift(t) if t > 50 else 0) + .012 * math.sin(t * 40)), cuts=[q for w in TT for q in w[:2]]); vis([TRN], [(a, b) for a, b, _, _ in TT]); [(k.sound("traincar", a, 2), k.sound("horn", a + .1, -7 if i_ in (0, 2) else -13)) for i_, (a, *_) in enumerate(TT)]
    for a, b, _, _ in TT[:1]: [k.dust(a + .4 + i * .12, (-.1, R.uniform(-5, 5), 3.6), .5, "#8F8474", 4) for i in range(9)]

    # ================================================================ road closed, road open
    OPN = A("opens"); bw, bo_ = white, k.mat("baro", "#F06A12", .4, 0, 0, .3); barr = x.coll("barr", [boxes("bar", [((-.98 + i * .28, 0, z), (.28, .04, .2), i % 2) for i in range(8) for z in (.55, .9, 1.25)] + [((s * .8, 0, .75), (.07, .07, 1.5), 2) for s in (-1, 1)] + [((s * .8, 0, .04), (.09, 1.0, .08), 2) for s in (-1, 1)], [bo_, bw, steel], .006)]); cone = x.coll("cone", [k._mesh("cone", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.18, radius2=.03, depth=.72), bo_, (0, 0, .40), 0, True, True), k.cyl(.135, .12, (0, 0, .42), white, 0, 28), k.box((.46, .46, .05), (0, 0, .025), bo_, .01)])
    CL0 = A("slide") - .2
    for i in range(3): e = inst(barr, (15.2, -2.6 + i * 2.6, .03), 90); vis([e], [(CL0, OPN + .7)]); t = OPN - .05 + i * .1; x.throw(e, t, tuple(e.location), (R.uniform(1, 3), (-3.5, 1.5, 4.5)[i], 8.5), .1, (3, 2, 4), 1.5); k.sound("wood", t, 0)
    for i in range(7): e = inst(cone, (14.2, -3.6 + i * 1.2, .03), R.uniform(0, 90), 1.1); vis([e], [(CL0, OPN + .9)]); t = OPN + .05 + i * .05; x.throw(e, t, tuple(e.location), (R.uniform(-1, 3), R.uniform(-3, 5), R.uniform(5, 8)), .15, (5, 3, 2), 1.4)
    rc_ = x.sign("ROAD CLOSED", 3.0, .75, (16.0, 0, .03), 78, .36, .95, mat=k.mat("board7", "#F4F1E6", .6)); vis([rc_], [(CL0, OPN + .6)]); x.throw(rc_, OPN, (16.0, 0, .03), (2, -3, 9), .1, (2, 3, 1), 1.4); k.sound("whoosh", OPN, 0)
    def drive(col, f_, t0, t1, rot=0, s=0): g, W = car(col, s); g.rotation_euler[2] = RAD(rot); bake(g, "location", lambda t: f_(t), t0=max(0, t0 - .05), t1=t1); vis([g], [(t0, t1)]); [bake(w, "rotation_euler", lambda t: (0, -(t - t0) * 24, 0), t0=max(0, t0 - .05), t1=t1) for w in W]; return g
    drive("#E9C32B", lambda t: (28 - 13.5 * (t - OPN + .3), 1.1, .03), OPN - .3, WEEK + 1.6); drive("#2F6DB3", lambda t: (34 - 14.5 * (t - OPN + .3), -1.2, .03), OPN - .3, WEEK + 1.6); k.sound("car", OPN + .5, 0)
    NB = A("Nobody"); drive("#B9372C", lambda t: (24 - 13 * (t - NB + .5), 1.1, .03), NB - .5, NB + 3.0); drive("#EDEBE4", lambda t: (33 - 13 * (t - NB + .5), -1.2, .03), NB - .5, NB + 3.4); k.sound("car", NB, 0)
    for i, (c_, y0, v0, a, b) in enumerate((("#3C7D4B", 24, 9, 0, 9), ("#D9D6CC", 60, 8, 9, 17), ("#C8621D", 20, 9, 18, 25), ("#2B2F36", 30, 7, 31.5, 40), ("#7FB6C9", 26, 8, 41, 50), ("#C8261D", 24, 9, 55, 63), ("#F1F1EC", 20, 9, 66.5, 74), ("#2F6DB3", 26, 8, 74.2, 81))): drive(c_, lambda t, y0=y0, v0=v0, a=a: (11.0, y0 + v0 * (t - a), .03), a, b, -90)
    for i, (c_, a, b_) in enumerate((("#8B2E2A", -16, 3.1), ("#5E7F94", -24, 3.1), ("#E8E4D8", -33, 3.1), ("#38506B", -20, -3.1), ("#C9A23A", -30, -3.1))): g, _ = car(c_); g.location = (a, b_, .03); (fr(g) if b_ < 0 and False else None)
    for c_, a, b_ in (("#2F6DB3", 6.35, 24), ("#B9372C", 6.35, 32), ("#E8E4D8", 12.2, 40), ("#3C7D4B", 6.35, 47), ("#38506B", 12.2, 55)): g, _ = car(c_); g.location = (a, b_, .03); g.rotation_euler[2] = RAD(90)

    # ================================================================ giant can opener, town sign, camera pole
    CO = A("Can", 2); hr = k.mat("cohandle", "#C9281E", .25, 0, 0, .9); ch = k.mat("cosilver", "#C9CED2", .18, 1); co = x.empty("canopener", (.80, -1.4, 5.75)); w1 = x.gear(.95, .28, 24, ch, .16); w1.location = (-2.3, -.3, 1.0); w2 = k.cyl(.75, .1, (-2.2, -.62, 1.85), ch, .03, 48); w2.rotation_euler[0] = math.pi / 2
    key_ = x.empty("cokey", (-2.3, -.9, 1.0)); kp = [k.cyl(.17, 1.2, (0, .35, 0), ch, .03, 24)]; kp[0].rotation_euler[0] = math.pi / 2; kp += [k.ball(1, (s * .85, -.15, 0), ch, (.78, .11, .42)) for s in (-1, 1)]; x.par(kp, key_)
    co_ = [w1, w2, key_] + [x.side("jaw", [(-3.0, .55), (-2.0, .35), (-.2, .75), (-.2, 1.45), (-1.4, 1.75), (-2.8, 1.65)], -.15, .1, ch, .05)] + [k.tube([(-.4, 0, 1.2), (.8, 0, 1.15 + s * .22), (2.4, 0, 1.15 + s * .62), (4.4, 0, 1.15 + s * .78), (5.4, 0, 1.15 + s * .70)], .30, hr) for s in (-1, 1)] + [k.ball(.32, (5.4, 0, 1.15 + s * .70), hr) for s in (-1, 1)] + [k.cyl(.22, .7, (-.5, 0, 1.15), ch, .04, 28)]; co_[-1].rotation_euler[0] = math.pi / 2; x.par(co_, co)
    co.rotation_euler = (0, RAD(-5), RAD(-90)); co.scale = (.92,) * 3; vis([co], [(CO - .36, 1e9)]); x.fall(co, CO, 12, .36, .12); [k.key(q, "rotation_euler", t, tuple(r_), "LINEAR") for q, r0, r1 in ((key_, (0, 0, 0), (0, 14, 0)), (w1, (0, 0, 0), (0, 14, 0))) for t, r_ in ((CO + .2, r0), (END + 1, r1))]; k.sound("impact", CO, 5); k.sound("metal", CO + .02, 4); k.sound("thunder", CO, -6); [k.dust(CO, (a, b, 5.6), 1.8) for a, b in ((.5, -5), (1.2, 1.5), (1.2, -3), (.2, 0))]; [flash(m, CO + .02, A("Opener", end=True)) for m in (hr, ch)]
    DU = A("North") - .05; grn = k.mat("roadgreen", "#0E6B3C", .4, 0, 0, .3); dg = x.empty("durham", (9.2, -11.0, 0)); x.par([boxes("dpost", [((s * 2.2, .12, 2.2), (.2, .2, 4.4)) for s in (-1, 1)], steel, .01), k.box((6.2, .1, 2.5), (0, 0, 4.0), white, .12), k.box((6.05, .12, 2.35), (0, 0, 4.0), grn, .1), k.text("DURHAM", 1.05, (0, -.07, 4.42), white), k.text("NORTH CAROLINA", .52, (0, -.07, 3.36), white)], dg); dg.rotation_euler[2] = 0; dg.scale = (1.15,) * 3; vis([dg], [(DU - .34, A("over") - .1)]); x.fall(dg, DU, 9); k.sound("impact", DU, 1)
    CX, CYY, CZ = 7.9, -5.6, 4.35; pol = [k.cyl(.07, 4.6, (CX, CYY, 2.3), steel, .01, 20), k.box((.6, .08, .08), (CX - .2, CYY, 4.5), steel, .01)]; cam = x.empty("seccam", (CX - .55, CYY, CZ)); scm_ = k.model("security_camera_01", (0, 0, 0), 0, 1.0); shell = [k.cyl(.17, .75, (0, 0, 0), white, .04, 32), k.cyl(.13, .05, (0, 0, -.39), black, .01, 32), k.cyl(.085, .02, (0, 0, -.42), glass, .004, 24), k.box((.40, .03, .9), (0, .19, .02), white, .01), k.ball(.03, (.10, .10, -.41), k.mat("reclight", "#FF2015", .3, 0, 0, 0, 10))]; x.remove([scm_])
    aim_ = lambda t: V((CBX, 0, 3.4)) - V((CX - .55, CYY, CZ)); q_ = aim_(0).to_track_quat("-Z", "Y"); cam.rotation_mode = "QUATERNION"; cam.rotation_quaternion = q_; x.par(shell, cam); cam.scale = (1.5,) * 3; CM = A("caught") - .3; vis([*pol, cam], [(CM - .8, A("eighty"))]); rl = k.mats["reclight"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]; [k.key(rl, "default_value", CM - .8 + i * .3, 12 if i % 2 else .1, "CONSTANT") for i in range(20)]; k.sound("pop", A("camera"), 2)
    rc2 = random.Random(9); cfm = [k.mat(f"conf{i}", c_, .4, 0, 0, .3, .15) for i, c_ in enumerate(("#C8261D", "#1F6FC0", "#F5C21A"))]; v_, f_, mi = [], [], []
    for i in range(1800 if not LITE else 600): p = V((rc2.uniform(-12, 24), rc2.uniform(-18, 20), rc2.uniform(0, 34))); s = rc2.uniform(.05, .11); a, b = V((rc2.gauss(0, 1), rc2.gauss(0, 1), rc2.gauss(0, 1))).normalized() * s, V((rc2.gauss(0, 1), rc2.gauss(0, 1), rc2.gauss(0, 1))).normalized() * s; j = len(v_); v_ += [tuple(p - a), tuple(p - b), tuple(p + a), tuple(p + b)]; f_.append((j, j + 1, j + 2, j + 3)); mi.append(i % 3)
    cf = k.add("confetti", v_, f_); [cf.data.materials.append(m) for m in cfm]; cf.data.polygons.foreach_set("material_index", mi); cf.visible_shadow = False; vis([cf], [(CON + .3, A("been"))]); k.key(cf, "location", CON + .3, (0, 0, 9), "LINEAR"); k.key(cf, "location", A("been"), (2, .5, -6), "LINEAR"); k.sound("impact", CON, 1)

    # ================================================================ the town
    tr1, tr2 = k.mat("trim1", "#E9E3D3", .6), k.mat("trim2", "#3A4A3F", .5); win = k.mat("win", "#33505E", .08, .1, 0, .9); curt = k.mat("curtain", "#D9D2BD", .8); BR = [brick] + [x.patchy(k.tex("factory_brick", 2.4, tint=t_, bump=1).copy(), .25, .8, 1.1) for t_ in ((1.15, .72, .60), (1.6, 1.3, 1.05), (1.25, 1.05, .98))]
    def house(cx, cy, w, d, h, bi=0, shop=None, name=None):
        z0 = min(G(cy - d / 2), G(cy + d / 2)); H_ = h + 0; nf = max(1, round((h - .8) / 3.6)); fh = (h - .9) / nf; it = [((cx, cy, z0 + H_ / 2 - 1), (w, d, H_ + 2), 0), ((cx, cy, z0 + h + .1), (w + .5, d + .5, .35), 1), ((cx, cy, z0 + h - .45), (w + .25, d + .25, .25), 1), ((cx, cy, z0 + .35), (w + .16, d + .16, .7), 2), ((cx, cy, z0 + h + .24), (w - .5, d - .5, .1), 5)]
        faces = [((cx, cy - d / 2), (1, 0), (0, -1), w), ((cx + w / 2, cy), (0, 1), (1, 0), d)] + ([((cx - w / 2, cy), (0, 1), (-1, 0), d)] if cx > 14 else []) + ([((cx, cy + d / 2), (1, 0), (0, 1), w)] if cy < -8 else [])
        for (fx_, fy), (ux, uy), (nx, ny), L in faces:
            m_ = max(1, int(L / 3.1)); pt = L / m_
            for i in range(m_ + 1): u = -L / 2 + i * pt; it.append(((fx_ + ux * u + nx * .08, fy + uy * u + ny * .08, z0 + h / 2), (.42 if ux else .16, .16 if ux else .42, h - .9), 0))
            for i in range(m_):
                u = -L / 2 + (i + .5) * pt
                for f_ in range(nf):
                    z = z0 + .75 + f_ * fh + fh * .5; hh, ww = fh * .62, 1.45; bx = lambda e, wx, wz, dz=0, du=0, mt=1: it.append(((fx_ + ux * (u + du) + nx * e, fy + uy * (u + du) + ny * e, z + dz), (wx if ux else .1, .1 if ux else wx, wz), mt))
                    bx(.0, ww + .18, hh + .16); bx(.02, ww, hh, mt=3); bx(.04, .06, hh); bx(.04, ww, .06, dz=hh * .1); bx(.07, ww + .4, .16, dz=-hh / 2 - .1); bx(.05, ww + .4, .24, dz=hh / 2 + .16)
                    if (i * 7 + f_ * 3) % 4 == 1: bx(.025, ww * .9, hh * .35, dz=hh * .3, mt=4)
        o = [boxes("house", it, [BR[bi], tr1 if bi != 2 else tr2, conc, win, curt, lot])]
        r = random.Random(int(cx * 7 + cy)); o.append(boxes("roofbits", [((cx + r.uniform(-w, w) * .3, cy + r.uniform(-d, d) * .3, z0 + h + .7), (r.uniform(1, 2.4), r.uniform(1, 2.4), r.uniform(.8, 1.6))) for _ in range(4)], steel, .03))
        if name: q = k.text(name, min(1.5, w / (len(name) * .72)), (cx, cy - d / 2 - .2, z0 + h - 1.6), tr1); o.append(q)
        if cy + d / 2 < CY + .1: [fr(q) for q in o]
        return o
    B_ = [(-20, 17, 24, 14, 12.5, 0, "LEAF WAREHOUSE"), (-46, 16, 22, 12, 9, 1), (-19, 58, 20, 24, 15, 1), (-20, 100, 22, 28, 11, 2), (-19, 150, 20, 26, 17, 0), (30, 47, 30, 20, 13, 1, "TOBACCO CO."), (28, 84, 26, 26, 16, 0), (27, 128, 24, 30, 12, 3), (28, 182, 26, 34, 18, 1), (61, 17, 22, 20, 11, 2), (88, 18, 22, 22, 14, 0), (116, 16, 24, 18, 10, 1), (62, 52, 24, 24, 14, 3), (-75, 18, 26, 16, 14, 0), (-104, 17, 24, 18, 11, 3),
         (-20, -17, 22, 13, 9, 1), (-47, -18, 24, 14, 13, 0), (-76, -18, 24, 16, 10, 2), (30, -18, 24, 14, 10, 0), (57, -18, 22, 14, 13, 1), (84, -18, 22, 16, 11, 3), (112, -18, 24, 16, 14, 0), (-22, -72, 20, 18, 11, 0), (-48, -73, 22, 20, 14, 1), (-20, -100, 22, 20, 9, 2), (26, -76, 18, 18, 10, 1), (-50, -40, 18, 14, 9, 0)]
    [house(*b_[:6], None, b_[6] if len(b_) > 6 else None) for b_ in B_]
    for i, (a, b, w_, d_, h_) in enumerate(((-52, 175, 16, 16, 52), (-30, 205, 18, 16, 66), (-70, 215, 20, 18, 44), (52, 215, 18, 18, 58), (75, 190, 16, 16, 42), (12, 262, 22, 18, 74), (40, 270, 18, 18, 50), (-100, 190, 20, 20, 38), (-14, 285, 16, 16, 46))):
        m = k.mat(f"tower{i}", ("#B9B2A6", "#8FA3AF", "#A99C8A", "#8D9196", "#7E8F98", "#A08874", "#C3BCAD", "#9AA7A6", "#B4A894")[i], .5); it = [((0, 0, h_ / 2), (w_, d_, h_), 0), ((0, 0, h_ + .9), (w_ * .6, d_ * .6, 3), 0)]
        for z in range(2, int(h_) - 1, 3): it += [((0, -d_ / 2, z + .5), (w_ - 1, .12, 1.6), 1), ((w_ / 2, 0, z + .5), (.12, d_ - 1, 1.6), 1)]
        it += [((-w_ / 2 + .5 + q * (w_ - 1) / 6, -d_ / 2 - .05, h_ / 2), (.35, .3, h_), 0) for q in range(7)] + [((w_ / 2 + .05, -d_ / 2 + .5 + q * (d_ - 1) / 6, h_ / 2), (.3, .35, h_), 0) for q in range(7)]; o = boxes("tower", it, [m, glass]); o.location = (a, b, 0)
    # brick smokestack with the name of the town
    stk = k._mesh("stack", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=2.0, radius2=1.35, depth=36), brick, (-14, 36, 18), 0, True, True); k.cyl(1.6, .8, (-14, 36, 35.8), conc, .1, 40); [k.text(c_, 2.6, (-14 + .72, 36 - 1.95 + i * .055, 32 - i * 3.0), white) for i, c_ in enumerate("DURHAM")]; [setattr(o, "rotation_euler", (math.pi / 2, 0, RAD(24))) for o in bpy.data.objects if o.name.startswith("text") and o.type == "FONT" and len(o.data.body) == 1 and o.data.size > 2.5]
    leaf = 5200 if not LITE else 900; OAK = [x.tree(i + 1, h, w, leaf) for i, (h, w) in enumerate(((8.5, 3.4), (7.2, 2.9), (10, 4.0)))]; BUSH = [x.tree(7, 1.5, 1.0, 900 if not LITE else 300), x.tree(8, 1.1, .9, 900 if not LITE else 300)]
    TREES = [(15.6, 9.0 + i * 11) for i in range(18)] + [(3.0, 14 + i * 12) for i in range(16)] + [(18.5 + i * 10, 7.6) for i in range(9)] + [(-9.5 - i * 9, 7.4) for i in range(10)] + [(18.5 + i * 9, -7.8) for i in range(10)] + [(-9.5 - i * 9, -7.8) for i in range(10)] + [(15.8, -16 - i * 9) for i in range(9)] + [(2.6, -20 - i * 9) for i in range(3)] + [(2.8, -66 - i * 9) for i in range(4)] + [(-8.6, -18 - i * 8) for i in range(4)] + [(-9.5 - i * 9, -61.5) for i in range(6)] + [(-9.5 - i * 9, -48.5) for i in range(5)] + [(-8.7, 12 + i * 11) for i in range(18)] + [(44, 12), (44, 20), (44, 28), (44, 36)]
    for i, (a, b) in enumerate(TREES):
        if a == 18.5 and b == 7.6 or (13 < a < 17 and 9 <= b < 32) or (b == -7.8 and 0 < a < 56) or (b == 7.6 and a == 38.5): continue
        e = inst(OAK[i % 3], (a, b, G(b)), R.uniform(0, 360), R.uniform(.62, .95)); (fr(e) if b < CY else None)
    for i in range(130 if not LITE else 50):
        a, b = R.choice(((R.uniform(-240, 240), R.uniform(215, 255)), (R.uniform(-240, -125), R.uniform(-120, 200)), (R.uniform(130, 240), R.uniform(-120, 200)), (R.uniform(-120, 120), R.uniform(-240, -112)))); e = inst(OAK[i % 3], (a, b, G(b)), R.uniform(0, 360), R.uniform(1.0, 1.9)); (fr(e) if b < CY else None)
    for i in range(46): s = R.choice((-1, 1)); a, b = R.choice(((1.3, s * R.uniform(9, 33)), (-7.1, s * R.uniform(9, 33)), (R.uniform(17, 45), 7.6))); e = inst(BUSH[i % 2], (a, b, G(b)), R.uniform(0, 360), R.uniform(.5, 1.0)); (fr(e) if b < CY else None)
    x.hills(300, 60, "#6E8A78", 4, base=16, step=20, rough=.004)
    # poles, wires, lamps, hydrant, cans, meters
    pw, wr = {0: [], 1: []}, {0: [], 1: []}; PY = [-128, -106, -84, -62, -40, -18, 31, 53, 75, 97, 119, 141, 163]
    for y in PY: z = G(y); j = int(y < CY); pw[j] += [((14.9, y, z + 4.9), (.26, .26, 9.8)), ((14.9, y, z + 9.1), (2.3, .12, .14)), ((14.9, y, z + 8.2), (1.7, .12, .14))] + [((14.9 + q, y, z + 9.26), (.08, .08, .2)) for q in (-1.05, -.5, .5, 1.05)] + [((14.55, y - .1, z + 7.4), (.42, .42, .8))]
    for q in (-1.05, -.5, .5, 1.05):
        for a, b in zip(PY, PY[1:]): j = int(a < CY); wr[j] += [((14.9 + q, a + (b - a) * i / 8, G(a) + (G(b) - G(a)) * i / 8 + 9.36 - 2.4 * (i / 8) * (1 - i / 8)), (14.9 + q, a + (b - a) * (i + 1) / 8, G(a) + (G(b) - G(a)) * (i + 1) / 8 + 9.36 - 2.4 * ((i + 1) / 8) * (1 - (i + 1) / 8)), .028) for i in range(8)]
    pwm = k.tex("wood_planks", 1.3, tint=(.9, .72, .56)); [boxes("poles", pw[0], pwm, .01), beams("wires", wr[0], black), fr(boxes("polesf", pw[1], pwm, .01)), fr(beams("wiresf", wr[1], black))]
    lampc = x.coll("slamp", [k.cyl(.06, 4.6, (0, 0, 2.3), dark, .01, 16), k.cyl(.14, .6, (0, 0, .3), dark, .04, 16), k.ball(.24, (0, 0, 4.8), k.mat("globe", "#FFF4DA", .3, 0, 0, .4, 1.2)), k.cyl(.12, .1, (0, 0, 4.58), dark, .02, 16)])
    for a in (-34, -24, -14, 26, 38, 50, 62): inst(lampc, (a, 6.1, .13)); fr(inst(lampc, (a, -6.1, .13)))
    k.model("fire_hydrant", (14.0, 5.6, .13), 200, 1.0, only=0); fr(k.model("fire_hydrant", (3.3, -4.6, .13), 20, 1.0, only=0)); k.model("metal_trash_can", (4.7, 6.0, .13), 0, 1.0); [k.model("metal_trash_can", (19 + i * .8, 8.1, .1), 40 * i, 1.0) for i in range(2)]
    fr(k.model("shrub_02", (2.2, -9.2, 0), 0, 1.0)); [k.model("shrub_04", (1.4 + (i % 2) * .5, 9 + i * 1.9, 0), i * 70, 1.2) for i in range(6)]
    mt = x.coll("meter", [k.cyl(.035, 1.1, (0, 0, .55), steel, .004, 12), k.box((.16, .12, .3), (0, 0, 1.25), dark, .04)]); [inst(mt, (a, 4.35, .13)) for a in range(-34, -12, 5)]; [inst(mt, (a, 4.35, .13)) for a in range(24, 34, 5)]
    # birds, leaves
    wing = k.mat("bird", "#39404A", .8)
    for i in range(11):
        p = k.add("bird", [(-.35, 0, 0), (0, -.07, .03), (.3, 0, 0), (0, .07, .03), (0, 0, -.07)], [(0, 1, 3), (1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)], wing); fl_ = R.uniform(8, 11); ph0 = R.uniform(0, 6)
        for s in (-1, 1): w_ = k.add("wing", [(-.14, 0, 0), (.16, 0, 0), (.05, s * .5, .02), (-.22, s * .95, 0)], [(0, 1, 2, 3)], wing); w_.parent = p; fc = w_.driver_add("rotation_euler", 0); fc.driver.expression = f"{s}*.65*sin(frame/30*{fl_:.2f}+{ph0:.2f})+{s}*.1"
        r0, hh, w0, a0 = R.uniform(12, 32), R.uniform(10, 19), R.uniform(.2, .32), R.uniform(0, 6); bake(p, "location", lambda t, r0=r0, hh=hh, w0=w0, a0=a0: (2 + r0 * math.cos(w0 * t + a0), 20 + r0 * math.sin(w0 * t + a0), hh + math.sin(t + a0))); bake(p, "rotation_euler", lambda t, w0=w0, a0=a0: (.25, 0, w0 * t + a0 + math.pi / 2)); p.scale = (.8,) * 3
    lfm = [k.mat(f"fall{i}", c_, .7) for i, c_ in enumerate(("#B9762B", "#8E9A33", "#A8482A"))]; v_, f_, mi = [], [], []
    for i in range(1500 if not LITE else 500): p = V((R.uniform(-170, 30), R.uniform(-16, 30), R.uniform(.05, 1) ** 2 * 7)); a, b = V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized() * .06, V((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized() * .05; j = len(v_); v_ += [tuple(p - a), tuple(p - b), tuple(p + a), tuple(p + b)]; f_.append((j, j + 1, j + 2, j + 3)); mi.append(i % 3)
    lv = k.add("leavesfly", v_, f_); [lv.data.materials.append(m) for m in lfm]; lv.data.polygons.foreach_set("material_index", mi); k.key(lv, "location", 0, (0, 0, 0), "LINEAR"); k.key(lv, "location", 82, (150, 6, 0), "LINEAR"); vis([lv], [(0, CUT0), (CUT1 + .4, 1e9)])

    # ================================================================ the builder
    J = k.builder((0, 0, 0)); fx_ = lambda a, b, z, r_=0: (lambda t: ((a, b, z), r_)); SEAT = lambda t: ((p2(t)[0] - .78, -.47, .035 + .52), -90)
    pos = [(0, fx_(0, -60, -50)), (2.05, SEAT), (H2 + 1.45, fx_(5.0, 6.0, .13, 20)), (A("eleven") - .2, fx_(6.3, 5.6, .13, 30)), (A("About") + .3, fx_(6.4, -5.7, .13, 40)), (H3 - .3, fx_(3.4, -5.3, .13, -60)), (A("So", 2) - .1, fx_(3.6, -5.2, .13, 30)), (CUT0, fx_(0, -60, -50)), (CUT0 + .7, lambda t: ((-.9, CY + .9, -dep(t) + .04), 12)), (CUT1 + .15, fx_(4.4, -4.9, .13, 60)), (MB - .5, fx_(5.6, -2.0, .03, 20)), (FALL + .3, fx_(33.6, -5.2, .13, 60)), (A("light") + .2, fx_(13.5, -5.0, .13, 40)), (A("Only") - .1, fx_(3.2, -5.2, .13, 60)), (CL0 + .1, lambda t: ((-1.6, -1.2 - .0, .03), 40)), (A("Any") + .2, fx_(3.0, YC - 5.0, 4.88, 60)), (DUSK0 + .3, fx_(4.0, -5.1, .13, 150)), (OPN - .7, fx_(17.2, -4.8, .13, 30)), (WEEK - .3, fx_(6.6, -5.6, .13, 30)), (CON - .4, fx_(3.4, -5.2, .13, 40)), (CO - .5, fx_(-.45, 3.7, 4.82, 40)), (A("on") + .2, fx_(17.4, 9.2, .06, 20)), (A("still") - .5, fx_(4.2, -5.2, .13, 30))]
    sch = [(a, pos[i + 1][0] if i + 1 < len(pos) else 999, f_) for i, (a, f_) in enumerate(pos)]
    def Bp(t): return next(f_(t) for a, b, f_ in sch if a <= t < b)
    cuts = [a for a, _, _ in sch if a > 0]; bake(J["root"], "location", lambda t: tuple(Bp(t)[0][:2]) + (Bp(t)[0][2] + (.2 if CO - .5 < t < A("on") + .2 else 0),), cuts); bake(J["root"], "rotation_euler", lambda t: (0, 0, RAD(Bp(t)[1])), cuts); REST, CH, HD = x.REST, x.CHEER, x.HEAD
    def side(p): return {n_: (v[0], -v[1]) if n_[:3] == "arm" and isinstance(v, tuple) and abs(v[0]) < 90 and abs(v[1]) >= 20 else v for n_, v in p.items()}
    stand = lambda t, **p: k.pose(J, t + .01, .03, **side({**REST, **p})); P_ = lambda t, d=.2, **p: k.pose(J, t, d, **side(p)); pt = {i: a for i, (a, _) in enumerate(pos)}; SHR = dict(armR=(-25, -60), armL=(-25, 60), elbowR=-50, elbowL=-50, head=(4, 0))
    SIT = dict(legL=-88, legR=-88, kneeL=60, kneeR=60, armR=(-60, -8), armL=(-60, 8), elbowR=-25, elbowL=-25); stand(2.05, **{**SIT, "armL": (-60, 62), "elbowL": -80, "head": (0, 50)}); [P_(2.4 + i * .24, .23, armL=(-60, 95 if i % 2 else 62), elbowL=-100 if i % 2 else -40) for i in range(7)]; P_(4.1, .2, armL=(-60, 8), elbowL=-25, head=(-14, 0)); P_(H2 + .02, .12, armR=(-150, -30), armL=(-150, 30), elbowR=-95, elbowL=-95, head=(24, 0), body=(14, 0))
    stand(pt[2], **HD, head=(8, 0)); P_(pt[2] + .6, .2, **{**REST, "armR": (-160, -14), "head": (-22, 0)}); stand(pt[3], armR=(-40, 70), armL=(-160, 20), head=(-16, 20)); [P_(A("Nobody") - .1 + i * .25, .24, armL=(-165, 40 if i % 2 else 5), armR=(-165, -40 if i % 2 else -5), body=(-4, 6 * (-1) ** i)) for i in range(6)]
    stand(pt[4], armR=(-110, -20), head=(4, 20)); P_(A("month") - .1, .2, **{**REST, **SHR}); stand(pt[5], **REST); P_(H3 + .05, .12, **{**REST, **HD, "body": (-12, 0)}); P_(A("sardines"), .2, **{**REST, "armR": (-70, -10), "elbowR": -120, "head": (10, 0)}); P_(A("trains") - .1, .2, **{**REST, **HD, "head": (-34, 0)})
    stand(pt[6], armR=(-150, -14), armL=(-150, 14)); [P_(A("steel") + i * .2, .19, armR=(-150 + 40 * (i % 2), -14), armL=(-150 + 40 * (i % 2), 14)) for i in range(4)]; P_(A("take"), .2, **REST); P_(H4 + .05, .12, **{**REST, "armR": (-130, -40), "armL": (-130, 40), "body": (-14, 0)}); P_(A("That's") + .3, .25, **{**REST, "armR": (-150, -14)}); P_(A("bridge", 2), .2, **{**REST, **CH}); x.wave(J, A("bridge", 2) + .25, 3, .25); P_(OP + .15, .2, **{**REST, **HD}); P_(OP + .75, .2, **{**REST, **SHR})
    stand(pt[8], armR=(-150, -20), armL=(0, 9), head=(6, -40)); P_(ST + .05, .12, **{**REST, "armR": (-130, -40), "armL": (-130, 40), "body": (-12, 0), "head": (0, -40)}); P_(A("There's"), .25, **{**REST, "head": (34, 0), "body": (22, 0), "armR": (-35, -10)}); [P_(A("There's") + .3 + i * .22, .2, armR=(-60 if i % 2 else -25, -8)) for i in range(4)]; P_(SM + .25, .2, **{**REST, "armR": (-95, 18), "elbowR": -105, "head": (-8, 20), "body": (-10, 0)}); [P_(SM + .6 + i * .2, .19, armL=(-110, 40 if i % 2 else 5)) for i in range(5)]
    stand(pt[9], armR=(-20, -14), armL=(-20, 14), body=(16, 0)); P_(UP - .12, .22, armR=(-172, -12), armL=(-172, 12), body=(-8, 0), head=(-20, 0)); x.wave(J, UP + .5, 4, .25); stand(pt[10], **HD); P_(MB + .1, .2, **{**REST, "armR": (-150, -40), "armL": (-150, 40), "head": (-20, 0)}); P_(bk, .2, **{**REST, **HD}); stand(pt[11], armR=(-90, -8), head=(-10, 30)); P_(LS - .15, .15, armR=(-92, 8), elbowR=0); P_(A("across"), .2, **{**REST, **CH})
    stand(pt[12], armR=(-150, 14), head=(-14, 0)); [P_(F50 + .1 + i * .42, .2, armR=(-95, 8 - 20 * (i % 2)), elbowR=-20) for i in range(8)]; P_(TU + .2, .2, **{**REST, "armL": (-90, 60)}); stand(pt[13], armR=(-150, -20)); P_(A("yellow"), .2, **{**REST, "armR": (-90, -20), "armL": (-90, 20)}); P_(H6 + .05, .12, **{**REST, **HD, "body": (-12, 0)})
    stand(pt[14], armR=(-172, -10), armL=(-172, 10), body=(-6, 0)); [P_(LIFT0 - .6 + i * .26, .25, legL=-14 * (i % 2), legR=-14 * ((i + 1) % 2), body=(-6 + 3 * (-1) ** i, 0), armR=(-172, -10 - 6 * (i % 2)), armL=(-172, 10 + 6 * (i % 2))) for i in range(9)]; stand(pt[15], armR=(-150, -20)); P_(LS1, .15, **{**REST, **HD}); stand(pt[16], armR=(-160, -20)); x.wave(J, pt[16] + .1, 6, .28); stand(pt[17], armR=(-70, -10), armL=(-70, 10)); P_(OPN - .15, .14, armR=(-172, -14), armL=(-172, 14), body=(-10, 0)); x.wave(J, OPN + .2, 3, .25)
    stand(pt[18], armR=(-120, -10), head=(0, 20)); P_(WEEK + .9, .2, **{**REST, "armR": (-20, -30), "armL": (-20, 30)}); P_(H7 + .03, .12, **{**REST, **HD}); stand(pt[19], **SHR); P_(CON + .4, .2, **{**REST, **HD}); stand(pt[20], **CH); x.wave(J, pt[20] + .1, 15, .28); stand(pt[21], armR=(-150, -30), armL=(0, 9)); P_(cn, .2, **{**REST, **SHR}); stand(pt[22], armR=(-150, -14)); P_(H8 - .1, .15, **{**REST, "armR": (-120, 20), "elbowR": -110, "armL": (-120, -20), "elbowL": -110, "head": (16, 0)})

    # ================================================================ camera: one calm flight, about 35 views a minute
    cab = lambda t: V((p2(min(t, H2 + 1))[0] - 1.0, -.7, 1.9)); rel = lambda fn, t, o: tuple(fn(t) + V(o)); l5 = lambda t: V((p5(t)[0] + .5, .0, 3.0)); tu = lambda t: V((p5(t)[0] - .5, p5(t)[1] + .5, 2.0))
    k.fly([
        (0, (6.0, -5.6, 5.2), (1.0, -.2, 3.9), 23, "cut"), (.75, (8.2, -6.6, 2.7), (0, .6, 3.0), 24, 1.1), (1.55, rel(cab, 2.9, (-3.2, -3.9, .5)), cab, 25, 1.35, 3), (3.45, (6.7, -5.5, 4.7), (1.3, 0, 3.15), 23, 1.3, 9), (6.35, (10.2, -5.0, 3.4), (3.0, 5.6, 3.5), 24, 1.35),
        (8.2, (9.0, -.6, 3.1), (3.2, 7.4, 3.9), 25, 1.1), (9.65, (12.2, -3.6, 1.8), (6.0, 4.2, 1.7), 25, 1.1), (11.0, (9.4, -9.4, 2.4), (4.9, -4.9, 2.0), 25, 1.2), (12.45, (7.6, -5.8, 3.2), (1.3, 0, 3.3), 24, 1.1), (14.0, (6.8, -5.0, 8.3), (3.3, 0, 2.5), 24, 1.1), (15.55, (8.4, -7.6, 1.4), (-1.0, .4, 5.4), 23, 1.15), (17.1, (7.0, -7.2, 4.2), (1.2, 0, 3.4), 24, 1.1), (18.65, (8.2, -5.0, 1.3), (1.6, 0, 2.9), 23, 1.0),
        (21.3, (10.5, -8.0, 2.6), (-.4, 0, 3.7), 23, 1.3), (23.05, (8.8, -6.6, 3.3), (2.0, -.2, 1.7), 24, 1.15), (25.0, (6.0, -12.2, 3.6), (3.6, 0, 1.3), 24, 1.35), (26.85, (4.6, -8.4, 1.5), (2.3, -2.6, .2), 25, 1.1), (28.25, (.9, -8.2, .9), (-.5, -3.2, -.2), 25, 1.1), (29.75, (3.6, -8.8, .5), (2.6, -3.9, -.7), 25, 1.1),
        (31.35, (8.6, -8.4, 1.5), (-.8, 0, 4.4), 23, 1.3), (33.3, (12.5, -9.0, 10.5), (-2.6, 12, 5), 24, 1.3), (35.05, (17, -17, 23), (-3, 48, 4), 24, 1.4), (36.75, (15, 10, 15), (-2, 66, 3), 25, 1.4), (38.5, (12.4, -7.4, 2.5), (3.2, 2.4, 3.4), 23, 1.45), (40.3, (14.4, -5.6, 3.0), (4.4, 0, 4.9), 24, 1.1),
        (41.5, (42.5, -8.0, 2.7), (36, 0, 3.3), 24, 1.35), (43.75, (30.5, -6.4, 4.8), (37.5, 0, 3.3), 24, 1.2), (45.45, rel(l5, 46.45, (-7.5, -5.4, .2)), l5, 24, 1.0, 3), (46.6, (8.9, -4.6, 4.7), (4.4, -1.7, 5.35), 26, 1.0), (48.15, (13.4, -10.6, 2.2), (15.9, -3.0, 2.15), 25, 1.2), (50.0, (8.9, -.9, 5.1), (4.5, .1, 5.45), 25, 1.3), (52.15, (20.5, -9.0, 6.0), tu, 24, 1.2), (54.0, (8.9, -4.4, 4.5), (4.4, -1.7, 5.25), 26, 1.25),
        (55.85, (8.2, -6.6, 2.4), (1.6, 0, 3.0), 23, 1.0), (57.35, (3.1, -1.4, 2.0), (-2.0, 4.6, 2.85), 23, 1.15), (59.5, (3.7, 1.9, 2.8), (-.1, 5.4, 3.05), 26, 1.1), (61.15, (9.5, -65.5, 9.0), (-2.2, YC, 5.6), 24, (1.5, 15)), (62.85, (3.6, -62.8, 7.3), (-2.3, YC, 5.8), 24, 1.1), (64.0, (12.5, -10.5, 2.3), (-1.4, 1.5, 5.4), 23, (1.4, 11)), (65.95, (22.5, -7.2, 2.5), (14.6, 0, 1.5), 24, 1.3),
        (67.75, (9.6, -9.2, 2.3), (5.0, -5.0, 1.9), 25, 1.1), (69.0, (7.6, -5.8, 2.6), (1.7, 0, 3.4), 23, 1.0), (70.75, (12.6, -9.6, 8.4), (.6, -2.3, 5.7), 23, 1.4), (72.95, (8.0, -34, 19), (3.0, 8, 4.5), 24, 1.5), (75.05, (4.7, -4.0, 4.5), (7.3, -5.55, 4.42), 25, (1.4, 9)), (76.65, (13.2, 3.4, 7.4), (24.5, 20.5, 2.4), 24, 1.35), (78.15, (8.0, -6.2, 3.0), (1.8, 0, 3.2), 23, 1.3)])
