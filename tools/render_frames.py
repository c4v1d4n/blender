"""Seçilmiş kadrları sürətli yoxlama üçün JPEG kimi render edir.
blender -b episode01.blend -P tools/render_frames.py -- <çıxış_qovluğu> <faiz> <kadr1,kadr2,...>"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
out, pct, frames = a[0], int(a[1]), [int(x) for x in a[2].split(',')]
sc = bpy.context.scene
sc.render.resolution_percentage = pct
if hasattr(sc.render.image_settings, 'media_type'): sc.render.image_settings.media_type = 'IMAGE'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 85
os.makedirs(out, exist_ok=True)
for f in frames:
    sc.frame_set(f); sc.render.filepath = os.path.join(out, f'f{f:04d}.jpg'); bpy.ops.render.render(write_still=True); print('frame', f, flush=True)
