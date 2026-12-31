"""Shared helpers for the Cycles scenes."""
import bpy, math, sys, os
import numpy as np
from mathutils import Vector

ARGS = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)


def fresh(width, height, samples, transparent=False, look="AgX - Medium High Contrast", exposure=0.0):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"
    p.get_devices()
    for d in p.devices:
        d.use = d.type == "OPTIX"
    s.cycles.device = "GPU"
    s.cycles.samples = int(ARGS.get("spp", samples))
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    s.cycles.denoiser = "OPTIX" if ARGS.get("dn") == "optix" else "OPENIMAGEDENOISE"
    s.cycles.denoising_use_gpu = True
    s.cycles.max_bounces = 8
    s.render.use_persistent_data = True
    k = float(ARGS.get("k", 1))
    s.render.resolution_x, s.render.resolution_y = int(width * k), int(height * k)
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = look
    s.view_settings.exposure = exposure
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    return s


def world(color, strength=1.0):
    b = bpy.context.scene.world.node_tree.nodes["Background"]
    b.inputs[0].default_value = (*rgb(color), 1)
    b.inputs[1].default_value = strength


def rgb(h):
    if not isinstance(h, str):
        return tuple(h)
    h = h.lstrip("#")
    h = "".join(x * 2 for x in h) if len(h) == 3 else h
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color="#808080", rough=0.5, metal=0.0, coat=0.0, trans=0.0, sub=0.0, emit=None, power=0.0, ior=1.45, sheen=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Subsurface Weight"].default_value = sub
    b.inputs["Subsurface Radius"].default_value = (0.1, 0.04, 0.02)
    b.inputs["IOR"].default_value = ior
    b.inputs["Sheen Weight"].default_value = sheen
    if emit:
        b.inputs["Emission Color"].default_value = (*rgb(emit), 1)
        b.inputs["Emission Strength"].default_value = power
    return m


def bsdf(m):
    return m.node_tree.nodes["Principled BSDF"]


def node(m, kind, **kw):
    n = m.node_tree.nodes.new(kind)
    for k, v in kw.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def link(m, a, b):
    m.node_tree.links.new(a, b)


def noise_bump(m, scale=20, strength=0.2, detail=6, dist=0.02, stretch=None):
    n = node(m, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    t = node(m, "ShaderNodeTexCoord")
    if stretch:
        mp = node(m, "ShaderNodeMapping")
        mp.inputs["Scale"].default_value = stretch
        link(m, t.outputs["Object"], mp.inputs[0])
        link(m, mp.outputs[0], n.inputs["Vector"])
    else:
        link(m, t.outputs["Object"], n.inputs["Vector"])
    b = node(m, "ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = dist
    link(m, n.outputs[0], b.inputs["Height"])
    link(m, b.outputs[0], bsdf(m).inputs["Normal"])
    return n


def ramp(m, fac, stops):
    r = node(m, "ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for x, (pos, col) in zip(e, stops):
        x.position = pos
        x.color = (*rgb(col), 1)
    link(m, fac, r.inputs[0])
    return r


def mesh(name, verts, faces, m=None, smooth=True):
    d = bpy.data.meshes.new(name)
    if isinstance(verts, np.ndarray):
        n, f = len(verts), np.asarray(faces, dtype=np.int32)
        d.vertices.add(n)
        d.vertices.foreach_set("co", verts.astype(np.float32).ravel())
        q = f.shape[1]
        d.loops.add(f.size)
        d.loops.foreach_set("vertex_index", f.ravel())
        d.polygons.add(len(f))
        d.polygons.foreach_set("loop_start", np.arange(0, f.size, q, dtype=np.int32))
        d.update(calc_edges=True)
        d.validate()
    else:
        d.from_pydata(verts, [], faces)
    if smooth:
        d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), dtype=bool))
    o = bpy.data.objects.new(name, d)
    bpy.context.collection.objects.link(o)
    if m:
        d.materials.append(m)
    return o


def lathe(name, profile, m, seg=64):
    """profile: list of (radius, z)."""
    p = np.array(profile, float)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = np.stack([np.outer(p[:, 0], np.cos(a)), np.outer(p[:, 0], np.sin(a)), np.repeat(p[:, 1:2], seg, 1)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(seg), indexing="ij")
    k = (j + 1) % seg
    f = np.stack([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j], -1).reshape(-1, 4)
    return mesh(name, v, f, m)


def box(name, size, at, m, bevel=0.02, rot=(0, 0, 0), seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, seg
        b.limit_method = "NONE"
    if m:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    n = o.modifiers.new("n", "WEIGHTED_NORMAL")
    n.keep_sharp = True
    return o


def cyl(name, r, h, at, m, rot=(0, 0, 0), bevel=0.0, seg=96):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=at, rotation=rot, vertices=seg)
    o = bpy.context.object
    o.name = name
    if m:
        o.data.materials.append(m)
    if bevel:
        b = o.modifiers.new("b", "BEVEL")
        b.width, b.segments = bevel, 3
        b.limit_method = "ANGLE"
    for p in o.data.polygons:
        p.use_smooth = len(p.vertices) == 4
    return o


def ball(name, r, at, m, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=at, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.name = name
    if m:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def torus(name, R, r, at, m, rot=(0, 0, 0), a=160, b=32):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, location=at, rotation=rot, major_segments=a, minor_segments=b)
    o = bpy.context.object
    o.name = name
    if m:
        o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def area(at, to, size, power, color="#ffffff", size_y=None, spread=180):
    d = bpy.data.lights.new("a", "AREA")
    d.energy, d.color, d.size = power, rgb(color), size
    d.spread = math.radians(spread)
    if size_y:
        d.shape, d.size_y = "RECTANGLE", size_y
    o = bpy.data.objects.new("a", d)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def camera(at, to, lens=50, ortho=None, fstop=None, focus=None):
    c = bpy.data.cameras.new("c")
    o = bpy.data.objects.new("c", c)
    bpy.context.collection.objects.link(o)
    o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    c.lens = lens
    c.clip_end = 5000
    if ortho:
        c.type, c.ortho_scale = "ORTHO", ortho
    if fstop:
        c.dof.use_dof = True
        c.dof.aperture_fstop = fstop
        c.dof.focus_distance = focus or (Vector(to) - Vector(at)).length
    bpy.context.scene.camera = o
    return o


def render(path):
    s = bpy.context.scene
    s.render.filepath = os.path.join(OUT, path)
    bpy.ops.render.render(write_still=True)
    print("saved", path, flush=True)


def project(points):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    bpy.context.view_layer.update()
    r = [world_to_camera_view(s, s.camera, Vector(p)) for p in points]
    return [(q.x, 1 - q.y, q.z) for q in r]
