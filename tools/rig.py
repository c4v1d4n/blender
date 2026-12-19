"""Riq modulu: insan və at skeletləri, əyrilərin meşə çevrilməsi, məsafəyə əsaslanan dəri çəkiləri.

Ümumi qayda:
  - geyim və bədən meşləri Armature modifikatoru ilə sümüklərə bağlanır (yumşaq çəkilər);
  - üz hissələri (göz, qapaq, qaş, ağız, burun, saç) baş sümüyünə bilavasitə bağlanır (bone parent),
    ona görə onların öz animasiyası (qapağın fırlanması, qaşın qalxması) baş fırlananda da düzgün qalır.
Sümük oxları: hər sümüyün yerli Z oxu irəliyə (-Y) baxır, yerli X oxu yana. Əyilmə = X oxu ətrafında fırlanma.
"""
import bpy, math
from mathutils import Vector, Matrix

def seg_dist(p, a, b):
    ab = b - a; t = max(0.0, min(1.0, (p - a).dot(ab) / max(ab.length_squared, 1e-12)))
    return (p - (a + ab * t)).length

def convert_curves(objs=None):
    """əyri obyektləri (qollar, saç topaları, qaşlar) eyni adlı meş obyektlərə çevirir"""
    out = []
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in list(objs if objs is not None else bpy.context.scene.objects):
        if ob.type != 'CURVE': continue
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        new = bpy.data.objects.new(ob.name + '_m', me)
        for c in ob.users_collection: c.objects.link(new)
        new.parent = ob.parent; new.matrix_world = ob.matrix_world.copy()
        for p in me.polygons: p.use_smooth = True
        name = ob.name; bpy.data.objects.remove(ob); new.name = name; out.append(new)
    return out

def build_armature(name, bones, B, collection=None):
    """bones: {ad: (baş, uc, valideyn)} spesifikasiya koordinatlarında; B: koordinat → Blender Vector"""
    arm = bpy.data.armatures.new(name); ob = bpy.data.objects.new(name, arm)
    (collection or bpy.context.scene.collection).objects.link(ob)
    arm.display_type = 'STICK'; ob.show_in_front = True
    bpy.context.view_layer.objects.active = ob
    for o in bpy.context.selected_objects: o.select_set(False)
    ob.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm.edit_bones
    for n, (h, t, par) in bones.items():
        b = eb.new(n); b.head = B(*h); b.tail = B(*t)
    for n, (h, t, par) in bones.items():
        b = eb[n]
        if par: b.parent = eb[par]; b.use_connect = (eb[par].tail - b.head).length < 1e-4
        b.align_roll(Vector((0, -1, 0)) if abs((b.tail - b.head).normalized().y) < 0.9 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ob.pose.bones: pb.rotation_mode = 'XYZ'
    return ob

def bone_parent(ob, arm, bone):
    """obyekti sümüyə bağlayır; dünya mövqeyi və öz fırlanma/yer dəyərləri dəyişmir"""
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    b = arm.data.bones[bone]
    pm = arm.matrix_world @ b.matrix_local @ Matrix.Translation((0, b.length, 0))
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = bone
    ob.matrix_parent_inverse = pm.inverted()
    ob.matrix_world = mw

def skin(ob, arm, bone_names, power=4.0, cutoff=0.03):
    """meşə Armature modifikatoru və məsafəyə əsaslanan çəkilər verir"""
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    segs = []
    for n in bone_names:
        b = arm.data.bones[n]
        segs.append((n, arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local))
    groups = {n: (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)) for n in bone_names}
    for v in ob.data.vertices:
        p = mw @ v.co
        ws = [(n, 1.0 / (seg_dist(p, a, b) + 1e-3) ** power) for n, a, b in segs]
        tot = sum(w for _, w in ws); ws = [(n, w / tot) for n, w in ws]
        ws = [(n, w) for n, w in ws if w > cutoff]; tot = sum(w for _, w in ws)
        for n, w in ws: groups[n].add([v.index], w / tot, 'REPLACE')
    ob.parent = arm; ob.parent_type = 'OBJECT'; ob.matrix_parent_inverse = arm.matrix_world.inverted()
    ob.matrix_world = mw
    m = ob.modifiers.new('Armature', 'ARMATURE'); m.object = arm
    ob.modifiers.move(len(ob.modifiers) - 1, 0)
    return ob

# ---------------------------------------------------------------- insan skeleti (spesifikasiya vahidləri: boy 550)
def human_bones(s=1.0, arm_spread=1.0):
    def S(x, y, z): return (x * s, y * s, z * s)
    B = {
        'root': (S(0, 0, 0), S(0, 0, 60), None),
        'hips': (S(0, -270, 0), S(0, -312, 0), 'root'),
        'spine': (S(0, -312, 0), S(0, -365, 2), 'hips'),
        'chest': (S(0, -365, 2), S(0, -426, 1), 'spine'),
        'neck': (S(0, -428, 2), S(0, -456, 3), 'chest'),
        'head': (S(0, -456, 3), S(0, -560, 4), 'neck'),
    }
    for side, k in (('L', 1), ('R', -1)):
        B[f'shoulder.{side}'] = (S(k * 10, -420, 0), S(k * 50 * arm_spread, -406, 0), 'chest')
        B[f'upper_arm.{side}'] = (S(k * 52 * arm_spread, -404, 0), S(k * 62 * arm_spread, -318, -6), f'shoulder.{side}')
        B[f'forearm.{side}'] = (S(k * 62 * arm_spread, -318, -6), S(k * 60 * arm_spread, -238, 6), f'upper_arm.{side}')
        B[f'hand.{side}'] = (S(k * 60 * arm_spread, -238, 6), S(k * 58 * arm_spread, -178, 12), f'forearm.{side}')
        B[f'thigh.{side}'] = (S(k * 18, -268, 0), S(k * 19, -146, 4), 'hips')
        B[f'shin.{side}'] = (S(k * 19, -146, 4), S(k * 18, -42, 0), f'thigh.{side}')
        B[f'foot.{side}'] = (S(k * 18, -42, 0), S(k * 19, -10, 46), f'shin.{side}')
    return B

HEAD_PARTS = ('Head', 'Ear', 'EarInner', 'Nose', 'Nostril', 'Hair', 'Eye', 'Iris', 'Pupil', 'Glint', 'UpperLid', 'LowerLid',
              'LidClosed', 'LidArc', 'Brow', 'Mouth', 'Freckle', 'Blush', 'Crown', 'Veil', 'Beard', 'Moustache', 'Helmet', 'Hood', 'Circlet', 'Braid', 'Cap', 'Coif', 'Wimple', 'Gem', 'Fleur', 'Drape', 'Nasal', 'HairSide')

def rig_human(prefix, B, s=1.0, collection=None, extra_rules=None):
    """prefix_ ilə başlayan bütün obyektləri insan skeletinə bağlayır"""
    arm = build_armature(prefix + '_Rig', human_bones(s), B, collection)
    objs = [o for o in bpy.context.scene.objects if o.name.startswith(prefix + '_') and o.type == 'MESH']
    torso = ['hips', 'spine', 'chest', 'neck', 'thigh.L', 'thigh.R', 'shoulder.L', 'shoulder.R']
    for o in objs:
        if o.parent and o.parent.type == 'EMPTY': continue
        n = o.name[len(prefix) + 1:]
        side = 'L' if '.L' in n else ('R' if '.R' in n else None)
        if side is None and o.data.vertices:
            cx = sum((o.matrix_world @ v.co).x for v in o.data.vertices) / len(o.data.vertices)
            side_guess = 'L' if cx > 0 else 'R'
        else: side_guess = side
        base = n.split('.')[0].split('_')[0]
        rule = (extra_rules or {}).get(base)
        if rule == 'head' or base in HEAD_PARTS: bone_parent(o, arm, 'head'); continue
        if isinstance(rule, str): bone_parent(o, arm, rule.replace('*', side_guess)); continue
        if rule: skin(o, arm, [r.replace('*', side_guess) for r in rule]); continue
        if base in ('Neck', 'AdamsApple'): skin(o, arm, ['chest', 'neck', 'head'])
        elif base in ('Palm', 'Finger', 'Thumb', 'Hand', 'Glove'): bone_parent(o, arm, f'hand.{side_guess}')
        elif base in ('Sleeve', 'ElbowPatch', 'SleeveFold', 'Cuff', 'Arm'):
            skin(o, arm, [f'shoulder.{side_guess}', f'upper_arm.{side_guess}', f'forearm.{side_guess}', f'hand.{side_guess}', 'chest'])
        elif base in ('Trouser', 'Leg', 'Hose'): skin(o, arm, ['hips', f'thigh.{side_guess}', f'shin.{side_guess}'])
        elif base in ('Wrap', 'BootCuff'): skin(o, arm, [f'thigh.{side_guess}', f'shin.{side_guess}', f'foot.{side_guess}'])
        elif base in ('Boot', 'Shoe'): skin(o, arm, [f'shin.{side_guess}', f'foot.{side_guess}'])
        else: skin(o, arm, torso)
    for e in [o for o in bpy.context.scene.objects if o.type == 'EMPTY' and o.name.startswith(prefix + '_EyeAim')]:
        bone_parent(e, arm, 'head')
    return arm

# ---------------------------------------------------------------- poza köməkçiləri
def pose(arm, bone, rx=0.0, ry=0.0, rz=0.0, frame=None):
    pb = arm.pose.bones[bone]; pb.rotation_euler = (rx, ry, rz)
    if frame is not None: pb.keyframe_insert('rotation_euler', frame=frame)

def walk_cycle(arm, f0, f1, stride=0.55, period=24, start=(0, 0), end=(0, 1), turn=0.0, amp=1.0, bob=0.025):
    """f0..f1 arasında yeriş: kökü start→end aparır, ayaqları və qolları yelləyir (hər 2 kadrda açar)"""
    sx, sy = start; ex, ey = end
    for f in range(f0, f1 + 1, 2):
        k = (f - f0) / max(1, f1 - f0); ph = 2 * math.pi * (f - f0) / period
        root = arm.pose.bones['root']
        root.location = (0, 0, 0)
        arm.location = (sx + (ex - sx) * k, sy + (ey - sy) * k, abs(math.sin(ph)) * bob * amp); arm.keyframe_insert('location', frame=f)
        a = math.sin(ph) * 0.55 * amp
        pose(arm, 'thigh.L', -a, 0, 0, f); pose(arm, 'thigh.R', a, 0, 0, f)
        pose(arm, 'shin.L', max(0, math.cos(ph)) * 0.7 * amp, 0, 0, f); pose(arm, 'shin.R', max(0, -math.cos(ph)) * 0.7 * amp, 0, 0, f)
        pose(arm, 'upper_arm.L', a * 0.7, 0, 0, f); pose(arm, 'upper_arm.R', -a * 0.7, 0, 0, f)
        pose(arm, 'forearm.L', -0.25 * amp, 0, 0, f); pose(arm, 'forearm.R', -0.25 * amp, 0, 0, f)
        pose(arm, 'spine', 0.04 * amp, 0, math.sin(ph) * 0.06 * amp, f)
