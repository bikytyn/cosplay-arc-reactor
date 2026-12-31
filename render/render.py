"""Renders the assembled arc reactor from the real STL files.
The coils, tube, LEDs and wires are modelled here, based on photos of the finished build.

blender --background --python render/render.py -- <hero|exploded> <out.png> [samples] [width]
"""
import bpy, math, os, random, sys
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
VIEW, OUT = a[0], os.path.abspath(a[1])
SAMPLES = int(a[2]) if len(a) > 2 else 128
WIDTH = int(a[3]) if len(a) > 3 else 1600
PARTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "3D files")
EX = VIEW == "exploded"
LIT = not EX
random.seed(2)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
col = bpy.context.collection

# ---------- materials ----------
def mat(name, base, rough=0.5, metal=0.0, trans=0.0, emit=None, strength=0.0, coat=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*base, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["Coat Weight"].default_value = coat
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        b.inputs["Emission Strength"].default_value = strength
    return m

BLUE, ICE = (0.03, 0.30, 1.0), (0.25, 0.65, 1.0)
black = mat("black PLA", (0.030, 0.031, 0.035), 0.45)
silver = mat("silver PLA", (0.50, 0.51, 0.53), 0.38, 0.6)
copper = mat("copper", (0.95, 0.42, 0.20), 0.22, 1.0)
pcb = mat("pcb", (0.008, 0.009, 0.012), 0.3, coat=0.4)
white = mat("LED body", (0.9, 0.9, 0.88), 0.4)
led = mat("LED", (0.9, 0.9, 0.7), 0.3, emit=ICE, strength=25 if LIT else 0)
tube = mat("tube", (0.75, 0.88, 1.0), 0.12, trans=1.0 if EX else 0.55)
if LIT:   # the tube glows, a little brighter above each of the 24 LEDs
    nt = tube.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    def op(kind, x, y=None):
        n = nt.nodes.new("ShaderNodeMath"); n.operation = kind
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: nt.links.new(v, n.inputs[i])
        return n.outputs[0]
    ang = op("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    wave = op("POWER", op("ADD", op("MULTIPLY", op("COSINE", op("MULTIPLY", ang, 24)), 0.5), 0.5), 1.5)
    nt.links.new(op("ADD", op("MULTIPLY", wave, 1.9), 0.45), b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (*BLUE, 1)

# ---------- helpers ----------
def add(name, data, m, z=0.0):
    o = bpy.data.objects.new(name, data); col.objects.link(o)
    data.materials.clear(); data.materials.append(m); o.location.z = z
    return o

def stl(name, center, m, z=0.0):
    bpy.ops.wm.stl_import(filepath=os.path.join(PARTS, name + ".stl"))
    o = bpy.context.object
    o.data.materials.clear(); o.data.materials.append(m)
    o.location = (-center[0], -center[1], z)
    bpy.ops.object.shade_auto_smooth(angle=math.radians(25))
    return o

def curve(name, lines, radius, m, z=0.0, cyclic=False):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"; c.bevel_depth = radius; c.bevel_resolution = 3; c.use_fill_caps = True
    for pts in lines:
        s = c.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = cyclic
        for p, q in zip(s.points, pts): p.co = (*q, 1)
        s.use_smooth = True
    return add(name, c, m, z)

def box(name, size, loc, rot, m, z=0.0, bevel=0.15):
    x, y, h = (v / 2 for v in size)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(i * x, j * y, k * h) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = add(name, me, m); o.location = (loc[0], loc[1], loc[2] + z); o.rotation_euler.z = rot
    if bevel:
        d = o.modifiers.new("b", "BEVEL"); d.width = bevel; d.segments = 2
    return o

def disc(name, r0, r1, z0, z1, m, z=0.0, n=160):
    v, f = [], []
    for i in range(n):
        c, s = math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)
        v += [(r0 * c, r0 * s, z0), (r1 * c, r1 * s, z0), (r1 * c, r1 * s, z1), (r0 * c, r0 * s, z1)]
        j = (i + 1) % n
        f += [(4 * i + k, 4 * j + k, 4 * j + (k + 1) % 4, 4 * i + (k + 1) % 4) for k in range(4)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.validate()
    return add(name, me, m, z)

def polar(r, deg): return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))

# offsets for the exploded view: the stack is spread vertically, the coils and the tube sit beside it
Z = dict(tray=-14, leds=36, holder=84, bottom=154, wires=184, spacers=212, top=252) if EX else dict.fromkeys(
    ("tray", "leds", "holder", "bottom", "wires", "spacers", "top"), 0)
SIDE = 122 if EX else 0

# ---------- printed parts ----------
stl("led_ring_tray_v2", (23.05, -311.05), black, Z["tray"])
stl("tube_holder", (64.79, 7.25), black, Z["holder"])
stl("center_bottom", (-74.79, -332.79), black, Z["bottom"])
stl("center_top", (-100, -140), silver, Z["top"])

# ---------- LED ring ----------
R = 41.7
disc("ring pcb", 37.4, 46.3, 3.0, 4.6, pcb, Z["leds"])
def pixel(r, deg, z, off):
    x, y = polar(r, deg); rot = math.radians(deg)
    box("led", (5, 5, 1.5), (x, y, z + 0.75), rot, white, off)
    o = disc("die", 0.01, 1.95, z + 1.5, z + 1.56, led, off, 32); o.location.x, o.location.y = x, y
for i in range(24):
    pixel(R, i * 15, 4.6, Z["leds"])
    x, y = polar(R, i * 15 + 7.5); box("cap", (1.2, 2, 0.8), (x, y, 5.0), math.radians(i * 15 + 7.5), copper, Z["leds"], 0.05)

# ---------- tube ----------
curve("tube", [[(*polar(R, d * 1.5), 15.0) for d in range(240)]], 4.4, tube, Z["holder"], True).location.x = SIDE

# ---------- copper coils, wound in the ten spools ----------
def spool(t, grow):
    # rounded rectangle around the tube: r 35.4..48.1, z 9..21
    hx, hz, rc = 6.35 + grow, 6.0 + grow, 3.0 + grow
    c, s = math.cos(t), math.sin(t); k = 1.0
    lo, hi = 0.0, 20.0
    for _ in range(24):
        k = (lo + hi) / 2; px, pz = abs(k * c) - (hx - rc), abs(k * s) - (hz - rc)
        d = math.hypot(max(px, 0), max(pz, 0)) + min(max(px, pz), 0) - rc
        if d > 0: hi = k
        else: lo = k
    return k * c, k * s
WIRE = 0.27
for arm in range(10):
    deg = 90 + 36 * arm; er = Vector((*polar(1, deg), 0)); et = Vector((er.y, -er.x, 0)); pts = []
    for layer in range(4):
        turns = 9 if layer < 3 else 6
        for k in range(turns * 28):
            f = k / (turns * 28); w = -2.45 + 4.9 * (f if layer % 2 == 0 else 1 - f)
            if layer == 3: w *= 0.75
            r, z = spool(2 * math.pi * k / 28, WIRE + layer * 0.47 + random.uniform(-0.05, 0.05))
            q = er * (R + 0.05 + r) + et * (w + 0.16 * math.sin(k * 0.21 + arm + layer)); pts.append((q.x, q.y, 15.0 + z))
    curve("coil", [pts], WIRE, copper, Z["holder"]).location.x = -SIDE

# ---------- three center LEDs and their wires ----------
for i in range(3):
    deg = 120 * i; x, y = polar(17, deg)
    box("center pcb", (9.5, 13, 1.2), (x, y, 5.6), math.radians(deg), pcb, Z["wires"], 0.1)
    pixel(17, deg, 6.2, Z["wires"])
    arcs = [[(*polar(r, deg + e), 7.0 + 0.9 * math.sin(math.pi * (e - e0) / (120 - 2 * e0)))
             for e in [e0 + (120 - 2 * e0) * s / 40 for s in range(41)]]
            for r, e0 in ((13.4, 21), (16.4, 20), (19.4, 17))]
    curve("wire", arcs, 0.42, copper, Z["wires"])
    x, y = polar(25.3, deg)
    bpy.ops.wm.stl_import(filepath=os.path.join(PARTS, "spacer.stl")); o = bpy.context.object
    o.data.materials.clear(); o.data.materials.append(black)
    o.data.transform(__import__("mathutils").Matrix.Translation((-59.5, 170.5, 0)))
    o.location = (x, y, 2 + Z["spacers"]); o.rotation_euler.z = math.radians(deg)

# ---------- stage ----------
if LIT:
    me = bpy.data.meshes.new("floor"); s = 3000
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    add("floor", me, mat("floor", (0.022, 0.026, 0.034), 0.55), -0.02)

def look(o, t): o.rotation_euler = (Vector(t) - o.location).to_track_quat("-Z", "Y").to_euler()
def light(loc, size, power, color, target):
    l = bpy.data.lights.new("l", "AREA"); l.size = size; l.energy = power; l.color = color
    o = bpy.data.objects.new("l", l); col.objects.link(o); o.location = loc; look(o, target)
w = bpy.data.worlds.new("w"); scene.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
cam = bpy.data.cameras.new("cam"); cam.clip_end = 6000
co = bpy.data.objects.new("cam", cam); col.objects.link(co); scene.camera = co
if LIT:
    bg.inputs[0].default_value = (0.10, 0.12, 0.16, 1)
    t = (0, 0, 9)
    light((-190, 150, 230), 160, 750000, (1.0, 0.90, 0.80), t)
    light((220, 60, 200), 140, 600000, (0.80, 0.89, 1.0), t)
    light((0, -230, 260), 180, 480000, (1, 0.97, 0.93), t)
    cam.lens = 78; co.location = (40, -235, 345); look(co, (0, 1, 8))
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, WIDTH * 9 // 16
else:
    # the camera sees a near-black backdrop, the parts are still lit by a brighter world
    nt = w.node_tree; path = nt.nodes.new("ShaderNodeLightPath"); mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    ca, cb, cr = (next(x for x in side if x.type == "RGBA") for side in (mix.inputs[:7], mix.inputs[7:], mix.outputs))
    ca.default_value = (0.09, 0.10, 0.125, 1); cb.default_value = (0.0085, 0.0105, 0.015, 1)
    nt.links.new(path.outputs["Is Camera Ray"], mix.inputs[0]); nt.links.new(cr, bg.inputs[0])
    t = (0, 0, 128)
    light((-330, -260, 480), 260, 2300000, (1, 0.95, 0.9), t)
    light((400, -120, 300), 240, 1600000, (0.78, 0.88, 1), t)
    light((-120, 420, 330), 300, 1700000, (0.9, 0.95, 1), t)
    cam.lens = 107; co.location = (0, -960, 134 + 560); look(co, t)
    scene.render.resolution_x, scene.render.resolution_y = WIDTH, WIDTH * 5 // 6

scene.render.engine = "CYCLES"
scene.cycles.samples = SAMPLES; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 10; scene.cycles.sample_clamp_indirect = 8
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
    try:
        prefs.compute_device_type = kind; prefs.get_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices: d.use = d.type == kind
            scene.cycles.device = "GPU"; print("GPU", kind); break
    except Exception: pass
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
if LIT:   # soft glow around the bright parts
    tree = bpy.data.node_groups.new("glow", "CompositorNodeTree"); scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl, gl, out = (tree.nodes.new(n) for n in ("CompositorNodeRLayers", "CompositorNodeGlare", "NodeGroupOutput"))
    gl.inputs["Type"].default_value = "Bloom"
    for k, v in (("Threshold", 1.5), ("Strength", 0.22), ("Size", 0.5)): gl.inputs[k].default_value = v
    tree.links.new(rl.outputs["Image"], gl.inputs["Image"]); tree.links.new(gl.outputs["Image"], out.inputs[0])
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
