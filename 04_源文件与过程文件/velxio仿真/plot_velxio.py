# -*- coding: utf-8 -*-
"""解析 velxio 串口日志 velxio_log.txt -> figures/fig_velxio_track.png + velxio_stats.json"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "仿真与绘图"))
from figstyle import CM, GR, LS, ZH, panel, plt, save  # noqa: E402

R, ID, S = [], [], []
for ln in open(os.path.join(HERE, "velxio_log.txt"), encoding="utf-8"):
    f = ln.strip().split(",")
    if f[0] == "R":
        R.append([float(x) for x in f[1:]])
    elif f[0] == "ID":
        ID.append([float(x) for x in f[1:]])
    elif f[0] == "S" and len(f) == 25:
        S.append([float(x) for x in f[1:]])
R, ID, S = np.array(R), np.array(ID), np.array(S)
S = S[np.argsort(S[:, 0])]
t = S[:, 0] / 1000
mode = S[:, 1].astype(int)
dist, g, ks = S[:, 5], S[:, 6], S[:, 7]
dl = S[:, 8:12]
wr = S[:, 12:20:2]
wm = S[:, 13:21:2]
u = S[:, 20:24]
NAMES = {0: "静止", 1: "直行", 2: "阿克曼", 3: "蟹行", 4: "反相", 5: "自旋", 6: "避障", 7: "高速反相"}

# ---------------- 统计 ----------------
st = dict(samples=int(len(t)), duration_s=float(t[-1] - t[0]), telemetry_hz=float(1 / np.median(np.diff(t))))
st["ident"] = [dict(wheel=int(r[0]), polarity=int(r[1]), K=r[2], relay_amp=r[3], Tu=r[4], Ku=r[5], tau=r[6],
                    L=r[7], Kc=r[8], Ti=r[9]) for r in ID]
# 各模式稳态段（模式切换 1.5 s 后）轮速跟踪误差
chg = np.r_[0, np.where(np.diff(mode) != 0)[0] + 1]
tseg = np.zeros_like(t)
for k0, k1 in zip(chg, np.r_[chg[1:], len(t)]):
    tseg[k0:k1] = t[k0:k1] - t[k0]
seg = {}
for m in sorted(set(mode)):
    if m == 0:
        continue
    k = (mode == m) & (tseg > 1.5)
    if m == 6:
        k &= (g > 0.999)
    e = (wm - wr)[k]
    seg[NAMES[m]] = dict(rms=float(np.sqrt(np.mean(e ** 2))), max=float(np.abs(e).max()),
                         wr_max=float(np.abs(wr[k]).max()),
                         rel_rms=float(np.sqrt(np.mean(e ** 2)) / max(np.abs(wr[k]).mean(), 1e-6)),
                         steer_deg=[float(np.round(np.median(dl[k, i]), 1)) for i in range(4)])
st["track"] = seg
k = mode == 7
st["saturation"] = dict(k_sat_min=float(ks[k].min()), wr_max_after=float(np.abs(wr[k]).max()),
                        u_max=float(np.abs(u[k]).max()))
k6 = mode == 6
d6, g6, t6 = dist[k6], g[k6], t[k6] - t[k6][0]
stop = np.where(g6 < 1e-3)[0]
st["obstacle"] = dict(d_min=float(d6.min()), g_min=float(g6.min()),
                      t_first_slow=float(t6[np.argmax(g6 < 0.999)]), d_first_slow=float(d6[np.argmax(g6 < 0.999)]),
                      d_stop=float(d6[stop[0]]) if len(stop) else None,
                      w_at_stop=float(np.abs(wm[k6][stop]).max()) if len(stop) else None)
json.dump(st, open(os.path.join(HERE, "velxio_stats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in st.items() if k != "ident"}, ensure_ascii=False, indent=1))

# ---------------- 作图 ----------------
W, H = 8.3, 8.6
fig = plt.figure(figsize=(W * CM, H * CM))
ax = lambda x, y, w, h: fig.add_axes([x / W, y / H, w / W, h / H])

# (a) 继电反馈自整定（轮 1）
a = ax(0.95, 5.55, 2.35, 2.55)
tr = R[:, 0] / 1000
a.plot(tr, R[:, 2], "k-", lw=0.7, label=r"$\omega_1$")
a.plot(tr, R[:, 1], "k--", lw=0.6, label=r"$\omega_0$")
a.set_xlim(1.2, 2.2)
a.set_ylim(10.5, 19.5)
a.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
a.set_ylabel(r"$\omega/(\mathrm{rad\cdot s^{-1}})$", labelpad=1)
a2 = a.twinx()
a2.step(tr, R[:, 3], where="post", color="0.6", lw=0.6)
a2.set_ylim(-150, 300)
a2.set_yticks([60, 180])
a2.tick_params(direction="in", colors="0.45", size=2.2)
a2.set_ylabel(r"$u$/PWM", labelpad=1, color="0.45")
a.legend(loc="upper left", ncol=2, handlelength=1.6, columnspacing=0.6, borderaxespad=0.2)
a.set_xlim(1.2, 2.0)
panel(a, "(a)", -0.33)

# (b) 转角
b = ax(5.3, 5.55, 2.8, 2.55)
for i in range(4):
    b.plot(t, dl[:, i], color="k", ls=LS[i], lw=0.7, label=r"$\delta_%d$" % (i + 1))
b.set_ylim(-60, 120)
b.set_xlim(t[0], t[-1])
b.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
b.set_ylabel(r"$\delta/(^\circ)$", labelpad=1)
b.legend(loc="upper left", ncol=4, handlelength=1.3, columnspacing=0.35, handletextpad=0.2, borderaxespad=0.2)
panel(b, "(b)", -0.27)

# (c) 全程轮速跟踪（轮 1、轮 2）+ 模式条
c = ax(0.95, 0.75, 3.75, 3.85)
c.plot(t, wr[:, 1], color="0.6", lw=1.4, label=r"$\omega_{2}^{*}$")
c.plot(t, wm[:, 1], "k-", lw=0.55, label=r"$\omega_{2}$")
c.plot(t, wr[:, 0], color="0.6", lw=1.4, ls=(0, (2, 1)), label=r"$\omega_{1}^{*}$")
c.plot(t, wm[:, 0], "k--", lw=0.55, label=r"$\omega_{1}$")
c.set_xlim(t[0], t[-1])
c.set_ylim(-10, 21)
c.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
c.set_ylabel(r"$\omega/(\mathrm{rad\cdot s^{-1}})$", labelpad=1)
for k0, k1 in zip(chg, np.r_[chg[1:], len(t)]):
    m = mode[k0]
    if m:
        tm = 0.5 * (t[k0] + t[k1 - 1])
        row = sum(1 for kk in chg[:list(chg).index(k0)] if mode[kk]) % 2
        c.text(tm, 20.4 - 2.0 * row, NAMES[m], ha="center", va="top", fontsize=5.5, **ZH)
        c.axvspan(t[k0], t[k1 - 1], ymin=0.985, ymax=1.0, color="0.6", lw=0)
c.legend(loc="lower left", ncol=4, handlelength=1.8, columnspacing=0.5, handletextpad=0.3, borderaxespad=0.2)
panel(c, "(c)", -0.2)

# (d) 避障段：距离与速度比例
d = ax(5.55, 0.75, 2.05, 3.85)
d.plot(t6, d6, "k-", lw=0.75, label=r"$d$")
d.axhline(70, color="0.6", lw=0.5, ls=":")
d.axhline(25, color="0.6", lw=0.5, ls=":")
d.set_ylim(0, 265)
d.set_yticks([0, 50, 100, 150, 200])
d.set_xlim(0, t6[-1])
d.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
d.set_ylabel(r"$d/\mathrm{cm}$", labelpad=1)
d2 = d.twinx()
d2.plot(t6, g6, "k--", lw=0.75, label=r"$g$")
d2.plot(t6, np.abs(wm[k6]).mean(1) / 6.0, color="0.55", lw=0.9, label=r"$\bar\omega/\omega_0$")
d2.set_ylim(0, 1.5)
d2.set_yticks([0, 0.5, 1.0])
d2.tick_params(direction="in", size=2.2)
d2.set_ylabel(r"$g,\ \bar{\omega}/\omega_0$", labelpad=1)
h1, l1 = d.get_legend_handles_labels()
h2, l2 = d2.get_legend_handles_labels()
d.legend(h1 + h2, l1 + l2, loc="upper center", ncol=3, handlelength=1.2, columnspacing=0.4, handletextpad=0.25, borderaxespad=0.15)
panel(d, "(d)", -0.36)
save(fig, "fig_velxio_track.png")
