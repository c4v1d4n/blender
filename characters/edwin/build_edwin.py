"""Edwin — 3D personaj modeli (Blender 5.3, skriptlə).

İstifadə:
    python characters/edwin/build_edwin.py [--expr neutral] [--out characters/edwin/edwin_v001.blend]

Bütün ölçülər characters/edwin/spec.json-dandır (baş hündürlüyü = 100 vahid, boy = 550 vahid = 1.75 m).
Koordinatlar: spesifikasiyada x sağa, y aşağı (tac -550, yer 0), z irəli.
Blender-də personaj -Y istiqamətinə baxır, Z yuxarıdır.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = json.load(open(os.path.join(HERE, 'spec.json')))
K = SPEC['height_m'] / SPEC['height_units']          # metr / vahid
PI = math.pi
sin, cos, sqrt = math.sin, math.cos, math.sqrt
lerp = lambda a, b, k: a + (b - a) * k
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))

def B(x, y, z):
    """spesifikasiya koordinatı → Blender Vector"""
    return Vector((x * K, -z * K, -y * K))

# ---------------------------------------------------------------- səhnə
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    return sc

COL = {}
def coll(name):
    if name not in COL:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c); COL[name] = c
    return COL[name]

def link(ob, group):
    coll(group).objects.link(ob); return ob

# ---------------------------------------------------------------- materiallar
MATS = {}
def mat(name, hexcol, rough=0.7, sheen=0.0, sss=0.0, spec=0.3):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    h = hexcol.lstrip('#'); rgb = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    b.inputs['Base Color'].default_value = (*lin, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2)
        b.inputs['Subsurface Scale'].default_value = 0.01
    m.diffuse_color = (*lin, 1)
    MATS[name] = m; return m

def stripes(m, scale=14.0, dark=0.75):
    """parça üçün zolaqlı faktura (sarğılar, ip)"""
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave')
    w.wave_type = 'BANDS'; w.bands_direction = 'DIAGONAL'; w.inputs['Scale'].default_value = scale
    w.inputs['Distortion'].default_value = 0.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.45; ramp.color_ramp.elements[1].position = 0.55
    base = b.inputs['Base Color'].default_value[:]
    ramp.color_ramp.elements[0].color = (base[0] * dark, base[1] * dark, base[2] * dark, 1)
    ramp.color_ramp.elements[1].color = base
    nt.links.new(tc.outputs['Object'], w.inputs['Vector'])
    nt.links.new(w.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])

def materials():
    C = SPEC['palette']
    mat('skin', C['skin'], 0.55, sss=0.15)
    mat('hair', C['hair'], 0.45, sheen=0.4, spec=0.5)
    mat('brow', C['brow'], 0.7)
    mat('tunic', C['tunic'], 0.92, sheen=0.5, spec=0.1)
    mat('tunic_cuff', '#6c9aa8', 0.9, sheen=0.4, spec=0.1)
    mat('trousers', C['trousers'], 0.92, sheen=0.4, spec=0.1)
    stripes(mat('wraps', C['wraps'], 0.95, spec=0.05), 9.0, 0.72)
    stripes(mat('rope', C['rope'], 0.9, spec=0.05), 60.0, 0.7)
    mat('boot', C['boot'], 0.6)
    mat('leather', C['leather'], 0.6)
    mat('patch', C['patch'], 0.9)
    mat('eye_white', '#fbfaf6', 0.25, spec=0.6)
    mat('iris', C['iris'], 0.3, spec=0.6)
    mat('pupil', '#151110', 0.2, spec=0.7)
    mat('mouth', '#6b2020', 0.5)
    mat('teeth', '#fbf8ee', 0.3)
    mat('tongue', '#e27b7b', 0.5)
    mat('freckle', '#c9784e', 0.6)
    mat('blush', '#e2786c', 0.6)
    mat('nostril', '#5a2a1e', 0.6)

# ---------------------------------------------------------------- mesh köməkçiləri
def mesh_obj(name, verts, faces, group, material, smooth=True, subsurf=1):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); link(ob, group)
    if material: me.materials.append(MATS[material])
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if subsurf:
        m = ob.modifiers.new('Subdivision', 'SUBSURF'); m.levels = subsurf; m.render_levels = subsurf
    return ob

def loft(rings, cap_start=None, cap_end=None):
    """eyni sayda nöqtəli halqalardan dördbucaq toru; cap_* = qütb nöqtəsi (və ya None)"""
    verts, faces = [], []
    n = len(rings[0])
    for r in rings: verts.extend(r)
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap_start is not None:
        verts.append(cap_start); p = len(verts) - 1
        for j in range(n): faces.append((p, (j + 1) % n, j))
    if cap_end is not None:
        verts.append(cap_end); p = len(verts) - 1; o = (len(rings) - 1) * n
        for j in range(n): faces.append((p, o + j, o + (j + 1) % n))
    return verts, faces

def ellipsoid(name, center, radii, group, material, rot=None, seg=24, rings=16, subsurf=1):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); link(ob, group)
    ob.scale = radii; ob.location = center
    if rot: ob.rotation_euler = rot
    me.materials.append(MATS[material])
    for p in me.polygons: p.use_smooth = True
    if subsurf:
        m = ob.modifiers.new('Subdivision', 'SUBSURF'); m.levels = subsurf; m.render_levels = subsurf
    return ob

def tube(name, pts, radii, group, material, res=12, cap=True):
    """Bezier əyrisi + bevel: qollar, ayaqlar, saç topaları, qaşlar"""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_mode = 'ROUND'; cu.bevel_depth = 1.0; cu.bevel_resolution = 4; cu.resolution_u = res
    cu.use_fill_caps = cap
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p, r in zip(sp.bezier_points, pts, radii):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'; bp.radius = r
    ob = bpy.data.objects.new(name, cu); link(ob, group)
    cu.materials.append(MATS[material])
    return ob

# ---------------------------------------------------------------- baş
HY, HZ = -500, 4
HS = SPEC['head_slices']  # [y, w, d, cz]
NOSE_SCALE = 1.0   # digər personajlar üçün burun ölçüsü
EYE_SCALE = 1.0    # və göz ölçüsü
def hs(y):
    if y <= HS[0][0]: return HS[0][1], HS[0][2], HS[0][3]
    for a, b in zip(HS, HS[1:]):
        if y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0]); return lerp(a[1], b[1], k), lerp(a[2], b[2], k), lerp(a[3], b[3], k)
    z = HS[-1]; return z[1], z[2], z[3]

def H(x, y, z): return B(x, HY + y, z + HZ)
def surf(x, y, out=0.0):
    w, d, cz = hs(y); r = clamp(x / w, -0.98, 0.98)
    return H(x * (1 + out / max(w, 1)), y, cz + (d + out) * sqrt(1 - r * r))
def surf_n(x, y):
    w, d, cz = hs(y); r = clamp(x / w, -0.98, 0.98); z = sqrt(1 - r * r) * d
    n = Vector((x / (w * w), -(z / (d * d)), 0.0)); return n.normalized()

def head():
    N = 40
    rings = []
    for y in range(-52, 52, 2):
        w, d, cz = hs(y)
        rings.append([H(w * sin(2 * PI * j / N), y, cz + d * cos(2 * PI * j / N)) for j in range(N)])
    w0, d0, cz0 = hs(-54)
    v, f = loft(rings, H(0, -54, cz0), H(0, 52.5, 8))
    ob = mesh_obj('Edwin_Head', v, f, 'Edwin', 'skin', subsurf=2)
    # boyun
    nr = []
    for y in range(-462, -420, 6):
        nr.append([B(13.5 * sin(2 * PI * j / 24), y, 2 + 13.5 * cos(2 * PI * j / 24)) for j in range(24)])
    v, f = loft(nr)
    mesh_obj('Edwin_Neck', v, f, 'Edwin', 'skin')
    ellipsoid('Edwin_AdamsApple', B(0, -442, 15), (4 * K, 3.5 * K, 5 * K), 'Edwin', 'skin')
    return ob

def ears():
    O = [(-12, -2, 3), (-16, -10, 9), (-9, -18, 13), (4, -17, 14), (16, -11, 11), (22, -3, 5), (15, 1, 2), (2, 2, 1)]
    for s, side in ((1, 'L'), (-1, 'R')):
        v = [H(s * (36.5 + fx * 0.42), 4 + dy * 1.05, -4 + dz * 1.05) for dy, dz, fx in O]
        ob = mesh_obj(f'Edwin_Ear.{side}', v, [list(range(len(v)))[::s]], 'Edwin', 'skin', subsurf=2)
        so = ob.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 4 * K; so.offset = 0
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
        ellipsoid(f'Edwin_EarInner.{side}', H(s * 40.6, 3, -11), (1.2 * K, 4 * K, 5.5 * K), 'Edwin', 'nostril', subsurf=1)

def nose():
    """burun metaball ilə qurulur: uc, körpü və qanadlar hamar birləşir, sonra meşə çevrilir"""
    w, d, cz = hs(10); z0 = cz + d
    mb = bpy.data.metaballs.new('NoseMeta'); mb.resolution = mb.render_resolution = 0.0015; mb.threshold = 0.6
    meta = bpy.data.objects.new('NoseMeta', mb); bpy.context.scene.collection.objects.link(meta)
    def el(p, rx, ry, rz):
        # rx: en, ry: dərinlik (irəli), rz: hündürlük — spesifikasiya vahidlərində səth radiusları
        m = max(rx, ry, rz); e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = p
        e.radius = 1.74 * m * K; e.size_x, e.size_y, e.size_z = rx / m, ry / m, rz / m
    n_ = NOSE_SCALE
    el(H(0, 12, z0 + 12 * n_), 10 * n_, 9 * n_, 9.5 * n_)                 # uc, yuxarı qalxıq
    el(H(0, 1, z0 + 3 * n_), 5 * n_, 8 * n_, 9)                           # körpü
    el(H(0, -9, z0 - 3), 4.5, 6, 6)                                       # alına keçid
    for s_ in (1, -1): el(H(s_ * 8 * n_, 15, z0 + 5 * n_), 5 * n_, 5 * n_, 5 * n_)   # qanadlar
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(meta.evaluated_get(dg)); me.name = 'Edwin_Nose'
    bpy.data.objects.remove(meta)
    ob = bpy.data.objects.new('Edwin_Nose', me); link(ob, 'Edwin')
    me.materials.clear(); me.materials.append(MATS['skin'])
    for p in me.polygons: p.use_smooth = True
    for s_ in (1, -1):
        ellipsoid('Edwin_Nostril', H(s_ * 5 * NOSE_SCALE, 19.5, z0 + 10 * NOSE_SCALE), (2.6 * K * NOSE_SCALE, 2 * K, 2.2 * K * NOSE_SCALE), 'Edwin', 'nostril', subsurf=0)

# ---------------------------------------------------------------- üz ifadələri (spec.json → expressions)
def eye_center(s): return surf(s * 17, -2, -4.5)
def eyes(E):
    for s, side in ((-1, 'R'), (1, 'L')):
        i = 0 if s < 0 else 1
        n = surf_n(s * 17, -2)
        c = eye_center(s); big = E.get('big', 1.0)
        R = 10.2 * K * big * EYE_SCALE
        ellipsoid(f'Edwin_Eye.{side}', c, (R, R, R * 1.2), 'Face', 'eye_white', subsurf=1)
        look = Vector((E['look'][0] * 0.35, 0, -E['look'][1] * 0.3))
        dirv = (n + look).normalized()
        q = dirv.to_track_quat('-Y', 'Z')
        if E.get('arc'):
            # gülərkən gözlər qapalı: qövs şəklində qapaq
            ellipsoid(f'Edwin_LidClosed.{side}', c, (R * 1.08, R * 1.08, R * 1.3), 'Face', 'skin', subsurf=1)
            f = -R * 1.1
            tube(f'Edwin_LidArc.{side}', [c + Vector((-R * 0.85, f * 0.75, -R * 0.15)), c + Vector((0, f, R * 0.45)), c + Vector((R * 0.85, f * 0.75, -R * 0.15))], [1.6 * K] * 3, 'Face', 'mouth', res=8)
            continue
        pu = E.get('pu', 1.0)
        for nm, r, z, m in (('Iris', 5.8 * pu * EYE_SCALE, R / K * 0.93, 'iris'), ('Pupil', 2.9 * pu * EYE_SCALE, R / K * 1.0, 'pupil')):
            o = ellipsoid(f'Edwin_{nm}.{side}', c + dirv * z * K, (r * K, 1.3 * K, r * K * 1.1), 'Face', m, subsurf=1)
            o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = q
        ellipsoid(f'Edwin_Glint.{side}', c + dirv * (R / K * 1.02) * K + Vector((-1.6 * K, 0, 1.8 * K)), (1.4 * K,) * 3, 'Face', 'eye_white', subsurf=0)
        # qapaqlar: yarımkürə qabıqları göz ətrafında fırlanır
        for nm, amt, up in (('UpperLid', E['lid'][i], 1), ('LowerLid', E['low'][i], -1)):
            if amt <= 0.01: amt = 0.0
            if amt == 0.0 and nm == 'LowerLid': continue
            bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=1.0)
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS')
            me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(f'Edwin_{nm}.{side}', me); link(ob, 'Face')
            me.materials.append(MATS['skin'])
            for p in me.polygons: p.use_smooth = True
            ob.scale = (R * 1.1, R * 1.1, R * 1.32); ob.location = c
            # amt=0 → qapaq yuxarıda gizlənir, amt=1 → göz tam bağlı
            # örtük payı L → qübbənin bucağı: üst qapaq asin(2L-1), alt qapaq π+asin(1-2L)
            ang = math.asin(2 * amt - 1) if up > 0 else PI + math.asin(1 - 2 * amt)
            tilt = E.get('lid_tilt', [0, 0])[i] * s
            ob.rotation_euler = (ang, tilt, 0)
            so = ob.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 1.2 * K
            ss = ob.modifiers.new('Subdivision', 'SUBSURF'); ss.levels = ss.render_levels = 1

def brows(E):
    for s, side in ((-1, 'R'), (1, 'L')):
        a, b = E['br'][0 if s < 0 else 1]
        pts = [surf(s * 6, -19 + a, 3), surf(s * 16, -24 + (a + b) / 2 - 1, 3.5), surf(s * 28, -20 + b, 2.5)]
        tube(f'Edwin_Brow.{side}', pts, [3.6 * K, 3.2 * K, 2.2 * K], 'Face', 'brow')

MOUTH = SPEC['mouth_shapes']
def mouth(E):
    M = lambda u, v, o=0.8: surf(u, 31 + v, o)
    for i, part in enumerate(MOUTH[E['m']]):
        kind = part[0]
        if kind == 'l':
            pts = [M(u, v, 1.0) for u, v in part[1]]
            tube(f'Edwin_MouthLine.{i}', pts, [1.5 * K] * len(pts), 'Face', 'mouth', res=8)
        elif kind in ('f', 'e'):
            if kind == 'e':
                u0, v0, rx, ry = part[1]; poly = [(u0 + rx * cos(2 * PI * j / 20), v0 + ry * sin(2 * PI * j / 20)) for j in range(20)]
            else: poly = part[1]
            o = 0.9 + i * 0.3
            # çoxbucaqlını mərkəzdən halqalarla bölüb hər nöqtəni üz səthinə köçürürük (əyri səthə yapışsın)
            cu_ = sum(p[0] for p in poly) / len(poly); cv_ = sum(p[1] for p in poly) / len(poly)
            rings_ = 4; n_ = len(poly); verts_ = [M(cu_, cv_, o)]; faces_ = []
            for r in range(1, rings_ + 1):
                k = r / rings_
                for (pu, pv) in poly: verts_.append(M(cu_ + (pu - cu_) * k, cv_ + (pv - cv_) * k, o))
            for j in range(n_):
                faces_.append((0, 1 + j, 1 + (j + 1) % n_))
            for r in range(rings_ - 1):
                b0 = 1 + r * n_; b1 = b0 + n_
                for j in range(n_):
                    faces_.append((b0 + j, b1 + j, b1 + (j + 1) % n_, b0 + (j + 1) % n_))
            mesh_obj(f'Edwin_MouthFill.{i}', verts_, faces_, 'Face', part[2], subsurf=0)

def freckles(E):
    for x, y in SPEC['freckles']:
        ellipsoid('Edwin_Freckle', surf(x, y, 0.2), (1.3 * K,) * 3, 'Face', 'freckle', subsurf=0)
    if E.get('blush'):
        for s in (1, -1):
            o = ellipsoid('Edwin_Blush', surf(s * 24, 14, 0.3), (9 * K, 2 * K, 5 * K), 'Face', 'blush', subsurf=1)

# ---------------------------------------------------------------- saç
D2R = PI / 180
def shellP(a, t, out):
    a *= D2R; t *= D2R; y0 = -52 * cos(t); w, d, cz = hs(y0)
    return ((w + out) * sin(a), y0 - out * cos(t) * 0.9, cz + (d + out) * cos(a))
def thick(a, t):
    return (4 + 24 * math.exp(-(((a - 4) / 44) ** 2) - (((t - 20) / 19) ** 2)) + 7 * math.exp(-(((t - 8) / 20) ** 2))
            + (3 if abs(a) > 110 else 0) + 3 * max(0, sin(a * D2R * 10 + t * D2R * 3)) * (t / tmax(a)))
def tmax(a):
    f = abs(a) / 180; m = 34 + 94 * f ** 1.25
    if abs(a) > 60: m += 4 * abs(sin(a * D2R * 9))
    return m

def hair():
    A, U = 96, 22
    outer, inner = [], []
    for ui in range(1, U + 1):
        u = ui / U
        ro, ri = [], []
        for ai in range(A):
            a = -180 + 360 * ai / A; t = u * tmax(a)
            ro.append(H(*shellP(a, t, thick(a, t)))); ri.append(H(*shellP(a, t, -1.5)))
        outer.append(ro); inner.append(ri)
    verts, faces = [], []
    pole_o = H(*shellP(0, 0, thick(0, 0))); pole_i = H(*shellP(0, 0, -1.5))
    for r in outer: verts.extend(r)
    no = len(verts)
    for r in inner: verts.extend(r)
    verts += [pole_o, pole_i]; PO, PI_ = len(verts) - 2, len(verts) - 1
    n = A
    for i in range(U - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, a + n, b + n, b))
            faces.append((no + a, no + b, no + b + n, no + a + n))
    for j in range(n):
        faces.append((PO, j, (j + 1) % n)); faces.append((PI_, no + (j + 1) % n, no + j))
    last = (U - 1) * n
    for j in range(n):
        a, b = last + j, last + (j + 1) % n
        faces.append((a, b, no + b, no + a))
    ob = mesh_obj('Edwin_Hair', verts, faces, 'Edwin', 'hair', subsurf=2)
    bpy.context.view_layer.objects.active = ob
    ob.data.validate(); ob.data.update()
    # imza dalğası və kiçik topalar
    for nm, spec in SPEC['hair_locks'].items():
        pts = [H(*shellP(*p)) for p in spec['p']]
        r = spec['w'] * 0.5 * K
        radii = [r * (0.75 if i == 0 else 1.0) * (1 - 0.85 * (i / (len(pts) - 1)) ** 1.3) for i in range(len(pts))]
        ob = tube(f'Edwin_Hair_{nm}', pts, radii, 'Edwin', 'hair', res=10)
        ob.scale = (1, 1, 1)
    for i, a in enumerate((140, 160, 180, 200, 220)):
        tm = tmax(a); k = (a - 180) / 40
        pts = [H(*shellP(a, tm - 14, thick(a, tm - 14))), H(*shellP(a + k * 5, tm - 2, 6)), H(*shellP(a + k * 9, tm + 4, 8))]
        tube(f'Edwin_Hair_Nape.{i}', pts, [7 * K, 5 * K, 0.8 * K], 'Edwin', 'hair', res=8)

# ---------------------------------------------------------------- bədən və geyim
TS = SPEC['torso_slices']  # [y, w, d]
def ts(y):
    for a, b in zip(TS, TS[1:]):
        if y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0]); return lerp(a[1], b[1], k), lerp(a[2], b[2], k)
    return TS[-1][1], TS[-1][2]

def tunic():
    N = 48; rings = []
    for y in range(TS[0][0], TS[-1][0] + 1, 4):
        w, d = ts(y); cz = 2 if -400 < y < -330 else 0
        ring = []
        for j in range(N):
            a = 2 * PI * j / N
            fold = 0.0
            if y > -300: fold = 0.035 * sin(7 * a + 0.8) * clamp((y + 300) / 130)      # ətəkdə qırışlar
            elif -330 < y < -312: fold = 0.02 * sin(11 * a)                               # kəmər üstündə yığılma
            ring.append(B(w * (1 + fold) * sin(a), y, cz + d * (1 + fold) * cos(a)))
        rings.append(ring)
    v, f = loft(rings)
    ob = mesh_obj('Edwin_Tunic', v, f, 'Edwin', 'tunic', subsurf=2)
    so = ob.modifiers.new('Solidify', 'SOLIDIFY'); so.thickness = 2 * K; so.offset = -1
    ob.modifiers.move(1, 0)
    # yaxa bağcığı
    tube('Edwin_Lace', [B(0, -426, ts(-426)[1] + 1), B(0, -410, ts(-410)[1] + 2.5), B(0, -396, ts(-396)[1] + 3)], [1.2 * K] * 3, 'Edwin', 'rope')
    for i in range(3):
        y = -420 + i * 9; z = ts(y)[1] + 2.5
        tube(f'Edwin_LaceX.{i}', [B(-5, y - 2, z), B(5, y + 2, z)], [1.0 * K] * 2, 'Edwin', 'rope')

def limbs():
    for s, side in ((1, 'L'), (-1, 'R')):
        # qollar (tunika qolu)
        tube(f'Edwin_Sleeve.{side}', [B(s * 42, -410, 0), B(s * 54, -400, 0), B(s * 62, -318, -6), B(s * 60, -244, 6)],
             [13 * K, 12.5 * K, 11 * K, 10.5 * K], 'Edwin', 'tunic')
        t = tube(f'Edwin_Cuff.{side}', [B(s * 60.3, -250, 5.5), B(s * 60, -241, 6.2)], [11.5 * K, 11.5 * K], 'Edwin', 'tunic_cuff')
        hand(s, side)
        sleeve_folds(s, side)
        # dirsək yamağı (yalnız sol qolda)
        if s == 1:
            p = ellipsoid('Edwin_ElbowPatch', B(70, -322, -12), (3 * K, 9 * K, 11 * K), 'Edwin', 'patch', rot=(0, 0, -0.5))
        # şalvar
        tube(f'Edwin_Trouser.{side}', [B(s * 17, -280, 0), B(s * 19, -146, 4), B(s * 18, -46, 0)], [16 * K, 12.5 * K, 10.5 * K], 'Edwin', 'trousers')
        # kətan sarğılar
        tube(f'Edwin_Wrap.{side}', [B(s * 19, -134, 4.5), B(s * 18.6, -90, 2.5), B(s * 18, -40, 0)], [12.8 * K, 12 * K, 11.6 * K], 'Edwin', 'wraps')
        # çəkmə
        ob = ellipsoid(f'Edwin_Boot.{side}', B(s * 19, -22, 16), (17 * K, 44 * K, 20 * K), 'Edwin', 'boot', subsurf=2)
        ob.data.transform(Matrix.Identity(4))
        for v in ob.data.vertices:
            if v.co.z < -0.55: v.co.z = -0.55 - (v.co.z + 0.55) * 0.15    # altı yastı
        tube(f'Edwin_BootCuff.{side}', [B(s * 18, -46, 0), B(s * 18, -38, 0.5)], [12.5 * K, 13 * K], 'Edwin', 'leather')

def hand(s, side):
    """iri, komik əl: yastı ovuc, dörd barmaq (bir az bükülü) və baş barmaq"""
    ellipsoid(f'Edwin_Palm.{side}', B(s * 60.5, -222, 8), (6.5 * K, 11 * K, 16 * K), 'Edwin', 'skin', subsurf=2)
    for i, (zf, L) in enumerate(((15.5, 1.0), (9.5, 1.08), (3.5, 1.02), (-2.5, 0.86))):
        y0 = -208
        pts = [B(s * 60.5, y0, zf), B(s * 61, y0 + 13 * L, zf + 0.5), B(s * 59.5, y0 + 25 * L, zf), B(s * 57.5, y0 + 33 * L, zf - 0.8)]
        tube(f'Edwin_Finger.{side}.{i}', pts, [3.4 * K, 3.1 * K, 2.8 * K, 2.4 * K], 'Edwin', 'skin', res=8)
    tube(f'Edwin_Thumb.{side}', [B(s * 58, -228, 16), B(s * 56, -220, 22), B(s * 54.5, -210, 24), B(s * 54, -203, 23)],
         [4.2 * K, 3.8 * K, 3.3 * K, 2.8 * K], 'Edwin', 'skin', res=8)

def sleeve_folds(s, side):
    """dirsək içində yumşaq parça qırışları"""
    for i, (y, sp) in enumerate(((-330, 0.9), (-318, 1.1), (-306, 0.8))):
        x = s * 62; pts = []
        for k in range(5):
            a = -1.1 + 2.2 * k / 4
            pts.append(B(x - s * 10.2 * cos(a), y + 3 * sin(a * 2), -6 + 10.2 * sin(a) * sp))
        tube(f'Edwin_SleeveFold.{side}.{i}', pts, [0.5 * K, 2.2 * K, 2.6 * K, 2.2 * K, 0.5 * K], 'Edwin', 'tunic', res=6)

def belt():
    w, d = ts(-312); N = 64
    cu = bpy.data.curves.new('Edwin_Belt', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 3 * K; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(N - 1); sp.use_cyclic_u = True
    for j, p in enumerate(sp.points):
        a = 2 * PI * j / N; v = B((w + 3) * sin(a), -312 + 0.8 * sin(9 * a), (d + 3) * cos(a)); p.co = (*v, 1)
    ob = bpy.data.objects.new('Edwin_Belt', cu); link(ob, 'Edwin'); cu.materials.append(MATS['rope'])
    ka = -0.35
    k = B((w + 5) * sin(ka), -312, (d + 5) * cos(ka))
    ellipsoid('Edwin_BeltKnot', k, (6 * K, 4 * K, 5 * K), 'Edwin', 'rope')
    for dx, L in ((-0.05, 50), (0.1, 42)):
        a = ka + dx
        tube('Edwin_BeltEnd', [k, B((w + 6) * sin(a), -290, (d + 7) * cos(a)), B((w + 6) * sin(a - 0.05), -312 + L, (d + 7) * cos(a - 0.05))],
             [2.4 * K, 2.2 * K, 1.8 * K], 'Edwin', 'rope')
    # kisə (sağ böyür)
    a = 1.1
    c = B((w + 8) * sin(a), -296, (d + 8) * cos(a))
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); me = bpy.data.meshes.new('Pouch'); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new('Edwin_Pouch', me); link(ob, 'Edwin'); me.materials.append(MATS['leather'])
    ob.location = c; ob.scale = (18 * K, 9 * K, 24 * K); ob.rotation_euler = (0, 0, -a)
    bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.35; bv.segments = 3; bv.affect = 'EDGES'; bv.limit_method = 'NONE'
    ss = ob.modifiers.new('Subdivision', 'SUBSURF'); ss.levels = ss.render_levels = 2
    for p in me.polygons: p.use_smooth = True

# ---------------------------------------------------------------- yığım
def build(expr='neutral'):
    materials()
    E = SPEC['expressions'][expr]
    head(); ears(); nose()
    eyes(E); brows(E); mouth(E); freckles(E)
    hair(); tunic(); limbs(); belt()
    if E.get('red'):
        MATS['skin'].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.86, 0.38, 0.28, 1)
    # bütün hissələr bir kök obyektə bağlanır (riq mərhələsinə qədər)
    root = bpy.data.objects.new('Edwin', None); link(root, 'Edwin')
    for c in (coll('Edwin'), coll('Face')):
        for ob in c.objects:
            if ob is not root: ob.parent = root
    return root

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    expr = argv[argv.index('--expr') + 1] if '--expr' in argv else 'neutral'
    out = argv[argv.index('--out') + 1] if '--out' in argv else os.path.join(HERE, 'edwin_v002.blend')
    reset(); build(expr)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print('saved', out)
