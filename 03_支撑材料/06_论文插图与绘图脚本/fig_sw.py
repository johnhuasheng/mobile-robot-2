# -*- coding: utf-8 -*-
"""SolidWorks 渲染图 + 引线标注 / 尺寸标注
fig_robot_iso.png ：整机轴测图（反相转向 20°）与部件引线
fig_sw_views.png  ：(a) 侧视图与主要尺寸 (b) 内部布置 (c) 转向驱动轮组
引线目标点由 STL 清单按渲染视角投影得到（iso 视向 (1,1,1)，投影比例由图像外廓拟合）。"""
import json
import os
import struct

import numpy as np
from PIL import Image

from figstyle import CM, SW, ZH, plt, save

R = os.path.join(SW, "渲染")
man = json.load(open(os.path.join(SW, "STL", "manifest.json"), encoding="utf-8"))
_cache = {}


def stl(n):
    if n not in _cache:
        b = open(os.path.join(SW, "STL", n + ".stl"), "rb").read()
        if b[:5] == b"solid" and b"facet" in b[:300]:
            v = [list(map(float, ln.split()[1:4])) for ln in b.decode().splitlines() if ln.strip().startswith("vertex")]
            _cache[n] = np.array(v)
        else:
            k = struct.unpack("<I", b[80:84])[0]
            a = np.frombuffer(b[84:84 + k * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
            _cache[n] = a["v"].reshape(-1, 3).astype(float)
    return _cache[n]


def world(items):
    return np.vstack([stl(it["part"]) @ np.array(it["R"]).T + np.array(it["t"]) for it in items])


def iso(P):
    return np.c_[(P[:, 0] - P[:, 2]) / 2 ** 0.5, (-P[:, 0] + 2 * P[:, 1] - P[:, 2]) / 6 ** 0.5]


def fit(img, P, thr=200):
    """由图像外廓（不含地面阴影的左右与上边界）拟合 iso 投影：px = cx + s·u，py = cy − s·v"""
    a = np.asarray(Image.open(img).convert("L")).astype(int)
    ys, xs = np.where(a < thr)
    Q = iso(P)
    s = (xs.max() - xs.min()) / np.ptp(Q[:, 0])
    cx = xs.min() - s * Q[:, 0].min()
    cy = ys.min() + s * Q[:, 1].max()
    return lambda X: np.c_[cx + s * iso(X)[:, 0], cy - s * iso(X)[:, 1]]


def anchor(items, f, pick="near", frac=0.25, off=(0, 0, 0)):
    """部件可见区域的代表点：取朝向相机（X+Y+Z 大）的顶点子集，投影后取中位数"""
    if pick == "near":
        items = [max(items, key=lambda it: sum(it["t"]))]
    P = world(items) + np.array(off)
    d = P.sum(1)
    k = d >= np.quantile(d, 1 - frac)
    return np.median(f(P[k]), axis=0)


def crop(img, thr=245, pad=20):
    a = np.asarray(Image.open(img).convert("RGB"))
    m = (a < thr).any(2)
    ys, xs = np.where(m)
    x0, y0 = max(xs.min() - pad, 0), max(ys.min() - pad, 0)
    return a[y0:ys.max() + pad, x0:xs.max() + pad], np.array([x0, y0])


def callouts(ax, img, pts, gap_px, lx, rx, fs=6, ymin=None, ymax=None, num=False):
    """pts: [(文字, (x, y))]；左半部的目标引到左侧 lx，右半部引到右侧 rx，按 y 排序并保证最小间距"""
    h, w = img.shape[:2]
    ymin = 0.03 * h if ymin is None else ymin
    ymax = 0.97 * h if ymax is None else ymax
    isR = lambda p: p[0] in FORCE_R or (p[0] not in FORCE_L and p[1][0] >= w / 2)
    for side, sel in (("L", [p for p in pts if not isR(p)]), ("R", [p for p in pts if isR(p)])):
        sel = sorted(sel, key=lambda p: p[1][1])
        ys = [min(max(p[1][1], ymin), ymax) for p in sel]
        for i in range(1, len(ys)):
            ys[i] = max(ys[i], ys[i - 1] + gap_px)
        over = ys[-1] - ymax if ys else 0
        if over > 0:
            ys = [y - over for y in ys]
            for i in range(len(ys) - 2, -1, -1):
                ys[i] = min(ys[i], ys[i + 1] - gap_px)
        for (txt, (x, y)), yl in zip(sel, ys):
            xl = lx if side == "L" else rx
            ax.plot([xl, x], [yl, y], color="k", lw=0.35)
            ax.plot([x], [y], "o", ms=1.4, color="k", mec="w", mew=0.25)
            ax.text(xl + (-12 if side == "L" else 12), yl, txt, ha="right" if side == "L" else "left",
                    va="center", fontsize=fs, **ZH)


FORCE_R, FORCE_L = {"天线"}, set()
SHELL = {"下壳体", "上壳体", "LED灯带", "防撞条", "警示贴条", "超声波探头", "前视窗", "补光灯", "状态显示屏", "充电电极"}
TOP = {"激光雷达底座", "三维激光雷达", "升降立柱底座", "升降外管", "升降内管", "云台座", "云台叉臂", "双光谱相机",
       "相机镜头", "遮阳罩", "急停底座", "急停开关", "天线", "声光报警灯"}
items = man["items"]
by = lambda n: [it for it in items if it["part"] == n]

# =============== 图 1：整机轴测 ===============
img_f = os.path.join(R, "iso_steer.png")
f = fit(img_f, world(items))
A, o = crop(img_f)
P1 = [
    ("双光谱相机", anchor(by("双光谱相机"), f)),
    ("升降立柱", anchor(by("升降外管"), f, frac=0.5)),
    ("声光报警灯", anchor(by("声光报警灯"), f)),
    ("急停开关", anchor(by("急停开关"), f)),
    ("天线", f(np.array([[-150, 640, -118]]))[0]),
    ("三维激光雷达", anchor(by("三维激光雷达"), f, frac=0.5)),
    ("上壳体", f(np.array([[-120, 430, 300]]))[0]),
    ("前视窗", f(np.array([[413, 440, -60]]))[0]),
    ("补光灯", anchor([it for it in by("补光灯") if it["t"][2] < 0], f, pick="all")),
    ("超声波探头", anchor([it for it in by("超声波探头") if it["t"][0] > 0 and it["t"][2] > 0], f, pick="all")),
    ("防撞条", f(np.array([[436, 200, -95]]))[0]),
    ("下壳体", f(np.array([[-60, 210, 300]]))[0]),
    ("转向驱动轮组", f(np.array([[290, 60, 262]]))[0]),
]
P1 = [(t, p - o) for t, p in P1 if p is not None]
h, w = A.shape[:2]
padx = 0.42 * w
W = 8.3
H = W * 1.02 * h / (w + 2 * padx)
fig = plt.figure(figsize=(W * CM, H * CM))
ax = fig.add_axes([0, 0, 1, 1])
ax.imshow(A)
ax.set_xlim(-padx, w + padx)
ax.set_ylim(h * 1.01, -0.01 * h)
ax.set_aspect("equal", adjustable="box")
ax.axis("off")
callouts(ax, A, P1, gap_px=0.075 * h, lx=-0.04 * w, rx=1.04 * w, fs=6.5)
save(fig, "fig_robot_iso.png")

# =============== 图 2：侧视尺寸 + 内部布置 + 轮组（编号引线，图注给出编号说明） ===============
img_s = os.path.join(R, "front_full.png")
S, os_ = crop(img_s, pad=6)
a = np.asarray(Image.open(img_s).convert("L")).astype(int)
ys, xs = np.where(a < 235)
sc = (xs.max() - xs.min()) / 886.0                     # px/mm
X2p = lambda X: xs.min() + (X + 443) * sc - os_[0]
Y2p = lambda Y: ys.max() - Y * sc - os_[1]

img_i = os.path.join(R, "iso_inner.png")
inner_items = [it for it in items if it["part"] not in SHELL | TOP | {"顶层安装板"}]
fi = fit(img_i, world(inner_items))
B_, ob = crop(img_i)
fp = lambda *X: fi(np.array([X]))[0] - ob
KEY_B = ["电池组", "工控机", "运动控制盒", "电机驱动器", "DC-DC模块", "配电板", "IMU", "中层安装板", "铝型材车架", "底板"]
P2 = [fp(-60, 180, 62), fp(140, 306, -40), fp(140, 296, 50), fp(-180, 291, 30), fp(25, 286, -50),
      fp(25, 279, 45), fp(-10, 275, 0), fp(250, 261, 60), fp(100, 101, 200), fp(0, 120, 280)]

img_m = os.path.join(R, "iso_module.png")
mod_items = [dict(part=it["part"], R=it["R"], t=(np.array(it["t"]) - np.array([290, 100, 225])).tolist())
             for it in items if (it["group"] in ("wheel2", "steer2")) or
             (it["group"] == "body" and abs(it["t"][0] - 290) < 80 and abs(it["t"][2] - 225) < 5 and it["t"][1] == 100)]
fm = fit(img_m, world(mod_items))
C_, oc = crop(img_m)
mb = lambda n: [it for it in mod_items if it["part"] == n]
KEY_C = ["实心轮胎", "轮毂电机", "U形叉架", "转向大齿轮", "转向舵机", "纵臂安装板", "减振器", "摆臂铰座"]
P3 = [fm(np.array([[0, -70, 45]]))[0], fm(np.array([[0, -35, 30]]))[0], fm(np.array([[0, 75, 45]]))[0],
      anchor(mb("转向大齿轮"), fm, frac=0.3), anchor(mb("转向舵机"), fm, frac=0.3),
      anchor(mb("纵臂安装板"), fm, frac=0.15), anchor(mb("减振弹簧"), fm, frac=0.5), anchor(mb("摆臂铰座"), fm, frac=0.3)]
P3 = [p - oc for p in P3]
key = "；".join(f"{i + 1}—{k}" for i, k in enumerate(KEY_B + KEY_C))
json.dump(dict(scale_px_per_mm=sc, L=886, W=604, H=1012, key=key), open(os.path.join(R, "views_meta.json"), "w", encoding="utf-8"),
          ensure_ascii=False)


def numbered(ax, pts, start, xl, xr, gap, ymin, ymax, w):
    """编号引线：左半目标引到 xl，右半引到 xr，按 y 排序并保证最小间距"""
    pts = [(start + i, p) for i, p in enumerate(pts)]
    for side, sel in (("L", [p for p in pts if p[1][0] < w / 2]), ("R", [p for p in pts if p[1][0] >= w / 2])):
        sel = sorted(sel, key=lambda p: p[1][1])
        yy = [min(max(p[1][1], ymin), ymax) for p in sel]
        for i in range(1, len(yy)):
            yy[i] = max(yy[i], yy[i - 1] + gap)
        if yy and yy[-1] > ymax:
            yy = [y - (yy[-1] - ymax) for y in yy]
            for i in range(len(yy) - 2, -1, -1):
                yy[i] = min(yy[i], yy[i + 1] - gap)
        for (n, (x, y)), yl in zip(sel, yy):
            x0 = xl if side == "L" else xr
            ax.plot([x0, x], [yl, y], color="k", lw=0.35)
            ax.plot([x], [y], "o", ms=1.3, color="k", mec="w", mew=0.25)
            ax.text(x0 + (-6 if side == "L" else 6) * w / 1000, yl, str(n), ha="right" if side == "L" else "left",
                    va="center", fontsize=6)


W = 8.3
hs, ws = S.shape[:2]
# (a) 视窗：x 从 1012 尺寸线左侧到 525 尺寸右侧，y 从顶部到 886 尺寸线下方
xa0, xa1 = X2p(-443) - 0.20 * ws, X2p(443) + 0.17 * ws
ya0, ya1 = -0.03 * hs, Y2p(0) + 0.20 * hs
FA = 0.60                                             # (a) 占第一行宽度比例
ha = FA * W * (ya1 - ya0) / (xa1 - xa0)
hB, wB = B_.shape[:2]
FB = 0.62
hb = FB * W * (1.10 * hB) / (1.14 * wB)
H = ha + hb + 0.15
fig = plt.figure(figsize=(W * CM, H * CM))
axa = fig.add_axes([0, (hb + 0.15) / H, FA, ha / H])
axa.imshow(S)
axa.set_xlim(xa0, xa1)
axa.set_ylim(ya1, ya0)
axa.axis("off")
AP = dict(arrowstyle="<|-|>", lw=0.4, mutation_scale=4, color="k", shrinkA=0, shrinkB=0)
L = dict(color="k", lw=0.35)
g = Y2p(0)
axa.plot([X2p(-480), X2p(480)], [g, g], **L)                                # 地面线
y886, y580 = g + 0.15 * hs, g + 0.065 * hs
axa.annotate("", (X2p(-443), y886), (X2p(443), y886), arrowprops=AP)
for X in (-443, 443):
    axa.plot([X2p(X), X2p(X)], [Y2p(115), y886 + 12], **L)
axa.text(X2p(0), y886 - 8, "886", ha="center", va="bottom", fontsize=6)
axa.annotate("", (X2p(-290), y580), (X2p(290), y580), arrowprops=AP)
for X in (-290, 290):
    axa.plot([X2p(X), X2p(X)], [g + 4, y580 + 12], **L)
axa.text(X2p(0), y580 - 8, "580", ha="center", va="bottom", fontsize=6)
x95 = X2p(-20)
axa.annotate("", (x95, g), (x95, Y2p(95)), arrowprops=AP)
axa.text(x95 + 10, 0.5 * (g + Y2p(95)), "95", ha="left", va="center", fontsize=6)
x1012 = X2p(-443) - 0.09 * ws
axa.annotate("", (x1012, g), (x1012, Y2p(1012)), arrowprops=AP)
axa.plot([X2p(-480), x1012 - 12], [g, g], **L)
axa.plot([X2p(-320) - 6, x1012 - 12], [Y2p(1012), Y2p(1012)], **L)
axa.text(x1012 - 8, Y2p(560), "1012", ha="right", va="center", fontsize=6, rotation=90)
x525 = X2p(443) + 0.07 * ws
axa.annotate("", (x525, g), (x525, Y2p(525)), arrowprops=AP)
axa.plot([X2p(404) + 6, x525 + 12], [Y2p(525), Y2p(525)], **L)
axa.plot([X2p(480), x525 + 12], [g, g], **L)
axa.text(x525 + 10, Y2p(300), "525", ha="left", va="center", fontsize=6)
axa.annotate("", (X2p(443) + 0.15 * ws, Y2p(820)), (X2p(250), Y2p(820)),
             arrowprops=dict(arrowstyle="-|>", lw=0.5, mutation_scale=5, color="k"))
axa.text(X2p(250) - 10, Y2p(820), "前进方向", ha="right", va="center", fontsize=6, **ZH)
axa.text(xa0, ya0, "(a)", ha="left", va="top", fontsize=7)

# (b) 内部布置（隐去壳体与顶板）
axb = fig.add_axes([0, 0, FB, hb / H])
axb.imshow(B_)
axb.set_xlim(-0.07 * wB, 1.07 * wB)
axb.set_ylim(hB * 1.03, -0.07 * hB)
axb.set_aspect("equal", adjustable="box")
axb.axis("off")
numbered(axb, P2, 1, -0.02 * wB, 1.02 * wB, 0.085 * hB, 0.04 * hB, 0.97 * hB, wB)
axb.text(-0.07 * wB, -0.07 * hB, "(b)", ha="left", va="top", fontsize=7)

# (c) 转向驱动轮组
hC, wC = C_.shape[:2]
axc = fig.add_axes([FA, (hb + 0.15) / H, 1 - FA, ha / H])
axc.imshow(C_)
axc.set_xlim(-0.12 * wC, 1.12 * wC)
axc.set_ylim(hC * 1.02, -0.05 * hC)
axc.set_aspect("equal", adjustable="box")
axc.axis("off")
numbered(axc, P3, len(P2) + 1, -0.03 * wC, 1.03 * wC, 0.09 * hC, 0.05 * hC, 0.95 * hC, wC)
axc.text(-0.12 * wC, -0.05 * hC, "(c)", ha="left", va="top", fontsize=7)
axk = fig.add_axes([FB, 0, 1 - FB, hb / H])
axk.axis("off")
for j, (ttl, ks, n0) in enumerate((("(b)", KEY_B, 1), ("(c)", KEY_C, len(KEY_B) + 1))):
    x = 0.04 + 0.50 * j
    axk.text(x, 0.97, ttl, ha="left", va="top", fontsize=6, transform=axk.transAxes)
    for i, k in enumerate(ks):
        axk.text(x + 0.09, 0.97 - 0.088 * (i + 1), str(n0 + i), ha="right", va="top", fontsize=5.5,
                 transform=axk.transAxes)
        axk.text(x + 0.13, 0.97 - 0.088 * (i + 1), k, ha="left", va="top", fontsize=5.5,
                 transform=axk.transAxes, **ZH)
save(fig, "fig_sw_views.png")
print(key)
