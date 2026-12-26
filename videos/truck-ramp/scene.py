"""Runaway truck ramp. The mountain road comes down along x (left), bends away to the back at x = 0; the ramp goes straight on, uphill, x 4 to 88.
Cut face at y = CY just in front of the truck's near wheels; the front half of the world is hidden only in section shots, on hard cuts."""
import bpy, bmesh, functools, math, random
from mathutils import Vector, noise
from extras import Extras, RAD

CY, X0, X1, HW = -1.15, 4.0, 88.0, 4.0        # cut plane, ramp start and end, half width
def soft(u, w): return 0 if u < -w else u if u > w else (u + w) ** 2 / (4 * w)
def RZ(x): return .085 * (soft(-30 - x, 8) - soft(-230 - x, 30)) + .09 * (soft(x - 6, 5) - soft(x - 210, 30))
def P(x, y, dz): return (x, y, RZ(x) + dz)


def build(k):
    x = Extras(k); A, R, END = functools.lru_cache(None)(k.at), x.R, x.END; vis, flash, boxes, beams, track, ease = x.vis, x.flash, x.boxes, x.beams, x.track, x.ease
    # ------------------------------------------------------------ the important moments
    CR = A("stop") + .04                                     # crash
    S1 = A("So") - .06                                       # wall gone, side road
    S2 = A("So", 3) - .05                                    # gravel
    C1a, C1b = A("But", 3) - .05, A("That's") - .04          # section: crushed, then round
    C2a, C2b = A("Here's") - .05, A("But", 5) - .05          # section: sloping bed
    C3a, C3b = A("So", 5) - .05, A("Only") - .05             # section: liner and drain
    HERO = A("Congrats") - .05
    CUTS = [(C1a, C1b), (C2a, C2b), (C3a, C3b)]
    FRONT = [(0, C1a), (C1b, C2a), (C2b, C3a), (C3b, 1e9)]
    def cut(spans, a, b=1e9): return [(max(s, a), min(e, b)) for s, e in spans if min(e, b) > max(s, a)]

    k.sky(elev=47, azim=-42, turn=150); x.weather([(A("storm") - .45, C3a)], hits=(A("storm") + .05, A("storm") + .22, A("gravel", 3)))

    # ------------------------------------------------------------ materials
    red, white, dark, black = k.mat("cab", "#C8221A", .28, 0, 0, .7), k.mat("body", "#ECEAE3", .4, 0, 0, .3), k.mat("darkm", "#23262A", .55), k.mat("tyre", "#17181A", .85, 0, 0, 0, 0, .3, 60)
    steel, chrome = k.mat("steel", "#A9AFB4", .32, 1), k.mat("chrome", "#DDE2E6", .1, 1); glass = k.mat("glass", "#26343C", .05, .1, 0, .9); lamp = k.mat("lamp", "#FFF3D6", .2, 0, 0, .5, .8); amber = k.mat("amber", "#FF8A1E", .3, 0, 0, .5, .4); tail = k.mat("tail", "#C4140E", .3, 0, 0, .5, .3)
    yellow = k.mat("tow", "#F2B50C", .3, 0, 0, .6); orangem = x.island(k.mat("orange", "#E88A00", .42, 0, 0, .25, 0, .12, 60), .82, 1.15); leafm = k.mat("oleaf", "#3E7D2A", .5)
    conc = k.tex("brushed_concrete", 2.6, tint=(1.6, 1.58, 1.5), bump=.6, spec=.25, sat=.6); wallm = x.island(conc.copy(), .8, 1.12); asphalt = x.twoscale(k.tex("asphalt_02", 4.0, tint=(1.35, 1.35, 1.38), spec=.2).copy(), .3); newasph = k.tex("asphalt_02", 3.0, tint=(.85, .87, .92), spec=.25)
    grassm = x.patchy(x.twoscale(k.tex("leafy_grass", 5.0, tint=(.5, .96, .34), bump=.9, spec=.08, sat=1.05).copy(), .31), .035, .66, 1.18)
    soilm = x.soil(((-9, (.44, .37, .32)), (-5.0, (.56, .46, .38)), (-2.4, (.7, .57, .45)), (-2.2, (.6, .48, .38)), (-.55, (.5, .4, .32)), (-.35, (.42, .34, .28)), (.5, (.42, .35, .28))), 2.5)
    paintw, painty, rope = k.mat("paint", "#E9E9E4", .6), k.mat("painty", "#EBB514", .55), k.mat("rope", "#2A2B2E", .5, .5); linerm = k.mat("liner", "#1C1E22", .35, 0, 0, .3, 0, .25, 3); pipem = k.mat("pipe", "#E8702A", .4, 0, 0, .3)
    crushedm = [k.mat(f"crush{i}", c, .85, 0, 0, 0, 0, .3, 22) for i, c in enumerate(("#8B9096", "#74797F", "#A3A6A8"))]; roundm = [k.mat(f"round{i}", c, .5, 0, 0, .12, 0, .08, 14) for i, c in enumerate(("#C9B08A", "#A98F6E", "#DCCBAC", "#8F8478", "#B79468"))]
    crushb, roundb = k.tex("gravel_ground_01", 1.6, tint=(.8, .84, .9), bump=1.1, spec=.1, sat=.25).copy(), k.tex("gravel_ground_01", 1.6, tint=(1.0, .84, .64), bump=1.1, spec=.12, sat=.8).copy()
    mudm = k.mat("mud", "#6E5138", .45, 0, 0, .25); mudflow = x.runwater("mudflow", (.13, .075, .035), (.42, .28, .16), .94, (.5, 1.6, 1), (-1.4, 0, 0), 1.2); cement = k.tex("brushed_concrete", 2.2, tint=(1.05, .86, .68), bump=1.0, spec=.2, sat=.9).copy()

    # ------------------------------------------------------------ the mountain
    B = [Vector(p) for p in ((-34, 0), (-4, 0), (14, 10), (18, 44))]; path = [Vector((-420 + i * 10, 0)) for i in range(39)]
    for i in range(25): t = i / 24; path.append(B[0] * (1 - t) ** 3 + B[1] * 3 * t * (1 - t) ** 2 + B[2] * 3 * t * t * (1 - t) + B[3] * t ** 3)
    d_ = Vector((4, 34)).normalized()
    for i in range(1, 30): path.append(B[3] + d_ * i * 9 + Vector((math.sin(i * .35) * 14, 0)))
    acc = [0]
    for a, b in zip(path, path[1:]): acc.append(acc[-1] + (b - a).length)
    BEND = acc[39]; hz = [RZ(p.x) if s <= BEND + 1 else -.018 * (s - BEND) for p, s in zip(path, acc)]
    def near(px, py):
        """Distance to the main road and its height there."""
        q = Vector((px, py)); best = (1e9, 0)
        for i in range(36 if px > -60 else max(0, int((px + 420) / 10) - 1), len(path) - 1) if px > -60 else range(max(0, min(38, int((px + 420) / 10) - 1)), min(39, max(1, int((px + 420) / 10) + 2))):
            a, b = path[i], path[i + 1]; ab = b - a; t = max(0, min(1, (q - a).dot(ab) / ab.length_squared)); d = (q - a - ab * t).length
            if d < best[0]: best = (d, hz[i] + (hz[i + 1] - hz[i]) * t)
        return best
    def H(px, py):
        n1 = noise.noise(Vector((px * .012, py * .012, 3))); n2 = noise.noise(Vector((px * .05, py * .05, 9))); u = min(1, max(0, abs(py) - 10) / 26); base = RZ(px)
        base += (.36 * soft(py - 24, 12) if py > 0 else -.10 * soft(-py - 16, 8)) + u * (9 * n1 + 1.6 * n2)
        if px > -60 and py > 2:
            d, z = near(px, py); w = ease((d - 6) / 15); base = z + (base - z) * w
        return base
    fine = [i * 1.0 for i in range(-60, 104)]; xs = [-420, -390, -360, -330, -300, -280, -260, -240, -220, -200, -184, -170, -156, -144, -132, -122, -112, -104, -96, -88, -82, -76, -70, -65] + fine + [108, 113, 119, 126, 134, 143, 153, 165, 180, 200, 225, 255, 290, 330, 375, 420]; xs = sorted(set(xs))
    yb = [CY, 4.0, 5, 6, 7, 8, 9, 10, 11.5, 13, 14.5, 16, 18, 20, 22, 24, 26.5, 29, 32, 35, 38, 42, 46, 50, 55, 60, 66, 73, 81, 90, 100, 112, 126, 142, 160, 182, 210, 245, 290, 340, 400]; yf = [-400, -340, -290, -245, -210, -180, -155, -132, -112, -96, -82, -70, -60, -52, -45, -39, -34, -30, -26, -23, -20, -17.5, -15, -13, -11, -9.5, -8, -7, -6, -5, -4.0, CY]
    hole = lambda cx, cy: X0 < cx < X1 and abs(cy) < HW
    back, front = x.grid("ground", xs, yb, H, grassm, hole), x.grid("front", xs, yf, H, grassm, hole); vis([front], FRONT)
    # cut face left and right of the ramp, then the body under it for every kind of pit
    secs = [x.strip("cutL", [q for q in xs if -200 <= q <= X0], lambda q: RZ(q) - .01, lambda q: RZ(q) - 16, CY, CY + .5, soilm), x.strip("cutR", [q for q in xs if X1 <= q <= 200], lambda q: RZ(q) - .01, lambda q: RZ(q) - 16, CY, CY + .5, soilm)]; vis(secs, CUTS)
    RX = [X0 + i * .5 for i in range(169)]; Ub = lambda q: RZ(q) - .92; Tb = lambda q: RZ(q) - (.16 + .76 * min(1, (q - X0) / 30))
    plug = x.strip("plug", RX, lambda q: RZ(q), lambda q: RZ(q) - 1, -HW, HW, soilm, grassm); vis([plug], [(0, S2 + .7)])
    pitU = [x.strip("pitU", RX, Ub, lambda q: RZ(q) - 16, CY, HW, soilm), x.strip("rimU", RX, lambda q: RZ(q) - .005, Ub, HW - .02, HW + .4, soilm)]; vis(pitU, [(S2 + .4, C2a)])
    pitT = [x.strip("pitT", RX, Tb, lambda q: RZ(q) - 16, CY, HW, soilm), x.strip("rimT", RX, lambda q: RZ(q) - .005, Tb, HW - .02, HW + .4, soilm)]; vis(pitT, [(C2a, 1e9)])
    x.hills(430, 150, "#54735C", 1, base=60, step=20, rough=.004); x.hills(700, 260, "#6F8C9C", 2, base=90, step=26, rough=.003)

    # ------------------------------------------------------------ roads
    def ribbon(name, pts, half, dz, mat, off=0.0):
        v, f = [], []
        for i, (p, z) in enumerate(pts):
            a = pts[max(0, i - 1)][0]; b = pts[min(len(pts) - 1, i + 1)][0]; d = (b - a).normalized(); n = Vector((-d.y, d.x)); l_, r_ = p + n * (off + half), p + n * (off - half); v += [(r_.x, r_.y, z + dz), (l_.x, l_.y, z + dz)]
        for i in range(len(pts) - 1): a = i * 2; f.append((a, a + 2, a + 3, a + 1))
        return k.add(name, v, f, mat)
    dense = []
    for i in range(len(path) - 1):
        n = max(1, int(acc[i + 1] - acc[i]) // 2)
        for j in range(n): t = j / n; dense.append((path[i].lerp(path[i + 1], t), hz[i] + (hz[i + 1] - hz[i]) * t if path[i].x > -34 or path[i].y > 0 else RZ(path[i].lerp(path[i + 1], t).x)))
    ribbon("road", dense, 4.0, .05, asphalt); ribbon("shoulder", dense, 4.7, .03, k.tex("gravel_ground_01", 2.4, tint=(1.0, .92, .82), spec=.1, sat=.6))
    for o in (3.7, -3.7): ribbon("edge", dense, .07, .058, paintw, o)
    marks = [d for i, d in enumerate(dense) if i % 4 < 2]; v, f = [], []
    for i in range(0, len(dense) - 1, 4): a = dense[i]; b = dense[i + 1]; d = (b[0] - a[0]).normalized() if (b[0] - a[0]).length else Vector((1, 0)); n = Vector((-d.y, d.x)) * .08; j = len(v); v += [(a[0].x - n.x, a[0].y - n.y, a[1] + .06), (b[0].x - n.x, b[0].y - n.y, b[1] + .06), (b[0].x + n.x, b[0].y + n.y, b[1] + .06), (a[0].x + n.x, a[0].y + n.y, a[1] + .06)]; f.append((j, j + 1, j + 2, j + 3))
    k.add("marks", v, f, painty)
    def reveal(o, keys, low=None):
        """Mesh appears along x: faces beyond the front are not there yet."""
        g = bpy.data.node_groups.new("reveal", "GeometryNodeTree"); n, l = g.nodes, g.links; g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        i, out, pos, sep, c, dele, val = (n.new(q) for q in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeInputPosition", "ShaderNodeSeparateXYZ", "FunctionNodeCompare", "GeometryNodeDeleteGeometry", "ShaderNodeValue")); dele.domain = "FACE"
        l.new(pos.outputs[0], sep.inputs[0]); l.new(sep.outputs[0], c.inputs[0]); l.new(val.outputs[0], c.inputs[1]); l.new(i.outputs[0], dele.inputs[0]); l.new(c.outputs[0], dele.inputs[1]); l.new(dele.outputs[0], out.inputs[0])
        for t, w in keys: k.key(val.outputs[0], "default_value", t, w, "LINEAR")
        m = o.modifiers.new("reveal", "NODES"); m.node_group = g; return o
    # side road: asphalt rolls out uphill
    t0, t1 = A("side") - .1, A("uphill") + .15; deck = x.strip("deck", RX, lambda q: RZ(q) + .05, lambda q: RZ(q) - .2, -HW, HW, newasph); de = x.strip("deckedge", RX, lambda q: RZ(q) + .058, lambda q: RZ(q) + .04, 3.62, 3.76, paintw); de2 = x.strip("deckedge", RX, lambda q: RZ(q) + .058, lambda q: RZ(q) + .04, -3.76, -3.62, paintw)
    for o in (deck, de, de2): reveal(o, ((t0, 3), (t1, 90))); vis([o], [(t0, S2 + .75)])
    link = k.add("link", [(-12, -4, .056), (4.3, -4, RZ(4.3) + .056), (4.3, 4, RZ(4.3) + .056), (-6, 4, .056)], [(0, 1, 2, 3)], newasph); vis([link], [(t0 - .1, 1e9)])
    roll = k.cyl(1.0, 8.0, (0, 0, 0), newasph, .02, 48); roll.rotation_euler[0] = math.pi / 2; vis([roll], [(t0, t1)])
    for i in range(13): t = t0 + (t1 - t0) * i / 12; q = 3 + 85 * i / 12; k.key(roll, "location", t, P(q, 0, 1.0), "LINEAR"); k.key(roll, "rotation_euler", t, (math.pi / 2, q * .9, 0), "LINEAR")
    k.sound("rock", t0); k.sound("dirt", t0 + .3); k.sound("whoosh", t0 + .2)

    # ------------------------------------------------------------ gravel: base, stones, ruts, all growing along x
    def bed(name, xa, xb, top, coll, density, mat, scale, seed, y0, y1, sy, under=True):
        """Gravel surface. Returns the object and two sliders: front of the pour, and how far wheels have pressed it down."""
        nx, ny = int((xb - xa) / .5), max(1, int((y1 - y0) / sy)); vs = [(xa + i * (xb - xa) / nx, y0 + j * (y1 - y0) / ny) for j in range(ny + 1) for i in range(nx + 1)]; fs = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
        o = k.add(name, [(p, q, top(p) + .03 * noise.noise(Vector((p * 1.3, q * 1.3, seed)))) for p, q in vs], fs, mat, True); at = o.data.attributes.new("rut", "FLOAT", "POINT")
        def prof(q): d = abs(abs(q) - 1.0); return -.27 * (1 - ease((d - .16) / .2)) + .12 * max(0, 1 - abs(d - .52) / .24)
        at.data.foreach_set("value", [prof(q) for _, q in vs]); return o, *grow(o, coll, density, scale, seed, under)
    def grow(o, coll, density, scale, seed, under, lowside=False):
        g = bpy.data.node_groups.new("bed", "GeometryNodeTree"); n, l = g.nodes, g.links; g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        i, out, dist, inst, info, join, v1, v2, rot, sc = (n.new(q) for q in ("NodeGroupInput", "NodeGroupOutput", "GeometryNodeDistributePointsOnFaces", "GeometryNodeInstanceOnPoints", "GeometryNodeCollectionInfo", "GeometryNodeJoinGeometry", "ShaderNodeValue", "ShaderNodeValue", "FunctionNodeRandomValue", "FunctionNodeRandomValue"))
        v1.outputs[0].default_value, v2.outputs[0].default_value = 999, -999; dist.inputs["Density"].default_value, dist.inputs["Seed"].default_value = density, seed; info.inputs["Collection"].default_value = coll; info.inputs["Separate Children"].default_value = info.inputs["Reset Children"].default_value = True; inst.inputs["Pick Instance"].default_value = True
        rot.data_type = "FLOAT_VECTOR"; rot.inputs[0].default_value, rot.inputs[1].default_value = (-3, -3, 0), (3, 3, 6.283); sc.inputs[2].default_value, sc.inputs[3].default_value = scale; l.new(i.outputs[0], dist.inputs[0])
        def shaped(src, dom):
            pos, sep, c, dele, att, sub, dv, cl, mul, cb, sp = (n.new(q) for q in ("GeometryNodeInputPosition", "ShaderNodeSeparateXYZ", "FunctionNodeCompare", "GeometryNodeDeleteGeometry", "GeometryNodeInputNamedAttribute", "ShaderNodeMath", "ShaderNodeMath", "ShaderNodeClamp", "ShaderNodeMath", "ShaderNodeCombineXYZ", "GeometryNodeSetPosition")); dele.domain = dom
            l.new(pos.outputs[0], sep.inputs[0]); l.new(sep.outputs[0], c.inputs[0]); l.new(v1.outputs[0], c.inputs[1]); l.new(src, dele.inputs[0]); l.new(c.outputs[0], dele.inputs[1]); att.data_type = "FLOAT"; att.inputs[0].default_value = "rut"
            if lowside: c.operation = "LESS_THAN"
            sub.operation = "SUBTRACT"; l.new(v2.outputs[0], sub.inputs[0]); l.new(sep.outputs[0], sub.inputs[1]); dv.operation = "MULTIPLY"; dv.inputs[1].default_value = 1.4; l.new(sub.outputs[0], dv.inputs[0]); l.new(dv.outputs[0], cl.inputs[0]); mul.operation = "MULTIPLY"; l.new(cl.outputs[0], mul.inputs[0]); l.new(att.outputs[0], mul.inputs[1]); l.new(mul.outputs[0], cb.inputs[2]); l.new(dele.outputs[0], sp.inputs[0]); l.new(cb.outputs[0], sp.inputs["Offset"]); return sp.outputs[0]
        l.new(shaped(dist.outputs[0], "POINT"), inst.inputs["Points"]); l.new(info.outputs[0], inst.inputs["Instance"]); l.new(rot.outputs[0], inst.inputs["Rotation"]); l.new(sc.outputs[1], inst.inputs["Scale"]); l.new(inst.outputs[0], join.inputs[0])
        if under: l.new(shaped(i.outputs[0], "FACE"), join.inputs[0])
        l.new(join.outputs[0], out.inputs[0]); m = o.modifiers.new("bed", "NODES"); m.node_group = g; return v1.outputs[0], v2.outputs[0]
    top = lambda q: RZ(q) - .015
    sharp, peb = x.stones("sharp", .085, crushedm, 7, True), x.stones("pebbles", .085, roundm, 8)
    def pit_fill(tag, coll, bodym, bot, dens, face_x, face_d, lowside=False):
        """All parts of one filling: body and stones on top (back and front half), stones on the cut face."""
        a, a1, a2 = bed(tag, X0 + .05, X1, top, coll, dens, bodym, (.55, 1.25), 3, CY, HW, .2); b, b1, b2 = bed(tag + "f", X0 + .05, X1, top, coll, dens, bodym, (.55, 1.25), 4, -HW, CY, .2)
        body = x.strip(tag + "body", RX, lambda q: RZ(q) - .3, bot, CY + .01, HW, bodym); lip = x.strip(tag + "lip", RX, lambda q: RZ(q) - .02, lambda q: max(bot(q), RZ(q) - .3), CY + .01, CY + .05, bodym); fx = [face_x[0] + i * .5 for i in range(int((face_x[1] - face_x[0]) * 2) + 1)]; v = [(q, CY - .005, z) for q in fx for z in (bot(q) + .05, RZ(q) - .03)]
        fc = k.add(tag + "face", v, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(fx) - 1)], bodym); c1, _ = grow(fc, coll, face_d, (.5, 1.2), 5, False, False); return a, b, body, lip, fc, (a1, b1, c1), (a2, b2)
    Ca, Cb, Cbody, Clip, Cf, Cr, Cw = pit_fill("crushed", sharp, crushb, Ub, 62, (28, 56), 330)
    Ua, Ub_, Ubody, Ulip, Uf, Ur, Uw = pit_fill("round", peb, roundb, Ub, 62, (26, 56), 330)
    Ta, Tb_, Tbody, Tlip, Tf, Tr, Tw = pit_fill("taper", peb, roundb, Tb, 62, (X0 + .1, 50), 300)
    def pour(sl, others, keys):
        for s in sl:
            for t, w in keys: k.key(s, "default_value", t, w, "LINEAR")
        for o in others: reveal(o, keys)
    G0, G1 = A("loose") - .45, A("gravel") + .75; SW0, SW1 = A("swap") - .05, A("for") + .1; RF = A("underneath") - .02
    vis([Ca], [(S2, SW1 + .02)]); vis([Cb], cut(FRONT, S2, SW1)); vis([Cbody, Clip, Cf], [(C1a, SW1)]); pour(Cr, [Cbody, Clip], ((0, 3), (G0, 3), (G1, 90)))
    vis([Ua], [(SW0, C2a)]); vis([Ub_], cut(FRONT, SW0, C2a)); vis([Ubody, Ulip, Uf], [(SW0, C1b)]); pour(Ur, [Ubody, Ulip], ((0, 3), (SW0, 3), (SW1, 90)))
    TS = [(C2a, C3a), (RF, 1e9)]; vis([Ta], TS); vis([Tb_], cut(FRONT, C2b)); vis([Tbody, Tlip, Tf], [(C2a, C2b), (RF, C3b)])
    pour(Tr, [Tbody, Tlip], ((0, 90), (C3a, 90), (C3a + .1, 14), (RF, 14), (RF + .7, 60), (C3b, 90)))
    for t0, t1, w0, w1, m, nm in ((G0, G1, 4, 86, crushedm, "c"), (SW0, SW1, 4, 86, roundm, "r"), (RF, RF + .7, 16, 58, roundm, "t")):
        # a curtain of falling stones runs along with the front
        cs = sharp if nm == "c" else peb; cu = x.empty("curtain"); r = random.Random(ord(nm))
        for i in range(150): x.inst(cs, (r.gauss(0, .9), r.uniform(-3.6, 3.6), r.uniform(0, 9) ** .97), r.uniform(0, 360), r.uniform(.8, 1.5), cu)
        vis([cu], [(t0, t1 + .1)])
        for i in range(9): u = i / 8; q = w0 + (w1 - w0) * u; k.key(cu, "location", t0 + (t1 - t0) * u, (q + 1.0, 0, RZ(q) + (.8 if i % 2 else -.4)), "LINEAR")
        for i in range(6): u = (i + .5) / 6; q = w0 + (w1 - w0) * u; k.dust(t0 + (t1 - t0) * u, P(q, -2, .2), 1.8)
        for i in range(3): k.sound("rock", t0 + i * (t1 - t0) / 3, 0 if i else 2)
    for m in crushedm: flash(m, A("gravel"), A("gravel") + .4)
    for m in roundm + [roundb]: flash(m, A("arrester"), A("bed", end=True) + .05)
    MUD = ((A("washes") + .1, 0), (A("dirt") + .5, .85), (C3a, .85), (C3a + .15, 0))
    for m in roundm: x.fade(m, mudm, MUD)
    mudtop = x.strip("mudtop", RX, lambda q: RZ(q) - .02, lambda q: RZ(q) - .3, -HW + .02, HW - .02, cement); vis([mudtop], [(A("washes"), C3a)]); k.move(mudtop, [(A("washes"), (0, 0, -.16)), (A("sets"), (0, 0, .01)), (A("cement"), (0, 0, .055))], interp="SINE"); flash(cement, A("cement"), A("cement") + .45)
    # brown water comes down the slope behind and spreads over the bed
    fl = [(X0 + 3 + i * .5) for i in range(120)]; rr = random.Random(9); v, f = [], []
    for s in range(9):
        x0 = 10 + s * 6.3 + rr.uniform(-1, 1); w0 = rr.uniform(.35, .9); i0 = len(v)
        for j in range(40): y = 15 - j * .5; xx = x0 - j * .12 + .5 * math.sin(j * .5 + s); w = w0 * (1 + max(0, j - 22) * .07); v += [(xx - w, y, max(H(xx - w, y), RZ(xx) if abs(y) < 4 else -99) + .07), (xx + w, y, max(H(xx + w, y), RZ(xx) if abs(y) < 4 else -99) + .07)]
        f += [(i0 + j * 2, i0 + j * 2 + 2, i0 + j * 2 + 3, i0 + j * 2 + 1) for j in range(37)]
    flow = k.add("flow", v, f, mudflow, True); vis([flow], [(A("storm") + .25, C3a)]); k.sound("splash", A("washes"), 0); k.sound("dirt", A("dirt")); x.rain(A("storm") - .3, C3a, ((-30, 60), (-22, 26), (0, 26)), 11000)

    # ------------------------------------------------------------ trucks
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
    def heap(n, seed, x0=-4.0, x1=1.25, z0=2.3, hh=.75, rad=.135):
        r = random.Random(seed); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1); bv = [tuple(q.co) for q in bm.verts]; bf = [[q.index for q in c.verts] for c in bm.faces]; bm.free(); v, f = [], []
        for i in range(n):
            a, b = r.uniform(x0, x1), r.uniform(-1.05, 1.05); u = (a - (x0 + x1) / 2) / ((x1 - x0) / 2); z = z0 + hh * max(0, 1 - u * u) * (1 - (b / 1.15) ** 2) + r.uniform(-.05, .05); j, c = len(v), rad * r.uniform(.9, 1.08)
            v += [(a + p * c, b + q * c, z + w * c) for p, q, w in bv]; f += [[j + q for q in fc] for fc in bf]
        return k.add("heap", v, f, orangem, True)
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
            add(k.box((1.7, .02, .5), (-1.38, -1.3, 1.8), cabm, .005)); t_ = k.text("ORANGES", .33, (-1.38, -1.315, 1.8), white); add(t_)
            full = [heap(520, 3), k.box((5.4, 2.24, 1.1), (-1.38, 0, 1.75), orangem, 0)]; ax = (2.7, -1.95, -3.15)
        else:
            add(boxes("towdeck", [((-.9, 0, 1.1), (4.7, 2.3, .22)), ((.9, 0, 1.6), (.9, 2.3, .8)), ((-.6, 1.05, 1.4), (1.7, .2, .4)), ((-.6, -1.05, 1.4), (1.7, .2, .4))], cabm, .04)); add(beams("boom", [((.6, s * .35, 1.4), (-3.7, s * .16, 3.1), .16) for s in (-1, 1)] + [((-1.6, s * .28, 1.2), (-2.3, s * .24, 2.5), .13) for s in (-1, 1)] + [((-3.7, -.3, 3.1), (-3.7, .3, 3.1), .2)], dark, .015)); add(k.cyl(.3, .8, (.1, 0, 1.55), rope, .02)); o[-1].rotation_euler[0] = math.pi / 2
            add(boxes("beacon", [((2.6, 0, 3.1), (.35, 1.5, .16)), ((2.6, 0, 3.02), (.2, 1.0, .06), 1)], [amber, dark], .03)); add(boxes("hazard", [((-.9 + q * .5, -1.16, 1.1), (.24, .02, .2)) for q in range(-4, 5)], dark)); ax = (2.7, -2.1)
        x.par(o, T); W = [wheel(.52, .32, T, (q, s * 1.09, .52)) for q in ax for s in (-1, 1)]; W += [wheel(.52, .3, T, (q, s * .74, .52)) for q in ax[1:] for s in (-1, 1)]; x.par(full, T); return T, W, full, o
    T, TW, load, _ = truck("truck", red, white)
    # one pass after the other: where the truck is and how deep it sinks, as plain functions of time
    def stopat(t0, t1, a, b, p=2): return lambda t: b - (b - a) * (1 - max(0, min(1, (t - t0) / (t1 - t0)))) ** p
    UP0, UP1 = A("uphill") - .15, A("stops") + .1; BK = A("rolls") - .35; up = stopat(UP0, UP1, -10, 44)
    CR0, CR1 = A("They") - .1, A("So", 4) - .02; SK0, SK1 = A("wheels", 2) - .75, A("foot") + .05; NB = A("stops", 2) - .04; TP0, TP1 = C2a + .02, C2b; FIN0, FIN1 = A("use") - .75, A("get") + .1
    PASS = [  # start, end, x(t), sink(t, x)
        (UP0, S2, lambda t: up(t) if t < BK else 44 - 9.2 * (t - BK) ** 2, lambda t, q: 0),
        (CR0, CR1, lambda t: 30 + (t - CR0) * 5.4, lambda t, q: .035),
        (SK0, NB - 2.45, stopat(SK0, SK1, 13, 39), lambda t, q: .31 * ease((t - SK0 - .45) / (SK1 - SK0 - .5))),
        (NB - 2.45, C2a, lambda t: 4 - 40.2 * (NB - t) if t < NB else 4 + 12 * (1 - (1 - min(1, (t - NB) / .42)) ** 2.4), lambda t, q: .36 * ease((q - 3) / 9)),
        (TP0, C2b, stopat(TP0, TP1, -9, 33, 1.7), lambda t, q: .33 * max(0, min(1, (q - 4) / 26))),
        (C3b, HERO, lambda t: 36 - 5.5 * ease((t - A("drags") + .05) / 1.0), lambda t, q: .4 + .02 * math.sin(t * 40) * (A("completely") - .1 < t < A("So", 6)) - .22 * ease((t - A("drags")) / .9)),
        (FIN0, 1e9, stopat(FIN0, FIN1, -34, 27, 2.2), lambda t, q: .4 * ease((q - 4) / 18))]
    def now(t): return next((p for p in PASS if p[0] <= t < p[1]), None)
    def tx(t): p = now(t); return p[2](t) if p else -300
    def tpose(t):
        p = now(t); q = p[2](t); s = p[3]; f_, r_ = q + 2.7, q - 2.5; bed_ = lambda a: s(t, a) if a > X0 else 0
        za, zb = RZ(f_) - bed_(f_), RZ(r_) - bed_(r_); return q, (za * 2.5 + zb * 2.7) / 5.2, math.atan2(za - zb, 5.2)
    STARTS = [p[0] for p in PASS] + [p[1] for p in PASS if p[1] < 1e8]
    x.bake(T, "location", lambda t: (tpose(t)[0], .5 * ease((t - A("drags")) / .9) if C3b < t < HERO else 0, tpose(t)[1] + .055) if now(t) else (-300, 0, -400), STARTS)
    x.bake(T, "rotation_euler", lambda t: (0, -tpose(t)[2] + (.05 * math.sin((t - NB - .4) * 14) * math.exp(-(t - NB - .4) * 4) if NB + .4 < t < C2a else 0) + (.03 if NB < t < NB + .4 else 0), 0) if now(t) else (0, 0, 0), STARTS)
    SP0, SP1 = A("completely") - .1, A("So", 6) - .05
    for i, w in enumerate(TW): x.bake(w, "rotation_euler", lambda t, i=i: (0, (tx(t) / .52 + (34 * max(0, min(t, SP1) - SP0) if i > 1 and C3b < t < HERO else 0)) % math.tau if now(t) else 0, 0), STARTS)
    for w in TW:  # no backwards spin where the angle wraps
        for c in w.animation_data.action.fcurves:
            if c.array_index == 1:
                add_ = 0; last = None
                for q in c.keyframe_points:
                    val = q.co.y
                    if last is not None and val + add_ - last < -math.pi: add_ += math.tau
                    elif last is not None and val + add_ - last > math.pi: add_ -= math.tau
                    q.co.y = val + add_; last = q.co.y
                c.update()
    vis([T], [(p[0], p[1]) for p in PASS])
    for a, p in ((Cw, 1), (Uw, 2), (Tw, 4)):
        for s in a: x.bake(s, "default_value", lambda t, p=p: (max([PASS[q][2](min(t, PASS[q][1] - .01)) + 2.7 for q in ((2, 3) if p == 2 else (5,) if p == 4 and C3b < t < HERO else (6,) if p == 4 and t > HERO else (p,)) if t >= PASS[q][0]] or [-99]) if p != 1 else -99), (C2a, C2b, C3b, HERO, PASS[3][0]))
    EMPTY = NB + .5; vis(load, [(0, EMPTY), (C2a, 1e9)])
    for t, n, g in ((UP0, "engine", 0), (UP0 + 1.2, "engine", -4), (BK + .5, "whoosh", 0), (BK + 1.4, "engine", 0), (CR0 + .8, "engine", -3), (SK0, "engine", -2), (SK1 - .5, "rock", 2), (NB - 1.9, "engine", 2), (NB - .1, "impact", 2), (NB, "rock", 3), (TP0 + .5, "rock", 0), (TP1 - .9, "rock", -2), (FIN0 + .4, "engine", 2), (FIN0 + .9, "rock", 2), (FIN1 - .5, "impact", -2)): k.sound(n, t, g)

    # the crash: same truck, finer mesh, folded up against the wall
    K, KW, kload, kparts = truck("crashed", red.copy(), white.copy()); K.location = (1.42, 0, .055)
    def fold(p):
        d = 4.05 - p.x; q = p.copy(); s = max(0, min(1, d / 8.2)); q.x = 4.05 - d * (.36 + .16 * s); n = Vector((noise.noise(p * 2.1), noise.noise(p * 2.1 + Vector((7, 0, 0))), noise.noise(p * 2.1 + Vector((0, 9, 0))))); a = .30 * (1 - s) + .1
        q += Vector((n.x * a * .7, n.y * a + .05 * math.sin(p.x * 9) * (1 if p.y > 0 else -1), n.z * a * .9 + .07 * math.sin(p.x * 7.0) + .22 * math.exp(-((d - 2.6) / 1.1) ** 2) * (p.z > 1.0))); q.z = max(q.z, .05); return q
    k.s.view_layers[0].update()
    for o in kparts + kload:
        if o.type != "MESH": k.key(o, "location", CR, tuple(o.location), "LINEAR"); k.key(o, "location", CR + .13, tuple(fold(o.location) + Vector((0, -.12, 0)))); continue
        M = o.matrix_local.copy(); Mi = M.inverted(); bm = bmesh.new(); bm.from_mesh(o.data)
        for _ in range(4):
            long = [e for e in bm.edges if e.calc_length() > .42]
            if not long or len(bm.verts) > 6000: break
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=True)
        bm.to_mesh(o.data); bm.free(); o.shape_key_add(name="Basis"); sk = o.shape_key_add(name="fold")
        for vt, sv in zip(o.data.vertices, sk.data): sv.co = Mi @ fold(M @ vt.co)
        k.key(sk, "value", CR, 0, "QUAD", "EASE_OUT"); k.key(sk, "value", CR + .15, 1)
    for i, w in enumerate(KW):
        p = Vector(w.location); q = fold(p); q.y = p.y * (1.12 if i < 2 else 1); q.z = p.z; k.key(w, "location", CR, tuple(p), "QUAD", "EASE_OUT"); k.key(w, "location", CR + .15, tuple(q)); x.bake(w, "rotation_euler", lambda t, i=i: (0, min(t, CR) * 60, 0 if t < CR else (.28 if i % 2 else -.24) * min(1, (t - CR) / .15) * (i < 2)), t1=CR + .5)
    def come(t): q = 1.42 - 33.2 * (CR - t) if t < CR else 1.42; f_, r_ = RZ(q + 2.7), RZ(q - 2.5); return q, (f_ + r_) / 2, math.atan2(f_ - r_, 5.2)
    x.bake(K, "location", lambda t: (come(t)[0], 0, come(t)[1] + .055 + (.35 * math.sin(min(1, (t - CR) / .4) * math.pi) * .4 if CR < t < CR + .4 else 0))); x.bake(K, "rotation_euler", lambda t: (0, -come(t)[2] + (.09 * math.sin(min(1, (t - CR) / .4) * math.pi) if CR < t < CR + .4 else 0), 0)); vis([K], [(0, S1)])
    vis(kload, [(0, CR + .12)]); k.sound("engine", .4, -2); k.sound("engine", 2.4, 2); k.sound("impact", CR, 5); k.sound("metal", CR, 4); k.sound("glass", CR + .05); k.sound("thunder", CR, -4)

    # ------------------------------------------------------------ the wall
    BL, BH = 1.3, .66; rows, WX = 7, 6.35; wl = []; ink = k.mat("ink", "#23211F", .6)
    for r in range(rows):
        n = 9 if r % 2 == 0 else 8; t = .22 + (A("wall") - .22) * r / (rows - 1)
        for i in range(n):
            y = (i - (n - 1) / 2) * BL; o = boxes("block", [((0, 0, 0), (1.25, BL - .04, BH - .03)), ((-.2, 0, BH * .5 + .02), (.3, .5, .07)), ((.3, 0, BH * .5 + .02), (.3, .5, .07))], wallm, .03); o.location = (WX, y, BH / 2 + r * BH + .04); tt = t + abs(i - n / 2) * .012; vis([o], [(tt - .3 if r else 0, S1 + .04)])
            if r: x.fall(o, tt, 7)
            hit = math.exp(-((y / 1.5) ** 2 + ((o.location.z - 1.7) / 1.6) ** 2)); p = Vector(o.location)
            if hit > .12:
                k.key(o, "location", CR, tuple(p), "QUAD", "EASE_OUT"); k.key(o, "location", CR + .1, tuple(p + Vector((.75 * hit, 0, .03)))); k.key(o, "location", CR + .3, tuple(p + Vector((.62 * hit, R.uniform(-.03, .03), 0)))); k.key(o, "rotation_euler", CR, (0, 0, 0), "QUAD", "EASE_OUT"); k.key(o, "rotation_euler", CR + .12, tuple(R.uniform(-.14, .14) * hit for _ in range(3)))
            else: k.key(o, "location", CR + .02, tuple(p), "SINE"); k.key(o, "location", CR + .07, tuple(p + Vector((.05, 0, .02)))); k.key(o, "location", CR + .16, tuple(p))
        k.sound("rock", max(.05, t), 0)
    flash(wallm, A("wall"), A("wall") + .42); k.sound("thud", A("wall")); k.dust(A("wall"), (WX, -5, .2), 2)
    for i in range(7): k.dust(CR + i * .04, (WX - 1 - i * .3, R.uniform(-3, 3), R.uniform(.4, 3)), 2.6 + i * .2, "#CFC6BA")

    # ------------------------------------------------------------ oranges everywhere
    om = x.coll("orange", [k.ball(.135, (0, 0, 0), orangem), k.box((.05, .09, .008), (.02, .02, .135), leafm, .002)]); rest = lambda a, b: (RZ(a) if abs(b) < 4 else H(a, b)) + .18
    left = []
    for i in range(130):
        e = x.inst(om, (0, 0, 0), 0, R.uniform(.92, 1.12)); far = i < 85; p = (R.uniform(.5, 4.2), R.uniform(-1.1, 1.1), R.uniform(2.4, 3.4)); v_ = (R.uniform(5, 15), R.uniform(-3.4, 3.4), R.uniform(3.5, 8.5)) if far else (R.uniform(-6, 1), R.choice((-1, 1)) * R.uniform(1.5, 5), R.uniform(1, 5)); t = CR + R.uniform(.02, .16)
        x.throw(e, t, p, v_, rest, [R.uniform(-9, 9) for _ in range(3)], 2.6); vis([e], [(t, S1 + .5 if i % 5 else S2)]); left.append(e)
    # ninety miles an hour: the truck stops, the load does not
    for i in range(170):
        e = x.inst(om, (0, 0, 0), 0, R.uniform(.92, 1.12)); t = NB + .3 + .55 * (i / 170) ** 1.2; q = tx(t); u = R.uniform(-3.6, 1.2); p = (q + u + 1.6, R.uniform(-1, 1), RZ(q) + R.uniform(2.75, 3.6)); x.throw(e, t, p, (R.uniform(10, 22), R.uniform(-2.6, 2.6), R.uniform(1.2, 5.2)), rest, [R.uniform(-9, 9) for _ in range(3)], 1.9, bounce=.2); vis([e], [(t, C2a)])
    k.sound("whoosh", A("cargo")); k.sound("thud", A("cargo") + .3); k.sound("thud", A("doesn't") + .1, -2)
    for i in range(16): a, b = R.uniform(-14, 60), R.choice((-1, 1)) * R.uniform(5.0, 8.5); e = x.inst(om, (a, b, rest(a, b) - .04), R.uniform(0, 360)); vis([e], cut(FRONT, S1) if b < 0 else [(S1, 1e9)])

    # stones thrown up by the wheels
    def spray(t0, t1, n, col, back=False, still=False, yy=None):
        for i in range(n):
            t = t0 + (t1 - t0) * (i + R.random()) / n; q = tx(t); s = yy or R.choice((-1, 1)); ax = R.choice((2.7, -1.95)) if not still else R.choice((-1.95, -3.1)); e = x.inst(col, (0, 0, 0), 0, R.uniform(.5, 1.15)); p = (q + ax + (.5 if not back else -.5), s * 1.1, RZ(q + ax) + .1); v_ = ((R.uniform(-7, -3) if back else R.uniform(2, 8)), s * R.uniform(.5, 3.6), R.uniform(2, 5.5))
            x.throw(e, t, p, v_, lambda a, b: RZ(a) + .02, [R.uniform(-9, 9) for _ in range(3)], 1.1, bounce=.1); vis([e], [(t, t + 1.1)])
    spray(SK0 + .3, SK1, 34, peb); spray(NB, NB + .36, 60, peb); spray(TP0 + .9, TP1 - .2, 36, peb); spray(SP0, SP1, 60, peb, True, True); spray(FIN0 + 1.0, FIN1 - .1, 70, peb); spray(A("drags"), A("drags") + .7, 24, peb, True)
    for a, b, n in ((SK0 + .4, SK1, 4), (NB + .02, NB + .4, 6), (SP0, SP1, 6), (FIN0 + 1.0, FIN1, 7)):
        for i in range(n): t = a + (b - a) * i / n; k.dust(t, P(tx(t) - 1, R.choice((-1.5, 1.5)), .15), 1.7, "#D8C8AE")
    # no brakes: smoke from the wheels
    for i in range(10): t = A("But", 2) + .1 + i * .17; k.dust(t, P(44 + R.choice((2.7, -1.95)), -1.35, .6), .55, "#E8E6E2", 5)
    for i in range(6): k.dust(CR + .5 + i * .45, (3.2, R.uniform(-.8, .8), 2.3), .9, "#D9D6D0", 6)

    # ------------------------------------------------------------ three big stones that show the difference
    def trio(ang, t0, t1, meet, seed, mats):
        hs = []
        for i, (dx, dz, dy) in enumerate(((-.42, .55, 0), (.42, .60, .05), (0, 1.12, -.05))):
            c = x.stones("hero", .34, [mats[i]], 1, ang, seed + i); o = c.objects[0]; c.objects.unlink(o); k.s.collection.objects.link(o); o.location = P(40 + dx * 1.5, -1.85 + dy, dz + .1); base = Vector(o.location); hs.append(o)
            if ang: mm = o.modifiers.new("bevel", "BEVEL"); mm.width, mm.segments = .012, 2
            vis([o], [(t0, t1)]); k.key(o, "location", t0, tuple(base + Vector((0, 0, 2.4))), "QUAD", "EASE_OUT"); k.key(o, "location", t0 + .3 + i * .07, tuple(base)); near_ = P(40 + dx * (.62 if ang else .9), -1.85 + dy, .34 + (dz - .5) * .74); k.key(o, "location", meet - .1, tuple(base + Vector((0, 0, -.04))), "QUAD", "EASE_IN"); k.key(o, "location", meet + .1, near_)
            k.key(o, "rotation_euler", t0, (i, i * 2, 0), "LINEAR"); k.key(o, "rotation_euler", meet, (i + .9, i * 2 + .7, 1.6)); 
            if ang: k.key(o, "location", t1 - .3, near_, "QUAD", "EASE_IN"); k.key(o, "location", t1, (near_[0], near_[1], near_[2] - 1.0))
            else:  # round ones slip off each other
                k.key(o, "location", meet + .55, P(40 + (-.62, .62, .06)[i], -1.85 + dy, (.18, .18, .26)[i]), "SINE"); k.key(o, "rotation_euler", meet + .55, (i + 1.5, i * 2 + (2.6, -1.2, 1.5)[i], 1.9))
        return hs
    edge = k.mat("edgey", "#FFC21A", .4, 0, 0, 0, .5); s1 = trio(True, A("crushed") - .15, A("and", 1) + .05, A("lock"), 60, crushedm)
    for o in s1:  # the sharp edges light up
        w = bpy.data.objects.new("edges", o.data.copy()); k.s.collection.objects.link(w); w.data.materials.clear(); w.data.materials.append(edge); wm = w.modifiers.new("w", "WIREFRAME"); wm.thickness = .022; wm.use_even_offset = False; w.parent = o; w.scale = (1.015,) * 3; vis([w], [(A("sharp") + .15, A("They") + .1)])
    s2 = trio(False, A("smooth") - .25, A("Now", 2) + .02, A("round") + .05, 70, [roundm[0], roundm[2], roundm[4]]); hy = [m for m in roundm[:1] + roundm[2:3] + roundm[4:5]]
    k.sound("rock", A("sharp")); k.sound("impact", A("lock"), 1); k.sound("rock", A("lock") + .02, 2); k.sound("pop", A("round")); k.sound("rock", A("ones"), -3)
    for m in hy: flash(m, A("round"), A("round") + .4)

    # ------------------------------------------------------------ rules and boards in the cut
    def tag(txt, w, loc, t, t1, size=.3, rot=0, h=.5, post=.55): b = x.sign(txt, w, h, loc, rot, size, post); vis([b], [(t - .3, t1)]); x.fall(b, t, 5); k.sound("wood", t); return b
    ft = x.rule(.31, P(43.6, CY - .1, -.32), "z", .12, .31 / 3); vis([ft], [(A("foot") - .3, C1b)]); x.fall(ft, A("foot"), 3); tag("1 FT", 1.1, P(44.5, CY - .15, -.02), A("foot") + .05, C1b, .34)
    r6 = x.rule(.155, P(X0 + .75, CY - .1, -.165), "z", .1, .155 / 2); vis([r6], [(A("six") - .3, C2b)]); x.fall(r6, A("six"), 3); tag("6 INCHES", 1.9, P(X0 + 2.1, CY - .15, -.02), A("six"), C2b, .32)
    r3 = x.rule(.9, P(35.7, CY - .1, -.92), "z", .15, .3); vis([r3], [(A("to", 2) - .3, C2b)]); x.fall(r3, A("three") - .08, 4); tag("3 FEET", 1.6, P(37.0, CY - .15, -.02), A("three"), C2b, .36)

    # ------------------------------------------------------------ speed sign, gantry, warning signs
    sp = k.group([k.box((.12, .12, 3.6), (0, .1, 1.8), steel, .01), k.box((1.7, .1, 2.1), (0, 0, 3.0), white, .06), k.text("YOUR SPEED", .2, (0, -.06, 3.8), ink), k.box((1.45, .03, 1.1), (0, -.05, 3.0), k.mat("screen", "#101214", .3), .02), k.text("90", .95, (0, -.075, 3.0), k.mat("led", "#FFB01E", .4, 0, 0, 0, 3)), k.text("MPH", .22, (0, -.06, 2.2), ink)], P(-60, -5.6, 0), "speed"); sp.rotation_euler[2] = RAD(62); vis([sp], cut(FRONT, S1)); flash(white, A("ninety"), A("ninety") + .35)
    def warn(loc, rot, txt):
        o = k.box((1.05, .05, 1.05), (0, 0, 2.6), painty, .04); o.rotation_euler[1] = math.pi / 4; o2 = k.box((.94, .055, .94), (0, 0, 2.6), ink, .03); o2.rotation_euler[1] = math.pi / 4; o3 = k.box((.89, .06, .89), (0, 0, 2.6), painty, .03); o3.rotation_euler[1] = math.pi / 4; g = k.group([k.box((.09, .06, 2.6), (0, .06, 1.3), steel), o, o2, o3, k.text(txt, .3, (0, -.04, 2.6), ink)], loc, "warn"); g.rotation_euler[2] = RAD(rot); return g
    warn(P(-44, 5.6, 0), 60, "9%"); warn(P(-92, 5.6, 0), 60, "9%"); warn((-16, 6.6, 0), 70, "CURVE")
    gan = [beams("gantry", [((0, s * 5.2, -.3), (0, s * 5.2, 7.4), .3) for s in (-1, 1)] + [((0, -5.2, z), (0, 5.2, z), .2) for z in (5.6, 7.2)] + [((0, -5.2 + i * 1.3, 5.6 if i % 2 else 7.2), (0, -3.9 + i * 1.3, 7.2 if i % 2 else 5.6), .09) for i in range(8)], steel, .01), k.box((.12, 8.6, 2.1), (-.25, 0, 6.45), painty, .05), k.box((.13, 8.3, 1.84), (-.255, 0, 6.45), ink, .04), k.box((.14, 8.18, 1.72), (-.26, 0, 6.45), painty, .04)]
    for s_, z in (("RUNAWAY", 6.88), ("TRUCK RAMP", 6.03)): t_ = k.text(s_, .86, (-.345, 0, z), ink); t_.rotation_euler[2] = -math.pi / 2; gan.append(t_)
    G = k.group(gan, (2.2, 0, 0), "gantry"); t = A("runaway"); vis([G], [(t - .32, 1e9)]); x.fall(G, t, 9, .32, .08); k.sound("impact", t, 2); k.sound("metal", t); k.dust(t, (2, -5, .1), 1.8); k.dust(t, (2, 5, .1), 1.8); flash(painty, t, A("ramp", end=True))

    # ------------------------------------------------------------ liner, drain, and water leaving
    LN0, LN1 = A("line") - .05, A("pit") + .15; liner = x.strip("liner", RX, lambda q: Tb(q) + .05, lambda q: Tb(q) + .0, CY - .02, HW - .03, linerm); lb = x.strip("linerback", RX, lambda q: RZ(q) + .06, lambda q: Tb(q), HW - .1, HW - .04, linerm)
    for o in (liner, lb): vis([o], [(LN0, C3b)]); reveal(o, ((LN0, 18), (LN1, 60)))
    lr = k.cyl(.34, 5.0, (0, 0, 0), linerm, .03, 40); lr.rotation_euler[0] = math.pi / 2; vis([lr], [(LN0, LN1 + .05)])
    for i in range(9): u = i / 8; q = 18 + 42 * u; k.key(lr, "location", LN0 + (LN1 - LN0) * u, (q, 1.35, Tb(q) + .36), "LINEAR"); k.key(lr, "rotation_euler", LN0 + (LN1 - LN0) * u, (math.pi / 2, q * 2, 0), "LINEAR")
    k.sound("whoosh", LN0, 0); k.sound("dirt", LN0 + .2); t = A("drain"); sl = math.atan(.09); pg = x.empty("drain", P(30, CY - .08, -1.24)); pg.rotation_euler[1] = -sl
    pp = k.cyl(.15, 34, (0, 0, 0), pipem, .01, 32); pp.rotation_euler[1] = math.pi / 2; pr = [k.cyl(.165, .05, (-17 + i * .5, 0, 0), pipem, .01, 32) for i in range(68)]
    for o in pr: o.rotation_euler[1] = math.pi / 2
    slots = boxes("slots", [((-16.75 + i * .5, 0, .15), (.22, .08, .03)) for i in range(68)] + [((-16.75 + i * .5, -.125, .085), (.22, .03, .06)) for i in range(68)], dark); x.par([pp, *pr, slots], pg); vis([pg], [(t - .3, C3b)]); x.slide(pg, t, (22, 0, 22 * .09), .34); k.sound("metal", t, 1); k.sound("thud", t); flash(pipem, t, t + .42)
    chan = x.strip("trench", RX, lambda q: Tb(q) - .02, lambda q: RZ(q) - 1.45, CY - .015, CY + .3, roundb); vis([chan], [(t - .25, C3b)])
    tf = [13 + i * .5 for i in range(69)]; v = [(q, CY - .02, z) for q in tf for z in (RZ(q) - 1.4, Tb(q) - .03)]; tface = k.add("trenchface", v, [(i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1) for i in range(len(tf) - 1)], roundb); grow(tface, peb, 330, (.5, 1.2), 6, False); vis([tface], [(t - .25, C3b)])
    wat = x.runwater("drainwater", (.07, .33, .45), (.7, .92, .95), .8, (.8, 5, 5), (2.2, 0, 0)); ws_ = k.box((34, .16, .1), P(30, CY - .2, -1.27), wat, .02); ws_.rotation_euler[1] = -sl; vis([ws_], [(RF + .25, C3b)]); k.sound("splash", RF + .2, -2)
    for i in range(46): t_ = RF + .15 + R.uniform(0, .7); q = 24 + R.uniform(0, 13); d = k.ball(.035, P(q, CY - .1, -.5), wat, (1, 1, 1.7)); vis([d], [(t_, min(C3b, t_ + .35))]); k.key(d, "location", t_, P(q, CY - .1, -.25), "QUAD", "EASE_IN"); k.key(d, "location", t_ + .33, P(q, CY - .12, -1.1))

    # ------------------------------------------------------------ service lane, anchors, tow truck
    L0, L1 = A("service") - .1, A("lane") + .2; SX = [1 + i * .5 for i in range(174)]; lane = x.strip("lane", SX, lambda q: RZ(q) + .06, lambda q: RZ(q) - .25, HW + .5, HW + 4.5, newasph)
    ledge = [x.strip("ledge", SX, lambda q: RZ(q) + .068, lambda q: RZ(q) + .05, y, y + .12, paintw) for y in (HW + .65, HW + 4.2)]
    for o in (lane, *ledge): reveal(o, ((L0, 0), (L1, 90))); vis([o], [(L0, 1e9)])
    k.sound("rock", L0); k.sound("dirt", L0 + .3); anchm = conc.copy(); ringm = steel.copy()
    for i, q in enumerate((20, 34, 48)):
        tor = k.tube([(.34 * math.cos(a / 16 * math.tau), 0, .34 * math.sin(a / 16 * math.tau)) for a in range(17)], .06, ringm); tor.location = (0, 0, .98); g = k.group([k.box((1.3, 1.3, .9), (0, 0, .25), anchm, .06), k.box((.3, .2, .3), (0, 0, .72), ringm, .03), tor], P(q, 9.5, 0), "anchor"); t = A("anchors") + (i - 1) * .12; vis([g], [(t - .3, 1e9)]); x.fall(g, t, 7); k.sound("thud", t, 1); k.dust(t, P(q, 9.3, .1), 1.1)
    for m in (anchm, ringm): flash(m, A("anchors") + .02, A("anchors") + .5)
    TT, TTW, _, _ = truck("tow", yellow, yellow, "tow"); tw0, tw1 = A("tow") - .75, A("truck", 7) + .05; ty = 6.5
    def towx(t): return 46 - 28 * ease((t - tw0) / (tw1 - tw0)) - 3.4 * ease((t - A("drags")) / 1.0) if t < HERO else 60
    x.bake(TT, "location", lambda t: P(towx(t), ty, .06), (HERO,)); TT.rotation_euler = (0, sl, math.pi); vis([TT], [(tw0, 1e9)]); [x.bake(w, "rotation_euler", lambda t: (0, -towx(t) / .52, 0), (HERO,)) for w in TTW]
    hookp = lambda t: Vector((towx(t) + 3.7, ty, RZ(towx(t)) + 2.8)); backp = lambda t: Vector((tx(t) - 4.25, .5 * ease((t - A("drags")) / .9), RZ(tx(t) - 4) + .75))
    cab = k.cyl(.035, 1, (0, 0, 0), rope, 0, 10); cab.rotation_mode = "QUATERNION"; CB0 = tw1 + .02; vis([cab], [(CB0, HERO)]); x.bake(cab, "location", lambda t: tuple((hookp(t) + backp(t)) / 2) if CB0 - .1 < t < HERO else (0, 0, -50), (HERO,)); x.bake(cab, "rotation_quaternion", lambda t: tuple((hookp(t) - backp(t)).to_track_quat("Z", "Y")) if CB0 - .1 < t < HERO else (1, 0, 0, 0), (HERO,)); x.bake(cab, "scale", lambda t: (1, 1, (hookp(t) - backp(t)).length) if CB0 - .1 < t < HERO else (1, 1, 1), (HERO,))
    k.sound("engine", tw0, 0); k.sound("metal", CB0); k.sound("engine", A("drags"), 2); k.sound("rock", A("drags") + .2)

    # ------------------------------------------------------------ forest, rocks, guard rails
    pines = [x.pine(1, 12, 2.5), x.pine(2, 9, 2.1, "#3F6B35"), x.pine(3, 14, 2.7, "#2E5629"), x.pine(4, 7, 1.8, "#4A7A3C")]; bush = [x.tree(5, 1.4, .9, 600), x.tree(6, 1.0, .9, 600)]; fr = []
    def free(a, b):
        if -14 < b < 11.5: return False
        if b < 0 and -70 < a < 75 and b > -34: return False
        return not (a > -60 and b > 0 and near(a, b)[0] < 8)
    n = 0
    while n < 1500:
        u = R.random(); a, b = (R.uniform(-330, 330), R.uniform(12, 330)) if u < .8 else (R.uniform(-300, 260), R.uniform(-260, -15))
        if not free(a, b) or (noise.noise(Vector((a * .02, b * .02, 5))) < -.18 and R.random() < .85): continue
        e = x.inst(pines[R.randrange(4)], (a, b, H(a, b) - .1), R.uniform(0, 360), R.uniform(.75, 1.4)); n += 1
        if b < 0: fr.append(e)
    for _ in range(150):
        a, b = R.uniform(-110, 110), R.choice((R.uniform(9.8, 26), R.uniform(-30, -6.5)))
        if a > -60 and b > 0 and near(a, b)[0] < 6.5: continue
        e = x.inst(bush[R.randrange(2)], (a, b, H(a, b)), R.uniform(0, 360), R.uniform(.5, 1.1)); (fr.append(e) if b < 0 else None)
    for i in range(26):
        a, b = R.uniform(-90, 100), R.choice((R.uniform(12, 30), R.uniform(-26, -9)))
        if a > -60 and b > 0 and near(a, b)[0] < 8: continue
        e = k.model(("namaqualand_boulder_02", "namaqualand_boulder_05")[i % 2], (a, b, H(a, b) - .15), R.uniform(0, 360), R.uniform(.7, 2.0)); (fr.append(e) if b < 0 else None)
    vis(fr, FRONT); rail, rf = [], []
    for y, lst, a0, a1 in ((-5.0, rf, -200, -18), (5.0, rail, -200, -34)):
        for a in range(a0, a1, 4): c = Vector(P(a + 2, y, 0)); lst += [((a + 2, y, c.z + .35), (.12, .16, .9), 0)]
        seg = [((a, y - .06 * (1 if y > 0 else -1), RZ(a) + z), (a + 4, y - .06 * (1 if y > 0 else -1), RZ(a + 4) + z), .06, .13) for a in range(a0, a1, 4) for z in (.55, .72)]; g = [boxes("railpost", lst, steel), beams("railbar", seg, steel, .01)]; (vis(g, FRONT) if y < 0 else None)
    # grass blades along the ramp and the cut
    gc = bpy.data.collections.new("tufts"); k.lib.children.link(gc)
    for i in range(4): k._blades(gc, 70 + i, 60, .2, .16, k.grass_mat("wild", "#42691C", "#8CA83C"))
    for y0, y1, sp_, m in ((4.05, 10.5, None, 26), (-9.5, -4.05, FRONT, 26)):
        gx = [i * 2.0 for i in range(-18, 46)]; pl = x.grid("tuftplane", gx, [y0, (y0 + y1) / 2, y1], lambda a, b: H(a, b) + .01, grassm, lambda a, b: a < 14 and b > 4 and near(a, b)[0] < 6); k.scatter(pl, gc, m, (.6, 1.5), 3, keep=False)
        if sp_: vis([pl], sp_)
        else: vis([pl], [(0, A("So", 6) + .1)])   # the service lane lies here later
    wide_ = x.grid("tuftplane3", gx, [-34, -28, -22, -16, -9.5], lambda a, b: H(a, b) + .01, grassm); k.scatter(wide_, gc, 11, (.8, 1.8), 5, keep=False); vis([wide_], FRONT)
    far_ = x.grid("tuftplane2", [i * 2.0 for i in range(2, 45)], [8.7, 11, 14], lambda a, b: H(a, b) + .01, grassm, lambda a, b: a < 22 and near(a, b)[0] < 6); k.scatter(far_, gc, 20, (.6, 1.5), 4, keep=False)
    for i, a in enumerate(range(-6, 90, 8)):  # red reflector posts along the ramp
        for s in (-1, 1): e = k.group([k.box((.1, .06, 1.0), (0, 0, .5), white, .015), k.box((.11, .07, .16), (0, 0, .82), tail, .01)], P(a + 8, s * 4.28, 0), "post"); vis([e], cut(FRONT, C1b) if s < 0 else [(C1b, 1e9)])

    # ------------------------------------------------------------ builder
    J = k.builder((-2.6, -3.0, .05), 30, 1.0); stand = lambda t, loc, rot, **p: x.stand(J, t, loc, rot, **p); pose = lambda t, d=.25, **p: k.pose(J, t, d, **p)
    k.key(J["root"], "location", 0, (-2.6, -40.0, 0), "CONSTANT")
    t = A("But") - .02; stand(t, (-2.35, -2.9, .02), -55, head=(0, -10)); pose(t + .2, .2, **x.HEAD, head=(8, 0)); pose(A("half") - .05, .25, armR=(-85, -38), armL=(-85, 38), elbowR=0, elbowL=0, head=(4, 0)); pose(A("long") - .1, .2, armR=(-85, -8), armL=(-85, 8))
    stand(S1, (-9, -6.5, 0), -120); pose(A("uphill") - .1, .25, armR=(-140, -14), head=(-10, 0)); t = A("But", 2) - .1; stand(t, P(42.0, -2.9, 0), 160, body=(12, 0), head=(14, 0)); pose(A("still"), .25, armR=(-95, 10), head=(20, 0)); pose(A("no", 2) + .1, .2, armR=(0, -34), armL=(0, 34), body=(0, 0), head=(-6, 0))
    t = BK + .02; stand(t, P(17.5, -.6, .05), 100, head=(0, 0)); pose(t + .15, .25, **x.HEAD, head=(-8, 0)); J_ = J["root"]; j0 = A("back") + .1; k.key(J_, "location", j0, P(17.5, -.6, .05), "QUAD", "EASE_OUT"); k.key(J_, "location", j0 + .22, P(17.0, -2.8, 1.0), "QUAD", "EASE_IN"); k.key(J_, "location", j0 + .45, P(16.6, -5.2, .05), "CONSTANT"); k.pose(J, j0, .15, body=(40, 0), armR=(-160, -20), armL=(-160, 20), elbowR=0, elbowL=0, legL=30, legR=-10); k.pose(J, j0 + .45, .2, body=(10, 0), legL=0, legR=0, armR=(-40, -20), armL=(-40, 20))
    t = S2; stand(t, P(-3, -6.0, 0), -100); pose(G0 + .1, .3, armR=(-150, -14), head=(-12, 0)); stand(C1a, (0, -60, -30), 0)
    stand(C1b, P(46, -5.6, 0), 120); pose(A("arrester"), .22, **x.CHEER, head=(-10, 0)); stand(A("But", 4) - .06, P(24.5, -6.4, 0), -60); pose(A("cargo"), .2, armR=(-120, -40), armL=(-120, 40), body=(-14, 0), head=(-16, 0)); stand(C2a, (0, -60, -30), 0)
    # pickaxe on the hard bed
    pk = k.group([k.cyl(.022, .95, (0, 0, -.42), k.tex("wood_planks", 1.4, tint=(1.6, 1.3, 1.0)), 0, 12), k.tube([(-.34, 0, -.8), (-.12, 0, -.88), (.12, 0, -.88), (.34, 0, -.8)], .03, steel)], (.05, 0, -.28), "pickaxe"); pk.parent = J["elbowR"]; pk.rotation_euler = (-.5, 0, 1.57); vis([pk], [(C2b, C3a)])
    t = A("and", 4) - .1; stand(C2b, P(-3, -6.2, 0), -90); pose(C2b + .3, .3, armR=(-150, -10), elbowR=-80, head=(6, 0)); stand(t, P(30, -.6, .05), -38)
    for i in range(3):
        u = A("gravel", 3) - .02 + i * .42; k.pose(J, u, .16, armR=(-165, 4), armL=(-165, -4), body=(-10, 0), head=(-6, 0)); k.pose(J, u + .17, .08, armR=(-48, 4), armL=(-48, -4), body=(24, 0), head=(14, 0)); k.pose(J, u + .26, .1, armR=(-88, 4), armL=(-88, -4), body=(8, 0)); k.sound("metal", u + .25, 3)
        for q in range(7): e = k.ball(.018, (0, 0, 0), edge); a = R.uniform(0, 6.28); hp = Vector(P(30, -.6, .07)) + Vector((-.45, -.62, 0)); x.throw(e, u + .25, tuple(hp), (math.cos(a) * 2.4, math.sin(a) * 2.4, R.uniform(1.5, 3.4)), RZ(30) + .05, life=.35); vis([e], [(u + .25, u + .58)])
    stand(C3a, P(22.6, .6, -.02), 20); pose(LN0, .3, armR=(-70, -10), armL=(-70, 10), body=(14, 0)); pose(LN1, .2, armR=(-150, -14), body=(0, 0), armL=(0, 9))
    stand(C3b, P(41.6, -2.6, .02), -64); pose(A("safe") - .1, .22, **x.CHEER, head=(-6, 0)); pose(A("completely") - .35, .22, **x.REST); pose(A("completely"), .22, armR=(-150, -14), elbowR=-100, head=(10, 0))
    t = A("So", 6) - .07; stand(t, P(28.5, -5.4, 0), 170); pose(A("anchors") - .1, .25, armR=(-150, -20), head=(-8, 0)); pose(A("drags"), .25, **x.CHEER, head=(-12, 0))
    stand(HERO, P(-7.5, -5.6, 0), -30); pose(HERO + .2, .3, **x.CHEER, head=(-8, 0)); x.wave(J, HERO + .6, 6); t = (A("only", 2) - .2) - .06; stand(t, P(33.0, -5.3, 0), -35, armR=(0, -14)); x.wave(J, t + .15, 4); pose(FIN1 - .15, .25, **x.HEAD, head=(-4, 0)); pose(A("stuck", 2) + .1, .3, armR=(0, -38), armL=(0, 38), elbowR=0, elbowL=0, head=(4, 0))

    # ------------------------------------------------------------ camera
    w, g = "whip", "glide"
    k.shots([
        (0, (25.5, -9.5, 9.4), (-16, .2, .2), 29),
        (A("But") - .05, (-4.6, -11.8, 2.5), (1.2, 0, 1.55), 34, w),
        (S1, (-27, -21, 13), (24, 1, 2.0), 31, w),
        (A("But", 2) - .1, P(50.8, -7.6, 1.5), P(44.2, -.8, 1.15), 32, w),
        (BK - .02, P(4.5, -5.6, 1.9), P(28, 0, 1.0), 30, w),
        (S2, (-16, -17.5, 11), (27, 0, 1.4), 31, w),
        (A("wheels") - .3, P(22, -9.5, 3.4), P(34, 0, .3), 32, w),
        (C1a, P(39.6, -5.2, 1.1), P(40, -1.6, .62), 40, "cut"),
        (A("and", 1) - .12, P(42.5, -13.5, 1.5), P(41.5, 0, .75), 34, w),
        (A("smooth") - .28, P(39.6, -5.2, 1.0), P(40, -1.6, .5), 40, w),
        (A("Now", 2) - .1, P(43.6, -13.8, 1.0), P(42.1, 0, .4), 34, w),
        (C1b, P(63, -15, 10.5), P(36, 0, -.2), 32, "cut"),
        (A("But", 4) - .1, P(-46, -8.2, 2.3), P(-72, -1.2, 2.3), 33, w),
        (NB - .62, P(32, -11.5, 3.6), P(15.5, 0, 1.7), 31, w),
        (C2a, P(8.8, -10.6, 1.0), P(7.6, 0, -.1), 34, "cut"),
        (A("and", 3) - .05, P(9.2, -10.4, 1.0), P(8.2, 0, -.1), 34, g),
        (A("three") + .1, P(35.6, -11.2, 1.1), P(35.3, 0, -.05), 34, g),
        (C2b, P(-15, -15, 8.5), P(21, 1, 0), 31, "cut"),
        (A("and", 4) - .12, P(26.8, -7.4, 2.0), P(30.1, -.6, .85), 35, w),
        (C3a, P(30.6, -11.8, 1.3), P(29.4, 0, -.3), 33, "cut"),
        (C3b, P(48.5, -8.8, 3.2), P(38.2, 0, 1.0), 32, "cut"),
        (A("completely") - .16, P(30.2, -5.4, .95), P(33.8, -1.0, .45), 33, w),
        (A("So", 6) - .1, (27.5, -15.5, 17), P(33.5, 4.6, .3), 31, w),
        (HERO, (-27, -11.5, 6.6), (18, .3, 3.4), 31, w),
        ((A("only", 2) - .2) - .1, P(42.5, -7.0, 2.1), P(27, -.6, 1.35), 32, w),
        (END, P(41.4, -6.4, 2.0), P(27.5, -.6, 1.35), 33, g)])
