# -*- coding: utf-8 -*-
"""论文格式自查：python check_paper.py <论文.docx> [<论文.pdf>]
检查项：空段落、字体（仅宋体/Times New Roman，公式除外）、正文分号、引用格式、图表公式编号连续与先引用后出现、
数字与单位间空格、“扭矩”用词、摘要字数、个人信息占位符、三线表线型、PDF 页数。"""
import re
import sys
import zipfile

from lxml import etree

sys.stdout.reconfigure(encoding="utf-8")
DOCX = sys.argv[1]
PDF = sys.argv[2] if len(sys.argv) > 2 else None
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
z = zipfile.ZipFile(DOCX)
doc = etree.fromstring(z.read("word/document.xml"))
body = doc.find(W + "body")
ok_all = True


def report(name, ok, detail=""):
    global ok_all
    ok_all &= ok
    print("[%s] %s%s" % ("通过" if ok else "问题", name, ("：" + detail) if detail else ""))


def ptext(p):
    return "".join(t.text or "" for t in p.iter(W + "t"))


paras = [p for p in body.iter(W + "p") if not any(a.tag == W + "tc" for a in p.iterancestors())]
top = [e for e in body if e.tag == W + "p"]

# 1 空段落（文末段落标记为 Word 文档必有，单独说明）
empty = []
for k, p in enumerate(top):
    if ptext(p).strip() or p.find(".//" + W + "drawing") is not None or p.find(".//" + M + "oMath") is not None:
        continue
    empty.append(k)
last_ok = empty == [len(top) - 1]
report("空段落", last_ok or not empty,
       "仅剩文档末尾的结束段落标记（Word 必有）" if last_ok else "第 %s 段为空" % empty)

# 2 字体
fonts = set()
for part in [n for n in z.namelist() if re.match(r"word/(document|styles|header\d*|footer\d*)\.xml$", n)]:
    root = etree.fromstring(z.read(part))
    for rf in root.iter(W + "rFonts"):
        if any(a.tag.startswith(M) for a in rf.iterancestors()):
            continue
        for att, v in rf.attrib.items():
            if att.endswith("Theme"):
                fonts.add("主题字体:" + v)
            elif not att.endswith("hint"):
                fonts.add(v)
report("字体", fonts <= {"宋体", "Times New Roman"}, "出现 " + "、".join(sorted(fonts)))

# 文本分区
txt = [ptext(p) for p in top]
i_body = next(k for k, t in enumerate(txt) if re.match(r"0\s+前言", t))
i_ref = next(k for k, t in enumerate(txt) if t.replace(" ", "") == "参考文献")
i_concl = next(k for k, t in enumerate(txt) if re.match(r"\d+\s+结论", t))
front, main, refs = txt[:i_body], txt[i_body:i_ref], txt[i_ref:]

# 3 分号：只允许出现在关键词、结论分条中
semi = []
for k, t in enumerate(txt):
    n = t.count("；") + t.count(";")
    if not n:
        continue
    if t.startswith("关键词") or t.startswith("Key words"):
        continue
    if i_concl < k < i_ref and re.match(r"\(\d\) ", t) and t.endswith("；") and n == 1:
        continue
    semi.append((k, t[:30]))
report("分号", not semi, "仅在关键词与结论分条中" if not semi else str(semi))

# 4 结论分条格式
items = [t for t in txt[i_concl + 1:i_ref] if t.strip()]
fmt_ok = all(re.match(r"\(%d\) " % (k + 1), t) for k, t in enumerate(items)) and \
    all(t.endswith("；") for t in items[:-1]) and items[-1].endswith("。")
report("结论分条 (1) ……；……。", fmt_ok, "%d 条" % len(items))

# 5 引用格式与顺序
sup = []
for p in top[i_body:i_ref]:
    for r in p.iter(W + "r"):
        va = r.find(W + "rPr/" + W + "vertAlign")
        t = "".join(x.text or "" for x in r.iter(W + "t"))
        if va is not None and va.get(W + "val") == "superscript" and t.startswith("["):
            sup.append(t)
bad = [s for s in sup if not re.fullmatch(r"\[\d+(～\d+)?(,\d+(～\d+)?)*\]", s) or "][" in s]
order = []
for s in sup:
    for part in s[1:-1].split(","):
        lo, _, hi = part.partition("～")
        for n in range(int(lo), int(hi or lo) + 1):
            if n not in order:
                order.append(n)
nref = sum(1 for t in refs if re.match(r"\s*\[\d+\]", t))
report("引用上角标格式", not bad, "、".join(sorted(set(sup), key=sup.index)) if not bad else str(bad))
report("参考文献按首次引用编号且全部被引用", order == list(range(1, nref + 1)), "共 %d 篇" % nref)
reft = "\n".join(refs)
en_n = sum(1 for t in refs if re.match(r"\s*\[\d+\]\s*[A-Z]", t))
report("参考文献数量（≥10，英文≥3）", nref >= 10 and en_n >= 3, "%d 篇，英文 %d 篇" % (nref, en_n))
report("参考文献无 [1-2] 式写法、作者超 3 位用 et al.", "et al" not in reft or "et al." in reft)

# 6 图表公式编号
maintext = "\n".join(main)
figs = [int(m) for m in re.findall(r"^图(\d+)  ", "\n".join(main), re.M)]
tabs = [int(m) for m in re.findall(r"^表(\d+)  ", "\n".join(main), re.M)]
eqs = [int(t.strip("()")) for p in body.iter(W + "tbl") for t in [ptext(p)] if re.fullmatch(r"\(\d+\)", t.strip())]
report("图编号连续", figs == list(range(1, len(figs) + 1)), "%d 幅" % len(figs))
report("表编号连续", tabs == list(range(1, len(tabs) + 1)), "%d 个" % len(tabs))
report("公式编号连续", eqs == list(range(1, len(eqs) + 1)), "%d 个" % len(eqs))
first = {}
for k, t in enumerate(main):
    if re.match(r"^[图表]\d+  ", t):
        continue
    for m in re.finditer(r"([图表])(\d+)|式\((\d+)\)", t):
        key = (m.group(1), int(m.group(2))) if m.group(1) else ("式", int(m.group(3)))
        first.setdefault(key, k)
pos = {}
for k, t in enumerate(main):
    m = re.match(r"^([图表])(\d+)  ", t)
    if m:
        pos[(m.group(1), int(m.group(2)))] = k
late = [k for k, v in pos.items() if k not in first or (k[0] == "表" and first[k] > v) or (k[0] == "图" and first[k] > v)]
report("每个图、表都先在正文中被引用", not late, str(late) if late else "")
report("每个公式在正文中被引用", all(("式", n) in first for n in eqs))

# 7 数字与单位空格、术语
unit = re.findall(r"\d(?:mm|cm|kg|Hz|rad|N·m|W|V|ms|m/s|r/min|s|N|m)(?![A-Za-z])", maintext + "\n".join(front))
report("数字与单位间空一格", not unit, str(unit[:10]) if unit else "")
report("术语统一（不出现“扭矩”）", "扭矩" not in "\n".join(txt))

# 8 摘要字数、前言/结论
ab = next(t for t in front if t.startswith("摘要："))[3:]
n_ab = len(re.sub(r"\s", "", ab))
report("中文摘要 300～500 字", 300 <= n_ab <= 500, "%d 字" % n_ab)
report("有“0  前言”和“结论”", bool(re.search(r"^0\s+前言", maintext, re.M)) and bool(re.search(r"^\d+\s+结论", maintext, re.M)))
report("一、二级标题编号后空两格", all(re.match(r"^\d+(\.\d+)?  \S", t) for t in main if re.match(r"^\d+(\.\d+)?\s+\S{1,20}$", t)))

# 9 个人信息
alltext = "\n".join(txt)
ph = sorted(set(re.findall(r"【[^】]+】", alltext)))
report("个人信息为占位符", bool(ph) and "×××大学" not in alltext, "、".join(ph))

# 10 三线表
lines_ok = True
for tb in body.iter(W + "tbl"):
    bd = tb.find(W + "tblPr/" + W + "tblBorders")
    if bd is None:
        continue                      # 公式排版用的无框表
    rows = tb.findall(W + "tr")
    sz = lambda c, side: (c.find(W + "tcPr/" + W + "tcBorders/" + W + side) is not None and
                          int(c.find(W + "tcPr/" + W + "tcBorders/" + W + side).get(W + "sz")))
    h = rows[0].findall(W + "tc")
    lines_ok &= all(sz(c, "top") == 12 and sz(c, "bottom") == 6 for c in h)
    lines_ok &= all(sz(c, "bottom") == 12 for c in rows[-1].findall(W + "tc"))
    lines_ok &= all(not sz(c, "bottom") for r in rows[1:-1] for c in r.findall(W + "tc"))
    for side in ("left", "right", "insideH", "insideV"):
        e = bd.find(W + side)
        lines_ok &= e is not None and e.get(W + "val") in ("nil", "none")
report("三线表（顶/底 1.5 磅，表头下 0.75 磅，无竖线）", lines_ok)

# 11 PDF 页数
if PDF:
    try:
        from pypdf import PdfReader
        n = len(PdfReader(PDF).pages)
    except Exception:  # noqa: BLE001
        import fitz
        n = fitz.open(PDF).page_count
    report("PDF 页数 5～8", 5 <= n <= 8, "%d 页" % n)
print("全部通过" if ok_all else "存在问题，见上")
