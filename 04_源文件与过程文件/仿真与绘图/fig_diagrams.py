# -*- coding: utf-8 -*-
"""自绘示意图：
fig_kin.png   4WS 运动学定义与四种运动模式（瞬心 ICR 由逆运动学实际计算）
fig_arch.png  系统硬件组成与分层控制结构"""
import json
import os
import sys

import numpy as np
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle

from figstyle import CM, ZH, plt, save

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "design_params.json"), encoding="utf-8"))
a, b, r = P["a"] / 1000, P["b"] / 1000, P["r"] / 1000
XY = np.array([[a, b], [a, -b], [-a, b], [-a, -b]])        # 1 左前 2 右前 3 左后 4 右后（x 前 y 左）
which = sys.argv[1:] or ["kin", "arch"]


def ik(v):
    """逆运动学：车体速度 v=[vx, vy, ω] → 各轮转角 δ 与轮心速度（同 ws_kin，含 |δ|≤100° 翻转）"""
    d, s = np.zeros(4), np.zeros(4)
    for i, (x, y) in enumerate(XY):
        vx, vy = v[0] - v[2] * y, v[1] + v[2] * x
        th = np.arctan2(vy, vx)
        sp = np.hypot(vx, vy)
        if abs(th) > np.radians(100):
            th, sp = th - np.pi * np.sign(th), -sp
        d[i], s[i] = th, sp
    return d, s


def robot(ax, v, scale=1.0, body=True, icr=True, arrows=True, R=None):
    """俯视示意：车体（x 向上画），轮子按 δ 转动，虚线连到瞬心"""
    T = lambda p: np.array([-p[1], p[0]]) * scale          # 车体 (x 前, y 左) → 图面 (右, 上)，车头朝上
    if body:
        c = np.array([[0.40, 0.29], [0.40, -0.29], [-0.40, -0.29], [-0.40, 0.29]])
        ax.add_patch(Polygon([T(p) for p in c], closed=True, fc="0.93", ec="k", lw=0.5, zorder=1))
        ax.add_patch(Polygon([T(p) for p in [[0.40, 0.0], [0.30, 0.07], [0.30, -0.07]]], closed=True, fc="k",
                             ec="none", zorder=2))
    d, s = ik(v)
    if icr and abs(v[2]) > 1e-9:
        pc = np.array([-v[1] / v[2], v[0] / v[2]])          # 瞬心（车体系）
        for (x, y), di in zip(XY, d):
            ax.plot(*np.c_[T([x, y]), T(pc)], ls=(0, (2, 1.5)), color="0.45", lw=0.45, zorder=1.5)
        ax.plot(*T(pc), "o", ms=2.6, mfc="w", mec="k", mew=0.6, zorder=5)
        ax.text(*(T(pc) + np.array([0.0, -0.13 * scale])), "ICR", ha="center", va="top", fontsize=5.5, zorder=5)
    for i, ((x, y), di) in enumerate(zip(XY, d)):
        L, W = r * 1.0, 0.032
        cs, sn = np.cos(di), np.sin(di)
        corners = [[x + L * cs - W * sn, y + L * sn + W * cs], [x + L * cs + W * sn, y + L * sn - W * cs],
                   [x - L * cs + W * sn, y - L * sn - W * cs], [x - L * cs - W * sn, y - L * sn + W * cs]]
        ax.add_patch(Polygon([T(p) for p in corners], closed=True, fc="0.45", ec="k", lw=0.3, zorder=3))
        if arrows and abs(s[i]) > 1e-6:
            u = np.array([cs, sn]) * np.sign(s[i]) * 0.25
            ax.add_patch(FancyArrowPatch(T([x, y]), T([x + u[0], y + u[1]]), arrowstyle="-|>",
                                         mutation_scale=4.5, lw=0.7, color="k", zorder=4))
    return d


def setup(ax, lim):
    ax.set_xlim(*lim[0])
    ax.set_ylim(*lim[1])
    ax.set_aspect("equal")
    ax.axis("off")


# ================================================================ 运动学与运动模式
if "kin" in which:
    from matplotlib.patches import Arc
    fig = plt.figure(figsize=(8.3 * CM, 5.2 * CM))
    # ---------------- (a) 运动学定义 ----------------
    ax = fig.add_axes([0.0, 0.0, 0.44, 1.0])
    setup(ax, ((-0.50, 0.52), (-0.62, 0.60)))
    v = np.array([0.6, 0.15, 0.6])
    T = lambda p: np.array([-p[1], p[0]])
    c = np.array([[0.40, 0.29], [0.40, -0.29], [-0.40, -0.29], [-0.40, 0.29]])
    ax.add_patch(Polygon([T(p) for p in c], closed=True, fc="0.95", ec="k", lw=0.5))
    d, s = ik(v)
    for i, ((x, y), di) in enumerate(zip(XY, d)):
        L, W = r, 0.04
        cs, sn = np.cos(di), np.sin(di)
        cr = [[x + L * cs - W * sn, y + L * sn + W * cs], [x + L * cs + W * sn, y + L * sn - W * cs],
              [x - L * cs + W * sn, y - L * sn - W * cs], [x - L * cs - W * sn, y - L * sn + W * cs]]
        ax.add_patch(Polygon([T(p) for p in cr], closed=True, fc="k", ec="k", lw=0.3, zorder=3))
        px, py = T([x, y])
        ax.text(np.sign(px) * 0.36, np.sign(py) * 0.24, str(i + 1), ha="center", va="center", fontsize=6)
    o = np.array([0.0, 0.0])
    # 车体坐标系
    ax.add_patch(FancyArrowPatch(o, (0, 0.28), arrowstyle="-|>", mutation_scale=5, lw=0.7, color="k", zorder=4))
    ax.text(0.03, 0.27, r"$x_\mathrm{b}$", ha="left", va="center", fontsize=6.5)
    ax.add_patch(FancyArrowPatch(o, (-0.20, 0), arrowstyle="-|>", mutation_scale=5, lw=0.7, color="k", zorder=4))
    ax.text(-0.21, -0.025, r"$y_\mathrm{b}$", ha="center", va="top", fontsize=6.5)
    ax.plot(0, 0, "o", ms=2, color="k", zorder=5)
    ax.text(-0.03, 0.015, r"$O_\mathrm{b}$", fontsize=6, ha="right", va="bottom")
    # 车体速度 v 与横摆角速度 ω
    vd = np.array([-v[1], v[0]]) / np.hypot(v[0], v[1]) * 0.22
    ax.add_patch(FancyArrowPatch(o, vd, arrowstyle="-|>", mutation_scale=5, lw=0.8, color="0.4", zorder=4))
    ax.text(vd[0] - 0.02, vd[1], r"$\boldsymbol{v}$", fontsize=6.5, color="0.25", ha="right", va="center")
    ax.add_patch(Arc(o, 0.22, 0.22, theta1=225, theta2=305, lw=0.6, color="k"))
    t1, t2 = np.radians(300), np.radians(312)
    ax.add_patch(FancyArrowPatch(0.11 * np.array([np.cos(t1), np.sin(t1)]), 0.11 * np.array([np.cos(t2), np.sin(t2)]),
                                 arrowstyle="-|>", mutation_scale=4, lw=0.6, color="k"))
    ax.text(0.10, -0.12, r"$\omega$", fontsize=6.5, ha="left", va="center")
    # 轮 1 的转角与轮速
    x1, y1 = XY[0]
    p1 = T([x1, y1])
    ax.plot([p1[0], p1[0]], [p1[1], p1[1] + 0.24], ls=(0, (2, 1.5)), color="0.4", lw=0.45)
    u1 = T([np.cos(d[0]), np.sin(d[0])])
    tip = p1 + 0.26 * u1
    ax.add_patch(FancyArrowPatch(p1, tip, arrowstyle="-|>", mutation_scale=5, lw=0.7, color="k", zorder=4))
    ax.text(tip[0] - 0.015, tip[1] + 0.01, r"$r\omega_1$", fontsize=6, ha="right", va="bottom")
    ax.add_patch(Arc(p1, 0.30, 0.30, theta1=90, theta2=90 + np.degrees(d[0]), lw=0.5, color="k"))
    am = np.radians(90 + np.degrees(d[0]) / 2)
    ax.text(p1[0] + 0.20 * np.cos(am), p1[1] + 0.20 * np.sin(am), r"$\delta_1$", fontsize=6, ha="center",
            va="center")
    # 尺寸 a（前轴到质心）、b（半轮距）
    ax.annotate("", (0.44, 0.0), (0.44, a), arrowprops=dict(arrowstyle="<|-|>", lw=0.4, mutation_scale=3.5))
    ax.text(0.46, a / 2, r"$a$", ha="left", va="center", fontsize=6.5)
    for Y in (0.0, a):
        ax.plot([0.31 if Y else 0.03, 0.48], [Y, Y], color="k", lw=0.3)
    ax.annotate("", (-b, -0.52), (0.0, -0.52), arrowprops=dict(arrowstyle="<|-|>", lw=0.4, mutation_scale=3.5))
    ax.text(-b / 2, -0.545, r"$b$", ha="center", va="top", fontsize=6.5)
    for X in (-b, 0.0):
        ax.plot([X, X], [-0.42 if X else -0.03, -0.56], color="k", lw=0.3)
    # 世界坐标系
    ax.add_patch(FancyArrowPatch((-0.47, -0.58), (-0.34, -0.58), arrowstyle="-|>", mutation_scale=4.5, lw=0.6))
    ax.add_patch(FancyArrowPatch((-0.47, -0.58), (-0.47, -0.45), arrowstyle="-|>", mutation_scale=4.5, lw=0.6))
    ax.text(-0.33, -0.58, r"$X$", fontsize=6, va="center", ha="left")
    ax.text(-0.47, -0.44, r"$Y$", fontsize=6, ha="center", va="bottom")
    ax.text(0.51, 0.59, "(a)", fontsize=7, va="top", ha="right")
    # ---------------- (b)~(e) 四种运动模式 ----------------
    modes = [("(b) 阿克曼转向", np.array([0.6, a * 0.9, 0.9])), ("(c) 反相转向", np.array([0.6, 0.0, 0.9])),
             ("(d) 蟹行", np.array([0.5, 0.5, 0.0])), ("(e) 原地自旋", np.array([0.0, 0.0, 0.8]))]
    pos = [[0.45, 0.5, 0.275, 0.5], [0.725, 0.5, 0.275, 0.5], [0.45, 0.0, 0.275, 0.5], [0.725, 0.0, 0.275, 0.5]]
    for (nm, v), ps in zip(modes, pos):
        ax = fig.add_axes(ps)
        setup(ax, ((-0.80, 0.40), (-0.58, 0.62)))
        dd = robot(ax, v, scale=1.0)
        ax.text(-0.78, 0.61, nm, fontsize=6.5, ha="left", va="top", **ZH)
        if "蟹行" in nm:
            ax.text(0.0, -0.51, r"ICR$\to\infty$", fontsize=5.5, ha="center", va="center")
        if "自旋" in nm:
            ax.text(0.0, -0.51, rf"$|\delta_i|={np.degrees(abs(dd[0])):.1f}^\circ$", fontsize=5.5, ha="center",
                    va="center")
    save(fig, "fig_kin.png")


# ================================================================ 系统组成与分层控制
def box(ax, x, y, w, h, txt, fc="w", fs=6, lw=0.6, ls="-", bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012", fc=fc, ec="k", lw=lw,
                                ls=ls))
    lines = txt.split("\n")                       # 逐行绘制：中文行与公式行分开，避免 mathtext 缺中文字形
    lh = fs * 1.25 / 72 * 2.54 / 7.4                # 行高（轴坐标，按图高 7.4 cm 估算）
    for k, ln in enumerate(lines):
        yy = y + h / 2 + (len(lines) - 1) / 2 * lh - k * lh
        ax.text(x + w / 2, yy, ln, ha="center", va="center", fontsize=fs, **ZH,
                weight="bold" if bold else "normal")
    return (x, y, w, h)


def arr(ax, p, q, txt=None, side="above", fs=5.5, lw=0.6, ls="-", conn="arc3", tx=None):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=5, lw=lw, color="k", ls=ls,
                                 connectionstyle=conn, shrinkA=0, shrinkB=0))
    if txt:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        if tx is not None:
            mx, my = tx
        ax.text(mx, my + (0.012 if side == "above" else -0.012), txt, ha="center",
                va="bottom" if side == "above" else "top", fontsize=fs, **ZH)


def poly(ax, pts, txt=None, tx=None, fs=5.5, ls="-"):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color="k", lw=0.6, ls=ls)
    ax.add_patch(FancyArrowPatch(pts[-2], pts[-1], arrowstyle="-|>", mutation_scale=5, lw=0.6, color="k", ls=ls,
                                 shrinkA=0, shrinkB=0))
    if txt:
        ax.text(*tx, txt, fontsize=fs, ha="center", va="center", **ZH)


if "arch" in which:
    fig = plt.figure(figsize=(8.3 * CM, 7.4 * CM))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 0.89)
    ax.axis("off")
    # 布局按列对齐：驱动链（左列）与转向链（中列）各自竖直向下，反馈沿右侧上行，连线横平竖直、不交叉
    for y0, h, t, right in ((0.62, 0.265, "上层：工控机（20 Hz）", False), (0.305, 0.30, "下层：运动控制器（100 Hz）", False),
                            (0.012, 0.215, "执行器与车体", True)):
        ax.add_patch(Rectangle((0.01, y0), 0.98, h, fc="0.955", ec="0.6", lw=0.5, ls=(0, (3, 2))))
        ax.text(0.972 if right else 0.022, y0 + h - 0.008, t, fontsize=6, va="top", ha="right" if right else "left", **ZH)
    # ---- 上层 ----
    box(ax, 0.03, 0.68, 0.16, 0.10, "参考轨迹\n" + r"$\boldsymbol{q}_\mathrm{d},\ \boldsymbol{v}_\mathrm{d}$")
    box(ax, 0.25, 0.68, 0.20, 0.10, "LTV-MPC\n轨迹跟踪", fc="0.85")
    box(ax, 0.53, 0.68, 0.17, 0.10, "ESO\n扰动估计", fc="0.85")
    box(ax, 0.78, 0.68, 0.18, 0.10, "定位融合\nLiDAR+IMU", fs=5.5)
    arr(ax, (0.19, 0.73), (0.25, 0.73))
    arr(ax, (0.53, 0.755), (0.45, 0.755), r"$\hat{\boldsymbol{d}}$", fs=6)
    arr(ax, (0.53, 0.705), (0.45, 0.705), r"$\hat{\boldsymbol{q}}$", side="below", fs=6)
    arr(ax, (0.78, 0.73), (0.70, 0.73), r"$\boldsymbol{y}$", fs=6)
    # ---- 下层 ----
    box(ax, 0.25, 0.465, 0.20, 0.09, "逆运动学\n转向-驱动协调")
    box(ax, 0.53, 0.475, 0.17, 0.07, "舵机位置环×4", fs=5.5)
    box(ax, 0.25, 0.33, 0.20, 0.09, "等比例限幅\n" + r"$\omega_i^{*}=\omega_i/k_\mathrm{s}$", fs=5.5)
    box(ax, 0.02, 0.33, 0.19, 0.09, "轮速PI×4\n条件积分抗饱和", fs=5.5)
    box(ax, 0.78, 0.40, 0.18, 0.10, "里程计\n" + r"$\boldsymbol{v}_\mathrm{m}$", fs=5.5)
    arr(ax, (0.35, 0.68), (0.35, 0.555))
    ax.text(0.365, 0.615, r"$\boldsymbol{v}_\mathrm{c}$", fontsize=6, ha="left", va="center")
    arr(ax, (0.45, 0.51), (0.53, 0.51), r"$\delta_{\mathrm{c},i}$", fs=6)
    arr(ax, (0.35, 0.465), (0.35, 0.42))
    ax.text(0.365, 0.443, r"$\omega_i$", fontsize=6, ha="left", va="center")
    arr(ax, (0.25, 0.375), (0.21, 0.375))
    ax.text(0.23, 0.43, r"$\omega_i^{*}$", fontsize=6, ha="center", va="center")
    poly(ax, [(0.87, 0.50), (0.87, 0.635), (0.615, 0.635), (0.615, 0.68)], r"$\boldsymbol{v}_\mathrm{m}$", (0.745, 0.655), fs=6)
    # ---- 执行器与车体 ----
    box(ax, 0.02, 0.115, 0.21, 0.075, "轮毂电机驱动器×4\n8 in 轮毂电机", fs=5.5)
    box(ax, 0.53, 0.115, 0.17, 0.075, "数字舵机×4\n1:2 齿轮副", fs=5.5)
    box(ax, 0.29, 0.022, 0.47, 0.068, "4WS 车体\n轮胎-地面", fc="0.85", fs=5.5)
    box(ax, 0.02, 0.022, 0.15, 0.068, "扰动\n侧坡/湿滑", fs=5.5, ls=(0, (2, 1.5)))
    arr(ax, (0.115, 0.33), (0.115, 0.19))
    ax.text(0.13, 0.26, r"$T_i$", fontsize=6, ha="left", va="center")
    arr(ax, (0.615, 0.475), (0.615, 0.19))
    poly(ax, [(0.23, 0.1525), (0.33, 0.1525), (0.33, 0.09)])
    arr(ax, (0.615, 0.115), (0.615, 0.09))
    arr(ax, (0.17, 0.056), (0.29, 0.056))
    poly(ax, [(0.735, 0.09), (0.735, 0.25), (0.87, 0.25), (0.87, 0.40)], "编码器", (0.80, 0.268), fs=5.5)
    poly(ax, [(0.76, 0.056), (0.985, 0.056), (0.985, 0.73), (0.96, 0.73)])
    ax.text(0.978, 0.33, "位姿", fontsize=5.5, rotation=90, ha="right", va="center", **ZH)
    save(fig, "fig_arch.png")
