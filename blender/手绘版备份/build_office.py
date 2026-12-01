# 按手绘平面图生成办公室白模（在 Blender 里运行；会清空当前场景）
# 坐标：直接用平面图截图的像素坐标，S = 每像素多少米（按单扇门≈0.9m 估算）
# 命名约定（网页靠名字识别，改模型时保持前缀）：
#   Floor            地面（人能走的范围）
#   Wall_*           实墙（可点击放视频/看板）    Glass_*  玻璃墙
#   Desk_* Table_* Sofa_* Plant_* Counter_*   障碍物（人会绕开）
#   Chair_* Rug_*    装饰，不挡路
#   Seat_work_* / Seat_meet_* / Seat_rest_*   空物体：人的位置，+Y 轴 = 面朝方向；名字带 stand 表示站着
#   Spot_entrance    入口（离开的人从这里走）
#   Screen_*         空物体：预置的墙上看板，+Y 轴 = 屏幕朝向
#   Label_<文字>      空物体：地面区域名
import bpy, bmesh, math
from mathutils import Vector, Matrix

S, OX, OY, H = 0.016, 650, 730, 3.0
WALL_T, GLASS_T = 0.15, 0.06


def P(px, py, z=0.0):
    return Vector(((px - OX) * S, -(py - OY) * S, z))


def facing_rot(fx, fy):           # 平面图里的朝向 (fx,fy) → 绕 Z 旋转角（让 +Y 指向它）
    return math.atan2(-fx, -fy)


# ---------- 清场 ----------
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights):
    for d in list(coll):
        if d.users == 0:
            coll.remove(d)
for c in list(bpy.context.scene.collection.children):
    bpy.data.collections.remove(c)


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


C_BUILD, C_FURN, C_MARK = collection('建筑'), collection('家具'), collection('点位')


# ---------- 材质 ----------
def mat(name, rgb, alpha=1.0, rough=0.8, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Alpha'].default_value = alpha
    if alpha < 1:
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            m.blend_method = 'BLEND'
    m.diffuse_color = (*rgb, alpha)
    return m


MT = {
    'floor': mat('Floor', (0.80, 0.76, 0.70)),
    'wall': mat('Wall', (0.95, 0.94, 0.92), rough=0.9),
    'glass': mat('Glass', (0.75, 0.88, 0.95), alpha=0.22, rough=0.05),
    'frame': mat('Frame', (0.25, 0.27, 0.30), rough=0.4, metal=0.6),
    'desk': mat('DeskTop', (0.96, 0.96, 0.95), rough=0.5),
    'leg': mat('DeskLeg', (0.35, 0.37, 0.40), rough=0.4, metal=0.5),
    'monitor': mat('Monitor', (0.08, 0.08, 0.09), rough=0.3),
    'screen': mat('Screen', (0.62, 0.80, 0.97), rough=0.2),
    'wood': mat('Wood', (0.55, 0.38, 0.26), rough=0.6),
    'chair': mat('Chair', (0.22, 0.24, 0.27), rough=0.7),
    'sofa': mat('Sofa', (0.36, 0.45, 0.58), rough=0.9),
    'leaf': mat('Leaf', (0.30, 0.60, 0.32)),
    'pot': mat('Pot', (0.62, 0.50, 0.42)),
    'rug_meet': mat('RugMeet', (0.72, 0.78, 0.83), rough=1.0),
    'rug_rest': mat('RugRest', (0.87, 0.81, 0.69), rough=1.0),
}


# ---------- 造型工具 ----------
def build(name, parts, mats, loc, rot=0.0, coll=C_FURN):
    """parts: [(中心(x,y,z), 尺寸(sx,sy,sz), 材质序号)] 或 ('ico', 中心, 半径, 材质序号)，都在物体局部坐标"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for part in parts:
        before = set(bm.faces)
        if part[0] == 'ico':
            _, c, r, mi = part
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
        else:
            c, s, mi = part
            vs = bmesh.ops.create_cube(bm, size=1.0)['verts']
            bmesh.ops.scale(bm, vec=s, verts=vs)
            bmesh.ops.translate(bm, vec=c, verts=vs)
        for f in set(bm.faces) - before:
            f.material_index = mi
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = loc
    o.rotation_euler = (0, 0, rot)
    coll.objects.link(o)
    return o


def segment(name, a, b, kind):
    pa, pb = P(*a), P(*b)
    d = pb - pa
    L = d.length
    rot = math.atan2(d.y, d.x)
    if kind == 'wall':
        parts, mats = [((0, 0, H / 2), (L + WALL_T, WALL_T, H), 0)], [MT['wall']]
    else:
        parts = [((0, 0, H / 2), (L, 0.03, H - 0.1), 0),
                 ((0, 0, 0.03), (L, GLASS_T, 0.06), 1), ((0, 0, H - 0.03), (L, GLASS_T, 0.06), 1),
                 ((-L / 2, 0, H / 2), (0.05, GLASS_T + 0.02, H), 1), ((L / 2, 0, H / 2), (0.05, GLASS_T + 0.02, H), 1)]
        mats = [MT['glass'], MT['frame']]
    return build(name, parts, mats, (pa + pb) / 2, rot, C_BUILD)


def empty(name, px, py, f=(0, -1), z=0.0, size=0.35):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'SINGLE_ARROW' if name.startswith('Label_') else 'ARROWS'
    o.empty_display_size = size
    o.location = P(px, py, z)
    o.rotation_euler = (0, 0, facing_rot(*f))
    C_MARK.objects.link(o)
    return o


def chair(name, px, py, f):
    parts = [((0, 0, 0.45), (0.46, 0.46, 0.07), 0), ((0, -0.21, 0.76), (0.44, 0.06, 0.52), 0),
             ((0, 0, 0.23), (0.06, 0.06, 0.42), 0), ((0, 0, 0.03), (0.56, 0.06, 0.04), 0), ((0, 0, 0.03), (0.06, 0.56, 0.04), 0)]
    build(name, parts, [MT['chair']], P(px, py), facing_rot(*f))


def rect_center(r):
    x1, y1, x2, y2 = r
    return (x1 + x2) / 2, (y1 + y2) / 2, (x2 - x1) * S, (y2 - y1) * S


def desk(name, r, seats):
    """r: 平面图矩形 (x1,y1,x2,y2)；seats: [(px,py,fx,fy)] 人的位置和朝向（朝向桌子）"""
    cx, cy, lx, ly = rect_center(r)
    c = P(cx, cy)
    parts = [((0, 0, 0.73), (lx, ly, 0.04), 0)]
    nlegs = max(2, round(lx / 2.4) + 1)
    for i in range(nlegs):
        x = -lx / 2 + 0.03 + i * (lx - 0.06) / (nlegs - 1)
        parts.append(((x, 0, 0.355), (0.04, ly - 0.08, 0.71), 1))
    for (px, py, fx, fy) in seats:
        f = Vector((fx, -fy, 0)).normalized()
        m = P(px, py) + f * 0.9 - c
        horiz = abs(fy) >= abs(fx)
        parts += [((m.x, m.y, 0.98), (0.56, 0.03, 0.34) if horiz else (0.03, 0.56, 0.34), 2),
                  ((m.x, m.y, 0.82), (0.06, 0.06, 0.18), 2)]
        s = m - f * 0.02
        parts.append(((s.x, s.y, 0.98), (0.52, 0.01, 0.30) if horiz else (0.01, 0.52, 0.30), 3))
    build(name, parts, [MT['desk'], MT['leg'], MT['monitor'], MT['screen']], c)


def table(name, r, height=0.74, top='wood'):
    cx, cy, lx, ly = rect_center(r)
    parts = [((0, 0, height), (lx, ly, 0.05), 0), ((0, 0, height / 2), (0.3, max(0.3, ly - 0.6), height), 1)]
    build(name, parts, [MT[top], MT['leg']], P(cx, cy))


def rug(name, r, m):
    cx, cy, lx, ly = rect_center(r)
    build(name, [((0, 0, 0.004), (lx, ly, 0.008), 0)], [MT[m]], P(cx, cy), coll=C_BUILD)


# ---------- 地面 ----------
ARC_C, ARC_R = (820, 980), 330
arc = [(ARC_C[0] + ARC_R * math.cos(math.radians(a)), ARC_C[1] + ARC_R * math.sin(math.radians(a)))
       for a in range(0, 91, 9)]
outline = [(552, 148), (1150, 148)] + arc + [(135, 1310), (135, 700), (552, 700)]
me = bpy.data.meshes.new('Floor')
bm = bmesh.new()
f = bm.faces.new([bm.verts.new(P(*p)) for p in outline])
bm.normal_update()
if f.normal.z < 0:
    bmesh.ops.reverse_faces(bm, faces=[f])
bm.to_mesh(me)
bm.free()
me.materials.append(MT['floor'])
floor = bpy.data.objects.new('Floor', me)
C_BUILD.objects.link(floor)

# ---------- 实墙（白线） ----------
for i, (a, b) in enumerate([
    ((552, 148), (1150, 148)),   # 北墙
    ((552, 148), (552, 530)),    # 西墙（上段），530~585 是门
    ((552, 585), (552, 700)),
    ((552, 700), (430, 700)),    # 270~430 是主入口
    ((270, 700), (135, 700)),
    ((135, 700), (135, 1310)),   # 西墙
    ((135, 1310), (430, 1310)),  # 南墙（实墙段）
], 1):
    segment(f'Wall_{i}', a, b, 'wall')

# ---------- 玻璃（绿线）：外立面 + 两个玻璃房 ----------
glass = [((1150, 148), (1150, 980))]
glass += list(zip(arc[:-1], arc[1:]))
glass += [((820, 1310), (430, 1310)),
          ((852, 148), (852, 175)), ((852, 290), (852, 578)), ((852, 578), (1150, 578)),          # 大会议室
          ((135, 905), (313, 905)), ((313, 905), (313, 975)), ((313, 1085), (313, 1160)), ((313, 1160), (135, 1160))]  # 小会议室
for i, (a, b) in enumerate(glass, 1):
    segment(f'Glass_{i}', a, b, 'glass')

rug('Rug_meetA', (860, 156, 1142, 570), 'rug_meet')
rug('Rug_meetB', (143, 913, 305, 1152), 'rug_meet')
rug('Rug_lounge', (590, 1095, 1060, 1290), 'rug_rest')

# ---------- 工位（红框） ----------
n = 0
for i, r in enumerate([(615, 222, 797, 283), (615, 333, 797, 392), (615, 440, 797, 500)], 1):   # 上方三张桌
    cx = (r[0] + r[2]) / 2
    seats = [(cx - 44, r[3] + 28, 0, -1), (cx + 44, r[3] + 28, 0, -1)]
    desk(f'Desk_{i}', r, seats)
    for s in seats:
        n += 1
        chair(f'Chair_work_{n}', s[0], s[1], s[2:])
        empty(f'Seat_work_{n:02d}', s[0], s[1], s[2:])
for i, (r, side) in enumerate([((418, 760, 1045, 865), -1), ((445, 890, 1045, 990), 1)], 4):   # 两条长桌
    cx = (r[0] + r[2]) / 2
    y = r[1] - 28 if side < 0 else r[3] + 28
    seats = [(cx + k * 94, y, 0, -side) for k in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5)]
    desk(f'Desk_{i}', r, seats)
    for s in seats:
        n += 1
        chair(f'Chair_work_{n}', s[0], s[1], s[2:])
        empty(f'Seat_work_{n:02d}', s[0], s[1], s[2:])

# ---------- 会议室 ----------
def meeting(tag, r, seats):
    table(f'Table_{tag}', r)
    cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
    for k, (px, py) in enumerate(seats, 1):
        f = (cx - px, cy - py)
        chair(f'Chair_{tag}_{k}', px, py, f)
        empty(f'Seat_meet{tag}_{k}', px, py, f)

meeting('A', (957, 263, 1045, 463), [(929, 301), (929, 363), (929, 425), (1073, 301), (1073, 363), (1073, 425), (1001, 235), (1001, 491)])
meeting('B', (193, 976, 255, 1088), [(165, 1001), (165, 1063), (283, 1001), (283, 1063)])

# ---------- 休息区：高桌 + 沙发 ----------
table('Table_bar', (603, 1150, 760, 1240), height=1.05, top='desk')
for k, (px, py, f) in enumerate([(640, 1122, (0, 1)), (720, 1122, (0, 1)), (640, 1268, (0, -1)), (720, 1268, (0, -1))], 1):
    empty(f'Seat_rest_stand_{k}', px, py, f)

sc, u, nrm = Vector((946, 1135)), Vector((0.78, -0.625)), Vector((-0.62, -0.78))   # 沙发中心、长边方向、朝向（都按平面图像素方向）
rot = facing_rot(*nrm)
build('Sofa_1', [((0, 0, 0.21), (2.0, 0.85, 0.42), 0), ((0, -0.36, 0.45), (2.0, 0.2, 0.9), 0),
                 ((-0.95, 0, 0.3), (0.18, 0.85, 0.6), 0), ((0.95, 0, 0.3), (0.18, 0.85, 0.6), 0)],
      [MT['sofa']], P(*sc), rot)
ct = sc + nrm * (1.05 / S)
build('Table_coffee', [((0, 0, 0.38), (1.1, 0.6, 0.04), 0), ((0, 0, 0.18), (0.9, 0.4, 0.36), 1)],
      [MT['wood'], MT['leg']], P(*ct), rot)
for k, d in enumerate((-0.55, 0.55), 1):
    p = sc + u * (d / S) + nrm * (0.1 / S)
    empty(f'Seat_rest_sofa_{k}', p.x, p.y, tuple(nrm))

# ---------- 绿植 ----------
for k, (px, py) in enumerate([(1115, 640), (175, 745), (520, 1270), (590, 185)], 1):
    build(f'Plant_{k}', [((0, 0, 0.2), (0.4, 0.4, 0.4), 0), ('ico', (0, 0, 0.85), 0.42, 1)],
          [MT['pot'], MT['leaf']], P(px, py))

# ---------- 点位 ----------
empty('Spot_entrance', 350, 720, (0, -1))
empty('Screen_1', 706, 148 + WALL_T / 2 / S + 1, (0, 1), z=1.75, size=0.6)
empty('Screen_2', 135 + WALL_T / 2 / S + 1, 800, (1, 0), z=1.75, size=0.6)
for text, px, py in [('大会议室', 1001, 545), ('小会议室', 224, 1135), ('工位区', 706, 560),
                     ('开放办公区', 560, 1060), ('休息区', 820, 1285), ('入口', 350, 760)]:
    empty(f'Label_{text}', px, py, size=0.5)

# ---------- 预览用灯光（不导出） ----------
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
C_MARK.objects.link(sun)
world = bpy.context.scene.world or bpy.data.worlds.new('World')
bpy.context.scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[1].default_value = 1.0

print('done:', len(bpy.data.objects), 'objects')
