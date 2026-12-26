# -*- coding: utf-8 -*-
"""SolidWorks API 轻量封装（Python + COM 后期绑定）
约定：所有零件草图均在“前视基准面”(XY) 上绘制，拉伸方向为 +Z；零件在装配体中的姿态由变换矩阵给定。
长度单位：函数参数均为 mm，内部换算为 m。
"""
import math
import os

import numpy as np
import pythoncom
import win32com.client as wc
from win32com.client import VARIANT

MM = 1e-3
sw = wc.Dispatch("SldWorks.Application")
sw.Visible = True
TPL_PART = sw.GetUserPreferenceStringValue(8)
TPL_ASM = sw.GetUserPreferenceStringValue(9)
NODISP = VARIANT(pythoncom.VT_DISPATCH, None)


ZERO_ARG = ("FirstFeature", "GetNextFeature", "GetTypeName2", "GetTitle", "ViewZoomtofit2", "GetMathUtility",
            "EditRebuild3", "GetPathName", "GetActiveObject", "ActiveView", "GetComponents", "GetBox",
            "CreateTransform", "GraphicsRedraw2")


def F(o):
    """后期绑定下把无参方法标记为方法调用（否则 win32com 会当作属性读取）"""
    if o is not None:
        for n in ZERO_ARG:
            try:
                o._FlagAsMethod(n)
            except Exception:
                pass
    return o


F(sw)


def darr(v):
    return VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [float(x) for x in v])


class Part:
    def __init__(self, name, color=(0.75, 0.75, 0.75), shine=0.4):
        self.name = name
        self.m = F(sw.NewDocument(TPL_PART, 0, 0, 0))
        self.sm = self.m.SketchManager
        self.fm = self.m.FeatureManager
        self.sm.AddToDB = True
        self.sm.DisplayWhenAdded = False
        self.planes = []
        f = F(self.m.FirstFeature())
        while f is not None:
            if f.GetTypeName2() == "RefPlane":
                self.planes.append(f)
            f = F(f.GetNextFeature())
        self.color = color
        self.shine = shine

    # ---------------- 草图 ----------------
    def sketch(self, plane=0):
        """plane: 0 前视(XY, 拉伸 +Z)；1 上视(XZ, 拉伸 +Y)；2 右视(YZ, 拉伸 +X)"""
        self.m.ClearSelection2(True)
        self.planes[plane].Select2(False, 0)
        self.sm.InsertSketch(True)
        return self

    def rrect(self, cx, cy, w, h, r):
        """圆角矩形（直线 + 三点圆弧）"""
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        k = r * (1 - math.sqrt(0.5))
        self.line(x0 + r, y0, x1 - r, y0).line(x1, y0 + r, x1, y1 - r)
        self.line(x1 - r, y1, x0 + r, y1).line(x0, y1 - r, x0, y0 + r)
        self.arc3((x1 - r, y0), (x1, y0 + r), (x1 - k, y0 + k))
        self.arc3((x1, y1 - r), (x1 - r, y1), (x1 - k, y1 - k))
        self.arc3((x0 + r, y1), (x0, y1 - r), (x0 + k, y1 - k))
        self.arc3((x0, y0 + r), (x0 + r, y0), (x0 + k, y0 + k))
        return self

    def fillet(self, pts, r):
        """选中经过给定点(mm)的各个面，对其全部边倒圆角 r(mm)"""
        self.m.ClearSelection2(True)
        ext = self.m.Extension
        for k, (x, y, z) in enumerate(pts):
            ok = ext.SelectByID2("", "FACE", x * MM, y * MM, z * MM, k > 0, 1, NODISP, 0)
            assert ok, "fillet face select failed in %s at %s" % (self.name, (x, y, z))
        E = VARIANT(pythoncom.VT_VARIANT, None)
        f = self.fm.FeatureFillet3(195, r * MM, 0, 0, 0, 0, 0, E, E, E, E, E, E, E)
        assert f is not None, "fillet failed in %s" % self.name
        return self

    def save_stl(self, path):
        """当前零件另存为 STL（单位 mm，二进制）"""
        sw.SetUserPreferenceToggle(69, True)
        sw.SetUserPreferenceIntegerValue(211, 0)
        sw.SetUserPreferenceIntegerValue(78, 2)
        return self.m.SaveAs3(path, 0, 1)

    def circle(self, x, y, r):
        self.sm.CreateCircleByRadius(x * MM, y * MM, 0, r * MM)
        return self

    def rect(self, x1, y1, x2, y2):
        self.sm.CreateCornerRectangle(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0)
        return self

    def crect(self, cx, cy, w, h):
        return self.rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)

    def line(self, x1, y1, x2, y2):
        self.sm.CreateLine(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0)
        return self

    def cline(self, x1, y1, x2, y2):
        self.sm.CreateCenterLine(x1 * MM, y1 * MM, 0, x2 * MM, y2 * MM, 0)
        return self

    def arc3(self, p1, p2, p3):
        self.sm.Create3PointArc(p1[0] * MM, p1[1] * MM, 0, p2[0] * MM, p2[1] * MM, 0, p3[0] * MM, p3[1] * MM, 0)
        return self

    def poly(self, pts, close=True):
        n = len(pts)
        for i in range(n if close else n - 1):
            a, b = pts[i], pts[(i + 1) % n]
            self.line(a[0], a[1], b[0], b[1])
        return self

    def slot(self, x1, y1, x2, y2, w):
        # 直槽口：两端半圆 + 两直线
        ang = math.atan2(y2 - y1, x2 - x1)
        nx, ny = -math.sin(ang) * w / 2, math.cos(ang) * w / 2
        self.line(x1 + nx, y1 + ny, x2 + nx, y2 + ny)
        self.line(x1 - nx, y1 - ny, x2 - nx, y2 - ny)
        self.arc3((x2 + nx, y2 + ny), (x2 - nx, y2 - ny), (x2 + math.cos(ang) * w / 2, y2 + math.sin(ang) * w / 2))
        self.arc3((x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x1 - math.cos(ang) * w / 2, y1 - math.sin(ang) * w / 2))
        return self

    def _close_sketch(self):
        self.sm.InsertSketch(True)
        self.m.ClearSelection2(True)
        sk = self.m.FeatureByPositionReverse(0)
        sk.Select2(False, 0)
        return sk

    # ---------------- 特征 ----------------
    def extrude(self, z0, z1):
        """拉伸草图，Z 从 z0 到 z1（mm）"""
        self._close_sketch()
        d = (z1 - z0) * MM
        t0, off, flip = (3, abs(z0) * MM, z0 < 0) if abs(z0) > 1e-9 else (0, 0.0, False)
        f = self.fm.FeatureExtrusion3(True, False, False, 0, 0, d, 0.0, False, False, False, False, 0.0, 0.0,
                                      False, False, False, False, True, True, True, t0, off, flip)
        assert f is not None, "extrude failed in %s" % self.name
        return self

    def cut(self):
        """贯穿切除（双向）"""
        sk = self._close_sketch()
        f = None
        # 依次尝试：两侧完全贯穿 / 单向贯穿(+) / 单向贯穿(反向)
        for sd, flip, t1, t2 in ((True, False, 9, 9), (False, False, 1, 1), (True, False, 1, 1), (True, True, 1, 1)):
            sk.Select2(False, 0)
            f = self.fm.FeatureCut4(sd, flip, False, t1, t2, 0.01, 0.01, False, False, False, False, 0.0, 0.0,
                                    False, False, False, False, False, True, True, True, True, False, 0, 0.0, False,
                                    False)
            if f is not None:
                break
        assert f is not None, "cut failed in %s" % self.name
        return self

    def cutmid(self, depth=500):
        """对称（中面）切除，总深 depth mm"""
        sk = self._close_sketch()
        f = self.fm.FeatureCut4(True, False, False, 6, 0, depth * MM, depth * MM, False, False, False, False, 0.0, 0.0,
                                False, False, False, False, False, True, True, True, True, False, 0, 0.0, False, False)
        assert f is not None, "cutmid failed in %s" % self.name
        return self

    def revolve(self):
        """绕草图中心线旋转 360°"""
        self._close_sketch()
        f = self.fm.FeatureRevolve2(True, True, False, False, False, False, 0, 0, 2 * math.pi, 0.0,
                                    False, False, 0.0, 0.0, 0, 0.0, 0.0, True, True, True)
        assert f is not None, "revolve failed in %s" % self.name
        return self

    def cyl(self, x, y, r, z0, z1):
        return self.sketch().circle(x, y, r).extrude(z0, z1)

    def box(self, cx, cy, w, h, z0, z1):
        return self.sketch().crect(cx, cy, w, h).extrude(z0, z1)

    def save(self, folder):
        c = self.color
        self.m.MaterialPropertyValues = darr([c[0], c[1], c[2], 1.0, 1.0, 0.5, self.shine, 0.0, 0.0])
        self.m.ForceRebuild3(False)
        self.m.ShowNamedView2("", 7)
        self.m.ViewZoomtofit2()
        path = os.path.join(folder, self.name + ".SLDPRT")
        err = self.m.SaveAs3(path, 0, 1)
        sw.CloseDoc(self.m.GetTitle())
        assert err == 0, "save err %s %s" % (path, err)
        return path


def export_stl(part_path, stl_path):
    """打开零件并另存为 STL（单位 mm、二进制、精细），保持零件自身坐标系"""
    sw.SetUserPreferenceToggle(69, True)      # swSTLBinaryFormat
    sw.SetUserPreferenceToggle(71, True)      # swSTLDontTranslateToPositive
    sw.SetUserPreferenceIntegerValue(211, 0)  # swExportStlUnits = mm
    sw.SetUserPreferenceIntegerValue(78, 2)   # swSTLQuality = fine
    e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
    m = F(sw.OpenDoc6(part_path, 1, 1, "", e, w))
    assert m is not None, part_path
    err = m.SaveAs3(stl_path, 0, 1)
    sw.CloseDoc(m.GetTitle())
    return err


# ---------------- 装配 ----------------
def rot(axis, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == "y":
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Asm:
    def __init__(self):
        self.m = F(sw.NewDocument(TPL_ASM, 0, 0, 0))
        self.mu = F(sw.GetMathUtility())
        self.comps = []
        self._title = self.m.GetTitle()
        self._opened = set()

    def add(self, path, R=np.eye(3), t=(0, 0, 0)):
        """R: 零件坐标 -> 装配坐标 的旋转矩阵（列向量约定），t: 平移 mm"""
        if path not in self._opened:
            e = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
            w = VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)
            sw.OpenDoc6(path, 2 if path.upper().endswith("ASM") else 1, 1, "", e, w)
            self._opened.add(path)
            self.m = F(sw.ActivateDoc3(self._title, False, 0, VARIANT(pythoncom.VT_BYREF | pythoncom.VT_I4, 0)))
        comp = F(self.m.AddComponent5(path, 0, "", False, "", 0, 0, 0))
        assert comp is not None, path
        R = np.asarray(R, float)
        # SolidWorks 变换数组为行向量约定：p' = p·M + T，故 M = Rᵀ
        M = R.T
        arr = list(M.flatten()) + [t[0] * MM, t[1] * MM, t[2] * MM, 1.0, 0.0, 0.0, 0.0]
        comp.Transform2 = self.mu.CreateTransform(darr(arr))
        self.comps.append(comp)
        return comp

    @property
    def title(self):
        return self._title

    def save(self, path):
        self.m.ForceRebuild3(False)
        err = self.m.SaveAs3(path, 0, 1)
        assert err == 0, ("asm save", err)
        self._title = self.m.GetTitle()
        return path
