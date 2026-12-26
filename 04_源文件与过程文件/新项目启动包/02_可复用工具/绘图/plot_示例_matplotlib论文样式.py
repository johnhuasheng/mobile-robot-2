# -*- coding: utf-8 -*-
"""Simscape Multibody 逆动力学结果 + MATLAB 三维回放快照 -> fig_simscape.png，统计 -> simscape_stats.json"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ML = os.path.join(HERE, "..", "MATLAB仿真")
FIG = os.path.join(HERE, "..", "figures")
plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"], "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman", "mathtext.it": "Times New Roman:italic", "mathtext.fallback": "stix",
    "font.size": 7, "axes.linewidth": 0.6, "lines.linewidth": 0.8, "xtick.direction": "in", "ytick.direction": "in",
    "xtick.major.size": 2.2, "ytick.major.size": 2.2, "legend.frameon": False, "legend.fontsize": 6,
    "axes.unicode_minus": False, "savefig.dpi": 600,
})
CM = 1 / 2.54
ZH = dict(family="SimSun")

R = sio.loadmat(os.path.join(ML, "sm_result.mat"), squeeze_me=True, struct_as_record=False)["R"]
ref, acc, ismc = R[0], R[1], R[2]
assert ref.name == "figure8_ref" and acc.name == "accel"

# ---------- 统计 ----------
def st(r, t0=2.0, t1=None):
    k = (r.t >= t0) & ((r.t <= t1) if t1 else True)
    a = np.abs(r.tau[k])
    return dict(max=float(a.max()), rms=float(np.sqrt(np.mean(r.tau[k] ** 2))), p95=float(np.percentile(a.max(1), 95)),
                wmax=float(np.abs(r.wq[k]).max()), Pmax=float(np.abs(r.P[k]).max()),
                roll=float(np.abs(r.tauRoll[k]).max()), wheelJ=float(np.abs(r.tauJ[k]).max()))
S = dict(figure8_ref=st(ref, 2.0, 22.0), accel=st(acc, 0.0), figure8_ismc=st(ismc, 2.0),
         accel_Fx_mean=float(np.mean(acc.Fb[(acc.t > 0.1) & (acc.t < 0.6), 0])))
k = (acc.t > 0.1) & (acc.t < 0.6)
S["accel_tau_plateau"] = float(np.mean(acc.tau[k, 0]))
json.dump(S, open(os.path.join(ML, "simscape_stats.json"), "w"), indent=1)
print(json.dumps(S, indent=1))

# ---------- 作图 ----------
img = np.asarray(Image.open(os.path.join(ML, "amr_3d_snapshots.png")).convert("RGB"))
ys, xs = np.where((img < 150).any(axis=2))            # 以机器人与轨迹像素定界，裁去多余地面
pd = 60
img = img[max(ys.min() - pd, 0):ys.max() + pd, max(xs.min() - pd, 0):xs.max() + pd]
h, w = img.shape[:2]
W = 8.3
Hi = W * h / w
Hp = 3.7                                   # 下排曲线区高度 cm
H = Hi + Hp
fig = plt.figure(figsize=(W * CM, H * CM))
cm_ax = lambda x, y, ww, hh: fig.add_axes([x / W, y / H, ww / W, hh / H])
a0 = cm_ax(0, Hp, W, Hi)
a0.imshow(img)
a0.axis("off")
a0.text(0.0, 0.98, "(a)", transform=a0.transAxes, ha="left", va="top")

ls = ["-", "--", "-.", ":"]
b = cm_ax(0.95, 0.72, 2.95, 2.55)
kk = (ref.t >= 2) & (ref.t <= 22)
for j in range(4):
    b.plot(ref.t[kk] - 2, ref.tau[kk, j], "k", ls=ls[j], lw=0.75, label=r"$\tau_{%d}$" % (j + 1))
b.axhline(0.8, color="0.45", lw=0.6)
b.text(0.4, 0.82, "额定转矩", ha="left", va="bottom", fontsize=6, color="0.3", **ZH)
b.set_xlim(0, 20)
b.set_ylim(-0.3, 1.0)
b.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
b.set_ylabel(r"$\tau/(\mathrm{N\cdot m})$", labelpad=1)
b.legend(ncol=4, loc="upper left", handlelength=1.5, columnspacing=0.5, handletextpad=0.3,
         bbox_to_anchor=(0, 0.80), borderaxespad=0.2)
b.text(-0.3, 1.0, "(b)", transform=b.transAxes, ha="left", va="bottom")

c = cm_ax(4.95, 0.72, 2.6, 2.55)
c.plot(acc.t, acc.tau[:, 0], "k-", lw=0.85, label=r"$\tau_i$")
c.plot(acc.t, acc.tauDyn[:, 0], "k--", lw=0.7, label="惯性分量")
c.axhline(0.8, color="0.45", lw=0.6)
c2 = c.twinx()
c2.plot(acc.t, acc.wq[:, 0] * 0.05, color="0.6", lw=0.8)         # 前进时 v_x = rω
c2.set_ylabel(r"$v_x/(\mathrm{m\cdot s^{-1}})$", labelpad=1, color="0.45")
c2.set_ylim(0, 1.3)
c2.set_yticks([0, 0.5, 1.0])
c2.tick_params(direction="in", colors="0.45", size=2.2)
c.set_xlim(0, 2.6)
c.set_ylim(-0.3, 1.0)
c.set_xlabel(r"$t/\mathrm{s}$", labelpad=1)
c.legend(loc="upper right", handlelength=1.5, prop=dict(family=["Times New Roman", "SimSun"], size=6),
         bbox_to_anchor=(1, 0.80), borderaxespad=0.2)
c.text(-0.3, 1.0, "(c)", transform=c.transAxes, ha="left", va="bottom")
fig.savefig(os.path.join(FIG, "fig_simscape.png"))
plt.close(fig)
print("saved")
