"""Edwin modelini glTF 2.0 (GLB) formatına çıxarır: python tools/export_glb.py
Riq və morph target-lər 5-ci mərhələdə əlavə olunacaq; indi meş, materiallar və iyerarxiya çıxır."""
import bpy, os, importlib.util
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CH = os.path.join(ROOT, 'characters', 'edwin')
spec = importlib.util.spec_from_file_location('build_edwin', os.path.join(CH, 'build_edwin.py'))
be = importlib.util.module_from_spec(spec); spec.loader.exec_module(be)
be.reset(); be.build('neutral')
# əyriləri meşə çevir ki, GLB-də görünsünlər
for ob in list(bpy.context.scene.objects):
    if ob.type == 'CURVE':
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.convert(target='MESH')
# real vaxt üçün: subdivision 1 səviyyə, Draco sıxılması
for ob in bpy.context.scene.objects:
    for md in ob.modifiers:
        if md.type == 'SUBSURF': md.levels = 1
    if ob.type == 'META': pass
out = os.path.join(CH, 'edwin_v002.glb')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True, export_yup=True,
                          export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6)
print('exported', out, os.path.getsize(out) // 1024, 'KB')
