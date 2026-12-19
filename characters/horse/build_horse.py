"""At — seriyanın "bəla"sı. Blender 5.3 skripti.

Dizayn: qırmızı-qəhvəyi (bay) at, qara-qəhvəyi yal/quyruq və ayaq ucları, alında ildırım kimi əyri ağ zolaq,
sol ön ayaqda ağ corab, iri badam gözlər (kəhrəba göz bəbəyi, ağır üst qapaqlar), ifadəli qaşlar,
bir tərəfə daranmış laylı yal və bir gözün üstünə düşən kəkil (Edwin-in kəkilinə qafiyə), zərli tunc düyməli yüyən.
Ölçülər metrlədir; at -Y istiqamətinə baxır. Yəhər yeri (withers) 1.48 m.
"""
import bpy, bmesh, math, os, sys, importlib.util
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def _load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
be = _load('build_edwin', os.path.join(ROOT, 'characters', 'edwin', 'build_edwin.py'))
rig = _load('rig', os.path.join(ROOT, 'tools', 'rig.py'))
V = Vector; PI = math.pi
PAL = {'coat': '#9a4f2a', 'coat_d': '#7a3b1e', 'points': '#2e1c14', 'mane': '#261611', 'mane_l': '#5a3424', 'muzzle': '#b8805a',
       'blaze': '#f3ece0', 'hoof': '#2a221d', 'iris': '#d39a2a', 'leather': '#4a2c1c', 'bronze': '#c79a3a'}

def materials():
    be.mat('h_coat', PAL['coat'], 0.5, sheen=0.3); be.mat('h_points', PAL['points'], 0.6)
    be.mat('h_mane', PAL['mane'], 0.45, sheen=0.5, spec=0.5); be.mat('h_muzzle', PAL['muzzle'], 0.6)
    be.mat('h_blaze', PAL['blaze'], 0.6); be.mat('h_hoof', PAL['hoof'], 0.4)
    be.mat('h_iris', PAL['iris'], 0.3, spec=0.6); be.mat('h_leather', PAL['leather'], 0.55); be.mat('h_bronze', PAL['bronze'], 0.3, spec=0.8)
    for n in ('eye_white', 'pupil', 'mouth', 'teeth', 'tongue', 'nostril'):
        if n not in be.MATS: be.materials()

def meta_mesh(name, elements, material, res=0.012):
    mb = bpy.data.metaballs.new(name + 'Meta'); mb.resolution = mb.render_resolution = res; mb.threshold = 0.6
    ob = bpy.data.objects.new(name + 'Meta', mb); bpy.context.scene.collection.objects.link(ob)
    for p, r in elements:
        m = max(r); e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = p
        e.radius = 1.74 * m; e.size_x, e.size_y, e.size_z = r[0] / m, r[1] / m, r[2] / m
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); bpy.data.objects.remove(ob)
    o = bpy.data.objects.new(name, me); be.link(o, 'Horse'); me.materials.clear(); me.materials.append(be.MATS[material])
    for p in me.polygons: p.use_smooth = True
    return o

# ---------------------------------------------------------------- skelet (metr)
BONES = {
    'root': ((0, 0, 0), (0, -0.4, 0), None),
    'pelvis': ((0, 0.55, 1.24), (0, 0.08, 1.3), 'root'),
    'spine': ((0, 0.08, 1.3), (0, -0.42, 1.36), 'pelvis'),
    'neck1': ((0, -0.46, 1.4), (0, -0.66, 1.66), 'spine'),
    'neck2': ((0, -0.66, 1.66), (0, -0.8, 1.92), 'neck1'),
    'head': ((0, -0.8, 1.92), (0, -1.2, 1.7), 'neck2'),
    'jaw': ((0, -0.95, 1.78), (0, -1.2, 1.64), 'head'),
    'ear.L': ((0.07, -0.82, 2.02), (0.1, -0.8, 2.2), 'head'), 'ear.R': ((-0.07, -0.82, 2.02), (-0.1, -0.8, 2.2), 'head'),
    'tail1': ((0, 0.68, 1.3), (0, 0.84, 1.18), 'pelvis'), 'tail2': ((0, 0.84, 1.18), (0, 0.92, 0.92), 'tail1'),
    'tail3': ((0, 0.92, 0.92), (0, 0.95, 0.62), 'tail2'),
}
for side, k in (('L', 1), ('R', -1)):
    BONES[f'f_upper.{side}'] = ((k * 0.15, -0.38, 1.05), (k * 0.16, -0.4, 0.62), 'spine')
    BONES[f'f_cannon.{side}'] = ((k * 0.16, -0.4, 0.62), (k * 0.16, -0.4, 0.2), f'f_upper.{side}')
    BONES[f'f_hoof.{side}'] = ((k * 0.16, -0.4, 0.2), (k * 0.16, -0.45, 0.03), f'f_cannon.{side}')
    BONES[f'h_upper.{side}'] = ((k * 0.15, 0.45, 1.08), (k * 0.16, 0.56, 0.66), 'pelvis')
    BONES[f'h_cannon.{side}'] = ((k * 0.16, 0.56, 0.66), (k * 0.16, 0.5, 0.2), f'h_upper.{side}')
    BONES[f'h_hoof.{side}'] = ((k * 0.16, 0.5, 0.2), (k * 0.16, 0.45, 0.03), f'h_cannon.{side}')

def body():
    E = [((0, -0.36, 1.2), (0.22, 0.26, 0.3)), ((0, -0.05, 1.2), (0.26, 0.34, 0.29)), ((0, 0.4, 1.24), (0.25, 0.26, 0.29)),
         ((0, 0.58, 1.27), (0.2, 0.14, 0.2)), ((0, -0.44, 1.4), (0.1, 0.14, 0.12)), ((0, -0.3, 0.98), (0.17, 0.18, 0.12)),
         ((0, -0.58, 1.55), (0.1, 0.13, 0.17)), ((0, -0.68, 1.72), (0.085, 0.1, 0.14)), ((0, -0.77, 1.86), (0.075, 0.08, 0.1)),
         # baş: kəllə + yanaqlar + ağız hissəsi
         ((0, -0.86, 1.93), (0.095, 0.12, 0.1)), ((0, -0.92, 1.84), (0.1, 0.11, 0.09)), ((0, -1.04, 1.78), (0.085, 0.1, 0.08))]
    for k in (1, -1):
        E += [((k * 0.1, -0.38, 1.02), (0.08, 0.12, 0.13)), ((k * 0.11, 0.45, 1.12), (0.1, 0.16, 0.16))]
    return meta_mesh('Horse_Body', E, 'h_coat', 0.014)

def head_parts():
    ob = meta_mesh('Horse_Muzzle', [((0, -1.13, 1.74), (0.085, 0.1, 0.085)), ((0, -1.07, 1.69), (0.08, 0.08, 0.06))], 'h_muzzle', 0.008)
    # ildırım zolağı (ağ, əyri)
    pts = [V((0.0, -0.92, 2.01)), V((0.02, -0.98, 1.95)), V((-0.015, -1.04, 1.9)), V((0.012, -1.1, 1.84)), V((0.0, -1.16, 1.8))]
    be.tube('Horse_Blaze', pts, [0.012, 0.016, 0.014, 0.012, 0.006], 'Horse', 'h_blaze', res=6)
    for k, side in ((1, 'L'), (-1, 'R')):
        be.ellipsoid(f'Horse_Nostril.{side}', V((k * 0.04, -1.215, 1.74)), (0.012, 0.01, 0.018), 'Horse', 'nostril', subsurf=0)
        # qulaq
        e = be.ellipsoid(f'Horse_Ear.{side}', V((k * 0.085, -0.81, 2.1)), (0.035, 0.02, 0.09), 'Horse', 'h_coat', rot=(0, k * -0.25, 0))
    # yüyən: burun qayışı, yanaq qayışları, tunc düymələr
    N = 24; cu = bpy.data.curves.new('Horse_Noseband', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.008
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for j, p in enumerate(sp.points):
        a = 2 * PI * j / N; p.co = (0.095 * math.cos(a), -1.08 + 0.085 * math.sin(a) * 0.9, 1.775 + 0.02 * math.sin(a), 1)
    o = bpy.data.objects.new('Horse_Noseband', cu); be.link(o, 'Horse'); cu.materials.append(be.MATS['h_leather'])
    for k in (1, -1):
        be.tube('Horse_Cheekstrap', [V((k * 0.095, -1.06, 1.78)), V((k * 0.1, -0.92, 1.88)), V((k * 0.085, -0.82, 2.0))], [0.008] * 3, 'Horse', 'h_leather')
        for p in (V((k * 0.1, -1.0, 1.82)), V((k * 0.1, -0.9, 1.9))):
            be.ellipsoid('Horse_Stud', p + V((k * 0.008, 0, 0)), (0.008, 0.018, 0.018), 'Horse', 'h_bronze', subsurf=0)
    be.tube('Horse_Browband', [V((0.085, -0.82, 2.0)), V((0, -0.9, 2.02)), V((-0.085, -0.82, 2.0))], [0.008] * 3, 'Horse', 'h_leather')

EXPR = {
    'neutral': {'lid': 0.32, 'br': (0, 0), 'look': (0, 0), 'm': 'line'},
    'smirk': {'lid': 0.45, 'br': (0.02, -0.01), 'look': (0.6, 0), 'm': 'smirk'},
    'suspicious': {'lid': 0.6, 'br': (-0.015, 0.02), 'look': (0.9, 0), 'm': 'line'},
    'evil': {'lid': 0.5, 'br': (-0.03, -0.03), 'look': (0, 0), 'm': 'grin'},
    'innocent': {'lid': 0.05, 'br': (0.025, 0.025), 'look': (0, -0.5), 'm': 'small', 'pu': 1.4},
    'shocked': {'lid': 0.0, 'br': (0.04, 0.04), 'look': (0, 0), 'm': 'open', 'pu': 0.5},
}
def face(ex='neutral'):
    E = EXPR[ex]
    for k, side in ((1, 'L'), (-1, 'R')):
        c = V((k * 0.072, -0.97, 1.93)); n = V((k * 0.55, -0.83, 0.1)).normalized(); R = 0.034
        be.ellipsoid(f'Horse_Eye.{side}', c, (R * 0.9, R, R * 0.85), 'Face', 'eye_white')
        look = V((E['look'][0] * 0.4 * -k * 0 + E['look'][0] * 0.4, 0, -E['look'][1] * 0.3))
        d = (n + look).normalized(); q = d.to_track_quat('-Y', 'Z')
        aim = bpy.data.objects.new(f'Horse_EyeAim.{side}', None); bpy.context.scene.collection.objects.link(aim); aim.location = c
        pu = E.get('pu', 1.0)
        for nm, r, z, m in (('Iris', 0.019 * pu, R * 0.86, 'h_iris'), ('Pupil', 0.009 * pu, R * 0.95, 'pupil')):
            o = be.ellipsoid(f'Horse_{nm}.{side}', c + d * z, (r, 0.004, r * 1.1), 'Face', m); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
            o.parent = aim; o.matrix_parent_inverse = aim.matrix_world.inverted() if False else Matrix.Translation(-c)
        g = be.ellipsoid(f'Horse_Glint.{side}', c + d * R * 1.0 + V((0, 0, 0.008)), (0.004,) * 3, 'Face', 'eye_white', subsurf=0)
        g.parent = aim; g.matrix_parent_inverse = Matrix.Translation(-c)
        # ağır üst qapaq
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
        me = bpy.data.meshes.new('Lid'); bm.to_mesh(me); bm.free()
        lid = bpy.data.objects.new(f'Horse_UpperLid.{side}', me); be.link(lid, 'Face'); me.materials.append(be.MATS['h_coat'])
        for p in me.polygons: p.use_smooth = True
        lid.scale = (R * 1.0, R * 1.1, R * 0.98); lid.location = c
        lid.rotation_mode = 'XYZ'; lid.rotation_euler = (math.asin(2 * E['lid'] - 1), 0, k * 0.55)
        so = lid.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 0.004
        ss = lid.modifiers.new('Subdivision', 'SUBSURF'); ss.levels = ss.render_levels = 1
        # qaş
        b0, b1 = E['br'] if k > 0 else E['br'][::-1]
        pts = [c + V((k * -0.012, -0.022, 0.04 + b0)), c + V((k * 0.012, -0.014, 0.05 + (b0 + b1) / 2)), c + V((k * 0.035, 0.0, 0.042 + b1))]
        be.tube(f'Horse_Brow.{side}', pts, [0.008, 0.009, 0.006], 'Face', 'h_mane')
    mouth(E['m'])

def mouth(m, tag=''):
    """at üçün ağız forması; tag verilərsə ad 'Horse_Mouth.tag' olur (epizodda variantlar üçün)"""
    sfx = ('.' + tag) if tag else ''
    L = lambda pts, nm: be.tube(nm + sfx, pts, [0.004] * len(pts), 'Face', 'mouth', res=6)
    y0, z0 = -1.205, 1.69
    if m == 'line': L([V((0.06, -1.12, 1.675)), V((0.03, y0, z0 - 0.005)), V((0, -1.22, z0)), V((-0.03, y0, z0 - 0.005)), V((-0.06, -1.12, 1.675))], 'Horse_Mouth')
    if m == 'small': L([V((0.03, y0, z0 - 0.005)), V((0, -1.22, z0 - 0.012)), V((-0.03, y0, z0 - 0.005))], 'Horse_Mouth')
    if m == 'smirk': L([V((0.07, -1.11, 1.70)), V((0.03, y0, z0)), V((0, -1.22, z0 - 0.003)), V((-0.03, y0, z0 - 0.006)), V((-0.06, -1.12, 1.672))], 'Horse_Mouth')
    if m in ('grin', 'open'):
        be.ellipsoid('Horse_MouthOpen' + sfx, V((0, -1.2, 1.67)), (0.07, 0.04, 0.03 if m == 'grin' else 0.05), 'Face', 'mouth', subsurf=1)
        if m == 'grin':
            for i in range(6):
                be.ellipsoid('Horse_Tooth' + sfx, V((-0.05 + i * 0.02, -1.235, 1.68)), (0.009, 0.006, 0.014), 'Face', 'teeth', subsurf=0)

def legs():
    for k, side in ((1, 'L'), (-1, 'R')):
        for fr, y in (('f', -0.4), ('h', 0.5)):
            if fr == 'f': up = [V((k * 0.15, -0.38, 1.0)), V((k * 0.16, -0.4, 0.82)), V((k * 0.16, -0.4, 0.62))]
            else: up = [V((k * 0.15, 0.45, 1.05)), V((k * 0.16, 0.55, 0.85)), V((k * 0.16, 0.56, 0.66))]
            be.tube(f'Horse_Leg{fr.upper()}Upper.{side}', up, [0.115, 0.08, 0.06], 'Horse', 'h_coat')
            sock = (fr == 'f' and side == 'L')
            yc = -0.4 if fr == 'f' else 0.53
            be.tube(f'Horse_Leg{fr.upper()}Cannon.{side}', [V((k * 0.16, yc, 0.64)), V((k * 0.16, yc, 0.4)), V((k * 0.16, yc - 0.01, 0.16))], [0.058, 0.048, 0.052],
                    'Horse', 'h_blaze' if sock else 'h_points')
            be.ellipsoid(f'Horse_Fetlock.{side}{fr}', V((k * 0.16, yc - 0.02, 0.15)), (0.062, 0.06, 0.06), 'Horse', 'h_blaze' if sock else 'h_points')
            # dırnaq
            bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=0.075, radius2=0.058, depth=0.1)
            me = bpy.data.meshes.new('Hoof'); bm.to_mesh(me); bm.free()
            o = bpy.data.objects.new(f'Horse_Hoof{fr.upper()}.{side}', me); be.link(o, 'Horse'); me.materials.append(be.MATS['h_hoof'])
            o.location = (k * 0.16, yc - 0.035, 0.05)
            for p in me.polygons: p.use_smooth = True
            bv = o.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.01; bv.segments = 2

def mane_tail():
    # yal: boyun üstündə laylı topalar, +X tərəfə (atın sol tərəfi) düşür
    path = [V((0, -0.47, 1.5)), V((0, -0.56, 1.62)), V((0, -0.64, 1.74)), V((0, -0.72, 1.86)), V((0, -0.79, 1.96))]
    for i in range(14):
        k = i / 13; p = path[0].lerp(path[-1], k)
        p = V((0, lerp_path(path, k).y, lerp_path(path, k).z)) + V((0, 0, 0.05))
        L = 0.24 - 0.08 * k
        pts = [p, p + V((0.05, 0.03, 0.03)), p + V((0.12, 0.05, -0.06)), p + V((0.15, 0.06, -L))]
        be.tube(f'Horse_Mane.{i}', pts, [0.045, 0.05, 0.035, 0.006], 'Horse', 'h_mane', res=8)
    for i in range(8):
        k = i / 7; p = lerp_path(path, k) + V((0, 0.02, 0.06))
        pts = [p, p + V((-0.03, 0.03, 0.03)), p + V((-0.07, 0.05, -0.05)), p + V((-0.08, 0.06, -0.14 + 0.04 * k))]
        be.tube(f'Horse_ManeB.{i}', pts, [0.035, 0.04, 0.025, 0.005], 'Horse', 'h_mane', res=8)
    # kəkil: alından sol gözün üstünə düşür
    be.tube('Horse_Forelock', [V((0, -0.83, 2.04)), V((0.03, -0.9, 2.06)), V((0.06, -0.95, 2.0)), V((0.075, -0.99, 1.95))],
            [0.03, 0.034, 0.025, 0.005], 'Horse', 'h_mane', res=10)
    be.tube('Horse_Forelock2', [V((-0.01, -0.84, 2.04)), V((0.01, -0.91, 2.05)), V((0.035, -0.96, 2.0))], [0.022, 0.02, 0.004], 'Horse', 'h_mane', res=8)
    # quyruq: yüksək bağlanır, dalğalı
    for i in range(7):
        a = (i - 3) * 0.018
        pts = [V((a, 0.66, 1.31)), V((a * 1.5, 0.83, 1.22)), V((a * 2.4 + 0.02 * math.sin(i), 0.92, 0.95)), V((a * 3 - 0.03 * math.cos(i), 0.95, 0.62 + 0.03 * (i % 3)))]
        be.tube(f'Horse_Tail.{i}', pts, [0.04, 0.05, 0.04, 0.006], 'Horse', 'h_mane', res=10)

def lerp_path(path, k):
    f = k * (len(path) - 1); i = min(int(f), len(path) - 2); t = f - i
    return path[i].lerp(path[i + 1], t)

def build(expr='neutral', extra_mouths=()):
    materials(); body(); head_parts(); face(expr); legs(); mane_tail()
    for m in extra_mouths: mouth(m, m)
    rig.convert_curves()
    arm = rig.build_armature('Horse_Rig', {n: (h, t, p) for n, (h, t, p) in BONES.items()}, lambda x, y, z: V((x, y, z)))
    HEADB = ('Muzzle', 'Blaze', 'Nostril', 'Noseband', 'Cheekstrap', 'Stud', 'Browband', 'Eye', 'Iris', 'Pupil', 'Glint', 'UpperLid', 'Brow', 'Mouth', 'MouthOpen', 'Tooth', 'Forelock', 'Forelock2', 'EyeAim')
    body_bones = ['pelvis', 'spine', 'neck1', 'neck2', 'head', 'f_upper.L', 'f_upper.R', 'h_upper.L', 'h_upper.R', 'tail1']
    for o in list(bpy.context.scene.objects):
        if not o.name.startswith('Horse_') or o == arm: continue
        if o.parent and o.parent.type == 'EMPTY': continue
        n = o.name[6:]; base = n.split('.')[0]; side = 'L' if n.endswith('.L') or '.L' in n[-3:] else ('R' if '.R' in n[-3:] else None)
        if o.type == 'EMPTY' or base in HEADB: rig.bone_parent(o, arm, 'head'); continue
        if base == 'Ear': rig.bone_parent(o, arm, f'ear.{side}'); continue
        if base == 'Body':
            rig.skin(o, arm, body_bones, power=3.0); sm = o.modifiers.new('Subdivision', 'SUBSURF'); sm.levels = sm.render_levels = 1; continue
        if base.startswith('Mane'): rig.skin(o, arm, ['spine', 'neck1', 'neck2', 'head'], power=3.0); continue
        if base == 'Tail': rig.skin(o, arm, ['pelvis', 'tail1', 'tail2', 'tail3'], power=3.0); continue
        fr = 'f' if ('LegF' in base or base.startswith('HoofF') or (base.startswith('Fetlock') and n.endswith('f'))) else 'h'
        sd = side or ('L' if 'L' in n.split('.')[-1] else 'R')
        if 'Upper' in base: rig.skin(o, arm, [f'{fr}_upper.{sd}', f'{fr}_cannon.{sd}', 'spine' if fr == 'f' else 'pelvis'])
        elif 'Cannon' in base: rig.skin(o, arm, [f'{fr}_upper.{sd}', f'{fr}_cannon.{sd}', f'{fr}_hoof.{sd}'])
        elif base.startswith('Fetlock') or base.startswith('Hoof'): rig.bone_parent(o, arm, f'{fr}_hoof.{sd}')
        else: rig.skin(o, arm, body_bones)
    return arm

if __name__ == '__main__':
    be.reset(); be.materials(); build(sys.argv[sys.argv.index('--expr') + 1] if '--expr' in sys.argv else 'neutral')
    out = os.path.join(HERE, 'horse_v001.blend'); bpy.ops.wm.save_as_mainfile(filepath=out); print('saved', out)
