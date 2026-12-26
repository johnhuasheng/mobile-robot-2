# -*- coding: utf-8 -*-
"""四麦克纳姆轮全向移动机器人（全封闭工业 AMR 造型）SolidWorks 参数化建模
沿用 build_robot.py 的内部结构零件（车轮、电机、支架、车架、电气件），新增外观件：
下壳体、上壳体、LED 灯带、防撞条、护角、传感器视窗、深度相机、举升托盘、状态屏、充电电极、载荷纸箱。
装配坐标：X 前进方向，Y 竖直向上，Z 向右；轮心 (±160, 50, ±140)，a=160 mm，b=140 mm，r=50 mm。
输出：
  四麦克纳姆轮全向移动机器人_AMR.SLDASM   整机（含载荷）
  四麦克纳姆轮全向移动机器人_内部布置.SLDASM  隐去外壳的内部布置
  STL/*.stl + STL/manifest.json           供 MATLAB/Simscape 使用的几何与装配位姿
运行：python build_amr.py [--asm]   （--asm 跳过零件建模，仅重新装配与导出）
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swlib import Asm, Part, export_stl, rot, sw  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "零件")
STL = os.path.join(HERE, "STL")
os.makedirs(STL, exist_ok=True)
sw.CloseAllDocuments(True)

A, B, R_W = 160.0, 140.0, 50.0
L_OUT, W_OUT, R_C = 580.0, 400.0, 60.0      # 下壳体外廓（长、宽、圆角）
Y_SKIRT, Y_LED, Y_SHELL, Y_LID = 25.0, 100.0, 104.0, 212.0
ARCH_R = 61.0                                 # 轮拱半径

# ---------------- 颜色（与零件外观一致，供 MATLAB 着色） ----------------
COL = {
    "辊子": (0.12, 0.12, 0.12), "轮毂": (0.80, 0.80, 0.83), "直流减速电机": (0.22, 0.22, 0.24),
    "电机支架_前": (0.55, 0.55, 0.58), "电机支架_后": (0.55, 0.55, 0.58), "铝型材2020_400": (0.78, 0.78, 0.80),
    "铝型材2020_160": (0.78, 0.78, 0.80), "摆臂": (0.45, 0.45, 0.48), "摆臂铰轴": (0.85, 0.85, 0.85),
    "中层安装板": (0.20, 0.20, 0.22), "激光雷达": (0.15, 0.15, 0.17), "上位机_树莓派4B": (0.75, 0.10, 0.15),
    "下位机控制盒": (0.92, 0.92, 0.92), "锂电池组_6S": (0.10, 0.30, 0.65), "电机驱动板": (0.05, 0.45, 0.20),
    "DC-DC降压模块": (0.25, 0.25, 0.28), "超声波传感器": (0.05, 0.35, 0.60), "急停开关": (0.85, 0.10, 0.10),
    "下壳体": (0.19, 0.20, 0.22), "上壳体": (0.94, 0.95, 0.96), "LED灯带": (0.00, 0.80, 1.00),
    "防撞条": (0.07, 0.07, 0.08), "护角": (0.95, 0.42, 0.10), "传感器视窗": (0.03, 0.04, 0.06),
    "深度相机": (0.08, 0.08, 0.09), "举升托盘": (0.24, 0.25, 0.27), "举升机构": (0.62, 0.63, 0.66),
    "状态屏": (0.02, 0.10, 0.16), "充电电极": (0.85, 0.55, 0.25), "载荷纸箱": (0.74, 0.56, 0.36),
    "封箱胶带": (0.82, 0.70, 0.48),
}


def build_parts():
    # 1 下壳体：圆角矩形薄壁框 + 底板，侧面开轮拱
    p = Part("下壳体", color=COL["下壳体"], shine=0.35)
    p.sketch(1).rrect(0, 0, L_OUT, W_OUT, R_C).rrect(0, 0, L_OUT - 8, W_OUT - 8, R_C - 4).extrude(Y_SKIRT, Y_LED)
    p.sketch(0).circle(A, R_W, ARCH_R).circle(-A, R_W, ARCH_R).cutmid()      # 侧壁轮拱
    p.sketch(1).rrect(0, 0, L_OUT - 4, W_OUT - 4, R_C - 2).extrude(Y_SKIRT, Y_SKIRT + 4)   # 底板
    sk = p.sketch(1)                                                           # 底板轮井
    for sx in (1, -1):
        for sz in (1, -1):
            z1, z2 = sorted((sz * (B - 38), sz * 215))
            sk.rect(sx * A - 55, z1, sx * A + 55, z2)
    sk.cutmid(70)
    p.save(D)

    # 2 LED 灯带：凸出外壳 2 mm 的环形发光带
    p = Part("LED灯带", color=COL["LED灯带"], shine=0.9)
    p.sketch(1).rrect(0, 0, L_OUT + 4, W_OUT + 4, R_C + 2).rrect(0, 0, L_OUT - 8, W_OUT - 8, R_C - 4).extrude(Y_LED, Y_SHELL)
    p.sketch(0).circle(A, R_W, ARCH_R).circle(-A, R_W, ARCH_R).cutmid()
    p.save(D)

    # 3 上壳体：薄壁框 + 顶盖，顶面外缘倒圆角；前后开传感器视窗，侧面轮拱顶部让位
    p = Part("上壳体", color=COL["上壳体"], shine=0.75)
    lo, wo, ro = L_OUT - 8, W_OUT - 8, R_C - 4
    p.sketch(1).rrect(0, 0, lo, wo, ro).rrect(0, 0, lo - 6, wo - 6, ro - 3).extrude(Y_SHELL, Y_LID)
    p.sketch(1).rrect(0, 0, lo, wo, ro).extrude(Y_LID, Y_LID + 4)
    p.fillet([(0, Y_LID + 4, 0)], 16)
    # 前视窗：右视面(X=0)草图，沿 +X 单向切除至前壁
    p.sketch(2).rrect(0, 162, 300, 44, 10)
    sk = p._close_sketch()
    f = None
    for flip in (False, True):
        sk.Select2(False, 0)
        f = p.fm.FeatureCut4(True, flip, False, 0, 0, 0.32, 0.01, False, False, False, False, 0.0, 0.0,
                             False, False, False, False, False, True, True, True, True, False, 0, 0.0, False, False)
        if f is not None:
            break
    assert f is not None, "window cut"
    p.sketch(0).circle(A, R_W, ARCH_R).circle(-A, R_W, ARCH_R).cutmid()
    p.save(D)

    # 4 传感器视窗（深色玻璃），厚 3 mm，法向沿 X
    p = Part("传感器视窗", color=COL["传感器视窗"], shine=1.0)
    p.sketch(2).rrect(0, 0, 300, 44, 10).extrude(0, 3)
    p.save(D)

    # 5 防撞条（前后，黑色橡胶）：上视草图圆角条
    p = Part("防撞条", color=COL["防撞条"], shine=0.15)
    p.sketch(1).rrect(0, 0, 26, 330, 12).extrude(0, 50)
    p.fillet([(13, 25, 0)], 6)
    p.save(D)

    # 6 护角（橙色，四角立柱）
    p = Part("护角", color=COL["护角"], shine=0.4)
    p.cyl(0, 0, 17, 0, 52)
    p.save(D)

    # 7 深度相机：机身 + 双目镜头（镜头沿 +X）
    p = Part("深度相机", color=COL["深度相机"], shine=0.8)
    p.sketch(2).rrect(0, 0, 100, 24, 8).extrude(-14, 0)
    p.sketch(2).circle(-30, 0, 6).circle(30, 0, 6).circle(0, 0, 4).extrude(0, 3)
    p.save(D)

    # 8 举升机构（立柱环）与举升托盘
    p = Part("举升机构", color=COL["举升机构"], shine=0.85)
    p.sketch(1).circle(0, 0, 150).circle(0, 0, 138).extrude(0, 8)
    p.save(D)
    p = Part("举升托盘", color=COL["举升托盘"], shine=0.3)
    p.sketch(1).rrect(0, 0, 470, 336, 30).extrude(0, 12)
    p.fillet([(0, 12, 0)], 4)
    s = p.sketch(1)                                              # 防滑凸条：6 条
    for k in range(6):
        z = -125 + 50 * k
        s.slot(-195, z, 195, z, 8)
    s.extrude(12, 13.5)
    p.save(D)

    # 9 状态屏（后部，法向 -X）：外框 + 屏幕
    p = Part("状态屏", color=COL["状态屏"], shine=1.0)
    p.sketch(2).rrect(0, 0, 150, 44, 6).extrude(0, 2)
    p.save(D)

    # 10 充电电极（后防撞条下方，一对铜片）
    p = Part("充电电极", color=COL["充电电极"], shine=0.9)
    p.sketch(2).rect(-60, -6, -20, 6).rect(20, -6, 60, 6).extrude(0, 3)
    p.save(D)

    # 11 载荷纸箱与封箱胶带
    p = Part("载荷纸箱", color=COL["载荷纸箱"], shine=0.05)
    p.sketch(1).rect(-170, -125, 170, 125).extrude(0, 170)
    p.save(D)
    p = Part("封箱胶带", color=COL["封箱胶带"], shine=0.5)
    p.sketch(1).rect(-171, -24, 171, 24).extrude(169.5, 170.6)
    p.sketch(0).rect(170, 95, 171, 170.6).extrude(-24, 24)
    p.sketch(0).rect(-171, 95, -170, 170.6).extrude(-24, 24)
    p.save(D)


if "--asm" not in sys.argv:
    build_parts()

PP = lambda n: os.path.join(D, n + ".SLDPRT")  # noqa: E731
I = np.eye(3)
FLIP = rot("y", 180)       # 局部 +Z -> 世界 -Z
RX = rot("y", 90)          # 局部 +Z -> 世界 +X
RUP = rot("x", -90)        # 局部 +Z -> 世界 +Y
RBACK = rot("y", 180)      # 局部 +X -> 世界 -X（右视草图件朝后）


class Builder:
    """同时生成 SolidWorks 装配与 MATLAB 用的装配清单"""

    def __init__(self, shell=True, payload=True):
        self.a = Asm()
        self.items = []
        self.shell, self.payload = shell, payload

    def add(self, name, R=I, t=(0, 0, 0), group="body", path=None):
        self.a.add(path or PP(name), R, t)
        self.items.append(dict(part=name, R=np.asarray(R).tolist(), t=list(map(float, t)), group=group))

    def wheel(self, hand, R, t, group):
        path = os.path.join(D, "麦克纳姆轮_%s.SLDASM" % hand)
        self.a.add(path, R, t)
        R, t = np.asarray(R, float), np.asarray(t, float)
        # 展开子装配：轮毂 + 9 个 45° 辊子（与 build_robot.wheel 相同）
        self.items.append(dict(part="轮毂", R=R.tolist(), t=t.tolist(), group=group))
        sgn = +1 if hand == "A" else -1
        for k in range(9):
            ph = math.radians(40 * k)
            r_ = np.array([math.cos(ph), math.sin(ph), 0])
            t_ = np.array([-math.sin(ph), math.cos(ph), 0])
            u = (t_ + sgn * np.array([0, 0, 1])) / math.sqrt(2)
            Rr = np.column_stack([u, r_, np.cross(u, r_)])
            self.items.append(dict(part="辊子", R=(R @ Rr).tolist(), t=(R @ (40.0 * r_) + t).tolist(), group=group))

    def build(self):
        k = 0
        for sx in (+1, -1):
            for sz in (+1, -1):
                k += 1
                x, zc = sx * A, sz * B
                Rz = I if sz > 0 else FLIP
                hand = "A" if sx * sz > 0 else "B"
                # 轮号：1 左前 2 右前 3 左后 4 右后（Z 向右）
                no = {(1, -1): 1, (1, 1): 2, (-1, -1): 3, (-1, 1): 4}[(sx, sz)]
                self.wheel(hand, Rz, (x, R_W, zc), "wheel%d" % no)
                self.add("直流减速电机", Rz, (x, R_W, sz * 101))
                self.add("电机支架_前" if sx > 0 else "电机支架_后", FLIP if sz > 0 else I, (x, R_W, sz * 105))
        # 车架与后摆臂
        for sz in (+1, -1):
            self.add("铝型材2020_400", RX, (0, 110, sz * 90))
        for x in (190, 0, -185):
            self.add("铝型材2020_160", I, (x, 110, 0))
        self.add("摆臂", I, (-A, 91, 0))
        self.add("摆臂铰轴", RX, (-A, 100, 0))
        # 设备层（单层布置于中层安装板）
        self.add("中层安装板", RUP, (0, 120, 0))
        self.add("锂电池组_6S", RUP, (-40, 123, 0))
        self.add("下位机控制盒", RUP, (95, 123, -55))
        self.add("上位机_树莓派4B", RUP, (95, 123, 55))
        self.add("DC-DC降压模块", RUP, (-160, 123, 0))
        for x in (150, -150):
            for z in (-85, 85):
                self.add("电机驱动板", RUP, (x - 10 * np.sign(x), 123, z))
        self.add("激光雷达", RUP, (228, 123, 0))
        if self.shell:
            self.add("下壳体")
            self.add("LED灯带")
            self.add("上壳体")
            self.add("传感器视窗", I, (284, 162, 0))
            self.add("深度相机", I, (300, 196, 0))
            for sx in (+1, -1):
                self.add("防撞条", I if sx > 0 else RBACK, (sx * 289, 38, 0))
                for sz in (+1, -1):
                    c = R_C * math.sqrt(0.5)
                    self.add("护角", RUP, (sx * (L_OUT / 2 - R_C + c), 38, sz * (W_OUT / 2 - R_C + c)))
            # 前向超声波（探头穿出防撞条）
            for z in (-110, 110):
                self.add("超声波传感器", RX, (300, 66, z))
            self.add("状态屏", RBACK, (-287, 160, 0))
            self.add("充电电极", RBACK, (-302, 48, 0))
            self.add("急停开关", rot("y", -90), (-287, 160, 140))
            self.add("举升机构", I, (0, Y_LID + 4, 0))
            self.add("举升托盘", I, (0, Y_LID + 12, 0))
        if self.payload:
            yb = Y_LID + 24
            self.add("载荷纸箱", I, (0, yb, 0), group="payload")
            self.add("封箱胶带", I, (0, yb, 0), group="payload")
        return self


full = Builder(shell=True, payload=True).build()
out = full.a.save(os.path.join(HERE, "四麦克纳姆轮全向移动机器人_AMR.SLDASM"))
print("saved", out)
items = full.items
sw.CloseAllDocuments(True)
inner = Builder(shell=False, payload=False).build()
print("saved", inner.a.save(os.path.join(HERE, "四麦克纳姆轮全向移动机器人_内部布置.SLDASM")))
sw.CloseAllDocuments(True)

# ---------------- STL 与装配清单 ----------------
names = sorted({it["part"] for it in items})
for n in names:
    err = export_stl(PP(n), os.path.join(STL, n + ".stl"))
    assert err == 0, (n, err)
json.dump(dict(units="mm", frame="X forward, Y up, Z right", a=A, b=B, r=R_W,
               colors={n: COL[n] for n in names}, items=items),
          open(os.path.join(STL, "manifest.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("stl", len(names), "items", len(items))
