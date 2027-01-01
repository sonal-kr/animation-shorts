"""Frozen lake, cut open along y = 0. Ice surface z = 0, lake bed z = -5.5, shore at x = 118, everything lies behind the cut (+y).
x: hole 1 at -70, drill site -50, snow pile -29, hole 2 at 72, blowout at 104, parking spot 30. Trucks drive along y = 2.6 towards +x.
The ice bends: D(x, y, t) is computed from the frame number in k.per_frame, trucks read the same function."""
import bpy, bmesh, functools, math, os, random
import numpy as np
from mathutils import Matrix, Vector, noise
from extras import Extras, RAD
LITE = bool(os.environ.get("LITE")); LY = 2.6; WL = -.14; BED = -5.5; SH = 118.0

def build(k):
    x = Extras(k); A = functools.lru_cache(None)(k.at); R = random.Random(13); V = Vector; tr = x.track; vis = x.vis; END = x.END; bake, boxes, beams, flash = x.bake, x.boxes, x.beams, x.flash
    k.grade = ("AgX - Medium High Contrast", -.14)
    k.sky(turn=200, strength=.8, sun=4.0, elev=33, azim=-32, tint="#FFE9CC")
    sm = lambda a, b, v: (lambda u: u * u * (3 - 2 * u))(max(0, min(1, (v - a) / (b - a))))
    N = lambda a, b=0, c=0: noise.noise(V((a, b, c)))
    def nsm(a, b, v): u = np.clip((v - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
    # ================================================================ materials
    def M(nt, op, a, b=None, c=None):
        q = nt.nodes.new("ShaderNodeMath"); q.operation = op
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
    def nz(nt, P, scale, detail=5): q = nt.nodes.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value, q.inputs["Detail"].default_value = scale, detail; nt.links.new(P, q.inputs["Vector"]); return q.outputs["Fac"]
    def new(name): m = k.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; return m, nt, nt.nodes["Principled BSDF"]
    def pos(nt): return nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    def xyz(nt, P): q = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(P, q.inputs[0]); return q.outputs
    def veins(nt, P, scale, width, wob=.35):
        """Thin crack lines: edges of warped cells."""
        n, l = nt.nodes, nt.links; no = n.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = scale * 1.7; l.new(P, no.inputs["Vector"]); va = n.new("ShaderNodeVectorMath"); va.operation = "MULTIPLY_ADD"; l.new(no.outputs["Color"], va.inputs[0]); va.inputs[1].default_value = (wob / scale,) * 3; l.new(P, va.inputs[2])
        vo = n.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = scale; l.new(va.outputs[0], vo.inputs["Vector"]); return rng(nt, vo.outputs["Distance"], 0, width, 1, 0)
    WHITE = []                                                                     # value nodes: milky ice at the drill site
    def white(nt, P): v = nt.nodes.new("ShaderNodeValue"); WHITE.append(v.outputs[0]); X = xyz(nt, P)[0]; return M(nt, "MULTIPLY", v.outputs[0], M(nt, "MULTIPLY", rng(nt, X, -62.5, -60), rng(nt, X, -20, -23)))
    def shadowclear(m, nt, col):
        """Sunlight passes through, tinted."""
        n, l = nt.nodes, nt.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket; lp, tp, mx = n.new("ShaderNodeLightPath"), n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeMixShader"); tp.inputs[0].default_value = (*col, 1)
        l.new(lp.outputs["Is Shadow Ray"], mx.inputs[0]); l.new(src, mx.inputs[1]); l.new(tp.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); return m
    icem, nt, b = new("icetop"); P = pos(nt); c = mix(nt, rng(nt, nz(nt, P, .22), .35, .68), (.035, .15, .20), (.16, .42, .50)); ck = M(nt, "MAXIMUM", M(nt, "MULTIPLY", veins(nt, P, .28, .009), .85), M(nt, "MULTIPLY", veins(nt, P, 1.1, .014), .4)); c = mix(nt, ck, c, (.72, .88, .92))
    dust = rng(nt, nz(nt, P, .55, 8), .56, .70); c = mix(nt, M(nt, "MULTIPLY", dust, .85), c, (.80, .86, .93)); c = mix(nt, M(nt, "MULTIPLY", white(nt, P), .82), c, (.72, .80, .86)); nt.links.new(c, b.inputs["Base Color"])
    nt.links.new(M(nt, "ADD", .06, M(nt, "MULTIPLY", dust, .6)), b.inputs["Roughness"]); b.inputs["Coat Weight"].default_value = .25; b.inputs["Coat Roughness"].default_value = .04; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .25, .03; nt.links.new(M(nt, "ADD", ck, dust), bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); shadowclear(icem, nt, (.62, .80, .84))
    facem, nt, b = new("iceface"); P = pos(nt); c = mix(nt, rng(nt, nz(nt, P, 1.6), .3, .7), (.30, .66, .76), (.58, .86, .92)); c = mix(nt, M(nt, "MULTIPLY", veins(nt, P, 2.4, .05), .7), c, (.93, .98, 1)); c = mix(nt, white(nt, P), c, (.90, .93, .95)); nt.links.new(c, b.inputs["Base Color"]); nt.links.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .16; b.inputs["Roughness"].default_value = .18; b.inputs["Coat Weight"].default_value = .5; shadowclear(facem, nt, (.7, .86, .9))
    underm, nt, b = new("iceunder"); P = pos(nt); c = mix(nt, rng(nt, nz(nt, P, .5), .3, .7), (.16, .46, .55), (.42, .74, .80)); nt.links.new(c, b.inputs["Base Color"]); nt.links.new(c, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .22; b.inputs["Roughness"].default_value = .2; shadowclear(underm, nt, (.8, .9, .92))
    T12 = A("white"); TG = A("grows")
    for v in WHITE: [k.key(v, "default_value", t, q, "SINE") for t, q in ((0, 0), (T12 - .1, 0), (T12 + .25, 1), (TG, 1), (TG + 1, .12))]
    snow = k.tex("snow_02", 3.2, tint=(1.16, 1.21, 1.30), bump=.8, spec=.25, sat=.5).copy(); x.twoscale(snow, .29); x.patchy(snow, .09, .92, 1.06); snowp = k.mat("snowplain", "#E6EDF6", .8, 0, 0, 0, 0, .35, 16); snowfar = k.mat("snowfar", "#DCE6F1", .85, 0, 0, 0, 0, .3, .8)
    waterm, nt, b = new("lakewater"); P = pos(nt); nt.links.new(mix(nt, rng(nt, nz(nt, P, .8), .35, .65), (.01, .07, .10), (.05, .22, .28)), b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .04; bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = .4, .12; n4 = nt.nodes.new("ShaderNodeTexNoise"); n4.noise_dimensions = "4D"; n4.inputs["Scale"].default_value = 1.6; nt.links.new(P, n4.inputs["Vector"]); nt.links.new(n4.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"]); k.key(n4.inputs["W"], "default_value", 0, 0.0, "LINEAR"); k.key(n4.inputs["W"], "default_value", 80, 60.0, "LINEAR"); shadowclear(waterm, nt, (.55, .8, .85))
    def glassy(name, col, dens, grad=None):
        """See-through sheet of water colour; grad = (z low, z high, density low, density high)."""
        m, nt, b = new(name); n, l = nt.nodes, nt.links; n.remove(b); tp, em, mx = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeEmission"), n.new("ShaderNodeMixShader"); em.inputs[0].default_value = (*col, 1); em.inputs[1].default_value = .75; mx.inputs[0].default_value = dens
        if grad: l.new(rng(nt, xyz(nt, pos(nt))[2], *grad), mx.inputs[0])
        l.new(tp.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], n["Material Output"].inputs[0]); return shadowclear(m, nt, (.96, .99, 1))
    wface = glassy("wface", (.05, .36, .46), .3, (BED, 0, .34, .20)); wfog = glassy("wfog", (.05, .33, .43), .4, (BED, 0, .52, .34))
    deep, nt, b = new("deep"); P = pos(nt); nt.nodes.remove(b); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(mix(nt, rng(nt, xyz(nt, P)[2], BED - 1, 0), (.015, .12, .17), (.10, .50, .58)), em.inputs[0]); em.inputs[1].default_value = .8; nt.links.new(em.outputs[0], nt.nodes["Material Output"].inputs[0])
    bedm = x.patchy(x.twoscale(k.tex("ganges_river_pebbles", 2.6, tint=(1.15, 1.12, .95), bump=1.0, spec=.15, sat=.7).copy(), .37), .35, .7, 1.25); soilm = x.soil(((-22, (.10, .085, .07)), (-12, (.16, .125, .10)), (-8.2, (.24, .18, .13)), (-6.4, (.30, .25, .18)), (1.5, (.20, .15, .11))), 2.4, 7.0, .7, -22.0, 1.6)
    dark, black, steel, chrome = k.mat("darkm", "#24272B", .5), k.mat("tire", "#17181A", .85), k.mat("steel", "#AEB4B9", .34, 1), k.mat("chrome", "#DDE2E6", .12, 1)
    lamp, tail, amber, red, yel = k.mat("lamp", "#FFF4D2", .2, 0, 0, .8, 1.5), k.mat("tail", "#C2130E", .25, 0, 0, .8, .5), k.mat("amber", "#F08A12", .3, 0, 0, .6, .3), k.mat("redp", "#C8261D", .4, 0, 0, .4), k.mat("yelp", "#F2B81A", .38, 0, 0, .4)
    whitep, boardm, ink, wood = k.mat("whitep", "#F2F1EC", .4, 0, 0, .3), k.mat("board", "#F4F1E6", .6), k.mat("ink", "#23211F", .6), k.tex("wood_planks", 1.4, tint=(1.6, 1.3, 1.0)); seat = k.mat("seat", "#6B5A48", .9)
    glass = k.mat("carglass", "#1E2C33", .05, 0, 0, .9, alpha=.38); orangep = k.mat("orangep", "#F26A12", .4, 0, 0, .4); tealp = k.mat("tealp", "#1F8F8A", .4, 0, 0, .3)
    hotm, coldm = k.mat("hot", "#FF4A12", .5, 0, 0, 0, .9), k.mat("coldarrow", "#1470FF", .5, 0, 0, 0, .8); clearice = k.mat("clearslab", "#8FD0DE", .05, 0, .55, .9, .06); milk = k.mat("milkslab", "#E9EFF2", .55, 0, 0, .2, .05, .3, 9)

    # ================================================================ times, truck paths
    T1, T2, T3_ = A("busts") - .05, A("toast") - .55, A("busts", 2) - .05                       # hole 1, hole 2, blowout
    X1 = lambda t: -70.2 - 20.0 * max(0, T1 - t) + 1.1 * (1 - math.exp(-max(0, t - T1) * 2.5))
    FL = A("floor", 2); PL0, PL1 = A("plow") - .55, A("plow") + 1.15
    run2 = tr((FL - .35, -15.0), (FL + .9, -8.5), (FL + 2.2, 4.0), (T2, 71.0), ease=False)
    def X2(t):
        if t < 30: return -62 + 27.5 * sm(PL0, PL1, t) ** .9 if t < PL1 else -34.5 - 5.0 * sm(PL1 + .25, PL1 + 1.5, t)
        u = max(0, t - FL + .3); d = 4.3 * u * u / 2 if u < 2.2 else 4.3 * 2.42 + 9.46 * (u - 2.2); total = 4.3 * 2.42 + 9.46 * (T2 - FL + .3 - 2.2); return 71.4 - total + min(d, total) + 1.0 * (1 - math.exp(-max(0, t - T2) * 2.5))
    TR0, TR1 = A("trick") - .6, A("catch") + .35
    def X3(t):
        if t < TR1: return 12 + 6.7 * (t - TR0)
        return 82.6 + 7.6 * (min(t, T3_) - TR1) * 1.0                                              # near the shore, towards the blowout
    PK = (88.0, 3.1)
    # wave crest near the shore: out to the beach, back under the truck
    B0, B1 = A("shore") - .3, A("bounces") + .05
    xw = tr((B0, 92.0), (B1, 114.5), (T3_, 104.0), ease=False)
    def D(X, Y, t, E=np.exp):
        """How far the ice is pushed up or down (numpy)."""
        d = 0.0 * X
        if 25.5 < t < 46: d = d - .46 * float(sm(A("snowbanks") - .2, A("cracks") + .1, t)) * E(-((X + 29) ** 2 / 26 + (Y - 1.2) ** 2 / 26))
        if FL - 1 < t < 60:
            c = X2(t); dep = .12 + .33 * sm(A("bends") - .35, A("bends") + .3, t) + .22 * sm(A("match"), A("surfing"), t) + .75 * sm(A("bends", 2), A("twice") + .5, t); dep *= 1 - sm(T2 + .2, T2 + 1.2, t); w = sm(A("wave") - .5, A("wave") + .2, t); ly = 20.0
            d = d - dep * E(-((X - c) ** 2 / 11 + (Y - LY) ** 2 / ly)) + w * dep * (.62 * E(-((X - c - 5.8) ** 2 / 6 + (Y - LY) ** 2 / 34)) + .34 * E(-((X - c + 6.4) ** 2 / 8 + (Y - LY) ** 2 / 34)) - .2 * E(-((X - c - 10.5) ** 2 / 7 + (Y - LY) ** 2 / 40)))
        if TR0 - .5 < t < TR1:
            c = X3(t); d = d - .14 * E(-((X - c) ** 2 / 12 + (Y - LY) ** 2 / 18))
            for j in range(5): a = t - (A("slower") - .6 + j * 1.0); s = float(sm(0, .5, a) * (1 - sm(2.2, 3.2, a))); xc = X3(t - a) + 3 + 11.5 * a if a > 0 else 0; d = d + (s * .44 * E(-((X - xc) ** 2 / 3.4 + (Y - LY) ** 2 / 60)) if s else 0)
        if TR1 <= t < T3_ + 2:
            c = X3(t); q = 1 - float(sm(T3_, T3_ + .25, t)); d = d - .14 * q * E(-((X - c) ** 2 / 12 + (Y - LY) ** 2 / 18)); s = float(sm(B0, B0 + .4, t)) * q; back = float(sm(B1, T3_, t)); d = d + s * (.40 + .35 * back) * E(-((X - xw(t)) ** 2 / 3.6 + (Y - LY) ** 2 / 90))
        s = float(sm(A("park") + .25, A("sags") + .5, t) * (1 - sm(A("move") + .35, A("two") + .6, t)))
        if s: d = d - .62 * s * E(-((X - PK[0]) ** 2 / 22 + (Y - PK[1]) ** 2 / 15))
        if E is np.exp: d = d * (1 - nsm(6.5, 9.0, Y))
        return d
    def Th(X, t):
        """Ice thickness along x."""
        g = float(sm(TG - .25, TG + .9, t)); z = nsm(-63, -58, X) * (1 - nsm(-21, -16, X)); late = float(t > 33.3); return .17 + .33 * np.maximum(z * g, late * nsm(-24, -18, X))
    memo = {}
    def Dn(a, b, t):
        """The same at one point, plain numbers: fast."""
        q = (round(a, 4), b, round(t, 4)); r = memo.get(q)
        if r is None: r = memo[q] = float(D(float(a), float(b), t, math.exp))
        return r

    # ================================================================ the ice
    ZONES = [(-76.0, -63.5, 0.0, 6.0, T1, 1), (65.5, 78.5, 0.0, 6.0, T2, 2), (98.0, 110.5, 0.0, 6.0, T3_, 3)]
    gx = [-400, -300, -220, -170, -140] + [round(-120 + i * .5, 3) for i in range(477)]; gy = [0, .4, .9, 1.4, 2, 2.6, 3.2, 3.8, 4.4, 5.2, 6, 7, 8, 9.5, 11.5, 14]; nx, ny = len(gx), len(gy)
    GX, GY = np.meshgrid(np.array(gx, float), np.array(gy, float)); GX, GY = GX.ravel(), GY.ravel(); inz = lambda a, b: any(q[0] < a < q[1] and q[2] <= b < q[3] for q in ZONES)
    f, mi = [], []
    for j in range(ny - 1):
        for i in range(nx - 1):
            if inz((gx[i] + gx[i + 1]) / 2, (gy[j] + gy[j + 1]) / 2): continue
            a = j * nx + i; f.append((a, a + 1, a + nx + 1, a + nx)); mi.append(0); q = a + nx * ny; f.append((q, q + nx, q + nx + 1, q + 1)); mi.append(1)
    n0 = 2 * nx * ny
    for i in range(nx - 1):
        if not inz((gx[i] + gx[i + 1]) / 2, .1): f.append((n0 + i, n0 + i + 1, i + 1 + n0 + nx, i + n0 + nx)); mi.append(2)
    ICE = k.add("lakeice", [(float(a), float(b), 0) for a, b in zip(GX, GY)] * 2 + [(a, 0, 0) for a in gx] * 2, f); [ICE.data.materials.append(m) for m in (icem, underm, facem)]; ICE.data.polygons.foreach_set("material_index", mi); ICE.data.shade_smooth()
    fx = np.array(gx, float)
    WF = k.add("waterface", [(a, .015, 0) for a in gx] + [(a, .015, -7.5) for a in gx], [(nx + i, nx + i + 1, i + 1, i) for i in range(nx - 1)], wface)
    zmask = np.zeros(nx, bool)
    for q in ZONES: zmask |= (fx >= q[0]) & (fx <= q[1])
    # ---- snow over the drill site: falls, gets plowed, makes a bank
    sx = [round(-64 + i * .4, 3) for i in range(116)]; sy = [0, .35, .7, 1.1, 1.6, 2.2, 2.8, 3.4, 4, 4.6, 5.0, 5.3, 5.6, 5.9, 6.2, 6.6, 7, 7.5, 8, 8.8, 9.6]; snx, sny = len(sx), len(sy); SX, SY = (q.ravel() for q in np.meshgrid(np.array(sx, float), np.array(sy, float)))
    SNZ = np.array([.05 * N(a * .6, b * .6, 3) + .09 * N(a * .17, b * .2, 8) for a, b in zip(SX, SY)]); edge = nsm(-64, -61, SX) * (1 - nsm(-21.5, -18, SX)); SN1, SN2 = A("wait") + .1, A("snow") + .1
    def SNOWH(t):
        g = float(sm(SN1, SN2, t)); h = g * edge * (.40 + SNZ); nose = X2(t) + 3.1 if PL0 < t < PL1 + .05 else (-31.0 if t >= PL1 else -99); done = (1 - nsm(nose - .5, nose + .2, SX)); lane = 1 - nsm(4.9, 5.5, SY)
        if t > PL0: bank = np.exp(-(SY - 6.0) ** 2 / .42) * (.85 + 1.6 * SNZ) * edge; h = h * (1 - done * lane) + done * bank
        if t > PL1 + 8: h = h * (1 - lane)
        return h - .07 * (1 - g) - .05 * (1 - edge) - .03 * (h < .03)
    f = [(j * snx + i, j * snx + i + 1, (j + 1) * snx + i + 1, (j + 1) * snx + i) for j in range(sny - 1) for i in range(snx - 1)]; n1 = snx * sny; SNF = k.add("snowcutface", [(a, -.006, 0) for a in sx] * 2, [(snx + i, snx + i + 1, i + 1, i) for i in range(snx - 1)], k.mat("snowcut", "#DDE6F0", .85, 0, 0, 0, .22, .3, 16)); SNF.visible_shadow = False
    SNW = k.add("snowsheet", [(float(a), float(b), 0) for a, b in zip(SX, SY)], f, snow, True); SNW.visible_shadow = False
    def per():
        t = (k.s.frame_current - 1) / k.fps; top = D(GX, GY, t); th = Th(GX, t); ft = top[:nx]; fth = Th(fx, t); n = nx * ny
        co = np.empty((2 * n + 2 * nx, 3)); co[:n, 0] = co[n:2 * n, 0] = GX; co[:n, 1] = co[n:2 * n, 1] = GY; co[:n, 2] = top; co[n:2 * n, 2] = top - th; co[2 * n:2 * n + nx] = np.stack([fx, 0 * fx, ft - fth], 1); co[2 * n + nx:] = np.stack([fx, 0 * fx, ft], 1); ICE.data.vertices.foreach_set("co", co.ravel()); ICE.data.update()
        w = np.empty((2 * nx, 3)); w[:, 0] = np.tile(fx, 2); w[:, 1] = .015; w[:nx, 2] = np.where(zmask, WL + (ft if t < T2 else 0), ft - fth + .01); w[nx:, 2] = -7.5; WF.data.vertices.foreach_set("co", w.ravel()); WF.data.update()
        h = SNOWH(t); s = np.empty((n1, 3)); dd = D(SX, SY, t); s[:, 0], s[:, 1], s[:, 2] = SX, SY, h + dd; s[:snx, 1] = -.006; SNW.data.vertices.foreach_set("co", s.ravel()); SNW.data.update(); q = np.empty((2 * snx, 3)); q[:, 0] = np.tile(sx, 2); q[:, 1] = -.006; q[:snx, 2] = s[:snx, 2]; q[snx:, 2] = np.minimum(dd[:snx], s[:snx, 2]); SNF.data.vertices.foreach_set("co", q.ravel()); SNF.data.update()
    k.per_frame = per
    wp_ = k.add("holewater", [(q[i], y_, WL) for q in ZONES for i, y_ in ((0, .02), (1, .02), (1, 6), (0, 6))], [(i, i + 1, i + 2, i + 3) for i in range(0, 12, 4)], waterm)
    # puddles that show where the ice sinks below water level
    pud = [k.add("puddle", [(a0, .01, -.16), (a1, .01, -.16), (a1, 9, -.16), (a0, 9, -.16)], [(0, 1, 2, 3)], waterm) for a0, a1 in ((-36, -22), (81, 95))]; vis([pud[0]], [(A("snowbanks"), 33.3)]); vis([pud[1]], [(A("park"), A("windows"))])

    # ---- plates of ice in the three holes
    def cells(x0, x1, y0, y1, n, seed):
        r = random.Random(seed); S = [(r.uniform(x0, x1), r.uniform(y0, y1)) for _ in range(n)]; out = []
        for i, (a, b) in enumerate(S):
            P = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            for j, (c, d) in enumerate(S):
                if i == j or not P: continue
                mx_, my_, ux, uy = (a + c) / 2, (b + d) / 2, c - a, d - b; side = [(p - mx_) * ux + (q - my_) * uy for p, q in P]; Q = []
                for e in range(len(P)):
                    g = (e + 1) % len(P); p, q = P[e], P[g]
                    if side[e] <= 0: Q.append(p)
                    if side[e] * side[g] < 0: u = side[e] / (side[e] - side[g]); Q.append((p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u))
                P = Q
            if len(P) > 2: out.append(P)
        return out
    def plate(P, th):
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P); n = len(P); o = k.add("plate", [(p - cx, q - cy, z) for z in (0, -th) for p, q in P], [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i + n, (i + 1) % n + n, (i + 1) % n, i) for i in range(n)]); [o.data.materials.append(m) for m in (icem, facem)]; o.data.polygons.foreach_set("material_index", [0] + [1] * (n + 1)); o.location = (cx, cy, 0); return o, cx, cy, max(math.hypot(p - cx, q - cy) for p, q in P)
    tilt = lambda a, b, t: (math.atan(Dn(a, b + .4, t) - Dn(a, b - .4, t)) / .8, -math.atan((Dn(a + .4, b, t) - Dn(a - .4, b, t)) / .8), 0)
    for x0, x1, y0, y1, tb, kind in ZONES:
        xc = (x0 + x1) / 2 + (.4 if kind < 3 else 0); th = .17 if kind == 1 else .5; rr = random.Random(50 + kind)
        for P in cells(x0, x1, y0, y1, 84 if kind != 2 else 70, 30 + kind):
            o, cx, cy, size = plate(P, th); d = math.hypot((cx - xc) / 1.25, cy - LY); hit = d < 3.5 + rr.uniform(-.3, .3) and cy + size < 5.9; t0 = tb + max(0, d - .8) * .09; ph, ta, tb_, sp = rr.uniform(0, 6), rr.uniform(-.5, .5), rr.uniform(-.5, .5), rr.uniform(.05, .3); ux, uy = (cx - xc) / max(d, .3), (cy - LY) / max(d, .3); near = d < 2.0
            if kind == 1: pre = None
            else: pre = True
            if not hit:
                if pre: a_, b_ = (36, 47) if kind == 2 else (51, 58); bake(o, "location", lambda t, cx=cx, cy=cy: (cx, cy, Dn(cx, cy, t)), t0=a_, t1=b_); bake(o, "rotation_euler", lambda t, cx=cx, cy=cy: tilt(cx, cy, t), t0=a_, t1=b_)
                continue
            if kind < 3:
                def lo(t, cx=cx, cy=cy, t0=t0, ph=ph, sp=sp, ux=ux, uy=uy, near=near):
                    z = Dn(cx, cy, min(t, t0)) if pre else 0
                    if t < t0: return (cx, cy, z)
                    u = t - t0; e = 1 - math.exp(-3.2 * u); up = max(0, 2.6 * u - 5.2 * u * u) * (.9 if near else .35); push = (1.5 if near else .55) * e; return (cx + ux * push * .7, max(.35, cy + uy * push * .5), z * math.exp(-4 * u) + up + (WL + .02 - sp * .25) * e + .035 * math.sin(2.1 * u + ph) * e)
                def ro(t, t0=t0, ph=ph, ta=ta, tb_=tb_, near=near, cx=cx, cy=cy):
                    g = tilt(cx, cy, min(t, t0)) if pre else (0, 0, 0)
                    if t < t0: return g
                    u = t - t0; e = 1 - math.exp(-3.5 * u); q = 1.0 if near else .5; w_ = math.exp(-4 * u); return (g[0] * w_ + q * (ta * e + 1.1 * ta * math.exp(-2 * u) * math.sin(7 * u) + .05 * math.sin(1.7 * u + ph)), g[1] * w_ + q * (tb_ * e + 1.1 * tb_ * math.exp(-2 * u) * math.sin(6 * u) + .05 * math.sin(1.9 * u + ph)), .3 * ta * e)
                a_, b_ = (tb - .3, 21) if kind == 1 else (36, 60); bake(o, "location", lo, t0=a_, t1=b_); bake(o, "rotation_euler", ro, t0=a_, t1=b_)
            else:
                v0 = V((ux * rr.uniform(1.5, 4.5), uy * rr.uniform(.6, 2.5) + .8, rr.uniform(6, 11.5) * (1.15 - d / 5))); wv = (rr.uniform(-6, 6), rr.uniform(-6, 6), rr.uniform(-2, 2))
                def fl(t, cx=cx, cy=cy, v0=v0, t0=t0):
                    u = t - t0
                    if u < 0: return V((cx, cy, Dn(cx, cy, t))), 0
                    te = (v0.z + math.sqrt(v0.z ** 2 + 2 * 9.8 * .1)) / 9.8; q = min(u, te); return V((cx + v0.x * q, max(.45, cy + v0.y * q), (v0.z * q - 4.9 * q * q) if u < te else (WL if abs(cx + v0.x * te - 104.2) < 4.2 and cy + v0.y * te < 5.6 else .22))), q
                bake(o, "location", lambda t, fl=fl: tuple(fl(t)[0]), t0=51, t1=59.5); bake(o, "rotation_euler", lambda t, fl=fl, wv=wv, cx=cx, cy=cy, t0=t0: tilt(cx, cy, t) if t < t0 else tuple(c * fl(t)[1] for c in wv), t0=51, t1=59.5)

    # ================================================================ lake bed, land, island
    B = lambda a, b=0: BED + .35 * N(a * .11, b * .11, 2) + .12 * N(a * .5, b * .5, 5) + (5.6 - BED * 0) * sm(99, SH + 1, a) + 1.5 * sm(SH, SH + 16, a)
    bx = [-400, -250, -160] + [round(-125 + i * .8, 2) for i in range(330)] + [160, 200, 280, 400]; by = [-.004, .5, 1.2, 2, 3, 4.5, 6, 8, 11, 15, 20, 26]
    x.grid("bedtop", bx, by, lambda a, b: B(a, b), bedm); x.strip("bedcut", bx, lambda a: B(a, 0) - .03, -120, 0, .3, soilm)
    k.add("deepwall", [(-400, 25, -9), (125, 25, -9), (125, 25, -.3), (-400, 25, -.3)], [(0, 1, 2, 3)], deep); [setattr(k.add("fog", [(-400, q, -7), (118, q, -7), (118, q, -.62), (-400, q, -.62)], [(0, 1, 2, 3)], wfog), "visible_shadow", False) for q in (5.5, 11)]
    def shoreline(b): return SH + 7 * N(b * .02, 4) + 3 * N(b * .07, 9) + .09 * max(0, b - 40)
    IS = (-30.0, 330.0)
    def land(a, b):
        s = a - shoreline(b); z = .10 + .10 * N(a * .07, b * .07, 1) + .05 * N(a * .3, b * .3, 2)
        q = 1 - sm(SH - 14, SH - 8, a); z = z * (1 - q + q * sm(9.5, 11.5, b)) - .06 * q * (1 - sm(9.4, 10.6, b))
        if s > -4: z += 1.9 * sm(-3, 13, s) + 5 * sm(10, 90, s) + 2.2 * sm(6, 40, s) * N(a * .035, b * .035, 6)
        r = math.hypot((a - IS[0]) / 1.9, b - IS[1]); z += 15 * sm(66, 10, r) * (1 + .35 * N(a * .03, b * .03, 11)); z += 46 * sm(470, 760, b) * (.55 + .6 * abs(N(a * .006, b * .006, 3))) ; return z
    fa = sorted(set([-700, -560, -440, -350, -290] + [-250 + i * 7 for i in range(50)] + [100 + i * 3 for i in range(40)] + [225, 240, 260, 290, 330, 400, 500, 650])); fb = [9.4, 11, 13, 15.5, 18, 21, 25, 30, 36, 43, 51, 60, 70, 82, 95, 110, 126, 143, 160, 178, 196, 214, 232, 250, 266, 282, 298, 314, 330, 346, 362, 378, 394, 415, 440, 470, 510, 560, 620, 690, 760, 840]
    lsn = snow.copy(); lsn.name = "lakesnow"; nt = lsn.node_tree; b_ = nt.nodes["Principled BSDF"]; P = pos(nt); src_ = b_.inputs["Base Color"].links[0].from_socket; Z_ = xyz(nt, P)[2]; Y_ = xyz(nt, P)[1]; f_ = M(nt, "MULTIPLY", rng(nt, nz(nt, P, .045, 7), .46, .55), M(nt, "MULTIPLY", rng(nt, Z_, .45, .25), rng(nt, Y_, 12, 30))); nt.links.new(mix(nt, M(nt, "MULTIPLY", f_, .88), src_, (.13, .34, .46)), b_.inputs["Base Color"]); x.grid("farsnow", fa, fb, land, lsn); la = [round(112 + i * 1.0, 1) for i in range(60)] + [176, 190, 215, 250, 320, 420]; lb = [0, 1, 2, 3, 4.5, 6, 7.5, 9.4]
    landf = lambda a, b: max(land(a, b), B(a, b) + .28) if a > SH - 3 else land(a, b) - .14 * (1 - sm(SH - 6, SH - 3, a)); x.grid("nearshore", la, lb, landf, snow); k.add("snowcut", [(a, -.003, landf(a, 0)) for a in la] + [(a, -.003, max(landf(a, 0) - .34, B(a, 0) - .02)) for a in la], [(len(la) + i, len(la) + i + 1, i + 1, i) for i in range(len(la) - 1)], snowp)
    k.add("edgesnow", [(a, 9.0 + 1.1 * N(a * .25, 3) * 1.0 + .5 * N(a * .9, 7), .012) for a in gx] + [(a, 10.6, .09) for a in gx], [(i, i + 1, nx + i + 1, nx + i) for i in range(nx - 1)], snow, True)
    # the lane that gets cleared later, with its snowbank
    def bank(name, a0, a1, y_, h, mat=snow, seed=1):
        xs = [a0 + i * .5 for i in range(int((a1 - a0) / .5) + 1)]; pr = [(-1.0, -.03), (-.6, .45), (-.25, .9), (.1, 1), (.5, .7), (.9, .3), (1.4, .02)]; v = [(a + .2 * N(a * 2, q), y_ + p * (.9 + .5 * N(a * .4, seed)) + .12 * N(a * 1.3, p, seed), h * q * (.85 + .7 * N(a * .55, p * 2, seed)) * sm(0, 2.5, min(a - a0, a1 - a)) - .03) for a in xs for p, q in pr]; n = len(pr); return k.add(name, v, [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for i in range(len(xs) - 1) for j in range(n - 1)], mat, True)
    bk = [bank("bank1", -19, 64, 7.0, .8), bank("bank2", 80, 90, 9.4, .6, seed=5)]; vis(bk, [(33.3, 1e9)]); ob = bank("bank0", -140, -64, 9.6, .35, seed=8)
    # trees, cabins, shanties
    fp = k.ph / "models" / "fir_sapling_medium" / "fir_sapling_medium.blend"
    with bpy.data.libraries.load(str(fp)) as (src, dst): dst.objects = [q for q in src.objects if q.endswith(("medium_a_LOD1", "medium_b_LOD1", "medium_c_LOD1"))]
    firs = []
    for o in dst.objects: c = bpy.data.collections.new("fir" + o.name[-6:]); k.lib.children.link(c); c.objects.link(o); o.location = (0, 0, 0); firs.append(c)
    def frost(m, amt=.55):
        nt = m.node_tree; b = nt.nodes["Principled BSDF"]; i = b.inputs["Base Color"]; g = nt.nodes.new("ShaderNodeNewGeometry"); z = xyz(nt, g.outputs["Normal"])[2]; f_ = M(nt, "MULTIPLY", rng(nt, M(nt, "ADD", z, M(nt, "MULTIPLY", nz(nt, g.outputs["Position"], 1.3), .8)), .55, .95), amt); src_ = i.links[0].from_socket if i.links else tuple(i.default_value); nt.links.new(mix(nt, f_, src_, (.86, .91, .97)), i); return m
    x.leafmats(); pines = [x.pine(1, 12, 2.5, "#2E5A33"), x.pine(2, 9, 2.1, "#35653A"), x.pine(3, 14, 2.8, "#274E2C")]; [frost(m, .42) for n_, m in list(k.mats.items()) if n_.startswith("pine")]
    def plant(a, b, s): x.inst(pines[R.randrange(3)], (a, b, land(a, b) - .2), R.uniform(0, 360), s * R.uniform(.75, 1.25))
    for _ in range(190 if LITE else 420): b = R.uniform(4, 250); a = shoreline(b) + 9 + 75 * R.random() ** 1.5; (plant(a, b, .9) if not (b < 26 and a < 150) else None)
    for _ in range(200 if LITE else 520):
        q, r = R.uniform(0, math.tau), 62 * math.sqrt(R.random()); a, b = IS[0] + 1.9 * r * math.cos(q), IS[1] + r * math.sin(q)
        if land(a, b) > 1.2 and not (b < IS[1] - 30 and abs(a - IS[0] - 8) < 26): plant(a, b, 1.15)
    for _ in range(120 if LITE else 380): a, b = R.uniform(-620, 560), R.uniform(520, 640); x.inst(pines[R.randrange(3)], (a, b, land(a, b) - .5), R.uniform(0, 360), R.uniform(1.4, 2.4))
    x.hills(900, 120, "#8FA6BE", 3, 220, 8, 50, .0015, 30)
    glow, trim = k.mat("glow", "#FFC46B", .3, 0, 0, .4, 1.4), k.mat("trim", "#F3F0E6", .5)
    def house(name, col, w, d, h, church=False):
        m = x.island(k.mat("cab" + name, col, .65, 0, 0, 0, 0, .12, 24), .88, 1.1); nr = int(h / .2); o = [boxes("sid", [((0, 0, .2 + (i + .5) * h / nr), (w + .04 * (i % 2), d + .04 * (i % 2), h / nr * .98)) for i in range(nr)], m)]; top = .2 + h; pk = top + w * .42
        o += [x.side("gab", [(-w / 2, top), (w / 2, top), (0, pk)], -d / 2, d / 2, m)] + [x.side("roof", [(0, pk), (s * (w / 2 + .4), top - .28), (s * (w / 2 + .4), top + .02), (0, pk + .32)], -d / 2 - .4, d / 2 + .4, snowp, .05) for s in (-1, 1)]
        o.append(boxes("win", [q for a in (-w * .28, w * .28) for q in (((a, -d / 2 - .03, 1.5), (1.0, .08, 1.15), 0), ((a, -d / 2 - .07, 1.5), (.8, .06, .95), 1), ((a, -d / 2 - .11, 1.5), (.05, .03, .95), 0))] + [((0, -d / 2 - .04, 1.15), (.95, .08, 1.95), 0), ((0, -d / 2 - .08, 1.12), (.8, .05, 1.8), 2)] + [q for s in (-1, 1) for a in (-d * .25, d * .25) for q in (((s * (w / 2 + .04), a, 1.5), (.08, 1.0, 1.1), 0), ((s * (w / 2 + .08), a, 1.5), (.05, .8, .9), 1))], [trim, glow, redp if (redp := red) else red]))
        if church: o += [k.box((2.2, 2.2, 8), (0, -d / 2 - .6, 4), m, .03), k._mesh("spire", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=1.8, radius2=.05, depth=5), dark, (0, -d / 2 - .6, 10.5))]; o[-1].rotation_euler[2] = math.pi / 4
        else: o.append(k.box((.6, .6, 1.8), (w * .26, d * .1, pk - .2), k.mat("brick", "#8A4A38", .9), .02))
        return x.coll("house" + name, o)
    H_ = [house("a", "#9E3B2C", 6, 7, 2.7), house("b", "#3E6C93", 5.6, 6.5, 2.6), house("c", "#D9C28A", 6.4, 7, 2.7), house("d", "#5E7F5A", 6, 7, 2.6)]; CH = house("e", "#F1EEE4", 6.4, 11, 4.2, True)
    for a, b, r, c, s in ((138, 13, -62, 0, 1.15), (141, 27, -70, 1, 1.1), (147, 42, -75, 2, 1.1), (139, 58, -80, 3, 1.1), (152, 22, -65, 2, 1.0), (150, 72, -84, 0, 1.1)): x.inst(H_[c], (a, b, land(a, b) - .25), r, s)
    for i, (a, c) in enumerate(((-52, 0), (-40, 1), (-29, 2), (-6, 3), (6, 0), (17, 1), (-62, 2), (-34, 3), (0, 2))): b = IS[1] - 60 + (14 if i > 6 else 3 * (i % 2)); x.inst(H_[c], (a, b, land(a, b) - .3), R.uniform(-15, 15), 1.5)
    x.inst(CH, (-18, IS[1] - 52, land(-18, IS[1] - 52) - .3), 4, 1.7)
    lh = k.group([k._mesh("lh", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=2.0, radius2=1.3, depth=11), whitep, (0, 0, 5.5), 0, True, True), k.cyl(1.72, 2.2, (0, 0, 6.2), red, .02), k.cyl(1.9, .3, (0, 0, 11.1), dark, .02), k.cyl(1.0, 1.7, (0, 0, 12), glow, .02), k._mesh("lhr", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=1.5, radius2=.05, depth=1.4), red, (0, 0, 13.5), 0, True, True)], (128, 46, land(128, 46) - .3), "lighthouse")
    def shanty(name, col): m = x.island(k.mat("sh" + name, col, .6, 0, 0, 0, 0, .1, 30), .88, 1.1); return x.coll("shanty" + name, [boxes("sw", [((-.84 + i * .24, s * .9, 1.15), (.225, .05, 1.9)) for i in range(8) for s in (-1, 1)] + [((s * .95, -.84 + i * .24, 1.15), (.05, .225, 1.9)) for i in range(8) for s in (-1, 1)], m, .004), boxes("sd", [((.1, -.94, 1.05), (.72, .05, 1.6), 0), ((.1, -.97, 1.45), (.4, .03, .4), 1), ((0, 0, .14), (2.0, 1.95, .1), 2), ((-.6, 0, .05), (.1, 2.2, .1), 2), ((.6, 0, .05), (.1, 2.2, .1), 2)], [trim, glow, wood], .01), k.box((2.2, 2.15, .1), (0, 0, 2.18), dark, .02), k.box((2.16, 2.1, .12), (0, 0, 2.28), snowp, .05), k.cyl(.07, .9, (.6, .5, 2.6), steel, .01, 14)])
    SHN = [shanty("a", "#C8402C"), shanty("b", "#2F7F8C"), shanty("c", "#E0A52C"), shanty("d", "#5A8A4A")]
    for a, b, r, c in ((-138, 15, 10, 3), (-129, 19, -12, 1), (-121, 14, 20, 2), (-113, 18, -8, 0), (-98, 13.5, 12, 1), (-92, 17, 14, 0), (-81, 26, -20, 1), (-60, 21, 8, 2), (-44, 15, -12, 3), (-37, 24, 20, 0), (-24, 18, -8, 1), (-8, 22, 12, 2), (6, 16, -16, 3), (19, 25, 5, 0), (43, 18, 10, 1), (52, 27, -14, 2), (61, 20, 18, 3), (76, 24, -8, 0), (88, 30, 10, 1), (-104, 24, 30, 2), (91.9, 7.6, -14, 2)): x.inst(SHN[c], (a, b, .03 if b > 9 else 0), r, 1.0)
    for a, b, s in ((120.5, 1.2, .9), (123, 4.6, 1.5), (119, 8.2, .8), (126, 2, 1.2), (121.5, 11.5, 1.1), (124, 17, 1.6), (119.5, 24, 1.2)): k.model("namaqualand_boulder_02", (a, b, landf(a, b) - .15 if b < 9.4 else land(a, b) - .15), R.uniform(0, 360), s)
    for i in range(46): a = R.uniform(-136, 96); b = R.uniform(.5, 9); k.model("namaqualand_boulder_02" if i % 3 else "boulder_01", (a, b, B(a, b) - .08), R.uniform(0, 360), R.uniform(.25, .85) * (1 if i % 3 else .5))
    for a, b, r in ((-57, 2.6, 20), (-20, 3.2, 110), (36, 2.4, 60), (66, 3.5, 10), (-96, 3, 80)): k.model("dead_tree_trunk", (a, b, B(a, b) + .05), r, .8)
    wm = k.grass_mat("weed", "#1F5A34", "#6FA24A"); wc = bpy.data.collections.new("weeds"); k.lib.children.link(wc); [k._blades(wc, 300 + i, n=16, h=1.15, spread=.16, mat=wm) for i in range(4)]
    for o in wc.objects: [setattr(v_, "co", V((v_.co.x + (v_.co.x * 2.2 if 0 else 0), v_.co.y, v_.co.z))) for v_ in o.data.vertices]
    wpnt = []
    for i in range(200): a = R.uniform(-138, 92); q = R.randrange(4); e = bpy.data.objects.new("weed", wc.objects[q].data); k.s.collection.objects.link(e); b = R.uniform(.25, 8); e.location = (a, b, B(a, b) - .05); s = R.uniform(.7, 1.5); e.scale = (s * 5, s * 5, s); e.rotation_euler[2] = R.uniform(0, 6)
    st = x.stones("bedstones", .13, [k.mat(f"bs{i}", c, .8, 0, 0, 0, 0, .2, 20) for i, c in enumerate(("#7C7468", "#5F5A52", "#948775", "#6A7068"))]); pl = k.add("bedplane", [(a, b, B(a, b)) for b in (0, 3, 7) for a in range(-120, 96, 3)], [(j * 72 + i, j * 72 + i + 1, (j + 1) * 72 + i + 1, (j + 1) * 72 + i) for j in range(2) for i in range(71)], bedm); k.scatter(pl, st, 2.2 if LITE else 4, (.4, 1.8), 4, keep=False)
    # fish
    def fish(name, c1, c2):
        m1, m2 = k.mat(name + "1", c1, .25, .2, 0, .8), k.mat(name + "2", c2, .35, 0, 0, .5); body = [(-.5, .0), (-.4, .05), (-.2, .13), (.05, .165), (.28, .13), (.42, .07), (.5, .015)]; v, f, S_ = [], [], 18
        for a, r in body: v += [(a, .48 * r * math.cos(q / S_ * math.tau), r * math.sin(q / S_ * math.tau)) for q in range(S_)]
        for i in range(6): f += [(i * S_ + j, (i + 1) * S_ + j, (i + 1) * S_ + (j + 1) % S_, i * S_ + (j + 1) % S_) for j in range(S_)]
        fins = [x.side("fin", p, -.008, .008, m2) for p in ([(-.44, 0), (-.68, .17), (-.62, 0), (-.68, -.17)], [(-.18, .11), (-.1, .26), (.16, .2), (.14, .14)], [(-.15, -.12), (-.2, -.22), (-.02, -.14)], [(.15, -.13), (.06, -.24), (.24, -.12)])]
        eyes = [k.ball(.024, (.36, s * .048, .035), whitep) for s in (-1, 1)] + [k.ball(.014, (.372, s * .066, .037), k.mat("pupil", "#0C0C0C", .1)) for s in (-1, 1)]; return x.coll(name, [k.add("fb", v, f, m1, True)] + fins + eyes)
    FI = [fish("walleye", "#A79232", "#D9B648"), fish("trout", "#5B7F6B", "#D9763C"), fish("perch", "#C9A227", "#E2622A")]
    def school(c, s, t0, t1, a0, b, z, v, ph):
        e = x.inst(FI[c], (0, 0, 0), 0, s); rev = v < 0; bake(e, "location", lambda t: (a0 + v * (t - t0), b + .35 * math.sin(.7 * t + ph), z + .22 * math.sin(1.1 * t + ph)), t0=t0, t1=t1); bake(e, "rotation_euler", lambda t: (0, 0, (math.pi if rev else 0) + .22 * math.sin(9 * t + ph)), t0=t0, t1=t1); vis([e], [(t0, t1)]); return e
    for i, (t0, t1, a0, n_, sp) in enumerate(((0, 3.6, -134, 18, 17.5), (2.6, 7.0, -73, 7, .9), (6.6, 15, -52, 7, .35), (14.6, 21.2, -50, 8, .3), (20.6, 29, -46, 8, .5), (25.5, 34, -32, 7, .35), (34.4, 41, -8, 22, 7.6), (40.5, 45.8, 62, 7, 1.2), (45.4, 52, 20, 9, 4.6), (52, 58.4, 90, 7, .7), (60.6, 69.5, 83, 9, .4))):
        for j in range(n_): school(j % 3, R.uniform(.7, 1.3), t0, t1, a0 + R.uniform(-2, 9 if n_ < 20 else 24), R.uniform(.5, 3.6), R.uniform(-4.2, -1.3) if a0 < 88 else R.uniform(-2.6, -1.4), sp * R.uniform(.8, 1.2) * (1 if j % 4 else -.5 if sp < 2 else 1), R.uniform(0, 6))

    # ================================================================ pickups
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
    TA, WA, wiA, mA = pickup("red", "#C4211A"); TBl, WB, wiB, mB = pickup("blue", "#1E5FA8"); TC, WC, wiC, mC = pickup("yellow", "#E9A915")
    # a driver, the same builder sitting
    JD = k.builder((0, 0, 0), 90, .92); k.pose(JD, None, legL=-82, legR=-82, kneeL=75, kneeR=75, armR=(-62, -6), armL=(-62, 6), elbowR=-28, elbowL=-28); drv = x.coll("driver", [JD["root"], *JD["root"].children_recursive]); DR = [x.inst(drv, (-.3, .42, .36), 0, 1, q) for q in (TA, TBl, TC)]
    def ride(T, W, path, t0, t1, y=LY, flip=False, cuts=()):
        """Keep the wheels on the bent ice."""
        def st(t): a = path(t); f_, r_ = Dn(a + 1.72, y, t), Dn(a - 1.72, y, t); return a, (f_ + r_) / 2, math.atan2(f_ - r_, 3.44)
        return st
    # ---- truck 1: races, breaks through, ends nose down
    def p1(t):
        u = t - T1
        if u < 0: return (X1(t), LY, .015 * math.sin(31 * t)), (0, .012 * math.sin(23 * t), 0)
        e = sm(0, 2.0, u); q = sm(0, 1.1, u); return (X1(t), LY - .2 * e, -1.30 * e + .16 * math.sin(5 * u) * math.exp(-1.2 * u) * q - .1 * sm(2, 2.6, u)), (.16 * e, RAD(66) * sm(0, 1.5, u) + .05 * math.sin(4 * u) * math.exp(-u), .10 * e)
    bake(TA, "location", lambda t: p1(t)[0], t1=12); bake(TA, "rotation_euler", lambda t: p1(t)[1], t1=12); [bake(w, "rotation_euler", lambda t: (0, X1(t) / .42 + 14 * max(0, min(t, 5) - T1), 0), t1=6) for w in WA]; flash(mA, A("truck"), A("truck") + .5)
    # cracks chasing it
    TE = A("drill"); cr = []; r_ = random.Random(3); bluegap = k.mat("crackgap", "#03222E", .15); wedge = k.mat("crackedge", "#D8F0F6", .3, 0, 0, .3, .1)
    def crackline(a0, a1, y_, seed, w=.09, step=.55, amp=.5):
        r = random.Random(seed); pts = []; a, b = a0, y_
        while (a < a1) == (a0 < a1): pts.append((a, max(.12, b))); a += math.copysign(step * r.uniform(.6, 1.4), a1 - a0); b = y_ + r.uniform(-amp, amp)
        out = []
        for i in range(len(pts) - 1):
            (p, q), (u, v) = pts[i], pts[i + 1]; L = math.hypot(u - p, v - q); nx_, ny_ = -(v - q) / L, (u - p) / L; c = w * r.uniform(.5, 1.3)
            for s_, z, m in ((c + .05, .006, wedge), (c, .010, bluegap)): out.append((p, k.add("crack", [(p + nx_ * s_, q + ny_ * s_, z), (p - nx_ * s_, q - ny_ * s_, z), (u - nx_ * s_, v - ny_ * s_, z), (u + nx_ * s_, v + ny_ * s_, z)], [(0, 1, 2, 3)], m)))
            if r.random() < .65: an = r.uniform(.5, 1.3) * r.choice((-1, 1)); L2 = r.uniform(.6, 1.9); e = (u + math.cos(an) * L2 * math.copysign(1, a0 - a1), max(.05, v + math.sin(an) * L2)); w2 = c * .45; out.append((p, k.add("crack", [(u, v + w2, .008), (u, v - w2, .008), (*e, .008)], [(0, 1, 2)], wedge if r.random() < .5 else bluegap)))
        return out
    for lane, sd in ((1.7, 1), (3.5, 2), (2.6, 5)):
        for a, o in crackline(-142, -73.5, lane, sd, .17 if lane != 2.6 else .09):
            t_ = T1 - (-70.2 - a) / 20.0 + .09 + .05 * r_.random(); vis([o], [(t_ if t_ > .02 else 0, 21)])
    for i in range(26):                                                             # plates that kick up behind the wheels
        a = -128 + i * 2.15; t_ = T1 - (-70.2 - a) / 20.0 + .26; s = R.uniform(.25, .55); o = plate([(0, 0), (s, .1 * s), (s * .8, s * .9), (.1 * s, s * .7)], .1)[0]; b = LY + R.choice((-1, 1)) * R.uniform(.5, 1.2); vis([o], [(max(0, t_), 21)]); x.throw(o, max(.02, t_), (a, b, .05), (R.uniform(1, 5), R.uniform(-1.3, 1.3), R.uniform(2, 4.5)), .08, (R.uniform(-7, 7), R.uniform(-7, 7), 2), 1.0)
    # snow and water thrown about
    drop, mist = k.mat("drop", "#DDF2F7", .1, 0, 0, .8, .15), "#EAF4FA"
    def spray(t0, t1, fn, n, mat=snowp, size=(.025, .07), v=((-4, 1), (-2.2, 2.2), (1.5, 4.5)), rest=.02, life=.8, seed=1):
        r = random.Random(seed)
        for i in range(n if not LITE else n // 2): t = t0 + (t1 - t0) * i / n; p = fn(t); o = k.ball(round(r.uniform(*size), 2) or .03, (0, 0, 0), mat); x.throw(o, t, (p[0] + r.uniform(-.3, .3), max(.1, p[1] + r.uniform(-1, 1)), p[2]), tuple(r.uniform(*q) for q in v), rest, (0, 0, 0), life, bounce=.1); vis([o], [(t, t + life)])
    def burst(t, c, n, up=(4, 9), side=3.2, mat=drop, size=(.03, .11), rest=WL, life=1.5, seed=2):
        r = random.Random(seed)
        for i in range(n if not LITE else n // 2): q = r.uniform(0, math.tau); u = r.uniform(.2, 1) * side; o = k.ball(round(r.uniform(*size), 2), (0, 0, 0), mat); tt = t + r.uniform(0, .25); x.throw(o, tt, (c[0] + math.cos(q) * r.uniform(0, 1.6), max(.15, c[1] + math.sin(q) * r.uniform(0, 1.2)), c[2]), (math.cos(q) * u, max(-c[1] + .2, math.sin(q) * u), r.uniform(*up)), rest, (0, 0, 0), life, bounce=.05); vis([o], [(tt, tt + life)])
    spray(0, T1, lambda t: (X1(t) - 1.9, LY, .1), 240, size=(.03, .10), v=((-2, 7), (-3, 3), (1.5, 5))); [k.dust(t, (X1(t) - 2.4, LY + R.uniform(-.8, .8), .25), .8, mist, 5) for t in [i * .22 for i in range(16)]]
    burst(T1, (-69.0, LY, 0), 130); burst(T1 + .5, (-69.5, LY, 0), 70, (3, 7), 2.4, seed=5); [k.dust(T1 + i * .12, (-69.5 + R.uniform(-1.5, 1.5), LY - .5, .2), 1.3, mist, 7) for i in range(5)]; k.sound("impact", T1, 4); k.sound("glass", T1, 2); k.sound("splash", T1 + .2, 3); k.sound("rock", T1 + .1, 2)
    bub = k.mat("bubble", "#E8FBFF", .05, 0, 0, 1, .35)
    def bubbles(t0, t1, c, n, seed=1):
        r = random.Random(seed)
        for i in range(n): t = r.uniform(t0, t1); z0 = c[2] + r.uniform(-.8, .8); o = k.ball(r.choice((.03, .05, .08)), (c[0] + r.uniform(-1.3, 1.3), max(.15, c[1] + r.uniform(-1.4, .6)), z0), bub); u = (WL - .1 - z0) / 1.9; vis([o], [(t, t + u)]); k.key(o, "location", t, tuple(o.location), "LINEAR"); k.key(o, "location", t + u, (o.location.x + r.uniform(-.3, .3), o.location.y, WL - .1), "LINEAR")
    bubbles(T1 + .5, 8.5, (-68.3, LY, -2.8), 70); k.sound("drip", 6.2, -3)
    # ================================================================ the builder outside
    J = k.builder((-70.6, LY, 1.3), 20); S_ = lambda t, loc, rot, **p: x.stand(J, t, loc, rot, **p); JR = J["root"]; show = []
    tl = A("swallows") + .35; show.append((tl, TE - .1)); S_(tl, (-69.42, 2.4, 1.60), 12, **x.HEAD); k.key(JR, "location", TE - .2, (-69.42, 2.4, 1.52), "CONSTANT"); [k.pose(J, tl + .4 + i * .3, .28, head=(6, -22 if i % 2 else 22), body=(8, 0)) for i in range(4)]
    # ---- drill, measure
    DX, DY = -57.0, .95; show.append((TE - .1, A("wait") - .0)); S_(TE - .1, (DX + .05, DY + .62, 0), 0, armR=(-62, -14), armL=(-62, 14), elbowR=-30, elbowL=-30, body=(14, 0), head=(16, 0))
    aug = k.group([k.cyl(.022, 1.5, (0, 0, .75), steel, .004, 14), k.box((.34, .24, .22), (0, 0, 1.62), orangep, .05), k.cyl(.07, .14, (0, 0, 1.78), dark, .02, 20), k.tube([(-.34, 0, 1.55), (-.2, 0, 1.56), (.2, 0, 1.56), (.34, 0, 1.55)], .02, dark), k.add("flute", [(r * math.cos(i * .5), r * math.sin(i * .5), i * .016) for i in range(56) for r in (.02, .13)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(55)], orangep)], (DX, DY, .5), "auger"); D0, D1 = TE, A("measure") - .15
    bake(aug, "location", lambda t: (DX, DY, .25 * (1 - sm(TE - .1, TE + .1, t)) - .40 * sm(D0, D1 - .2, t) + 2.5 * sm(D1, D1 + .4, t)), t0=6, t1=9); fl_ = aug.children[-1]; bake(fl_, "rotation_euler", lambda t: (0, 0, -24 * (t - 6)), t0=6, t1=9); vis([aug], [(TE - .1, D1 + .4)]); k.sound("engine", D0, -4); k.sound("dirt", D0 + .1, 1)
    spray(D0, D1, lambda t: (DX, DY, .05), 70, snowp, (.02, .05), ((-2.2, 2.2), (-.8, 1.5), (1.2, 3.4)), .02, .7, 4); pile_ = k.mound((DX, DY, -.01), .34, .12, 3, snowp); vis([pile_], [(D0 + .3, A("wait"))]); hole = k.cyl(.14, .02, (DX, DY, .125), bluegap, 0, 28); vis([hole], [(D1, A("wait") + .6)])
    JM = A("measure"); [k.pose(J, t, .25, **p) for t, p in ((JM - .1, dict(armR=(-50, -12), armL=(-20, 12), elbowR=-20, elbowL=-10, body=(26, 0), head=(20, 0))), (A("thirteen") + .1, dict(armR=(-30, 30), armL=(-30, -30), body=(0, 0), head=(4, 0), elbowR=-75, elbowL=-75)), (A("clear") - .1, dict(armR=(-95, -10), armL=(0, 9), elbowR=0, elbowL=0, head=(0, 30))), (A("half") + .25, x.HEAD))]
    ru = x.rule(1.1, (DX - .42, -.05, -.17), "z", .12, .22); vis([ru], [(JM - .3, A("white"))]); x.fall(ru, JM, 2); k.sound("wood", JM); T13 = A("thirteen"); b13 = x.sign("13 INCHES", 1.75, .46, (DX + 1.45, .25, .02), -6, .29, .42, k.mat("b13", "#F4F1E6", .6)); vis([b13], [(T13 - .25, A("half") + .9)]); x.fall(b13, T13 + .03, 3); flash(k.mats["b13"], T13 + .05, T13 + .7); k.sound("thud", T13)
    # ---- two slabs on sawhorses
    CX, CY = -51.6, 1.5; TC_ = A("clear"); TW = A("white"); HF = A("half") + .05
    for j, (b, m, t) in enumerate(((CX, clearice, TC_ - .1), (CX + 2.6, milk, TW + .3))):
        h = [beams("horse", [((b + s * .85, CY - .4, .62), (b + s * .85, CY + .4, .62), .1)] + [((b + s * .85 + q * .05, CY + u * .32, .6), (b + s * .85 + q * .2, CY + u * .42, 0), .06) for q in (-1, 1) for u in (-1, 1)], wood, .01) for s in (-1, 1)]; [(vis([o], [(t - .5, A("wait") + .9)]), x.fall(o, t - .22 + .05 * i, 3)) for i, o in enumerate(h)]
        sl = [k.box((2.0 if j == 0 else 1.0, .62, .2), (b if j == 0 else b + q * .5, CY, .77), m, .02) for q in ((0,) if j == 0 else (-1, 1))]; [(vis([o], [(t - .3, A("wait") + .9)]), x.fall(o, t, 3)) for o in sl]; k.sound("thud", t, -2)
        cb = k.group([boxes("cinder", [((0, s * .11, 0), (.44, .04, .22)) for s in (-1, 1)] + [((q * .2, 0, 0), (.04, .22, .22)) for q in (-1, 0, 1)], k.mat("cinderm", "#8F8E8A", .95, 0, 0, 0, 0, .5, 30), .006)], (b, CY, .985), "cinder"); tc = (TC_ + .45, HF)[j]; vis([cb], [(tc - .3, A("wait") + .9)]); x.fall(cb, tc, 3); k.sound("thud", tc)
        if j:
            for o, q in zip(sl, (-1, 1)): k.key(o, "rotation_euler", HF, (0, 0, 0), "QUAD", "EASE_IN"); k.key(o, "rotation_euler", HF + .28, (0, q * -.62, q * .05)); k.key(o, "location", HF, tuple(o.location), "QUAD", "EASE_IN"); k.key(o, "location", HF + .28, (o.location.x + q * .06, CY, .34))
            k.key(cb, "location", HF + .03, tuple(cb.location), "QUAD", "EASE_IN"); k.key(cb, "location", HF + .32, (b, CY, .12)); burst(HF + .05, (b, CY, .7), 46, (1, 3.5), 2.2, milk, (.02, .07), .02, .9, 9); k.sound("glass", HF, 1); k.sound("rock", HF + .05, 1); k.dust(HF + .25, (b, CY, .1), .6, mist, 8)
    # ---- waiting in the snowfall
    WT = A("wait") - .0; show.append((WT, A("blanket") + .1)); S_(WT, (-41.0, 1.5, 0), -8, armR=(-70, 22), armL=(-70, -22), elbowR=-75, elbowL=-75); [k.pose(J, WT + .5 + i * .42, .38, hips=(0, 10 if i % 2 else -10), head=(6, -16 if i % 2 else 18)) for i in range(5)]
    DI = A("dice"); k.pose(J, DI - .2, .2, head=(0, 0), armR=(-25, 42), armL=(-25, -42), elbowR=-80, elbowL=-80); [k.pose(J, DI + .1 + i * .2, .18, head=(4, 28 if i % 2 else -28)) for i in range(4)]
    cap = [k.ball(1, (0, 0, .165), snowp, (.16, .17, .05)), k.ball(1, (0, -.02, .02), snowp, (.235, .25, .022))]; [setattr(o, "parent", J["hat"]) for o in cap]; vis(cap, [(WT + .9, A("blanket") + .1)]); flake = k.mat("flake", "#FFFFFF", .8, 0, 0, 0, .5)
    def flakes(t0, t1, box, n, V0, seed):
        r = random.Random(seed); (a, b), (c, d), (z0, z1) = box; dur = t1 - t0; v, f = [], []
        for _ in range(n): p, q, z, s = r.uniform(a - V0[0] * dur, b), r.uniform(c, d), r.uniform(z0, z1 - V0[2] * dur), r.uniform(.016, .04); i = len(v); v += [(p + s, q, z), (p - s, q, z), (p, q + s, z), (p, q - s, z), (p, q, z + s), (p, q, z - s)]; f += [(i + g, i + h, i + j) for g, h, j in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
        o = k.add("flakes", v, f, flake); o.visible_shadow = False; vis([o], [(t0, t1)]); k.key(o, "location", t0, (0, 0, 0), "LINEAR"); k.key(o, "location", t1, tuple(c_ * dur for c_ in V0), "LINEAR")
    flakes(WT - .1, A("blanket"), ((-58, -26), (.1, 20), (0, 9)), 9000, (1.3, 0, -3.0), 3); flakes(0, WT, ((-145, -36), (.1, 26), (0, 9)), 2400, (.5, 0, -.9), 4); flakes(20, 46, ((-60, 84), (.1, 26), (0, 9)), 4200, (.4, 0, -.7), 5); flakes(46, END, ((0, 130), (.1, 30), (0, 9)), 4200, (.4, 0, -.7), 6)
    x.weather([(WT + .1, A("keeping"))], (.62, .68, .76)); k.sound("amb-wind", WT, 0)
    # ---- quilt, warm arrows
    BL = A("blanket"); qm, nt, b = new("quilt"); P = pos(nt); X_, Y_, Z_ = xyz(nt, P); wv = lambda s_, f_, o_: rng(nt, M(nt, "SINE", M(nt, "ADD", M(nt, "MULTIPLY", s_, f_), o_)), .25, .35); c = mix(nt, M(nt, "MULTIPLY", wv(X_, 4.5, 0), .75), (.55, .035, .03), (.05, .07, .16)); c = mix(nt, M(nt, "MULTIPLY", wv(Y_, 4.5, 1), .6), c, (.05, .07, .16)); c = mix(nt, M(nt, "MULTIPLY", rng(nt, M(nt, "SINE", M(nt, "MULTIPLY", X_, 4.5)), .96, .98), .8), c, (.85, .7, .3)); nt.links.new(c, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = .95
    qx, qy = [i * .25 for i in range(49)], [i * .25 for i in range(19)]; qo = x.grid("quilt", qx, qy, lambda a, b: .055 * math.cos(a * math.pi / 1.0) * math.cos(b * math.pi / 1.0) + .05 * N(a * .5, b * .5) + (-.34 * sm(.5, 0, a) - .34 * sm(11.5, 12, a)), qm); so = qo.modifiers.new("s", "SOLIDIFY"); so.thickness = .12; qo.location = (-52, -.16, .50); vis([qo], [(BL - .35, PL0 + .35)]); x.fall(qo, BL + .02, 5); k.sound("thud", BL, 1); k.sound("whoosh", BL - .3, -2); [k.dust(BL + .05, (-51 + i * 1.9, .1, .35), .9, mist, 6) for i in range(6)]; flash(qm, BL + .04, BL + .2)
    fl2 = k.key; fl2(qo, "location", PL0 - .1, (-52, -.16, .5), "QUAD", "EASE_IN"); fl2(qo, "location", PL0 + .35, (-50, 1.5, 9), "LINEAR")
    def arrow(m, L=.9): o = [k.cyl(.07, L * .62, (0, 0, -L * .31), m, .01, 16), k._mesh("tip", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=.19, radius2=.005, depth=.36), m, (0, 0, .15), 0, True, True)]; return x.coll("arrow" + m.name, o)
    hot, cold = arrow(hotm), arrow(coldm)
    for i in range(14): e = x.inst(hot, (0, 0, 0), 0, 1.15); a = -55 + i * 1.15; ph = R.uniform(0, 1); b = R.uniform(.25, .9); bake(e, "location", lambda t, a=a, ph=ph, b=b: (a + .1 * math.sin(5 * t + ph), b, -1.75 + 1.15 * abs(math.sin(2.6 * t + ph * 3))), t0=A("keeping") - .6, t1=PL0 + .5); vis([e], [(A("keeping") - .5 + i * .03, PL0 + .4)])
    CO = A("cold")
    for i in range(22): e = x.inst(cold, (0, 0, 0), 0, 1.2); e.rotation_euler[0] = math.pi; a = -57 + i * 1.3; ph = R.uniform(0, 1.0); b = R.uniform(-.25, .9) if i % 2 else R.uniform(1, 4); t0 = CO - .15 + ph * .5; bake(e, "location", lambda t, a=a, b=b, ph=ph: (a, max(.2, b), 2.9 - 3.4 * (((t - CO) * .9 + ph) % 1)), t0=t0, t1=A("down", 2) + .1, cuts=[CO + (n_ - ph) / .9 for n_ in range(1, 5)]); vis([e], [(t0, A("down", 2) + .1)])
    gr = x.rule(.95, (-46.6, -.05, -.72), "z", .13, .19); vis([gr], [(A("ice", 4) - .1, A("snowbanks") - .1)]); x.fall(gr, A("ice", 4) + .1, 3)
    for i in range(18): e = x.inst(cold, (0, 0, 0), 0, .7)if False else None
    # ---- blue truck with the plow
    pw = k.group([x.side("blade", [(.34, .06), (.5, .08), (.42, .35), (.44, .68), (.58, .98), (.48, 1.0), (.33, .7), (.3, .35)], -1.5, 1.5, yel, .01), boxes("plowf", [((.1, s * .45, .42), (.7, .1, .1)) for s in (-1, 1)] + [((.0, 0, .58), (.14, 1.3, .14))] + [((.3, q * .55, .5), (.1, .07, .8)) for q in range(-2, 3)], dark, .01), boxes("edge", [((.44, 0, .05), (.07, 3.04, .1))], steel, .01)] + [k.cyl(.02, .7, (.45, s * 1.45, 1.3), orangep, .005, 10) for s in (-1, 1)], (2.75, 0, 0), "plow"); pw.rotation_euler[2] = RAD(14); pw.parent = TBl; vis([pw], [(0, 33)])
    def st2(t):
        a = X2(t)
        if t < 30: return (a, LY, .0), (0, 0, 0)
        u = t - T2; f_, r_ = Dn(a + 1.72, LY, min(t, T2)), Dn(a - 1.72, LY, min(t, T2)); z, p = (f_ + r_) / 2, math.atan2(f_ - r_, 3.44)
        if u > 0: e = sm(0, 1.7, u); z = z * (1 - e) - 1.35 * e + .14 * math.sin(5 * u) * math.exp(-u) * sm(0, .5, u); p = -p * (1 - e) * -1; return (a, LY, z), (-.14 * e, -p * (1 - e) + RAD(63) * sm(0, 1.3, u), .1 * e)
        return (a, LY, z), (0, -p, 0)
    bake(TBl, "location", lambda t: st2(t)[0], cuts=[30], t0=20, t1=62); bake(TBl, "rotation_euler", lambda t: st2(t)[1], cuts=[30], t0=20, t1=62); [bake(w, "rotation_euler", lambda t: (0, X2(min(t, T2 + .2)) / .42, 0), cuts=[30], t0=20, t1=47) for w in WB]; vis([TBl], [(PL0 - .1, 1e9)]); k.sound("engine", PL0, 1); k.sound("dirt", PL0 + .2, 2); k.sound("dirt", PL0 + .9, 1)
    spray(PL0 + .05, PL1, lambda t: (X2(t) + 3.4, LY + 1.4, .5), 260, snowp, (.05, .17), ((3, 9), (.5, 6), (2, 6.5)), .3, 1.0, 6); [k.dust(t, (X2(t) + 3.3, LY + .8, .5), 1.2, mist, 6) for t in [PL0 + .1 + i * .13 for i in range(13)]]
    PX = (-29.0, 1.4); rr = random.Random(77); hv = bmesh.new(); bmesh.ops.create_icosphere(hv, subdivisions=6, radius=1)
    for v in hv.verts: q = v.co.copy(); s = 1 + .16 * noise.noise(q * 2.2) + .10 * noise.noise(q * 6) + .035 * noise.noise(q * 17); v.co = V((q.x * 4.4 * s, q.y * 3.4 * s, max(-.02, q.z) * 2.6 * s * (1 - .25 * abs(q.x))))
    bmesh.ops.bisect_plane(hv, geom=hv.verts[:] + hv.edges[:] + hv.faces[:], plane_co=(0, -PX[1] + .0, 0), plane_no=(0, -1, 0), clear_outer=True); be = [e for e in hv.edges if e.is_boundary]; bmesh.ops.contextual_create(hv, geom=be); me = bpy.data.meshes.new("pile"); hv.to_mesh(me); hv.free(); me.materials.append(snowp); me.shade_smooth(); me.set_sharp_from_angle(angle=.9); pile = bpy.data.objects.new("pile", me); k.s.collection.objects.link(pile); pile.location = (*PX, 0); SB = A("snowbanks")
    for t, v in ((PL0 + .5, (.3, .3, .05)), (PL1 + .1, (.62, .8, .5)), (SB - .3, (.62, .8, .5)), (SB + .25, (1, 1, 1.0))): k.key(pile, "scale", t, v, "SINE")
    bake(pile, "location", lambda t: (*PX, Dn(*PX, t) * .8), t0=22, t1=34.5); vis([pile], [(PL0 + .5, 1e9)]); k.sound("dirt", SB, 2); [k.dust(SB + .1, (-33 + i * 1.6, .2, .6), 1.0, mist, 6) for i in range(6)]
    lumps = x.stones("lumps", .2, [snowp], 5, True, 8)
    for i in range(60): q = R.uniform(0, math.tau); r = R.uniform(.95, 1.35); a, b = PX[0] + 4.3 * r * math.cos(q), PX[1] + 3.3 * r * math.sin(q); (b > .2 and not (-26.5 < a < -15 or a < -32 and b < 4.5)) and vis([x.inst(x.coll("lump", [lumps.objects[i % 5].copy()]), (a, b, .03), R.uniform(0, 360), R.uniform(.5, 1.6))], [(SB + .1, 1e9)])
    CK = A("cracks"); k.sound("rock", CK, 4); k.sound("glass", CK, 1); k.sound("impact", CK, 0)
    cks = []
    for (a0, a1, y_, sd, w) in ((-25.0, -16.5, 1.6, 11, .11), (-33.0, -41.5, 1.7, 12, .11), (-25.2, -18, 3.4, 13, .08), (-33, -39, 3.6, 14, .08), (-24.8, -19, .7, 15, .07), (-33.2, -38.4, .7, 16, .07)):
        for i, (a, o) in enumerate(crackline(a0, a1, y_, sd, w)): vis([o], [(CK - .05 + abs(a - a0) * .045, A("patch") + 1.0)]); cks.append(o)
    fcv, fcf = [], []; rf = random.Random(4)
    for a in (-34.6, -32.2, -30.4, -28.9, -27.3, -25.4, -23.9):
        zt = Dn(a, 0.0, CK + .2); i = len(fcv); px = a
        for j in range(6): w_ = .075 * (1 - j / 6.5) if a > -31 or j % 2 else .05; z = zt + .01 - .5 * j / 5; fcv += [(px - w_, -.012, z), (px + w_, -.012, z)]; px += rf.uniform(-.14, .14)
        fcf += [(i + 2 * j, i + 2 * j + 2, i + 2 * j + 3, i + 2 * j + 1) for j in range(5)]
    fc = k.add("facecrack", fcv, fcf, bluegap); vis([fc], [(CK, A("patch") + .5)]); [k.dust(CK + .05, (-33.5 + i * 2.2, .3, .05), .7, mist, 6) for i in range(5)]; burst(CK, (-24.6, 1.6, 0), 40, (1.5, 4), 2, drop, (.02, .06), .0, .9, 21); burst(CK, (-33.4, 1.6, 0), 40, (1.5, 4), 2, drop, (.02, .06), .0, .9, 22)
    # ---- pump and hose
    FD = A("flood"); FZ = A("freeze"); PU = (-21.0, 4.0); pump = k.group([k.box((.9, .5, .45), (0, 0, .42), red, .05), k.cyl(.2, .5, (.55, 0, .42), steel, .02, 24), beams("pframe", [((-.55, s * .3, .08), (.75, s * .3, .08), .06) for s in (-1, 1)] + [((q, s * .3, .08), (q, s * .3, .8), .05) for q in (-.55, .75) for s in (-1, 1)] + [((-.55, s * .3, .8), (.75, s * .3, .8), .05) for s in (-1, 1)], dark, .01), k.cyl(.05, .35, (-.2, .1, .82), chrome, .01, 14)], (*PU, 0), "pump"); vis([pump], [(FD - .3, 36)]); x.fall(pump, FD - .05, 3); k.sound("metal", FD - .05); k.sound("engine", FD, -5)
    hosm = k.mat("hose", "#2C6B3C", .5); ho = [k.tube([(PU[0] + .6, PU[1], .42), (PU[0] + 1.3, PU[1] - .1, .3), (PU[0] + 1.5, PU[1] - .4, -.3), (PU[0] + 1.5, PU[1] - .5, -2.2)], .06, hosm), k.tube([(PU[0] - .5, PU[1], .4), (PU[0] - 1.1, PU[1] - .5, .1), (-22.9, 3.1, .08), (-22.6, 2.3, .1), (-22.95, 1.95, .7), (-23.3, 1.75, .98), (-23.7, 1.62, 1.0)], .05, hosm)]; vis(ho, [(FD - .05, A("patch") - .1)]); nozz = k.cyl(.05, .34, (-23.85, 1.6, .97), chrome, .01, 16); nozz.rotation_euler[1] = RAD(97); vis([nozz], [(FD - .05, A("patch") - .1)])
    show.append((FD - .3, A("patch") + .95)); S_(FD - .3, (-23.05, 2.05, 0), -68, armR=(-72, 8), armL=(-66, -6), elbowR=-22, elbowL=-34, body=(8, 0)); jet = x.runwater(k, "x") if False else k.mat("jet", "#CDEFF6", .05, 0, 0, 1, .12, .6, 14, .85); W0, W1 = FD + .2, FZ - .05
    jt = k.tube([(-23.95, 1.58, .95), (-24.6, 1.55, .98), (-25.3, 1.5, .62), (-25.7, 1.46, .05)], .05, jet); vis([jt], [(W0, W1)]); spray(W0, W1, lambda t: (-25.7, 1.46, .05), 90, drop, (.02, .05), ((-1.8, 1.4), (-1.1, 1.3), (.8, 2.4)), .01, .6, 8); k.sound("splash", W0, -2)
    sheetm, nt, b = new("floodsheet"); P = pos(nt); FR = nt.nodes.new("ShaderNodeValue").outputs[0]; c = mix(nt, FR, (.05, .24, .30), mix(nt, rng(nt, nz(nt, P, 2.2, 8), .4, .6), (.62, .84, .90), (.92, .97, 1))); nt.links.new(c, b.inputs["Base Color"]); nt.links.new(M(nt, "ADD", .03, M(nt, "MULTIPLY", FR, .25)), b.inputs["Roughness"]); k.key(FR, "default_value", 0, 0.0); k.key(FR, "default_value", FZ - .15, 0.0, "SINE"); k.key(FR, "default_value", FZ + .55, 1.0); flash(sheetm, A("patch"), A("patch") + .35)
    for c_, w_, t0 in (((-20.9, 1.7), (5.0, 2.3), W0), ((-37.0, 1.9), (5.2, 2.4), W0 + .25)):
        n = 64; v = [(0, 0, .03)] + [(math.cos(i / n * math.tau) * w_[0] * (1 + .22 * N(math.cos(i / n * math.tau) * 2, math.sin(i / n * math.tau) * 2, c_[0])), max(-c_[1] + .01, math.sin(i / n * math.tau) * w_[1] * (1 + .25 * N(math.cos(i / n * math.tau) * 2, math.sin(i / n * math.tau) * 2, c_[0] + 3))), .016) for i in range(n)]; o = k.add("flood", v, [(0, i + 1, (i + 1) % n + 1) for i in range(n)], sheetm); o.location = (*c_, .004); vis([o], [(t0, 36)]); k.key(o, "scale", t0, (.05, .05, 1), "SINE"); k.key(o, "scale", t0 + 1.5, (1, 1, 1))
    frostm = k.mat("frostspike", "#EFF9FF", .2, 0, 0, .5, .25); 
    for i in range(70): a, b = (R.uniform(-25, -16.6), R.uniform(.2, 3.4)); e = k._mesh("spike", lambda bm: bmesh.ops.create_cone(bm, cap_ends=False, segments=4, radius1=.03, radius2=.0, depth=.22), frostm, (a, b, .09)); e.rotation_euler = (R.uniform(-.7, .7), R.uniform(-.7, .7), 0); t = FZ + R.uniform(0, .5); k.key(e, "scale", t, (.01,) * 3); k.key(e, "scale", t + .2, (1, 1, R.uniform(.6, 1.6))); vis([e], [(t, 35.5)])
    k.sound("glass", FZ + .1, -5); PA = A("patch"); bm_ = k.mat("bandaid", "#E3A877", .7, 0, 0, 0, 0, .15, 60); bp_ = k.mat("bandpad", "#F3D3B2", .9, 0, 0, 0, 0, .4, 50); ba = k.group([k.box((6.4, 1.9, .07), (0, 0, .05), bm_, .03), k.box((1.9, 1.5, .1), (0, 0, .08), bp_, .04)] + [k.cyl(.95, .062, (s * 3.2, 0, .047), bm_, .008, 48) for s in (-1, 1)] + [boxes("dots", [((s * (1.5 + i * .42), -.6 + j * .4, .088), (.09, .09, .012)) for i in range(5) for j in range(4) for s in (-1, 1)], k.mat("bdot", "#A8714A", .9))], (-20.8, 1.85, .03), "bandaid"); ba.rotation_euler[2] = RAD(9); vis([ba], [(PA - .3, 40)]); x.fall(ba, PA, 5); k.sound("thud", PA, 3); k.sound("impact", PA, -3); [k.dust(PA + .02, (-24 + i * 1.5, 1.2, .1), .8, mist, 6) for i in range(5)]
    k.pose(J, PA - .1, .2, armR=(-165, -20), armL=(-165, 20), elbowR=0, elbowL=0, body=(0, 0))
    # dusk while it freezes
    def dim(t0, t1, v):
        for t, q in ((t0, 1), (t0 + .35, v), (t1 - .3, v), (t1, 1)): k.key(k.sun.data, "energy", t, 4.0 * (q ** 1.6), "SINE"); k.key(x.skyst, "default_value", t, .8 * q, "SINE"); k.key(x.skytint, "default_value", t, (1 - .55 * (1 - q) / .7, 1 - .35 * (1 - q) / .7, 1, 1), "SINE")
    dim(A("let") - .25, A("free") + .15, .34)
    # ================================================================ second run: truck 2 on its own wave
    k.sound("engine", FL - .4, 4); k.sound("squeal", FL - .2, -2); spray(FL - .3, FL + 1.3, lambda t: (X2(t) - 1.9, LY, .1), 110, seed=12); spray(FL + 1.3, T2, lambda t: (X2(t) - 1.9, LY, .1), 90, seed=13); [k.dust(t, (X2(t) - 2.3, LY, .3), .9, mist, 6) for t in [FL - .3 + i * .28 for i in range(28)]]
    BE, WV, TWI = A("bends"), A("wave"), A("twice"); k.sound("whoosh", WV - .1, 2); wflash = glassy("waveglow", (1.0, .62, .02), .0); 
    # the wave itself: a yellow ribbon just under the ice while the word is spoken, white before and after
    SUR = A("surfing"); brd = k.group([k.ball(1, (0, 0, 0), k.mat("surf", "#F4EBD2", .2, 0, 0, 1), (1.25, .29, .05)), k.box((2.1, .05, .1), (0, 0, .0), red, .02), k.add("sfin", [(-1.0, 0, -.03), (-.7, 0, -.03), (-1.0, 0, -.25)], [(0, 1, 2)], red)], (-.05, 0, 2.03), "board"); brd.parent = TBl; vis([brd], [(SUR - .35, T2 + .3)]); k.key(brd, "location", SUR - .35, (-.05, 0, 5), "QUAD", "EASE_IN"); k.key(brd, "location", SUR - .02, (-.05, 0, 2.03)); k.sound("thud", SUR)
    J2 = k.builder((-.1, 0, 2.08), 0, 1.0); J2["root"].parent = TBl; k.pose(J2, None, armR=(0, 80), armL=(0, -80), legR=(0, -20), legL=(0, 20), kneeR=18, kneeL=18, head=(0, 40)); g_ = [J2["root"], *J2["root"].children_recursive]; vis(g_, [(SUR - .35, T2 + .45)]); k.key(J2["root"], "location", SUR - .35, (-.1, 0, 5.1), "QUAD", "EASE_IN"); k.key(J2["root"], "location", SUR, (-.1, 0, 2.06)); [k.pose(J2, SUR + .1 + i * .36, .34, body=(0, 0), hips=(8 if i % 2 else -8, 0), armR=(0, 104 if i % 2 else 62), armL=(0, -62 if i % 2 else -104)) for i in range(9)]
    def d2(t): a = X2(t); return Dn(a, 0.0, min(t, T2))
    bo = x.sign("2X", .95, .62, (0, 0, 0), 0, .42, 0, k.mat("b2x", "#F4F1E6", .6)); r2 = x.rule(1.5, (0, 0, 0), "z", .13, .25); vis([bo, r2], [(TWI - .3, T2 + .1)]); bake(r2, "location", lambda t: (X2(t) - 3.3, -.07, -1.45 + 3 * (1 - sm(TWI - .3, TWI, t))), t0=TWI - .4, t1=T2 + .2); bake(bo, "location", lambda t: (X2(t) - 4.2, -.07, -1.5 + 4 * (1 - sm(TWI - .2, TWI + .1, t))), t0=TWI - .4, t1=T2 + .2); flash(k.mats["b2x"], TWI + .1, TWI + .55); k.sound("wood", TWI)
    for i in range(3): [vis([o], [(T2 - .9 + .25 * i + .05 * abs(a - 66) / 3, 60)]) for a, o in crackline(61 + i, 80 + i, (1.4, 3.8, 2.6)[i], 60 + i, .08) if not 66 < a < 78]
    k.sound("rock", T2 - .7, 1); k.sound("impact", T2, 4); k.sound("splash", T2 + .15, 4); k.sound("glass", T2, 1); burst(T2, (72.4, LY, 0), 150, (4, 10), 3.6, seed=31); burst(T2 + .4, (72.2, LY, 0), 70, (3, 7), 2.4, seed=32); [k.dust(T2 + i * .1, (72 + R.uniform(-1.8, 1.8), LY - .6, .2), 1.4, mist, 7) for i in range(6)]; bubbles(T2 + .5, 50, (73.2, LY, -2.8), 50, 7)
    # ================================================================ trick: slower than the wave
    HIT = T3_; up3 = lambda u: max(0, 6.6 * u - 4.9 * u * u)
    AG0, AG1 = A("crawl") - .9, A("park") - .35; pa = lambda t: (V((97.0, 17.5, 0)).lerp(V((118.5, 11.0, 0)), max(0, min(1, (t - AG0) / (AG1 - AG0)))))
    MV = A("move"); TRD = A("lane") - .1
    def st3(t):
        if t < HIT: a = X3(t); f_, r_ = Dn(a + 1.72, LY, t), Dn(a - 1.72, LY, t); return (a, LY, (f_ + r_) / 2), (0, -math.atan2(f_ - r_, 3.44), 0)
        if t < AG0: u = t - HIT; a = X3(HIT) + 3.3 * min(u, 1.35); h = up3(u) if u < 1.35 else 0; return (a, LY + 1.6 * min(u, 1.35), h + (.35 if u >= 1.35 else 0)), (RAD(46) * min(1, u / 1.35), -RAD(34) * math.sin(min(u, 1.35) / 1.35 * math.pi) * 1.0, RAD(40) * min(1, u / 1.35))
        if t < AG1: p = pa(t); return (p.x, p.y, max(.14, land(p.x, p.y) + .02)), (0, -.03 * sm(112, 118, p.x), math.atan2(-6.5, 21.5))
        if t < MV + .75:
            f_, r_ = Dn(PK[0] - 1.72, PK[1], t), Dn(PK[0] + 1.72, PK[1], t); return (*PK, (f_ + r_) / 2), (.0, -math.atan2(f_ - r_, 3.44), math.pi)
        a = PK[0] - 6.0 * sm(MV + .7, A("windows") - .15, t); return (a, PK[1], 0), (0, 0, math.pi)
    cu = [AG0, AG1]; bake(TC, "location", lambda t: st3(t)[0], cuts=cu, t0=44.5, t1=70.5); bake(TC, "rotation_euler", lambda t: st3(t)[1], cuts=cu, t0=44.5, t1=70.5); [bake(w, "rotation_euler", lambda t: (0, (X3(min(t, HIT)) + 14 * max(0, t - HIT) if t < AG0 else pa(t).x if t < AG1 else -st3(t)[0][0]) / .42, 0), cuts=cu, t0=44.5, t1=70.5) for w in WC]; vis([TC], [(TR0, TRD + .9)]); k.sound("engine", TR0 + .3, -3)
    sg15 = []; FF = A("fifteen")
    def limit(txt, loc, t0, t1, rot=-8, s=1.0, m="sl"): m_ = k.mat("limit" + m, "#F7F6F0", .5); g = k.group([k.box((.1, .1, 2.6), (0, .06, 1.3), steel, .01), k.box((1.25, .05, 1.6), (0, 0, 2.5), m_, .05), k.text("SPEED", .24, (0, -.035, 3.1), ink), k.text("LIMIT", .24, (0, -.035, 2.84), ink), k.text(txt, .78, (0, -.035, 2.28), ink)] + [boxes("sb", [((0, -.028, 3.25), (1.1, .01, .025)), ((0, -.028, 1.75), (1.1, .01, .025)), ((-.55, -.028, 2.5), (.025, .01, 1.5)), ((.55, -.028, 2.5), (.025, .01, 1.5))], ink)], loc, "limit"); g.rotation_euler[2] = RAD(rot); g.scale = (s,) * 3; vis([g], [(t0 - .3, t1)]); x.fall(g, t0, 5); flash(m_, t0 + .02, t0 + .5); k.sound("metal", t0); [k.dust(t0, (loc[0], loc[1], .1), .7, mist, 7)]; return g
    limit("15", (X3(FF) + 3.8, 4.7, 0), FF + .05, 1e9, 4, 1.15, "a"); spray(TR0, TR1, lambda t: (X3(t) - 1.9, LY, .08), 40, seed=15)
    # ================================================================ shore: the wave comes back
    BO = A("blowout"); k.sound("whoosh", B0, 1); k.sound("splash", B1, 2); k.sound("rock", B1, 1); spray(TR1, T3_, lambda t: (X3(t) - 1.9, LY, .1), 60, seed=16); burst(B1 - .05, (115.5, 1.6, 0), 60, (2, 5), 2.2, snowp, (.04, .12), .15, 1.0, 41); [k.dust(B1, (115.5 + i, .8 + i, .2), 1.0, mist, 6) for i in range(3)]
    k.sound("impact", HIT, 5); k.sound("thunder", HIT, 0); k.sound("splash", HIT + .1, 4); k.sound("glass", HIT, 2); burst(HIT, (104.0, LY, -.1), 230, (7, 15), 4.2, size=(.04, .14), life=2.3, seed=42); burst(HIT + .35, (104.0, LY, -.1), 120, (5, 11), 3.4, life=1.9, seed=43); [k.dust(HIT + i * .09, (104 + R.uniform(-2, 2), LY - .6, .5 + i * .35), 1.7, mist, 8) for i in range(9)]; k.sound("metal", HIT + 1.35, 3); k.sound("thud", HIT + 1.35, 3)
    gz_ = [k.cyl(.9 * (1 - i * .09), 1.0, (104.0, LY, -.3 + i * .62), k.mat("geyser", "#E4F6FA", .2, 0, 0, .4, .12, .9, 7, .62), .2, 26) for i in range(8)]
    for i, o in enumerate(gz_): k.key(o, "location", HIT, (104.0, LY, -.6)); k.key(o, "location", HIT + .32 + .03 * i, (104.0 + .1 * (i % 3), LY, .2 + i * .62), "SINE"); k.key(o, "location", HIT + .9, (104.0, LY, -.7), "SINE"); vis([o], [(HIT, HIT + .9)])
    bb = x.sign("BLOWOUT", 3.9, 1.0, (105.6, 1.0, .02), -4, .78, 1.0, k.mat("bblow", "#F4F1E6", .6)); bb.location = (103.4, 6.9, .02); vis([bb], [(BO - .28, AG0 + .4)]); x.fall(bb, BO + .02, 5); flash(k.mats["bblow"], BO + .05, BO + .6); k.sound("thud", BO, 2)
    limit("5", (109.2, 17.2, .1), A("five") + .03, 1e9, 2, 1.9, "b"); k.sound("engine", AG0 + .2, -8)
    # track of the diagonal lane, yellow arrow for the angle
    strip_ = lambda name, pts, w, z, m: k.add(name, [(p[0] - n_[0] * s * w, p[1] - n_[1] * s * w, z(p[0] - n_[0] * s * w, p[1] - n_[1] * s * w)) for p, n_ in pts for s in (-1, 1)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(pts) - 1)], m, True)
    def curve(P, n):
        out = []
        for i in range(n + 1):
            u = i / n * (len(P) - 1); j = min(int(u), len(P) - 2); f = u - j; p0, p1, p2, p3 = V(P[max(0, j - 1)]), V(P[j]), V(P[j + 1]), V(P[min(len(P) - 1, j + 2)]); q = .5 * ((2 * p1) + (p2 - p0) * f + (2 * p0 - 5 * p1 + 4 * p2 - p3) * f * f + (3 * p1 - p0 - 3 * p2 + p3) * f ** 3); d = .5 * ((p2 - p0) + 2 * (2 * p0 - 5 * p1 + 4 * p2 - p3) * f + 3 * (3 * p1 - p0 - 3 * p2 + p3) * f * f); d.normalize(); out.append(((q.x, q.y), (-d.y, d.x)))
        return out
    roadice = k.mat("roadice", "#9DBDCB", .22, 0, 0, .4, 0, .25, 2); road = curve([(150, 3), (131, 8.5), (118, 11.2), (100, 16.6), (78, 32), (62, 62), (52, 110), (36, 170), (14, 222), (-8, 262), (-14, 290)], 260); zl = lambda q: (lambda a, b: max(land(a, b), 0) + q); RD = strip_("iceroad", road, 4.6, zl(.10), roadice)
    for s in (-1, 1):
        pr = ((3.9, -.08), (4.5, .34), (5.0, .62), (5.6, .40), (6.5, -.12)); v = []
        for i, (p, n_) in enumerate(road):
            g = sm(0, 6, i)
            for o_, h_ in pr: a, b = p[0] + n_[0] * s * o_, p[1] + n_[1] * s * o_; v.append((a, b, max(land(a, b), 0) + .1 + (h_ * (.9 + .6 * N(a * .5, b * .5, 5)) if h_ > 0 else h_)))
        k.add("rbank", v, [(i * 5 + j, i * 5 + j + 1, i * 5 + j + 6, i * 5 + j + 5) for i in range(len(road) - 1) for j in range(4)], snow, True)
    AN = A("angle"); ay = k.mat("anglearrow", "#F9B005", .5, 0, 0, 0, .5); d_ = (V((118.5, 11.0, 0)) - V((97.0, 17.5, 0))).normalized(); n_ = V((-d_.y, d_.x, 0)); c0 = V((106, 8.4, .5)); arr = k.add("aarrow", [tuple(c0 + d_ * a + n_ * b) for a, b in ((0, .35), (6, .35), (6, 1.0), (8.2, 0), (6, -1.0), (6, -.35), (0, -.35))], [tuple(range(7))], ay); sa = arr.modifiers.new("s", "SOLIDIFY"); sa.thickness = .2; vis([arr], [(AN - .05, AG1 + .2)]); k.sound("pop", AN)
    # ================================================================ lunch on the ice
    PR = A("park"); show.append((AG1, MV + .55)); S_(AG1, (84.9, 1.5, -.33), 20, legL=-86, legR=-86, kneeL=82, kneeR=82, armR=(-58, -6), elbowR=-20, armL=(-70, 18), elbowL=-80); bu = k.model("wooden_bucket_01", (84.9, 1.52, 0), 0, 1.25); vis([bu], [(AG1, MV + .6)]); [k.key(JR, "location", AG1 + i * .1, (84.9, 1.5, -.36 + Dn(84.9, 1.5, AG1 + i * .1)), "LINEAR") for i in range(int((MV + .5 - AG1) * 10) + 1)]; bake(bu, "location", lambda t: (84.9, 1.52, Dn(84.9, 1.5, t)), t0=AG1, t1=MV + .6)
    rod = k.group([k.tube([(0, 0, 0), (0, -.35, .25), (0, -.7, .38)], .012, wood), k.tube([(0, -.7, .38), (0, -.72, .1), (0, -.74, -1.6)], .004, dark)], (84.75, 1.05, .62), "rod"); sand = k.group([k.box((.16, .1, .03), (0, 0, 0), k.mat("bread", "#D9A55C", .9), .01), k.box((.17, .11, .015), (0, 0, .022), k.mat("lettuce", "#62A03A", .7), .004), k.box((.16, .1, .03), (0, 0, .045), k.mats["bread"], .01)], (85.1, 1.2, .98), "sandwich"); fhole = k.cyl(.17, .02, (84.75, .32, .0), bluegap, 0, 28)
    for o in (rod, sand, fhole): z0 = o.location.z; lo_ = tuple(o.location); bake(o, "location", lambda t, lo_=lo_, z0=z0: (lo_[0], lo_[1], z0 + Dn(84.9, 1.3, t)), t0=AG1, t1=MV + .6); vis([o], [(AG1, MV + .6)])
    k.pose(J, A("sags") + .1, .25, head=(24, 0), armL=(-120, 30), elbowL=-60, armR=(-120, -30), elbowR=-60); k.sound("rock", A("slowly"), 0); k.sound("drip", A("sags"), 1); k.sound("splash", A("sags") + .2, -5)
    HO = A("two"); bh = x.sign("2 HOURS", 2.3, .7, (90.3, 1.0, .0), 4, .5, .8, k.mat("bhours", "#F4F1E6", .6)); vis([bh], [(HO - .28, TRD + 1)]); x.fall(bh, HO + .03, 4); flash(k.mats["bhours"], HO + .08, A("hours") + .35); k.sound("thud", HO)
    WD = A("windows"); wd = wiC[1]; k.key(wd, "location", WD + .1, (0, 0, 0), "SINE"); k.key(wd, "location", WD + .65, (0, .09, -.64)); k.sound("squeal", WD + .1, -12)
    OU = A("way"); show.append((OU - .15, TRD + .9)); JW = (PK[0] - 6.0 + .0, PK[1]); S_(OU - .15, (JW[0] - .05, 2.55, .62), 0, body=(18, 0), armR=(-60, -30), armL=(-60, 30), elbowR=-40, elbowL=-40); k.key(JR, "location", OU + .02, (JW[0] - .05, 2.55, .62), "SINE"); k.key(JR, "location", OU + .42, (JW[0] - .05, 1.9, 1.02), "QUAD", "EASE_IN"); k.key(JR, "location", OU + .72, (JW[0] - .05, 1.35, 0), "SINE"); k.pose(J, OU + .05, .3, body=(50, 0), armR=(-150, -14), armL=(-150, 14), legL=40, legR=40); k.pose(J, OU + .45, .25, **{**x.REST, **x.CHEER}); k.sound("thud", OU + .72, -2); vis([DR[2]], [(0, OU - .15)])
    vis([JR, *JR.children_recursive], show)
    # ================================================================ Christmas trees, the road
    CT = A("christmas"); bulbs = [k.mat(f"bulb{i}", c, .15, .3, 0, 1, .35) for i, c in enumerate(("#D2201A", "#F2B51C", "#2467C8", "#E8E8EE"))]; xt = []
    for s_ in range(3):
        r = random.Random(s_); o = [q.copy() for q in x.pine(41 + s_, 9, 2.9, "#1E6A33").objects]
        for q in o: q.scale = (.34,) * 3
        for i in range(16): z = r.uniform(.5, 2.4); q = r.uniform(0, math.tau); rr_ = 1.0 * (1 - z / 3.2); o.append(k.ball(.085, (rr_ * math.cos(q), rr_ * math.sin(q), z), bulbs[i % 4]))
        if s_ == 0: o.append(k.tube([((.95 - u * .33) * math.cos(u * 7), (.95 - u * .33) * math.sin(u * 7), .5 + u * .85) for u in [i / 24 * 2.4 for i in range(25)]], .022, k.mat("tinsel", "#E8D9A0", .2, .8)))
        xt.append(x.coll(f"xmas{s_}", o))
    acc = 0; last = None; idx = 0
    for p, n_ in road[22:]:
        if last is not None: acc += math.hypot(p[0] - last[0], p[1] - last[1])
        last = p
        if acc < 5.2 + .05 * idx: continue
        acc = 0; t = CT - .7 + 3.2 * (1 - math.exp(-idx / 16))
        for s in (-1, 1): a, b = p[0] + n_[0] * s * 5.2, p[1] + n_[1] * s * 5.2; e = x.inst(xt[(idx + s) % 3], (a, b, land(a, b) + .3), R.uniform(0, 360), R.uniform(1.15, 1.45) * (1 + .014 * idx)); e.rotation_euler[0] = R.uniform(-.06, .06); vis([e], [(t + .04 * s - .3, 1e9)]); x.fall(e, t + .04 * s, 7); (idx < 9) and k.dust(t, (a, b, land(a, b) + .3), .8, mist, 6)
        if idx < 9: k.sound("thud", t, -3 - idx)
        idx += 1
    # traffic on the finished road
    SL = [0]; 
    for (p, _), (q, _) in zip(road, road[1:]): SL.append(SL[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    def along(s, side):
        s = max(0, min(SL[-1] - .01, s)); i = next(j for j in range(len(SL) - 1) if SL[j + 1] > s); u = (s - SL[i]) / (SL[i + 1] - SL[i]); (p, n_), (q, m_) = road[i], road[i + 1]; a, b = p[0] + (q[0] - p[0]) * u + n_[0] * side, p[1] + (q[1] - p[1]) * u + n_[1] * side; return a, b, max(land(a, b), 0) + .13, math.atan2(q[1] - p[1], q[0] - p[0])
    RT = A("trees") + .2; cars = []
    for i, (c, s0, v, sd) in enumerate((("#C4211A", 30, 7, 2.0), ("#F2F1EC", 62, 6.5, 2.0), ("#2C7A4B", 100, 7, 2.0), ("#1E5FA8", 150, 7, 2.0), ("#E9A915", 215, 7, 2.0), ("#8C3FA0", 96, -7, -2.0), ("#3A3F46", 140, -7, -2.0), ("#D9782B", 185, -7, -2.0), ("#F2F1EC", 260, -7, -2.0))):
        T, W_, _, _ = pickup(f"c{i}", c, False); x.inst(drv, (-.3, .42, .36), 0, 1, T); T.scale = (1.15,) * 3; f_ = lambda t, s0=s0, v=v, sd=sd: along(s0 + v * (t - RT), sd); bake(T, "location", lambda t, f_=f_: f_(t)[:3], t0=RT, t1=END + .2); bake(T, "rotation_euler", lambda t, f_=f_, v=v: (0, 0, f_(t)[3] + (math.pi if v < 0 else 0)), t0=RT, t1=END + .2); vis([T], [(RT, 1e9)]); [bake(w, "rotation_euler", lambda t: (0, 16 * (t - RT), 0), t0=RT, t1=END + .2) for w in W_]
    k.sound("engine", RT + .4, -6); k.sound("horn", A("congrats") + .1, -8); RO = A("road"); flash(roadice, A("ice", 9) if False else RO - .15, RO + .35)
    gs = k.mat("greensign", "#0E6B3C", .4, 0, 0, .3); MS = A("madeline"); ms = k.group([k.box((.16, .16, 4.2), (s * 2.3, .1, 2.1), steel, .01) for s in (-1, 1)] + [k.box((6.6, .08, 2.3), (0, 0, 4.3), gs, .06), k.box((6.4, .02, 2.1), (0, -.045, 4.3), whitep, .05), k.box((6.25, .02, 1.95), (0, -.055, 4.3), gs, .05), k.text("MADELINE ISLAND", .66, (0, -.075, 4.75), whitep), k.text("2 MILES", .84, (0, -.075, 3.95), whitep)], (88.5, 13.2, .1), "milesign"); ms.rotation_euler[2] = RAD(4); vis([ms], [(A("two", 2) - .5, 1e9)]); x.fall(ms, A("two", 2) - .1, 7); k.sound("metal", A("two", 2) - .1, 1)
    flag = []
    JF = k.builder((92.6, 12.2, .12), 8); x.wave(JF, A("winter"), 16, .32); vis([JF["root"], *JF["root"].children_recursive], [(A("congrats") - .8, 1e9)]); k.pose(JF, A("congrats") - .1, .25, **x.CHEER)
    # life in the distance: snowmobiles, people fishing, flags, birds, smoke
    sled = x.coll("sled", [x.side("sb", [(-1.1, .25), (-1.15, .6), (-.3, .75), (.3, .72), (.75, .95), (1.2, .55), (1.25, .3)], -.28, .28, red, .05), k.add("sws", [(.62, -.25, .9), (.62, .25, .9), (.35, .2, 1.3), (.35, -.2, 1.3)], [(0, 1, 2, 3)], glass), boxes("ski", [((1.0, s * .42, .06), (1.1, .12, .05)) for s in (-1, 1)] + [((-.5, 0, .16), (1.4, .38, .26))], dark, .02), k.ball(1, (-.15, 0, 1.15), tealp, (.2, .24, .36)), k.ball(.17, (-.1, 0, 1.65), orangep), beams("sarm", [((-.1, s * .2, 1.3), (.4, s * .26, 1.02), .09) for s in (-1, 1)], tealp, .02)])
    for t0, t1, a0, b, v in ((0, 7, -138, 12.5, 21.5), (6.4, 15, -70, 12, 9), (14.9, 29, -78, 13, 7), (28, 36, -50, 12.5, 9), (35, 46, -10, 13, 9.3), (45, 53, 70, 12.5, -9), (51, 62, 60, 21, 6), (60, 69, 58, 12.2, -8), (68, 80, 100, 40, -7)):
        e = x.inst(sled, (0, 0, 0), 0 if v > 0 else 180, 1.05); bake(e, "location", lambda t, a0=a0, v=v, t0=t0, b=b: (a0 + v * (t - t0), b + 1.2 * math.sin(.8 * t), .2 + .05 * math.sin(7 * t)), t0=t0, t1=t1); vis([e], [(t0, t1)]); [k.dust(t, (a0 + v * (t - t0) - math.copysign(1.4, v), b, .35), .7, mist, 4) for t in [t0 + .4 + i * .7 for i in range(int((t1 - t0) / .7) - 1)]]
    JP = k.builder((0, 0, 0), 0); k.pose(JP, None, legL=-86, legR=-86, kneeL=82, kneeR=82, armR=(-58, -6), elbowR=-20, armL=(-40, 18), elbowL=-40); pc = x.coll("fisher", [JP["root"], *JP["root"].children_recursive, k.cyl(.2, .36, (0, .04, .52), whitep, .02, 20)])
    for a, b, r in ((-89, 15.2, 30), (-62.5, 18.5, -20), (-47.2, 13.2, 20), (-26.5, 15.4, -30), (-5, 18.8, 10), (8.8, 13.4, -15), (40.4, 15.2, 25), (58, 16.6, -20), (79, 20.6, 15)): x.inst(pc, (a, b, -.26), r, 1.05)
    gull = [x.coll(f"gull{i}", [k.add("gw", [(0, .12, 0), (0, -.14, 0), (.5, -.1, .16 * z), (.5, .1, .16 * z), (1.05, .02, -.05 * z), (-.5, -.1, .16 * z), (-.5, .1, .16 * z), (-1.05, .02, -.05 * z)], [(0, 1, 2, 3), (3, 2, 4), (1, 0, 6, 5), (5, 6, 7)], whitep), k.ball(1, (0, 0, 0), whitep, (.09, .28, .08))]) for i, z in enumerate((1.6, -1.2))]
    for i in range(16):
        c = (-95, -45, -20, 25, 60, 100)[i % 6]; r, h_, w, ph = R.uniform(6, 16), R.uniform(6, 13), R.uniform(.3, .6), R.uniform(0, 6); e = x.inst(gull[i % 2], (0, 0, 0), 0, 1.2); bake(e, "location", lambda t, c=c, r=r, h_=h_, w=w, ph=ph: (c + r * 1.6 * math.cos(w * t + ph), 22 + r * math.sin(w * t + ph), h_ + .6 * math.sin(3 * t + ph))); bake(e, "rotation_euler", lambda t, w=w, ph=ph: (.3 * math.sin(8 * t + ph), 0, w * t + ph))
    smk = [(a, b) for a, b in ((-91.4, 17.6), (-43.4, 15.4), (-7.4, 22.5), (43.6, 18.6), (92.5, 8.0), (138, 14), (141, 28))]
    for a, b in smk:
        for i in range(3): [k.dust(t, (a, b, 3.2 if a < 120 else 9), .8, "#E3E7EC", 2) for t in [i * .9 + j * 2.7 for j in range(30)] if (abs(t / 80 * 200 - 90 - a) < 130)][:12]
    # ================================================================ camera
    def rel(fn, off, t): p = V(fn(t)); return tuple(p + V(off))
    a1 = lambda t: V((X1(min(t, T1)), LY, .85)); a2 = lambda t: V((X2(t), LY, .8)); a3 = lambda t: V((X3(min(t, HIT)), LY, .8)); u2 = lambda t: V((X2(t) + 1.5, 1.2, .0)); lo1 = lambda t: V((-69.6, 1.8, -.1 - 1.3 * sm(T1, T1 + 1.5, t)))
    plowc = lambda t: V((X2(t) + 1.6, LY, .7)); wv3 = lambda t: V((xw(t) - 2.0, 1.2, -.4)); up_ = lambda t: V((104.4 + 2.9 * sm(HIT, HIT + .9, t), 2.6, .4 + 2.2 * sm(HIT, HIT + .6, t) - 1.9 * sm(HIT + .9, HIT + 1.7, t)))
    k.fly([
        (0.0, rel(a1, (4.9, -3.0, .05), 0), a1, 24, "cut", -30),
        (0.85, rel(a1, (1.0, -5.4, 1.5), 1.9), a1, 24, 1.05, -26),
        (2.05, rel(a1, (-4.4, -3.7, 2.3), 3.05), a1, 24, 1.0, 12),
        (3.3, rel(lo1, (2.6, -7.6, 1.3), 4.25), lo1, 24, .95, 8),
        (4.3, rel(lo1, (-2.8, -7.4, -1.1), 5.25), lo1, 24, .95, -8),
        (5.25, (-66.6, -4.4, 3.4), (-70.2, 2.2, .7), 26, .85, -8),
        (6.1, (-55.2, -3.3, 1.8), (-57.0, 1.1, .62), 26, .95, -8),
        (7.6, (-58.0, -3.4, .6), (-56.5, .6, .2), 25, 1.1, 17),
        (9.6, (-49.6, -3.4, 1.7), (-51.6, 1.4, .75), 26, 1.05, 12),
        (11.55, (-53.4, -4.6, .2), (-52.6, .6, -.35), 24, 1.05, -12),
        (13.0, (-47.8, -2.6, 1.3), (-49.0, 1.4, .6), 26, 1.0, -12),
        (14.5, (-45.0, -5.6, 2.9), (-41.6, 1.8, .9), 24, 1.2, 11),
        (16.0, (-39.6, -2.8, 1.2), (-41.0, 1.4, 1.05), 26, 1.1, 12),
        (17.35, (-43.2, -7.6, 3.3), (-45.6, 1.2, -.1), 24, 1.1, -11),
        (19.05, (-50.0, -6.8, -1.9), (-47.4, 1.0, -.9), 24, 1.2, 12),
        (20.45, rel(plowc, (4.6, -6.4, 2.2), 21.5), plowc, 24, 1.05, 11),
        (21.85, (-38.9, -6.9, 2.3), (-41.8, 1.2, .2), 24, 1.1, -11),
        (23.5, (-49.4, -4.4, -.7), (-46.8, .6, -.35), 25, 1.15, 12),
        (25.3, (-25.0, -9.4, 3.2), (-29.0, 1.2, .7), 24, 1.25, -11),
        (26.95, (-32.8, -7.2, -1.4), (-29.2, .8, -.1), 24, 1.1, 12),
        (28.2, (-20.6, -5.6, 2.7), (-23.8, 1.6, .2), 24, 1.05, 11),
        (29.75, (-26.6, -3.3, 1.5), (-24.1, 1.7, .55), 25, 1.1, 12),
        (31.25, (-17.4, -4.2, 2.6), (-20.6, 1.5, .2), 24, 1.15, -12),
        (32.45, (-22.8, -5.2, 5.0), (-20.9, 1.6, .2), 24, .95, 12),
        (33.75, rel(a2, (5.6, -3.9, .2), 34.9), a2, 24, 1.15, -10),
        (35.75, rel(u2, (.5, -6.9, .9), 36.85), u2, 24, 1.1, 12),
        (37.75, rel(u2, (2.6, -6.2, .5), 38.9), u2, 24, 1.15, -19),
        (39.6, rel(a2, (-5.4, -6.0, 2.3), 40.75), a2, 24, 1.15, 12),
        (41.1, rel(a2, (4.0, -5.0, 1.6), 42.2), lambda t: a2(t) + V((0, 0, .75)), 24, 1.1, -11),
        (42.55, rel(u2, (-1.0, -9.0, -.4), 43.65), u2, 24, 1.1, 12),
        (44.1, (76.2, -7.6, 1.9), (72.0, 1.8, -.6), 24, 1.05, -12),
        (45.35, rel(a3, (-4.6, -5.8, 2.1), 45.35), a3, 24, "cut", 14),
        (47.0, rel(a3, (3.4, -8.4, .9), 48.15), lambda t: a3(t) + V((2.9, -1, -.5)), 24, 1.15, 11),
        (49.0, (X3(A("fifteen")) + 2.2, -5.0, 1.3), (X3(A("fifteen")) + 2.9, 3.0, 1.5), 24, 1.05, 18),
        (51.35, (101.0, -9.6, 3.4), (107.0, 2.0, -.2), 24, 1.25, -13),
        (53.0, rel(wv3, (-4.2, -8.0, .2), 54.1), wv3, 24, 1.1, 12),
        (54.55, (109.4, -8.0, .5), up_, 24, .95, -12),
        (56.5, (101.2, -8.4, 2.4), (105.6, 3.4, 1.0), 24, 1.1, 12),
        (57.95, (106.6, -2.6, 10.6), (108.8, 12.8, .3), 24, 1.25, -16),
        (60.75, (82.2, -6.2, 2.8), (86.6, 2.2, .5), 24, 1.15, -13),
        (62.6, (89.8, -5.6, .2), (87.0, 1.8, .1), 24, 1.15, 14),
        (64.45, (89.0, -5.6, 1.8), (88.8, 2.0, .7), 24, 1.05, 12),
        (65.9, (79.6, -2.6, 1.7), (82.2, 2.6, 1.3), 27, 1.1, -12),
        (67.5, (84.4, -3.6, 1.5), (82.0, 2.0, 1.0), 26, 1.0, 12),
        (68.6, (99.0, -1.5, 3.6), (96.0, 17.0, 1.2), 24, 1.1, 10),
        (70.35, (88.0, 6.5, 6.0), (76.0, 36.0, 1.0), 24, 1.3, -10),
        (72.0, (101.0, -4.0, 8.5), (82.0, 36.0, .5), 24, 1.3, 10),
        (73.9, (94.0, -14.0, 17.0), (64.0, 62.0, 0), 24, 1.3, -9),
        (75.55, (90.5, 1.0, 3.4), (87.6, 20.0, 4.6), 24, 1.2, 9),
        (77.7, (88.0, -44.0, 40.0), (46.0, 100.0, 0), 24, 1.9, 9),
    ], orbit=9, push=.08)
