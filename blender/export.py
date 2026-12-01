# 把当前 Blender 场景导出给网页用：office.glb + office_glb.js（网页双击即可打开，不需要本地服务器）
import bpy, base64, os

WEB = os.path.dirname(os.path.dirname(os.path.abspath(bpy.data.filepath)))
glb = os.path.join(WEB, 'office.glb')
bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', export_apply=True, export_lights=False, export_cameras=False)
with open(glb, 'rb') as f:
    data = base64.b64encode(f.read()).decode()
with open(os.path.join(WEB, 'office_glb.js'), 'w') as f:
    f.write('window.OFFICE_GLB="' + data + '";\n')
print('exported', glb, os.path.getsize(glb), 'bytes')
