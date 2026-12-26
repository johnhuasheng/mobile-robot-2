# -*- coding: utf-8 -*-
"""论文插图统一样式：600 dpi，宋体 + Times New Roman，7 pt，刻度朝内，单栏宽约 8 cm"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
ML = os.path.join(ROOT, "MATLAB仿真")
VX = os.path.join(ROOT, "velxio仿真")
SW = os.path.join(ROOT, "SolidWorks模型")
os.makedirs(FIG, exist_ok=True)

plt.rcParams.update({
    "font.family": ["Times New Roman", "SimSun"], "mathtext.fontset": "custom",
    "mathtext.rm": "Times New Roman", "mathtext.it": "Times New Roman:italic", "mathtext.bf": "Times New Roman:bold",
    "mathtext.bfit": "Times New Roman:italic:bold", "mathtext.fallback": "stix",
    "font.size": 7, "axes.linewidth": 0.6, "lines.linewidth": 0.8,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "xtick.major.size": 2.2, "ytick.major.size": 2.2, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "legend.frameon": False, "legend.fontsize": 6, "axes.unicode_minus": False, "savefig.dpi": 600,
})
CM = 1 / 2.54
ZH = dict(family=["Times New Roman", "SimSun"])   # 西文 Times New Roman，中文回退宋体
LS = ["-", "--", "-.", ":"]
GR = ["k", "0.35", "0.55", "0.7"]


def panel(ax, s, x=-0.16, y=1.0):
    ax.text(x, y, s, transform=ax.transAxes, ha="left", va="bottom")


def save(fig, name):
    p = os.path.join(FIG, name)
    fig.savefig(p)
    plt.close(fig)
    print("saved", p)
    return p
