"""Shared helpers for the site's Blender scripts (the rabbit hole, its floating props, the drinks).

Run any of them headless:
    /Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup -P tools/blender/<name>.py -- [options]

How the models are made cheap enough for a phone:
  * colour comes from ONE image (models-src/atlas.png, painted by tools/atlas.py); every face is UV-mapped
    onto a named tile of it, so a whole stretch of the well is a single draw call;
  * light is baked by Cycles into vertex colours ("Col"), so the browser multiplies two things and does no
    lighting at all;
  * normals are not exported (nothing is lit at run time).

Blender conventions: Z up. The well's axis is Z and you fall towards -Z. `place(theta, r, z)` gives a local
frame on the wall: +X along the wall (increasing angle), +Y into the earth, +Z up, so "the front of a thing
on a shelf" is its -Y side.
"""
import bpy, bmesh, json, math, os, random, sys
from math import sin, cos, pi, radians
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(SITE, "models-src")
REGIONS = json.load(open(os.path.join(SRC, "atlas.json")))
PX = 1 / 2048


def args():
    """Options after the `--` on Blender's command line, as a dict: `--name value` or a bare `--flag`."""
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out, k = {}, 0
    while k < len(a):
        if a[k].startswith("--"):
            if k + 1 < len(a) and not a[k + 1].startswith("--"):
                out[a[k][2:]] = a[k + 1]; k += 2
            else:
                out[a[k][2:]] = True; k += 1
        else:
            k += 1
    return out


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def R(name, inset=2.0):
    """A tile of the atlas as (u0, v0, u1, v1), pulled in by `inset` pixels so neighbours never bleed in."""
    u0, v0, u1, v1 = REGIONS[name]
    i = inset * PX
    return (u0 + i, v0 + i, u1 - i, v1 - i)


def sub(rect, fu, fv, rng, au=None, av=None):
    """A window `fu` x `fv` (fractions) somewhere inside a tile, so each plank shows its own piece of grain."""
    u0, v0, u1, v1 = rect
    w, h = (u1 - u0) * min(fu, 1), (v1 - v0) * min(fv, 1)
    a = rng.random() if au is None else au
    b = rng.random() if av is None else av
    x, y = u0 + (u1 - u0 - w) * a, v0 + (v1 - v0 - h) * b
    return (x, y, x + w, y + h)


def part(rect, a0, a1, b0=0.0, b1=1.0):
    """The slice of a tile between fractions a0..a1 across and b0..b1 up."""
    u0, v0, u1, v1 = rect
    return (u0 + (u1 - u0) * a0, v0 + (v1 - v0) * b0, u0 + (u1 - u0) * a1, v0 + (v1 - v0) * b1)


def dot(name):
    """The middle of a colour swatch, as a rect with no size: every corner of a face gets the same colour."""
    u0, v0, u1, v1 = REGIONS[name]
    u, v = (u0 + u1) / 2, (v0 + v1) / 2
    return (u, v, u, v)


def place(theta, r, z, yaw=0.0, lean=0.0):
    """Local frame on the wall of the well (see the module comment). yaw turns about local Z, lean about local Y."""
    c, s = cos(theta), sin(theta)
    m = Matrix(((s, c, 0, r * c), (-c, s, 0, r * s), (0, 0, 1, z), (0, 0, 0, 1)))   # X = (s,-c,0): to the right, seen from the axis
    if yaw: m = m @ Matrix.Rotation(yaw, 4, 'Z')
    if lean: m = m @ Matrix.Rotation(lean, 4, 'Y')
    return m


class Mesh:
    """A bmesh with atlas UVs and two per-face marks: `emit` (glows by itself) and `flat` (keep its baked light even)."""

    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new("UVMap")
        self.emit = self.bm.faces.layers.float.new("emit")

    # ---- single faces
    def face(self, pts, rect, turn=0, emit=0.0, uvs=None):
        """One polygon. pts go anticlockwise seen from outside; a 4-gon takes the rect's corners in the same order
        (bottom-left first), turned by `turn` quarter turns."""
        vs = [self.bm.verts.new(p) for p in pts]
        try:
            f = self.bm.faces.new(vs)
        except ValueError:
            return None
        u0, v0, u1, v1 = rect
        corners = uvs or [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        if len(vs) == 4 or uvs:
            for k, loop in enumerate(f.loops): loop[self.uv].uv = corners[(k + turn) % len(corners)]
        else:
            for loop in f.loops: loop[self.uv].uv = ((u0 + u1) / 2, (v0 + v1) / 2)
        f[self.emit] = emit
        return f

    def box(self, M, h, faces, turn=None, emit=0.0):
        """A box with half-sizes h=(hx,hy,hz) in the frame M. faces: {'+x': rect, '-y': rect, ...}; a side left out
        is not built (hidden sides cost triangles and bake time). turn: {'-y': quarter turns} for the texture."""
        hx, hy, hz = h
        axes = {'+x': (Vector((1, 0, 0)), hx), '-x': (Vector((-1, 0, 0)), hx), '+y': (Vector((0, 1, 0)), hy),
                '-y': (Vector((0, -1, 0)), hy), '+z': (Vector((0, 0, 1)), hz), '-z': (Vector((0, 0, -1)), hz)}
        size = Vector((hx, hy, hz))
        for key, rect in faces.items():
            if rect is None: continue
            n, _ = axes[key]
            up = Vector((0, 1, 0)) if abs(n.z) > 0.5 else Vector((0, 0, 1))
            right = up.cross(n)
            c = Vector((n.x * hx, n.y * hy, n.z * hz))
            r = Vector((right.x * hx, right.y * hy, right.z * hz)); u = Vector((up.x * hx, up.y * hy, up.z * hz))
            pts = [M @ (c - r - u), M @ (c + r - u), M @ (c + r + u), M @ (c - r + u)]
            self.face(pts, rect, (turn or {}).get(key, 0), emit)

    # ---- curved pieces
    def arc(self, t0, t1, r0, r1, z0, z1, seg, top=None, inner=None, outer=None, ends=None, tile=1.0, rows=1):
        """A slab bent round the well: from angle t0 to t1, radius r0 (towards the axis) to r1, height z0 to z1.
        Each side takes a rect or None. The texture's long side follows the bend; `tile` repeats it along the bend.
        There is no underside: the fall only ever looks down. `rows` splits the upright faces for the baked light."""
        def P(t, r, z): return Vector((r * cos(t), r * sin(t), z))
        def span(rect, fa, fb):
            u0, v0, u1, v1 = rect
            return u0 + (u1 - u0) * fa, u0 + (u1 - u0) * fb, v0, v1
        for k in range(seg):
            a, b = t0 + (t1 - t0) * k / seg, t0 + (t1 - t0) * (k + 1) / seg
            fa = (k / seg * tile) % 1.0
            fb = fa + tile / seg
            if fb > 1.0: fa, fb = 1.0 - tile / seg, 1.0
            if top:
                ua, ub, v0, v1 = span(top, fa, fb)
                self.face([P(a, r0, z1), P(a, r1, z1), P(b, r1, z1), P(b, r0, z1)], top, uvs=[(ua, v0), (ua, v1), (ub, v1), (ub, v0)])
            for q in range(rows):
                za, zb = z0 + (z1 - z0) * q / rows, z0 + (z1 - z0) * (q + 1) / rows
                if inner:      # seen from the axis, larger angles are to the left
                    ua, ub, v0, v1 = span(inner, fa, fb)
                    va, vb = v0 + (v1 - v0) * q / rows, v0 + (v1 - v0) * (q + 1) / rows
                    self.face([P(b, r0, za), P(a, r0, za), P(a, r0, zb), P(b, r0, zb)], inner, uvs=[(ub, va), (ua, va), (ua, vb), (ub, vb)])
                if outer:
                    ua, ub, v0, v1 = span(outer, fa, fb)
                    va, vb = v0 + (v1 - v0) * q / rows, v0 + (v1 - v0) * (q + 1) / rows
                    self.face([P(a, r1, za), P(b, r1, za), P(b, r1, zb), P(a, r1, zb)], outer, uvs=[(ua, va), (ub, va), (ub, vb), (ua, vb)])
        if ends:
            self.face([P(t0, r0, z0), P(t0, r1, z0), P(t0, r1, z1), P(t0, r0, z1)], ends)
            self.face([P(t1, r1, z0), P(t1, r0, z0), P(t1, r0, z1), P(t1, r1, z1)], ends)

    def lathe(self, M, profile, seg, paint, cap_top=None, cap_bottom=None, emit=0.0, squash=1.0):
        """Turn a profile [(radius, z)] (bottom to top) round local Z. paint(k, a0, a1) -> rect for the band k
        between angles a0..a1 (radians, 0 = the front, -Y); return None to leave that face out."""
        n = len(profile)
        rows = []
        for (r, z) in profile:
            rows.append([self.bm.verts.new(M @ Vector((sin(2 * pi * j / seg) * r, -cos(2 * pi * j / seg) * r * squash, z))) for j in range(seg)])
        for k in range(n - 1):
            for j in range(seg):
                a0, a1 = 2 * pi * j / seg, 2 * pi * (j + 1) / seg
                rect = paint(k, a0, a1)
                if rect is None: continue
                j1 = (j + 1) % seg
                try:
                    f = self.bm.faces.new((rows[k][j], rows[k][j1], rows[k + 1][j1], rows[k + 1][j]))
                except ValueError:
                    continue
                u0, v0, u1, v1 = rect
                for loop, uvc in zip(f.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]): loop[self.uv].uv = uvc
                f[self.emit] = emit
                f.smooth = seg >= 6            # round things take their light smoothly; a four-sided roof stays faceted
        for cap, row, flip in ((cap_top, rows[-1], False), (cap_bottom, rows[0], True)):
            if cap is None: continue
            vs = row[::-1] if flip else row
            try:
                f = self.bm.faces.new(vs)
            except ValueError:
                continue
            u, v = (cap[0] + cap[2]) / 2, (cap[1] + cap[3]) / 2
            ru, rv = (cap[2] - cap[0]) / 2, (cap[3] - cap[1]) / 2
            for q, loop in enumerate(f.loops):
                a = 2 * pi * q / len(vs)
                loop[self.uv].uv = (u + sin(a) * ru * (-1 if flip else 1), v - cos(a) * rv)
            f[self.emit] = emit

    def tube(self, pts, radii, seg, rect, emit=0.0, cap=True):
        """A tube through pts (Vectors) with a radius at each. The texture runs along it and turns back on itself
        at every ring, so a short tile covers any length without a seam."""
        rings = []
        prev_n = None
        for i, p in enumerate(pts):
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            n = d.orthogonal().normalized() if prev_n is None else (prev_n - d * prev_n.dot(d)).normalized()
            b = d.cross(n); prev_n = n
            rings.append([self.bm.verts.new(p + (n * cos(2 * pi * j / seg) + b * sin(2 * pi * j / seg)) * radii[i]) for j in range(seg)])
        u0, v0, u1, v1 = rect
        for i in range(len(rings) - 1):
            va, vb = (v0, v1) if i % 2 == 0 else (v1, v0)
            for j in range(seg):
                j1 = (j + 1) % seg
                try:
                    f = self.bm.faces.new((rings[i][j], rings[i][j1], rings[i + 1][j1], rings[i + 1][j]))
                except ValueError:
                    continue
                ua, ub = u0 + (u1 - u0) * j / seg, u0 + (u1 - u0) * (j + 1) / seg
                for loop, uvc in zip(f.loops, [(ua, va), (ub, va), (ub, vb), (ua, vb)]): loop[self.uv].uv = uvc
                f[self.emit] = emit
                f.smooth = True
        if cap:
            for ring, flip in ((rings[0], True), (rings[-1], False)):
                try:
                    f = self.bm.faces.new(ring[::-1] if flip else ring)
                    for loop in f.loops: loop[self.uv].uv = ((u0 + u1) / 2, (v0 + v1) / 2)
                    f[self.emit] = emit
                except ValueError:
                    pass

    def to_object(self, name, mat, smooth=False):
        me = bpy.data.meshes.new(name)
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=1e-5)
        self.bm.to_mesh(me)
        self.bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        me.materials.append(mat)
        if smooth:
            for p in me.polygons: p.use_smooth = True
        return ob


# ---------------------------------------------------------------- materials, light, export

def image_material(name, path, rough=0.75, emit_layer=None):
    """Colour from an image; used both for the preview renders and so bounced light picks up the right colours."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emit_layer:                       # faces marked `emit` glow in the preview renders...
        at = nodes.new("ShaderNodeAttribute"); at.attribute_name = emit_layer; at.attribute_type = 'GEOMETRY'
        links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        links.new(at.outputs["Fac"], b.inputs["Emission Strength"])
        # ...and let light through: a lamp sits inside its own glass, a candle's light inside its flame
        lp = nodes.new("ShaderNodeLightPath"); mul = nodes.new("ShaderNodeMath"); mul.operation = 'MULTIPLY'
        links.new(at.outputs["Fac"], mul.inputs[0]); links.new(lp.outputs["Is Shadow Ray"], mul.inputs[1])
        tr = nodes.new("ShaderNodeBsdfTransparent"); mix = nodes.new("ShaderNodeMixShader")
        out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
        links.new(mul.outputs[0], mix.inputs[0]); links.new(b.outputs[0], mix.inputs[1]); links.new(tr.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs["Surface"])
    return m, tex


def cycles(samples=96, gpu=True):
    scn = bpy.context.scene
    scn.render.engine = 'CYCLES'
    scn.cycles.samples = samples
    scn.cycles.use_denoising = True
    if gpu:
        try:
            prefs = bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type = 'METAL'
            prefs.get_devices()
            for d in prefs.devices: d.use = True
            scn.cycles.device = 'GPU'
        except Exception as e:
            print("no GPU for Cycles, using the CPU:", e)
    scn.view_settings.view_transform = 'Standard'
    return scn


RANGE = 2.0      # baked light runs 0..RANGE and is stored as sqrt(light / RANGE); the site squares it again


def bake_light(ob, samples=128, exposure=1.0, floor=0.0, emit_value=1.6, smooth=1):
    """Bake the light arriving at `ob` (direct and bounced, without the surface's own colour) into the vertex
    colour layer "Col", then mark the glowing faces. Stored as sqrt(light * exposure / RANGE): see RANGE."""
    import numpy as np
    scn = bpy.context.scene
    me = ob.data
    col = me.color_attributes.get("Col") or me.color_attributes.new("Col", 'FLOAT_COLOR', 'CORNER')
    me.color_attributes.active_color = col
    me.color_attributes.render_color_index = me.color_attributes.find("Col")
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    scn.cycles.samples = samples
    scn.render.bake.target = 'VERTEX_COLORS'
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'})
    n = len(me.loops)
    c = np.zeros(n * 4, np.float32); col.data.foreach_get("color", c); c = c.reshape(n, 4)
    rgb = c[:, :3]
    rgb[~np.isfinite(rgb)] = 0
    # per-corner baking is noisy: average the corners that meet at a vertex AND belong to faces facing the same way
    if smooth:
        vi = np.zeros(n, np.int32); me.loops.foreach_get("vertex_index", vi)
        nor = np.zeros(n * 3, np.float32); me.corner_normals.foreach_get("vector", nor); nor = nor.reshape(n, 3)
        key = vi.astype(np.int64) * 64 + ((np.round(nor[:, 0] * 1.49) + 2) * 16 + (np.round(nor[:, 1] * 1.49) + 2) * 4 + (np.round(nor[:, 2] * 1.49) + 2)).astype(np.int64)
        uniq, inv = np.unique(key, return_inverse=True)
        acc = np.zeros((len(uniq), 3)); cnt = np.zeros(len(uniq))
        np.add.at(acc, inv, rgb); np.add.at(cnt, inv, 1)
        rgb = (acc / cnt[:, None])[inv]
    rgb = np.clip(rgb * exposure + floor, 0, RANGE)
    mean, p50, p99 = float(rgb.mean()), float(np.percentile(rgb, 50)), float(np.percentile(rgb, 99))
    em = np.zeros(len(me.polygons), np.float32)
    if "emit" in me.attributes: me.attributes["emit"].data.foreach_get("value", em)
    ls = np.zeros(len(me.polygons), np.int32); lt = np.zeros(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt)
    for p in np.nonzero(em > 0)[0]:
        rgb[ls[p]:ls[p] + lt[p]] = np.clip(em[p] * emit_value, 0, RANGE)
    c[:, :3] = np.sqrt(rgb / RANGE); c[:, 3] = 1
    col.data.foreach_set("color", c.ravel())
    return mean, p50, p99


def baked_material(name, path, fog=(0.012, 0.008, 0.006), density=0.0):
    """What the site draws: texture x baked light, nothing else. Fog as in the site: exp(-(distance * density)^2)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    for nd in list(nodes): nodes.remove(nd)
    out = nodes.new("ShaderNodeOutputMaterial"); em = nodes.new("ShaderNodeEmission")
    tex = nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(path, check_existing=True)
    at = nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"; at.attribute_type = 'GEOMETRY'
    sq = nodes.new("ShaderNodeVectorMath"); sq.operation = 'MULTIPLY'
    links.new(at.outputs["Color"], sq.inputs[0]); links.new(at.outputs["Color"], sq.inputs[1])
    k = nodes.new("ShaderNodeVectorMath"); k.operation = 'SCALE'; k.inputs["Scale"].default_value = RANGE
    links.new(sq.outputs["Vector"], k.inputs[0])
    mul = nodes.new("ShaderNodeVectorMath"); mul.operation = 'MULTIPLY'
    links.new(tex.outputs["Color"], mul.inputs[0]); links.new(k.outputs["Vector"], mul.inputs[1])
    last = mul.outputs["Vector"]
    if density:
        cam = nodes.new("ShaderNodeCameraData")
        a = nodes.new("ShaderNodeMath"); a.operation = 'MULTIPLY'; a.inputs[1].default_value = density
        links.new(cam.outputs["View Distance"], a.inputs[0])
        b = nodes.new("ShaderNodeMath"); b.operation = 'MULTIPLY'; links.new(a.outputs[0], b.inputs[0]); links.new(a.outputs[0], b.inputs[1])
        e = nodes.new("ShaderNodeMath"); e.operation = 'MULTIPLY'; e.inputs[1].default_value = -1.0; links.new(b.outputs[0], e.inputs[0])
        ex = nodes.new("ShaderNodeMath"); ex.operation = 'EXPONENT'; links.new(e.outputs[0], ex.inputs[0])
        mix = nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*fog, 1); links.new(last, mix.inputs["B"]); links.new(ex.outputs[0], mix.inputs["Factor"])
        last = mix.outputs["Result"]
    links.new(last, em.inputs["Color"]); links.new(em.outputs[0], out.inputs["Surface"])
    return m


def export_glb(path, objects=None):
    """Geometry, UVs and the baked colours only: no normals (nothing is lit in the browser) and no images
    (the site loads the atlas itself, at the size that suits the device)."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in (objects or [o for o in bpy.data.objects if o.type == 'MESH']): o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_animations=False, export_normals=False, export_tangents=False, export_materials='EXPORT',
                              export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False,
                              export_cameras=False, export_lights=False)
    print("EXPORTED", path, os.path.getsize(path) // 1024, "KB")


def render(path, cam_loc, look_at, fov=72, size=(960, 600), samples=48, exposure=0.0, roll=0.0):
    scn = bpy.context.scene
    cam = bpy.data.objects.get("PreviewCam")
    if cam is None:
        cam = bpy.data.objects.new("PreviewCam", bpy.data.cameras.new("PreviewCam"))
        scn.collection.objects.link(cam)
    cam.location = Vector(cam_loc)
    d = Vector(look_at) - Vector(cam_loc)
    q = d.to_track_quat('-Z', 'Y')
    if roll: q = q @ Matrix.Rotation(roll, 4, 'Z').to_quaternion()
    cam.rotation_euler = q.to_euler()
    cam.data.sensor_fit = 'VERTICAL'
    cam.data.angle = radians(fov)
    cam.data.clip_start, cam.data.clip_end = 0.05, 400
    scn.camera = cam
    scn.render.resolution_x, scn.render.resolution_y = size
    scn.render.resolution_percentage = 100
    scn.cycles.samples = samples
    scn.view_settings.exposure = exposure
    scn.render.image_settings.file_format = 'JPEG'
    scn.render.image_settings.quality = 88
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("RENDERED", path)


def point_light(loc, watts, colour, soft=0.15, falloff='Linear'):
    """A point light whose reach is gentler than nature's: 'Linear' falls off as 1/d, so a lantern lights the
    far wall too. `watts` is what it would be at one unit away."""
    d = bpy.data.lights.new("lamp", 'POINT')
    d.energy = watts; d.color = colour; d.shadow_soft_size = soft
    if falloff != 'Quadratic':
        d.use_nodes = True
        nt = d.node_tree
        em = next(n for n in nt.nodes if n.type == 'EMISSION')
        fo = nt.nodes.new("ShaderNodeLightFalloff")
        fo.inputs["Strength"].default_value = 1.0
        nt.links.new(fo.outputs[falloff], em.inputs["Strength"])
    o = bpy.data.objects.new("lamp", d); o.location = loc
    bpy.context.scene.collection.objects.link(o)
    return o
