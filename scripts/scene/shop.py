"""OrderTuner: groceries hang in the air, then fall into a crate. python shop.py mode=still|seq [k=0.5] [f=1,40] [tall=1]"""
from kit import *
import random

mode = ARGS.get("mode", "still")
tall = ARGS.get("tall") == "1"
s = fresh(*((900, 1500) if tall else (1920, 1080)), 96, transparent=True, look="AgX - Punchy")
s.cycles.max_bounces = 7
world("#fff4e6", 0.55)
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
s.view_settings.exposure = -0.75
random.seed(11)
TAU = math.pi * 2


def grid(fn, a, b, m, name, close_a=True):
    """A closed surface from fn(u, v), u around and v along, both 0..1."""
    vs = [fn(i / a, j / (b - 1)) for j in range(b) for i in range(a)]
    fs = [(j * a + i, j * a + (i + 1) % a, (j + 1) * a + (i + 1) % a, (j + 1) * a + i) for j in range(b - 1) for i in range(a)]
    return mesh(name, vs, fs, m)


def join(objs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    return o


# materials
red = mat("tomato", "#d3160c", rough=0.16, coat=0.7, sub=0.12)
leaf = mat("leaf", "#2f6b1c", rough=0.5)
chilli_m = mat("chilli", "#2f8f1a", rough=0.18, coat=0.7, sub=0.08)
hot_m = mat("hot", "#c40d10", rough=0.18, coat=0.8, sub=0.08)
lemon_m = mat("lemon", "#ffdf00", rough=0.32, coat=0.35, sub=0.03)
noise_bump(lemon_m, 14, 0.35, 3, 0.02)
potato_m = mat("potato", "#b98a50", rough=0.7)
pn = noise_bump(potato_m, 5, 0.5, 9, 0.04)
pr = ramp(potato_m, pn.outputs[0], [(0.32, "#7a5226"), (0.45, "#bd8d52"), (0.7, "#d6aa6c")])
link(potato_m, pr.outputs[0], bsdf(potato_m).inputs["Base Color"])
onion_m = mat("onion", "#8e1f4d", rough=0.22, coat=0.6, sub=0.08)
oc = node(onion_m, "ShaderNodeTexCoord")
osp = node(onion_m, "ShaderNodeSeparateXYZ")
link(onion_m, oc.outputs["Object"], osp.inputs[0])
oa = node(onion_m, "ShaderNodeMath", operation="ARCTAN2")
link(onion_m, osp.outputs[1], oa.inputs[0])
link(onion_m, osp.outputs[0], oa.inputs[1])
ocomb = node(onion_m, "ShaderNodeCombineXYZ")
link(onion_m, oa.outputs[0], ocomb.inputs[0])
osz = node(onion_m, "ShaderNodeMath", operation="MULTIPLY")
link(onion_m, osp.outputs[2], osz.inputs[0])
osz.inputs[1].default_value = 0.25
link(onion_m, osz.outputs[0], ocomb.inputs[2])
on = node(onion_m, "ShaderNodeTexNoise")
on.inputs["Scale"].default_value, on.inputs["Detail"].default_value = 9, 5
link(onion_m, ocomb.outputs[0], on.inputs["Vector"])
orr = ramp(onion_m, on.outputs[0], [(0.32, "#5f1036"), (0.5, "#a32a5e"), (0.68, "#d77a9a")])
link(onion_m, orr.outputs[0], bsdf(onion_m).inputs["Base Color"])
straw = mat("straw", "#c9a064", rough=0.8)
banana_m = mat("banana", "#f6c416", rough=0.42, coat=0.2, sub=0.1)
tip_m = mat("tip", "#3a2a12", rough=0.8)
milk_m = mat("milk", "#f7f6f1", rough=0.28, coat=0.5)
blue_m = mat("blue", "#1450d2", rough=0.28, coat=0.5)
egg_m = mat("egg", "#e8b98c", rough=0.5, sub=0.15)


def tomato():
    k = random.uniform(0.92, 1.08)

    def f(u, v):
        a, b = u * TAU, v * math.pi
        lobes = 1 + 0.045 * math.cos(5 * a + 0.6) * math.sin(b) + 0.02 * math.cos(3 * a)
        dip = 1 - 0.30 * math.exp(-((b / 0.42) ** 2)) - 0.1 * math.exp(-(((math.pi - b) / 0.35) ** 2))
        r = 0.62 * k * lobes
        return (r * math.sin(b) * math.cos(a), r * math.sin(b) * math.sin(a), 0.80 * r * math.cos(b) * dip)
    o = grid(f, 72, 40, red, "tomato")
    parts = [o]
    for i in range(5):
        a = i / 5 * TAU + 0.2
        n = 9
        vs = []
        for j in range(n):
            t = j / (n - 1)
            w = 0.075 * math.sin(math.pi * min(1, t * 0.86 + 0.14)) * k
            d = 0.40 * t * k
            z = (0.35 + 0.08 * math.sin(t * 2.4) - 0.02 * t) * k + 0.012
            for sd in (-1, 1):
                vs.append((d * math.cos(a) - sd * w * math.sin(a), d * math.sin(a) + sd * w * math.cos(a), z))
        parts.append(mesh("sepal", vs, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(n - 1)], leaf))
    parts.append(cyl("stem", 0.03, 0.18, (0, 0, 0.45 * k), leaf, (0.2, 0.1, 0), seg=16))
    return join(parts, "tomato"), 0.56


def onion():
    k = random.uniform(0.9, 1.05)
    p = [(0, -0.46), (0.06, -0.47), (0.24, -0.40), (0.46, -0.22), (0.56, 0.0), (0.50, 0.22), (0.33, 0.40), (0.15, 0.53), (0.075, 0.68), (0.06, 0.84), (0.03, 0.88), (0, 0.88)]
    q = np.array(p)
    t = np.linspace(0, len(p) - 1, 70)
    prof = np.stack([np.interp(t, range(len(p)), q[:, 0]), np.interp(t, range(len(p)), q[:, 1])], 1)
    ker = np.ones(7) / 7
    sm = np.stack([np.convolve(np.pad(prof[:, c], 3, "edge"), ker, "valid") for c in (0, 1)], 1)
    sm[0, 0] = sm[-1, 0] = 0
    o = lathe("onion", sm * k, onion_m, 72)
    root = [cyl("root", 0.008, 0.14, (random.uniform(-0.05, 0.05), random.uniform(-0.05, 0.05), -0.50 * k), straw, (random.uniform(-0.8, 0.8), random.uniform(-0.8, 0.8), 0), seg=6) for _ in range(14)]
    return join([o] + root, "onion"), 0.54


def potato():
    a1, a2, a3 = (random.uniform(0, 6) for _ in range(3))
    k = random.uniform(0.85, 1.05)

    def f(u, v):
        a, b = u * TAU, v * math.pi
        r = 0.52 * k * (1 + 0.06 * math.sin(2 * a + a1) * math.sin(b) + 0.05 * math.sin(3 * b + a2) + 0.035 * math.cos(3 * a + 2 * b + a3))
        return (0.86 * r * math.sin(b) * math.cos(a), 0.78 * r * math.sin(b) * math.sin(a), 1.28 * r * math.cos(b))
    return grid(f, 56, 36, potato_m, "potato"), 0.52


def lemon():
    def f(u, v):
        a, z = u * TAU, 1 - 2 * v
        r = 0.42 * max(0, 1 - abs(z / 0.86) ** 2.5) ** 0.55 + 0.085 * max(0, 1 - (abs(z) - 0.0) ** 14) ** 0.5 * min(1, abs(z) * 1.1)
        return (r * math.cos(a), r * math.sin(a), 0.60 * z)
    return grid(f, 56, 40, lemon_m, "lemon"), 0.42


def tube(m, length, radius, curve, taper, name, n=44, a=20):
    """A bent, tapering rod: chillies and bananas."""
    vs = []
    for j in range(n):
        t = j / (n - 1)
        ang = curve * (t - 0.5)
        R = length / max(0.01, abs(curve))
        x, z = R * (math.cos(ang) - 1), R * math.sin(ang)
        r = radius * taper(t)
        for i in range(a):
            b = i / a * TAU
            vs.append((x + math.cos(b) * r * math.cos(ang), math.sin(b) * r, z + math.cos(b) * r * math.sin(ang)))
    return mesh(name, vs, [(j * a + i, j * a + (i + 1) % a, (j + 1) * a + (i + 1) % a, (j + 1) * a + i) for j in range(n - 1) for i in range(a)], m), (length, curve)


def chilli(m=None):
    m = m or chilli_m
    L, c = random.uniform(1.3, 1.7), random.uniform(0.5, 1.2)
    o, _ = tube(m, L, 0.115, c, lambda t: max(0.02, min(1, (t / 0.10) ** 0.5) * (1 - max(0, (t - 0.25) / 0.75) ** 1.7)), "chilli")
    R = L / c
    base = (R * (math.cos(c / 2) - 1), 0, -R * math.sin(c / 2))
    cap = ball("cap", 0.095, (base[0], 0, base[2] + 0.02), leaf, 20)
    st = cyl("st", 0.028, 0.34, (base[0] - 0.06, 0, base[2] - 0.17), leaf, (0, 0.35, 0), seg=12)
    return join([o, cap, st], "chilli"), 0.14


def bananas():
    parts = []
    for i in range(4):
        o, _ = tube(banana_m, 2.0, 0.21, 1.25, lambda t: max(0.0, math.sin(math.pi * t)) ** 0.42, "banana", a=6 * 4)
        o.rotation_euler = (0.0, 0.0, -0.45 + i * 0.3)
        o.location = (0.0, -0.45 + i * 0.3, 0)
        parts.append(o)
        R = 2.0 / 1.25
    bpy.context.view_layer.update()
    o = join(parts, "bananas")
    neck = ball("neck", 0.17, (-0.30, 0, 0.98), tip_m, 16)
    neck.scale = (1, 2.8, 1)
    return join([o, neck], "bananas"), 0.4


def packet(m, w=1.0, h=1.45, band=blue_m):
    """A pillow pouch, like a milk packet."""
    def f(sign):
        vs, n, q = [], 40, 56
        for j in range(q):
            for i in range(n):
                x, z = i / (n - 1) * 2 - 1, j / (q - 1) * 2 - 1
                puff = (max(0, 1 - abs(x) ** 3.2) * max(0, 1 - abs(z / 0.92) ** 5)) ** 0.62
                wr = 0.018 * math.sin(x * 9 + z * 4) * math.exp(-(((abs(z) - 0.82) / 0.13) ** 2))
                vs.append((x * w / 2 * (1 - 0.04 * (1 - z * z)), sign * (0.27 * puff + wr + 0.006), z * h / 2))
        return mesh("p", vs, [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(q - 1) for i in range(n - 1)], m)
    a, b = f(-1), f(1)
    for o in (a, b):
        o.data.materials.append(band)
        for p in o.data.polygons:
            z = p.center.z / (h / 2)
            if -0.45 < z < 0.1 or abs(z) > 0.92:
                p.material_index = 1
    return join([a, b], "packet"), 0.3


def egg():
    def f(u, v):
        a, b = u * TAU, v * math.pi
        z = math.cos(b)
        r = 0.31 * math.sin(b) * (1 - 0.13 * z)
        return (r * math.cos(a), r * math.sin(a), 0.41 * z)
    return grid(f, 48, 32, egg_m, "egg"), 0.33


# the crate: a red plastic one, as shops use
crate_m = mat("crate", "#0f3fc4", rough=0.32, coat=0.25)
CW, CD, CH = 4.9, 2.9, 1.62
wall_parts = []


def slat(size, at):
    wall_parts.append(box("slat", size, at, crate_m, 0.035))


T = 0.12
for sy in (-1, 1):
    y = sy * CD / 2
    for z, h in ((0.12, 0.24), (0.66, 0.2), (1.06, 0.18), (1.46, 0.30)):
        slat((CW, T, h), (0, y, z))
    for i in range(12):
        slat((0.13, T * 0.9, CH - 0.1), (-CW / 2 + 0.07 + i * (CW - 0.14) / 11, y, CH / 2))
for sx in (-1, 1):
    x = sx * CW / 2
    for z, h in ((0.12, 0.24), (0.66, 0.2), (1.06, 0.18), (1.46, 0.30)):
        slat((T, CD, h), (x, 0, z))
    for i in range(8):
        slat((T * 0.9, 0.13, CH - 0.1), (x, -CD / 2 + 0.07 + i * (CD - 0.14) / 7, CH / 2))
slat((CW + 0.26, CD + 0.26, 0.1), (0, 0, 1.6))
rim = wall_parts.pop()
bpy.data.objects.remove(rim)
for sy in (-1, 1):
    slat((CW + 0.3, 0.26, 0.13), (0, sy * CD / 2, 1.62))
for sx in (-1, 1):
    slat((0.26, CD + 0.3, 0.13), (sx * CW / 2, 0, 1.62))
slat((CW, CD, 0.12), (0, 0, 0.08))
crate = join(wall_parts, "crate")
bpy.ops.object.select_all(action="DESELECT")

# physics
bpy.ops.rigidbody.world_add()
rw = s.rigidbody_world
rw.substeps_per_frame, rw.solver_iterations = 20, 30
FRAMES = 112
s.frame_start, s.frame_end = 1, FRAMES
rw.point_cache.frame_end = FRAMES
s.gravity = (0, 0, -9.81 * 1.5)


def rigid(o, kind, shape, mass=1.0, fric=0.6, bounce=0.12):
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.rigidbody.object_add(type=kind)
    o.select_set(False)
    b = o.rigid_body
    b.collision_shape, b.mass, b.friction, b.restitution = shape, mass, fric, bounce
    b.use_margin, b.collision_margin = True, 0.015
    b.linear_damping, b.angular_damping = 0.05, 0.25


hidden = []
for size, at in [((CW + 2, CD + 2, 0.6), (0, 0, -0.16)), ((CW + 1, 0.5, CH + 3), (0, CD / 2 + 0.19, CH / 2 + 1.5)), ((CW + 1, 0.5, CH + 5), (0, -CD / 2 - 0.19, CH / 2 + 2.5)), ((0.5, CD + 1, CH + 5), (CW / 2 + 0.19, 0, CH / 2 + 2.5)), ((0.5, CD + 1, CH + 5), (-CW / 2 - 0.19, 0, CH / 2 + 2.5))]:
    b = box("stop", size, at, None, 0)
    b.modifiers.clear()
    b.hide_render = True
    rigid(b, "PASSIVE", "BOX")

# where things hang at the start: around the big word, over the whole screen
kinds = ([lambda: tomato()] * 7 + [lambda: onion()] * 6 + [lambda: potato()] * 6 + [lambda: lemon()] * 6 + [lambda: chilli()] * 9 + [lambda: chilli(hot_m)] * 5
         + [lambda: egg()] * 4 + [lambda: packet(milk_m)] * 2 + [lambda: packet(mat("atta", "#f3c321", rough=0.4, coat=0.3), 1.15, 1.6, mat("attab", "#a8180f", rough=0.4, coat=0.3))] * 1 + [bananas])
random.shuffle(kinds)
SPX, SPZ = (3.1, 6.4) if tall else (6.9, 3.9)
MID = 6.0 if tall else 5.15
things = []
n = len(kinds)
for i, make in enumerate(kinds):
    o, r = make()
    # sunflower spread, pushed outwards so that the middle stays open for the word
    t = (i + 0.5) / n
    a = i * 2.399963
    d = 0.34 + 0.70 * math.sqrt(t)
    x, z = math.cos(a) * d * SPX, MID + math.sin(a) * d * SPZ
    y = random.uniform(-2.3, 2.2)
    z = max(3.4, z) if abs(x) < CW / 2 + 0.6 else max(1.2, z)
    o.location = (x, y, z)
    o.rotation_euler = tuple(random.uniform(0, TAU) for _ in range(3))
    things.append((o, r, i))

# Each thing first flies to a place above the crate, then falls freely.
order = sorted(things, key=lambda q: q[0].location.z)
for rank, (o, r, i) in enumerate(order):
    go = 4 + int(rank * 0.95)
    drop = go + 12
    rigid(o, "ACTIVE", "CONVEX_HULL", mass=0.4 + r, bounce=0.1)
    b = o.rigid_body
    b.kinematic = True
    b.keyframe_insert("kinematic", frame=1)
    b.keyframe_insert("kinematic", frame=drop)
    b.kinematic = False
    b.keyframe_insert("kinematic", frame=drop + 1)
    at, turn = Vector(o.location), Vector(o.rotation_euler)
    aim = Vector((random.uniform(-0.32, 0.32) * CW, random.uniform(-0.28, 0.28) * CD, 4.0 + rank * 0.045))
    spin = Vector([random.uniform(-1.4, 1.4) for _ in range(3)])
    for f in range(1, drop + 1):
        idle = Vector((math.sin(f * 0.05 + i) * 0.04, 0, math.sin(f * 0.07 + i * 2) * 0.06))
        t = max(0, (f - go) / (drop - go))
        e = t * t * (3 - 2 * t)
        p = at.lerp(aim, e) + Vector((0, 0, math.sin(math.pi * t) * 0.7)) + idle * (1 - e)
        o.location = p
        o.rotation_euler = turn + spin * (0.12 * f / 10 + e)
        if f % 3 == 1 or f >= drop - 2 or f == go:
            o.keyframe_insert("location", frame=f)
            o.keyframe_insert("rotation_euler", frame=f)

# a soft shadow on the ground, kept in the picture's transparency
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, 0.0))
ground = bpy.context.object
ground.is_shadow_catcher = True

area((-7, -8, 13), (0, 0, 3), 6, 2600, "#ffffff")
area((9, -6, 6), (0, 0, 3), 7, 700, "#fff0e4")
area((2, 9, 9), (0, 0, 3), 8, 1500, "#e6f3ff")
c = camera((0, -25, 6.0) if not tall else (0, -31, 7.2), (0, 0, 3.75 if not tall else 4.6), 58 if not tall else 66, fstop=0.12, focus=24.5 if not tall else 30.5)


def bake_to(last):
    for f in range(1, last + 1):
        s.frame_set(f)


tag = "shop-tall" if tall else "shop"
if mode == "still":
    want = [int(x) for x in ARGS.get("f", "1,45,96").split(",")]
    for f in range(1, max(want) + 1):
        s.frame_set(f)
        if f in want:
            render(f"{tag}-{f:03d}.png")
else:
    step = int(ARGS.get("step", 2))
    q = 0
    for f in range(1, FRAMES + 1):
        s.frame_set(f)
        if (f - 1) % step == 0:
            render(f"{tag}/{q:03d}.png")
            q += 1
