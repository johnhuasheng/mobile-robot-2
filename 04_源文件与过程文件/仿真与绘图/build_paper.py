# -*- coding: utf-8 -*-
"""按《机械工程学报》模板生成课程论文：python build_paper.py <template.docx> <out.docx>
内容见 paper_content.py。排版引擎（XML 工具与组装部分）在 02_可复用工具/论文生成/build_paper_参考.py 基础上修改：
  - parse_math 增加 \\h{}（加帽）与 \\t{}（加波浪），矩阵括号改为圆括号（pmatrix）；
  - 引文上标按 [1,2]、[3～5] 格式输出；
  - 三线表：顶线、底线 1.5 磅，表头下细线 0.75 磅，无竖线；
  - 不使用空段落，间距全部用段前段后设置；
  - 保存后统一字体：中文宋体，西文与数字 Times New Roman（Word 公式保持 Cambria Math），并清除模板遗留的嵌入对象。"""
import copy
import io
import os
import re
import sys
import zipfile

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm
from latex2mathml.converter import convert as l2m
from lxml import etree

from paper_content import (ABSTRACT, AFFIL, AUTHOR, BIO, BODY, CLC, EN_ABSTRACT, EN_AFFIL, EN_AUTHOR, EN_KEYWORDS,
                           EN_TITLE, KEYWORDS, REFS, TITLE, cite_nums)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
TEMPLATE = sys.argv[1]
OUT = sys.argv[2]
XSL = etree.XSLT(etree.parse(r"C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"))
W = nsdecls("w")
WNS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
MNS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
SONG, TNR = "宋体", "Times New Roman"


# =====================================================================
# XML 工具
# =====================================================================
def rpr(sz=None, szcs=None, b=False, i=False, bfalse=False, ifalse=False, vert=None, hint=True, extra=""):
    f = ['<w:rFonts w:ascii="%s" w:hAnsi="%s" w:eastAsia="%s" w:cs="%s"%s/>'
         % (TNR, TNR, SONG, TNR, ' w:hint="eastAsia"' if hint else "")]
    if b:
        f.append("<w:b/><w:bCs/>")
    if bfalse:
        f.append('<w:b w:val="0"/>')
    if i:
        f.append("<w:i/><w:iCs/>")
    if ifalse:
        f.append('<w:i w:val="0"/>')
    f.append(extra)
    if sz:
        f.append('<w:sz w:val="%d"/>' % sz)
    if szcs:
        f.append('<w:szCs w:val="%d"/>' % szcs)
    if vert:
        f.append('<w:vertAlign w:val="%s"/>' % vert)
    return "<w:rPr>%s</w:rPr>" % "".join(f)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def run_xml(text, rp):
    parts = text.split("\t")
    out = []
    for k, p in enumerate(parts):
        if k:
            out.append("<w:tab/>")
        if p:
            out.append('<w:t xml:space="preserve">%s</w:t>' % esc(p))
    return "<w:r>%s%s</w:r>" % (rp, "".join(out))


GREEK = "αβγδεηθλμνξπρστφψωΔΩΦΓΣΘ"


def parse_math(s, flags=None):
    """$...$ 内部 -> [(text, set(flags))]；字母斜体，\\r{} 正体，\\b{} 黑斜体，\\d{} 加点，_ / ^ 下上标"""
    flags = set(flags or [])
    out = []
    k = 0
    while k < len(s):
        c = s[k]
        if c == "\\":
            m = re.match(r"\\(r|b|d|h|t)\{", s[k:])
            cmd = m.group(1)
            depth, j = 1, k + len(m.group(0))
            st = j
            while depth:
                if s[j] == "{":
                    depth += 1
                elif s[j] == "}":
                    depth -= 1
                j += 1
            inner = s[st:j - 1]
            if cmd == "r":
                out.append((inner, flags | {"up"}))
            elif cmd == "b":
                out += parse_math(inner, flags | {"bold"})
            else:  # 加点/加帽/加波浪：在被修饰字符后加组合字符
                sub = parse_math(inner, flags)
                t, fl = sub[-1]
                sub[-1] = (t + {"d": "\u0307", "h": "\u0302", "t": "\u0303"}[cmd], fl)
                out += sub
            k = j
        elif c in "_^":
            fl = flags | {"sub" if c == "_" else "sup"}
            if s[k + 1] == "{":
                depth, j = 1, k + 2
                while depth:
                    if s[j] == "{":
                        depth += 1
                    elif s[j] == "}":
                        depth -= 1
                    j += 1
                out += parse_math(s[k + 2:j - 1], fl)
                k = j
            else:
                out += parse_math(s[k + 1], fl)
                k += 2
        else:
            it = (c.isascii() and c.isalpha()) or (c in GREEK and c.islower())
            if "up" in flags:
                it = False
            out.append((c, flags | ({"it"} if it else set())))
            k += 1
    return out


def fmt_cite(g):
    """引文编号：连续两篇写 1,2，三篇及以上写 3～5，混合写 2,3～5,10"""
    nums = sorted(set(cite_nums(g)))
    groups = []
    for n in nums:
        if groups and n == groups[-1][-1] + 1:
            groups[-1].append(n)
        else:
            groups.append([n])
    parts = []
    for gr in groups:
        parts += ["%d～%d" % (gr[0], gr[-1])] if len(gr) >= 3 else [str(x) for x in gr]
    return "[" + ",".join(parts) + "]"


def markup_runs(text, base):
    """base: dict(sz, szcs) ；返回 run xml 列表"""
    segs = []
    for tok in re.split(r"(\$[^$]+\$|@\[[^\]]+\])", text):
        if not tok:
            continue
        if tok.startswith("$"):
            for t, fl in parse_math(tok[1:-1]):
                segs.append((t, frozenset((fl - {"up"}) | {"math"})))
        elif tok.startswith("@["):
            segs.append((fmt_cite(tok[2:-1]), frozenset({"sup"})))
        else:
            # 中点、度、正负号等用西文字体（宋体下“A·h”“45°”显示异常或过宽）
            for sub in re.split(r"([·°±])", tok):
                if sub:
                    segs.append((sub, frozenset({"math"}) if sub in "·°±" else frozenset()))
    # 合并相同格式
    merged = []
    for t, fl in segs:
        if merged and merged[-1][1] == fl:
            merged[-1] = (merged[-1][0] + t, fl)
        else:
            merged.append((t, fl))
    xs = []
    for t, fl in merged:
        rp = rpr(sz=base.get("sz"), szcs=base.get("szcs"), b="bold" in fl, i=("it" in fl or "bold" in fl),
                 vert="subscript" if "sub" in fl else ("superscript" if "sup" in fl else None),
                 extra=base.get("extra", ""), hint="math" not in fl)  # 数学符号（含希腊字母）用 Times New Roman
        xs.append(run_xml(t, rp))
    return xs


def P(ppr, runs):
    return parse_xml("<w:p %s>%s%s</w:p>" % (W, ppr, "".join(runs)))


PPR_BODY = ('<w:pPr><w:topLinePunct/><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/>'
            '<w:spacing w:line="315" w:lineRule="atLeast"/><w:ind w:firstLine="425"/>'
            '<w:rPr><w:szCs w:val="21"/></w:rPr></w:pPr>')
PPR_H2 = ('<w:pPr><w:keepNext/><w:topLinePunct/><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/>'
          '<w:spacing w:before="60" w:line="315" w:lineRule="atLeast"/></w:pPr>')
PPR_H1 = '<w:pPr><w:pStyle w:val="2"/></w:pPr>'
PPR_FIG = '<w:pPr><w:pStyle w:val="80"/><w:keepNext/><w:spacing w:before="100" w:line="240" w:lineRule="auto"/></w:pPr>'
PPR_CAP = '<w:pPr><w:pStyle w:val="90"/></w:pPr>'
PPR_CAP_KEEP = '<w:pPr><w:pStyle w:val="90"/><w:keepNext/></w:pPr>'
PPR_TABCAP = '<w:pPr><w:pStyle w:val="aff5"/><w:keepNext/><w:spacing w:before="120" w:after="60"/></w:pPr>'
PPR_REF = ('<w:pPr><w:topLinePunct/><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/>'
           '<w:spacing w:line="240" w:lineRule="atLeast"/><w:ind w:left="442" w:hanging="442"/>'
           '<w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:pPr>')


def omml(latex):
    # latex2mathml 会丢失单字母 \mathrm 的正体属性，改用 \text（OMML 中为正体普通文本）
    latex = re.sub(r"\\mathrm\{(\w)\}", r"\\text{\1}", latex)
    # 矩阵括号统一用圆括号（模板要求），并用 \left( \right) 定界符使括号随矩阵伸缩（OMML m:d）
    latex = latex.replace(r"\begin{pmatrix}", r"\left(\begin{matrix}").replace(r"\end{pmatrix}", r"\end{matrix}\right)")
    mml = l2m(latex)
    root = XSL(etree.fromstring(mml.encode("utf-8"))).getroot()
    # \dot 被转换为上限结构 limUpp，改为 OMML 重音 m:acc
    M = "{%s}" % MNS
    for lu in list(root.iter(M + "limUpp")):
        lim = lu.find(M + "lim")
        if "".join(lim.itertext()).strip() in ("\u02d9", "\u0307", "."):
            acc = etree.Element(M + "acc")
            pr = etree.SubElement(acc, M + "accPr")
            etree.SubElement(pr, M + "chr").set(M + "val", "\u0307")
            acc.append(lu.find(M + "e"))
            lu.getparent().replace(lu, acc)
    tnr_runs(root)
    return root


SPACED_OPS = set("=≈≤≥→←+−×<>")
FUNC_NAMES = {"sin", "cos", "tan", "tanh", "arctan", "max", "min", "diag", "exp", "ln", "sgn", "sat", "lim", "atan"}
UPRIGHT_GREEK = set("ΓΔΘΛΞΠΣΦΨΩ")
OP_SPACE = " "          # 四分之一全角空格：普通文本模式下没有数学间距，二元运算符两侧手动补空


def tnr_runs(root):
    """公式字体按老师要求显示为 Times New Roman：每个 m:r 设为普通文本（m:nor），并写明字体；
    变量（拉丁、希腊字母）斜体，数字、运算符、\\mathrm/\\text 描述性下标与函数名正体，\\boldsymbol 粗斜体。"""
    M, W = "{%s}" % MNS, "{%s}" % WNS

    def mrun(text):
        r = etree.Element(M + "r")
        etree.SubElement(r, M + "t").text = text
        return r

    # 定界符 m:d：分隔符（XSL 会把括号内的 + − 变成 sepChr）和单行括号由数学字体绘制，
    # 改为普通文本字符；含分式、矩阵、求和等多行结构的括号保留为可伸缩定界符
    TALL = ("f", "m", "nary", "eqArr", "limLow", "limUpp", "box", "borderBox")
    for d in list(root.iter(M + "d")):
        dpr = d.find(M + "dPr")
        val = lambda tag, dflt: (dpr.find(M + tag).get(M + "val", "") if dpr is not None and dpr.find(M + tag) is not None
                                 else dflt)
        es = d.findall(M + "e")
        if len(es) > 1:
            sep = val("sepChr", "|")
            for e in es[1:]:
                es[0].append(mrun(sep))
                for ch in list(e):
                    es[0].append(ch)
                d.remove(e)
            if dpr is not None and dpr.find(M + "sepChr") is not None:
                dpr.remove(dpr.find(M + "sepChr"))
        e = es[0]
        if not any(x.tag in tuple(M + t for t in TALL) for x in e.iter()):
            beg, end_ = val("begChr", "("), val("endChr", ")")
            parent, idx = d.getparent(), d.getparent().index(d)
            items = ([mrun(beg)] if beg else []) + [x for x in e if x.tag != M + "ctrlPr"] + ([mrun(end_)] if end_ else [])
            parent.remove(d)
            for k, it in enumerate(items):
                parent.insert(idx + k, it)

    for r in list(root.iter(M + "r")):
        t = r.find(M + "t")
        if t is None or not t.text:
            continue
        mrp = r.find(M + "rPr")
        sty_el = mrp.find(M + "sty") if mrp is not None else None
        sty = sty_el.get(M + "val") if sty_el is not None else None
        was_nor = mrp is not None and mrp.find(M + "nor") is not None
        # XSL 会把相邻的 mi/mo/mn 合并为一个 m:r（如“m(”“k+1”“−r”），逐个记号判断正斜体
        toks = []                                         # (文字, 斜体, 粗体)
        for tok in re.findall(r"[A-Za-z]+|[\u0370-\u03FF]|\s+|.", t.text):
            is_letter = tok[0].isalpha()
            if was_nor or sty == "p":
                it, bd = False, False
            elif sty in ("b", "bi"):
                it, bd = is_letter and tok[0] not in UPRIGHT_GREEK, True
            elif is_letter and tok in FUNC_NAMES:
                if toks and toks[-1][0][-1:].isalnum():
                    toks.append(("\u2006", False, False))      # 函数名与前后变量之间留六分之一全角空
                toks.append((tok, False, False))
                toks.append(("\u2006", False, False))
                continue
            elif is_letter and len(tok) > 1 and tok.isascii():
                toks += [(c, True, False) for c in tok]
                continue
            else:
                it, bd = is_letter and tok[0] not in UPRIGHT_GREEK, False
            toks.append((tok, it, bd))
        # 二元运算符两侧补空（一元负号、括号或运算符之后不补）
        prev = r.getprevious()
        prev_t = "".join(prev.itertext()).strip() if prev is not None and prev.tag == M + "r" else None
        last = None if (prev is None or prev.tag in (M + "rPr", M + "ctrlPr")) else (prev_t[-1:] if prev_t else "x")
        out = []
        in_script = any(a.tag in (M + "sub", M + "sup", M + "lim", M + "deg") for a in r.iterancestors())
        for tok, it, bd in toks:
            if in_script:
                pass
            elif tok in SPACED_OPS and last is not None and last not in "([{|,=+−×<>≤≥≈→←" + OP_SPACE:
                tok = OP_SPACE + tok + OP_SPACE
            elif tok == ",":
                tok = "," + OP_SPACE
            if tok.strip():
                last = tok.strip()[-1]
            if out and out[-1][1:] == (it, bd):
                out[-1] = (out[-1][0] + tok, it, bd)
            else:
                out.append((tok, it, bd))
        for tok, it, bd in out:
            nr = etree.Element(M + "r")
            etree.SubElement(etree.SubElement(nr, M + "rPr"), M + "nor")
            wrp = etree.SubElement(nr, W + "rPr")
            rf = etree.SubElement(wrp, W + "rFonts")
            for att, val in (("ascii", TNR), ("hAnsi", TNR), ("cs", TNR), ("eastAsia", SONG)):
                rf.set(W + att, val)
            if bd:
                etree.SubElement(wrp, W + "b")
            if it:
                etree.SubElement(wrp, W + "i")
            nt = etree.SubElement(nr, M + "t")
            nt.text = tok
            nt.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            r.addprevious(nr)
        r.getparent().remove(r)

eq_no = [0]
fig_no = [0]
tab_no = [0]
DATA_TABLES = []          # 三线表（用于给表后元素加段前距）


def build_eq(latex):
    """显示公式：无框两单元格表格，左格为居中的显示公式（oMathPara），右格为右对齐编号"""
    eq_no[0] += 1
    om = omml(latex)
    tbl = parse_xml(
        '<w:tbl %s><w:tblPr><w:tblW w:w="4636" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
        '<w:tblCellMar><w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar>'
        '<w:tblLook w:val="0000"/></w:tblPr><w:tblGrid><w:gridCol w:w="4136"/><w:gridCol w:w="500"/></w:tblGrid>'
        '<w:tr><w:trPr><w:cantSplit/></w:trPr>'
        '<w:tc><w:tcPr><w:tcW w:w="4136" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
        '<w:p><w:pPr><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/><w:spacing w:before="30" w:after="30" '
        'w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr></w:p></w:tc>'
        '<w:tc><w:tcPr><w:tcW w:w="500" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
        '<w:p><w:pPr><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/><w:spacing w:line="240" w:lineRule="auto"/>'
        '<w:jc w:val="right"/></w:pPr>%s</w:p></w:tc></w:tr></w:tbl>' % (W, run_xml("(%d)" % eq_no[0], rpr(hint=False))))
    p = tbl.findall(".//" + qn("w:p"))[0]
    para = etree.SubElement(p, "{%s}oMathPara" % MNS)
    ppr = etree.SubElement(para, "{%s}oMathParaPr" % MNS)
    etree.SubElement(ppr, "{%s}jc" % MNS).set("{%s}val" % MNS, "center")
    para.append(copy.deepcopy(om))
    return [tbl]


def build_fig(doc, fname, cap, width_cm, legend=None):
    fig_no[0] += 1
    tmp = doc.add_paragraph()
    tmp.add_run().add_picture(os.path.join(FIG, fname), width=Cm(width_cm))
    drawing_r = tmp._p.findall(qn("w:r"))[0]
    tmp._p.getparent().remove(tmp._p)
    p = P(PPR_FIG, [])
    p.append(drawing_r)
    cap_p = P(PPR_CAP_KEEP if legend else PPR_CAP, [run_xml("图%d  " % fig_no[0], rpr()), *markup_runs(cap, {})])
    if not legend:
        return [p, cap_p]
    # 分图说明，小五号、居中、两侧缩进
    leg_p = P('<w:pPr><w:pStyle w:val="90"/><w:spacing w:before="0" w:after="60" w:line="220" w:lineRule="atLeast"/>'
              '<w:ind w:left="240" w:right="240"/><w:jc w:val="both"/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:pPr>',
              markup_runs(legend, {"sz": 15, "szcs": 15}))
    return [p, cap_p, leg_p]


def cell_xml(text, w, top=None, bottom=None, keep=True):
    b = ""
    if top or bottom:
        b = "<w:tcBorders>%s%s</w:tcBorders>" % (
            '<w:top w:val="single" w:sz="%d" w:space="0" w:color="auto"/>' % top if top else "",
            '<w:bottom w:val="single" w:sz="%d" w:space="0" w:color="auto"/>' % bottom if bottom else "")
    runs = markup_runs(text, {"sz": 15, "szcs": 15})
    return ('<w:tc><w:tcPr><w:tcW w:w="%d" w:type="dxa"/>%s<w:vAlign w:val="center"/></w:tcPr>'
            '<w:p><w:pPr>%s<w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/><w:spacing w:before="20" w:after="20" '
            'w:line="240" w:lineRule="auto"/><w:jc w:val="center"/><w:rPr><w:sz w:val="15"/></w:rPr></w:pPr>%s</w:p></w:tc>'
            % (w, b, "<w:keepNext/>" if keep else "", "".join(runs)))


LINE_THICK, LINE_THIN = 12, 6   # 1/8 磅：12 = 1.5 磅，6 = 0.75 磅


def build_table(cap, head, rows, widths):
    """三线表：顶线、底线 1.5 磅，表头下 0.75 磅，无竖线和其他横线；整表不跨页"""
    tab_no[0] += 1
    cap_p = P(PPR_TABCAP, [run_xml("表%d  " % tab_no[0], rpr()), *markup_runs(cap, {})])
    grid = "".join('<w:gridCol w:w="%d"/>' % w for w in widths)
    trs = ["<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>%s</w:tr>" %
           "".join(cell_xml(h, w, top=LINE_THICK, bottom=LINE_THIN) for h, w in zip(head, widths))]
    for k, row in enumerate(rows):
        last = k == len(rows) - 1
        trs.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>%s</w:tr>" %
                   "".join(cell_xml(c, w, bottom=LINE_THICK if last else None, keep=not last) for c, w in zip(row, widths)))
    none = '<w:%s w:val="nil"/>'
    tbl = parse_xml(
        '<w:tbl %s><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="%d" w:space="0" w:color="auto"/>%s'
        '<w:bottom w:val="single" w:sz="%d" w:space="0" w:color="auto"/>%s%s%s</w:tblBorders>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="46" w:type="dxa"/><w:right w:w="46" w:type="dxa"/>'
        '</w:tblCellMar><w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>%s</w:tblGrid>%s</w:tbl>'
        % (W, sum(widths), LINE_THICK, none % "left", LINE_THICK, none % "right", none % "insideH", none % "insideV",
           grid, "".join(trs)))
    DATA_TABLES.append(tbl)
    return [cap_p, tbl]


def set_spacing(p_el, **kw):
    """设置段落 w:spacing 的 before/after 等属性（缺省则新建）"""
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = parse_xml("<w:pPr %s/>" % W)
        p_el.insert(0, ppr)
    sp = ppr.find(qn("w:spacing"))
    if sp is None:
        sp = parse_xml("<w:spacing %s/>" % W)
        # w:spacing 须位于 pStyle/keepNext/.../snapToGrid 之后、ind/jc/rPr 之前
        anchor = None
        for tag in ("w:ind", "w:jc", "w:textAlignment", "w:rPr", "w:sectPr"):
            anchor = ppr.find(qn(tag))
            if anchor is not None:
                break
        if anchor is not None:
            anchor.addprevious(sp)
        else:
            ppr.append(sp)
    for k, v in kw.items():
        sp.set(qn("w:" + k), str(v))


# =====================================================================
# 组装
# =====================================================================
doc = docx.Document(TEMPLATE)
body = doc.element.body
ps = list(doc.paragraphs)


def set_runs(p, runs_xml):
    for r in list(p._p):
        if r.tag != qn("w:pPr"):
            p._p.remove(r)
    for x in runs_xml:
        p._p.append(parse_xml(x.replace("<w:r>", "<w:r %s>" % W, 1)))


# 中文题名（二号，加粗）
set_runs(ps[1], sum([([run_xml(x, rpr(b=True))] if k == 0 else ["<w:r><w:br/></w:r>", run_xml(x, rpr(b=True))])
                    for k, x in enumerate(TITLE.split("\n"))], []))
# 作者、单位
set_runs(ps[2], [run_xml(AUTHOR, rpr(szcs=28))])
set_runs(ps[3], [run_xml(AFFIL, rpr())])
# 摘要、关键词、分类号（标签加粗）
set_runs(ps[6], [run_xml("摘要：", rpr(sz=18, b=True))] + markup_runs(ABSTRACT, {"sz": 18, "szcs": 18}))
set_runs(ps[7], [run_xml("关键词：", rpr(sz=18, szcs=21, b=True)), run_xml(KEYWORDS, rpr(sz=18, szcs=21))])
set_runs(ps[8], [run_xml("中图分类号：", rpr(sz=18, szcs=21, b=True)), run_xml(CLC, rpr(sz=18, hint=False))])
# 英文
set_runs(ps[10], [run_xml(EN_TITLE, rpr(sz=30, szcs=30))])
set_runs(ps[12], [run_xml(EN_AUTHOR, rpr(sz=24, szcs=24, ifalse=True, extra="<w:iCs/>"))])
set_runs(ps[13], [run_xml(EN_AFFIL, rpr(ifalse=True, extra="<w:iCs/>"))])
set_runs(ps[16], [run_xml("Abstract：", rpr(sz=18))] +
         markup_runs(EN_ABSTRACT, {"sz": 18, "szcs": 18, "extra": '<w:b w:val="0"/>'}))
set_runs(ps[17], [run_xml("Key words：", rpr(sz=18, szcs=18, b=True)), run_xml(EN_KEYWORDS, rpr(sz=18, szcs=18))])
# 模板首页的空行改为段前段后间距（数值与原空行高度相当）
set_spacing(ps[1]._p, before=320)
set_spacing(ps[3]._p, after=240)
set_spacing(ps[8]._p, after=280)
set_spacing(ps[12]._p, before=200)
set_spacing(ps[13]._p, after=200)
set_spacing(ps[17]._p, after=300)
# 单栏节的分节符并入英文关键词段落，删除空段
sect1 = ps[19]._p.find(qn("w:pPr")).find(qn("w:sectPr"))
ps[17]._p.find(qn("w:pPr")).append(sect1)
for k in (0, 4, 5, 9, 11, 14, 15, 18, 19):
    ps[k]._p.getparent().remove(ps[k]._p)
# 首节页码从 1 开始
for pg in body.iter(qn("w:pgNumType")):
    pg.set(qn("w:start"), "1")

# 删除模板正文（第 20 段 ~ 第 185 段及其间表格），第 186 段为两栏节的分节符段
start, end = ps[20]._p, ps[186]._p
el = start
to_del = []
while el is not end:
    to_del.append(el)
    el = el.getnext()
for e in to_del:
    body.remove(e)
sect2 = end.find(qn("w:pPr")).find(qn("w:sectPr"))

# 图号自动编号：正文中以 图{文件名去前缀} 引用
FIGNUM = {}
for blk in BODY:
    if blk[0] == "fig":
        FIGNUM[blk[1][4:-4]] = len(FIGNUM) + 1


def figref(t):
    return re.sub(r"图\{(\w+)\}", lambda m: "图%d" % FIGNUM[m.group(1)], t)


new = []
for blk in BODY:
    kind = blk[0]
    if kind == "h1":
        new.append(P(PPR_H1, [run_xml(blk[1] + "  ", rpr(hint=False)), run_xml(blk[2], rpr())]))
    elif kind == "h2":
        new.append(P(PPR_H2, [run_xml(blk[1] + "  ", rpr(b=True, hint=False)), run_xml(blk[2], rpr(b=True))]))
    elif kind == "p":
        new.append(P(PPR_BODY, markup_runs(figref(blk[1]), {"szcs": 21})))
    elif kind == "eq":
        new += build_eq(blk[1])
    elif kind == "fig":
        new += build_fig(doc, *blk[1:])
    elif kind == "tab":
        new += build_table(*blk[1:])
# 三线表后的段落加段前距（代替原来的空段）
for k, e in enumerate(new):
    if any(e is t for t in DATA_TABLES) and k + 1 < len(new) and new[k + 1].tag == qn("w:p"):
        sp = new[k + 1].find(qn("w:pPr")).find(qn("w:spacing"))
        before = int(sp.get(qn("w:before"), "0")) if sp is not None else 0
        set_spacing(new[k + 1], before=max(before, 120))

# 参考文献
new.append(P('<w:pPr><w:pStyle w:val="aff2"/><w:spacing w:before="120" w:line="360" w:lineRule="auto"/></w:pPr>',
             [run_xml("参  考  文  献", rpr())]))
R18 = rpr(sz=18, szcs=18)
for k, (zh, en) in enumerate(REFS, 1):
    new.append(P(PPR_REF, [run_xml(" ", R18), run_xml("[%d]" % k, rpr(sz=18, szcs=18, hint=False)),
                           run_xml("\t", rpr(sz=18, szcs=18, extra='<w:w w:val="50"/>')), run_xml(zh, R18)]))
    if en:
        new.append(P(PPR_REF, [run_xml("\t" + en, R18)]))
# 作者简介（六号）与 E-mail 行
PPR_BIO = '<w:pPr><w:spacing w:before="%d"/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:pPr>'
new.append(P(PPR_BIO % 160, [run_xml("作者简介：", rpr(sz=15, szcs=15, b=True)), *markup_runs(BIO[0], {"sz": 15, "szcs": 15})]))
new.append(P(PPR_BIO % 0, markup_runs(BIO[1], {"sz": 15, "szcs": 15})))
for e in new:
    end.addprevious(e)
body.remove(end)
# 老师要求文末不能有空行：删去模板末尾的空段落，两栏正文节的设置直接作为文档最后一节（body 末尾的 sectPr）
tail = new[-1].getnext()
while tail is not None and tail.tag == qn("w:p"):
    assert not "".join(tail.itertext()).strip() and tail.find(".//" + qn("w:drawing")) is None
    nxt = tail.getnext()
    body.remove(tail)
    tail = nxt
last_sect = body.find(qn("w:sectPr"))
assert last_sect is not None and last_sect is body[-1]
sect2.getparent().remove(sect2) if sect2.getparent() is not None else None
body.replace(last_sect, sect2)

# 页眉中模板遗留的白色“月”字删除
for rel in doc.part.rels.values():
    if rel.reltype.endswith("/header") or rel.reltype.endswith("/footer"):
        hdr = rel.target_part.element
        for r in list(hdr.iter(qn("w:r"))):
            if "".join(t.text or "" for t in r.iter(qn("w:t"))).strip() == "月":
                r.getparent().remove(r)
# 清除模板正文删除后不再引用的图片与嵌入对象
xml_all = etree.tostring(doc.element, encoding="unicode")
used = set(re.findall(r'r:(?:id|embed|link)="(rId\d+)"', xml_all))
for rid, rel in list(doc.part.rels.items()):
    if any(rel.reltype.endswith(s) for s in ("/image", "/oleObject", "/package")) and rid not in used:
        del doc.part.rels[rid]
doc.save(OUT)


# =====================================================================
# 保存后统一字体：所有 w:rFonts（公式内除外）设为 宋体 / Times New Roman，去掉主题字体
# =====================================================================
def unify_fonts(xml_bytes):
    root = etree.fromstring(xml_bytes)
    for rf in root.iter("{%s}rFonts" % WNS):
        if any(a.tag.startswith("{%s}" % MNS) for a in rf.iterancestors()):
            continue
        for att in list(rf.attrib):
            if att.endswith("Theme"):
                del rf.attrib[att]
        for att, val in (("ascii", TNR), ("hAnsi", TNR), ("cs", TNR), ("eastAsia", SONG)):
            rf.set("{%s}%s" % (WNS, att), val)
    # 负号“−”在 hint=eastAsia 的文字里会按宋体排，宋体缺字时 Word 改用 Cambria Math；拆成不带 hint 的单独文字段
    W = "{%s}" % WNS
    for r in list(root.iter(W + "r")):
        t = r.find(W + "t")
        rp = r.find(W + "rPr")
        rf = rp.find(W + "rFonts") if rp is not None else None
        if t is None or not t.text or "−" not in t.text or rf is None or rf.get(W + "hint") != "eastAsia":
            continue
        if any(a.tag.startswith("{%s}" % MNS) for a in r.iterancestors()):
            continue
        parts = [x for x in re.split("(−+)", t.text) if x]
        for k, seg in enumerate(parts):
            nr = copy.deepcopy(r)
            nr.find(W + "t").text = seg
            nr.find(W + "t").set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            if seg.startswith("−"):
                del nr.find(W + "rPr").find(W + "rFonts").attrib[W + "hint"]
            r.addprevious(nr)
        r.getparent().remove(r)
    # 样式表缺省字体
    dd = root.find("{%s}docDefaults" % WNS)
    if dd is not None:
        rprd = dd.find("{%s}rPrDefault" % WNS)
        rp = rprd.find("{%s}rPr" % WNS)
        if rp.find("{%s}rFonts" % WNS) is None:
            rf = etree.SubElement(rp, "{%s}rFonts" % WNS)
            rp.insert(0, rf)
            for att, val in (("ascii", TNR), ("hAnsi", TNR), ("cs", TNR), ("eastAsia", SONG)):
                rf.set("{%s}%s" % (WNS, att), val)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


buf = io.BytesIO()
with zipfile.ZipFile(OUT) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        data = zin.read(it.filename)
        if re.match(r"word/(document|styles|header\d*|footer\d*|footnotes|endnotes|numbering)\.xml$", it.filename):
            data = unify_fonts(data)
        zout.writestr(it, data)
open(OUT, "wb").write(buf.getvalue())
print("saved", OUT, "eq", eq_no[0], "fig", fig_no[0], "tab", tab_no[0])
