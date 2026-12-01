# 按施工图《意符文化-施工图-202600926.dwg》+ 平面布置截图 生成办公室白模（在 Blender 里运行；会清空当前场景）
# 坐标：直接用 DWG 的毫米坐标，P() 换算成米并平移到原点附近
#   - 外立面、柱子、核心筒墙、会议室/财务室隔墙与门、44 个工位、会议桌椅：取自 DWG，精确到毫米
#   - 左上 TV 角、两张独立办公桌、右上会议桌、右侧隔墙、入口双开门、入口柜、圆角体块：DWG 里没有，
#     按平面布置截图换算（用柱网对位，约 23.1mm/像素，误差约 ±0.1m）
# 早上按手绘稿做的版本在 手绘版备份/ 里
# 11/30 修改（上一版在 ../备份-1130/）：外部走廊+电梯厅按平面图重做；洽谈区桌改长方形并整体靠窗；收件区立方体改货架；
#   去掉吊顶灯具模型；入口门改无框玻璃门；左侧大组每排加一个工位；财务室改为 6 人小会议室
# 12/01：工位（桌+椅+座位点）、会议桌（桌面+桌腿）在模型里成组，网页可整体选中/移动/旋转
# 11/30 第三轮：北组剩下那排南移 0.6m；小会议室去电视；两间会议室之间改回实墙；公共区域不封顶
# 11/30 第二轮：会议室/小会议室隔墙全玻璃 + 玻璃小门；去掉北组靠 TV 区那排的内侧工位；非本公司区域封顶；TV 角电视靠窗
# 命名约定（网页靠名字识别，改模型时保持前缀）：
#   Floor            地面（人能走的范围）
#   Wall_*           实墙/柱（可点击放视频/看板）    Glass_*  玻璃墙
#   Desk_* Table_* Sofa_* Plant_* Counter_*   障碍物（人会绕开）
#   Chair_* Rug_*    装饰，不挡路
#   Seat_work_* / Seat_meet_* / Seat_rest_*   空物体：人的位置，+Y 轴 = 面朝方向；名字带 stand 表示站着
#   Spot_entrance    入口（离开的人从这里走）
#   Screen_*         空物体：预置的墙上看板，+Y 轴 = 屏幕朝向
#   Label_<文字>      空物体：地面区域名
import bpy, bmesh, math
from mathutils import Vector, Matrix

OX, OY = 260000, -1060000          # DWG 原点平移（毫米）
H, DOOR_H = 3.0, 2.2               # 层高、门洞高（米）
WALL_T, GLASS_T = 0.10, 0.06


def P(x, y, z=0.0):                 # DWG 毫米 → Blender 米
    return Vector(((x - OX) / 1000, (y - OY) / 1000, z))


def facing_rot(fx, fy):             # 朝向 (fx,fy)（DWG 方向，y 向上）→ 绕 Z 旋转角（让 +Y 指向它）
    return math.atan2(-fx, fy)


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
C_LIGHT = collection('灯光')


# ---------- 材质 ----------
def mat(name, rgb, rough=0.9, metal=0.0, glass=False, emit=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*[c ** 2.2 for c in rgb], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if glass:                                   # 真实玻璃：透射 + 折射率（glTF 导出为 KHR_materials_transmission/ior）
        b.inputs['Transmission Weight'].default_value = 1.0
        b.inputs['IOR'].default_value = 1.45
        b.inputs['Alpha'].default_value = 0.28     # 关了光追后 Eevee 的透射看不穿，用透明度保证视口里能看到玻璃后面
        try:
            m.surface_render_method = 'BLENDED'
            m.use_transparency_overlap = False
        except Exception:
            pass
    if emit:                                    # 灯具发光面（glTF 导出为 emissive + emissive_strength）
        b.inputs['Emission Color'].default_value = (*[c ** 2.2 for c in rgb], 1)
        b.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = (*rgb, 0.3 if glass else 1)
    return m


MT = {   # 白模：哑光漫反射；明度刻意离开 1.0，避免网页端灯光一叠就过曝
    'floor': mat('Floor', (0.78, 0.78, 0.77), rough=0.95),
    'slab': mat('Slab', (0.70, 0.70, 0.70), rough=0.95),
    'wall': mat('Wall', (0.86, 0.86, 0.85)),
    'column': mat('Column', (0.60, 0.60, 0.59), rough=1.0),
    'glass': mat('Glass', (0.86, 0.94, 0.98), rough=0.06, glass=True),
    'frame': mat('Frame', (0.76, 0.77, 0.78), rough=0.5, metal=0.15),
    'desk': mat('DeskTop', (0.90, 0.90, 0.89), rough=0.85),
    'leg': mat('DeskLeg', (0.72, 0.73, 0.74), rough=0.6, metal=0.1),
    'monitor': mat('Monitor', (0.68, 0.69, 0.70), rough=0.7),
    'screen': mat('Screen', (0.76, 0.78, 0.80), rough=0.45),
    'wood': mat('Wood', (0.84, 0.83, 0.81)),
    'cabinet': mat('Cabinet', (0.80, 0.80, 0.79)),
    'chair': mat('Chair', (0.74, 0.74, 0.75)),
    'board': mat('WhiteBoard', (0.92, 0.92, 0.92), rough=0.55),
    'divider': mat('Divider', (0.80, 0.81, 0.81)),
    'rug_meet': mat('RugMeet', (0.72, 0.72, 0.71), rough=1.0),
    'lamp': mat('LampGlow', (1.0, 0.93, 0.82), rough=0.5, emit=4.0),
    'core': mat('Core', (0.80, 0.80, 0.80)),
    'ceiling': mat('Ceiling', (0.82, 0.82, 0.81)),                       # 非本公司区域的封顶
    'tower_glass': mat('TowerGlass', (0.66, 0.71, 0.75), rough=0.4),
    'tower_band': mat('TowerBand', (0.86, 0.86, 0.85)),
    'pod': mat('PodFrame', (0.42, 0.43, 0.45), rough=0.5, metal=0.2),   # 电话亭/门的深灰铝框（照片）
    'sofa': mat('Sofa', (0.72, 0.71, 0.70), rough=1.0),
    'box': mat('Carton', (0.80, 0.74, 0.64), rough=1.0),                 # 快递纸箱（白模里唯一一点暖色）
    'lift': mat('LiftDoor', (0.55, 0.56, 0.57), rough=0.35, metal=0.4),  # 电梯门（不锈钢）
}


# ---------- 造型工具 ----------
def build(name, parts, mats, loc, rot=0.0, coll=C_FURN):
    """parts: [(中心(x,y,z), 尺寸(sx,sy,sz), 材质序号)] 或 ('ico', 中心, 半径, 材质序号)，都是物体局部坐标（米）"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for part in parts:
        before = set(bm.faces)
        if part[0] == 'ico':
            _, c, r, mi = part
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
        elif part[0] == 'cyl':                  # ('cyl', 中心, 半径, 高, 材质序号)
            _, c, r, h, mi = part
            bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=r, radius2=r, depth=h, matrix=Matrix.Translation(c))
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


def prism(name, pts, z0, z1, m, coll=C_FURN):
    """任意多边形（DWG 毫米坐标）拉伸成柱体，物体原点在多边形中心"""
    vs = [P(*p) for p in pts]
    c = sum(vs, Vector()) / len(vs)
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((v.x - c.x, v.y - c.y, z0)) for v in vs])
    bm.normal_update()
    if f.normal.z > 0:
        bmesh.ops.reverse_faces(bm, faces=[f])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    o.location = (c.x, c.y, 0)
    coll.objects.link(o)
    return o


def segment(name, a, b, kind='wall', t=None, z0=0.0, z1=H):
    """一段墙：a、b 为 DWG 毫米坐标的中心线端点"""
    pa, pb = P(*a), P(*b)
    d = pb - pa
    L = d.length
    rot = math.atan2(d.y, d.x)
    h, zc = z1 - z0, (z0 + z1) / 2
    if kind == 'wall':
        t = t or WALL_T
        parts, mats = [((0, 0, zc), (L, t, h), 0)], [MT['wall']]
    else:
        t = t or GLASS_T
        parts = [((0, 0, zc), (L, 0.02, h - 0.1), 0),
                 ((0, 0, z0 + 0.03), (L, t, 0.06), 1), ((0, 0, z1 - 0.03), (L, t, 0.06), 1),
                 ((-L / 2, 0, zc), (0.05, t + 0.02, h), 1), ((L / 2, 0, zc), (0.05, t + 0.02, h), 1)]
        mats = [MT['glass'], MT['frame']]
    return build(name, parts, mats, (pa + pb) / 2, rot, C_BUILD)


def wall_run(tag, pts, kind='wall', t=None, gaps=()):
    """沿折线连续建墙；gaps: [(起, 止)] 门洞，沿该段方向的 DWG 坐标区间（只支持水平/竖直段），门洞上方补过梁"""
    k = 0
    for a, b in zip(pts, pts[1:]):
        horiz = abs(a[1] - b[1]) < 1
        ax, bx = (a[0], b[0]) if horiz else (a[1], b[1])
        lo, hi = min(ax, bx), max(ax, bx)
        cuts = sorted(g for g in gaps if lo < g[0] < hi)
        spans, cur = [], lo
        for g0, g1 in cuts:
            spans.append((cur, g0))
            cur = g1
        spans.append((cur, hi))
        mk = (lambda u: (u, a[1])) if horiz else (lambda u: (a[0], u))
        for s0, s1 in spans:
            if s1 - s0 > 1:
                k += 1
                segment(f'{tag}_{k}', mk(s0), mk(s1), kind, t)
        for g0, g1 in cuts:                       # 门头过梁
            k += 1
            segment(f'{tag}_{k}', mk(g0), mk(g1), 'wall', t or WALL_T, DOOR_H, H)


def empty(name, x, y, f=(0, 1), z=0.0, size=0.35):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = 'SINGLE_ARROW' if name.startswith('Label_') else 'ARROWS'
    o.empty_display_size = size
    o.location = P(x, y, z)
    o.rotation_euler = (0, 0, facing_rot(*f))
    C_MARK.objects.link(o)
    return o


def chair(name, x, y, f):
    parts = [((0, 0, 0.45), (0.46, 0.46, 0.07), 0), ((0, -0.21, 0.76), (0.44, 0.06, 0.52), 0),
             ((0, 0, 0.23), (0.06, 0.06, 0.42), 0), ((0, 0, 0.03), (0.56, 0.06, 0.04), 0), ((0, 0, 0.03), (0.06, 0.56, 0.04), 0)]
    build(name, parts, [MT['chair']], P(x, y), facing_rot(*f))


def workstation(name, r, f, divider=True):
    """r: 桌面矩形 (x1,y1,x2,y2) 毫米；f: 坐着的人面朝方向（指向桌子）。显示器在桌子远端，屏幕朝人"""
    x1, y1, x2, y2 = r
    c = P((x1 + x2) / 2, (y1 + y2) / 2)
    w, d = ((x2 - x1) / 1000, (y2 - y1) / 1000) if f[0] == 0 else ((y2 - y1) / 1000, (x2 - x1) / 1000)
    parts = [((0, 0, 0.73), (w, d, 0.03), 0),
             ((-w / 2 + 0.03, 0, 0.36), (0.04, d - 0.06, 0.72), 1), ((w / 2 - 0.03, 0, 0.36), (0.04, d - 0.06, 0.72), 1),
             ((0, d / 2 - 0.16, 0.98), (0.56, 0.03, 0.33), 2), ((0, d / 2 - 0.14, 0.83), (0.06, 0.06, 0.18), 2),
             ((0, d / 2 - 0.18, 0.98), (0.52, 0.01, 0.29), 3)]
    if divider:
        parts.append(((0, d / 2 - 0.01, 0.92), (w - 0.02, 0.02, 0.36), 4))
    build(name, parts, [MT['desk'], MT['leg'], MT['monitor'], MT['screen'], MT['divider']], c, facing_rot(*f))


def tv(name, x, y, f, w=1.7, h=1.0, z=1.35, foot=0.5):
    """落地移动电视架（屏幕朝 f）：两根立柱 + 前后脚架，不贴墙；foot 为脚架前后长度"""
    px = w * 0.3
    parts = [((0, 0, z), (w, 0.06, h), 0), ((0, 0.031, z), (w - 0.06, 0.002, h - 0.06), 1)]
    for sx in (-px, px):
        parts += [((sx, -0.07, (z + h / 2 - 0.1) / 2), (0.06, 0.05, z + h / 2 - 0.1), 2),
                  ((sx, -0.07, 0.025), (0.07, foot, 0.05), 2)]
    parts.append(((0, -0.07, 0.35), (2 * px, 0.04, 0.05), 2))
    return build(name, parts, [MT['monitor'], MT['screen'], MT['leg']], P(x, y), facing_rot(*f))


# ================= 地面（DWG 楼板外轮廓 + 右侧隔墙 + 入口墙 + 核心筒墙） =================
CURVE = [(253040, -1051746), (253065, -1051596), (253278, -1050975), (253600, -1050425), (254016, -1049957),
         (254511, -1049579), (255068, -1049302), (255672, -1049135), (256307, -1049088), (256959, -1049170)]
FACADE = ([(252697, -1072190), (253972, -1063165), (252697, -1063165), (253972, -1054165), (252697, -1054165)]
          + CURVE + [(258936, -1049451), (258936, -1048176), (267936, -1049451)])
X_RIGHT, Y_ENTRY, X_CORE, Y_SOUTH = 267936, -1058384, 263205, -1072190     # 各墙的室内面
outline = FACADE + [(X_RIGHT, Y_ENTRY), (X_CORE, Y_ENTRY), (X_CORE, Y_SOUTH)]
me = bpy.data.meshes.new('Floor')
bm = bmesh.new()
f = bm.faces.new([bm.verts.new(P(*p)) for p in outline])
bm.normal_update()
if f.normal.z < 0:
    bmesh.ops.reverse_faces(bm, faces=[f])
bm.to_mesh(me)
bm.free()
me.materials.append(MT['floor'])
C_BUILD.objects.link(bpy.data.objects.new('Floor', me))
prism('Slab', outline, -0.25, -0.002, MT['slab'], C_BUILD)          # 楼板厚度（白模底座）

# ================= 外立面：玻璃幕墙，锯齿转折处为实墙 =================
gi = wi = 0
for a, b in zip(FACADE, FACADE[1:]):
    jog = (abs(a[1] - b[1]) < 1 and abs(a[0] - b[0]) < 1300) or abs(a[0] - b[0]) < 1
    if jog:
        wi += 1
        segment(f'Wall_facade_{wi}', a, b, 'wall', 0.2)
    else:
        gi += 1
        segment(f'Glass_facade_{gi}', a, b, 'glass')

# ================= 实墙 =================
T = WALL_T / 2 * 1000
wall_run('Wall_right', [(X_RIGHT + T, -1049451), (X_RIGHT + T, Y_ENTRY - 2 * T)])                    # 右侧与隔壁的隔墙（截图）
wall_run('Wall_entry', [(X_CORE - T, Y_ENTRY - T), (X_RIGHT + T, Y_ENTRY - T)], gaps=[(263909, 265318)])  # 入口墙 + 双开门
wall_run('Wall_core', [(X_CORE + T, Y_ENTRY), (X_CORE + T, Y_SOUTH - 2 * T)], gaps=[(-1063940, -1062840)])  # 核心筒西墙（DWG 有一樘侧门）
wall_run('Wall_south', [(255061, Y_SOUTH - T), (X_CORE, Y_SOUTH - T)])
segment('Wall_south_0', (252697, Y_SOUTH - T + 25), (254161, Y_SOUTH - T + 25))
# 会议室 / 财务室
# 11/30：会议室、小会议室对外的隔墙改玻璃（门头也改玻璃亮子）；两间之间的分隔、南侧分户墙为实墙
segment('Glass_meetN', (255061, -1063240), (258003, -1063240), 'glass')
segment('Glass_meetN_0', (253798, -1063365), (254161, -1063365), 'glass')
segment('Wall_meetS', (253070, -1069538), (257902, -1069538), 'wall', 0.2)          # 两间会议室之间：实墙（挂白板）
segment('Glass_meetE_0', (257952, -1063190), (257952, -1063490), 'glass')           # 东墙：玻璃 + 两樘玻璃门 + 门头玻璃亮子
segment('Glass_meetE_d1', (257952, -1063490), (257952, -1064590), 'glass', None, DOOR_H, H)
segment('Glass_meetE_1', (257952, -1064590), (257952, -1069438), 'glass')
segment('Wall_meetE_3', (257952, -1069438), (257952, -1069638))                      # 分隔墙端头
segment('Glass_meetE_2', (257952, -1069638), (257952, -1070588), 'glass')
segment('Glass_meetE_d2', (257952, -1070588), (257952, -1071688), 'glass', None, DOOR_H, H)
segment('Glass_meetE_5', (257952, -1071688), (257952, -1072190), 'glass')


def glass_door(name, a, b, hinge=0):
    """单扇无框玻璃门（关闭）：a、b 为门洞两端（DWG 毫米），hinge=0 合页在 a 端、1 在 b 端；上下夹具 + 两面竖拉手"""
    pa, pb = P(*a), P(*b)
    d = pb - pa
    L = d.length
    lw = L - 0.03
    s = -1 if hinge == 0 else 1                     # 合页侧
    parts = [((0, 0, (DOOR_H - 0.01) / 2), (lw, 0.012, DOOR_H - 0.03), 1),
             ((s * (lw / 2 - 0.08), 0, 0.06), (0.14, 0.03, 0.07), 0), ((s * (lw / 2 - 0.08), 0, DOOR_H - 0.07), (0.14, 0.03, 0.07), 0)]
    for side in (-1, 1):
        parts.append(((-s * (lw / 2 - 0.10), side * 0.04, 1.05), (0.02, 0.02, 0.6), 0))
    build(name, parts, [MT['frame'], MT['glass']], (pa + pb) / 2, math.atan2(d.y, d.x), C_BUILD)


glass_door('Door_meetA', (257952, -1063490), (257952, -1064590))
glass_door('Door_meetB', (257952, -1070588), (257952, -1071688), 1)
glass_door('Door_core', (X_CORE + T, -1063940), (X_CORE + T, -1062840))           # 通往走廊的侧门

# ================= 柱子 900x900（DWG） =================
for k, (x, y) in enumerate([(254161, -1054740), (254161, -1063740), (254161, -1072740), (258361, -1050540), (267361, -1050540)], 1):
    prism(f'Wall_column_{k}', [(x, y), (x + 900, y), (x + 900, y + 900), (x, y + 900)], 0, H, MT['column'], C_BUILD)

# ================= 截图里的固定体块（DWG 没有） =================
# 入口右手边的玻璃电话亭（现场照片 IMG_0206）：独立成品舱，深灰顶框 + 四角浅色圆柱，正面（朝西）三扇玻璃、中间单开门，
# 两侧玻璃，背板实心贴着右墙；里面两张面对面的卡座沙发，背板上挂一张小桌和显示器。顶面不封，俯视能看到里面
GR_X, GR_S, GR_N = 266496, -1056635, -1054556
PX0, PX1 = GR_X, X_RIGHT - 50                       # 顶框离墙 1cm
PD, PW, PH = (PX1 - PX0) / 1000, (GR_N - GR_S) / 1000, 2.25
pod_c = P((PX0 + PX1) / 2, (GR_S + GR_N) / 2)
hd, hw, DOOR_W = PD / 2, PW / 2, 0.80
pod = [((0, 0, 0.03), (PD, PW, 0.06), 0),                                        # 底座
       ((hd - 0.03, 0, 1.09), (0.04, PW - 0.08, 2.06), 2)]                        # 背板
for s in (-1, 1):                                                                  # 顶部深色框（四边一圈，中间不封）
    pod += [((s * hd, 0, PH - 0.07), (0.08, PW + 0.04, 0.14), 0), ((0, s * hw, PH - 0.07), (PD + 0.04, 0.08, 0.14), 0)]
for sx in (-1, 1):                                                                 # 四角圆柱 + 顶框圆角
    for sy in (-1, 1):
        pod += [('cyl', (sx * (hd - 0.03), sy * (hw - 0.03), (PH - 0.14) / 2 + 0.03), 0.045, PH - 0.2, 3),
                ('cyl', (sx * (hd - 0.02), sy * (hw - 0.02), PH - 0.07), 0.06, 0.14, 0)]
gx = -hd + 0.02                                                                    # 正面玻璃所在 x
for y0, y1 in ((-hw + 0.06, -DOOR_W / 2 - 0.02), (DOOR_W / 2 + 0.02, hw - 0.06)):  # 门两侧固定玻璃
    pod.append(((gx, (y0 + y1) / 2, 1.13), (0.012, y1 - y0, 2.0), 1))
pod.append(((gx - 0.01, 0, 1.12), (0.012, DOOR_W - 0.04, 1.98), 1))               # 门扇玻璃
for y in (-DOOR_W / 2, DOOR_W / 2, -hw + 0.06, hw - 0.06):                         # 门框、窗框竖料
    pod.append(((gx, y, 1.13), (0.05, 0.04, 2.0), 0))
pod += [((gx, 0, 0.11), (0.05, PW - 0.08, 0.04), 0), ((gx, 0, 2.14), (0.05, PW - 0.08, 0.04), 0),  # 上下横料
        ((gx - 0.045, DOOR_W / 2 - 0.09, 1.05), (0.04, 0.02, 0.10), 0), ((gx - 0.065, DOOR_W / 2 - 0.13, 1.10), (0.02, 0.10, 0.025), 0)]  # 门把手
for s in (-1, 1):                                                                  # 两侧玻璃 + 上下横料
    pod += [((0, s * (hw - 0.02), 1.13), (PD - 0.12, 0.012, 2.0), 1),
            ((0, s * (hw - 0.02), 0.11), (PD - 0.08, 0.04, 0.04), 0), ((0, s * (hw - 0.02), 2.14), (PD - 0.08, 0.04, 0.04), 0)]
build('Booth_pod', pod, [MT['pod'], MT['glass'], MT['wall'], MT['frame']], pod_c, 0, C_BUILD)
# 舱内：两张面对面的卡座沙发（贴南北两侧），背板上一张悬挑小桌 + 显示器
SL, SD = PD - 0.16, 0.58                                                           # 沙发长（东西向）、进深
for s, tag in ((1, 'N'), (-1, 'S')):
    yb = s * (hw - 0.06)                                                           # 沙发靠背外皮
    build(f'Sofa_pod_{tag}', [((0, yb - s * SD / 2, 0.25), (SL, SD, 0.38), 0),         # 座垫
                              ((0, yb - s * 0.08, 0.56), (SL, 0.16, 0.98), 0),         # 靠背
                              ((-SL / 2 + 0.05, yb - s * SD / 2, 0.52), (0.10, SD, 0.16), 0)],  # 靠门一侧扶手
          [MT['sofa']], pod_c + Vector((0.03, 0, 0)))
    for k, dx in enumerate((-280, 250), 1):
        empty(f'Seat_meet_pod_{tag}{k}', (PX0 + PX1) / 2 + dx, (GR_S + GR_N) / 2 + s * (PW / 2 - 0.06 - 0.33) * 1000, (0, -s))
TW = PW - 0.12 - 2 * SD - 0.10                                                     # 桌宽：两张沙发之间留 5cm
build('Table_pod', [((hd - 0.05 - 0.28, 0, 0.735), (0.56, TW, 0.03), 0),
                    ((hd - 0.05 - 0.40, 0, 0.39), (0.05, 0.05, 0.66), 1), ((hd - 0.05 - 0.40, 0, 0.075), (0.30, 0.30, 0.03), 1),
                    ((hd - 0.065, 0, 1.18), (0.03, 0.62, 0.38), 2), ((hd - 0.082, 0, 1.18), (0.004, 0.58, 0.34), 3)],
      [MT['desk'], MT['leg'], MT['monitor'], MT['screen']], pod_c)
# 收件区：入口旁一组开放式金属货架（4 层隔板），上面放几只快递纸箱
SX0, SX1, SY0, SY1 = 266774, X_RIGHT - 20, -1058334 + 40, -1057698
sw, sd, sh = (SX1 - SX0) / 1000, (SY1 - SY0) / 1000, 1.8
shelf = []
for sx in (-1, 1):                                                                 # 四根立柱
    for sy in (-1, 1):
        shelf.append(((sx * (sw / 2 - 0.02), sy * (sd / 2 - 0.02), sh / 2), (0.035, 0.035, sh), 0))
for z in (0.08, 0.62, 1.16, 1.70):                                                 # 隔板
    shelf.append(((0, 0, z), (sw, sd, 0.025), 1))
for sx in (-1, 1):                                                                 # 侧面斜拉条，读作货架
    shelf.append(((sx * (sw / 2 - 0.02), 0, sh / 2), (0.01, sd - 0.04, 0.02), 0))
for cx, cy, z, bx, by, bz in [(-0.28, 0.02, 0.0925, 0.42, 0.34, 0.30), (0.20, -0.04, 0.0925, 0.50, 0.40, 0.36),
                              (-0.30, 0.00, 0.6325, 0.36, 0.30, 0.22), (0.05, 0.05, 0.6325, 0.28, 0.26, 0.18),
                              (0.33, -0.02, 0.6325, 0.30, 0.36, 0.26), (-0.15, 0.00, 1.1725, 0.46, 0.32, 0.20),
                              (0.30, 0.03, 1.1725, 0.26, 0.24, 0.14)]:
    shelf.append(((cx, cy, z + bz / 2), (bx, by, bz), 2))
build('Counter_entry_shelf', shelf, [MT['leg'], MT['cabinet'], MT['box']], P((SX0 + SX1) / 2, (SY0 + SY1) / 2))

# 入口双开门：无框玻璃门（门扇整片钢化玻璃 + 上下小夹具 + 竖向长拉手），门洞只留一圈很细的金属收边
DX0, DX1 = 263909, 265318
dw = (DX1 - DX0) / 1000
door = [((s * (dw / 2 - 0.0125), 0, DOOR_H / 2), (0.025, 0.06, DOOR_H), 0) for s in (-1, 1)]   # 细收边立边
door.append(((0, 0, DOOR_H - 0.0125), (dw, 0.06, 0.025), 0))                                  # 细收边上框
lw = (dw - 0.05 - 0.008) / 2                                                                 # 单扇宽（中缝 8mm）
for s in (-1, 1):
    xc = s * (0.004 + lw / 2)
    door += [((xc, 0, (DOOR_H - 0.025) / 2), (lw, 0.012, DOOR_H - 0.045), 1),               # 整片门扇玻璃
             ((s * (0.004 + lw - 0.09), 0, 0.06), (0.16, 0.03, 0.07), 0),                    # 下夹（靠合页侧）
             ((s * (0.004 + lw - 0.09), 0, DOOR_H - 0.07), (0.16, 0.03, 0.07), 0)]           # 上夹
    for side in (-1, 1):
        door.append(((s * 0.09, side * 0.045, 1.05), (0.022, 0.022, 0.9), 0))               # 竖向长拉手（不锈钢）
build('Door_entry', door, [MT['frame'], MT['glass']], P((DX0 + DX1) / 2, Y_ENTRY - T), 0, C_BUILD)

# ================= 工位（DWG 44 个） =================
WS = [   # (桌子 x1,y1,x2,y2, 人坐的位置 x,y, 朝向 fx,fy)  —— 从 DWG 工位块自动提取
    (255461, -1056290, 256661, -1055690, 256061, -1055240, 0, -1),   # 11/30 南移 0.6m 补上删掉那排的位置
    (256661, -1056290, 257861, -1055690, 257261, -1055240, 0, -1),   # 11/30 南移 0.6m 补上删掉那排的位置
    (257861, -1056290, 259061, -1055690, 258461, -1055240, 0, -1),   # 11/30 南移 0.6m 补上删掉那排的位置
    (254261, -1058490, 255461, -1057890, 254861, -1057440, 0, -1),
    (255461, -1058490, 256661, -1057890, 256061, -1057440, 0, -1),
    (256661, -1058490, 257861, -1057890, 257261, -1057440, 0, -1),
    (257861, -1058490, 259061, -1057890, 258461, -1057440, 0, -1),
    (254261, -1059090, 255461, -1058490, 254861, -1059540, 0, 1),
    (255461, -1059090, 256661, -1058490, 256061, -1059540, 0, 1),
    (256661, -1059090, 257861, -1058490, 257261, -1059540, 0, 1),
    (257861, -1059090, 259061, -1058490, 258461, -1059540, 0, 1),
    (254261, -1061290, 255461, -1060690, 254861, -1060240, 0, -1),
    (255461, -1061290, 256661, -1060690, 256061, -1060240, 0, -1),
    (256661, -1061290, 257861, -1060690, 257261, -1060240, 0, -1),
    (257861, -1061290, 259061, -1060690, 258461, -1060240, 0, -1),
    (254261, -1061890, 255461, -1061290, 254861, -1062340, 0, 1),
    (255461, -1061890, 256661, -1061290, 256061, -1062340, 0, 1),
    (256661, -1061890, 257861, -1061290, 257261, -1062340, 0, 1),
    (257861, -1061890, 259061, -1061290, 258461, -1062340, 0, 1),
    (259061, -1056290, 260261, -1055690, 259661, -1055240, 0, -1),   # 11/30 南移 0.6m 补上删掉那排的位置
    (259061, -1058490, 260261, -1057890, 259661, -1057440, 0, -1),
    (259061, -1059090, 260261, -1058490, 259661, -1059540, 0, 1),
    (259061, -1061290, 260261, -1060690, 259661, -1060240, 0, -1),
    (259061, -1061890, 260261, -1061290, 259661, -1062340, 0, 1),
    (259500, -1065590, 260700, -1064990, 260100, -1066040, 0, 1),
    (260700, -1065590, 261900, -1064990, 261300, -1066040, 0, 1),
    (261900, -1065590, 263100, -1064990, 262500, -1066040, 0, 1),
    (259500, -1067790, 260700, -1067190, 260100, -1066740, 0, -1),
    (260700, -1067790, 261900, -1067190, 261300, -1066740, 0, -1),
    (261900, -1067790, 263100, -1067190, 262500, -1066740, 0, -1),
    (259500, -1068390, 260700, -1067790, 260100, -1068840, 0, 1),
    (260700, -1068390, 261900, -1067790, 261300, -1068840, 0, 1),
    (261900, -1068390, 263100, -1067790, 262500, -1068840, 0, 1),
    (259500, -1070590, 260700, -1069990, 260100, -1069540, 0, -1),
    (260700, -1070590, 261900, -1069990, 261300, -1069540, 0, -1),
    (261900, -1070590, 263100, -1069990, 262500, -1069540, 0, -1),
    (259500, -1071190, 260700, -1070590, 260100, -1071640, 0, 1),
    (260700, -1071190, 261900, -1070590, 261300, -1071640, 0, 1),
    (261900, -1071190, 263100, -1070590, 262500, -1071640, 0, 1),
    # 左侧大组每排向东加一个工位（11/30 用户要求），东边仍留约 1.7m 走道
    (260261, -1056290, 261461, -1055690, 260861, -1055240, 0, -1),   # 11/30 南移 0.6m 补上删掉那排的位置
    (260261, -1058490, 261461, -1057890, 260861, -1057440, 0, -1),
    (260261, -1059090, 261461, -1058490, 260861, -1059540, 0, 1),
    (260261, -1061290, 261461, -1060690, 260861, -1060240, 0, -1),
    (260261, -1061890, 261461, -1061290, 260861, -1062340, 0, 1),
]
n = 0
UNITS = []      # (父物体, [子物体])：网页里作为一个整体选中、移动、旋转（工位 = 桌 + 椅 + 座位点）
for i, (x1, y1, x2, y2, sx, sy, fx, fy) in enumerate(WS, 1):
    workstation(f'Desk_{i:02d}', (x1, y1, x2, y2), (fx, fy))
    n += 1
    chair(f'Chair_work_{n}', sx, sy, (fx, fy))
    empty(f'Seat_work_{n:02d}', sx, sy, (fx, fy))
    UNITS.append((f'Desk_{i:02d}', [f'Chair_work_{n}', f'Seat_work_{n:02d}']))

# 左上两张独立办公桌（截图）
for name, r, s, f in [('Desk_T1', (256771, -1051067, 257995, -1050467), (257383, -1050017), (0, -1)),
                      ('Desk_T2', (254300, -1053493, 254923, -1052269), (253850, -1052881), (1, 0))]:
    workstation(name, r, f, divider=False)
    n += 1
    chair(f'Chair_work_{n}', *s, f)
    empty(f'Seat_work_{n:02d}', *s, f)
    UNITS.append((name, [f'Chair_work_{n}', f'Seat_work_{n:02d}']))

# ================= 小会议室（原财务室改，6 人） =================
# 房间：北墙 Wall_meetS 南皮 -1069638，南墙 Y_SOUTH，西为幕墙，东墙中间是门；长桌东西向，西端放移动电视
BY = (-1069638 + Y_SOUTH) / 2
build('Table_B', [((0, 0, 0.735), (2.4, 0.9, 0.03), 0),
                  ((-0.9, 0, 0.36), (0.06, 0.7, 0.72), 1), ((0.9, 0, 0.36), (0.06, 0.7, 0.72), 1)],
      [MT['wood'], MT['leg']], P(255400, BY))                                       # 去掉电视后桌子居中
for k, x in enumerate((254700, 255400, 256100), 1):
    for side, (y, f) in (('N', (BY + 780, (0, -1))), ('S', (BY - 780, (0, 1)))):
        chair(f'Chair_B{side}{k}', x, y, f)
        empty(f'Seat_meetB_{side}{k}', x, y, f)
build('Wall_wbB_1', [((0, 0, 1.4), (1.2, 0.02, 0.9), 0)], [MT['board']], P(256950, -1069638 - 15))   # 北墙白板

# ================= 会议室（DWG，12 人） =================
prism('Table_A', [(255162, -1064475), (256250, -1064475), (256462, -1066570), (256250, -1068662), (255162, -1068662), (254975, -1066570)],
      0.72, 0.76, MT['wood'])
build('Table_A_legs', [((0, 1.2, 0.36), (0.5, 0.5, 0.72), 0), ((0, -1.2, 0.36), (0.5, 0.5, 0.72), 0)], [MT['leg']], P(255706, -1066570))
for k, y in enumerate([-1065038, -1065663, -1066350, -1067013, -1067688, -1068325], 1):
    for side, (x, f) in (('L', (254687, (1, 0))), ('R', (256750, (-1, 0)))):
        chair(f'Chair_A{side}{k}', x, y, f)
        empty(f'Seat_meetA_{side}{k}', x, y, f)
tv('Table_tvA', 255603, -1069438 + 300, (0, 1), w=2.0, h=1.15, z=1.4, foot=0.5)      # 落地电视，离隔墙 0.3m，朝会议室
for k, x in enumerate((253534 + 300, 257049 - 300), 1):                                    # 白板
    build(f'Wall_wbA_{k}', [((0, 0, 1.4), (1.0, 0.02, 0.9), 0)], [MT['board']], P(x, -1069438 + 15))

# ================= 右上会议桌（截图，6 人） =================
# 11/30：桌子改长方形 1.2×2.66m；整组往北窗靠近（桌子北移 0.45m，电视移到离幕墙约 0.3m 处）
CX, CY0, CY1 = 264677, -1049900, -1052560          # 桌子中心 x、北端 y、南端 y
prism('Table_C', [(CX - 600, CY0), (CX + 600, CY0), (CX + 600, CY1), (CX - 600, CY1)], 0.72, 0.76, MT['wood'])
CYM = (CY0 + CY1) / 2
build('Table_C_legs', [((0, 0.8, 0.36), (0.4, 0.4, 0.72), 0), ((0, -0.8, 0.36), (0.4, 0.4, 0.72), 0)], [MT['leg']], P(CX, CYM))
for k, yl in enumerate((CYM + 785, CYM, CYM - 785), 1):
    xl, xr = CX - 600 - 330, CX + 600 + 330
    chair(f'Chair_C_L{k}', xl, yl, (1, 0)); empty(f'Seat_meetC_L{k}', xl, yl, (1, 0))
    chair(f'Chair_C_R{k}', xr, yl, (-1, 0)); empty(f'Seat_meetC_R{k}', xr, yl, (-1, 0))
TVC_Y = CY0 + 300
tv('Table_tvC', CX, TVC_Y, (0, -1), w=1.9, h=1.1, z=1.35)

# ================= 左上 TV 角（截图） =================
d45 = (math.sqrt(0.5), -math.sqrt(0.5))                    # 朝东南（朝向室内）
TVB = -200                                                 # 电视离参考点的距离（mm，负值 = 往窗边）
tv('Table_tvB', 254785 + TVB * d45[0], -1050306 + TVB * d45[1], d45, w=1.7, h=1.0, z=1.35)
for k, s in enumerate((-0.9, -0.1, 0.7), 1):               # 休息：站在电视前 2.2m
    x = 254785 + d45[0] * 2200 + math.sqrt(0.5) * s * 1000
    y = -1050306 + d45[1] * 2200 + math.sqrt(0.5) * s * 1000
    empty(f'Seat_rest_stand_{k}', x, y, (-d45[0], -d45[1]))

# ================= 地毯 =================
prism('Rug_meetA', [(253150, -1069380), (253945, -1063760), (255061, -1063760), (255061, -1063350), (257850, -1063350), (257850, -1069380)],
      0, 0.008, MT['rug_meet'], C_BUILD)
prism('Rug_meetC', [(263300, -1049800), (266050, -1049800), (266050, -1052900), (263300, -1052900)], 0, 0.008, MT['rug_meet'], C_BUILD)
prism('Rug_meetB', [(253400, -1069700), (257850, -1069700), (257850, -1072100), (253400, -1072100)], 0, 0.008, MT['rug_meet'], C_BUILD)

# ================= 灯具与室内光源 =================
# 下半区（会议室、财务室、右侧工位）取自 DWG 天花图；上半区 DWG 仍是旧隔间方案，按同样规律补齐
LAMP_Z = H - 0.02
DOWN = [  # 筒灯 (x, y)
    (258738, -1063588), (260488, -1063588), (262088, -1063588), (258738, -1064986), (260488, -1066387), (262088, -1066387),
    (258737, -1066391), (258737, -1067791), (260488, -1069187), (262088, -1069187), (258737, -1069191), (258737, -1070591),
    (260488, -1071687), (262088, -1071687),                                                   # 右侧工位（DWG）
    (254108, -1064961), (255591, -1064961), (257487, -1064961), (253911, -1066361), (255591, -1066361), (257487, -1066361),
    (253713, -1067761), (255591, -1067761), (257487, -1067761),                               # 会议室（DWG）
    (254016, -1070313), (255416, -1070313), (256816, -1070313), (254017, -1071513), (255417, -1071514), (256817, -1071514),  # 财务室（DWG）
    (261400, -1055000), (261400, -1057300), (261400, -1059600), (261400, -1061900),          # 补：工位东侧走道
    (262800, -1052200), (260600, -1051600), (258600, -1052600), (256000, -1052300),          # 补：北侧通道
    (255500, -1050900), (257383, -1050767), (254611, -1052881),                               # 补：TV 角、两张独立桌
    (264600, -1056600), (265800, -1054000), (263300, -1054500), (266600, -1051450),          # 补：入口、洽谈区
]
LINES = [  # 线形吊灯 (中心 x, y, 长度 mm, 方向 0=东西 90=南北)
    (261300, -1064990, 3600, 0), (261300, -1067790, 3600, 0), (261300, -1070590, 3600, 0),  # 右侧工位（DWG）
    (255761, -1055690, 2800, 0), (258761, -1055690, 2800, 0), (255761, -1058490, 2800, 0),
    (258761, -1058490, 2800, 0), (255761, -1061290, 2800, 0), (258761, -1061290, 2800, 0),  # 补：左侧工位三组
    (264677, -1051230, 2200, 90),                                                              # 补：洽谈区会议桌
]
RING = (255592, -1066364, 3020, 4548)    # 会议桌上方矩形灯槽（DWG）
LIGHT_RGB = (1.0, 0.88, 0.74)            # 约 3500K 暖白


def area_light(name, loc, shape, sx, sy, watt, rot=0.0):
    L = bpy.data.lights.new(name, 'AREA')
    L.shape, L.size, L.energy, L.color = shape, sx, watt, LIGHT_RGB
    if shape == 'RECTANGLE':
        L.size_y = sy
    o = bpy.data.objects.new(name, L)
    o.location = loc
    o.rotation_euler = (0, 0, rot)
    C_LIGHT.objects.link(o)


# 11/30：吊顶灯具模型去掉，只保留 Blender 里的面光源（只照明、不显形；网页不导出灯光）
for k, (x, y) in enumerate(DOWN, 1):
    area_light(f'Light_down_{k}', P(x, y, LAMP_Z - 0.03), 'DISK', 0.18, 0, 25)
for k, (x, y, ln, ang) in enumerate(LINES, 1):
    l, rot = ln / 1000, math.radians(ang)
    area_light(f'Light_line_{k}', P(x, y, 2.66), 'RECTANGLE', l, 0.07, 30 * l, rot)
cx, cy, rw, rh = RING
w, h = rw / 1000, rh / 1000
ring = [(0, h / 2, w, 0.06), (0, -h / 2, w, 0.06), (w / 2, 0, 0.06, h), (-w / 2, 0, 0.06, h)]
for j, (dx, dy, sx, sy) in enumerate(ring, 1):
    area_light(f'Light_ring_{j}', P(cx, cy, 2.56) + Vector((dx, dy, 0)), 'RECTANGLE', sx, sy, 30 * max(sx, sy))
area_light('Light_pod', pod_c + Vector((0, 0, PH - 0.16)), 'RECTANGLE', 0.55, 0.28, 12)   # 电话亭顶灯

# ================= 高层简易模型：中海中心 18F（DWG 电气图签「中海中心18F」） =================
# 楼板外轮廓、核心筒取自 DWG；层高、总层数图纸未给，按常见超高层办公取值，可在这里改
FLOOR_NO, TOTAL_FLOORS, FF = 18, 40, 4.2
PLATE = [(299651, -1054415), (300926, -1054415), (299651, -1063415), (300926, -1063415), (299651, -1072415), (300926, -1072415), (299651, -1081415), (300926, -1081415), (299651, -1090415), (300926, -1090415), (300583, -1092834), (300578, -1092871), (300571, -1092909), (300565, -1092946), (300558, -1092984), (300345, -1093605), (300023, -1094155), (299607, -1094623), (299112, -1095001), (298555, -1095278), (297951, -1095445), (297315, -1095492), (296664, -1095409), (294686, -1095129), (294686, -1096404), (285686, -1095129), (285686, -1096404), (276686, -1095129), (276686, -1096404), (267686, -1095129), (267686, -1096404), (258686, -1095129), (258686, -1096404), (256268, -1096062), (256230, -1096056), (256193, -1096050), (256155, -1096043), (256118, -1096037), (255496, -1095824), (254947, -1095501), (254478, -1095085), (254100, -1094591), (253823, -1094034), (253656, -1093430), (253609, -1092794), (253692, -1092142), (253972, -1090165), (252697, -1090165), (253972, -1081165), (252697, -1081165), (253972, -1072165), (252697, -1072165), (253972, -1063165), (252697, -1063165), (253972, -1054165), (252697, -1054165), (253040, -1051746), (253045, -1051709), (253051, -1051671), (253058, -1051634), (253065, -1051596), (253278, -1050975), (253600, -1050425), (254016, -1049957), (254511, -1049579), (255068, -1049302), (255672, -1049135), (256307, -1049088), (256959, -1049170), (258936, -1049451), (258936, -1048176), (267936, -1049451), (267936, -1048176), (276936, -1049451), (276936, -1048176), (285936, -1049451), (285936, -1048176), (294936, -1049451), (294936, -1048176), (297355, -1048518), (297393, -1048524), (297430, -1048530), (297468, -1048536), (297505, -1048543), (298126, -1048756), (298676, -1049079), (299145, -1049495), (299522, -1049989), (299800, -1050546), (299967, -1051150), (300014, -1051786), (299931, -1052437)]
C_TOWER = collection('大楼')


def offset(pts, d):
    """多边形外扩 d 毫米（顶点沿相邻两边外法线的角平分线移动）"""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    out = []
    for i in range(n):
        a, b, c = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[(i + 1) % n])
        e1, e2 = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))       # 右手法线
        if area > 0:                                                 # 逆时针时外法线在右侧，顺时针取反
            pass
        else:
            n1, n2 = -n1, -n2
        m = n1 + n2
        m = m.normalized() * (d / max(0.35, m.length / 2)) if m.length > 1e-6 else n1 * d
        out.append((b.x + m.x, b.y + m.y))
    return out


def stack(name, pts, spans, m, coll=C_TOWER):
    """同一轮廓在多个高度区间 [(z0, z1)]（米）拉伸，合并成一个物体"""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    for z0, z1 in spans:
        f = bm.faces.new([bm.verts.new(P(*p, z0)) for p in pts])
        bm.normal_update()
        if f.normal.z > 0:
            bmesh.ops.reverse_faces(bm, faces=[f])
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


zf = lambda k: (k - FLOOR_NO) * FF                 # 第 k 层楼面标高（米，本层为 0）
BAND = offset(PLATE, 60)
# 本层：整层楼板 + 核心筒 + 其他租户段的玻璃幕墙
stack('Tower_plate', PLATE, [(-0.32, -0.03)], MT['slab'])
# ---- 外部公共走廊 + 电梯厅（11/30 按平面布置图 777.png 重做；图上柱子 900 宽 = 45px，约 20.05mm/px，用柱子和核心筒西墙对位）----
# 结构：办公室入口外是一圈环形走廊（北廊 ≈1.9m、西廊 ≈2.0m、东廊 ≈2.5m），中间是上下两个核心筒实体，
# 两个实体之间是东西向的电梯厅（≈3.0m），北侧核心筒南面 3 部电梯（4/5/6），南侧核心筒北面 3 部电梯（1/2/3）
XO = 287700                                        # 走廊东外墙
XB0, XB1 = 265250, 285160                          # 核心筒实体东西边
YA0, YA1 = -1060284, -1072484                      # 北核心筒（电梯 4~6）
YB0, YB1 = -1075444, -1086196                      # 南核心筒（电梯 1~3），南边界沿用 DWG 核心筒
YS2 = YB1 - 1900                                   # 南廊外墙（图外，按北廊同宽补齐）
prism('Corridor_floor', [(X_CORE, Y_ENTRY), (XO, Y_ENTRY), (XO, YS2), (X_CORE, YS2)], -0.03, 0.0, MT['floor'], C_BUILD)
segment('Wall_corr_N', (X_RIGHT + T, Y_ENTRY - T), (XO + 2 * T, Y_ENTRY - T))
segment('Wall_corr_E', (XO + T, Y_ENTRY - 2 * T), (XO + T, YS2 - 2 * T))
segment('Wall_corr_S', (X_CORE, YS2 - T), (XO + 2 * T, YS2 - T))
segment('Wall_corr_W', (X_CORE + T, Y_SOUTH - 2 * T), (X_CORE + T, YS2 - 2 * T))
prism('Wall_coreA', [(XB0, YA0), (XB1, YA0), (XB1, YA1), (XB0, YA1)], 0, H, MT['core'], C_BUILD)
prism('Wall_coreB', [(XB0, YB0), (XB1, YB0), (XB1, YB1), (XB0, YB1)], 0, H, MT['core'], C_BUILD)
LIFTS = [(270022, 271526), (274473, 275977), (278944, 280448)]


def lift(name, x0, x1, y, face):
    """电梯门：不锈钢门套 + 两扇对开门（关闭）+ 呼梯按钮；face = 门朝向（+1 朝北 / -1 朝南）"""
    w = (x1 - x0) / 1000
    dw = w - 0.3                                    # 门洞净宽
    parts = [((-w / 2 + 0.075, 0, 1.2), (0.15, 0.05, 2.4), 0), ((w / 2 - 0.075, 0, 1.2), (0.15, 0.05, 2.4), 0),  # 门套
             ((0, 0, 2.325), (w, 0.05, 0.15), 0),
             ((-dw / 4 - 0.003, 0.01, 1.125), (dw / 2 - 0.006, 0.02, 2.25), 1), ((dw / 4 + 0.003, 0.01, 1.125), (dw / 2 - 0.006, 0.02, 2.25), 1),
             ((w / 2 + 0.18, 0.015, 1.15), (0.08, 0.02, 0.16), 0)]                    # 呼梯面板
    build(name, parts, [MT['frame'], MT['lift']], P((x0 + x1) / 2, y + face * 25), 0 if face > 0 else math.pi, C_BUILD)


for k, (x0, x1) in enumerate(LIFTS):
    lift(f'Wall_lift_{4 + k}', x0, x1, YA1, -1)      # 北核心筒南面，门朝南
    lift(f'Wall_lift_{1 + k}', x0, x1, YB0, 1)       # 南核心筒北面，门朝北
gk = 0
for a, b in zip(PLATE, PLATE[1:] + PLATE[:1]):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    if mx <= X_RIGHT + 1 and my >= Y_SOUTH - 10:   # 办公室自己的外立面已经建过
        continue
    gk += 1
    seg = segment(f'Tower_glass_{gk}', a, b, 'glass')
    C_BUILD.objects.unlink(seg)
    C_TOWER.objects.link(seg)
# 11/30：本层隔壁单元封顶；本公司办公室和公共走廊、电梯厅上方保持敞开
# 轮廓 = 整层楼板从办公室东北角 (X_RIGHT, 北幕墙) 顺着外轮廓绕到办公室西南角，再沿办公室南墙、核心筒西墙、入口墙收回
i0 = PLATE.index((X_RIGHT, -1049451))
i1 = PLATE.index((253972, -1072165))                # 停在柱子凹口东端，避免和办公室南墙来回重叠出 25mm 细条（会三角化出错）
ring = [PLATE[(i0 + k) % len(PLATE)] for k in range((i1 - i0) % len(PLATE) + 1)]
# 11/30 第三轮：走廊、电梯厅等公共区域不封顶 → 顶板沿走廊外墙中线让开整个核心区
prism('Tower_ceiling', ring + [(X_CORE + T, Y_SOUTH), (X_CORE + T, YS2 - T), (XO + T, YS2 - T), (XO + T, Y_ENTRY - T), (X_RIGHT, Y_ENTRY - T)],
      H, H + 0.3, MT['ceiling'], C_TOWER)
# 下部楼层（1F ~ 17F）：玻璃体量 + 每层楼板线
stack('Tower_below_glass', PLATE, [(zf(1), -0.32)], MT['tower_glass'])
stack('Tower_below_bands', BAND, [(zf(k) - 0.32, zf(k) + 0.18) for k in range(2, FLOOR_NO)], MT['tower_band'])
# 上部楼层（19F ~ 顶层）+ 屋顶
z_top = zf(TOTAL_FLOORS + 1)
stack('Tower_above_glass', PLATE, [(zf(FLOOR_NO + 1) - 0.32, z_top - 0.32)], MT['tower_glass'])
stack('Tower_above_bands', BAND, [(zf(k) - 0.32, zf(k) + 0.18) for k in range(FLOOR_NO + 1, TOTAL_FLOORS + 1)], MT['tower_band'])
stack('Tower_roof', offset(PLATE, 120), [(z_top - 0.32, z_top + 1.2)], MT['tower_band'])
prism('Tower_roof_box', [(266000, -1061000), (283000, -1061000), (283000, -1083000), (266000, -1083000)],
      z_top + 1.2, z_top + 5.0, MT['tower_band'], C_TOWER)

# ================= 点位 =================
empty('Spot_entrance', 264613, -1057900, (0, -1))
empty('Screen_1', 255603, -1069438 + 340, (0, 1), z=1.4, size=0.6)
empty('Screen_2', CX, TVC_Y - 40, (0, -1), z=1.35, size=0.6)
empty('Screen_3', 254785 + (TVB + 40) * d45[0], -1050306 + (TVB + 40) * d45[1], d45, z=1.35, size=0.6)
for text, x, y in [('会议室', 255706, -1066570), ('小会议室', 255400, -1070914), ('洽谈区', 264677, -1053300),
                   ('收件区', 267350, -1057250), ('电梯厅', 275000, -1073964), ('开放工位', 257861, -1059890), ('入口', 264613, -1057500), ('TV 角', 255900, -1051500)]:
    empty(f'Label_{text}', x, y, size=0.5)

# ---------- 打光：柔和太阳 + 冷白天空环境光（不导出，网页里另有一套同样思路的灯光） ----------
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN'))
sun.data.energy = 2.6
sun.data.angle = math.radians(25)            # 角直径越大阴影越软
sun.rotation_euler = (math.radians(42), 0, math.radians(35))
C_LIGHT.objects.link(sun)
fill = bpy.data.objects.new('Fill', bpy.data.lights.new('Fill', 'SUN'))
fill.data.energy = 1.0
fill.data.angle = math.radians(40)
fill.data.use_shadow = False
fill.rotation_euler = (math.radians(55), 0, math.radians(-145))
C_LIGHT.objects.link(fill)
scene = bpy.context.scene
world = scene.world or bpy.data.worlds.new('World')
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.86, 0.89, 0.93, 1)
bg.inputs[1].default_value = 1.0
for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        pass
try:
    scene.eevee.use_raytracing = False          # 不用光追，视口更流畅
    scene.eevee.use_shadows = True
except AttributeError:
    pass
scene.view_settings.view_transform = 'AgX'
for scr in bpy.data.screens:                  # 打开文件时视口直接是材质预览
    for area in scr.areas:
        if area.type == 'VIEW_3D':
            for sp in area.spaces:
                if sp.type == 'VIEW_3D':
                    sp.shading.type = 'MATERIAL'

# ---------- 成组：子物体挂到父物体下（保持世界位置），glTF 导出后是父子节点 ----------
UNITS += [('Table_A', ['Table_A_legs']), ('Table_C', ['Table_C_legs'])]
UNITS.append(('Booth_pod', ['Sofa_pod_N', 'Sofa_pod_S', 'Table_pod'] + [f'Seat_meet_pod_{t}{k}' for t in 'NS' for k in (1, 2)]))   # 玻璃自习室整体可移动
bpy.context.view_layer.update()
for parent, kids in UNITS:
    po = bpy.data.objects[parent]
    for k in kids:
        ko = bpy.data.objects[k]
        mw = ko.matrix_world.copy()
        ko.parent = po
        ko.matrix_world = mw

print('done:', len(bpy.data.objects), 'objects')
