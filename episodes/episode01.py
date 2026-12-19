"""Medieval Chaos — Bölüm 1: "Gül, alma və ot tayası" (60 s, 1080x1920, 30 fps).

Blender-də işə salmaq:
    blender -b -P episodes/episode01.py -- --build out.blend            (səhnəni qur və saxla)
    blender -b out.blend -a                                              (render: MP4 + səs)
Ssenari:
  1  0–5 s    qala və bazar, kran kadrı
  2  5–11 s   Edwin bazara girir, şahzadəni görür (ürəklər)
  3  11–16 s  gül tövləsindən gül götürür, kəkilini atır, parıltı
  4  16–20 s  şahzadəyə yaxınlaşıb diz çökür, gülü uzadır
  5  20–23 s  at şübhəli baxır (yaxın plan)
  6  23–28 s  at gülü qapıb yeyir; Edwin hirsdən qızarır, qulaqlarından buxar; şahzadə gülür
  7  28–35 s  Edwin almanı çıxarıb atın arxasından keçir; at çiyni üzərindən göz vurur
  8  35–39 s  təpik! Edwin uçub ot tayasına düşür; alma atın ağzına
  9  39–42 s  at şahzadəyə məsum baxır
  10 42–51 s  kral mühafizəçilərlə darvazadan çıxır, hirslənir
  11 51–54 s  Edwin ot tayasından başını çıxarır, lələk başında
  12 54–60 s  at kameraya baxıb istehza ilə gülümsəyir, göz vurur, qaralma
"""
import bpy, bmesh, math, os, sys, random, importlib.util
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
be = load('build_edwin', os.path.join(ROOT, 'characters', 'edwin', 'build_edwin.py'))
rig = load('rig', os.path.join(ROOT, 'tools', 'rig.py'))
bh = load('build_horse', os.path.join(ROOT, 'characters', 'horse', 'build_horse.py'))
hu = load('build_human', os.path.join(ROOT, 'characters', 'humans', 'build_human.py'))
env = load('build_env', os.path.join(ROOT, 'env', 'build_env.py'))
AUDIO = os.path.join(ROOT, 'audio')
PI = math.pi; V = Vector
FPS = 30; END = 1800

# ---------------------------------------------------------------- köməkçilər
def face_dir(dx, dy): return math.atan2(dx, -dy)       # personaj -Y-ə baxır; (dx,dy) istiqamətinə dönmə bucağı
def kobj(o, f, loc=None, rotz=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rotz is not None: o.rotation_euler.z = rotz; o.keyframe_insert('rotation_euler', index=2, frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)
def P(arm, bone, f, rx=0.0, ry=0.0, rz=0.0):
    pb = arm.pose.bones[bone]; pb.rotation_euler = (rx, ry, rz); pb.keyframe_insert('rotation_euler', frame=f)
def rest(arm, f, bones=None):
    for pb in arm.pose.bones:
        if bones is None or pb.name in bones: pb.rotation_euler = (0, 0, 0); pb.keyframe_insert('rotation_euler', frame=f)
def visible(objs, f, on):
    for o in objs:
        if isinstance(o, str): o = bpy.data.objects.get(o)
        if o is None: continue
        o.hide_render = not on; o.hide_viewport = not on
        o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
def show_between(objs, f0, f1):
    visible(objs, 1, False); visible(objs, f0, True); visible(objs, f1, False)
def obj(n): return bpy.data.objects.get(n)

def walk(arm, f0, f1, p0, p1, period=22, amp=1.0, stride_bob=0.03, legs=True):
    d = (V(p1) - V(p0)); arm.rotation_euler.z = face_dir(d.x, d.y); arm.keyframe_insert('rotation_euler', index=2, frame=f0)
    for f in range(f0, f1 + 1, 2):
        k = (f - f0) / max(1, f1 - f0); ph = 2 * PI * (f - f0) / period
        arm.location = (p0[0] + d.x * k, p0[1] + d.y * k, abs(math.sin(ph)) * stride_bob * amp); arm.keyframe_insert('location', frame=f)
        if not legs: continue
        a = math.sin(ph) * 0.5 * amp
        P(arm, 'thigh.L', f, -a); P(arm, 'thigh.R', f, a)
        P(arm, 'shin.L', f, max(0, math.cos(ph)) * 0.75 * amp); P(arm, 'shin.R', f, max(0, -math.cos(ph)) * 0.75 * amp)
        P(arm, 'upper_arm.L', f, a * 0.6, 0, -0.08); P(arm, 'upper_arm.R', f, -a * 0.6, 0, 0.08)
        P(arm, 'forearm.L', f, -0.3); P(arm, 'forearm.R', f, -0.3)
    for b in ('thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'upper_arm.L', 'upper_arm.R', 'forearm.L', 'forearm.R'): P(arm, b, f1 + 4)
    arm.location = (p1[0], p1[1], 0); arm.keyframe_insert('location', frame=f1 + 4)

def breathe(arm, f0, f1, amp=0.03, period=70, bone='chest'):
    for f in range(f0, f1 + 1, 10):
        P(arm, bone, f, amp * math.sin(2 * PI * (f - f0) / period))

def horse_walk(arm, f0, f1, p0, p1, period=26):
    d = V(p1) - V(p0); arm.rotation_euler.z = face_dir(d.x, d.y); arm.keyframe_insert('rotation_euler', index=2, frame=f0)
    for f in range(f0, f1 + 1, 2):
        k = (f - f0) / max(1, f1 - f0); ph = 2 * PI * (f - f0) / period
        arm.location = (p0[0] + d.x * k, p0[1] + d.y * k, 0); arm.keyframe_insert('location', frame=f)
        for leg, off in (('f_upper.L', 0), ('f_upper.R', PI), ('h_upper.L', PI), ('h_upper.R', 0)):
            P(arm, leg, f, 0.35 * math.sin(ph + off))
    for leg in ('f_upper.L', 'f_upper.R', 'h_upper.L', 'h_upper.R'): P(arm, leg, f1 + 4)

# üz idarəsi
class Face:
    def __init__(self, prefix, mouths, skin=None, horse=False):
        self.p = prefix; self.m = mouths; self.skin = skin; self.horse = horse
    def lid(self, f, L, side=None):
        for s in ([side] if side else ['L', 'R']):
            o = obj(f'{self.p}_UpperLid.{s}')
            if o: o.rotation_euler.x = math.asin(2 * max(0, min(1, L)) - 1); o.keyframe_insert('rotation_euler', index=0, frame=f)
    def brow(self, f, dz, side=None):
        for s in ([side] if side else ['L', 'R']):
            o = obj(f'{self.p}_Brow.{s}')
            if o: o.location.z = dz; o.keyframe_insert('location', index=2, frame=f)
    def look(self, f, x, y=0.0):
        for s in ('L', 'R'):
            e = obj(f'{self.p}_EyeAim.{s}')
            if e: e.rotation_euler = (y * 0.35, 0, x * 0.45); e.keyframe_insert('rotation_euler', frame=f)
    def mouth(self, f, name):
        for k, objs in self.m.items(): visible(objs, f, k == name)
    def blink(self, f, open_L=0.2):
        self.lid(f - 2, open_L); self.lid(f, 1.0); self.lid(f + 3, open_L)
    def red(self, f, k):
        if not self.skin: return
        b = self.skin.node_tree.nodes['Principled BSDF'].inputs['Base Color']
        base = getattr(self, '_base', None)
        if base is None: base = self._base = tuple(b.default_value)
        tgt = (0.8, 0.12, 0.08, 1)
        b.default_value = tuple(base[i] + (tgt[i] - base[i]) * k for i in range(4)); b.keyframe_insert('default_value', frame=f)

def eye_aims(prefix, be_mod):
    for s, side in ((-1, 'R'), (1, 'L')):
        c = be_mod.eye_center(s); e = bpy.data.objects.new(f'{prefix}_EyeAim.{side}', None); bpy.context.scene.collection.objects.link(e)
        e.location = c; e.empty_display_size = 0.02
        bpy.context.view_layer.update()
        for nm in ('Iris', 'Pupil', 'Glint'):
            o = obj(f'{prefix}_{nm}.{side}')
            if o:
                mw = o.matrix_world.copy(); o.parent = e; o.matrix_parent_inverse = Matrix.Translation(-c); o.matrix_world = mw

def emissive(name, rgb, strength=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Emission Color'].default_value = (*rgb, 1); b.inputs['Emission Strength'].default_value = strength
    return m

def flat_shape(name, pts2d, material, thick=0.01):
    bm = bmesh.new(); vs = [bm.verts.new((x, 0, y)) for x, y in pts2d]; bm.faces.new(vs)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(material)
    s = o.modifiers.new('Solid', 'SOLIDIFY'); s.thickness = thick; return o

def heart_pts(s=0.06):
    return [(16 * math.sin(t) ** 3 * s / 16, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * s / 16) for t in [i / 24 * 2 * PI for i in range(24)]]
def star_pts(r=0.2):
    return [((r if i % 2 == 0 else r * 0.4) * math.cos(i / 16 * 2 * PI), (r if i % 2 == 0 else r * 0.4) * math.sin(i / 16 * 2 * PI)) for i in range(16)]

def word(text, loc, size=0.35, cam=None):
    cu = bpy.data.curves.new('Word', 'FONT'); cu.body = text; cu.size = size; cu.extrude = 0.02; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.offset = 0.012
    o = bpy.data.objects.new('FX_' + text, cu); bpy.context.scene.collection.objects.link(o); o.location = loc
    cu.materials.append(emissive('WordYellow', (1, 0.78, 0.15), 1.5))
    if cam:
        c = o.constraints.new('TRACK_TO'); c.target = cam; c.track_axis = 'TRACK_Z'; c.up_axis = 'UP_Y'
    return o

def pop(o, f0, f1, s=1.0):
    show_between([o], f0, f1)
    kobj(o, f0, scale=(0.01,) * 3); kobj(o, f0 + 4, scale=(s * 1.25,) * 3); kobj(o, f0 + 7, scale=(s,) * 3); kobj(o, f1 - 3, scale=(s,) * 3); kobj(o, f1, scale=(0.01,) * 3)

def outline(objs, width=0.006):
    om = bpy.data.materials.get('Outline') or bpy.data.materials.new('Outline')
    om.use_nodes = True; b = om.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (0.04, 0.03, 0.025, 1)
    b.inputs['Roughness'].default_value = 1.0; om.use_backface_culling = True
    for o in objs:
        if o.type != 'MESH' or max(o.scale) < 0.5 or len(o.data.vertices) < 30: continue
        if om.name not in [m.name for m in o.data.materials if m]: o.data.materials.append(om)
        s = o.modifiers.new('Outline', 'SOLIDIFY'); s.thickness = -width; s.offset = 1; s.use_flip_normals = True
        s.material_offset = len(o.data.materials) - 1; s.use_rim = False

# ---------------------------------------------------------------- səhnənin qurulması
def build_scene():
    # read_factory_settings Windows-da fon rejimində prosesi bağlayır; səhnəni əl ilə təmizləyirik
    sc = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for c in list(bpy.data.collections): bpy.data.collections.remove(c)
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights, bpy.data.curves):
        for d in list(blk):
            if d.users == 0: blk.remove(d)
    env.build(sc)
    # --- Edwin
    be.materials(); root = be.build('neutral')
    bpy.context.view_layer.update()
    for o in list(sc.objects):
        if o.parent == root: mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.data.objects.remove(root)
    ed_m = {'neutral': [o.name for o in sc.objects if o.name.startswith('Edwin_Mouth')]}
    for ex in ('smirk', 'happy', 'angry', 'shocked', 'embarrassed'):
        bf = set(o.name for o in sc.objects); be.mouth(be.SPEC['expressions'][ex]); ed_m[ex] = [o.name for o in sc.objects if o.name not in bf]
    eye_aims('Edwin', be)
    # rekvizitlər: gül, alma, lələk
    be.tube('Edwin_PropRoseStem', [be.B(-58, -205, 20), be.B(-57, -235, 26), be.B(-56, -265, 30)], [1.5 * be.K] * 3, 'Edwin', 'trousers')
    be.ellipsoid('Edwin_PropRose', be.B(-56, -270, 31), (7 * be.K, 7 * be.K, 6 * be.K), 'Edwin', 'patch')
    be.ellipsoid('Edwin_PropApple', be.B(-60, -196, 18), (9 * be.K,) * 3, 'Edwin', 'patch')
    be.ellipsoid('Edwin_Feather', be.H(*be.shellP(10, 10, 30)), (3 * be.K, 3 * be.K, 16 * be.K), 'Face', 'eye_white', rot=(0.3, 0.4, 0))
    rose_m = emissive('RoseRed', (0.75, 0.06, 0.05), 0.2); apple_m = emissive('AppleRed', (0.8, 0.1, 0.06), 0.15)
    obj('Edwin_PropRose').data.materials[0] = rose_m; obj('Edwin_PropApple').data.materials[0] = apple_m
    rig.convert_curves([o for o in sc.objects if o.name.startswith('Edwin_') and o.type == 'CURVE'])
    ed = rig.rig_human('Edwin', be.B, extra_rules={'PropRoseStem': 'hand.R', 'PropRose': 'hand.R', 'PropApple': 'hand.R', 'Feather': 'head'})
    # --- At
    harm = bh.build('neutral', extra_mouths=('smirk', 'grin', 'small', 'open'))
    hm = {'neutral': ['Horse_Mouth']}
    for m in ('smirk', 'grin', 'small', 'open'): hm[m] = [o.name for o in sc.objects if o.name.startswith('Horse_') and ('.' + m) in o.name]
    # --- digər personajlar
    H = {}; MS = {}
    for n, pos, ex in (('Princess', (0.55, 2.55), ('neutral', 'laugh', 'happy')), ('King', (0, 12.5), ('neutral', 'angry', 'shocked')),
                       ('Guard1', (-1.0, 12.6), ()), ('Guard2', (1.0, 12.6), ()), ('Villager1', (-4.2, 4.35), ()),
                       ('Villager2', (4.0, 7.25), ()), ('Villager3', (-9.0, 8.6), ())):
        ms = {}; arm, mod = hu.build_char(n, pos[0], pos[1], extra_mouths=ex, mouth_sets=ms); H[n] = (arm, mod); MS[n] = ms
        if n in ('Princess', 'King'):
            pass
    # konturlar
    outline([o for o in sc.objects if o.name.split('_')[0] in ('Edwin', 'Horse', 'Princess', 'King', 'Guard1', 'Guard2', 'Villager1', 'Villager2', 'Villager3')])
    return sc, ed, ed_m, harm, hm, H, MS

# ---------------------------------------------------------------- animasiya
def animate(sc, ed, ed_m, harm, hm, H, MS):
    E = Face('Edwin', ed_m, skin=be.MATS['skin'])
    HF = Face('Horse', hm, horse=True)
    pr, prm = H['Princess']; PF = Face('Princess', MS['Princess'])
    king, km = H['King']; KF = Face('King', MS['King'], skin=km.MATS['skin'])
    g1, g2 = H['Guard1'][0], H['Guard2'][0]
    for F, m in ((E, 'neutral'), (HF, 'neutral'), (PF, 'happy'), (KF, 'neutral')):
        F.mouth(1, m)
    E.red(1, 0)
    KF.red(1, 0)
    # başlanğıc mövqelər
    ed.location = (-10.5, 2.4, 0); kobj(ed, 1, loc=(-10.5, 2.4, 0), rotz=face_dir(1, 0))
    kobj(pr, 1, loc=(0.55, 2.55, 0), rotz=face_dir(-1, -0.6))
    kobj(harm, 1, loc=(1.75, 3.25, 0), rotz=face_dir(-1, 0.15))
    for a, x in ((king, 0.0), (g1, -1.05), (g2, 1.05)): kobj(a, 1, loc=(x, 13.0, 0), rotz=face_dir(0, -1))
    v1, v2, v3 = H['Villager1'][0], H['Villager2'][0], H['Villager3'][0]
    kobj(v1, 1, loc=(-4.2, 4.35, 0), rotz=face_dir(0, -1)); kobj(v2, 1, loc=(4.0, 7.25, 0), rotz=face_dir(0, -1))
    walk(v3, 1, 1790, (-9.0, 8.6), (7.5, 9.0), period=30, amp=0.7)
    for a in (pr, v1, v2, king, g1, g2): breathe(a, 1, END)
    for a in (v1, v2):
        for f in range(1, END, 160): P(a, 'head', f, 0, 0.35 * math.sin(f), 0)
    # mühafizəçilərin nizələri dik
    for a in (g1, g2): P(a, 'upper_arm.R', 1, -0.25, 0, 0.05); P(a, 'forearm.R', 1, -1.0)
    # göz qırpmaları
    for F, fr in ((E, (90, 300, 520, 980, 1330)), (PF, (60, 260, 610, 900, 1250, 1600)), (HF, (120, 400, 860, 1300)), (KF, (1300, 1500))):
        for f in fr: F.blink(f, 0.18 if F is not HF else 0.32)

    # 2: Edwin girir (150–270), şahzadəni görür (276–330)
    walk(ed, 150, 268, (-10.5, 2.4), (-5.4, 2.4))
    kobj(ed, 276, rotz=face_dir(1, 0)); P(ed, 'head', 276); P(ed, 'head', 290, -0.08, 0.2, 0)
    E.look(276, 0.3, 0); E.lid(280, 0.0); E.brow(280, 0.012); E.mouth(286, 'happy'); E.mouth(285, 'neutral')
    # ürəklər
    hm_mat = emissive('Heart', (0.95, 0.25, 0.35), 1.2); hearts = []
    for i in range(5):
        h = flat_shape('FX_Heart', heart_pts(0.05 + 0.01 * (i % 2)), hm_mat, 0.012); hearts.append(h)
        x0 = -5.35 + (i - 2) * 0.09; kobj(h, 286 + i * 6, loc=(x0, 2.3, 1.78)); kobj(h, 330, loc=(x0 + 0.05 * math.sin(i), 2.3, 2.25 + 0.05 * i))
        pop(h, 286 + i * 6, 330)
    # 3: gül tövləsi (331–480)
    E.mouth(331, 'neutral'); E.brow(331, 0.0); E.lid(331, 0.18)
    walk(ed, 331, 376, (-5.4, 2.4), (-4.3, 2.9))
    kobj(ed, 382, rotz=face_dir(0, 1))
    P(ed, 'upper_arm.R', 388); P(ed, 'upper_arm.R', 400, -1.1, 0, 0.1); P(ed, 'forearm.R', 400, -0.5); P(ed, 'upper_arm.R', 414, -0.3); P(ed, 'forearm.R', 414, -1.2)
    rose = [obj('Edwin_PropRose'), obj('Edwin_PropRoseStem')]; show_between(rose, 404, 722)
    kobj(ed, 420, rotz=face_dir(0, -1))
    P(ed, 'head', 426); P(ed, 'head', 432, 0.25, 0, 0.12); P(ed, 'head', 438, -0.12, 0, -0.05); P(ed, 'head', 446)   # kəkili atır
    E.mouth(440, 'smirk'); E.lid(440, 0.38); E.brow(442, 0.01, 'L')
    star_m = emissive('Sparkle', (1, 0.85, 0.3), 3.0)
    sp = flat_shape('FX_Sparkle', star_pts(0.09), star_m, 0.01); kobj(sp, 446, loc=(-4.15, 2.75, 1.8)); pop(sp, 446, 466)
    # 4: şahzadəyə gedir, diz çökür (481–600)
    E.mouth(481, 'happy'); E.lid(481, 0.12); E.brow(481, 0.006)
    walk(ed, 481, 556, (-4.3, 2.9), (-0.35, 2.45))
    kobj(ed, 562, rotz=face_dir(1, 0.05))
    for f, k in ((562, 0), (578, 1)):
        ed.location = (-0.35, 2.45, -0.36 * k); ed.keyframe_insert('location', frame=f)
        P(ed, 'thigh.L', f, -1.45 * k); P(ed, 'shin.L', f, 1.5 * k); P(ed, 'thigh.R', f, 0.15 * k); P(ed, 'shin.R', f, 1.55 * k)
        P(ed, 'upper_arm.R', f, -1.25 * k, 0, 0.15 * k); P(ed, 'forearm.R', f, -0.15 * k)
    PF.mouth(580, 'happy'); PF.lid(590, 0.3); P(pr, 'head', 580, 0.1, 0, -0.1)
    blush = emissive('Blush', (0.95, 0.4, 0.4), 0.3)
    # 5: at şübhəli baxır (601–690)
    HF.lid(605, 0.32); HF.lid(618, 0.62); HF.brow(618, -0.015); HF.look(618, 0.8, 0.1); P(harm, 'head', 600); P(harm, 'head', 620, 0, 0, -0.25)
    # 6: at gülü yeyir (691–840)
    for f, k in ((692, 0), (712, 1), (724, 1), (736, 0.3)):
        P(harm, 'neck1', f, 0.45 * k, 0, -0.35 * k); P(harm, 'neck2', f, 0.35 * k, 0, -0.1 * k); P(harm, 'head', f, -0.2 * k, 0, -0.3 * k)
    HF.mouth(706, 'open'); HF.mouth(722, 'neutral')
    for f in range(736, 800, 8): P(harm, 'head', f, 0.08 * (1 if (f // 8) % 2 else -1), 0, -0.1)                 # çeynəyir
    P(harm, 'head', 806); P(harm, 'neck1', 806); P(harm, 'neck2', 806)
    HF.mouth(806, 'smirk'); HF.lid(806, 0.45); HF.brow(806, 0.01); HF.look(806, 0, 0)
    xirt = word('XIRT!', (0.4, 2.2, 1.5)); pop(xirt, 724, 752, 1.0)
    E.mouth(724, 'shocked'); E.lid(724, 0.0); E.brow(724, 0.015)
    E.mouth(760, 'angry'); E.brow(760, -0.01); E.lid(760, 0.35); E.red(760, 0); E.red(790, 0.85)
    for i in range(6):  # buxar
        for s in (-1, 1):
            st = bpy.data.objects.new('FX_Steam', bpy.data.meshes.new('st')); sc.collection.objects.link(st)
            bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1); bm.to_mesh(st.data); bm.free()
            st.data.materials.append(emissive('Steam', (0.95, 0.95, 0.95), 0.6))
            f0 = 792 + i * 7; base = V((-0.35 + s * 0.13, 2.45, 1.25))
            kobj(st, f0, loc=base, scale=(0.02,) * 3); kobj(st, f0 + 18, loc=base + V((s * 0.08, 0, 0.35)), scale=(0.07,) * 3)
            show_between([st], f0, f0 + 19)
    PF.mouth(770, 'laugh'); P(pr, 'upper_arm.R', 770, -1.6, 0, 0.3); P(pr, 'forearm.R', 770, -1.7)
    for f in range(776, 840, 6): P(pr, 'chest', f, 0.06 * (1 if (f // 6) % 2 else -1))
    PF.mouth(850, 'happy'); P(pr, 'upper_arm.R', 850); P(pr, 'forearm.R', 850)
    # 7: alma və atın arxası (841–1050)
    for f, k in ((841, 1), (860, 0)):
        ed.location = (-0.35, 2.45, -0.36 * k); ed.keyframe_insert('location', frame=f)
        for b, r in (('thigh.L', -1.45), ('shin.L', 1.5), ('thigh.R', 0.15), ('shin.R', 1.55)): P(ed, b, f, r * k)
    E.red(880, 0.85); E.red(940, 0.0); E.mouth(900, 'smirk'); E.brow(900, 0.0); E.lid(900, 0.3)
    walk(ed, 862, 946, (-0.35, 2.45), (3.05, 2.45))
    kobj(ed, 952, rotz=face_dir(-1, 0))
    apple = [obj('Edwin_PropApple')]; show_between(apple, 905, 1068)
    P(ed, 'upper_arm.R', 952); P(ed, 'upper_arm.R', 966, -1.3, 0, 0.1); P(ed, 'forearm.R', 966, -0.3)
    # at çiyni üzərindən geri baxır, göz vurur
    for f, k in ((960, 0), (984, 1), (1050, 1), (1062, 0.4)):
        P(harm, 'neck1', f, 0, 0, 0.55 * k); P(harm, 'neck2', f, 0, 0, 0.45 * k); P(harm, 'head', f, 0, 0, 0.5 * k)
    HF.mouth(990, 'grin'); HF.lid(996, 0.45, 'L'); HF.lid(1002, 1.0, 'L'); HF.lid(1010, 0.45, 'L'); HF.brow(996, 0.02, 'R')
    for f, a in ((990, 0), (1000, -0.6), (1010, -0.2), (1020, -0.6), (1030, 0)): P(harm, 'tail1', f, a)
    # 8: təpik (1051–1100) və uçuş (1068–1150)
    P(harm, 'h_upper.L', 1054); P(harm, 'h_upper.L', 1062, 0.5); P(harm, 'h_upper.L', 1067, -1.25); P(harm, 'h_cannon.L', 1067, 0.2); P(harm, 'h_upper.L', 1080, -1.1); P(harm, 'h_upper.L', 1095); P(harm, 'h_cannon.L', 1095)
    P(harm, 'h_upper.R', 1062, 0.3); P(harm, 'h_upper.R', 1067, -0.9); P(harm, 'h_upper.R', 1095)
    bo = word('BOİNQ!', (3.2, 2.0, 1.4)); pop(bo, 1067, 1092, 1.1)
    st2 = flat_shape('FX_Impact', star_pts(0.35), star_m, 0.01); kobj(st2, 1067, loc=(3.05, 2.3, 0.9)); pop(st2, 1067, 1080, 1.0)
    E.mouth(1068, 'shocked'); E.lid(1068, 0.0); E.brow(1068, 0.02); E.red(1068, 0)
    hay = (5.65, 2.65)
    for f in range(1068, 1151, 2):
        k = (f - 1068) / 82
        x = 3.05 + (hay[0] - 3.05) * k; y = 2.45 + (hay[1] - 2.45) * k; z = 2.6 * math.sin(PI * k) + 0.55 * k
        ed.location = (x, y, z); ed.keyframe_insert('location', frame=f)
        ed.rotation_euler = (0, -2 * PI * 1.25 * k, face_dir(-1, 0)); ed.keyframe_insert('rotation_euler', frame=f)
    for b, r in (('upper_arm.L', (0, 0, -2.2)), ('upper_arm.R', (0, 0, 2.2)), ('thigh.L', (-0.4, 0, 0)), ('thigh.R', (0.4, 0, 0))): P(ed, b, 1072, *r)
    # ot tayasına baş üstə düşdü
    ed.location = (hay[0], hay[1], 1.05); ed.rotation_euler = (0, PI, face_dir(-1, 0)); ed.keyframe_insert('location', frame=1152); ed.keyframe_insert('rotation_euler', frame=1152)
    P(ed, 'thigh.L', 1152, -0.5); P(ed, 'thigh.R', 1152, 0.4); P(ed, 'shin.L', 1152, 0.8)
    for f in range(1160, 1260, 10): P(ed, 'thigh.L', f, -0.5 + 0.3 * math.sin(f)); P(ed, 'thigh.R', f, 0.4 - 0.3 * math.sin(f))
    puf = word('PUF!', (hay[0], hay[1] - 0.6, 2.3)); pop(puf, 1150, 1176, 1.0)
    # sürət xətləri
    sl_m = emissive('Lines', (1, 1, 1), 1.0); lines = []
    for i in range(6):
        ln = flat_shape('FX_Line', [(-0.35, -0.006), (0.35, -0.006), (0.35, 0.006), (-0.35, 0.006)], sl_m, 0.004); lines.append(ln)
        for f in range(1072, 1150, 4):
            k = (f - 1068) / 82; x = 3.05 + (hay[0] - 3.05) * k - 0.6; z = 2.6 * math.sin(PI * k) + 0.55 * k + 0.4 + (i - 2.5) * 0.12
            kobj(ln, f, loc=(x, 2.3, z), rot=(0, -math.atan2(2.6 * PI * math.cos(PI * k) / 82 * 30, 2.6), 0))
        show_between([ln], 1072, 1150)
    # alma atın ağzına
    fa = bpy.data.objects.new('FX_Apple', obj('Edwin_PropApple').data.copy()); sc.collection.objects.link(fa)
    fa.scale = obj('Edwin_PropApple').scale
    for f in range(1068, 1176, 3):
        k = (f - 1068) / 108; p = V((3.1, 2.5, 1.0)).lerp(V((0.75, 3.2, 1.72)), k); p.z += 4.0 * math.sin(PI * k)
        kobj(fa, f, loc=p)
    show_between([fa], 1068, 1176)
    for f, k in ((1150, 0), (1166, 1), (1178, 1), (1190, 0)): P(harm, 'head', f, -0.35 * k, 0, 0); P(harm, 'neck2', f, -0.25 * k)
    HF.mouth(1150, 'open'); HF.mouth(1177, 'smirk')
    xirt2 = word('XIRT!', (0.7, 2.7, 2.3)); pop(xirt2, 1177, 1200, 0.9)
    # 9: məsum baxış (1181–1260)
    for f, k in ((1062, 0.4), (1100, 0)): P(harm, 'neck1', f, 0, 0, 0.55 * k); P(harm, 'neck2', f, 0, 0, 0.45 * k)
    HF.mouth(1200, 'small'); HF.lid(1200, 0.0); HF.brow(1200, 0.03); HF.look(1200, -0.3, -0.5)
    P(harm, 'head', 1200, 0.1, 0, -0.3); P(harm, 'ear.L', 1200, 0.3); P(harm, 'ear.R', 1200, 0.3)
    PF.mouth(1210, 'neutral'); P(pr, 'head', 1210, 0, 0, 0.25)
    # 10: kral (1261–1530)
    walk(king, 1262, 1400, (0.0, 13.0), (0.9, 6.4), period=28)
    walk(g1, 1262, 1400, (-1.05, 13.0), (-0.3, 6.9), period=26)
    walk(g2, 1262, 1400, (1.05, 13.0), (2.1, 6.9), period=26)
    for a in (g1, g2):
        for f in range(1262, 1404, 20): P(a, 'upper_arm.R', f, -0.25, 0, 0.05); P(a, 'forearm.R', f, -1.0)
    kobj(king, 1410, rotz=face_dir(0.6, -1))
    KF.mouth(1440, 'angry'); KF.brow(1440, -0.012); KF.lid(1440, 0.4); KF.red(1440, 0); KF.red(1470, 0.6)
    for f in range(1444, 1530, 6):
        P(king, 'upper_arm.R', f, -2.3, 0, 0.3); P(king, 'forearm.R', f, -0.6 + 0.35 * (1 if (f // 6) % 2 else -1))
    P(king, 'upper_arm.R', 1534); P(king, 'forearm.R', 1534)
    for a in (g1, g2): P(a, 'upper_arm.R', 1450, -0.25, 0, 0.05); P(a, 'upper_arm.R', 1462, -1.2, 0, 0.1); P(a, 'forearm.R', 1462, -0.2)
    # 11: Edwin ot tayasından başını çıxarır (1531–1620)
    ed.location = (hay[0], hay[1] + 0.05, -0.9); ed.rotation_euler = (0, 0, face_dir(-0.5, -1)); ed.keyframe_insert('location', frame=1531); ed.keyframe_insert('rotation_euler', frame=1531)
    rest(ed, 1531)
    ed.location = (hay[0], hay[1] + 0.05, 0.42); ed.keyframe_insert('location', frame=1541)
    show_between([obj('Edwin_Feather')], 1531, END + 1)
    E.mouth(1541, 'shocked'); E.lid(1541, 0.0); E.brow(1541, 0.02); E.look(1541, -0.6, 0.0); E.look(1580, 0.0, 0.0)
    E.mouth(1590, 'embarrassed'); E.brow(1590, 0.008)
    # 12: at kameraya (1621–1800)
    for f, k in ((1621, 0), (1645, 1)): P(harm, 'neck2', f, 0, 0, 0.35 * k); P(harm, 'head', f, 0.1 * k, 0, 0.75 * k)
    HF.look(1645, 0.4, 0.0); HF.mouth(1660, 'smirk'); HF.lid(1660, 0.45); HF.brow(1670, 0.03, 'L'); HF.brow(1670, -0.01, 'R')
    HF.lid(1712, 0.45, 'R'); HF.lid(1717, 1.0, 'R'); HF.lid(1726, 0.45, 'R')
    sp2 = flat_shape('FX_Sparkle2', star_pts(0.08), star_m, 0.01); kobj(sp2, 1716, loc=(1.0, 2.75, 1.95)); pop(sp2, 1716, 1740)
    HF.mouth(1745, 'grin')
    # son qaralma
    sc.view_settings.exposure = 0; sc.view_settings.keyframe_insert('exposure', frame=1775)
    sc.view_settings.exposure = -10; sc.view_settings.keyframe_insert('exposure', frame=END)

# ---------------------------------------------------------------- kameralar
def cameras(sc, ed, harm, H):
    def tgt_bone(name, arm, bone, off=(0, 0, 0)):
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
        e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = bone; e.location = off; return e
    def tgt(name, p):
        e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = p; return e
    cams = []
    def shot(f0, f1, locs, target, lens=32, name='Cam'):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_fit = 'VERTICAL'; cd.clip_end = 300
        c = bpy.data.objects.new(name, cd); sc.collection.objects.link(c)
        ct = c.constraints.new('TRACK_TO'); ct.target = target; ct.track_axis = 'TRACK_NEGATIVE_Z'; ct.up_axis = 'UP_Y'
        for f, p in locs: kobj(c, f, loc=p)
        m = sc.timeline_markers.new(name, frame=f0); m.camera = c; cams.append(c); return c
    edH = tgt_bone('T_EdHead', ed, 'head', (0, -0.02, 0)); edC = tgt_bone('T_EdChest', ed, 'chest')
    hH = tgt_bone('T_HorseHead', harm, 'head', (0, 0.05, 0)); kH = tgt_bone('T_KingHead', H['King'][0], 'head')
    T = lambda n, p: tgt(n, p)
    shot(1, 150, [(1, (0, -5, 13)), (150, (-1.0, -7.5, 2.4))], T('T1', (0, 6, 3.0)), 26, 'S01_Kran')
    t2 = T('T2', (-10.5, 2.4, 1.3)); kobj(t2, 150, loc=(-10.5, 2.4, 1.3)); kobj(t2, 270, loc=(-5.4, 2.4, 1.3))
    shot(151, 275, [(151, (-9.6, -0.9, 1.5)), (275, (-4.6, -0.9, 1.5))], t2, 30, 'S02_Track')
    shot(276, 330, [(276, (-4.75, 1.55, 1.62)), (330, (-4.85, 1.7, 1.64))], edH, 50, 'S03_EdwinCU')
    shot(331, 480, [(331, (-3.0, -0.4, 1.45)), (480, (-3.3, 0.2, 1.5))], edC, 30, 'S04_Stall')
    shot(481, 600, [(481, (-1.6, -3.3, 1.55)), (600, (-0.8, -2.2, 1.35))], T('T5', (0.1, 2.6, 1.0)), 30, 'S05_TwoShot')
    shot(601, 690, [(601, (0.7, 1.75, 1.85)), (690, (0.75, 1.95, 1.85))], hH, 55, 'S06_HorseCU')
    shot(691, 840, [(691, (0.1, -1.6, 1.25)), (840, (0.3, -1.3, 1.3))], T('T7', (0.4, 2.7, 1.05)), 28, 'S07_Eat')
    shot(841, 960, [(841, (1.0, -3.4, 1.7)), (960, (1.8, -3.0, 1.6))], T('T8', (1.6, 2.7, 1.0)), 28, 'S08_Behind')
    shot(961, 1050, [(961, (2.9, 1.7, 2.05)), (1050, (2.7, 1.85, 2.0))], hH, 45, 'S09_Wink')
    shot(1051, 1100, [(1051, (3.4, -2.2, 1.0)), (1100, (3.4, -2.4, 1.1))], T('T10', (3.0, 2.6, 1.0)), 28, 'S10_Kick')
    shot(1101, 1180, [(1101, (4.0, -2.8, 1.8)), (1180, (5.0, -2.6, 1.5))], T('T11', (5.4, 2.6, 1.3)), 24, 'S11_Fly')
    shot(1181, 1260, [(1181, (0.35, 1.95, 1.75)), (1260, (0.45, 2.1, 1.78))], hH, 50, 'S12_Innocent')
    shot(1261, 1440, [(1261, (1.4, 2.4, 0.5)), (1440, (1.2, 3.4, 0.7))], T('T13', (0.6, 9.0, 2.0)), 22, 'S13_King')
    shot(1441, 1530, [(1441, (1.15, 4.95, 1.85)), (1530, (1.1, 5.1, 1.85))], kH, 45, 'S14_KingCU')
    shot(1531, 1620, [(1531, (4.75, 1.05, 2.05)), (1620, (4.85, 1.25, 2.05))], edH, 40, 'S15_Hay')
    shot(1621, 1800, [(1621, (0.55, 0.9, 1.85)), (1800, (0.85, 1.75, 1.88))], hH, 40, 'S16_Final')
    sc.camera = cams[0]
    return cams

# ---------------------------------------------------------------- səs
SOUNDS = [(286, '01_harp', 0.7), (300, '02_heartbeat', 0.6), (446, '04_angel', 0.5), (612, '03_screech', 0.7), (700, '05_stretch', 0.7),
          (724, '06_crunch', 1.4), (792, '12_kettle', 0.5), (778, '09_giggle', 0.9), (1002, '04_angel', 0.4), (1066, '10_kick', 0.9),
          (1150, '14_hay', 1.2), (1177, '06_crunch', 1.1), (1262, '19_fanfare', 0.8), (1444, '16_trombone', 0.0), (1545, '20_gulp', 1.0),
          (1716, '04_angel', 0.5), (1745, '16_trombone', 0.0)]
def sound(sc):
    se = sc.sequence_editor_create()
    coll = se.strips if hasattr(se, 'strips') else se.sequences
    ch = 2
    for f, n, vol in SOUNDS:
        if vol <= 0: continue
        p = os.path.join(AUDIO, n + '.mp3')
        if not os.path.exists(p): continue
        s = coll.new_sound(n, p, ch, f); s.volume = vol; ch = 2 + (ch - 1) % 6
    mp = os.path.join(AUDIO, '18_music_loop.mp3')
    if os.path.exists(mp):
        for i, f in enumerate(range(1, END, 590)):
            s = coll.new_sound('music', mp, 1 if i % 2 == 0 else 8, f); s.volume = 0.28

# ---------------------------------------------------------------- render ayarları
def render_settings(sc, out, res=(1080, 1920)):
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = END
    try: sc.eevee.taa_render_samples = 24
    except Exception: pass
    for a in ('use_shadows', 'use_raytracing'):
        if hasattr(sc.eevee, a): setattr(sc.eevee, a, True)
    sc.view_settings.view_transform = 'Standard'
    try:
        if hasattr(sc.render.image_settings, 'media_type'): sc.render.image_settings.media_type = 'VIDEO'
        sc.render.image_settings.file_format = 'FFMPEG'
        sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'
        sc.render.ffmpeg.audio_codec = 'AAC'; sc.render.ffmpeg.audio_bitrate = 192
    except Exception as e:          # FFmpeg-siz Blender: PNG ardıcıllığı
        print('FFmpeg yoxdur, PNG:', e); sc.render.image_settings.file_format = 'PNG'
    sc.render.filepath = out
    # yumşaq doldurucu işıq
    l = bpy.data.lights.new('Fill', 'AREA'); l.energy = 600; l.size = 8; o = bpy.data.objects.new('Fill', l); sc.collection.objects.link(o)
    o.location = (-3, -8, 6); o.rotation_euler = (math.radians(60), 0, math.radians(-20))

def main(out_blend=None, out_video=None, res=(1080, 1920)):
    sc, ed, ed_m, harm, hm, H, MS = build_scene()
    animate(sc, ed, ed_m, harm, hm, H, MS)
    cameras(sc, ed, harm, H)
    sound(sc)
    render_settings(sc, out_video or os.path.join(ROOT, 'renders', 'episode01_'), res)
    if out_blend: bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    return sc

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    ob = argv[argv.index('--build') + 1] if '--build' in argv else os.path.join(ROOT, 'renders', 'episode01.blend')
    main(ob)
