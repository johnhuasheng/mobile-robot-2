# -*- coding: utf-8 -*-
"""论文图：velxio 电路截图（velxio仿真/circuit_full.png）去除开发板上的品牌字样后输出 figures/fig_circuit.png。
只覆盖板面丝印文字，元件、连线与引脚标注保持原样。"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = os.path.join(ROOT, "velxio仿真", "circuit_full.png")
dst = os.path.join(ROOT, "figures", "fig_circuit.png")

im = Image.open(src).convert("RGB")
d = ImageDraw.Draw(im)
BOX = (380, 522, 548, 558)                      # 板面品牌丝印所在区域（像素）
blue = im.getpixel((BOX[0] - 8, (BOX[1] + BOX[3]) // 2))
d.rectangle(BOX, fill=blue)
font = ImageFont.truetype(r"C:\Windows\Fonts\simsun.ttc", 24)
d.text(((BOX[0] + BOX[2]) / 2, (BOX[1] + BOX[3]) / 2), "主控板", font=font, fill=(235, 235, 235), anchor="mm")
im.save(dst)
print("saved", dst, "board colour", blue)
