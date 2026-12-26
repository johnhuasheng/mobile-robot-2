# -*- coding: utf-8 -*-
"""四轮独立转向(4WS)巡检机器人 SolidWorks 参数化建模（Python + COM）
参数来自 仿真与绘图/design_params.json（a、b、r 等与论文参数表一致）。
装配坐标：X 前进方向，Y 竖直向上，Z 向右，单位 mm，地面 Y=0。
轮组局部坐标：原点在轮心，Y 为主销轴（竖直），Z 为轮轴；前轮组 R=I，后轮组绕 Y 转 180°。
输出：
  零件/*.SLDPRT，零件/转向驱动轮组.SLDASM（子装配体）
  4WS巡检机器人_整机.SLDASM、4WS巡检机器人_内部布置.SLDASM、4WS巡检机器人_转向展示.SLDASM
  STL/*.stl + STL/manifest.json（零件名、位姿、颜色、分组、转向主销位置）
运行：python build_4ws.py [--asm]   （--asm 跳过零件建模，只重新装配与导出）
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "新项目启动包", "02_可复用工具", "SolidWorks"))
from swlib import Asm, Part, export_stl, rot, sw, F  # noqa: E402
import time  # noqa: E402

_add0 = Asm.add


def _add_retry(self, path, R=np.eye(3), t=(0, 0, 0)):
    """SolidWorks 刚建完零件时偶发插入失败：等待后重试"""
    for k in range(4):
        try:
            return _add0(self, path, R, t)
        except AssertionError:
            time.sleep(2.0)
            self._opened.discard(path)
    return _add0(self, path, R, t)


Asm.add = _add_retry

D = os.path.join(HERE, "零件")
STL = os.path.join(HERE, "STL")
os.makedirs(D, exist_ok=True)
os.makedirs(STL, exist_ok=True)

P = json.load(open(os.path.join(ROOT, "仿真与绘图", "design_params.json"), encoding="utf-8"))
A, B, R_W = P["a"], P["b"], P["r"]          # 290, 225, 100
LX, LZ = P["L_body"] / 2, P["W_body"] / 2  # 410, 300
NX, NZ = A - 125.0, B - 125.0              # 车身四角凹口内侧面 x=165, z=100
Y0 = P["clearance"]                         # 车身底面 95
Y_SH = P["y_shell"]                         # 上壳体下沿 335
Y_TOP = P["y_top"]                          # 上壳体顶面 525
LED_H = 6.0
Y_US = Y_SH + LED_H                         # 上壳体实际起点 341
RC = 60.0                                   # 上壳体圆角

COL = {
    # 轮组
    "实心轮胎": (0.10, 0.10, 0.11), "轮毂电机": (0.70, 0.71, 0.74), "轮毂端盖": (0.50, 0.51, 0.54),
    "U形叉架": (0.28, 0.29, 0.31), "主销": (0.86, 0.86, 0.88), "转向轴承座": (0.60, 0.61, 0.64),
    "转向大齿轮": (0.74, 0.70, 0.55), "转向小齿轮": (0.74, 0.70, 0.55), "转向舵机": (0.12, 0.12, 0.13),
    "纵臂安装板": (0.33, 0.35, 0.38), "摆臂铰座": (0.45, 0.46, 0.49), "铰轴": (0.86, 0.86, 0.88),
    "减振器": (0.14, 0.14, 0.15), "减振弹簧": (0.95, 0.55, 0.08), "减振器上支座": (0.45, 0.46, 0.49),
    # 内部
    "底板": (0.55, 0.56, 0.58), "纵向型材": (0.78, 0.78, 0.80), "横向型材": (0.78, 0.78, 0.80),
    "竖立柱型材": (0.78, 0.78, 0.80), "中层安装板": (0.20, 0.21, 0.23), "顶层安装板": (0.55, 0.56, 0.58),
    "磷酸铁锂电池组": (0.10, 0.33, 0.68), "工控机": (0.16, 0.16, 0.18), "运动控制盒": (0.92, 0.92, 0.92),
    "轮毂电机驱动器": (0.05, 0.45, 0.22), "DC-DC电源模块": (0.26, 0.26, 0.29), "配电板": (0.72, 0.12, 0.16),
    "IMU惯性单元": (0.10, 0.50, 0.80),
    # 外观
    "下壳体": (0.22, 0.23, 0.25), "上壳体": (0.94, 0.95, 0.96), "LED灯带": (0.00, 0.75, 1.00),
    "防撞条": (0.08, 0.08, 0.09), "警示贴条": (0.98, 0.76, 0.08), "超声波探头": (0.80, 0.81, 0.83),
    "前视窗": (0.03, 0.04, 0.06), "补光灯": (0.97, 0.96, 0.86), "状态显示屏": (0.02, 0.10, 0.16),
    "充电电极": (0.85, 0.55, 0.25), "急停开关": (0.85, 0.08, 0.08), "急停底座": (0.98, 0.76, 0.08),
    "天线": (0.10, 0.10, 0.11), "声光报警灯": (1.00, 0.55, 0.00), "激光雷达底座": (0.30, 0.31, 0.33),
    "三维激光雷达": (0.13, 0.13, 0.15), "升降立柱底座": (0.94, 0.95, 0.96), "升降外管": (0.80, 0.81, 0.83),
    "升降内管": (0.86, 0.86, 0.88), "云台座": (0.30, 0.31, 0.33), "云台叉臂": (0.94, 0.95, 0.96),
    "双光谱相机": (0.94, 0.95, 0.96), "相机镜头": (0.05, 0.06, 0.08), "遮阳罩": (0.30, 0.31, 0.33),
}


def cross(X, Z, nx, nz, c):
    """十字形外廓（四角凹口），8 个凸角倒角 c"""
    q = [(X, -nz), (X, nz), (nx, nz), (nx, Z), (-nx, Z), (-nx, nz), (-X, nz), (-X, -nz),
         (-nx, -nz), (-nx, -Z), (nx, -Z), (nx, -nz)]
    convex = {0, 1, 3, 4, 6, 7, 9, 10}
    pts = []
    n = len(q)
    for i, p in enumerate(q):
        if i in convex:
            a, b = np.array(q[i - 1], float), np.array(q[(i + 1) % n], float)
            p = np.array(p, float)
            pts.append(tuple(p + c * (a - p) / np.linalg.norm(a - p)))
            pts.append(tuple(p + c * (b - p) / np.linalg.norm(b - p)))
        else:
            pts.append(p)
    return pts


def gear_pts(z, m, phase=0.0):
    """渐开线近似齿形折线：齿顶/齿根各 2 点"""
    rp, ra, rf = z * m / 2, z * m / 2 + m, z * m / 2 - 1.25 * m
    pts = []
    for k in range(z):
        th = 2 * math.pi * k / z + phase
        dt = 2 * math.pi / z
        for frac, rr in ((-0.25, rf), (-0.12, ra), (0.12, ra), (0.25, rf)):
            a = th + frac * dt
            pts.append((rr * math.cos(a), rr * math.sin(a)))
    return pts


def build_parts():
    # ================= 轮组零件（轮组局部坐标） =================
    # 实心轮胎：轴线为零件 Y，回转截面含两道周向沟槽；胎面横向花纹为中面切除
    p = Part("实心轮胎", color=COL["实心轮胎"], shine=0.15)
    s = p.sketch(0).cline(0, -60, 0, 60)
    s.poly([(72, -30), (92, -30), (97, -28), (100, -23), (100, -12), (96, -12), (96, -8), (100, -8),
            (100, 8), (96, 8), (96, 12), (100, 12), (100, 23), (97, 28), (92, 30), (72, 30)])
    p.revolve()
    s = p.sketch(1)
    for k in range(30):
        th = 2 * math.pi * k / 30
        c, sn = math.cos(th), math.sin(th)
        q = [(93 * c - 2.5 * -sn, 93 * sn - 2.5 * c), (102 * c - 2.5 * -sn, 102 * sn - 2.5 * c),
             (102 * c + 2.5 * -sn, 102 * sn + 2.5 * c), (93 * c + 2.5 * -sn, 93 * sn + 2.5 * c)]
        s.poly([(x, y) for x, y in q])
    s.cutmid(16)
    p.save(D)

    # 轮毂电机：外转子轮毂 + 轴头
    p = Part("轮毂电机", color=COL["轮毂电机"], shine=0.7)
    p.sketch(0).cline(0, -60, 0, 60).poly([(0, -44), (10, -44), (10, -33), (52, -33), (58, -31), (72, -31),
                                           (72, 31), (58, 31), (52, 33), (10, 33), (10, 44), (0, 44)])
    p.revolve()
    p.save(D)

    # 轮毂端盖：盘 + 6 颗螺栓头（沿零件 +Y）
    p = Part("轮毂端盖", color=COL["轮毂端盖"], shine=0.6)
    p.sketch(1).circle(0, 0, 48).circle(0, 0, 11).extrude(0, 3)
    s = p.sketch(1)
    for k in range(6):
        th = 2 * math.pi * k / 6
        s.circle(38 * math.cos(th), 38 * math.sin(th), 4)
    s.extrude(3, 6)
    p.save(D)

    # U 形叉架：两侧板 + 顶部横梁
    p = Part("U形叉架", color=COL["U形叉架"], shine=0.4)
    for z0, z1 in ((40, 50), (-50, -40)):
        s = p.sketch(0)
        s.arc3((-22, 0), (22, 0), (0, -22)).line(22, 0, 35, 112).line(35, 112, -35, 112).line(-35, 112, -22, 0)
        s.extrude(z0, z1)
    p.sketch(1).rrect(0, 0, 70, 100, 8).extrude(110, 122)
    p.save(D)

    # 主销（转向立柱）+ 六角锁紧螺母
    p = Part("主销", color=COL["主销"], shine=0.8)
    p.sketch(1).circle(0, 0, 15).extrude(122, 180)
    p.sketch(1).poly([(14 * math.cos(math.pi / 3 * k), 14 * math.sin(math.pi / 3 * k)) for k in range(6)]).extrude(180, 188)
    p.save(D)

    # 转向轴承座（固定于纵臂安装板下方）
    p = Part("转向轴承座", color=COL["转向轴承座"], shine=0.6)
    p.sketch(1).circle(0, 0, 34).circle(0, 0, 16).extrude(126, 151)
    p.sketch(1).circle(0, 0, 46).circle(0, 0, 16).extrude(151, 155)
    p.save(D)

    # 转向齿轮副：大齿轮 z=36、小齿轮 z=18，m=2.5（传动比 2）
    p = Part("转向大齿轮", color=COL["转向大齿轮"], shine=0.75)
    p.sketch(1).poly(gear_pts(36, 2.5)).circle(0, 0, 15).extrude(166, 176)
    p.save(D)
    p = Part("转向小齿轮", color=COL["转向小齿轮"], shine=0.75)
    p.sketch(1).poly(gear_pts(18, 2.5, math.pi / 18)).circle(0, 0, 4).extrude(166, 176)
    p.save(D)

    # 转向舵机（局部原点在输出轴，机身偏向 +x）：机身 + 安装耳 + 输出轴 + 支撑柱
    p = Part("转向舵机", color=COL["转向舵机"], shine=0.35)
    p.sketch(1).rrect(10, 0, 42, 22, 3).extrude(179, 217)
    p.sketch(1).crect(10, 0, 58, 20).extrude(203, 206)
    p.sketch(1).circle(0, 0, 3).extrude(176, 179)
    s = p.sketch(1)
    for dx in (-25, 45):
        for dz in (-6, 6):
            s.circle(dx, dz, 2.5)
    s.extrude(163, 203)
    p.save(D)

    # 纵臂安装板（纵向摆臂，铰接于车身凹口内侧面）
    p = Part("纵臂安装板", color=COL["纵臂安装板"], shine=0.45)
    p.sketch(1).slot(-80, 0, 80, 0, 80).extrude(155, 163)
    p.sketch(1).circle(0, 0, 16).circle(67.5, 0, 5).cut()
    p.save(D)

    # 摆臂铰座 + 铰轴（铰轴沿 Z）
    p = Part("摆臂铰座", color=COL["摆臂铰座"], shine=0.45)
    p.sketch(1).crect(-125, 0, 30, 104).extrude(140, 150)
    for z0, z1 in ((42, 52), (-52, -42)):
        p.sketch(0).rect(-140, 140, -110, 176).extrude(z0, z1)
    p.save(D)
    p = Part("铰轴", color=COL["铰轴"], shine=0.8)
    p.sketch(0).circle(-117, 159, 6).extrude(-56, 56)
    p.save(D)

    # 减振器（缸体 + 活塞杆 + 下耳）与弹簧（叠环回转体）
    p = Part("减振器", color=COL["减振器"], shine=0.5)
    p.sketch(1).circle(-80, 0, 11).extrude(166, 204)
    p.sketch(1).circle(-80, 0, 5).extrude(204, 226)
    p.sketch(1).circle(-80, 0, 15).extrude(163, 166)
    p.save(D)
    p = Part("减振弹簧", color=COL["减振弹簧"], shine=0.6)
    s = p.sketch(0).cline(-80, 150, -80, 240)
    for k in range(8):
        s.circle(-80 + 16, 170 + 7 * k, 2.6)
    p.revolve()
    p.save(D)
    p = Part("减振器上支座", color=COL["减振器上支座"], shine=0.45)
    p.sketch(1).crect(-102, 0, 76, 50).extrude(226, 234)
    p.save(D)

    # ================= 车身内部（装配坐标） =================
    p = Part("底板", color=COL["底板"], shine=0.3)
    p.sketch(1).poly(cross(LX - 6, LZ - 6, NX - 6, NZ - 6, 8)).extrude(Y0, Y0 + 6)
    p.save(D)
    p = Part("纵向型材", color=COL["纵向型材"], shine=0.6)     # 局部：沿 X，截面中心在原点
    p.sketch(2).crect(0, 0, 30, 30).crect(0, 0, 8, 8).extrude(-400, 400)
    p.save(D)
    p = Part("横向型材", color=COL["横向型材"], shine=0.6)     # 局部：沿 Z
    p.sketch(0).crect(0, 0, 30, 30).crect(0, 0, 8, 8).extrude(-290, 290)
    p.save(D)
    p = Part("竖立柱型材", color=COL["竖立柱型材"], shine=0.6)  # 局部：沿 Y
    p.sketch(1).crect(0, 0, 20, 20).crect(0, 0, 6, 6).extrude(0, 195)
    p.save(D)
    p = Part("中层安装板", color=COL["中层安装板"], shine=0.3)
    p.sketch(1).rrect(0, 0, 620, 180, 10).extrude(255, 261)
    p.save(D)
    p = Part("顶层安装板", color=COL["顶层安装板"], shine=0.3)
    p.sketch(1).poly(cross(LX - 8, LZ - 8, NX - 8, NZ - 8, 8)).extrude(326, 332)
    p.save(D)

    def bx(name, w, d, h, shine=0.35, r=4):
        q = Part(name, color=COL[name], shine=shine)      # 局部：底面中心在原点，w 沿 X，d 沿 Z
        q.sketch(1).rrect(0, 0, w, d, r).extrude(0, h)
        return q

    q = bx("磷酸铁锂电池组", 260, 124, 145)
    q.sketch(1).crect(100, 30, 24, 18).crect(100, -30, 24, 18).extrude(145, 153)
    q.save(D)
    q = bx("工控机", 150, 100, 45, 0.5)
    s = q.sketch(2)
    for k in range(7):
        s.crect(-36 + 12 * k, 22, 6, 28)
    s.cut()
    q.save(D)
    bx("运动控制盒", 120, 70, 35).save(D)
    q = bx("轮毂电机驱动器", 75, 50, 26)
    q.sketch(1).crect(0, 0, 50, 40).extrude(26, 30)
    q.save(D)
    bx("DC-DC电源模块", 70, 40, 25).save(D)
    bx("配电板", 80, 60, 18).save(D)
    bx("IMU惯性单元", 34, 34, 14, 0.6).save(D)

    # ================= 外观件 =================
    # 下壳体：十字形薄壁（四角凹口容纳转向轮组），侧面百叶散热槽
    p = Part("下壳体", color=COL["下壳体"], shine=0.35)
    p.sketch(1).poly(cross(LX, LZ, NX, NZ, 12)).poly(cross(LX - 4, LZ - 4, NX - 4, NZ - 4, 10)).extrude(Y0, Y_SH)
    s = p.sketch(0)
    for k in range(6):
        x = -100 + 40 * k
        s.slot(x, 190, x, 270, 10)
    s.cut()
    p.save(D)

    # 上壳体：圆角箱体（底板悬伸遮盖轮组），顶面外缘倒圆角
    p = Part("上壳体", color=COL["上壳体"], shine=0.75)
    p.sketch(1).rrect(0, 0, 2 * LX, 2 * LZ, RC).rrect(0, 0, 2 * LX - 8, 2 * LZ - 8, RC - 4).extrude(Y_US, Y_TOP - 6)
    p.sketch(1).rrect(0, 0, 2 * LX, 2 * LZ, RC).extrude(Y_US, Y_US + 4)
    p.sketch(1).rrect(0, 0, 2 * LX, 2 * LZ, RC).extrude(Y_TOP - 6, Y_TOP)
    p.fillet([(0, Y_TOP, 0)], 22)
    p.save(D)

    # LED 灯带：上壳体下沿外凸 2 mm 的环带
    p = Part("LED灯带", color=COL["LED灯带"], shine=0.9)
    p.sketch(1).rrect(0, 0, 2 * LX + 4, 2 * LZ + 4, RC + 2).rrect(0, 0, 2 * LX - 8, 2 * LZ - 8, RC - 4).extrude(Y_SH, Y_US)
    p.save(D)

    # 防撞条（局部：贴合面 x=0，向 +X 凸出），警示贴条
    p = Part("防撞条", color=COL["防撞条"], shine=0.15)
    p.sketch(1).rrect(13, 0, 26, 230, 12).extrude(120, 240)
    p.fillet([(26, 180, 0)], 8)
    p.save(D)
    p = Part("警示贴条", color=COL["警示贴条"], shine=0.5)
    s = p.sketch(2)
    for k in range(8):
        z = -84 + 24 * k
        s.poly([(z - 6, 196), (z + 6, 196), (z + 14, 212), (z + 2, 212)])
    s.extrude(26, 27.5)
    p.save(D)
    p = Part("超声波探头", color=COL["超声波探头"], shine=0.7)
    p.sketch(2).circle(0, 0, 13).extrude(0, 4)
    p.sketch(2).circle(0, 0, 10).extrude(4, 7)
    p.save(D)

    p = Part("前视窗", color=COL["前视窗"], shine=1.0)
    p.sketch(2).rrect(0, 0, 320, 56, 14).extrude(0, 3)
    p.save(D)
    p = Part("补光灯", color=COL["补光灯"], shine=1.0)
    p.sketch(2).rrect(0, 0, 70, 30, 8).extrude(0, 4)
    p.sketch(2).circle(-17, 0, 9).circle(17, 0, 9).extrude(4, 6)
    p.save(D)
    p = Part("状态显示屏", color=COL["状态显示屏"], shine=1.0)
    p.sketch(2).rrect(0, 0, 220, 60, 8).extrude(0, 3)
    p.save(D)
    p = Part("充电电极", color=COL["充电电极"], shine=0.9)
    p.sketch(2).crect(-45, 0, 50, 14).crect(45, 0, 50, 14).extrude(0, 4)
    p.save(D)

    # 顶部设备（局部：底面中心在原点）
    p = Part("急停底座", color=COL["急停底座"], shine=0.5)
    p.sketch(1).circle(0, 0, 26).extrude(0, 14)
    p.save(D)
    p = Part("急停开关", color=COL["急停开关"], shine=0.6)
    p.sketch(1).circle(0, 0, 9).extrude(14, 24)
    p.sketch(1).circle(0, 0, 21).extrude(24, 36)
    p.fillet([(0, 36, 0)], 5)
    p.save(D)
    p = Part("天线", color=COL["天线"], shine=0.3)
    p.sketch(1).circle(0, 0, 10).extrude(0, 12)
    p.sketch(1).circle(0, 0, 5).extrude(12, 200)
    p.save(D)
    p = Part("声光报警灯", color=COL["声光报警灯"], shine=0.9)
    p.sketch(1).circle(0, 0, 32).extrude(0, 12)
    p.sketch(0).cline(0, 0, 0, 80).poly([(0, 12), (26, 12), (26, 44), (20, 56), (10, 62), (0, 63)])
    p.revolve()
    p.save(D)
    p = Part("激光雷达底座", color=COL["激光雷达底座"], shine=0.4)
    p.sketch(1).circle(0, 0, 58).extrude(0, 16)
    p.save(D)
    p = Part("三维激光雷达", color=COL["三维激光雷达"], shine=0.6)
    p.sketch(1).circle(0, 0, 52).extrude(16, 46)
    p.sketch(1).circle(0, 0, 49).extrude(46, 78)
    p.sketch(1).circle(0, 0, 52).extrude(78, 96)
    p.fillet([(0, 96, 0)], 6)
    p.save(D)

    # 升降立柱 + 双光谱云台（局部：立柱轴线为 Y，底面在原点）
    p = Part("升降立柱底座", color=COL["升降立柱底座"], shine=0.7)
    p.sketch(1).rrect(0, 0, 140, 140, 24).extrude(0, 70)
    p.fillet([(0, 70, 0)], 12)
    p.save(D)
    p = Part("升降外管", color=COL["升降外管"], shine=0.8)
    p.sketch(1).circle(0, 0, 34).circle(0, 0, 28).extrude(70, 250)
    p.sketch(1).circle(0, 0, 38).circle(0, 0, 28).extrude(244, 256)
    p.save(D)
    p = Part("升降内管", color=COL["升降内管"], shine=0.85)
    p.sketch(1).circle(0, 0, 27).extrude(240, 340)
    p.save(D)
    p = Part("云台座", color=COL["云台座"], shine=0.5)
    p.sketch(1).circle(0, 0, 50).extrude(340, 362)
    p.save(D)
    p = Part("云台叉臂", color=COL["云台叉臂"], shine=0.7)
    p.sketch(1).rrect(0, 0, 70, 200, 20).extrude(362, 372)
    for z0, z1 in ((88, 100), (-100, -88)):
        s = p.sketch(0)
        s.line(-35, 372, 35, 372).line(35, 372, 28, 440).arc3((28, 440), (-28, 440), (0, 468)).line(-28, 440, -35, 372)
        s.extrude(z0, z1)
    p.save(D)
    p = Part("双光谱相机", color=COL["双光谱相机"], shine=0.75)
    p.sketch(2).rrect(0, 440, 170, 84, 16).extrude(-70, 60)
    p.save(D)
    p = Part("相机镜头", color=COL["相机镜头"], shine=1.0)
    p.sketch(2).circle(-40, 440, 20).circle(36, 440, 25).extrude(60, 66)
    p.sketch(2).circle(-40, 440, 13).circle(36, 440, 18).extrude(66, 70)
    p.sketch(2).crect(0, 466, 22, 12).extrude(60, 63)
    p.save(D)
    p = Part("遮阳罩", color=COL["遮阳罩"], shine=0.4)
    p.sketch(1).rrect(10, 0, 170, 186, 14).extrude(482, 487)
    p.save(D)


# ======================================================================
PP = lambda n: os.path.join(D, n + ".SLDPRT")  # noqa: E731
I = np.eye(3)
RAX = rot("x", 90)        # 零件 +Y -> 轮轴 +Z
RAXN = rot("x", -90)      # 零件 +Y -> 轮轴 -Z
RBACK = rot("y", 180)     # 绕竖直轴 180°

# 轮组零件表：(零件, R, t, 类别)  类别 wheel=随车轮转动+转向；steer=随转向；fixed=固定于车身
MODULE = [
    ("实心轮胎", RAX, (0, 0, 0), "wheel"),
    ("轮毂电机", RAX, (0, 0, 0), "wheel"),
    ("轮毂端盖", RAX, (0, 0, 33), "wheel"),
    ("轮毂端盖", RAXN, (0, 0, -33), "wheel"),
    ("U形叉架", I, (0, 0, 0), "steer"),
    ("主销", I, (0, 0, 0), "steer"),
    ("转向大齿轮", I, (0, 0, 0), "steer"),
    ("转向轴承座", I, (0, 0, 0), "fixed"),
    ("纵臂安装板", I, (0, 0, 0), "fixed"),
    ("转向小齿轮", I, (67.5, 0, 0), "fixed"),
    ("转向舵机", I, (67.5, 0, 0), "fixed"),
    ("摆臂铰座", I, (0, 0, 0), "fixed"),
    ("铰轴", I, (0, 0, 0), "fixed"),
    ("减振器", I, (0, 0, 0), "fixed"),
    ("减振弹簧", I, (0, 0, 0), "fixed"),
    ("减振器上支座", I, (0, 0, 0), "fixed"),
]
# 轮号：1 左前 2 右前 3 左后 4 右后（Z 向右 → 左侧 z<0）
CORNERS = {1: (A, -B), 2: (A, B), 3: (-A, -B), 4: (-A, B)}
MOD_ASM = os.path.join(D, "转向驱动轮组.SLDASM")


def build_module_asm():
    a = Asm()
    for name, R, t, _ in MODULE:
        a.add(PP(name), R, t)
    a.save(MOD_ASM)
    sw.CloseAllDocuments(True)


DRY = "--stl" in sys.argv     # 只导出缺失的 STL 与清单，不重建装配


class _NullAsm:
    def add(self, *a, **k):
        pass


class Builder:
    """同时生成 SolidWorks 装配与 MATLAB 装配清单"""

    def __init__(self, shell=True, top=True, steer=None, dry=False):
        self.a = _NullAsm() if (DRY or dry) else Asm()
        self.items = []
        self.shell, self.top = shell, top
        self.steer = steer           # None：轮组以子装配体插入（δ=0）；dict{i: δ°}：展开并转向

    def add(self, name, R=I, t=(0, 0, 0), group="body", sw_add=True):
        if sw_add:
            self.a.add(PP(name), R, t)
        self.items.append(dict(part=name, R=np.asarray(R).tolist(), t=list(map(float, t)), group=group))

    def module(self, i):
        x, z = CORNERS[i]
        Rm = I if x > 0 else RBACK
        tm = np.array([x, R_W, z])
        d = 0.0 if self.steer is None else self.steer.get(i, 0.0)
        Rs = rot("y", d)             # 绕主销转向 δ（俯视逆时针为正：Y 向上）
        if self.steer is None:
            self.a.add(MOD_ASM, Rm, tm)
        for name, R, t, kind in MODULE:
            R, t = np.asarray(R, float), np.asarray(t, float)
            if kind in ("wheel", "steer"):
                Rw, tw = Rm @ Rs @ R, Rm @ (Rs @ t) + tm
                grp = "%s%d" % (kind, i)
            else:
                Rw, tw = Rm @ R, Rm @ t + tm
                grp = "body"
            self.add(name, Rw, tw, grp, sw_add=self.steer is not None)

    def build(self):
        for i in (1, 2, 3, 4):
            self.module(i)
        # 车架与内部设备
        self.add("底板")
        for z in (-80, 80):
            self.add("纵向型材", I, (0, Y0 + 6 + 15, z))
        for x in (-150, 150):
            self.add("横向型材", I, (x, Y0 + 6 + 15, 0))
        for x in (-280, 280):
            for z in (-70, 70):
                self.add("竖立柱型材", I, (x, Y0 + 36, z))
        self.add("中层安装板")
        if self.top:                 # 内部布置图去掉顶层板，露出中层设备
            self.add("顶层安装板")
        self.add("磷酸铁锂电池组", I, (0, Y0 + 6, 0))
        y2 = 261
        self.add("工控机", I, (140, y2, -40))
        self.add("运动控制盒", I, (140, y2, 50))
        for x in (-130, -225):
            for z in (-45, 45):
                self.add("轮毂电机驱动器", I, (x, y2, z))
        self.add("DC-DC电源模块", I, (25, y2, -50))
        self.add("配电板", I, (25, y2, 45))
        self.add("IMU惯性单元", I, (-10, y2, 0))
        if self.shell:
            self.add("下壳体")
            self.add("上壳体")
            self.add("LED灯带")
            for sx in (1, -1):
                Rb = I if sx > 0 else RBACK
                self.add("防撞条", Rb, (sx * LX, 0, 0))
                self.add("警示贴条", Rb, (sx * LX, 0, 0))
                for z in (-55, 55):
                    self.add("超声波探头", Rb, (sx * (LX + 26), 158, z))
            self.add("前视窗", I, (LX, 440, 0))
            for z in (-205, 205):
                self.add("补光灯", I, (LX, 440, z))
            self.add("状态显示屏", RBACK, (-LX, 445, 0))
            self.add("充电电极", RBACK, (-LX, 108, 0))
        if self.top:
            self.add("激光雷达底座", I, (270, Y_TOP, 0))
            self.add("三维激光雷达", I, (270, Y_TOP, 0))
            xm = -245
            for n in ("升降立柱底座", "升降外管", "升降内管", "云台座", "云台叉臂", "双光谱相机", "相机镜头", "遮阳罩"):
                self.add(n, I, (xm, Y_TOP, 0))
            for z in (-205, 205):
                self.add("急停底座", I, (-345, Y_TOP, z))
                self.add("急停开关", I, (-345, Y_TOP, z))
            for z in (-120, 120):
                self.add("天线", I, (-150, Y_TOP, z))
            self.add("声光报警灯", I, (-355, Y_TOP, 0))
        return self


def finish(b, path):
    """保存后切换等轴测、缩放到合适大小再保存一次（资源管理器缩略图完整）"""
    b.a.save(path)
    m = b.a.m
    m.ShowNamedView2("", 7)
    F(m).ViewZoomtofit2()
    m.GraphicsRedraw2()
    m.SaveAs3(path, 0, 1)
    print("saved", path)
    sw.CloseAllDocuments(True)


if __name__ == "__main__":
    sw.CloseAllDocuments(True)
    if DRY:
        items = Builder().build().items
    else:
        if "--asm" not in sys.argv:
            build_parts()
        ONLY = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
        ONLY = ONLY[0].split(",") if ONLY else ["full", "inner", "show"]
        build_module_asm()
        items = Builder(dry=True).build().items
        if "full" in ONLY:
            full = Builder().build()
            finish(full, os.path.join(HERE, "4WS巡检机器人_整机.SLDASM"))
            items = full.items
        if "inner" in ONLY:
            inner = Builder(shell=False, top=False).build()
            finish(inner, os.path.join(HERE, "4WS巡检机器人_内部布置.SLDASM"))
        if "show" in ONLY:
            # 转向展示：反相转向（前 +20°、后 −20°），用于整机轴测插图
            show = Builder(steer={1: 20, 2: 20, 3: -20, 4: -20}).build()
            finish(show, os.path.join(HERE, "4WS巡检机器人_转向展示.SLDASM"))

    names = sorted({it["part"] for it in items})
    if "--nostl" not in sys.argv:
        for n in names:
            if DRY and os.path.exists(os.path.join(STL, n + ".stl")):
                continue
            err = export_stl(PP(n), os.path.join(STL, n + ".stl"))
            assert err == 0, (n, err)
    pivots = {str(i): [CORNERS[i][0], R_W, CORNERS[i][1]] for i in CORNERS}
    json.dump(dict(units="mm", frame="X forward, Y up, Z right", a=A, b=B, r=R_W, pivots=pivots,
                   colors={n: COL[n] for n in names}, items=items),
              open(os.path.join(STL, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("part types", len(names), "instances", len(items))
