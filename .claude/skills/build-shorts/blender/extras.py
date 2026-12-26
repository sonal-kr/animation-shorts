"""Helpers shared by finished scenes: x = Extras(k). Everything is built from seeds and frame numbers, so 20 machines make the same picture."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, noise
RAD = math.radians

class Extras:
    def __init__(x, k, seed=21):
        x.k, x.R = k, random.Random(seed); x.END = k.words[-1]["e"] + .7; x.LAST = math.ceil(x.END * k.fps) + 2
        plain, cache = k.ball, {}
        def ball(r, loc=(0, 0, 0), mat=None, scale=(1, 1, 1)):
            """Same ball, same mesh: dust and drops ask for thousands of them."""
            key = (round(r, 5), mat.name if mat else ""); me = cache.get(key)
            if me is None: o = plain(r, loc, mat, scale); cache[key] = o.data; return o
            o = bpy.data.objects.new("Sphere", me); k.s.collection.objects.link(o); o.location, o.scale = loc, scale; return o
        k.ball = ball

    # ---------- grouping, showing, hiding ----------
    def vis(x, objs, spans):
        """Show objects only inside the (start, end) spans."""
        k = x.k
        for o in objs:
            for q in [o, *o.children_recursive]:
                q.hide_render = not any(a <= 0 for a, _ in spans); q.keyframe_insert("hide_render", frame=1)
                for a, b in spans:
                    if a > 0: q.hide_render = False; q.keyframe_insert("hide_render", frame=round(k.f(a)))
                    if b < x.END: q.hide_render = True; q.keyframe_insert("hide_render", frame=round(k.f(b)))
        return objs
    def coll(x, name, objs):
        c = bpy.data.collections.new(name); x.k.lib.children.link(c)
        for o in objs:
            for u in list(o.users_collection): u.objects.unlink(o)
            c.objects.link(o)
        return c
    def inst(x, c, loc=(0, 0, 0), rot=0, scale=1.0, parent=None):
        e = bpy.data.objects.new(c.name, None); e.instance_type, e.instance_collection = "COLLECTION", c; x.k.s.collection.objects.link(e)
        e.location, e.rotation_euler = loc, (0, 0, RAD(rot)); e.scale = scale if isinstance(scale, tuple) else (scale,) * 3; e.parent = parent; return e
    def empty(x, name, loc=(0, 0, 0), parent=None):
        e = bpy.data.objects.new(name, None); x.k.s.collection.objects.link(e); e.location = loc; e.parent = parent; return e
    def par(x, objs, p):
        for o in objs:
            if o.parent is None: o.parent = p
        return objs

    # ---------- materials ----------
    def island(x, m, lo=.72, hi=1.2):
        """Every loose part of a mesh gets its own brightness."""
        n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]; geo, mr, hs = (n.new("ShaderNode" + q) for q in ("NewGeometry", "MapRange", "HueSaturation"))
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = lo, hi
        if b.links: l.new(b.links[0].from_socket, hs.inputs["Color"])
        else: hs.inputs["Color"].default_value = b.default_value
        l.new(geo.outputs["Random Per Island"], mr.inputs["Value"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b); return m
    def patchy(x, m, scale, lo, hi):
        """Large soft light and dark patches, so a big ground never looks tiled."""
        n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"].inputs["Base Color"]; geo, nz, mr, hs = (n.new("ShaderNode" + q) for q in ("NewGeometry", "TexNoise", "MapRange", "HueSaturation"))
        nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 6; l.new(geo.outputs["Position"], nz.inputs["Vector"]); l.new(nz.outputs["Fac"], mr.inputs["Value"])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value, mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .33, .66, lo, hi
        l.new(b.links[0].from_socket, hs.inputs["Color"]); l.new(mr.outputs[0], hs.inputs["Value"]); l.new(hs.outputs[0], b); return m
    def twoscale(x, m, f):
        """Blend the photo with a larger, turned copy of itself: hides the repeat on big areas."""
        n, l = m.node_tree.nodes, m.node_tree.links; d = next(q for q in n if q.type == "TEX_IMAGE" and q.image.colorspace_settings.name == "sRGB"); src = d.inputs[0].links[0].from_node
        e = n.new("ShaderNodeTexImage"); e.image, e.projection, e.projection_blend = d.image, "BOX", .25; mp = n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = tuple(v * f for v in src.inputs["Scale"].default_value); mp.inputs["Rotation"].default_value[2] = .7
        l.new(src.inputs[0].links[0].from_socket, mp.inputs[0]); l.new(mp.outputs[0], e.inputs[0]); mx = n.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[0].default_value = .55; to = [q.to_socket for q in d.outputs[0].links]
        l.new(d.outputs[0], mx.inputs[6]); l.new(e.outputs[0], mx.inputs[7]); [l.new(mx.outputs[2], q) for q in to]; return m
    def flash(x, m, t0, t1):
        """Material turns solid yellow while its yellow caption word is spoken."""
        n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket; y, mx = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeMixShader"); col = (1.0, .66, .01, 1)
        y.inputs["Base Color"].default_value = col; y.inputs["Emission Color"].default_value = col; y.inputs["Emission Strength"].default_value = .25
        l.new(src, mx.inputs[1]); l.new(y.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); s = mx.inputs[0]
        for t, v in ((t0 - .1, 0), (t0, 1), (t1, 1), (t1 + .25, 0)): s.default_value = v; s.keyframe_insert("default_value", frame=x.k.f(t))
    def fade(x, m, other, keys):
        """Blend material m into the look of `other` (colour, roughness). keys: (t, 0..1)."""
        n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket; b, mx = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeMixShader"); o = other.node_tree.nodes["Principled BSDF"]
        for q in ("Base Color", "Roughness", "Coat Weight"): b.inputs[q].default_value = o.inputs[q].default_value
        l.new(src, mx.inputs[1]); l.new(b.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
        for t, v in keys: x.k.key(mx.inputs[0], "default_value", t, v, "SINE")
    def soil(x, bands, tint=2.5, metres=7.0, sat=.7, low=-9.0, high=.5, name="excavated_soil_wall"):
        """Cut face of the ground. bands: (z, (r, g, b)) from deep to shallow."""
        m = x.k.tex(name, metres, tint=(1, 1, 1), bump=1.0, spec=.1, sat=sat).copy(); q, w = m.node_tree.nodes, m.node_tree.links; geo, sep, nz, ad, mr, ramp, sc = (q.new("ShaderNode" + t) for t in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "MapRange", "ValToRGB", "VectorMath"))
        nz.inputs["Scale"].default_value = .9; ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = .6; w.new(geo.outputs["Position"], sep.inputs[0]); w.new(geo.outputs["Position"], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], ad.inputs[0]); w.new(sep.outputs["Z"], ad.inputs[2])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = low, high; w.new(ad.outputs[0], mr.inputs["Value"]); w.new(mr.outputs[0], ramp.inputs[0]); e = ramp.color_ramp.elements
        for i, (z, c) in enumerate(bands): el = e[i] if i < 2 else e.new(.5); el.position = (z - low) / (high - low); el.color = (*c, 1)
        sc.operation = "SCALE"; sc.inputs["Scale"].default_value = tint; w.new(ramp.outputs[0], sc.inputs[0]); w.new(sc.outputs[0], q[m["color_node"]].inputs[7]); return m
    def runwater(x, name, a=(.07, .33, .45), b=(.62, .88, .93), alpha=.7, stretch=(5, 5, 1.1), speed=(0, 0, 6), scale=1.6):
        """Running water or muddy water: light and dark streaks that travel."""
        k = x.k; m = k.mat(name, "#6FB9C9", .06, 0, 0, .9, 0, .3, 6); m.node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = alpha; q, w = m.node_tree.nodes, m.node_tree.links
        g, mp, nz, mx, cr = (q.new("ShaderNode" + t) for t in ("NewGeometry", "Mapping", "TexNoise", "Mix", "MapRange")); mp.inputs["Scale"].default_value = stretch; nz.inputs["Detail"].default_value, nz.inputs["Scale"].default_value = 5, scale; mx.data_type = "RGBA"; cr.inputs["From Min"].default_value, cr.inputs["From Max"].default_value = .35, .65
        mx.inputs[6].default_value, mx.inputs[7].default_value = (*a, 1), (*b, 1); w.new(g.outputs["Position"], mp.inputs["Vector"]); w.new(mp.outputs[0], nz.inputs["Vector"]); w.new(nz.outputs["Fac"], cr.inputs["Value"]); w.new(cr.outputs[0], mx.inputs[0]); w.new(mx.outputs[2], q["Principled BSDF"].inputs["Base Color"])
        L = mp.inputs["Location"]; L.default_value = (0, 0, 0); L.keyframe_insert("default_value", frame=1); L.default_value = tuple(v * 80 for v in speed); L.keyframe_insert("default_value", frame=1 + 80 * k.fps)
        for c in m.node_tree.animation_data.action.fcurves:
            for p in c.keyframe_points: p.interpolation = "LINEAR"
        return m

    # ---------- meshes ----------
    def beams(x, name, segs, mat, bevel=0):
        """One mesh of square bars. segs: (start, end, width[, height])."""
        v, f = [], []
        for s in segs:
            p, q, w = Vector(s[0]), Vector(s[1]), s[2] / 2; h = (s[3] if len(s) > 3 else s[2]) / 2; d = (q - p).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < .95 else Vector((0, 1, 0)); a = d.cross(up).normalized(); b = a.cross(d); i = len(v)
            for c in (p, q): v += [tuple(c + a * i_ * w + b * j_ * h) for i_, j_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]
        return x._bev(x.k.add(name, v, f, mat), bevel)
    def _bev(x, o, bevel, seg=2):
        if bevel: m = o.modifiers.new("bevel", "BEVEL"); m.width, m.segments = bevel, seg
        return o
    def boxes(x, name, items, mats, bevel=0):
        """One mesh of boxes. items: (centre, size[, material index])."""
        v, f, mi = [], [], []
        for it in items:
            (cx, cy, cz), (a, b, c) = it[0], it[1]; i = len(v); a, b, c = a / 2, b / 2, c / 2
            v += [(cx + p * a, cy + q * b, cz + r * c) for r in (-1, 1) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)] + [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j) for j in range(4)]; mi += [it[2] if len(it) > 2 else 0] * 6
        o = x.k.add(name, v, f)
        for m in (mats if isinstance(mats, (list, tuple)) else [mats]): o.data.materials.append(m)
        o.data.polygons.foreach_set("material_index", mi); return x._bev(o, bevel)
    def side(x, name, pts, y0, y1, mat, bevel=0):
        """Flat outline in the XZ plane, extruded from y0 to y1: truck sides, boats, arms."""
        n = len(pts); area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])); pts = pts if area > 0 else pts[::-1]
        v = [(p, y, z) for y in (y0, y1) for p, z in pts]; f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        return x._bev(x.k.add(name, v, f, mat), bevel)
    def strip(x, name, xs, top, bot, y0, y1, mat, topmat=None):
        """Long body along x between two height profiles (functions of x or numbers): gravel layers, road decks, soil."""
        F = lambda g, q: g(q) if callable(g) else g; v = []; f = []; mi = []
        for q in xs: v += [(q, F(y0, q), F(top, q)), (q, F(y1, q), F(top, q)), (q, F(y1, q), F(bot, q)), (q, F(y0, q), F(bot, q))]
        for i in range(len(xs) - 1):
            a, b = i * 4, i * 4 + 4; f += [(a, b, b + 1, a + 1), (a + 1, b + 1, b + 2, a + 2), (a + 2, b + 2, b + 3, a + 3), (a + 3, b + 3, b, a)]; mi += [1 if topmat else 0, 0, 0, 0]
        f += [(0, 1, 2, 3), tuple(len(v) - 4 + j for j in (3, 2, 1, 0))]; mi += [0, 0]; o = x.k.add(name, v, f, mat)
        if topmat: o.data.materials.append(topmat); o.data.polygons.foreach_set("material_index", mi)
        return o
    def grid(x, name, xs, ys, h, mat, skip=None, smooth=True):
        """Height field on uneven grid lines. skip(cx, cy) leaves a face out."""
        W = len(xs); v = [(p, q, h(p, q)) for q in ys for p in xs]; f = []
        for j in range(len(ys) - 1):
            for i in range(W - 1):
                if skip and skip((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2): continue
                a = j * W + i; f.append((a, a + 1, a + W + 1, a + W))
        return x.k.add(name, v, f, mat, smooth)
    def gear(x, r, w, teeth, mat, tooth=.32, hole=0.0, spokes=0):
        """Spur gear in the XZ plane (axis along y), outer teeth."""
        N = teeth * 8; ro = []
        for i in range(N): u = (i % 8) / 8; ro.append(r + tooth * (.5 if u < .25 else 0 if u < .375 else -.5 if u < .75 else 0))
        v = [(q * math.cos(i / N * math.tau), y, q * math.sin(i / N * math.tau)) for y in (-w / 2, w / 2) for ring in (0, 1) for i, q in enumerate(ro if ring == 0 else [hole or .02] * N)]; f = []
        for i in range(N):
            j = (i + 1) % N; f += [(i, j, N + j, N + i), (2 * N + j, 2 * N + i, 3 * N + i, 3 * N + j), (j, i, 2 * N + i, 2 * N + j), (N + i, N + j, 3 * N + j, 3 * N + i)]
        return x._bev(x.k.add("gear", v, f, mat), .02)
    def remove(x, objs):
        for o in objs: bpy.data.objects.remove(o)

    # ---------- values over time ----------
    @staticmethod
    def ease(u): u = max(0, min(1, u)); return u * u * (3 - 2 * u)
    @staticmethod
    def track(*keys, ease=True):
        """Value over time from (t, v) keys."""
        def fn(t):
            if t <= keys[0][0]: return keys[0][1]
            for (a, p), (b, q) in zip(keys, keys[1:]):
                if t < b: u = (t - a) / max(b - a, 1e-6); return p + (q - p) * (Extras.ease(u) if ease else u)
            return keys[-1][1]
        return fn
    def bake(x, o, prop, fn, cuts=(), t0=0, t1=None):
        """One key per frame, straight lines in between; no blur across cuts."""
        k = x.k; a, b = round(k.f(t0)), min(x.LAST, round(k.f(t1)) if t1 else x.LAST); fs = range(a, b + 1); at = {round(k.f(c)): c + 1e-4 for c in cuts}  # the first frame after a cut may lie just before the cut time: read the new value there
        vals = [fn(max((f - 1) / k.fps, at.get(f, 0))) for f in fs]; setattr(o, prop, vals[0]); o.keyframe_insert(prop, frame=a); cf = {round(k.f(c)) - 1 for c in cuts}
        path = prop if isinstance(o, bpy.types.ID) else o.path_from_id(prop); ad = (o if isinstance(o, bpy.types.ID) else o.id_data).animation_data
        for fc in ad.action.fcurves:
            if fc.data_path != path: continue
            i = fc.array_index; pts = fc.keyframe_points; pts.add(len(fs) - 1); co = []
            for f, v in zip(fs, vals): co += [f, v[i] if hasattr(v, "__len__") else v]
            pts.foreach_set("co", co); pts.foreach_set("interpolation", [0 if f in cf else 1 for f in fs]); fc.update()
    def fall(x, o, t, h=5, time=.3, bounce=.05):
        """Drops from above, lands at t."""
        k = x.k; a, b, z = o.location; k.key(o, "location", t - time, (a, b, z + h), "QUAD", "EASE_IN"); k.key(o, "location", t, (a, b, z), "QUAD", "EASE_OUT"); k.key(o, "location", t + .08, (a, b, z + bounce), "QUAD", "EASE_IN"); k.key(o, "location", t + .16, (a, b, z))
    def slide(x, o, t, off, time=.35):
        """Comes in from an offset and snaps into place at t."""
        k = x.k; p = Vector(o.location); d = Vector(off); k.key(o, "location", t - time, tuple(p + d), "QUAD", "EASE_IN"); k.key(o, "location", t, tuple(p), "QUAD", "EASE_OUT"); k.key(o, "location", t + .07, tuple(p + d * .012)); k.key(o, "location", t + .15, tuple(p))
    def throw(x, o, t, p, v, rest=0.0, spin=(5, 3, 2), life=1.6, g=9.8, bounce=.35):
        """Free flight from p with speed v, bounces and comes to rest at height `rest` (number or function of x, y). Baked per frame."""
        k = x.k; P, V = Vector(p), Vector(v); pos = []; r0 = Vector(o.rotation_euler); dt = 1 / k.fps; rot = Vector(spin); a = Vector(r0); H = rest if callable(rest) else (lambda *_: rest)
        for i in range(int(life * k.fps) + 1):
            pos.append((tuple(P), tuple(a))); V.z -= g * dt; P = P + V * dt; a = a + rot * dt
            if P.z < H(P.x, P.y): P.z = H(P.x, P.y); V.z = abs(V.z) * bounce if abs(V.z) > .8 else 0; V.x *= .72; V.y *= .72; rot *= .7
        f0 = round(k.f(t)); o.location, o.rotation_euler = pos[0]; o.keyframe_insert("location", frame=f0); o.keyframe_insert("rotation_euler", frame=f0)
        for fc in o.animation_data.action.fcurves:
            if fc.data_path not in ("location", "rotation_euler"): continue
            j = 0 if fc.data_path == "location" else 1; n0 = len(fc.keyframe_points); pts = fc.keyframe_points; pts.add(len(pos) - 1)
            for i, q in enumerate(pos[1:]): pts[n0 + i].co = (f0 + i + 1, q[j][fc.array_index]); pts[n0 + i].interpolation = "LINEAR"
            fc.update()
            for q in pts:
                if abs(q.co.x - f0) < .4: q.interpolation = "LINEAR"
        return pos[-1][0]

    # ---------- weather ----------
    def weather(x, spans, storm=(.44, .49, .55), hits=()):
        """Storm between each (start, end): dark sky, flat light. Lightning at `hits`."""
        k = x.k; n, l = k.s.world.node_tree.nodes, k.s.world.node_tree.links; bg = n["Background"]; env = next(q for q in n if q.type == "TEX_ENVIRONMENT"); tint = n.new("ShaderNodeMix"); tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1, 1, 1, 1)
        hs = n.new("ShaderNodeHueSaturation"); l.new(env.outputs[0], hs.inputs["Color"]); l.new(hs.outputs[0], tint.inputs[6]); l.new(tint.outputs[2], bg.inputs[0]); E, B = k.sun.data.energy, bg.inputs[1].default_value; x.skytint, x.skyst = tint.inputs[7], bg.inputs[1]
        def look(t, s):
            for o, p, v in ((k.sun.data, "energy", E * .14 if s else E), (hs.inputs["Saturation"], "default_value", .22 if s else 1), (tint.inputs[7], "default_value", (*storm, 1) if s else (1, 1, 1, 1)), (bg.inputs[1], "default_value", B * .84 if s else B)): k.key(o, p, t, v, "SINE")
        look(0, 0)
        for a, b in spans: look(a - .2, 0); look(a + .25, 1); look(b - .25, 1); look(b + .2, 0)
        for t in hits:
            for dt, v in ((-.04, B * .84), (0, 3.4), (.07, B * .84)): k.key(bg.inputs[1], "default_value", t + dt, v, "CONSTANT")
            k.sound("thunder", t, -3)
    def rain(x, t0, t1, box, n=9000, vel=(5, 1, -24), width=.009, seed=5):
        """Falling streaks inside box ((x0, x1), (y0, y1), (z0, z1))."""
        k = x.k; m = k.mats.get("rain")
        if not m:
            m = k.mats["rain"] = bpy.data.materials.new("rain"); m.use_nodes = True; q, w = m.node_tree.nodes, m.node_tree.links; q.remove(q["Principled BSDF"]); em, tp, mx = (q.new("ShaderNode" + t) for t in ("Emission", "BsdfTransparent", "MixShader")); em.inputs[0].default_value = (.75, .85, 1, 1); em.inputs[1].default_value = .7; mx.inputs[0].default_value = .3
            w.new(tp.outputs[0], mx.inputs[1]); w.new(em.outputs[0], mx.inputs[2]); w.new(mx.outputs[0], q["Material Output"].inputs[0])
        r = random.Random(seed); V = Vector(vel); u = V.normalized(); v, f = [], []; (a, b), (c, d), (z0, z1) = box
        for _ in range(n):
            p = Vector((r.uniform(a - V.x * (t1 - t0), b), r.uniform(c, d), r.uniform(z0, z1 - V.z * (t1 - t0)))); i = len(v); L = r.uniform(.4, .9) * width / .009; v += [(p.x - width, p.y, p.z), (p.x + width, p.y, p.z), (p.x + width - u.x * L, p.y - u.y * L, p.z - u.z * L), (p.x - width - u.x * L, p.y - u.y * L, p.z - u.z * L)]; f.append((i, i + 1, i + 2, i + 3))
        o = k.add("rain", v, f, m); o.visible_shadow = False; x.vis([o], [(t0, t1)]); k.key(o, "location", t0, (0, 0, 0), "LINEAR"); k.key(o, "location", t1, tuple(V * (t1 - t0)), "LINEAR"); return o

    # ---------- nature ----------
    def hills(x, r0, height, color="#7F9C8E", seed=0, Q=360, W=14, step=24, rough=.0022, base=30, mat=None):
        v, f = [], []
        for j in range(W):
            for i in range(Q): a = i / Q * math.tau; r = r0 + j * step; p = Vector((math.cos(a) * r + seed * 911, math.sin(a) * r, 0)); u = j / (W - 1); v.append((math.cos(a) * r, math.sin(a) * r, math.sin(u * math.pi * .5) * (base + height * abs(noise.fractal(p * rough, .8, 2.1, 6)) + height * .55 * noise.noise(p * rough * .5)) - 2))
        for j in range(W - 1):
            for i in range(Q): a, b = j * Q + i, j * Q + (i + 1) % Q; f.append((a, b, b + Q, a + Q))
        return x.k.add("hills", v, f, mat or x.k.mat("hill" + color, color, .95), True)
    def leafmats(x):
        if not hasattr(x, "leafs"): x.leafs = [x.island(x.k.mat(f"leaf{i}", c, .55), .6, 1.35) for i, c in enumerate(("#5E8F2E", "#4C7F2A", "#76A038", "#3F7030"))]; x.bark = x.k.mat("bark", "#6B5442", .9, 0, 0, 0, 0, .5, 12)
        return x.leafs
    def tree(x, seed, h, w, count, mat=None):
        """Leaf tree (h > 3) or bush. Returns a collection for x.inst."""
        k = x.k; leafs = x.leafmats(); r = random.Random(seed); v, f = [], []; th = h * .36; blobs = [(Vector((r.uniform(-w, w) * .55, r.uniform(-w, w) * .55, th + (h - th) * r.uniform(.12, .82))), w * r.uniform(.42, .68)) for _ in range(11)] + [(Vector((0, 0, th + (h - th) * .5)), w * .75)]
        for _ in range(count):
            c, br = blobs[r.randrange(len(blobs))]; d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); p = c + d * br * r.uniform(.72, 1.04); s = r.uniform(.16, .32) * (h / 7) ** .5
            a = (d + Vector((r.uniform(-.8, .8), r.uniform(-.8, .8), r.uniform(-.4, .9)))).normalized(); e = a.cross(Vector((r.random(), r.random(), .3))).normalized(); y = a.cross(e); i = len(v)
            v += [tuple(p - e * s), tuple(p - y * s * .55 + a * s * .2), tuple(p + e * s), tuple(p + y * s * .55 + a * s * .2)]; f.append((i, i + 1, i + 2, i + 3))
        o = [k.add("leaves", v, f, mat or leafs[seed % 4])]
        if h > 3:
            o.append(k.tube([(0, 0, -.3), (.05, .02, th * .5), (0, 0, th), (.05, 0, h * .62)], .045 * h ** .8, x.bark))
            for q in range(5): b = blobs[q][0]; o.append(k.tube([(0, 0, th * .85), tuple(b * .5 + Vector((0, 0, th * .5))), tuple(b)], .02 * h ** .8, x.bark))
        return x.coll(f"tree{seed}", o)
    def pine(x, seed, h=11, w=2.3, color="#35602F"):
        """Conifer: drooping branches in rings, made of flat needle fans."""
        k = x.k; x.leafmats(); m = k.mats.get("pine" + color) or x.island(k.mat("pine" + color, color, .7), .55, 1.4); r = random.Random(seed); v, f = [], []; L = int(h * 2.6)
        for i in range(L):
            u = i / (L - 1); z = h * (.1 + .88 * u); R0 = w * (1 - u) ** .8 + .26; nb = max(5, int(13 * (1 - u) + 5)); a0 = r.uniform(0, 6)
            for b in range(nb):
                a = a0 + b / nb * math.tau + r.uniform(-.2, .2); rr = R0 * r.uniform(.8, 1.12); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); prev = Vector((0, 0, z)); dr = r.uniform(.24, .42)
                for q in range(1, 5):
                    t = q / 4; p = Vector((0, 0, z)) + d * rr * t - Vector((0, 0, rr * dr * t * t)); ww = rr * .3 * (1 - t * .75) + .05
                    for sg in (-1, 1): j = len(v); tip = p + s * sg * ww - Vector((0, 0, ww * .35 + r.uniform(0, .05))); v += [tuple(prev), tuple(p), tuple(tip)]; f.append((j, j + 1, j + 2))
                    prev = p
        return x.coll(f"pine{seed}", [k.add("needles", v, f, m), k.tube([(0, 0, -.5), (0, 0, h * .4), (0, 0, h * .84)], .015 * h, x.bark)])
    def stones(x, name, r, mats, n=6, angular=False, seed=40):
        """Collection of single stones for k.scatter: smooth pebbles or sharp crushed rock."""
        k = x.k; c = bpy.data.collections.new(name); k.lib.children.link(c); rr = random.Random(seed)
        for i in range(n):
            bm = bmesh.new()
            if angular:
                P = [Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized() * r * rr.uniform(.8, 1.15) for _ in range(11)]; [bm.verts.new(p) for p in P]; g = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[e for e in g["geom_interior"] if isinstance(e, bmesh.types.BMVert)], context="VERTS")
            else: bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r); s = (1, rr.uniform(.72, .95), rr.uniform(.55, .78)); [setattr(p, "co", Vector((p.co.x * s[0], p.co.y * s[1], p.co.z * s[2])) * (1 + .1 * noise.noise(p.co / r + Vector((i * 7, 0, 0))))) for p in bm.verts]
            me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); c.objects.link(o); me.materials.append(mats[i % len(mats)])
            if not angular: me.shade_smooth()
        return c

    # ---------- props ----------
    def sign(x, txt, w, h, loc, rot=0, size=.3, post=1.2, mat=None, ink=None, wood=None):
        k = x.k; wood = wood or k.tex("wood_planks", 1.4, tint=(1.6, 1.3, 1.0)); mat = mat or k.mat("board", "#F4F1E6", .6); ink = ink or k.mat("ink", "#23211F", .6); s = max(.05, h * .05)
        o = [k.box((s * 1.3, s * 1.3, post + h), (q * w * .36, s, (post + h) / 2), wood) for q in (-1, 1)] if post else []
        g = k.group(o + [k.box((w, s, h), (0, 0, post + h / 2), mat, .015), k.text(txt, size, (0, -s / 2 - .006, post + h / 2), ink)], loc, "board"); g.rotation_euler[2] = RAD(rot); return g
    def rule(x, length, loc, axis="z", w=.16, step=.5, rot=0):
        """Folding rule: yellow and cream segments with tick marks."""
        k = x.k; a_, b_ = k.mat("rulea", "#F2C41C", .45), k.mat("ruleb", "#F1EBDC", .5); ink = k.mat("ink", "#23211F", .6); n = max(1, round(length / step)); step = length / n; z = axis == "z"; items, tick = [], []
        for i in range(n):
            c = (i + .5) * step; items.append(((0, 0, c) if z else (c, 0, 0), (w, w * .3, step) if z else (step, w * .3, w), i % 2))
            for q in range(5): d = (i + (q + .5) / 5) * step; tick.append(((-w * .22, -w * .16, d) if z else (d, -w * .16, w * .22), (w * .5, .01, step * .03) if z else (step * .03, .01, w * .5)))
        g = k.group([x.boxes("rule", items, [a_, b_], w * .04), x.boxes("ticks", tick, ink)], loc, "rule"); g.rotation_euler[2] = RAD(rot); return g

    # ---------- the builder ----------
    REST = dict(armR=(0, -9), armL=(0, 9), elbowR=0, elbowL=0, head=(0, 0), body=(0, 0), legL=0, legR=0, kneeL=0, kneeR=0)
    HEAD = dict(armR=(-150, -36), elbowR=-105, armL=(-150, 36), elbowL=-105, body=(0, 0))
    CHEER = dict(armR=(-165, -20), armL=(-165, 20), elbowR=0, elbowL=0)
    def stand(x, J, t, loc, rot, **pose):
        """Jump to a new place on a cut and take a pose."""
        k = x.k; k.key(J["root"], "location", t, loc, "CONSTANT"); k.key(J["root"], "rotation_euler", t, (0, 0, RAD(rot)), "CONSTANT"); k.pose(J, t, .02, **{**x.REST, **pose})
    def wave(x, J, t, n=5, step=.3):
        for i in range(n): x.k.pose(J, t + i * step, step * .95, armR=(-165, -38 if i % 2 else -8))
