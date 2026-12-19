"""Edwin — 5 saniyəlik nümunə animasiya (riqsiz, hissələrin özləri hərəkət edir).

İstifadə: python tools/anim_sample.py [--frames 1-150] [--samples 8] [--res 720x1280]
Kadrlar: characters/edwin/anim/frames/####.jpg  →  ffmpeg ilə 30 fps 1080x1920 videoya yığılır.
"""
import bpy, math, os, sys, importlib.util
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, 'characters', 'edwin')
OUT = os.path.join(CH, 'anim', 'frames'); os.makedirs(OUT, exist_ok=True)
sp = importlib.util.spec_from_file_location('build_edwin', os.path.join(CH, 'build_edwin.py'))
be = importlib.util.module_from_spec(sp); sp.loader.exec_module(be)
sp2 = importlib.util.spec_from_file_location('render_previews', os.path.join(ROOT, 'tools', 'render_previews.py'))
args = sys.argv[1:]
FR = args[args.index('--frames') + 1] if '--frames' in args else '1-150'
F0, F1 = map(int, FR.split('-'))
SAMPLES = int(args[args.index('--samples') + 1]) if '--samples' in args else 8
RW, RH = map(int, (args[args.index('--res') + 1] if '--res' in args else '720x1280').split('x'))
K = be.K; PI = math.pi

be.reset(); root = be.build('neutral')
sc = bpy.context.scene
objs = {o.name: o for o in sc.objects}
neutral_mouth = [o for o in sc.objects if o.name.startswith('Edwin_Mouth')]
be.mouth(be.SPEC['expressions']['smirk'])
smirk_mouth = [o for o in sc.objects if o.name.startswith('Edwin_Mouth') and o not in neutral_mouth]
for o in smirk_mouth: o.parent = root

def empty(name, loc):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; e.empty_display_size = 0.03; return e
def parent_keep(child, par):
    bpy.context.view_layer.update()
    mw = child.matrix_world.copy(); child.parent = par; child.matrix_world = mw

# göz bəbəkləri: göz mərkəzində fırlanan boş obyektlər
eyeP = {}
for s, side in ((-1, 'R'), (1, 'L')):
    e = empty(f'EyeAim.{side}', be.eye_center(s)); eyeP[side] = e
    for nm in ('Iris', 'Pupil', 'Glint'):
        o = objs.get(f'Edwin_{nm}.{side}')
        if o: parent_keep(o, e)
# kəkil: kökündən fırlanan pivot
lockP = empty('ForelockPivot', be.H(*be.shellP(-4, 36, 6)))
for nm in ('Edwin_Hair_forelock', 'Edwin_Hair_forelock2'): parent_keep(objs[nm], lockP)
# baş: boyunun üstündən fırlanır
headP = empty('HeadPivot', be.B(0, -452, 2))
HEAD = ('Edwin_Head', 'Edwin_Ear', 'Edwin_EarInner', 'Edwin_Nose', 'Edwin_Nostril', 'Edwin_Hair', 'Edwin_Eye', 'Edwin_UpperLid',
        'Edwin_LowerLid', 'Edwin_Brow', 'Edwin_Mouth', 'Edwin_Freckle')
bpy.context.view_layer.update()
for o in list(sc.objects):
    if o.parent in (root, None) and o.name.startswith(HEAD): parent_keep(o, headP)
for e in list(eyeP.values()) + [lockP]: parent_keep(e, headP)
parent_keep(headP, root)

# ulduz parıltısı (2D komiks effekti)
import bmesh
bm = bmesh.new(); pts = []
for i in range(16):
    r = 1.0 if i % 2 == 0 else 0.35; a = i / 16 * 2 * PI
    pts.append(bm.verts.new((r * math.cos(a), 0, r * math.sin(a))))
bm.faces.new(pts); me = bpy.data.meshes.new('Star'); bm.to_mesh(me); bm.free()
star = bpy.data.objects.new('Sparkle', me); sc.collection.objects.link(star)
sm = bpy.data.materials.new('Sparkle'); sm.use_nodes = True
b = sm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (1, 0.82, 0.25, 1)
b.inputs['Emission Color'].default_value = (1, 0.85, 0.3, 1); b.inputs['Emission Strength'].default_value = 3.0
me.materials.append(sm)
star.location = be.surf(30, 24, 14); star.scale = (1e-4,) * 3; parent_keep(star, headP)

# ---------------------------------------------------------------- açar kadrlar
def key(o, path, f, v, idx=None):
    if idx is None: setattr(o, path, v); o.keyframe_insert(path, frame=f)
    else: getattr(o, path)[idx] = v; o.keyframe_insert(path, index=idx, frame=f)
def lid(side, L, f, upper=True):
    o = objs.get(f'Edwin_{"UpperLid" if upper else "LowerLid"}.{side}')
    if o: key(o, 'rotation_euler', f, math.asin(2 * L - 1) if upper else PI + math.asin(1 - 2 * L), 0)
def brow(side, dz, f):
    key(objs[f'Edwin_Brow.{side}'], 'location', f, dz * K, 2)
def look(x, y, f):
    for e in eyeP.values(): key(e, 'rotation_euler', f, Euler((y * 0.35, 0, x * 0.45)));
def head(rx, ry, rz, f): key(headP, 'rotation_euler', f, Euler((rx, ry, rz)))

# 0–1 s: kənara baxır, göz qırpır
head(0.02, 0.05, -0.42, 1); look(-0.8, 0, 1)
for s in 'LR': lid(s, 0.18, 1); lid(s, 0.18, 16); lid(s, 1.0, 19); lid(s, 0.18, 23); brow(s, 0, 1); brow(s, 0, 30)
head(0.02, 0.05, -0.42, 28); look(-0.8, 0, 28)
# 1–1.5 s: kameranı görür — baş dönür, qaşlar qalxır
head(-0.03, 0, 0.02, 40); look(0, 0, 36)
for s in 'LR': brow(s, 5, 38); lid(s, 0.02, 38)
# 1.6–2.2 s: kəkili atır (baş geri və yana, sonra yay kimi qayıdır)
head(-0.03, 0, 0.02, 48); head(-0.2, 0.12, 0.08, 54); head(0.05, -0.04, -0.02, 60); head(-0.02, 0.01, 0.0, 66)
key(lockP, 'rotation_euler', 48, Euler((0, 0, 0)))
for f, a in ((54, -0.55), (60, 0.32), (66, -0.18), (72, 0.09), (78, -0.04), (84, 0)):
    key(lockP, 'rotation_euler', f, Euler((a, a * 0.4, 0)))
# 2.2 s: istehzalı təbəssüm, bir qaş qalxır, gözlər yarıqapalı
for o in neutral_mouth:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=66); o.hide_render = True; o.keyframe_insert('hide_render', frame=67)
for o in smirk_mouth:
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1); o.keyframe_insert('hide_render', frame=66); o.hide_render = False; o.keyframe_insert('hide_render', frame=67)
for s in 'LR': brow(s, 5, 62); lid(s, 0.02, 62); lid(s, 0.36, 72)
brow('R', -2, 74); brow('L', 7, 74)
# 3.2–3.6 s: göz vurur, ulduz parlayır
lid('R', 0.36, 94); lid('R', 1.0, 99); lid('R', 1.0, 104); lid('R', 0.36, 109)
brow('R', -2, 94); brow('R', -6, 99); brow('R', -2, 109)
head(-0.02, 0.01, 0.0, 92); head(0.0, -0.1, 0.03, 100); head(-0.01, -0.06, 0.02, 112)
key(star, 'scale', 1, (1e-4,) * 3); key(star, 'scale', 96, (1e-4,) * 3); key(star, 'scale', 101, (14 * K, 14 * K, 14 * K)); key(star, 'scale', 106, (8 * K, 8 * K, 8 * K)); key(star, 'scale', 113, (1e-4,) * 3)
star.hide_render = True; star.keyframe_insert('hide_render', frame=1); star.keyframe_insert('hide_render', frame=95); star.hide_render = False; star.keyframe_insert('hide_render', frame=96); star.keyframe_insert('hide_render', frame=113); star.hide_render = True; star.keyframe_insert('hide_render', frame=114)
key(star, 'rotation_euler', 96, Euler((0, 0, 0))); key(star, 'rotation_euler', 113, Euler((0, 1.2, 0)))
# 3.8–5 s: özündən razı nəfəs
base = headP.location.copy()
for f, dz in ((112, 0), (130, 0.004), (150, 0)): key(headP, 'location', f, base + Vector((0, 0, dz)))
look(0.05, 0, 110); look(0.0, 0, 150)

# ---------------------------------------------------------------- render
spec_r = importlib.util.module_from_spec(sp2)
sys_argv = sys.argv; sys.argv = ['x', 'none']; sp2.loader.exec_module(spec_r); sys.argv = sys_argv
spec_r.setup((RW, RH))
sc.render.film_transparent = False
sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.25
sc.cycles.samples = SAMPLES; sc.cycles.use_adaptive_sampling = True
sc.render.fps = 30; sc.frame_start, sc.frame_end = 1, 150
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
cam = spec_r.camera(sc, loc=(0, -1.55, 1.5), target=(0, 0, 1.46), lens=50)
key(cam, 'location', 1, Vector((0, -1.55, 1.5))); key(cam, 'location', 150, Vector((0, -1.3, 1.52)))
# arxa fon: yumşaq krem divar və döşəmə
bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6); me = bpy.data.meshes.new('Bg'); bm.to_mesh(me); bm.free()
bg = bpy.data.objects.new('Backdrop', me); sc.collection.objects.link(bg); bg.rotation_euler = (PI / 2, 0, 0); bg.location = (0, 1.6, 2)
bgm = bpy.data.materials.new('Bg'); bgm.use_nodes = True; bgm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.42, 0.58, 0.5, 1)
me.materials.append(bgm)
FRAMES = [int(x) for x in args[args.index('--list') + 1].split(',')] if '--list' in args else range(F0, F1 + 1)
for f in FRAMES:
    sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'{f:04d}.jpg')
    bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
