"""Scene kit for cinematic build shorts (Blender 4.5, Cycles). 1 unit = 1 metre, -Y faces the camera, Z up.
All times are seconds. Use k.at("word", n) so every action lands on a spoken word."""
import bmesh, bpy, json, math, random, re
from mathutils import Vector
from pathlib import Path

YELLOW = (1.0, .66, .01)
def rgb(h):  # "#RRGGBB" -> linear
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

class Kit:
    def __init__(k, root, video, fps=30, size=(1080, 1920)):
        k.root, k.video, k.fps = Path(root), Path(video), fps
        k.ph = k.root / "assets" / "polyhaven"
        bpy.ops.wm.read_factory_settings(use_empty=True)
        k.s = s = bpy.context.scene
        s.render.fps = fps; s.render.resolution_x, s.render.resolution_y = size
        w = k.video / "words.json"
        k.words = json.loads(w.read_text(encoding="utf-8")) if w.exists() else []
        k.end = k.words[-1].get("end") if k.words else None  # length of a short that loops; None in the older ones
        k.lib = bpy.data.collections.new("lib"); s.collection.children.link(k.lib); k.lib.hide_render = True
        k.rng = random.Random(7); k.mats = {}; k.sfx = []
        k._camera()

    # ---------- time ----------
    def at(k, word, n=1, end=False):
        norm = lambda x: re.sub(r"[^\w]", "", x.lower())
        hits = [w for w in k.words if norm(w["w"]) == norm(word)]
        if len(hits) < n: raise KeyError(f"'{word}' #{n} is not in the voiceover ({len(hits)} found)")
        return hits[n - 1]["e" if end else "s"]
    def f(k, t): return t * k.fps + 1
    def bags(k, act): return [b for l in act.layers for s in l.strips for b in s.channelbags]
    def key(k, o, prop, t, val=None, interp="BEZIER", ease="AUTO"):
        if val is not None: setattr(o, prop, val)
        o.keyframe_insert(prop, frame=k.f(t))
        ad = (o.id_data if hasattr(o, "id_data") else o).animation_data
        path = o.path_from_id(prop) if not isinstance(o, bpy.types.ID) else prop
        curves, slot = ad.action.fcurves, getattr(ad, "action_slot", None)
        if slot and slot.handle != ad.action.slots[0].handle:  # an object and its data (camera lens, light energy) share one action; .fcurves only shows the first
            curves = [c for b in k.bags(ad.action) if b.slot_handle == slot.handle for c in b.fcurves] if interp == "CONSTANT" else []
        for c in curves:
            if c.data_path == path:
                for p in c.keyframe_points:
                    if abs(p.co.x - k.f(t)) < .01: p.interpolation, p.easing = interp, ease
    def sound(k, name, t, gain=0.0): k.sfx.append({"name": name, "t": round(t, 3), "gain": gain})

    # ---------- look ----------
    def sky(k, hdri="kloofendal_48d_partly_cloudy_puresky", turn=0, strength=.95, sun=4.2, elev=48, azim=-35, tint="#FFF1DC"):
        w = k.s.world = bpy.data.worlds.new("sky"); w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
        env = n.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(str(k.ph / "hdri" / f"{hdri}.hdr"))
        co, mp = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value[2] = math.radians(turn)
        l.new(co.outputs["Generated"], mp.inputs[0]); l.new(mp.outputs[0], env.inputs[0]); l.new(env.outputs[0], n["Background"].inputs[0])
        n["Background"].inputs[1].default_value = strength
        d = bpy.data.lights.new("sun", "SUN"); d.energy, d.angle, d.color = sun, math.radians(.9), rgb(tint)
        o = k.sun = bpy.data.objects.new("sun", d); k.s.collection.objects.link(o)
        o.rotation_euler = (math.radians(90 - elev), 0, math.radians(azim)); return o
    def quality(k, samples=96, percent=100, blur=True):
        s = k.s; s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"
        c.samples, c.use_adaptive_sampling, c.adaptive_threshold = samples, True, .03
        c.use_denoising, c.denoiser = True, "OPENIMAGEDENOISE"
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 7, 3, 3, 6, 96
        if samples <= 24: c.adaptive_threshold = .08; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 4, 2, 2, 4, 32  # draft
        c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 6, False, False
        s.render.use_persistent_data = False; s.render.resolution_percentage = percent
        s.render.use_motion_blur, s.render.motion_blur_shutter = blur, .45
        s.view_settings.view_transform = "AgX"; s.view_settings.look, s.view_settings.exposure = getattr(k, "grade", ("AgX - Base Contrast", .72))  # a scene may set k.grade = (look, exposure)
        s.render.image_settings.file_format = "PNG"
    def mat(k, name, color="#888888", rough=.55, metal=0, trans=0, coat=0, emit=0, bump=0, bump_scale=40, alpha=1):
        if name in k.mats: return k.mats[name]
        m = k.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; i = b.inputs
        i["Base Color"].default_value = (*rgb(color), 1); i["Roughness"].default_value = rough; i["Metallic"].default_value = metal
        i["Transmission Weight"].default_value = trans; i["Coat Weight"].default_value = coat; i["Alpha"].default_value = alpha
        if emit: i["Emission Color"].default_value = (*rgb(color), 1); i["Emission Strength"].default_value = emit
        if bump:
            n, l = m.node_tree.nodes, m.node_tree.links; t, bp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeBump")
            t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, bp.inputs["Strength"].default_value = bump_scale, 8, bump
            l.new(t.outputs["Fac"], bp.inputs["Height"]); l.new(bp.outputs[0], i["Normal"])
        return m
    def tex(k, name, metres=2.0, tint=None, bump=1.0, spec=.35, sat=1.0):
        """Poly Haven texture, box-projected in world metres: works on any mesh, no UVs needed."""
        key = f"{name}/{metres}/{tint}/{sat}"
        if key in k.mats: return k.mats[key]
        m = k.mats[key] = bpy.data.materials.new(key); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n["Principled BSDF"]
        geo, mp = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / metres,) * 3
        l.new(geo.outputs["Position"], mp.inputs[0])
        def img(part, data=True):
            p = next((k.ph / "textures" / name).glob(part + ".*"), None)
            if not p: return None
            t = n.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(p), check_existing=True); t.projection, t.projection_blend = "BOX", .25
            if data: t.image.colorspace_settings.name = "Non-Color"
            l.new(mp.outputs[0], t.inputs[0]); return t
        d, r, h = img("diff", False), img("rough"), img("disp")
        out = d.outputs[0]
        if sat != 1: hs = n.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = sat; l.new(out, hs.inputs["Color"]); out = hs.outputs[0]
        if tint:
            mx = n.new("ShaderNodeMix"); mx.data_type, mx.blend_type = "RGBA", "MULTIPLY"; mx.inputs[0].default_value = 1
            l.new(out, mx.inputs[6]); mx.inputs[7].default_value = (*[min(4, c) for c in (rgb(tint) if isinstance(tint, str) else tint)], 1); out = mx.outputs[2]
        l.new(out, b.inputs["Base Color"]); m["color_node"] = out.node.name
        if r: l.new(r.outputs[0], b.inputs["Roughness"])
        b.inputs["Specular IOR Level"].default_value = spec
        if h:
            bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = min(1, bump); bp.inputs["Distance"].default_value = .04 * bump * metres
            l.new(h.outputs[0], bp.inputs["Height"]); l.new(bp.outputs[0], b.inputs["Normal"])
        return m

    # ---------- meshes ----------
    def add(k, name, verts, faces, mat=None, smooth=False, coll=None):
        me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
        o = bpy.data.objects.new(name, me); (coll or k.s.collection).objects.link(o)
        if mat: me.materials.append(mat)
        if smooth: me.shade_smooth()
        return o
    def _mesh(k, name, make, mat, loc, bevel=0, smooth=False, sharp=False, coll=None):
        """Build with bmesh, not bpy.ops: operators re-evaluate the whole scene every time and make big scenes slow."""
        bm = bmesh.new(); make(bm); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); (coll or k.s.collection).objects.link(o); o.location = loc
        if mat: me.materials.append(mat)
        if smooth: me.shade_smooth()
        if sharp: me.set_sharp_from_angle(angle=.7)
        if bevel: b = o.modifiers.new("bevel", "BEVEL"); b.width, b.segments = bevel, 3
        return o
    def box(k, size, loc=(0, 0, 0), mat=None, bevel=.01):
        def make(bm):
            for v in bmesh.ops.create_cube(bm, size=1)["verts"]: v.co = Vector(a * b for a, b in zip(v.co, size))
        return k._mesh("Cube", make, mat, loc, bevel)
    def cyl(k, r, h, loc=(0, 0, 0), mat=None, bevel=.004, sides=32): return k._mesh("Cylinder", lambda bm: bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=r, radius2=r, depth=h), mat, loc, bevel, True, True)
    def ball(k, r, loc=(0, 0, 0), mat=None, scale=(1, 1, 1)):
        o = k._mesh("Sphere", lambda bm: bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=r), mat, loc, 0, True); o.scale = scale; return o
    def tube(k, pts, r, mat=None):
        c = bpy.data.curves.new("tube", "CURVE"); c.dimensions, c.bevel_depth, c.bevel_resolution, c.use_fill_caps = "3D", r, 5, True
        sp = c.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u, sp.order_u = True, min(4, len(pts))
        for p, q in zip(sp.points, pts): p.co = (*q, 1)
        o = bpy.data.objects.new("tube", c); k.s.collection.objects.link(o)
        if mat: c.materials.append(mat)
        return o
    def text(k, body, size=.3, loc=(0, 0, 0), mat=None, depth=.004):
        c = bpy.data.curves.new("text", "FONT"); c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, depth, "CENTER", "CENTER"
        c.font = bpy.data.fonts.load(str(k.root / "assets/fonts/Poppins-ExtraBold.ttf"), check_existing=True)
        o = bpy.data.objects.new("text", c); k.s.collection.objects.link(o); o.location, o.rotation_euler = loc, (math.pi / 2, 0, 0)
        if mat: c.materials.append(mat)
        return o
    def group(k, objs, loc=(0, 0, 0), name="group"):
        e = bpy.data.objects.new(name, None); k.s.collection.objects.link(e); e.location = loc
        for o in objs:
            if o.parent is None: o.parent = e
        return e
    def model(k, name, loc=(0, 0, 0), rot=0, scale=1.0, only=None):
        """Place a downloaded Poly Haven model (instanced: hundreds of copies cost almost no memory)."""
        c = bpy.data.collections.get("ph_" + name)
        if not c:
            c = bpy.data.collections.new("ph_" + name); k.lib.children.link(c); p = k.ph / "models" / name / f"{name}.blend"
            with bpy.data.libraries.load(str(p)) as (src, dst): dst.objects = src.objects
            for o in dst.objects:
                if o and o.type == "MESH" and not re.search(r"LOD[1-9]", o.name): c.objects.link(o)
        if only is not None:
            sub = bpy.data.collections.get(f"ph_{name}_{only}")
            if not sub:
                o = sorted(c.objects, key=lambda o: o.name)[only]; sub = bpy.data.collections.new(f"ph_{name}_{only}"); k.lib.children.link(sub); sub.objects.link(o); sub.instance_offset = o.location
            c = sub
        e = bpy.data.objects.new(name, None); e.instance_type, e.instance_collection = "COLLECTION", c
        k.s.collection.objects.link(e); e.location, e.rotation_euler, e.scale = loc, (0, 0, math.radians(rot)), (scale,) * 3; return e
    def rock(k, r=.2, seed=0, mat=None, coll=None):
        o = k._mesh("Rock", lambda bm: bmesh.ops.create_icosphere(bm, subdivisions=3, radius=r), None, (0, 0, 0)); rr = random.Random(seed)
        ax = [Vector((rr.gauss(0, 1), rr.gauss(0, 1), rr.gauss(0, 1))).normalized() for _ in range(16)]; cut = [rr.uniform(.5, .9) for _ in ax]
        for v in o.data.vertices:
            for a, c in zip(ax, cut):
                d = v.co.dot(a) - c * r
                if d > 0: v.co -= a * d * .85
        o.data.shade_smooth(); o.scale = (1, rr.uniform(.75, 1), rr.uniform(.6, .85))
        if mat: o.data.materials.append(mat)
        if coll: [c.objects.unlink(o) for c in list(o.users_collection)]; coll.objects.link(o)
        return o

    # ---------- ground cutaway ----------
    def ground(k, x=(-6, 6), y=(0, 14), depth=4, soil="brown_mud_dry", turf="#3F6A1E", bands=((0, "#54453C"), (-.45, "#5E4C41"), (-.6, "#95867B"), (-4, "#A99D92"))):
        """Solid slab whose front face (y=y[0]) is the cutaway. Dig with k.carve()."""
        m = k.tex(soil, 1.6, tint=(1, 1, 1), bump=1.4, spec=.12, sat=.4).copy(); m.name = "cutaway"; n, l = m.node_tree.nodes, m.node_tree.links
        geo, sep, nz, add, mr, ramp = (n.new("ShaderNode" + t) for t in ("NewGeometry", "SeparateXYZ", "TexNoise", "Math", "MapRange", "ValToRGB"))
        nz.inputs["Scale"].default_value = 2.2; add.operation = "MULTIPLY_ADD"; add.inputs[1].default_value = .16
        l.new(geo.outputs["Position"], sep.inputs[0]); l.new(geo.outputs["Position"], nz.inputs["Vector"]); l.new(nz.outputs["Fac"], add.inputs[0]); l.new(sep.outputs["Z"], add.inputs[2])
        mr.inputs["From Min"].default_value, mr.inputs["From Max"].default_value = -4, .08; l.new(add.outputs[0], mr.inputs["Value"]); l.new(mr.outputs[0], ramp.inputs[0])
        e = ramp.color_ramp.elements
        for i, (z, c) in enumerate(sorted(bands)):
            el = e[i] if i < 2 else e.new(.5); el.position = (z + 4) / 4.08; el.color = (*[min(1, v * 3.2) for v in rgb(c)], 1)
        l.new(ramp.outputs[0], n[m["color_node"]].inputs[7])
        # the untouched top surface is dark green, so no bare soil shows between the blades
        col = n[m["color_node"]].outputs[2]; tgt = n["Principled BSDF"].inputs["Base Color"]; top, g2 = n.new("ShaderNodeMath"), n.new("ShaderNodeMix"); top.operation = "GREATER_THAN"; top.inputs[1].default_value = -.001
        g2.data_type = "RGBA"; l.new(sep.outputs["Z"], top.inputs[0]); l.new(top.outputs[0], g2.inputs[0]); l.new(col, g2.inputs[6]); g2.inputs[7].default_value = (*rgb(turf), 1); l.new(g2.outputs[2], tgt)
        w, d = x[1] - x[0], y[1] - y[0]
        o = k.box((w, d, depth), ((x[0] + x[1]) / 2, (y[0] + y[1]) / 2, -depth / 2), m, 0); o.name = "ground"; k.g = o; k.gx, k.gy, k.cutters = x, y, []
        return o
    def details(k, stones=70, roots=150, seed=4):
        """Stones and fine grass roots on the cutaway face: call once after ground()."""
        k.bits = getattr(k, "bits", []); r = random.Random(seed); w = k.mat("root", "#C9AE86", .8); sm = [k.mat(f"stone{i}", c, .85, 0, 0, 0, 0, .3, 25) for i, c in enumerate(("#6B6259", "#524B44", "#7D736A"))]; y = k.gy[0]
        for i in range(stones): o = k.rock(r.uniform(.018, .065), i, sm[i % 3]); o.location = (r.uniform(*k.gx), y + .01, r.uniform(-2.6, -.12)); o.rotation_euler = [r.uniform(0, 6) for _ in range(3)]; k.bits.append((o, tuple(o.location)))
        for i in range(roots):
            x, L = r.uniform(*k.gx), r.uniform(.06, .24); o = k.tube([(x, y - .004, -.005), (x + r.uniform(-.02, .02), y - .006, -L * .35), (x + r.uniform(-.04, .04), y - .006, -L * .7), (x + r.uniform(-.06, .06), y - .002, -L)], r.uniform(.0012, .003), w); k.bits.append((o, (x, y + .01, -L * .6)))
    def per_frame(k):
        """Called for every rendered frame: hides stones and roots whose soil has been dug away."""
        dg = bpy.context.evaluated_depsgraph_get(); up = Vector((0, 0, 1)); cs = []
        for c in getattr(k, "cutters", []): e = c.evaluated_get(dg); cs.append((e, e.matrix_world.inverted()))
        def inside(p):
            for e, m in cs:
                hit, _, n, _ = e.ray_cast(m @ Vector(p), (m.to_3x3() @ up).normalized())
                if hit and n.dot(m.to_3x3() @ up) > 0: return True
        for o, p in getattr(k, "bits", []): o.hide_render = bool(inside(p))
    def carve(k, cutter):
        """Cut a hole. Animate the cutter (location / scale) and the digging animates too."""
        b = k.g.modifiers.new("cut", "BOOLEAN"); b.object, b.solver, b.operation = cutter, "EXACT", "DIFFERENCE"
        if cutter.type == "MESH": cutter.data.set_sharp_from_angle(angle=.7)
        cutter.hide_render = True; cutter.display_type = "WIRE"; k.cutters.append(cutter); return cutter
    def tunnel(k, pts, r=.17):
        """Tube-shaped cutter along points (use y=0 so the tunnel is sliced open at the front)."""
        o = k.tube(pts, r); bpy.context.view_layer.objects.active = o
        for s in bpy.context.selected_objects: s.select_set(False)
        o.select_set(True); bpy.ops.object.convert(target="MESH"); return k.carve(bpy.context.object)
    def _blades(k, coll, seed, n=46, h=.09, spread=.075, mat=None):
        r = random.Random(seed); v, f = [], []
        for _ in range(n):
            a, d = r.uniform(0, 6.283), spread * math.sqrt(r.random()); x, y = d * math.cos(a), d * math.sin(a); H, b, w, t = h * r.uniform(.55, 1.15), r.uniform(.1, .6) * h, r.uniform(.0016, .0028), r.uniform(0, 6.283)
            cx, sx, bx, by = math.cos(t) * w, math.sin(t) * w, -math.sin(t) * b, math.cos(t) * b; i = len(v)
            for q, ww in ((0, 1), (.4, .9), (.75, .6)): v += [(x + bx * q * q - cx * ww, y + by * q * q - sx * ww, H * q), (x + bx * q * q + cx * ww, y + by * q * q + sx * ww, H * q)]
            v.append((x + bx, y + by, H * .97)); f += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 5, i + 4), (i + 4, i + 5, i + 6)]
        return k.add(f"blades{seed}", v, f, mat, True, coll)
    def grass_mat(k, name="grass", low="#40701C", high="#97C23E", stripes=0):
        if name in k.mats: return k.mats[name]
        m = k.mat(name, high, .5); n, l = m.node_tree.nodes, m.node_tree.links; b, out = n["Principled BSDF"], n["Material Output"]
        info, hue, tr, mx, geo, nz, ramp = (n.new("ShaderNode" + t) for t in ("ObjectInfo", "HueSaturation", "BsdfTranslucent", "MixShader", "NewGeometry", "TexNoise", "ValToRGB"))
        nz.inputs["Scale"].default_value = .8; l.new(geo.outputs["Position"], nz.inputs["Vector"]); l.new(nz.outputs["Fac"], ramp.inputs[0])
        ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .3, .7
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*rgb(low), 1), (*rgb(high), 1)
        mr = n.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = .7, 1.35
        l.new(info.outputs["Random"], mr.inputs["Value"]); l.new(mr.outputs[0], hue.inputs["Value"]); l.new(ramp.outputs[0], hue.inputs["Color"])
        if stripes:  # mown bands, `stripes` metres wide
            sx, w, sg, band, mul = (n.new("ShaderNode" + t) for t in ("SeparateXYZ", "Math", "Math", "MapRange", "Math")); w.operation, sg.operation, mul.operation = "MULTIPLY", "SINE", "MULTIPLY"; w.inputs[1].default_value = math.pi / stripes
            band.inputs["From Min"].default_value, band.inputs["From Max"].default_value, band.inputs["To Min"].default_value, band.inputs["To Max"].default_value = -.12, .12, .62, 1.25
            l.new(geo.outputs["Position"], sx.inputs[0]); l.new(sx.outputs["X"], w.inputs[0]); l.new(w.outputs[0], sg.inputs[0]); l.new(sg.outputs[0], band.inputs["Value"]); l.new(mr.outputs[0], mul.inputs[0]); l.new(band.outputs[0], mul.inputs[1]); l.new(mul.outputs[0], hue.inputs["Value"])
        l.new(hue.outputs[0], b.inputs["Base Color"]); l.new(hue.outputs[0], tr.inputs[0]); mx.inputs[0].default_value = .35
        l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); return m
    def lawn(k, x=None, y=None, density=300, height=.085, mat=None, seed=1, stripes=0):
        """Dense grass on top of the ground. Blades vanish wherever a cutter digs."""
        x, y = x or k.gx, y or k.gy; m = mat or k.grass_mat(f"grass{stripes}", stripes=stripes); c = bpy.data.collections.new("blades"); k.lib.children.link(c)
        for i in range(4): k._blades(c, seed * 10 + i, h=height, mat=m)
        p = k.add("lawn", [(x[0], y[0], .002), (x[1], y[0], .002), (x[1], y[1], .002), (x[0], y[1], .002)], [(0, 1, 2, 3)], k.mat("under", "#2C3B16", .95))
        k.scatter(p, c, density, (.7, 1.25), seed, avoid=k.cutters, keep=False); return p
    def scatter(k, surface, coll, density, scale=(.7, 1.3), seed=1, avoid=(), keep=True, tilt=.12):
        g = bpy.data.node_groups.new("scatter", "GeometryNodeTree"); n, l = g.nodes, g.links
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        i, o, dist, inst, info = n.new("NodeGroupInput"), n.new("NodeGroupOutput"), n.new("GeometryNodeDistributePointsOnFaces"), n.new("GeometryNodeInstanceOnPoints"), n.new("GeometryNodeCollectionInfo")
        dist.inputs["Density"].default_value, dist.inputs["Seed"].default_value = density, seed
        info.inputs["Collection"].default_value = coll; info.inputs["Separate Children"].default_value = True; info.inputs["Reset Children"].default_value = True
        rot, sc = n.new("FunctionNodeRandomValue"), n.new("FunctionNodeRandomValue"); rot.data_type = "FLOAT_VECTOR"
        rot.inputs[0].default_value, rot.inputs[1].default_value = (-tilt, -tilt, 0), (tilt, tilt, 6.283); sc.inputs[2].default_value, sc.inputs[3].default_value = scale
        l.new(i.outputs[0], dist.inputs[0]); pts = dist.outputs[0]
        for c in avoid:  # drop points that are inside a cutter
            ob, ray, pos, off, dot, both, dele = (n.new(t) for t in ("GeometryNodeObjectInfo", "GeometryNodeRaycast", "GeometryNodeInputPosition", "ShaderNodeVectorMath", "ShaderNodeSeparateXYZ", "FunctionNodeBooleanMath", "GeometryNodeDeleteGeometry"))
            ob.transform_space = "RELATIVE"; ob.inputs[0].default_value = c; off.inputs[1].default_value = (0, 0, -.03); cmp = n.new("FunctionNodeCompare"); cmp.inputs[1].default_value = 0
            l.new(ob.outputs["Geometry"], ray.inputs["Target Geometry"]); l.new(pos.outputs[0], off.inputs[0]); l.new(off.outputs[0], ray.inputs["Source Position"]); ray.inputs["Ray Direction"].default_value = (0, 0, 1)
            l.new(ray.outputs["Hit Normal"], dot.inputs[0]); l.new(dot.outputs["Z"], cmp.inputs[0]); l.new(ray.outputs["Is Hit"], both.inputs[0]); l.new(cmp.outputs[0], both.inputs[1])
            dele.domain = "POINT"; l.new(pts, dele.inputs[0]); l.new(both.outputs[0], dele.inputs[1]); pts = dele.outputs[0]
        l.new(pts, inst.inputs["Points"]); l.new(info.outputs[0], inst.inputs["Instance"]); inst.inputs["Pick Instance"].default_value = True
        l.new(rot.outputs[0], inst.inputs["Rotation"]); l.new(sc.outputs[1], inst.inputs["Scale"])
        if keep: j = n.new("GeometryNodeJoinGeometry"); l.new(i.outputs[0], j.inputs[0]); l.new(inst.outputs[0], j.inputs[0]); l.new(j.outputs[0], o.inputs[0])
        else: l.new(inst.outputs[0], o.inputs[0])
        md = surface.modifiers.new("scatter", "NODES"); md.node_group = g; return md
    def mound(k, loc, r=.55, h=.32, seed=3, mat=None):
        """Loose soil heap made of clods."""
        rr = random.Random(seed); mat = mat or k.tex("brown_mud_dry", .5, tint=(.42, .33, .28), spec=.08, sat=.45); c = bpy.data.collections.get("clods")
        if not c:
            c = bpy.data.collections.new("clods"); k.lib.children.link(c)
            for i in range(5): k.rock(.05, i, mat, c)
        prof = lambda q: h * (math.cos(min(1, q) * math.pi) + 1) / 2
        v, f, R, S = [(0, 0, h)], [], 12, 40
        for i in range(1, R + 1):
            for j in range(S): a = j / S * 6.283; q = i / R; v.append((r * q * math.cos(a), r * q * math.sin(a), prof(q) + rr.uniform(-.015, .015)))
        f += [(0, 1 + j, 1 + (j + 1) % S) for j in range(S)]
        for i in range(R - 1):
            for j in range(S): a, b = 1 + i * S + j, 1 + i * S + (j + 1) % S; f.append((a, a + S, b + S, b))
        o = k.add("mound", v, f, mat, True); k.scatter(o, c, 330, (.35, 1.15), seed, tilt=3); o.location = loc; return o
    def water(k, x, y, z=0, depth=1, color="#5FC9C0", waves=.25, scale=1.4, tint=.38):
        """Body of water: rippled top plus a see-through front face at y[0]. Move the object up or down to fill or drain."""
        def base(name):
            m = k.mats[name] = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.remove(n["Principled BSDF"])
            tr, body, mx = n.new("ShaderNodeBsdfTransparent"), n.new("ShaderNodeBsdfDiffuse"), n.new("ShaderNodeMixShader"); tr.inputs[0].default_value = (.72, .93, .92, 1); body.inputs[0].default_value = (*rgb(color), 1)
            mx.inputs[0].default_value = tint; l.new(tr.outputs[0], mx.inputs[1]); l.new(body.outputs[0], mx.inputs[2]); return m, n, l, tr, mx
        top, n, l, tr, mx = base(f"water{len(k.mats)}"); t, b, geo, gl, fr, m2, lp, m3, clear = (n.new("ShaderNode" + q) for q in ("TexNoise", "Bump", "NewGeometry", "BsdfGlossy", "Fresnel", "MixShader", "LightPath", "MixShader", "BsdfTransparent"))
        t.noise_dimensions = "4D"; t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = scale, 5, waves, .15; w = t.inputs["W"]
        w.default_value = 0; w.keyframe_insert("default_value", frame=1); w.default_value = 40; w.keyframe_insert("default_value", frame=1 + 80 * k.fps)
        for c in top.node_tree.animation_data.action.fcurves:
            for q in c.keyframe_points: q.interpolation = "LINEAR"
        gl.inputs["Roughness"].default_value = .03; fr.inputs[0].default_value = 1.33; clear.inputs[0].default_value = (.8, .96, .95, 1)
        l.new(geo.outputs["Position"], t.inputs["Vector"]); l.new(t.outputs["Fac"], b.inputs["Height"]); l.new(b.outputs[0], gl.inputs["Normal"]); l.new(b.outputs[0], fr.inputs["Normal"])
        l.new(fr.outputs[0], m2.inputs[0]); l.new(mx.outputs[0], m2.inputs[1]); l.new(gl.outputs[0], m2.inputs[2])
        l.new(lp.outputs["Is Shadow Ray"], m3.inputs[0]); l.new(m2.outputs[0], m3.inputs[1]); l.new(clear.outputs[0], m3.inputs[2]); l.new(m3.outputs[0], n["Material Output"].inputs[0])
        side, n2, l2, _, mx2 = base(f"waterside{len(k.mats)}"); l2.new(mx2.outputs[0], n2["Material Output"].inputs[0])
        (a, b1), (c, d), q = x, y, z - depth
        o = k.add("water", [(a, c, z), (b1, c, z), (b1, d, z), (a, d, z), (a, c, q), (b1, c, q)], [(0, 1, 2, 3), (4, 5, 1, 0)], top); o.data.materials.append(side); o.data.polygons[1].material_index = 1; return o

    # ---------- movement ----------
    def hide(k, o, t0=None, t1=None):
        """Visible only between t0 and t1 (children included)."""
        for q in [o, *o.children_recursive]:
            if q.name in {c.name for c in getattr(k, "cutters", [])}: continue
            if t0 is not None: q.hide_render = True; q.keyframe_insert("hide_render", frame=1); q.hide_render = False; q.keyframe_insert("hide_render", frame=round(k.f(t0)))
            if t1 is not None: q.hide_render = True; q.keyframe_insert("hide_render", frame=round(k.f(t1)))
    def drop(k, o, t, height=5, time=.32, dust=True, sound="thud", size=.6):
        """Signature entrance: falls in, lands ON the word at time t, small bounce, dust puff."""
        z = o.location.z; loc = lambda dz: (o.location.x, o.location.y, z + dz); k.hide(o, t - time)
        k.key(o, "location", t - time, loc(height), "QUAD", "EASE_IN"); k.key(o, "location", t, loc(0), "QUAD", "EASE_OUT")
        k.key(o, "location", t + .09, loc(.05 * size), "QUAD", "EASE_IN"); k.key(o, "location", t + .18, loc(0))
        if dust: k.dust(t, (o.location.x, o.location.y, z), size)
        if sound: k.sound(sound, t)
    def pop(k, o, t, time=.3, sound="pop"):
        s = tuple(o.scale); k.hide(o, t); k.key(o, "scale", t, tuple(v * .02 for v in s), "CUBIC", "EASE_OUT")
        k.key(o, "scale", t + time * .55, tuple(v * 1.12 for v in s)); k.key(o, "scale", t + time, s); 
        if sound: k.sound(sound, t)
    def move(k, o, keys, prop="location", interp="BEZIER"):
        for t, v in keys: k.key(o, prop, t, v, interp)
    def spin(k, o, t0, t1, turns, axis=2):
        r = list(o.rotation_euler); k.key(o, "rotation_euler", t0, tuple(r), "LINEAR"); r[axis] += turns * 6.28318; k.key(o, "rotation_euler", t1, tuple(r), "LINEAR")
    def highlight(k, o, t0, t1):
        """Flash an object solid yellow while its yellow caption word is spoken."""
        done = set()
        for q in [o, *o.children_recursive]:
            for sl in getattr(q, "material_slots", []):
                m = sl.material
                if not m or m.name in done: continue
                if m.users > 1: m = sl.material = m.copy()
                done.add(m.name); n, l = m.node_tree.nodes, m.node_tree.links; out = n["Material Output"]; src = out.inputs[0].links[0].from_socket
                y, mx = n.new("ShaderNodeBsdfPrincipled"), n.new("ShaderNodeMixShader"); y.inputs["Base Color"].default_value = (*YELLOW, 1); y.inputs["Roughness"].default_value = .5
                y.inputs["Emission Color"].default_value = (*YELLOW, 1); y.inputs["Emission Strength"].default_value = .25
                l.new(src, mx.inputs[1]); l.new(y.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0]); s = mx.inputs[0]
                for t, v in ((t0 - .1, 0), (t0, 1), (t1, 1), (t1 + .25, 0)): s.default_value = v; s.keyframe_insert("default_value", frame=k.f(t))
    def dust(k, t, loc, size=.6, color="#CDB9A0", n=12):
        m = k.mats.get("dust" + color)
        if not m:
            m = k.mats["dust" + color] = bpy.data.materials.new("dust"); m.use_nodes = True; nd, l = m.node_tree.nodes, m.node_tree.links; nd.remove(nd["Principled BSDF"])
            lw, inv, mul, info, tr, df, mx = (nd.new("ShaderNode" + x) for x in ("LayerWeight", "Math", "Math", "ObjectInfo", "BsdfTransparent", "BsdfDiffuse", "MixShader")); lw.inputs[0].default_value = .35
            inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; l.new(lw.outputs["Facing"], inv.inputs[1]); mul.operation = "MULTIPLY"; l.new(inv.outputs[0], mul.inputs[0]); l.new(info.outputs["Alpha"], mul.inputs[1])
            df.inputs[0].default_value = (*rgb(color), 1); l.new(mul.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(df.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], nd["Material Output"].inputs[0])
        for i in range(n):
            a = i / n * 6.283 + k.rng.uniform(-.2, .2); q = k.ball(.16 * size, loc, m); q.scale = (.3,) * 3; q.visible_shadow = False
            end = Vector(loc) + Vector((math.cos(a) * size * k.rng.uniform(.7, 1.4), math.sin(a) * size * k.rng.uniform(.5, 1), size * k.rng.uniform(.1, .55)))
            k.hide(q, t, t + .75); k.key(q, "location", t, tuple(loc), "EXPO", "EASE_OUT"); k.key(q, "location", t + .7, tuple(end)); k.key(q, "scale", t, (.3,) * 3, "EXPO", "EASE_OUT"); k.key(q, "scale", t + .7, (2.1,) * 3)
            k.key(q, "color", t, (1, 1, 1, .34), "LINEAR"); k.key(q, "color", t + .7, (1, 1, 1, 0))

    # ---------- camera ----------
    def _camera(k):
        c = bpy.data.cameras.new("cam"); k.cam = bpy.data.objects.new("cam", c); k.aim = bpy.data.objects.new("aim", None)
        for o in (k.cam, k.aim): k.s.collection.objects.link(o)
        q = k.cam.constraints.new("TRACK_TO"); q.target, q.track_axis, q.up_axis = k.aim, "TRACK_NEGATIVE_Z", "UP_Y"; c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.clip_end = 2000; k.s.camera = k.cam
    def shots(k, items):
        """[(t, position, look_at, lens_mm, how)] how = 'cut' | 'whip' (0.45 s blurred travel) | 'glide' (travels the whole time since the last shot).
        Every shot keeps creeping forward until the next one starts, so the frame is never frozen."""
        items = [(*i, "whip")[:5] for i in items]
        def put(t, p, a, lens, interp): k.key(k.cam, "location", t, p, interp, "EASE_IN_OUT"); k.key(k.aim, "location", t, a, interp, "EASE_IN_OUT"); k.key(k.cam.data, "lens", t, lens, interp, "EASE_IN_OUT")
        for i, (t, p, a, lens, how) in enumerate(items):
            nxt = items[i + 1] if i + 1 < len(items) else None
            if i == 0 or how == "cut": put(t, p, a, lens, "SINE")
            else: put(t + (.45 if how == "whip" else 0), p, a, lens, "SINE")
            if how == "whip" and i: k.sound("whoosh", t + .1, -4)
            if nxt and nxt[4] != "glide":
                drift = tuple(Vector(p).lerp(Vector(a), .06)); end = nxt[0] - (1 / k.fps if nxt[4] == "cut" else 0)
                put(end, drift, a, lens, "CONSTANT" if nxt[4] == "cut" else "QUART")
    def fly(k, items, orbit=6.0, push=.05, back=1.3):
        """The reference camera: one flight that never stops. Use this for every new short; `shots` is only for the first six.
        [(t, position, look_at, lens_mm, how, turn)]  how = 'sweep' (0.8 s curved travel) | 'whip' (0.4 s) | 'cut' | seconds of travel | (seconds, height) = over a wall: rise to that height first, cross, then drop.
        Between moves the camera keeps circling the subject (`orbit` degrees a second, already turning towards the next view) and moving in or out.
        turn (optional) = own degrees a second for that shot, minus for the other way. look_at may be a function of t, to fly along with a moving thing.
        In a short that loops (words.json has "end", see k.end) the last `back` seconds travel to the first view by themselves and arrive at its exact place and speed.
        It flies in an arc round the subject: check a frame in the middle of each travel for walls and ground."""
        S = []
        for it in items:
            t, p, a, lens, how, turn = (*it, *("sweep", None)[len(it) - 4:]) if len(it) < 6 else it
            aim = a if callable(a) else (lambda _, a=Vector(a): a); how, top = how if isinstance(how, tuple) else (how, None); T = {"sweep": .8, "whip": .4, "cut": 0}.get(how, how); o = Vector(p) - Vector(aim(t + T))
            S.append(dict(t=t, T=T, top=top, aim=aim, lens=lens, turn=turn, az=math.atan2(o.y, o.x), el=math.atan2(o.z, math.hypot(o.x, o.y)), r=o.length))
        S[0]["T"] = 0; wrap = lambda x: (x + math.pi) % (2 * math.pi) - math.pi; way = 1
        for a, b in zip(S, S[1:] + [None]):
            if b and b["T"] and abs(wrap(b["az"] - a["az"])) > .05: way = math.copysign(1, wrap(b["az"] - a["az"]))
            if a["turn"] is None: a["turn"] = way * orbit
            a["push"] = push if b and b["T"] and b["r"] > a["r"] * 1.15 else -push
        if k.end:
            s0 = S[0]; assert S[-1]["t"] + S[-1]["T"] <= k.end - back, "the last view starts too late for the travel back to the first one"
            S.append(dict(s0, t=k.end - back, T=back, top=None, aim=lambda t, a=s0["aim"]: a(t - k.end)))
        def place(c):
            az, el, r, a = c[:4]; return a + Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))) * r
        ease = lambda q: (lambda q: q * q * q * (q * (q * 6 - 15) + 10))(min(1, max(0, q)))
        def pose(s, t):
            h = t - s["t"] - s["T"]; lim = math.radians(40)
            return s["az"] + lim * math.tanh(math.radians(s["turn"]) * h / lim), s["el"], s["r"] * math.exp(.45 * math.tanh(s["push"] * h / .45)), Vector(s["aim"](t)), s["lens"]
        end = max(k.words[-1]["e"] + 1 if k.words else 0, S[-1]["t"] + 2); P, i = [], 0
        for f in range(1, math.ceil(k.f(end)) + 1):
            t = (f - 1) / k.fps
            while i + 1 < len(S) and t >= S[i + 1]["t"] - 1e-6: i += 1
            c = pose(S[i], t); s = S[i]; pos = None
            if i and s["T"] and t < s["t"] + s["T"]:
                q = (t - s["t"]) / s["T"]; e = ease(q); b = pose(S[i - 1], t)
                if s["top"] is not None:
                    A_, B_ = place(b), place(c); low, dive = A_.z < s["top"], B_.z < s["top"]; q0, q1 = .3 * low, 1 - .3 * dive; pos = A_.lerp(B_, ease((q - q0) / (q1 - q0)))
                    pos.z = max(A_.z, s["top"]) + (max(B_.z, s["top"]) - max(A_.z, s["top"])) * e
                    if low: pos.z = A_.z + (pos.z - A_.z) * ease(q / .5)
                    if dive: pos.z = B_.z + (pos.z - B_.z) * ease((1 - q) / .5)
                c = (b[0] + wrap(c[0] - b[0]) * e, b[1] + (c[1] - b[1]) * e, b[2] * (c[2] / b[2]) ** e, b[3].lerp(c[3], e), b[4] + (c[4] - b[4]) * e)
            P.append((f, i, pos or place(c), c[3], c[4]))
        def bake(o, path, rows):
            n = len(rows[0]); o.keyframe_insert(path, frame=1); act = o.animation_data.action
            curves = sorted((c for b in k.bags(act) if b.slot_handle == o.animation_data.action_slot.handle for c in b.fcurves if c.data_path == path), key=lambda c: c.array_index)
            for j in range(n):
                c = curves[j]; c.keyframe_points.clear(); c.keyframe_points.add(len(P))
                for m, (kp, row) in enumerate(zip(c.keyframe_points, rows)):
                    kp.co = (P[m][0], row[j]); last = m + 1 == len(P)
                    kp.interpolation = "CONSTANT" if not last and P[m + 1][1] != P[m][1] and S[P[m + 1][1]]["T"] == 0 else "LINEAR"
                c.update()
        bake(k.cam, "location", [q[2] for q in P]); bake(k.aim, "location", [q[3] for q in P]); bake(k.cam.data, "lens", [(q[4],) for q in P])
        for s in S[1:]:
            if 0 < s["T"] <= .8: k.sound("whoosh", s["t"] + .1, -4 if s["T"] < .5 else -8)
    def settle_cuts(k):
        """Move every jump (hard cut, CONSTANT key, change within .7 frame) into the gap between two frames, where the shutter is closed.
        Without this the frame at a cut is smeared, or shows the new set from the old camera. render.py calls it after build()."""
        n = 0
        for act in bpy.data.actions:
            for c in [c for b in k.bags(act) for c in b.fcurves]:
                if c.data_path in ("hide_render", "hide_viewport"): continue
                P = c.keyframe_points; X = [p.co.x for p in P]; new = X[:]
                for i in range(len(P) - 1):
                    if abs(P[i].co.y - P[i + 1].co.y) < 1e-6: continue
                    if P[i].interpolation == "CONSTANT": new[i + 1] = round(X[i + 1]) - .4
                    elif X[i + 1] - X[i] <= .7: new[i + 1] = round(X[i]) - .4; new[i] = new[i + 1] - .01
                for i in range(1, len(P)): new[i] = max(new[i], new[i - 1] + .002)
                for p, a, b in zip(P, X, new):
                    if a != b: p.co.x = b; p.handle_left.x += b - a; p.handle_right.x += b - a; n += 1
                c.update()
        return n
    def focus(k, target, fstop=2.0): d = k.cam.data.dof; d.use_dof, d.focus_object, d.aperture_fstop = True, target, fstop

    # ---------- the builder ----------
    def builder(k, loc=(0, 0, 0), rot=0, scale=1.0):
        """Original character: teal sweater, navy dungarees, white hard hat with an orange stripe, moustache. ~1.75 m, faces -Y."""
        skin, teal, navy, white, orange, hair, boot, black = (k.mat(*a) for a in (("skin", "#F0B592", .45), ("teal", "#1F8F8A", .8, 0, 0, 0, 0, .25, 160), ("navy", "#27407A", .85, 0, 0, 0, 0, .3, 220), ("hat", "#F4F3EE", .22, 0, 0, .6), ("stripe", "#FF6A13", .3), ("hair", "#7A3E1D", .6), ("boot", "#5B3A25", .5), ("eye", "#120F0E", .08)))
        J = {}
        def joint(n, p, parent=None): e = bpy.data.objects.new("j_" + n, None); k.s.collection.objects.link(e); e.location = p; e.parent = parent; J[n] = e; return e
        def put(o, j): o.parent = j; return o
        def limb(r0, r1, L, m, j, base=0):
            v, f, S, prof = [], [], 28, []
            for i in range(9): a = i / 8 * math.pi / 2; prof.append((r0 * math.sin(a), r0 * math.cos(a)))
            for i in range(9): a = i / 8 * math.pi / 2; prof.append((r1 * math.cos(a), -L - r1 * math.sin(a)))
            for r, z in prof: v += [(max(r, .0005) * math.cos(t / S * 6.2832), max(r, .0005) * math.sin(t / S * 6.2832), z + base) for t in range(S)]
            for a in range(len(prof) - 1): f += [(a * S + b, (a + 1) * S + b, (a + 1) * S + (b + 1) % S, a * S + (b + 1) % S) for b in range(S)]
            return put(k.add("limb", v, f, m, True), j)
        root = joint("root", loc); root.rotation_euler[2] = math.radians(rot); root.scale = (scale,) * 3; hips = joint("hips", (0, 0, .78), root); body = joint("body", (0, 0, .02), hips)
        t = put(k.ball(1, (0, 0, .27), teal, (.225, .165, .33)), body); put(k.ball(1, (0, 0, .0), navy, (.215, .17, .17)), hips); put(k.box((.25, .04, .24), (0, -.142, .2), navy, .03), body)
        for s in (-1, 1): put(k.tube([(s * .1, -.15, .3), (s * .11, -.13, .45), (s * .1, 0, .575), (s * .1, .13, .42), (s * .1, .16, .1)], .022, navy), body); put(k.ball(.018, (s * .1, -.17, .3), orange), body)
        head = joint("head", (0, 0, .6), body); put(k.cyl(.06, .12, (0, 0, .0), skin), head); put(k.ball(1, (0, 0, .2), skin, (.178, .17, .19)), head); put(k.ball(1, (0, .025, .225), hair, (.182, .165, .165)), head); put(k.ball(.03, (0, -.175, .185), skin), head)
        for s in (-1, 1):
            e = put(k.ball(1, (s * .062, -.156, .225), black, (.019, .012, .026)), head); put(k.ball(.0055, (s * .062 + .006, -.168, .235), white), head); put(k.ball(1, (s * .178, .0, .19), skin, (.022, .035, .045)), head)
            put(k.tube([(s * .035, -.163, .272), (s * .065, -.163, .283), (s * .095, -.15, .272)], .007, hair), head); put(k.ball(1, (s * .036, -.17, .147), hair, (.044, .022, .02)), head).rotation_euler[1] = s * .3
        hat = joint("hat", (0, 0, .285), head); v, f, S = [], [], 48
        for i in range(13): a = i / 12 * math.pi / 2; v += [(.2 * math.cos(a) * math.cos(b / S * 6.2832), .2 * math.cos(a) * math.sin(b / S * 6.2832), .165 * math.sin(a)) for b in range(S)]
        for a in range(12): f += [(a * S + b, a * S + (b + 1) % S, (a + 1) * S + (b + 1) % S, (a + 1) * S + b) for b in range(S)]
        put(k.add("shell", v, f, white, True), hat); br = put(k.ball(1, (0, -.03, 0), white, (.228, .25, .012)), hat)
        for x, m in ((0, orange), (-.062, white), (.062, white)): put(k.tube([(x, .205 * math.cos(q / 12 * math.pi), .012 + .165 * math.sin(q / 12 * math.pi)) for q in range(13)], .017 if m is orange else .012, m), hat)
        for s, n in ((-1, "R"), (1, "L")):
            sh = joint("arm" + n, (s * .215, 0, .47), body); limb(.082, .066, .23, teal, sh); el = joint("elbow" + n, (0, 0, -.24), sh); limb(.068, .054, .19, teal, el)
            put(k.cyl(.058, .035, (0, 0, -.215), teal, .012), el); put(k.ball(1, (0, 0, -.285), skin, (.05, .042, .062)), el); put(k.ball(1, (-s * .035, -.03, -.265), skin, (.018, .02, .036)), el)
            for q in range(4): put(k.ball(1, (0, -.03 + q * .02, -.337), skin, (.016, .012, .035)), el)
            lg = joint("leg" + n, (s * .105, 0, -.04), hips); limb(.108, .086, .3, navy, lg); kn = joint("knee" + n, (0, 0, -.32), lg); limb(.088, .078, .27, navy, kn); put(k.ball(1, (0, -.045, -.36), boot, (.078, .135, .062)), kn); put(k.box((.15, .27, .03), (0, -.045, -.4), k.mat("sole", "#2A211C", .8), .012), kn)
        k.pose(J, None, armR=(0, -9), armL=(0, 9)); return J
    def pose(k, J, t=None, time=.25, **p):
        """k.pose(J, t, armR=(swing, out), elbowR=bend, head=(nod, turn), body=(lean, turn), legL=.., kneeL=.., hips=(lean,turn))  degrees. t=None sets the rest pose."""
        for n, v in p.items():
            a, b = v if isinstance(v, tuple) else (v, 0); r = [math.radians(x) for x in (a, b)]; turn = n in ("head", "body", "hips"); e = (r[0], 0, r[1]) if turn else (r[0], r[1], 0); o = J[n]
            if t is None: o.rotation_euler = e
            else:
                if not (o.animation_data and o.animation_data.action): k.key(o, "rotation_euler", 0, tuple(o.rotation_euler))
                k.key(o, "rotation_euler", t, tuple(o.rotation_euler)); k.key(o, "rotation_euler", t + time, e)
    def walk(k, J, t0, t1, a, b, stride=.55):
        d = Vector(b) - Vector(a); J["root"].rotation_euler[2] = math.atan2(d.x, -d.y); k.move(J["root"], [(t0, a), (t1, b)], interp="LINEAR"); n = max(1, round(d.length / stride)); dt = (t1 - t0) / n
        for i in range(n):
            s = 1 if i % 2 else -1; k.pose(J, t0 + i * dt, dt * .95, legL=-28 * s, legR=28 * s, kneeL=20 if s > 0 else 5, kneeR=5 if s > 0 else 20, armL=(26 * s, 9), armR=(-26 * s, -9), elbowL=-22, elbowR=-22)
        k.pose(J, t1, .2, legL=0, legR=0, kneeL=0, kneeR=0, armL=(0, 9), armR=(0, -9), elbowL=0, elbowR=0)
