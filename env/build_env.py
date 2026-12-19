"""Məkan: 12–13-cü əsr İngiltərə qalası önündə bazar meydanı.
Qala divarı və darvaza qüllələri, arxada kral sarayı (donjon), bazar tövlələri, quyu, ot tayası, çəlləklər, ağaclar, təpələr.
Bütün ölçülər metrlədir. Aksiyanın mərkəzi (0, 0); qala divarı y = +12-də.
"""
import bpy, bmesh, math, random
from mathutils import Vector

PI = math.pi
MATS = {}
def mat(name, rgb, rough=0.8, spec=0.2, brick=None, noise=None, emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    lin = lambda c: tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)
    col = lin(rgb); b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if brick:   # daş hörgü
        geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); add = nt.nodes.new('ShaderNodeMath')
        comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(geo.outputs['Position'], sep.inputs['Vector'])
        nt.links.new(sep.outputs['X'], add.inputs[0]); nt.links.new(sep.outputs['Y'], add.inputs[1])
        nt.links.new(add.outputs['Value'], comb.inputs['X']); nt.links.new(sep.outputs['Z'] if name != 'cobble' else sep.outputs['Y'], comb.inputs['Y'])
        if name == 'cobble': nt.links.new(sep.outputs['X'], comb.inputs['X'])
        br = nt.nodes.new('ShaderNodeTexBrick')
        br.inputs['Scale'].default_value = brick; br.inputs['Mortar Size'].default_value = 0.025
        br.inputs['Color1'].default_value = (*col, 1); br.inputs['Color2'].default_value = (*[c * 0.82 for c in col], 1)
        br.inputs['Mortar'].default_value = (*[c * 0.55 for c in col], 1)
        nt.links.new(comb.outputs['Vector'], br.inputs['Vector']); nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    elif noise:
        geo = nt.nodes.new('ShaderNodeNewGeometry'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (*[c * 0.8 for c in col], 1); ramp.color_ramp.elements[1].color = (*[min(1, c * 1.12) for c in col], 1)
        nt.links.new(geo.outputs['Position'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*col, 1); MATS[name] = m; return m

def hexc(h): h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

COLL = None
def put(ob, material=None, smooth=False):
    COLL.objects.link(ob)
    if material: ob.data.materials.append(MATS[material] if isinstance(material, str) else material)
    if smooth and ob.type == 'MESH':
        for p in ob.data.polygons: p.use_smooth = True
    return ob

def box(name, c, size, material, bevel=0.0, rot=(0, 0, 0)):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2.0); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()   # size = yarım ölçülər
    ob = bpy.data.objects.new(name, me); ob.location = c; ob.scale = size; ob.rotation_euler = rot; put(ob, material)
    if bevel:
        m = ob.modifiers.new('Bevel', 'BEVEL'); m.width = bevel; m.segments = 2; m.limit_method = 'NONE'
    return ob

def cyl(name, c, r, h, material, seg=24, r2=None, rot=(0, 0, 0), smooth=True):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = c; ob.rotation_euler = rot; put(ob, material, smooth); return ob

def sphere(name, c, r, material, scale=(1, 1, 1), seg=16):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2 + 2, radius=r)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = c; ob.scale = scale; put(ob, material, True); return ob

def materials():
    mat('ground', hexc('#8a9a5a'), 0.95, noise=1.2); mat('cobble', hexc('#a89a82'), 0.9, brick=2.2)
    mat('stone', hexc('#b8ad98'), 0.9, brick=1.6); mat('stone_d', hexc('#8f8676'), 0.9, brick=1.6)
    mat('roof', hexc('#5a6a8a'), 0.7); mat('roof_red', hexc('#9a4a32'), 0.8); mat('wood', hexc('#7a5133'), 0.8, noise=6)
    mat('wood_d', hexc('#4f3423'), 0.8); mat('dark', hexc('#1c1612'), 1.0); mat('iron', hexc('#3a3a3e'), 0.4, spec=0.7)
    mat('hay', hexc('#e3c262'), 0.9, noise=12); mat('cloth_r', hexc('#b8453a'), 0.9); mat('cloth_w', hexc('#efe6cf'), 0.9)
    mat('cloth_b', hexc('#3f5f9a'), 0.9); mat('cloth_y', hexc('#e2b13c'), 0.9); mat('leaf', hexc('#5f9442'), 0.9, noise=4)
    mat('leaf_d', hexc('#4a7a36'), 0.9, noise=4); mat('trunk', hexc('#6a4a30'), 0.9); mat('hill', hexc('#9fbf78'), 0.95, noise=0.4)
    mat('apple', hexc('#d33a2c'), 0.4, spec=0.5); mat('bread', hexc('#c98a46'), 0.8); mat('pumpkin', hexc('#e07a2a'), 0.6)
    mat('flower_r', hexc('#d63a3a'), 0.6); mat('flower_y', hexc('#f2d04a'), 0.6); mat('stem', hexc('#4c8a3a'), 0.7)
    mat('water', hexc('#4a7a9a'), 0.1, spec=0.8); mat('gold', hexc('#d9ac3f'), 0.3, spec=0.9)

def crenellate(name, x0, x1, y, z, depth, material, step=1.1):
    x = x0
    while x < x1 - 0.3:
        box(name, (x + 0.35, y, z + 0.4), (0.35, depth / 2, 0.4), material); x += step

def tower(name, c, r, h, roof='roof'):
    cyl(name, (c[0], c[1], h / 2), r, h, 'stone', seg=28)
    cyl(name + 'Ring', (c[0], c[1], h + 0.25), r * 1.12, 0.5, 'stone_d', seg=28)
    cyl(name + 'Roof', (c[0], c[1], h + 0.5 + r * 1.2), r * 1.2, r * 2.4, roof, seg=28, r2=0.0)
    flag(name + 'Flag', (c[0], c[1], h + 0.5 + r * 2.4))

def flag(name, base, col='cloth_r'):
    cyl(name + 'Pole', (base[0], base[1], base[2] + 0.6), 0.04, 1.2, 'wood_d', seg=8)
    bm = bmesh.new(); vs = []
    for i in range(7):
        for j in range(2):
            vs.append(bm.verts.new((i * 0.13, 0.02 * math.sin(i * 1.4), j * 0.5)))
    bm.verts.ensure_lookup_table()
    for i in range(6): bm.faces.new((vs[i * 2], vs[i * 2 + 2], vs[i * 2 + 3], vs[i * 2 + 1]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); ob.location = (base[0] + 0.04, base[1], base[2] + 0.65); put(ob, col, True)
    m = ob.modifiers.new('Solid', 'SOLIDIFY'); m.thickness = 0.01

def castle():
    # ön divar və darvaza
    for x0, x1 in ((-26, -3.2), (3.2, 26)):
        box('Wall', ((x0 + x1) / 2, 12, 2.6), ((x1 - x0) / 2, 0.8, 2.6), 'stone')
        crenellate('Merlon', x0, x1, 12, 5.2, 1.6, 'stone')
    box('GateWall', (0, 12, 5.0), (3.2, 0.8, 1.0), 'stone'); crenellate('Merlon', -3.2, 3.2, 12, 6.0, 1.6, 'stone')
    for x in (-3.6, 3.6): tower('GateTower', (x, 12), 1.6, 7.5)
    for x in (-18, 18): tower('Tower', (x, 12.2), 2.0, 8.5, 'roof_red')
    # darvaza tağı: qaranlıq keçid + taxta qapılar + barmaqlıq
    box('GateDark', (0, 12.05, 1.8), (1.6, 0.79, 1.8), 'dark')
    cyl('GateArch', (0, 12.05, 3.6), 1.6, 1.58, 'dark', seg=32, rot=(PI / 2, 0, 0))
    for s in (-1, 1): box('GateDoor', (s * 2.2, 11.05, 1.8), (0.62, 0.08, 1.8), 'wood', rot=(0, 0, s * 0.9))
    for i in range(7): box('Portcullis', (-1.35 + i * 0.45, 11.3, 4.4), (0.04, 0.04, 0.9), 'iron')
    # saray (donjon) divarın arxasında
    box('Keep', (0, 21, 7), (7, 5, 7), 'stone_d'); crenellate('KeepMerlon', -7, 7, 16, 14, 0.8, 'stone_d')
    for x, y in ((-7, 16), (7, 16), (-7, 26), (7, 26)): tower('KeepTower', (x, y), 1.8, 16, 'roof')
    box('Hall', (0, 18.5, 3.5), (9, 3, 3.5), 'stone'); box('HallRoof', (0, 18.5, 7.6), (9.3, 3.2, 0.6), 'roof_red', rot=(0, 0, 0))
    for i in range(5): box('Window', (-6 + i * 3, 15.48, 4.6), (0.4, 0.05, 0.9), 'dark')
    for x in (-10, -4, 4, 10): flag('WallFlag', (x, 12, 5.2), 'cloth_b' if x % 8 else 'cloth_r')

def stall(name, c, awning=('cloth_r', 'cloth_w'), goods='apple', rot=0.0):
    g = []
    for dx in (-1.1, 1.1):
        for dy in (-0.55, 0.55): g.append(cyl(name + 'Post', (c[0] + dx, c[1] + dy, 1.2), 0.05, 2.4, 'wood_d', seg=8))
    g.append(box(name + 'Table', (c[0], c[1] - 0.2, 0.85), (1.15, 0.45, 0.06), 'wood', bevel=0.02))
    g.append(box(name + 'Front', (c[0], c[1] - 0.62, 0.45), (1.15, 0.04, 0.4), 'wood'))
    for i in range(8):   # zolaqlı tent
        x = c[0] - 1.3 + i * 0.325
        g.append(box(name + 'Awning', (x + 0.16, c[1] - 0.1, 2.42), (0.163, 0.85, 0.03), awning[i % 2], rot=(0.18, 0, 0)))
    r = random.Random(hash(name) % 1000)
    for i in range(14):
        x = c[0] - 0.95 + r.random() * 1.9; y = c[1] - 0.45 + r.random() * 0.45
        if goods == 'apple': g.append(sphere(name + 'Apple', (x, y, 0.95), 0.06, 'apple'))
        elif goods == 'bread': g.append(sphere(name + 'Bread', (x, y, 0.95), 0.1, 'bread', (1.4, 1, 0.7)))
        elif goods == 'pumpkin': g.append(sphere(name + 'Pumpkin', (x, y, 0.98), 0.12, 'pumpkin', (1, 1, 0.8)))
        elif goods == 'flower':
            g.append(cyl(name + 'Stem', (x, y, 1.0), 0.008, 0.25, 'stem', seg=6)); g.append(sphere(name + 'Flower', (x, y, 1.14), 0.04, 'flower_r' if i % 3 else 'flower_y'))
    if goods == 'flower':
        g.append(cyl(name + 'Bucket', (c[0] + 0.7, c[1] - 0.2, 0.98), 0.14, 0.22, 'wood', seg=16))
    if rot:
        piv = Vector((c[0], c[1], 0))
        for o in g:
            o.location = piv + (o.location - piv) @ __import__('mathutils').Matrix.Rotation(-rot, 3, 'Z'); o.rotation_euler.z += rot

def haystack(c):
    mb = bpy.data.metaballs.new('HayMeta'); mb.resolution = mb.render_resolution = 0.08; mb.threshold = 0.6
    ob = bpy.data.objects.new('HayMeta', mb); bpy.context.scene.collection.objects.link(ob)
    for (x, y, z, r) in ((0, 0, 0.5, 1.2), (0.5, 0.2, 0.4, 0.9), (-0.5, 0.1, 0.4, 0.9), (0, 0.1, 1.0, 0.9), (0.2, -0.3, 0.3, 0.8)):
        e = mb.elements.new(); e.co = (c[0] + x, c[1] + y, z); e.radius = r
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob)
    o = bpy.data.objects.new('Haystack', me); put(o, 'hay', True)
    for v in me.vertices:
        if v.co.z < 0: v.co.z = 0
    d = o.modifiers.new('Displace', 'DISPLACE'); tx = bpy.data.textures.new('HayTex', 'CLOUDS'); tx.noise_scale = 0.08; d.texture = tx; d.strength = 0.08
    return o

def well(c):
    cyl('WellRing', (c[0], c[1], 0.45), 0.75, 0.9, 'stone', seg=28)
    cyl('WellWater', (c[0], c[1], 0.8), 0.6, 0.05, 'water', seg=28)
    for s in (-1, 1): cyl('WellPost', (c[0] + s * 0.7, c[1], 1.3), 0.06, 1.8, 'wood_d', seg=8)
    cyl('WellBeam', (c[0], c[1], 2.15), 0.06, 1.6, 'wood_d', seg=8, rot=(0, PI / 2, 0))
    for s in (-1, 1): box('WellRoof', (c[0], c[1] + s * 0.42, 2.5), (0.95, 0.5, 0.04), 'roof_red', rot=(s * 0.7, 0, 0))

def tree(c, s=1.0):
    cyl('TreeTrunk', (c[0], c[1], 1.2 * s), 0.18 * s, 2.4 * s, 'trunk', seg=10, r2=0.12 * s)
    r = random.Random(int(c[0] * 7 + c[1] * 13))
    for i in range(5):
        sphere('TreeLeaf', (c[0] + (r.random() - .5) * 1.4 * s, c[1] + (r.random() - .5) * 1.4 * s, (2.8 + r.random() * 1.0) * s), (0.9 + r.random() * 0.5) * s, 'leaf' if i % 2 else 'leaf_d', seg=12)

def props():
    r = random.Random(4)
    for (x, y) in ((-7.5, 5.5), (-7.0, 6.1), (8.2, 4.2), (8.8, 4.9), (-3.5, 8.5)):
        cyl('Barrel', (x, y, 0.45), 0.35, 0.9, 'wood', seg=16)
        for z in (0.15, 0.75): cyl('BarrelHoop', (x, y, z), 0.36, 0.05, 'iron', seg=16)
    for (x, y) in ((-6, 7.5), (6.8, 7.2), (-8.2, 3.8)):
        box('Crate', (x, y, 0.35), (0.35, 0.35, 0.35), 'wood', bevel=0.02)
    # cart with hay next to haystack
    box('CartBed', (7.4, 2.2, 0.75), (1.0, 0.6, 0.08), 'wood')
    for s in (-1, 1): cyl('CartWheel', (7.4 - 0.5, 2.2 + s * 0.68, 0.45), 0.45, 0.08, 'wood_d', seg=20, rot=(PI / 2, 0, 0))

def ground():
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=60); me = bpy.data.meshes.new('Ground'); bm.to_mesh(me); bm.free()
    put(bpy.data.objects.new('Ground', me), 'ground')
    bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1); me = bpy.data.meshes.new('Square'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Square', me); o.scale = (13, 7, 1); o.location = (0, 4.5, 0.01); put(o, 'cobble')
    o = bpy.data.objects.new('Road', me.copy()); o.scale = (2.2, 12, 1); o.location = (0, -8, 0.005); put(o, 'cobble')
    for (x, y, r) in ((-30, 45, 18), (5, 55, 22), (35, 48, 16), (-45, 20, 14), (45, 15, 14)):
        sphere('Hill', (x, y, -r * 0.55), r, 'hill', (1.4, 1, 1), seg=24)

def sky(scene):
    w = scene.world or bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True; nt = w.node_tree
    bg = nt.nodes['Background']; tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[0].color = (0.85, 0.8, 0.68, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.35, 0.58, 0.85, 1)
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = -1; mp.inputs['From Max'].default_value = 1
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac']); nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.8
    sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.2; sun.angle = math.radians(6); sun.color = (1, 0.95, 0.86)
    so = bpy.data.objects.new('Sun', sun); scene.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))

def build(scene=None):
    global COLL
    scene = scene or bpy.context.scene
    COLL = bpy.data.collections.new('Environment'); scene.collection.children.link(COLL)
    materials(); ground(); castle()
    stall('StallFlowers', (-4.2, 3.6), ('cloth_y', 'cloth_w'), 'flower')
    stall('StallApples', (-7.6, 1.6), ('cloth_r', 'cloth_w'), 'apple', rot=0.6)
    stall('StallBread', (4.0, 6.5), ('cloth_b', 'cloth_w'), 'bread')
    stall('StallVeg', (8.4, 0.2), ('cloth_r', 'cloth_y'), 'pumpkin', rot=-0.6)
    haystack((5.6, 2.6)); well((0.8, 7.4)); props()
    for c in ((-11, 6), (11, 7), (-13, -2), (14, -1), (-9, 9.5)): tree(c, 1.1)
    sky(scene)
    return COLL
