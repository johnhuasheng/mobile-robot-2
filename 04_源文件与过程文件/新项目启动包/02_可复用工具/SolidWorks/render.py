# -*- coding: utf-8 -*-
"""打开模型并按指定视角导出图片（白色背景、带边线上色）
用法：python render.py 模型路径 输出png [视图: iso/front/top/right/自定义 "rx,ry"] [显示模式]
"""
import math
import time
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from swlib import F, VARIANT, pythoncom, sw  # noqa: E402

path, out = sys.argv[1], sys.argv[2]
view = sys.argv[3] if len(sys.argv) > 3 else "iso"
mode = int(sys.argv[4]) if len(sys.argv) > 4 else 5

# 白色纯色背景
sw.SetUserPreferenceIntegerValue(305, 0)            # swColorsBackgroundAppearance_Plain
sw.SetUserPreferenceIntegerValue(99, 0xFFFFFF)      # 视区背景色
sw.SetUserPreferenceToggle(68, False)               # 关闭渐变
sw.SetUserPreferenceIntegerValue(44, 2)             # 高质量上色
sw.SetUserPreferenceToggle(198, True)               # 隐藏所有基准类型
e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
typ = 2 if path.upper().endswith("ASM") else 1
m = F(sw.OpenDoc6(path, typ, 1, "", e, w))
m = F(sw.ActivateDoc3(m.GetTitle(), False, 0, VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)))
if typ == 2:
    try:
        m.ResolveAllLightWeightComponents(False)
    except Exception:
        pass
m.ForceRebuild3(False)
time.sleep(2)
std = {"iso": 7, "front": 1, "top": 5, "right": 4, "left": 3, "back": 2, "tri": 8, "dim": 9}
if view in std:
    m.ShowNamedView2("", std[view])
else:  # "rx,ry"：从前视出发先绕竖直轴转 ry，再绕水平轴转 rx（度）
    rx, ry = [float(v) for v in view.split(",")]
    m.ShowNamedView2("", 1)
    av = m.ActiveView()
    av.RotateAboutCenter(0, math.radians(ry))
    av.RotateAboutCenter(math.radians(rx), 0)
av = m.ActiveView()
av.DisplayMode = mode
m.ViewZoomtofit2()
m.GraphicsRedraw2()
time.sleep(2)
m.ViewZoomtofit2()
m.GraphicsRedraw2()
err = m.SaveAs3(os.path.abspath(out), 0, 2)          # swSaveAsOptions_Copy
print("saved", out, err)
