"""Digər insan personajları: şahzadə (kralın qızı), kral, mühafizəçilər, kəndlilər. 12–13-cü əsr İngiltərəsi.

Edwin-in baş/göz/əl sistemi təkrar istifadə olunur (eyni üslub və eyni riq), hər personajın öz
baş forması, burnu, saçı, geyimi və rəngləri var. İstifadə:
    import build_human as bh; bh.build_all()   (səhnə əvvəlcədən sıfırlanmalıdır)
"""
import bpy, bmesh, math, os, copy, importlib.util
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
EDWIN = os.path.join(ROOT, 'characters', 'edwin', 'build_edwin.py')
def _load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
rig = _load('rig', os.path.join(ROOT, 'tools', 'rig.py'))
PI = math.pi; sin, cos = math.sin, math.cos

# ---------------------------------------------------------------- personaj spesifikasiyaları
HEAD_F = [[-53, 4, 5, -4], [-48, 22, 28, -6], [-38, 32, 39, -6], [-24, 36, 43, -5], [-8, 37, 44, -4], [6, 35, 42, -2], [18, 30, 38, 0], [28, 23, 32, 2], [38, 15, 24, 4], [46, 9, 15, 5], [51, 4, 8, 6]]
HEAD_KING = [[-53, 4, 5, -4], [-48, 23, 29, -6], [-38, 35, 41, -6], [-24, 41, 46, -5], [-8, 43, 47, -4], [6, 44, 46, -2], [18, 43, 44, 0], [28, 39, 40, 2], [38, 32, 34, 5], [46, 22, 25, 7], [51, 10, 12, 8]]
HEAD_M = [[-53, 4, 5, -4], [-48, 22, 28, -6], [-38, 34, 40, -6], [-24, 39, 45, -5], [-8, 40, 46, -4], [6, 40, 44, -2], [18, 37, 41, 0], [28, 32, 36, 2], [38, 24, 28, 5], [46, 14, 19, 7], [51, 6, 10, 8]]
TS_GOWN = [[-430, 16, 13], [-420, 40, 20], [-406, 47, 24], [-390, 46, 27], [-372, 44, 27], [-350, 37, 23], [-330, 33, 21], [-300, 40, 26], [-250, 50, 33], [-180, 62, 41], [-100, 74, 49], [-30, 84, 56], [0, 86, 58]]
TS_KING = [[-430, 18, 15], [-420, 50, 24], [-406, 60, 30], [-386, 60, 34], [-350, 58, 40], [-318, 58, 43], [-290, 58, 41], [-250, 60, 41], [-180, 66, 44], [-100, 72, 48], [-20, 78, 52], [0, 78, 52]]

CHARS = {
  'Princess': dict(height=1.66, head=HEAD_F, nose=0.55, eye=1.12, torso=TS_GOWN, outfit='gown', hair='veil', expr='happy',
      pal=dict(skin='#F6D2B5', brow='#7a3d22', iris='#3d6fa8', hair='#9a4d2a', gown='#8fb3dd', mantle='#6d3f8c', trim='#d9ac3f', veil='#fbf6ea', shoe='#7a2e3b')),
  'King': dict(height=1.78, head=HEAD_KING, nose=1.25, eye=0.92, torso=TS_KING, outfit='robe', hair='king', expr='neutral',
      pal=dict(skin='#eab894', brow='#e8e4dc', iris='#4a5a6a', hair='#dcd6ca', gown='#8e2f2a', mantle='#2f3f7a', trim='#d9ac3f', fur='#f7f4ec', shoe='#2e221b')),
  'Guard1': dict(height=1.82, head=HEAD_M, nose=0.9, eye=0.95, outfit='guard', hair='helmet', expr='neutral', moustache=True,
      pal=dict(skin='#e2ac86', brow='#4a3020', iris='#4a3a2a', tunic='#b9a37a', trousers='#8d939a', wraps='#8d939a', boot='#3a2a20', rope='#5a3a26', leather='#5a3a26', patch='#b9a37a', surcoat='#9a2b2b', trim='#d9ac3f', mail='#9aa2ab')),
  'Guard2': dict(height=1.8, head=HEAD_M, nose=1.05, eye=0.95, outfit='guard', hair='helmet', expr='neutral',
      pal=dict(skin='#d9a27c', brow='#2a1a10', iris='#3a2a20', tunic='#b9a37a', trousers='#8d939a', wraps='#8d939a', boot='#3a2a20', rope='#5a3a26', leather='#5a3a26', patch='#b9a37a', surcoat='#9a2b2b', trim='#d9ac3f', mail='#9aa2ab')),
  'Villager1': dict(height=1.72, head=HEAD_M, nose=1.15, eye=0.95, outfit='tunic', hair='hood', expr='happy', beard='#6b4a2a',
      pal=dict(skin='#e4b08c', brow='#5a3a20', iris='#5a4a2a', tunic='#6e7a3a', trousers='#5a4636', wraps='#cbbd9a', boot='#4a3020', rope='#a8915e', leather='#6a4a30', patch='#5a6a30', hood='#8a4b2a')),
  'Villager2': dict(height=1.62, head=HEAD_F, nose=0.75, eye=1.0, torso=TS_GOWN, outfit='dress', hair='wimple', expr='neutral',
      pal=dict(skin='#f0c8a8', brow='#5a3520', iris='#4a6a3a', hair='#5a3520', gown='#a0694a', apron='#efe6d0', veil='#f6f1e4', shoe='#4a3020')),
  'Villager3': dict(height=1.68, head=HEAD_M, nose=1.3, eye=0.9, outfit='tunic', hair='bald', expr='neutral', beard='#e6e2da',
      pal=dict(skin='#e8b896', brow='#d8d4cc', iris='#5a6a7a', hair='#cfcac0', tunic='#5c6b7a', trousers='#6a5a46', wraps='#cbbd9a', boot='#3a2a20', rope='#a8915e', leather='#6a4a30', patch='#4a5a6a', cap='#ece4d0')),
}

def make_module(name, C):
    be = _load('be_' + name, EDWIN)
    sp = copy.deepcopy(be.SPEC); sp['height_m'] = C['height']; sp['head_slices'] = C['head']; sp['freckles'] = []
    pal = sp['palette']; pal.update({k: v for k, v in C['pal'].items() if k in pal or k in ('tunic', 'trousers', 'wraps', 'boot', 'rope', 'leather', 'patch')})
    if 'torso' in C: sp['torso_slices'] = C['torso']
    be.SPEC = sp; be.HS = sp['head_slices']; be.TS = sp['torso_slices']; be.K = C['height'] / sp['height_units']
    be.NOSE_SCALE = C['nose']; be.EYE_SCALE = C['eye']
    return be

def hexmat(be, name, hexcol, rough=0.7, **kw): return be.mat(name, hexcol, rough, **kw)

def open_loft(rings):
    verts, faces = [], []; n = len(rings[0])
    for r in rings: verts.extend(r)
    for i in range(len(rings) - 1):
        for j in range(n - 1):
            a = i * n + j; faces.append((a, a + 1, a + 1 + n, a + n))
    return verts, faces

# ---------------------------------------------------------------- saç və baş geyimləri
def shell_mesh(be, name, tmax, thick, material, coll, A=72, U=16, sub=2):
    """baş üstündə qabıq (saç, örpək, kapüşon, dəbilqə): tmax(a) — örtüyün sərhədi, thick(a,t) — qalınlıq"""
    outer, inner = [], []
    for ui in range(1, U + 1):
        u = ui / U; ro, ri = [], []
        for ai in range(A):
            a = -180 + 360 * ai / A; t = u * tmax(a)
            ro.append(be.H(*be.shellP(a, t, thick(a, t)))); ri.append(be.H(*be.shellP(a, t, -1.0)))
        outer.append(ro); inner.append(ri)
    verts = [v for r in outer for v in r]; no = len(verts); verts += [v for r in inner for v in r]
    verts += [be.H(*be.shellP(0, 0, thick(0, 0))), be.H(*be.shellP(0, 0, -1.0))]; PO, PI_ = len(verts) - 2, len(verts) - 1
    faces = []; n = A
    for i in range(U - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, a + n, b + n, b)); faces.append((no + a, no + b, no + b + n, no + a + n))
    for j in range(n): faces.append((PO, j, (j + 1) % n)); faces.append((PI_, no + (j + 1) % n, no + j))
    last = (U - 1) * n
    for j in range(n): a, b = last + j, last + (j + 1) % n; faces.append((a, b, no + b, no + a))
    return be.mesh_obj(name, verts, faces, coll, material, subsurf=sub)

def tmax_front(front, side, back, p=1.25):
    def f(a):
        x = abs(a) / 180.0
        return front + (side - front) * min(1, x * 2) ** p if x < 0.5 else side + (back - side) * ((x - 0.5) * 2) ** p
    return f

def hair_veil(be, C):
    hexmat(be, 'veil', C['pal']['veil'], 0.85, sheen=0.4); hexmat(be, 'trim', C['pal']['trim'], 0.3, spec=0.8)
    shell_mesh(be, 'Edwin_Hair', tmax_front(42, 70, 70), lambda a, t: 3.5, 'hair', 'Edwin')
    shell_mesh(be, 'Edwin_Veil', tmax_front(30, 96, 126), lambda a, t: 6 + 2 * (t / 120), 'veil', 'Edwin')
    # örpəyin çiyinlərə düşən hissəsi
    rings = []
    for y in (-470, -440, -410, -385):
        k = (y + 470) / 85; r = 44 + 26 * k; cz = -14 - 6 * k
        rings.append([be.B(r * sin(math.radians(a)), y, cz + r * 0.85 * cos(math.radians(a))) for a in range(80, 281, 10)])
    v, f = open_loft(rings); o = be.mesh_obj('Edwin_Drape', v, f, 'Edwin', 'veil', subsurf=2)
    so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 1.5 * be.K; o.modifiers.move(1, 0)
    # tac (circlet) və daşlar
    N = 48; pts = [be.H(*be.shellP(360 * j / N - 180, 40 + 14 * (abs(360 * j / N - 180) / 180), 8.5)) for j in range(N)]
    cu = bpy.data.curves.new('Circlet', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.8 * be.K
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    ob = bpy.data.objects.new('Edwin_Circlet', cu); be.link(ob, 'Edwin'); cu.materials.append(be.MATS['trim'])
    hexmat(be, 'gem_r', '#c0392b', 0.2, spec=0.9); hexmat(be, 'gem_b', '#3f7cc4', 0.2, spec=0.9)
    for a, m in ((0, 'gem_r'), (-28, 'gem_b'), (28, 'gem_b')):
        be.ellipsoid('Edwin_Gem', be.H(*be.shellP(a, 40 + 14 * abs(a) / 180, 10.5)), (2.6 * be.K,) * 3, 'Edwin', m, subsurf=1)
    # sol çiyindən önə düşən hörük
    path = [be.B(30, -455, 18), be.B(36, -425, 24), be.B(34, -395, 30), be.B(30, -365, 33), be.B(27, -335, 32), be.B(25, -310, 30)]
    for i in range(14):
        k = i / 13; f_ = k * (len(path) - 1); j = min(int(f_), len(path) - 2); p = path[j].lerp(path[j + 1], f_ - j)
        be.ellipsoid('Edwin_Braid', p, ((6.5 - 2 * k) * be.K, (5 - 1.5 * k) * be.K, 7 * be.K), 'Edwin', 'hair', rot=(0, 0.5 if i % 2 else -0.5, 0), subsurf=1)
    be.ellipsoid('Edwin_Braid', path[-1] + Vector((0, 0, -0.012)), (3 * be.K, 3 * be.K, 3 * be.K), 'Edwin', 'trim', subsurf=1)

def hair_king(be, C):
    hexmat(be, 'trim', C['pal']['trim'], 0.3, spec=0.8)
    shell_mesh(be, 'Edwin_Hair', tmax_front(26, 88, 120), lambda a, t: 5 + 4 * (t / 120) + 2 * max(0, sin(math.radians(a) * 9)), 'hair', 'Edwin')
    for s in (1, -1):   # çiyinə qədər yan tellər
        for i in range(4):
            a = s * (95 + i * 18)
            be.tube('Edwin_HairSide', [be.H(*be.shellP(a, 80, 6)), be.H(*be.shellP(a, 110, 9)), be.H(*be.shellP(a + s * 8, 132, 12))],
                    [8 * be.K, 7 * be.K, 2 * be.K], 'Edwin', 'hair', res=8)
    # saqqal: metaball ilə dolğun, ağ-boz
    mb = bpy.data.metaballs.new('BeardMeta'); mb.resolution = mb.render_resolution = 0.006; mb.threshold = 0.6
    mo = bpy.data.objects.new('BeardMeta', mb); bpy.context.scene.collection.objects.link(mo)
    def el(p, r):
        e = mb.elements.new(); e.type = 'ELLIPSOID'; m = max(r); e.co = p; e.radius = 1.74 * m * be.K; e.size_x, e.size_y, e.size_z = r[0] / m, r[1] / m, r[2] / m
    for x, y, out, r in ((0, 44, 6, (22, 14, 18)), (0, 60, 4, (20, 13, 18)), (0, 76, 0, (14, 10, 14)), (22, 30, 4, (12, 10, 16)), (-22, 30, 4, (12, 10, 16)), (32, 14, 2, (8, 9, 14)), (-32, 14, 2, (8, 9, 14))):
        el(be.surf(x, min(y, 51), out) + Vector((0, 0, -(max(0, y - 51)) * be.K)), (r[0], r[2], r[1]))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg)); bpy.data.objects.remove(mo)
    ob = bpy.data.objects.new('Edwin_Beard', me); be.link(ob, 'Edwin'); me.materials.clear(); me.materials.append(be.MATS['hair'])
    for p in me.polygons: p.use_smooth = True
    for s in (1, -1):
        be.tube('Edwin_Moustache', [be.surf(s * 2, 24, 9), be.surf(s * 14, 26, 8), be.surf(s * 24, 34, 6), be.surf(s * 27, 44, 4)], [3.5 * be.K, 4.5 * be.K, 3.5 * be.K, 1 * be.K], 'Edwin', 'hair')
    # tac: zərli halqa, zanbaq uclar və daşlar
    N = 48; pts = [be.H(*be.shellP(360 * j / N - 180, 30, 11)) for j in range(N)]
    cu = bpy.data.curves.new('Crown', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 3.2 * be.K; cu.extrude = 0
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    ob = bpy.data.objects.new('Edwin_Crown', cu); be.link(ob, 'Edwin'); cu.materials.append(be.MATS['trim'])
    hexmat(be, 'gem_r', '#c0392b', 0.2, spec=0.9)
    for i in range(6):
        a = -180 + 60 * i; base = be.H(*be.shellP(a, 30, 11)); up = Vector((0, 0, 16 * be.K))
        be.ellipsoid('Edwin_Fleur', base + up * 0.7, (4 * be.K, 4 * be.K, 9 * be.K), 'Edwin', 'trim', subsurf=1)
        be.ellipsoid('Edwin_Gem', base + Vector((0, 0, 1.5 * be.K)), (2.8 * be.K,) * 3, 'Edwin', 'gem_r', subsurf=1)

def hair_helmet(be, C):
    hexmat(be, 'mail', C['pal']['mail'], 0.45, spec=0.7); hexmat(be, 'steel', '#7d868f', 0.3, spec=0.9)
    shell_mesh(be, 'Edwin_Coif', tmax_front(36, 128, 140), lambda a, t: 4, 'mail', 'Edwin')
    shell_mesh(be, 'Edwin_Helmet', tmax_front(34, 52, 58), lambda a, t: 8 + 10 * max(0, 1 - t / 22), 'steel', 'Edwin')
    be.tube('Edwin_Nasal', [be.H(*be.shellP(0, 30, 9)), be.surf(0, -8, 8), be.surf(0, 6, 12)], [2.6 * be.K, 2.4 * be.K, 2 * be.K], 'Edwin', 'steel')
    if C.get('moustache'):
        hexmat(be, 'stache', C['pal']['brow'], 0.6)
        for s in (1, -1):
            be.tube('Edwin_Moustache', [be.surf(s * 2, 24, 8), be.surf(s * 13, 26, 7), be.surf(s * 22, 33, 5)], [3 * be.K, 3.5 * be.K, 1 * be.K], 'Edwin', 'stache')

def hair_hood(be, C):
    hexmat(be, 'hoodm', C['pal']['hood'], 0.9, sheen=0.4)
    shell_mesh(be, 'Edwin_Hood', tmax_front(30, 120, 150), lambda a, t: 7, 'hoodm', 'Edwin')
    rings = []
    for y in (-460, -430, -405, -385):
        k = (y + 460) / 75; r = 30 + 40 * k
        rings.append([be.B(r * sin(2 * PI * j / 32), y, -4 + r * 0.8 * cos(2 * PI * j / 32)) for j in range(33)])
    v, f = open_loft(rings); o = be.mesh_obj('Edwin_HoodCape', v, f, 'Edwin', 'hoodm', subsurf=2)
    so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 2 * be.K; o.modifiers.move(1, 0)
    beard(be, C)

def hair_bald(be, C):
    shell_mesh(be, 'Edwin_Hair', lambda a: 110 if abs(a) > 60 else 0.01, lambda a, t: 4 if t > 60 else 0, 'hair', 'Edwin')
    hexmat(be, 'capm', C['pal']['cap'], 0.9)
    shell_mesh(be, 'Edwin_Cap', tmax_front(38, 64, 70), lambda a, t: 5, 'capm', 'Edwin')
    beard(be, C)

def hair_wimple(be, C):
    hexmat(be, 'veil', C['pal']['veil'], 0.85, sheen=0.3)
    shell_mesh(be, 'Edwin_Wimple', tmax_front(32, 118, 135), lambda a, t: 6, 'veil', 'Edwin')
    N = 40; pts = []
    for j in range(N + 1):       # çənə altından keçən ağ zolaq
        a = math.radians(-100 + 200 * j / N); pts.append(be.surf(44 * sin(a), 34 + 18 * cos(a) ** 2, 4) if abs(sin(a)) < 0.9 else be.surf(40 * sin(a), 20, 4))
    be.tube('Edwin_Wimple', [be.surf(-38, 0, 5), be.surf(-30, 38, 5), be.surf(0, 52, 5), be.surf(30, 38, 5), be.surf(38, 0, 5)], [5 * be.K] * 5, 'Edwin', 'veil')

def beard(be, C):
    if not C.get('beard'): return
    hexmat(be, 'beardm', C['beard'], 0.7, sheen=0.3)
    mb = bpy.data.metaballs.new('BeardMeta'); mb.resolution = mb.render_resolution = 0.006; mb.threshold = 0.6
    mo = bpy.data.objects.new('BeardMeta', mb); bpy.context.scene.collection.objects.link(mo)
    for x, y, out, r in ((0, 44, 5, (18, 12, 14)), (0, 56, 3, (15, 10, 12)), (20, 30, 3, (10, 9, 12)), (-20, 30, 3, (10, 9, 12))):
        e = mb.elements.new(); e.type = 'ELLIPSOID'; m = max(r); e.co = be.surf(x, min(y, 51), out) + Vector((0, 0, -max(0, y - 51) * be.K))
        e.radius = 1.74 * m * be.K; e.size_x, e.size_y, e.size_z = r[0] / m, r[2] / m, r[1] / m
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mo.evaluated_get(dg)); bpy.data.objects.remove(mo)
    ob = bpy.data.objects.new('Edwin_Beard', me); be.link(ob, 'Edwin'); me.materials.clear(); me.materials.append(be.MATS['beardm'])
    for p in me.polygons: p.use_smooth = True

# ---------------------------------------------------------------- geyimlər
def body_loft(be, name, TS, material, N=48, folds=0.03, start=None):
    rings = []
    y0 = start if start is not None else TS[0][0]
    def ts(y):
        for a, b in zip(TS, TS[1:]):
            if y <= b[0]: k = (y - a[0]) / (b[0] - a[0]); return a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k
        return TS[-1][1], TS[-1][2]
    for y in range(int(y0), int(TS[-1][0]) + 1, 5):
        w, d = ts(y); f = folds * max(0, (y + 320) / 320)
        rings.append([be.B(w * (1 + f * sin(7 * 2 * PI * j / N + 0.7)) * sin(2 * PI * j / N), y, d * (1 + f * sin(7 * 2 * PI * j / N + 0.7)) * cos(2 * PI * j / N)) for j in range(N)])
    v, f = be.loft(rings); o = be.mesh_obj(name, v, f, 'Edwin', material, subsurf=2)
    so = o.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 2 * be.K; so.offset = -1; o.modifiers.move(1, 0)
    return o, ts

def arms_long(be, material, cuff_mat, flare=True):
    for s, side in ((1, 'L'), (-1, 'R')):
        be.tube(f'Edwin_Sleeve.{side}', [be.B(s * 40, -410, 0), be.B(s * 52, -400, 0), be.B(s * 62, -318, -6), be.B(s * 60, -244, 6)], [11 * be.K, 10 * be.K, 9.5 * be.K, 9 * be.K], 'Edwin', material)
        if flare:   # 12-ci əsr bliaut: biləkdə genişlənən uzun qol
            be.tube(f'Edwin_Cuff.{side}', [be.B(s * 60, -250, 6), be.B(s * 62, -225, 4), be.B(s * 66, -190, -2)], [10 * be.K, 17 * be.K, 22 * be.K], 'Edwin', material, cap=True)
            be.tube(f'Edwin_Cuff.{side}', [be.B(s * 60, -244, 6), be.B(s * 60.5, -240, 6)], [10.5 * be.K, 10.5 * be.K], 'Edwin', cuff_mat)
        else:
            be.tube(f'Edwin_Cuff.{side}', [be.B(s * 60.3, -250, 5.5), be.B(s * 60, -241, 6.2)], [11.5 * be.K, 11.5 * be.K], 'Edwin', cuff_mat)
        be.hand(s, side)

def outfit_gown(be, C, dress=False):
    P = C['pal']; hexmat(be, 'gown', P['gown'], 0.85, sheen=0.5); hexmat(be, 'shoe', P['shoe'], 0.5)
    if 'trim' in P: hexmat(be, 'trim', P['trim'], 0.3, spec=0.8)
    o, ts = body_loft(be, 'Edwin_Gown', C['torso'], 'gown', folds=0.04)
    for s in (1, -1): be.ellipsoid('Edwin_Shoe', be.B(s * 18, -6, 34), (9 * be.K, 22 * be.K, 7 * be.K), 'Edwin', 'shoe', subsurf=1)
    if dress:
        hexmat(be, 'apron', P['apron'], 0.9)
        rings = []
        for y in range(-330, -60, 10):
            w, d = ts(y); rings.append([be.B((w + 2) * sin(math.radians(a)), y, (d + 2) * cos(math.radians(a))) for a in range(-55, 56, 5)])
        v, f = open_loft(rings); be.mesh_obj('Edwin_Apron', v, f, 'Edwin', 'apron', subsurf=1)
        arms_long(be, 'gown', 'gown', flare=False)
        return
    # zərli kəmər (girdle) və boyun haşiyəsi
    w, d = ts(-330); N = 48
    cu = bpy.data.curves.new('Girdle', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 2.4 * be.K
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for j, p in enumerate(sp.points):
        a = 2 * PI * j / N; p.co = (*be.B((w + 2.5) * sin(a), -330 - 6 * cos(a), (d + 2.5) * cos(a)), 1)
    ob = bpy.data.objects.new('Edwin_Girdle', cu); be.link(ob, 'Edwin'); cu.materials.append(be.MATS['trim'])
    be.tube('Edwin_GirdleEnd', [be.B(0, -322, d + 3), be.B(2, -280, ts(-280)[1] + 3), be.B(0, -200, ts(-200)[1] + 3)], [2.2 * be.K, 2 * be.K, 1.8 * be.K], 'Edwin', 'trim')
    # mantiya: çiyinlərdən yerə, arxada, qızılı haşiyə ilə
    hexmat(be, 'mantle', P['mantle'], 0.8, sheen=0.6)
    rings = []
    for y in range(-418, 1, 12):
        w_, d_ = ts(y); k = (y + 418) / 418
        rings.append([be.B((w_ + 6 + 14 * k) * sin(math.radians(a)), y, (d_ + 6 + 10 * k) * cos(math.radians(a)) - 2) for a in range(62, 299, 6)])
    v, f = open_loft(rings); m = be.mesh_obj('Edwin_Mantle', v, f, 'Edwin', 'mantle', subsurf=2)
    so = m.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 2.5 * be.K; m.modifiers.move(1, 0)
    arms_long(be, 'gown', 'trim', flare=True)

def outfit_robe(be, C):
    outfit_gown(be, C)
    hexmat(be, 'fur', C['pal']['fur'], 0.95, sheen=0.8); hexmat(be, 'furspot', '#1c1a18', 0.8)
    # xəz yaxalıq
    N = 40; pts = [be.B(46 * sin(2 * PI * j / N), -418 + 4 * cos(2 * PI * j / N), 2 + 34 * cos(2 * PI * j / N)) for j in range(N)]
    cu = bpy.data.curves.new('Fur', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 9 * be.K
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    ob = bpy.data.objects.new('Edwin_FurCollar', cu); be.link(ob, 'Edwin'); cu.materials.append(be.MATS['fur'])
    for j in range(0, N, 3):
        q = pts[j]; be.ellipsoid('Edwin_FurSpot', q + (q - be.B(0, -418, 2)).normalized() * 9 * be.K, (2 * be.K, 2 * be.K, 4 * be.K), 'Edwin', 'furspot', subsurf=0)

def outfit_guard(be, C):
    be.tunic(); be.limbs(); be.belt()
    P = C['pal']; hexmat(be, 'surcoat', P['surcoat'], 0.85, sheen=0.4); hexmat(be, 'trim', P['trim'], 0.3, spec=0.8)
    o, ts = body_loft(be, 'Edwin_Surcoat', [[y, w + 3, d + 3] for y, w, d in be.TS if y >= -418], 'surcoat', folds=0.02)
    # sinədə qızılı aslan əvəzinə sadə zərli xaç
    w, d = ts(-370)
    be.tube('Edwin_Emblem', [be.B(0, -392, d + 1), be.B(0, -342, ts(-342)[1] + 1)], [3 * be.K] * 2, 'Edwin', 'trim')
    be.tube('Edwin_Emblem', [be.B(-14, -372, d + 1), be.B(14, -372, d + 1)], [3 * be.K] * 2, 'Edwin', 'trim')
    # nizə (sağ əldə)
    hexmat(be, 'wood', '#7a5133', 0.7); hexmat(be, 'steel', '#7d868f', 0.3, spec=0.9)
    be.tube('Edwin_Spear', [be.B(-58, -30, 14), be.B(-61, -210, 12), be.B(-64, -640, 8)], [2.6 * be.K] * 3, 'Edwin', 'wood')
    be.ellipsoid('Edwin_SpearTip', be.B(-64, -665, 8), (3.5 * be.K, 3 * be.K, 22 * be.K), 'Edwin', 'steel', subsurf=1)

def build_char(name, scene_x=0.0, scene_y=0.0, extra_mouths=(), mouth_sets=None):
    C = CHARS[name]; be = make_module(name, C)
    before = set(o.name for o in bpy.context.scene.objects)
    be.materials()
    P = C['pal']
    if 'gown' in P: pass
    E = be.SPEC['expressions'][C.get('expr', 'neutral')]
    be.head(); be.ears(); be.nose(); be.eyes(E); be.brows(E)
    def _mouth(ex):
        bf = set(o.name for o in bpy.context.scene.objects); be.mouth(be.SPEC['expressions'][ex])
        return [o for o in bpy.context.scene.objects if o.name not in bf]
    sets = {C.get('expr', 'neutral'): _mouth(C.get('expr', 'neutral'))}
    for ex in extra_mouths:
        if ex not in sets: sets[ex] = _mouth(ex)
    if mouth_sets is not None: mouth_sets.update(sets)
    {'veil': hair_veil, 'king': hair_king, 'helmet': hair_helmet, 'hood': hair_hood, 'bald': hair_bald, 'wimple': hair_wimple}[C['hair']](be, C)
    if C['outfit'] == 'gown': outfit_gown(be, C)
    elif C['outfit'] == 'dress': outfit_gown(be, C, dress=True)
    elif C['outfit'] == 'robe': outfit_robe(be, C)
    elif C['outfit'] == 'guard': outfit_guard(be, C)
    else: be.tunic(); be.limbs(); be.belt()
    bpy.context.view_layer.update()
    new = [o for o in bpy.context.scene.objects if o.name not in before]
    for o in new:
        if o.name.startswith('Edwin_'): o.name = name + '_' + o.name[6:]
    if mouth_sets is not None:
        for k in list(mouth_sets): mouth_sets[k] = [o.name for o in mouth_sets[k]]
    rig.convert_curves([o for o in new if o.name in bpy.context.scene.objects and bpy.context.scene.objects[o.name].type == 'CURVE'] if False else [o for o in bpy.context.scene.objects if o.name.startswith(name + '_') and o.type == 'CURVE'])
    rules = {'Spear': 'hand.R', 'SpearTip': 'hand.R', 'Emblem': ['chest', 'spine'], 'GirdleEnd': ['hips', 'spine'], 'Mantle': ['chest', 'spine', 'hips', 'thigh.L', 'thigh.R'],
             'Apron': ['hips', 'spine', 'thigh.L', 'thigh.R'], 'FurCollar': ['chest', 'neck'], 'FurSpot': ['chest', 'neck'], 'HoodCape': ['chest', 'neck', 'head'],
             'Drape': ['chest', 'neck', 'head'], 'Shoe': ['shin.*', 'foot.*'], 'Gown': ['hips', 'spine', 'chest', 'neck', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'shoulder.L', 'shoulder.R'],
             'Braid': 'chest'}
    arm = rig.rig_human(name, be.B, 1.0, extra_rules=rules)
    arm.location = (scene_x, scene_y, 0)
    return arm, be

def build_all(positions=None):
    arms = {}
    for i, n in enumerate(CHARS):
        x, y = (positions or {}).get(n, (i * 1.2 - 3.6, 0))
        arms[n] = build_char(n, x, y)[0]
    return arms
