# 把当前 Blender 场景导出给网页用：office.glb + office_glb.js + 展示网页/office.glb + 展示网页/office-glb.txt
import bpy, base64, os, shutil

WEB = os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath)))
glb = os.path.join(WEB, 'office.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_apply=True, export_lights=False, export_cameras=False)
with open(glb, 'rb') as f:
    data = base64.b64encode(f.read()).decode()
with open(os.path.join(WEB, 'office_glb.js'), 'w') as f:
    f.write('window.OFFICE_GLB="' + data + '";\n')
live = os.path.join(WEB, '展示网页')
if os.path.isdir(live):
    shutil.copy2(glb, os.path.join(live, 'office.glb'))
    with open(os.path.join(live, 'office-glb.txt'), 'w') as f:
        f.write(data)
print('exported', glb, os.path.getsize(glb), 'bytes')
