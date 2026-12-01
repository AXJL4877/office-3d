#!/bin/zsh
# Blender 里改完模型并保存后，双击这个文件：把 office.blend 导出给网页，然后刷新网页即可
cd "$(dirname "$0")"
~/Applications/Blender.app/Contents/MacOS/Blender -b blender/office.blend -P blender/export.py 2>&1 | grep -E "exported|Error"
echo "完成，刷新网页即可。"
