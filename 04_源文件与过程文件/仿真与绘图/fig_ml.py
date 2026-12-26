# -*- coding: utf-8 -*-
"""MATLAB 仿真结果绘图：标称跟踪、蒙特卡洛、执行器饱和、Simscape 逆动力学
数据：../MATLAB仿真/nominal.mat、mc.mat、sat.mat、simscape.mat（所有数字与同目录 json/log 一致）"""
import json
import os
import sys

import numpy as np
import scipy.io as sio

from figstyle import CM, GR, LS, ML, ZH, panel, plt, save

ld = lambda f: sio.loadmat(os.path.join(ML, f), squeeze_me=True, struct_as_record=False)
which = sys.argv[1:] or ["track", "mc", "sat", "invdyn"]
CTRL = [("MPC_ESO", "MPC-ESO"), ("MPC", "MPC"), ("BS", "反步法")]
SEG = [(1, 3, "加速"), (3, 10, "阿克曼"), (12, 17, "蟹行"), (19, 27, "自旋"), (29, 39, "反相掉头")]


def mov_rms(x, n):
    k = np.ones(n) / n
    return np.sqrt(np.convolve(x ** 2, k, mode="same"))


# ------------------------------------------------------------------ 标称跟踪
if "track" in which:
    R = ld("nominal.mat")["Res"]
    L = {k: getattr(R, k) for k, _ in CTRL}
    fig = plt.figure(figsize=(8.3 * CM, 9.2 * CM))
    a1 = fig.add_axes([0.11, 0.715, 0.86, 0.225])
    a2 = fig.add_axes([0.11, 0.39, 0.86, 0.235])
    a3 = fig.add_axes([0.11, 0.08, 0.86, 0.235])
    m = L["MPC_ESO"]
    a1.plot(m.qd[:, 0], m.qd[:, 1], "--", color="0.55", lw=0.9, label="参考轨迹")
    a1.plot(m.q[:, 0], m.q[:, 1], "-", color="k", lw=0.6, label="MPC-ESO")
    for t0, t1, s in SEG:
        i = np.searchsorted(m.t, 0.5 * (t0 + t1))
        x, y = m.qd[i, 0], m.qd[i, 1]
        dy = {"阿克曼": 0.45, "蟹行": 0.45, "自旋": -0.75, "反相掉头": 0.0, "加速": -0.6}[s]
        dx = {"反相掉头": -2.2}.get(s, 0)
        a1.annotate(s, (x, y), (x + dx, y + dy), fontsize=6, ha="center", va="center", **ZH,
                    arrowprops=dict(arrowstyle="-", lw=0.35, color="0.3", shrinkA=1, shrinkB=1))
    a1.plot(m.q[0, 0], m.q[0, 1], "o", ms=2.2, mfc="w", mec="k", mew=0.5)
    a1.set_xlabel(r"$X$ / m", labelpad=1)
    a1.set_ylabel(r"$Y$ / m", labelpad=1)
    a1.set_aspect("equal", adjustable="box")
    a1.set_xlim(-0.6, 17.0)
    a1.set_ylim(-1.0, 3.6)
    a1.legend(loc="upper left", ncol=2, prop=dict(size=6), handlelength=2.2)
    panel(a1, "(a)", -0.10, 1.02)
    n = int(round(0.5 / (m.t[1] - m.t[0])))
    for j, (k, nm) in enumerate(CTRL):
        e = 1000 * np.hypot(L[k].e[:, 0], L[k].e[:, 1])
        a2.plot(L[k].t, mov_rms(e, n), LS[j], color=GR[j], lw=0.7, label=nm)
        a3.plot(L[k].t, np.degrees(mov_rms(L[k].e[:, 2], n)), LS[j], color=GR[j], lw=0.7, label=nm)
    for ax in (a2, a3):
        for t0, t1, c in ((4, 9, "侧向扰动"), (30.5, 35.5, "湿滑路面")):
            ax.axvspan(t0, t1, color="0.92", lw=0)
        ax.set_xlim(0, 43)
    a2.set_ylim(0, 15)
    a2.set_yticks([0, 5, 10])
    a2.set_ylabel("位置误差 / mm", **ZH)
    a2.legend(loc="upper right", ncol=3, prop=dict(size=6), handlelength=2.4)
    a3.text(6.5, 0.9, "侧向扰动", ha="center", va="center", fontsize=6, **ZH)
    a3.text(33, 0.9, "湿滑路面", ha="center", va="center", fontsize=6, **ZH)
    a2.set_xticklabels([])
    panel(a2, "(b)", -0.10, 1.02)
    a3.set_ylim(0, 1.0)
    a3.set_yticks([0, 0.25, 0.5, 0.75])
    a3.set_ylabel("航向误差 / (°)", **ZH)
    a3.set_xlabel(r"$t$ / s", labelpad=1)
    panel(a3, "(c)", -0.10, 1.02)
    save(fig, "fig_track.png")

# ------------------------------------------------------------------ 蒙特卡洛
if "mc" in which:
    D = ld("mc.mat")
    M = D["M"]                                  # (100, 3, 11)：rms_p max_p rms_th max_th t_conv ...
    fig = plt.figure(figsize=(8.3 * CM, 4.6 * CM))
    a1 = fig.add_axes([0.115, 0.19, 0.225, 0.70])
    a2 = fig.add_axes([0.445, 0.19, 0.225, 0.70])
    a3 = fig.add_axes([0.775, 0.19, 0.19, 0.70])
    names = ["MPC-\nESO", "MPC", "反步法"]
    for ax, q, yl in ((a1, 0, "RMS 位置误差 / mm"), (a2, 1, "最大位置误差 / mm")):
        bp = ax.boxplot([M[:, j, q] for j in range(3)], widths=0.55, patch_artist=True, showfliers=True,
                        flierprops=dict(marker="o", ms=1.6, mfc="none", mec="k", mew=0.4),
                        medianprops=dict(color="k", lw=0.8), boxprops=dict(lw=0.5),
                        whiskerprops=dict(lw=0.5), capprops=dict(lw=0.5))
        for b, c in zip(bp["boxes"], ["0.55", "0.8", "1.0"]):
            b.set_facecolor(c)
        for j in range(3):
            ax.plot(j + 1, M[:, j, q].mean(), "^", ms=2.4, color="k")
        ax.set_xticks([1, 2, 3])
        ax.set_xticklabels(names, fontsize=6, linespacing=0.95)
        ax.set_ylabel(yl, **ZH, labelpad=1)
        ax.tick_params(axis="x", length=0)
    panel(a1, "(a)", -0.45, 1.04)
    panel(a2, "(b)", -0.45, 1.04)
    x, y = M[:, 2, 0], M[:, 0, 0]
    a3.plot(x, y, "o", ms=1.6, mfc="none", mec="k", mew=0.4)
    lo, hi = 3.0, 5.6
    a3.plot([lo, hi], [lo, hi], "--", color="0.5", lw=0.6)
    a3.set_xlim(lo, hi)
    a3.set_ylim(lo, hi)
    a3.set_xticks([3, 4, 5])
    a3.set_yticks([3, 4, 5])
    a3.set_xlabel("反步法 RMS / mm", **ZH, labelpad=1)
    a3.set_ylabel("MPC-ESO RMS / mm", **ZH, labelpad=1)
    a3.text(0.05, 0.93, f"{np.mean(y < x) * 100:.0f}% 组\n位于对角线下方", transform=a3.transAxes, fontsize=5.5,
            va="top", **ZH)
    panel(a3, "(c)", -0.50, 1.04)
    save(fig, "fig_mc.png")

# ------------------------------------------------------------------ 执行器饱和
if "sat" in which:
    D = ld("sat.mat")
    out = json.load(open(os.path.join(ML, "sat_stats.json"), encoding="utf-8"))
    vc = D["vc"]
    fig = plt.figure(figsize=(8.3 * CM, 4.4 * CM))
    a1 = fig.add_axes([0.10, 0.17, 0.40, 0.70])
    a2 = fig.add_axes([0.63, 0.17, 0.35, 0.70])
    Rc = vc[0] / vc[2]
    th = np.linspace(0, 2 * np.pi, 200)
    a1.plot(Rc * np.sin(th), Rc * (1 - np.cos(th)), "--", color="0.55", lw=0.8, label=f"指令 R={Rc:.3f} m")
    for j, (k, nm) in enumerate((("ratio", "等比例限幅"), ("clip", "独立削顶"))):
        g = getattr(D["LG"], k)
        t, vx, vy, wz = g[:, 0], g[:, 1], g[:, 2], g[:, 3]
        dt = t[1] - t[0]
        ps = np.cumsum(wz) * dt
        X = np.cumsum(vx * np.cos(ps) - vy * np.sin(ps)) * dt
        Y = np.cumsum(vx * np.sin(ps) + vy * np.cos(ps)) * dt
        s = out[k]
        a1.plot(X, Y, ["-", "-."][j], color=["k", "0.4"][j], lw=0.8,
                label=f"{nm} R={s['R_real']:.3f} m")
        sl = np.sqrt(np.mean(g[:, 4:8] ** 2, axis=1))
        a2.plot(t, 1000 * sl, ["-", "-."][j], color=["k", "0.4"][j], lw=0.8, label=nm)
    a1.set_aspect("equal", adjustable="box")
    a1.set_xlabel(r"$X$ / m", labelpad=1)
    a1.set_ylabel(r"$Y$ / m", labelpad=1)
    a1.legend(loc="center", prop=dict(size=5.5), handlelength=1.8, bbox_to_anchor=(0.47, 0.5), frameon=False)
    a1.set_xlim(-1.1, 1.2)
    a1.set_ylim(-0.15, 2.0)
    a1.set_xticks([-1, 0, 1])
    a1.set_yticks([0, 1, 2])
    panel(a1, "(a)", -0.20, 1.07)
    a2.set_xlabel(r"$t$ / s", labelpad=1)
    a2.set_ylabel("四轮滑移速度均方根 / (mm/s)", **ZH, labelpad=1)
    a2.set_xlim(0, 4)
    a2.set_ylim(0, 120)
    a2.set_yticks([0, 40, 80, 120])
    a2.text(0.22, 116, "起步瞬态（超出量程）", fontsize=5.5, ha="left", va="top", **ZH)
    a2.legend(loc="center right", prop=dict(size=6), handlelength=2.2, bbox_to_anchor=(1.0, 0.45))
    panel(a2, "(b)", -0.36, 1.07)
    save(fig, "fig_sat.png")

# ------------------------------------------------------------------ Simscape 逆动力学
if "invdyn" in which:
    D = ld("simscape.mat")
    J = json.load(open(os.path.join(ML, "..", "仿真与绘图", "design_params.json"), encoding="utf-8"))
    Tr, Tp = J["motor"]["T_rated"], J["motor"]["T_peak"]
    R1 = D["R1"]
    fig = plt.figure(figsize=(8.3 * CM, 9.0 * CM))
    a1 = fig.add_axes([0.11, 0.685, 0.86, 0.265])
    a2 = fig.add_axes([0.11, 0.405, 0.86, 0.215])
    a3 = fig.add_axes([0.11, 0.075, 0.38, 0.185])
    a4 = fig.add_axes([0.59, 0.075, 0.38, 0.185])
    lab = ["左前", "右前", "左后", "右后"]
    for i in range(4):
        a1.plot(R1.t, R1.T[:, i], LS[i], color=GR[i], lw=0.6, label=lab[i])
    a1.axhline(Tr, color="k", lw=0.5, ls=(0, (1, 1)))
    a1.axhline(-Tr, color="k", lw=0.5, ls=(0, (1, 1)))
    a1.text(42.5, Tr - 0.3, "额定转矩", ha="right", va="top", fontsize=6, **ZH)
    a1.set_ylim(-8.5, 8.0)
    a1.set_xlim(0, 43)
    a1.set_ylabel("电机转矩 / (N·m)", **ZH)
    a1.legend(loc="lower center", ncol=4, prop=dict(size=6), handlelength=2.2, bbox_to_anchor=(0.5, 0.13), columnspacing=1.2)
    a1.set_xticklabels([])
    panel(a1, "(a)", -0.10, 1.02)
    P = R1.P.sum(axis=1)
    a2.plot(R1.t, P, "-", color="k", lw=0.6)
    a2.set_xlim(0, 43)
    a2.set_xlabel(r"$t$ / s", labelpad=1)
    a2.set_ylabel("驱动总功率 / W", **ZH)
    panel(a2, "(b)", -0.10, 1.02)
    for ax, R, nm, tag in ((a3, D["R_flat"], "平地满载加速", "(c)"), (a4, D["R_slope"], "15°坡满载起步", "(d)")):
        ax.plot(R.t, R.T[:, 0], "-", color="k", lw=0.7, label="单轮转矩")
        ax.axhline(Tr, color="k", lw=0.5, ls=(0, (1, 1)))
        ax.axhline(Tp, color="k", lw=0.5, ls="--")
        ax.set_ylim(0, Tp * 1.12)
        ax.set_xlim(0, R.t[-1])
        ax.set_xlabel(r"$t$ / s", labelpad=1)
        ax.text(0.97, Tp / (Tp * 1.12) - 0.03, "峰值", transform=ax.transAxes, ha="right", va="top", fontsize=5.5, **ZH)
        ax.text(0.97, Tr / (Tp * 1.12) + 0.02, "额定", transform=ax.transAxes, ha="right", va="bottom", fontsize=5.5, **ZH)
        ax.set_title(nm, fontsize=6, pad=2)
        panel(ax, tag, -0.26, 1.0)
    a3.set_ylabel("转矩 / (N·m)", **ZH)
    save(fig, "fig_invdyn.png")
