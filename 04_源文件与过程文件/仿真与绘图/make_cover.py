# -*- coding: utf-8 -*-
"""按老师的封面模板（02_作业要求与模板/机器人技术B论文封面.doc）生成封面：python make_cover.py <out.docx>
只填题目，个人信息一律用【】占位符；模板版式（字体、下划线、空行）保持原样。"""
import os
import shutil
import sys
import tempfile

import docx
import win32com.client

from paper_content import TITLE

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "02_作业要求与模板", "机器人技术B论文封面.doc")
OUT = os.path.abspath(sys.argv[1])

tmpd = tempfile.mkdtemp()
tmp = os.path.join(tmpd, "cover.docx")
w = win32com.client.DispatchEx("Word.Application")
w.Visible = False
w.DisplayAlerts = 0
try:
    d = w.Documents.Open(SRC, False, True)       # 只读打开原始模板，另存副本
    d.SaveAs2(tmp, 16)
    d.Close(0)
finally:
    w.Quit()

doc = docx.Document(tmp)
ps = doc.paragraphs
ul = lambda p: [r for r in p.runs if r.underline]
assert ps[2].text.startswith("题目") and ps[7].text.startswith("学生姓名")
ul(ps[2])[0].text = " " + TITLE.replace("\n", "\n") + " "          # 在“设计与”后换行，避免词中折行
ul(ps[4])[0].text = "  【学院】  "
ul(ps[4])[1].text = "  【专业】  "
ul(ps[6])[0].text = "      【学号】      "
ul(ps[7])[0].text = "      【姓名】      "
runs = ps[12].runs
runs[0].text, runs[1].text, runs[2].text, runs[3].text = "", "【日期】", "", ""
# 题目占两行，删去日期前的两个模板空行，使日期仍留在第 1 页
for k in (11, 10):
    assert not ps[k].text.strip()
    ps[k]._p.getparent().remove(ps[k]._p)
doc.save(OUT)
shutil.rmtree(tmpd, ignore_errors=True)
print("saved", OUT)
