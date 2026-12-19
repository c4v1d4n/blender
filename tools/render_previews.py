"""Edwin üçün təsdiq göstərmələri (Cycles CPU + Freestyle konturları).

İstifadə: python tools/render_previews.py [turn|hair|clay|expr|all] [--samples 32]
Nəticə: characters/edwin/previews/*.png və birləşdirilmiş vərəqlər (sheet_*.png).
"""
import bpy, math, os, sys, importlib.util
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, 'characters', 'edwin')
OUT = os.path.join(CH, 'previews'); os.makedirs(OUT, exist_ok=True)
spec = importlib.util.spec_from_file_location('build_edwin', os.path.join(CH, 'build_edwin.py'))
be = importlib.util.module_from_spec(spec); spec.loader.exec_module(be)
args = sys.argv[1:]
MODE = args[0] if args and not args[0].startswith('--') else 'all'
SAMPLES = int(args[args.index('--samples') + 1]) if '--samples' in args else 32

def setup(res=(720, 1280)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.film_transparent = True
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.92, 0.88, 0.80, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.35
    def area(name, loc, energy, size, color=(1, 0.97, 0.92)):
        l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = color
        o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
        o.rotation_euler = (Vector((0, 0, 0.95)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    area('Key', (-2.2, -3.2, 3.0), 240, 2.5)
    area('Fill', (2.6, -2.4, 1.4), 80, 3.0, (0.92, 0.95, 1.0))
    area('Rim', (0.8, 3.0, 2.8), 260, 2.0, (1.0, 0.92, 0.85))
    # Freestyle: karandaş konturu
    sc.render.use_freestyle = True; sc.render.line_thickness_mode = 'ABSOLUTE'; sc.render.line_thickness = 1.7
    fs = bpy.context.view_layer.freestyle_settings; fs.crease_angle = math.radians(128)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('Lines')
    ls.select_by_visibility = True; ls.select_by_edge_types = True
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new('Pencil')
    ls.linestyle.color = (0.11, 0.08, 0.06); ls.linestyle.thickness = 1.7
    return sc

def camera(sc, ortho=None, loc=(0, -6, 0.95), target=(0, 0, 0.95), lens=60):
    cd = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(cam)
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    else: cd.lens = lens
    cam.location = loc; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam; return cam

def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); print('render', os.path.basename(path), flush=True)

def fresh(expr='neutral', res=(720, 1280)):
    be.reset(); be.MATS.clear(); be.COL.clear()
    root = be.build(expr); sc = setup(res); return sc, root

VIEWS = [('front', 0), ('threequarter', 38), ('side', 90), ('back', 180)]

def turn():
    sc, root = fresh()
    camera(sc, ortho=2.15, loc=(0, -8, 0.98), target=(0, 0, 0.98))
    for name, deg in VIEWS:
        root.rotation_euler = (0, 0, math.radians(deg)); render(os.path.join(OUT, f'turn_{name}.png'))

def hair():
    sc, root = fresh(res=(900, 900))
    for name, deg in (('hair_34', 35), ('hair_side', 90), ('hair_back', 205)):
        root.rotation_euler = (0, 0, math.radians(deg))
        for c in [o for o in sc.objects if o.type == 'CAMERA']: bpy.data.objects.remove(c)
        camera(sc, loc=(0, -2.2, 1.62), target=(0, 0, 1.6), lens=85)
        render(os.path.join(OUT, f'{name}.png'))

def clay():
    sc, root = fresh()
    m = bpy.data.materials.new('Clay'); m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.62, 0.6, 0.58, 1)
    bpy.context.view_layer.material_override = m
    for o in sc.objects:
        for md in o.modifiers:
            if md.type == 'SUBSURF': md.render_levels = 0
    bpy.context.view_layer.freestyle_settings.crease_angle = math.radians(179.5)
    sc.render.line_thickness = 0.8
    camera(sc, ortho=2.15, loc=(0, -8, 0.98), target=(0, 0, 0.98))
    for name, deg in (('clay_front', 0), ('clay_threequarter', 38)):
        root.rotation_euler = (0, 0, math.radians(deg)); render(os.path.join(OUT, f'{name}.png'))

EXPR = ['neutral', 'happy', 'angry', 'suspicious', 'shocked', 'sad', 'smirk', 'laugh', 'embarrassed', 'evil']
def expr():
    for e in EXPR:
        sc, root = fresh(e, res=(520, 520))
        root.rotation_euler = (0, 0, math.radians(14))
        camera(sc, loc=(0, -1.45, 1.6), target=(0, 0, 1.6), lens=85)
        render(os.path.join(OUT, f'expr_{e}.png'))

def sheets():
    from PIL import Image, ImageDraw
    paper = (245, 237, 219)
    def place(files, cols, cell, name, scale=1.0):
        ims = [Image.open(os.path.join(OUT, f)).convert('RGBA') for f in files if os.path.exists(os.path.join(OUT, f))]
        if not ims: return
        w, h = cell; rows = (len(ims) + cols - 1) // cols
        S = Image.new('RGB', (w * cols, h * rows), paper)
        for i, im in enumerate(ims):
            im = im.resize((int(im.width * scale), int(im.height * scale)))
            S.paste(im, ((i % cols) * w + (w - im.width) // 2, (i // cols) * h + (h - im.height) // 2), im)
        S.save(os.path.join(OUT, name), optimize=False); print('sheet', name)
    place([f'turn_{n}.png' for n, _ in VIEWS], 4, (720, 1280), 'sheet_turnaround.png')
    place(['hair_34.png', 'hair_side.png', 'hair_back.png'], 3, (900, 900), 'sheet_hair.png')
    place(['clay_front.png', 'clay_threequarter.png'], 2, (720, 1280), 'sheet_clay.png')
    place([f'expr_{e}.png' for e in EXPR], 5, (520, 520), 'sheet_expressions.png')

if __name__ == '__main__':
    for step in (['turn', 'hair', 'clay', 'expr'] if MODE == 'all' else [MODE]):
        globals()[step]()
    sheets()
