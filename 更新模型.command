#!/bin/zsh
# Blender 里改完模型并保存后，双击这个文件：把 office.blend 导出给网页，然后刷新网页即可
cd "$(dirname "$0")"
for B in ~/Applications/Blender.app /Applications/Blender.app; do
  [[ -x "$B/Contents/MacOS/Blender" ]] && BLENDER="$B/Contents/MacOS/Blender" && break
done
if [[ -z "$BLENDER" ]]; then
  echo "没找到 Blender，请把 Blender.app 放进「应用程序」文件夹。"
  exit 1
fi
"$BLENDER" -b blender/office.blend -P blender/export.py 2>&1 | grep -E "exported|Error"
echo "完成，刷新网页即可。推送到 GitHub 后约 1–2 分钟线上同步更新。"
