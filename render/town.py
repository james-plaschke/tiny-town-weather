# Renders one isometric town tile: python town.py -- PLACE STATE OUT.png
# PLACE: sf, menlo, generic. STATE: day-clear, day-partly, day-cloudy, day-rain, day-snow, day-fog, night-clear, night-cloudy, night-rain, night-snow
import bpy, math, sys, random
from mathutils import Vector

PLACE, STATE, OUT = sys.argv[sys.argv.index("--") + 1:][:3]
NIGHT = STATE.startswith("night"); WX = STATE.split("-")[1]
SNOW, RAIN = WX == "snow", WX == "rain"
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
rnd = random.Random(11)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

MATS = {}
def mat(h, rough=0.55, emit=0.0, alpha=1.0):
    key = (h, rough, emit, alpha)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(h); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(h), 1); b.inputs["Roughness"].default_value = rough
    if emit: b.inputs["Emission Color"].default_value = (*lin(h), 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1: b.inputs["Alpha"].default_value = alpha
    MATS[key] = m; return m

# Colors that change with snow and night
GRASS = "#F1F5F9" if SNOW else "#7FBF62"
ROOFSNOW = "#F7F9FB"
LEAF = "#CFE0E6" if SNOW else "#3E8E4E"
OAK = "#D5E3E8" if SNOW else "#4E7F3A"
WIN = "#FFD27A" if NIGHT else "#3C5878"
def win_mat(): return mat(WIN, rough=0.2, emit=5.0 if NIGHT else 0.0)

def put(o, m, bevel=0.0):
    o.data.materials.append(m)
    if bevel:
        mod = o.modifiers.new("b", "BEVEL"); mod.width = bevel; mod.segments = 2
    return o

def box(x0, y0, z0, w, d, h, color, bevel=0.03, m=None, **k):
    bpy.ops.mesh.primitive_cube_add(location=(x0 + w / 2, y0 + d / 2, z0 + h / 2))
    o = bpy.context.object; o.scale = (w / 2, d / 2, h / 2); bpy.ops.object.transform_apply(scale=True)
    return put(o, m or mat(color, **k), bevel)

def mesh(verts, faces, color, **k):
    me = bpy.data.meshes.new("m"); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new("o", me); sc.collection.objects.link(o)
    return put(o, mat(color, **k))

def gable(x0, y0, z, w, d, r, color, along="y"):
    c = ROOFSNOW if SNOW else color
    if along == "y":
        xm = x0 + w / 2
        v = [(x0 - .08, y0 - .08, z), (x0 + w + .08, y0 - .08, z), (x0 + w + .08, y0 + d + .08, z), (x0 - .08, y0 + d + .08, z), (xm, y0 - .08, z + r), (xm, y0 + d + .08, z + r)]
        f = [(0, 1, 4), (3, 5, 2), (0, 4, 5, 3), (1, 2, 5, 4), (0, 3, 2, 1)]
    else:
        ym = y0 + d / 2
        v = [(x0 - .08, y0 - .08, z), (x0 + w + .08, y0 - .08, z), (x0 + w + .08, y0 + d + .08, z), (x0 - .08, y0 + d + .08, z), (x0 - .08, ym, z + r), (x0 + w + .08, ym, z + r)]
        f = [(0, 4, 3), (1, 2, 5), (0, 1, 5, 4), (3, 4, 5, 2), (0, 3, 2, 1)]
    return mesh(v, f, c)

def sphere(x, y, z, r, color, sx=1, sy=1, sz=1, m=None, **k):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(x, y, z), segments=24, ring_count=12)
    o = bpy.context.object; o.scale = (sx, sy, sz); bpy.ops.object.shade_smooth()
    return put(o, m or mat(color, **k))

def cyl(x, y, z, r, h, color, verts=16, **k):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=(x, y, z + h / 2), vertices=verts)
    return put(bpy.context.object, mat(color, **k))

def tube(points, r, color, **k):
    cu = bpy.data.curves.new("c", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r
    sp = cu.splines.new("POLY"); sp.points.add(len(points) - 1)
    for p, c in zip(sp.points, points): p.co = (*c, 1)
    o = bpy.data.objects.new("t", cu); sc.collection.objects.link(o); o.data.materials.append(mat(color, **k)); return o

def tree(x, y, s=1):
    cyl(x, y, 0, .09 * s, .7 * s, "#6B4A2E")
    for dx, dy, dz, r in [(0, 0, 1.0, .5), (.25, .1, .85, .35), (-.22, -.1, .9, .38), (0, .05, 1.35, .33)]:
        sphere(x + dx * s, y + dy * s, dz * s, r * s, LEAF, rough=.8)

def oak(x, y, s=1):
    cyl(x, y, 0, .1 * s, .6 * s, "#5A3E28")
    for dx, dy, dz, r in [(0, 0, .95, .7), (.45, .2, .8, .45), (-.45, -.15, .82, .5), (.1, -.4, .9, .42), (-.1, .4, 1.1, .4)]:
        sphere(x + dx * s, y + dy * s, dz * s, r * s, OAK, 1, 1, 0.62, rough=.85)

def palm(x, y, s=1):
    cyl(x, y, 0, .05 * s, 1.7 * s, "#7A5A3A")
    for i in range(7):
        o = sphere(x, y, 1.7 * s, .42 * s, LEAF, 1, 0.28, 0.1, rough=.8)
        a = i * 2 * math.pi / 7
        o.location = (x + math.cos(a) * .3 * s, y + math.sin(a) * .3 * s, 1.62 * s)
        o.rotation_euler = (0, math.radians(18), a)

def windows_front(x0, x1, y, zs, w=0.32, h=0.34):
    n = max(1, int((x1 - x0) / 0.6))
    for i in range(n):
        cx = x0 + (x1 - x0) * (i + 0.5) / n
        for z in zs: box(cx - w / 2, y, z, w, 0.03, h, None, bevel=0, m=win_mat())

def windows_side(x, y0, y1, zs, w=0.32, h=0.34):
    n = max(1, int((y1 - y0) / 0.6))
    for i in range(n):
        cy = y0 + (y1 - y0) * (i + 0.5) / n
        for z in zs: box(x, cy - w / 2, z, 0.03, w, h, None, bevel=0, m=win_mat())

def house(x0, y0, w, d, h, wall, roof, along="y", r=0.6):
    box(x0, y0, 0.02, w, d, h, wall)
    gable(x0, y0, h + 0.02, w, d, r, roof, along)
    zs = [0.35 + k * 0.7 for k in range(int(h / 0.7))]
    windows_front(x0, x0 + w, y0 + d, zs); windows_side(x0 + w, y0, y0 + d, zs)

def tower(x0, y0, w, d, h, wall):
    box(x0, y0, 0.02, w, d, h, wall)
    if SNOW: box(x0, y0, h + 0.02, w, d, 0.06, ROOFSNOW, bevel=0.02)
    zs = [0.3 + k * 0.45 for k in range(int((h - 0.3) / 0.45))]
    windows_front(x0, x0 + w, y0 + d, zs, 0.22, 0.22); windows_side(x0 + w, y0, y0 + d, zs, 0.22, 0.22)

N = 8; SHORE = 6.3
box(0, 0, -1.0, N, SHORE, 0.9, "#8A6446", bevel=0.06)
box(0, 0, -0.1, N, SHORE, 0.12, GRASS, bevel=0.03)
box(0, SHORE, -1.0, N, N - SHORE, 0.85, "#22476E" if NIGHT else "#2F78B8", bevel=0.02, rough=0.6)
box(0, SHORE, -0.15, N, N - SHORE, 0.08, "#2E5E92" if NIGHT else "#4FA3E0", bevel=0.01, rough=0.15)
box(3.45, 0, 0.02, 1.0, SHORE, 0.03, "#E6EBF0" if SNOW else "#5E6470", bevel=0)
for i in range(6): box(3.93, 0.3 + i * 1.0, 0.05, 0.04, 0.45, 0.01, "#F4F1E6", bevel=0)

def streetlamp(x, y):
    cyl(x, y, 0.02, 0.03, 1.0, "#2E3440")
    sphere(x, y, 1.05, 0.08, "#FFE7A8", emit=8.0 if NIGHT else 0.0)
    if NIGHT:
        l = bpy.data.lights.new("lamp", "POINT"); l.energy = 25; l.color = (1.0, 0.8, 0.5); l.shadow_soft_size = 0.3
        o = bpy.data.objects.new("lamp", l); sc.collection.objects.link(o); o.location = (x, y, 0.95)

BUDDY = (6.9, 5.3)
if PLACE == "sf":
    LADIES = ["#F2A7B5", "#9FD0F0", "#F5D78E"]
    for i, c in enumerate(LADIES):
        x = 0.3 + i * 1.05
        box(x, 0.5, 0.02, 1.0, 1.8, 2.0, c)
        gable(x, 0.5, 2.02, 1.0, 1.8, 0.6, "#5C4B5E")
        box(x + 0.2, 2.25, 0.4, 0.6, 0.18, 1.1, c)
        for z in (0.65, 1.15): box(x + 0.3, 2.42, z, 0.4, 0.02, 0.32, None, bevel=0, m=win_mat())
        box(x + 0.05, 2.3, 1.95, 0.9, 0.05, 0.08, "#FFFFFF", bevel=0)
    box(0, 2.35, 0.02, 3.45, 0.45, 0.05, "#D9D6CF", bevel=0)
    tower(5.0, 2.6, 1.3, 1.2, 2.4, "#D8DEE6"); tower(6.6, 2.8, 1.1, 1.1, 1.6, "#C7CED8")
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.0, radius2=0.0, depth=5.2, location=(6.2, 1.2, 2.62))
    o = bpy.context.object; o.rotation_euler[2] = math.radians(45); put(o, mat("#F2F2EE", rough=0.4))
    tree(2.9, 3.4, 0.9); tree(2.9, 4.7, 0.8); tree(0.6, 4.8, 1.0); tree(2.2, 5.4, 0.8)
    box(3.6, 3.6, 0.06, 0.7, 1.2, 0.55, "#C8372D"); box(3.62, 3.62, 0.3, 0.66, 1.16, 0.22, "#F3E3C3", bevel=0.01, emit=1.5 if NIGHT else 0); box(3.58, 3.58, 0.61, 0.74, 1.24, 0.06, "#6B2A22")
    GG = "#C0362C"; Y = 7.15
    box(-0.3, Y - 0.25, 0.35, N + 0.6, 0.5, 0.14, GG)
    for tx in (1.1, 6.9):
        for dy in (-0.22, 0.12): box(tx - 0.12, Y + dy, -0.3, 0.24, 0.12, 3.6, GG, bevel=0.02)
        for z in (1.6, 2.6, 3.2): box(tx - 0.12, Y - 0.22, z, 0.24, 0.46, 0.14, GG, bevel=0.01)
        if NIGHT: sphere(tx, Y - 0.05, 3.75, 0.05, "#FF5A4A", emit=10)
    for dy in (-0.16, 0.16):
        pts = []
        for i in range(41):
            x = -0.3 + (N + 0.6) * i / 40
            if x < 1.1: z = 0.5 + 2.8 * ((x + 0.3) / 1.4) ** 1.6
            elif x > 6.9: z = 0.5 + 2.8 * ((N + 0.3 - x) / 1.4) ** 1.6
            else: z = 0.6 + 2.7 * ((x - 4.0) / 2.9) ** 2
            pts.append((x, Y + dy, z))
        tube(pts, 0.035, GG)
        for i in range(1, 24):
            x = 1.1 + 5.8 * i / 24; z = 0.6 + 2.7 * ((x - 4.0) / 2.9) ** 2
            tube([(x, Y + dy, 0.48), (x, Y + dy, z)], 0.008, GG)
    streetlamp(4.6, 2.2); streetlamp(3.3, 5.6)
elif PLACE == "menlo":
    # Caltrain depot: little yellow Victorian with a steep roof and white trim
    box(0.4, 0.5, 0.02, 2.6, 1.4, 1.2, "#F2D27A")
    gable(0.4, 0.5, 1.22, 2.6, 1.4, 0.75, "#7A4B32", along="x")
    box(0.35, 1.9, 1.12, 2.7, 0.45, 0.06, "#FFFFFF", bevel=0.01)
    for x in (0.5, 1.6, 2.9): box(x, 2.25, 0.02, 0.06, 0.06, 1.1, "#FFFFFF", bevel=0)
    windows_front(0.5, 2.9, 1.9, [0.4], 0.28, 0.5)
    box(0.3, 2.0, 0.02, 3.15, 0.45, 0.05, "#D9D6CF", bevel=0)
    # Tracks and a silver and red Caltrain
    box(0, 2.55, 0.02, N, 0.7, 0.04, "#9C9488", bevel=0)
    for y in (2.7, 3.1): box(0, y, 0.06, N, 0.05, 0.05, "#5A5F66", bevel=0, rough=0.3)
    for car in (0, 1):
        x0 = 4.6 + car * 1.75
        box(x0, 2.55, 0.12, 1.65, 0.7, 0.95, "#E3E7EC", bevel=0.08, rough=0.35)
        box(x0 + 0.05, 3.24, 0.3, 1.55, 0.02, 0.12, "#D7322E", bevel=0)
        box(x0 + 0.1, 3.24, 0.55, 1.45, 0.025, 0.25, None, bevel=0, m=win_mat())
    # Downtown shops with striped awnings
    for i, (c, a) in enumerate([("#E9D7C0", "#C8553D"), ("#DCE6E0", "#2F6B4F"), ("#F1E1C6", "#2E5A87")]):
        x0 = 4.9 + i * 0.95
        box(x0, 0.5, 0.02, 0.9, 1.3, 1.5 - (i % 2) * 0.3, c)
        if SNOW: box(x0, 0.5, 1.52 - (i % 2) * 0.3, 0.9, 1.3, 0.05, ROOFSNOW, bevel=0.01)
        box(x0 + 0.05, 1.8, 0.75, 0.8, 0.3, 0.06, a, bevel=0.01)
        box(x0 + 0.12, 1.8, 0.12, 0.66, 0.03, 0.5, None, bevel=0, m=win_mat())
        windows_front(x0, x0 + 0.9, 1.8, [1.0], 0.22, 0.25)
    # Spanish style houses and big oaks
    house(0.6, 3.7, 1.9, 1.5, 1.0, "#F4EBDD", "#D9734E", r=0.45)
    house(4.75, 3.6, 1.4, 1.15, 0.9, "#F4EBDD", "#D9734E", along="x", r=0.4)
    oak(2.9, 4.4, 1.0); oak(7.3, 0.9, 0.9); oak(1.2, 5.6, 0.8); oak(3.4, 1.2, 0.7)
    streetlamp(4.6, 2.3); streetlamp(3.3, 5.6)
elif PLACE == "atherton":
    # A grand estate behind hedges and a white gate, a pool, and huge oaks
    box(0.5, 0.5, 0.02, 3.0, 1.7, 1.4, "#F4EFE6")
    gable(0.5, 0.5, 1.42, 3.0, 1.7, 0.7, "#5D6470", along="x")
    box(2.7, 0.9, 1.6, 0.25, 0.25, 0.8, "#B9A48C")
    windows_front(0.6, 3.4, 2.2, [0.35, 0.9], 0.26, 0.36); windows_side(3.5, 0.6, 2.1, [0.35, 0.9], 0.26, 0.36)
    for x in (1.45, 1.8, 2.15, 2.5): cyl(x, 2.4, 0.02, 0.05, 1.35, "#FFFFFF")
    box(1.3, 2.25, 1.37, 1.35, 0.35, 0.1, "#FFFFFF", bevel=0.01)
    HEDGE = "#E8EEF2" if SNOW else "#3D6B3A"
    box(0.2, 2.9, 0.02, 1.3, 0.35, 0.5, HEDGE, bevel=0.08, rough=0.9); box(2.35, 2.9, 0.02, 1.0, 0.35, 0.5, HEDGE, bevel=0.08, rough=0.9)
    for x in (1.5, 2.2): box(x, 2.88, 0.02, 0.16, 0.4, 0.75, "#FFFFFF")
    box(1.66, 3.05, 0.3, 0.54, 0.04, 0.04, "#22252B", bevel=0); box(1.66, 3.05, 0.6, 0.54, 0.04, 0.04, "#22252B", bevel=0)
    box(5.0, 3.3, 0.0, 1.9, 1.1, 0.06, "#F4F1EA", bevel=0.02)
    box(5.12, 3.42, 0.02, 1.66, 0.86, 0.05, "#E9EEF2" if SNOW else "#4CC3E6", bevel=0.01, rough=0.05)
    for y in (3.45, 3.85): box(7.0, y, 0.02, 0.5, 0.25, 0.12, "#FFFFFF", bevel=0.02)
    house(5.2, 0.6, 2.2, 1.5, 1.1, "#E9E2D3", "#6B5B4E", r=0.5)
    oak(3.0, 4.4, 1.1); oak(1.1, 5.4, 1.0); oak(7.4, 2.5, 0.8); oak(0.6, 3.9, 0.7)
    streetlamp(4.6, 2.3)
elif PLACE == "stanford":
    # Main Quad: sandstone arcades under red tile roofs, Memorial Church's golden front
    SAND = "#E3CFA6"; TILE = "#C8553D"
    box(0.3, 0.5, 0.02, 3.0, 1.5, 1.0, SAND); gable(0.3, 0.5, 1.02, 3.0, 1.5, 0.5, TILE, along="x")
    for i in range(7): box(0.42 + i * 0.4, 1.99, 0.02, 0.24, 0.03, 0.55, "#8A6E4E", bevel=0)
    box(1.35, 1.9, 0.02, 0.9, 0.45, 1.9, SAND); gable(1.35, 1.9, 1.92, 0.9, 0.45, 0.45, TILE, along="y")
    box(1.47, 2.36, 0.9, 0.66, 0.02, 0.8, "#E2B13C", bevel=0, emit=0.4)
    for i in range(4): box(1.42 + i * 0.22, 2.36, 0.05, 0.1, 0.03, 0.55, "#6E5638", bevel=0)
    # Hoover Tower
    tower(5.6, 0.5, 1.0, 1.0, 3.8, "#E9D7B0")
    windows_front(5.65, 6.55, 1.5, [3.25], 0.18, 0.4); windows_side(6.6, 0.55, 1.45, [3.25], 0.18, 0.4)
    box(5.55, 0.45, 3.8, 1.1, 1.1, 0.25, "#E9D7B0")
    sphere(6.1, 1.0, 4.15, 0.45, ROOFSNOW if SNOW else TILE, 1, 1, 0.85)
    # The Oval's red flower bed and Palm Drive
    bpy.ops.mesh.primitive_cylinder_add(radius=0.8, depth=0.05, location=(1.9, 3.9, 0.05), vertices=32)
    o = bpy.context.object; o.scale = (1.0, 0.6, 1); put(o, mat("#F1F5F9" if SNOW else "#C8372D", rough=0.9))
    for y in (2.8, 4.0, 5.2):
        for x in (3.15, 4.75): palm(x, y)
    oak(1.0, 5.4, 0.9); oak(6.0, 3.6, 0.8)
    streetlamp(3.3, 2.3)
elif PLACE == "boston":
    # Beacon Hill brick rowhouses
    for i, (c, h) in enumerate([("#A5523A", 2.0), ("#9A4A34", 1.8), ("#B0603F", 2.1)]):
        x0 = 0.3 + i * 1.0
        box(x0, 0.5, 0.02, 1.0, 1.6, h, c, bevel=0.01)
        box(x0 - 0.02, 0.48, h, 1.04, 1.64, 0.1, ROOFSNOW if SNOW else "#2E2A28", bevel=0.01)
        windows_front(x0 + 0.05, x0 + 0.95, 2.1, [0.45, 1.0, 1.5][: int(h / 0.6)], 0.24, 0.34)
        box(x0 + 0.35, 2.1, 0.02, 0.3, 0.25, 0.15, "#D9D6CF", bevel=0)
    box(0.2, 2.1, 0.02, 3.25, 0.5, 0.04, "#B56B52", bevel=0)
    # The Hancock tower: a slim blue glass slab
    box(5.2, 0.4, 0.02, 1.7, 0.7, 5.0, "#7FB0D6", bevel=0.02, rough=0.08)
    for z in [0.4 + k * 0.5 for k in range(9)]: box(5.19, 1.105, z, 1.72, 0.01, 0.03, "#5C8DB5", bevel=0, emit=1.5 if NIGHT else 0)
    # Old North Church: brick with a white steeple
    box(5.6, 2.5, 0.02, 0.9, 1.5, 1.2, "#A5523A"); gable(5.6, 2.5, 1.22, 0.9, 1.5, 0.45, "#3A3633", along="y")
    box(5.75, 3.85, 0.02, 0.6, 0.6, 2.0, "#A5523A"); box(5.8, 3.9, 2.0, 0.5, 0.5, 0.6, "#FFFFFF"); box(5.86, 3.96, 2.6, 0.38, 0.38, 0.4, "#FFFFFF")
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.22, radius2=0.0, depth=1.0, location=(6.05, 4.15, 3.5)); put(bpy.context.object, mat("#FFFFFF"))
    windows_front(5.7, 6.4, 4.0, [0.5], 0.2, 0.45)
    # The Zakim Bridge: white towers with fanned cables
    Y = 7.15
    box(-0.3, Y - 0.3, 0.35, N + 0.6, 0.6, 0.14, "#E8ECEF")
    for tx in (2.2, 5.8):
        for dy in (-0.32, 0.32): tube([(tx, Y + dy, -0.2), (tx, Y, 2.4)], 0.07, "#F4F6F8")
        tube([(tx, Y, 2.4), (tx, Y, 3.6)], 0.06, "#F4F6F8")
        if NIGHT: sphere(tx, Y, 3.65, 0.06, "#8FC7FF", emit=12)
        for i in range(1, 8):
            for s in (-1, 1): tube([(tx, Y, 3.4 - i * 0.12), (tx + s * i * 0.28, Y, 0.48)], 0.01, "#FFFFFF", emit=2.0 if NIGHT else 0)
    tree(3.0, 3.4, 0.8); tree(1.0, 5.3, 0.9); tree(2.3, 4.4, 0.8)
    streetlamp(4.6, 2.3); streetlamp(3.3, 5.6)
elif PLACE == "cambridge":
    # MIT: the Great Dome over a columned front
    box(0.3, 0.5, 0.02, 3.2, 1.5, 1.2, "#D9D2C3")
    windows_front(0.4, 3.4, 2.0, [0.3, 0.75], 0.24, 0.3)
    for x in (1.35, 1.6, 1.85, 2.1, 2.35): cyl(x, 2.15, 0.02, 0.06, 1.2, "#EEEAE0")
    gable(1.2, 1.95, 1.22, 1.3, 0.35, 0.3, "#D9D2C3", along="y")
    cyl(1.9, 1.25, 1.22, 0.6, 0.35, "#D9D2C3", verts=32)
    sphere(1.9, 1.25, 1.57, 0.6, ROOFSNOW if SNOW else "#C5CBD1", 1, 1, 0.75)
    # Harvard: red brick hall with a white cupola
    box(5.0, 0.6, 0.02, 2.4, 1.4, 1.4, "#9E4B36", bevel=0.01); gable(5.0, 0.6, 1.42, 2.4, 1.4, 0.55, "#3E3B40", along="x")
    windows_front(5.1, 7.3, 2.0, [0.3, 0.85], 0.24, 0.34); windows_side(7.4, 0.7, 1.9, [0.3, 0.85], 0.24, 0.34)
    box(5.95, 1.05, 1.8, 0.5, 0.5, 0.5, "#FFFFFF"); box(6.02, 1.12, 2.3, 0.36, 0.36, 0.3, "#FFFFFF")
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.2, radius2=0.0, depth=0.6, location=(6.2, 1.3, 2.9)); put(bpy.context.object, mat("#FFFFFF"))
    # A rowing crew on the Charles
    box(1.2, 7.05, -0.05, 3.2, 0.14, 0.08, "#E9EEF2", bevel=0.03)
    for i in range(8):
        x = 1.5 + i * 0.36
        sphere(x, 7.12, 0.12, 0.06, "#C8372D" if i % 2 else "#2E5A87")
        tube([(x, 6.8, -0.07), (x + 0.05, 7.4, 0.06)], 0.01, "#F4F1E6")
    mesh([(6.0, 7.2, 0.0), (6.0, 7.2, 1.2), (6.6, 7.2, 0.05)], [(0, 1, 2)], "#FFFFFF")
    box(5.8, 7.05, -0.08, 0.9, 0.3, 0.1, "#F4F1E6", bevel=0.03)
    tree(3.0, 3.4, 0.8); tree(1.0, 5.3, 0.9); tree(2.3, 4.4, 0.8); tree(5.4, 3.4, 0.8); tree(7.5, 3.2, 0.8)
    streetlamp(4.6, 2.3); streetlamp(3.3, 5.6)
else:
    house(0.5, 0.5, 2.4, 1.8, 1.6, "#F7EBD8", "#D9734E")
    house(0.6, 3.4, 2.0, 1.6, 1.2, "#FFFFFF", "#5C7FA6", along="x", r=0.5)
    tower(5.0, 0.6, 1.6, 1.6, 3.0, "#DDE3EA")
    house(5.4, 3.7, 1.7, 1.4, 1.1, "#F2D6C2", "#B5523B", r=0.5)
    tree(3.0, 0.8); tree(7.5, 3.1, 0.9); tree(1.3, 5.6, 0.9); tree(2.9, 4.6, 0.8); tree(7.6, 0.6, 0.8)
    streetlamp(4.6, 2.3); streetlamp(3.3, 5.6)

# The buddy, facing the camera, dressed for the weather
bx, by = BUDDY; k = 1.7
f = Vector((0.7071, 0.7071, 0)); side = Vector((-0.7071, 0.7071, 0))
def at(fw, sd, z): p = Vector((bx, by, 0)) + f * fw * k + side * sd * k; return p.x, p.y, z * k
sphere(*at(0, 0, 0.45), 0.36 * k, "#FFB45E", 1, 1, 0.92, rough=0.5)
for sd in (-0.14, 0.14): sphere(*at(0.05, sd, 0.08), 0.1 * k, "#EE9640", 1.2, 1.2, 0.7)
for sd in (-0.2, 0.2): sphere(*at(0.27, sd, 0.43), 0.05 * k, "#FF7B7B", 1, 1, 0.6)
if NIGHT:  # sleepy closed eyes
    for sd in (-0.11, 0.11): sphere(*at(0.33, sd, 0.53), 0.05 * k, "#2A1A12", 1, 1, 0.22, rough=0.3)
elif WX == "clear":  # sunglasses
    for sd in (-0.12, 0.12): box(*[v - s for v, s in zip(at(0.33, sd, 0.53), (0.07 * k, 0.07 * k, 0.045 * k))], 0.14 * k, 0.14 * k, 0.09 * k, "#1E1E28", bevel=0.01, rough=0.15)
else:
    for sd in (-0.11, 0.11): sphere(*at(0.31, sd, 0.53), 0.045 * k, "#2A1A12", rough=0.2)
tube([at(0.33, -0.05, 0.43), at(0.345, 0, 0.415), at(0.33, 0.05, 0.43)], 0.008 * k, "#2A1A12")
if NIGHT or SNOW or RAIN or WX in ("cloudy", "fog"):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.3 * k, minor_radius=0.065 * k, location=at(0, 0, 0.27)); put(bpy.context.object, mat("#E5484D"))
if SNOW:
    sphere(*at(0, 0, 0.7), 0.27 * k, "#E5484D", 1, 1, 0.6); sphere(*at(0, 0, 0.92), 0.08 * k, "#FFFFFF")
if RAIN:
    cyl(*at(0, 0.38, 0.3), 0.015 * k, 0.95 * k, "#5B3A22")
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.62 * k, radius2=0.02, depth=0.32 * k, location=at(0, 0.38, 1.38)); put(bpy.context.object, mat("#E5484D", rough=0.4))

if NIGHT:  # a soft glow so the buddy reads at night
    l = bpy.data.lights.new("fill", "POINT"); l.energy = 160; l.color = (1.0, 0.85, 0.65); l.shadow_soft_size = 0.8
    o = bpy.data.objects.new("fill", l); sc.collection.objects.link(o); o.location = at(1.4, 0, 1.6)
# Sky over the town
def cloud(cx, cy, cz, color, s=1.0):
    for dx, dy, dz, r in [(0, 0, 0, .55), (.5, .1, -.1, .42), (-.5, -.1, -.12, .4), (.2, .3, .25, .4)]:
        sphere(cx + dx * s, cy + dy * s, cz + dz * s, r * s, color, rough=1)
CLOUD = "#8E99A8" if RAIN and not NIGHT else "#9AA3B8" if NIGHT else "#E4E8EE" if WX in ("cloudy", "snow", "fog") else "#FFFFFF"
spots = {"partly": [(1.0, 0.5, 5.2, 1.0), (5.5, -0.5, 6.0, 0.9)], "cloudy": [(0.6, 0.6, 5.3, 1.2), (3.6, -0.6, 5.9, 1.3), (6.4, -0.8, 5.0, 1.1)], "rain": [(0.6, 0.6, 5.3, 1.3), (3.6, -0.6, 5.9, 1.4), (6.4, -0.8, 5.0, 1.2)], "snow": [(0.6, 0.6, 5.3, 1.2), (3.6, -0.6, 5.9, 1.3), (6.4, -0.8, 5.0, 1.1)], "fog": [], "clear": []}
for cx, cy, cz, s in spots[WX]: cloud(cx, cy, cz, CLOUD, s)
if NIGHT and WX == "clear":
    sphere(0.2, -0.6, 6.4, 0.55, "#FFF1C4", emit=3.0)
    for i in range(14): sphere(rnd.uniform(-2, 4), rnd.uniform(-3, 2), rnd.uniform(4.5, 7.5), 0.04, "#FFFFFF", emit=6.0)
if RAIN:
    for i in range(170):
        x, y, z = rnd.uniform(0, N), rnd.uniform(0, N), rnd.uniform(0.3, 5.2)
        tube([(x, y, z), (x + 0.05, y + 0.05, z + 0.32)], 0.012, "#A9CDF2", emit=0.6 if NIGHT else 0.0, rough=0.2)
if SNOW:
    for i in range(220):
        sphere(rnd.uniform(0, N), rnd.uniform(0, N), rnd.uniform(0.3, 5.5), 0.045, "#FFFFFF", emit=0.4 if NIGHT else 0.0)
if WX == "fog":
    for z, y in [(0.7, 4.5), (1.4, 2.0), (2.2, 0.5)]:
        sphere(4.0, y, z, 3.6, "#FFFFFF", 1.4, 0.6, 0.12, alpha=0.26, rough=1)

# Light, world, camera
LIGHT = {"clear": (3.6, "#C9DDF0", 0.9), "partly": (3.0, "#C9DDF0", 0.9), "cloudy": (1.1, "#D8DDE3", 1.3), "fog": (0.9, "#E2E6EA", 1.4), "rain": (0.6, "#A9B4C2", 1.0), "snow": (1.3, "#E2E8EF", 1.2)}
energy, world, wstr = (1.2, "#3A4C88", 1.0) if NIGHT else LIGHT[WX]
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = energy; sun.angle = math.radians(8)
sun.color = (0.65, 0.75, 1.0) if NIGHT else (1.0, 0.95, 0.88)
so = bpy.data.objects.new("sun", sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), math.radians(10), math.radians(-30))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (*lin(world), 1); w.node_tree.nodes["Background"].inputs[1].default_value = wstr
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = 13.5
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
target = Vector((4, 4, 1.3)); d = 20
co.location = target + Vector((d * 0.70710678, d * 0.70710678, d * math.tan(math.radians(33))))
co.rotation_euler = (target - co.location).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.resolution_x = 900; sc.render.resolution_y = 900; sc.render.film_transparent = True
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("done", OUT)
