# -*- coding: utf-8 -*-
"""SolidWorks AMR 渲染图 -> 论文插图
图1 fig_robot3d.png ：整机轴测图 + 部件序号
图2 fig_sw_views.png：(a) 侧视图与主要尺寸  (b) 内部布置（隐去外壳）  (c) 麦克纳姆轮子装配体
用法：python make_amr_fig.py <渲染图目录>
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

SRC = sys.argv[1]
OUT = "C:/Users/HJK/Desktop/222/figures/"
plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"], "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman", "mathtext.it": "Times New Roman:italic",
    "font.size": 7, "axes.unicode_minus": False,
})


def load(name):
    return np.asarray(Image.open(SRC + "/" + name).convert("RGB"))


def crop(a, pad=8, thr=245):
    ys, xs = np.where((a < thr).any(axis=2))
    return a[max(ys.min() - pad, 0):ys.max() + pad, max(xs.min() - pad, 0):xs.max() + pad], xs.min() - pad, ys.min() - pad


def tag(ax, p, tpos, n, side):
    ax.plot([p[0], tpos[0]], [p[1], tpos[1]], color="k", lw=0.35)
    ax.plot(*p, "o", ms=1.4, color="k")
    ha = {"l": "right", "r": "left", "b": "center"}[side]
    dx = {"l": -8, "r": 8, "b": 0}[side]
    dy = 10 if side == "b" else 0
    ax.text(tpos[0] + dx, tpos[1] + dy, str(n), fontsize=7, ha=ha, va="top" if side == "b" else "center")


# ---------------- 图1：整机轴测图 ----------------
img = load("iso.png")
TAGS = [  # (指向点, 文字位置, 侧)
    ((600, 450), (250, 330), "l"),    # 1 载荷
    ((452, 588), (250, 465), "l"),    # 2 载物托盘
    ((330, 582), (250, 590), "l"),    # 3 急停开关
    ((328, 738), (250, 720), "l"),    # 4 护角
    ((380, 735), (250, 850), "l"),    # 5 LED 灯带
    ((455, 835), (250, 975), "l"),    # 6 麦克纳姆轮
    ((610, 945), (610, 1160), "b"),   # 7 下壳体
    ((1060, 985), (1330, 1090), "r"),  # 8 防撞条
    ((1195, 893), (1330, 960), "r"),  # 9 超声波传感器
    ((1150, 772), (1330, 830), "r"),  # 10 前视窗（激光雷达）
    ((1075, 822), (1330, 700), "r"),  # 11 深度相机
    ((1150, 690), (1330, 570), "r"),  # 12 上壳体
]
fig = plt.figure(figsize=(7.0 / 2.54, 7.0 / 2.54 * 900 / 1170))
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(img)
for i, (p, tp, s) in enumerate(TAGS, 1):
    tag(ax, p, tp, i, s)
ax.set_xlim(200, 1370)
ax.set_ylim(1200, 300 - 70)
ax.axis("off")
fig.savefig(OUT + "fig_robot3d.png", dpi=600)
plt.close(fig)

# ---------------- 图2：侧视图 + 内部布置 + 麦轮 ----------------
side = load("front.png")
K, X0, Y0 = 2.071, 790.7, 1065.0          # 像素/mm、x=0 像素列、地面像素行（由 LED 带与载荷顶面标定）
X = lambda xm: X0 + K * xm
Y = lambda ym: Y0 - K * ym
inner, _, _ = crop(load("inner.png"))
wheel, _, _ = crop(load("wheel.png"))

fig = plt.figure(figsize=(8.0 / 2.54, 6.4 / 2.54))
a1 = fig.add_axes([0.02, 0.43, 0.96, 0.57])
a1.imshow(side)
kw = dict(arrowstyle="<|-|>", lw=0.45, color="k", mutation_scale=4, shrinkA=0, shrinkB=0)


def hdim(x1, x2, y, txt, ext_from):
    a1.annotate("", (X(x1), y), (X(x2), y), arrowprops=kw)
    a1.text((X(x1) + X(x2)) / 2, y - 8, txt, ha="center", va="bottom", fontsize=6.5)
    for xm, y0 in zip((x1, x2), ext_from):
        a1.plot([X(xm)] * 2, [y0, y + 10], color="k", lw=0.3)


def vdim(y1, y2, x, txt, ext_from):
    a1.annotate("", (x, Y(y1)), (x, Y(y2)), arrowprops=kw)
    a1.text(x + 10, (Y(y1) + Y(y2)) / 2, txt, ha="left", va="center", fontsize=6.5, rotation=90)
    for ym, x0 in zip((y1, y2), ext_from):
        a1.plot([x0, x + 10], [Y(ym)] * 2, color="k", lw=0.3)


hdim(-302, 302, Y(0) + 125, "604", (Y(25), Y(25)))
hdim(-160, 160, Y(0) + 55, "320", (Y(50), Y(50)))
vdim(0, 236, X(345), "236", (X(240), X(290)))
vdim(0, 406, X(400), "406", (X(240), X(170)))
a1.plot([X(-160)] * 2, [Y(50), Y(0) + 65], color="k", lw=0.3, ls=(0, (6, 4)))
a1.plot([X(160)] * 2, [Y(50), Y(0) + 65], color="k", lw=0.3, ls=(0, (6, 4)))
a1.set_xlim(X(-335), X(440))
a1.set_ylim(Y(0) + 140, Y(415))
a1.axis("off")
a1.text(X(-335), Y(400), "(a)", fontsize=7, ha="left", va="top")

a2 = fig.add_axes([0.0, 0.0, 0.62, 0.42])
a2.imshow(inner)
a2.axis("off")
a2.text(0, 0, "(b)", fontsize=7, ha="left", va="top", transform=a2.transAxes)
a3 = fig.add_axes([0.66, 0.02, 0.32, 0.38])
a3.imshow(wheel)
a3.axis("off")
a3.text(0, 1.04, "(c)", fontsize=7, ha="left", va="top", transform=a3.transAxes)
fig.savefig(OUT + "fig_sw_views.png", dpi=600, bbox_inches="tight", pad_inches=0.02)
plt.close(fig)
print("ok", inner.shape, wheel.shape)
