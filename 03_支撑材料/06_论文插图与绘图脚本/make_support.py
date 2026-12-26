# -*- coding: utf-8 -*-
"""整理支撑材料：python make_support.py
生成 03_支撑材料/ 下的说明文档、论文结论—证据对照、设计计算表、参考文献核实表，复制模型与仿真源文件，
并打包为 01_提交文件/支撑材料.zip。数值全部取自 paper_content.py（即仿真输出 json），与论文一致。"""
import json
import os
import shutil
import sys
import zipfile

import docx
import openpyxl
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt
from openpyxl.styles import Alignment, Font

import paper_content as pc

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)                      # 04_源文件与过程文件
PROJ = os.path.dirname(SRC)
SUP = os.path.join(PROJ, "03_支撑材料")
SUB = os.path.join(PROJ, "01_提交文件")
CROSSREF = sys.argv[1] if len(sys.argv) > 1 else None   # Crossref 原始返回所在目录
FIGN = {b[1]: k + 1 for k, b in enumerate([b for b in pc.BODY if b[0] == "fig"])}
TITLE = pc.TITLE.replace("\n", "")


def fig(name):
    return "图%d" % FIGN["fig_%s.png" % name]


# ------------------------------------------------------------------ 复制模型、仿真源文件与原始数据
DIRS = [("SolidWorks模型", "01_三维模型_SolidWorks"), ("MATLAB仿真", "02_MATLAB_Simulink_Simscape仿真"),
        ("velxio仿真", "03_velxio单片机仿真"), ("figures", "06_论文插图与绘图脚本/插图")]
if os.path.isdir(SUP):
    for d in os.listdir(SUP):
        p = os.path.join(SUP, d)
        if os.path.isdir(p):
            shutil.rmtree(p)
os.makedirs(SUP, exist_ok=True)
for s, d in DIRS:
    shutil.copytree(os.path.join(SRC, s), os.path.join(SUP, d), ignore=shutil.ignore_patterns("~$*", "__pycache__"))
shutil.copytree(os.path.join(PROJ, "05_参考文献原文"), os.path.join(SUP, "07_参考文献原文"))
calc_dir = os.path.join(SUP, "04_设计计算")
os.makedirs(calc_dir)
for f in ("design_calc.py", "design_params.json", "design_calc.log"):
    shutil.copy2(os.path.join(HERE, f), calc_dir)
gen_dir = os.path.join(SUP, "06_论文插图与绘图脚本")
for f in ("build_paper.py", "paper_content.py", "check_paper.py", "figstyle.py", "fig_diagrams.py", "fig_ml.py",
          "fig_sw.py", "fig_circuit.py", "make_cover.py", "make_support.py", "verify_refs.py"):
    shutil.copy2(os.path.join(HERE, f), gen_dir)
chk = os.path.join(SRC, "格式自查结果.txt")
if os.path.exists(chk):
    shutil.copy2(chk, gen_dir)
ref_dir = os.path.join(SUP, "05_参考文献核实")
os.makedirs(ref_dir)
if CROSSREF and os.path.isdir(CROSSREF):
    shutil.copytree(CROSSREF, os.path.join(ref_dir, "Crossref原始返回"))

# ------------------------------------------------------------------ 设计计算表（Excel 公式，可在表中改参数复算）
D, Cc = pc.DP, pc.C
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "设计计算"
rows = [
    ("输入参数", None, None, None),
    ("整机质量 m/kg", D["m"], "m", None),
    ("车轮半径 r/m", D["r"] / 1000, "r", None),
    ("重力加速度 g/(m·s^-2)", 9.81, "g", None),
    ("平地最大加速度/(m·s^-2)", D["a_max"], "a_max", None),
    ("坡度角/(°)", D["slope"], "slope", None),
    ("坡道起步加速度/(m·s^-2)", D["a_slope"], "a_slope", None),
    ("滚动阻力系数 f", D["f_roll"], "f", None),
    ("驱动安全系数 n_s", D["SF_drive"], "SFd", None),
    ("最高车速/(m·s^-1)", D["v_max"], "vmax", None),
    ("转向摩擦系数", D["mu_scrub"], "mus", None),
    ("动载系数", D["k_dyn"], "kdyn", None),
    ("接地印迹长/mm", D["patch_l"], "pl", None),
    ("接地印迹宽/mm", D["patch_w"], "pw", None),
    ("转向安全系数", D["SF_steer"], "SFs", None),
    ("舵机额定转矩/(N·m)", D["servo"]["T_rated"], "Ts", None),
    ("转向齿轮减速比", D["servo"]["gear"], "gear", None),
    ("电池电压/V", D["battery"]["V"], "Vb", None),
    ("电池容量/(A·h)", D["battery"]["Ah"], "Ah", None),
    ("平均功耗/W", sum(D["P_elec"].values()), "Pavg", None),
    ("车身长/m", D["L_body"] / 1000, "Lb", None),
    ("车身宽/m", D["W_body"] / 1000, "Wb", None),
    ("半轴距 a/m", D["a"] / 1000, "aa", None),
    ("半轮距 b/m", D["b"] / 1000, "bb", None),
    ("计算结果（Excel 公式）", None, None, "脚本结果（design_params.json）"),
    ("平地加速单轮转矩 T_A/(N·m)", "=m*(a_max+f*g)/4*r", None, Cc["T_A"]),
    ("15°坡起步单轮转矩 T_B/(N·m)", "=m*(g*SIN(RADIANS(slope))+f*g*COS(RADIANS(slope))+a_slope)/4*r", None, Cc["T_B"]),
    ("需求转矩 T_req=n_s·max(T_A,T_B)/(N·m)", "=SFd*MAX(B27,B28)", None, Cc["T_req"]),
    ("最高车速对应轮速/(r·min^-1)", "=60*vmax/(2*PI()*r)", None, Cc["n_max"]),
    ("原地转向阻力矩/(N·m)", "=2/3*mus*m*g/4*kdyn*SQRT(pl*pw/PI())/1000", None, Cc["M_scrub"]),
    ("转向需求转矩/(N·m)", "=B31*SFs", None, Cc["M_req"]),
    ("舵机经齿轮输出转矩/(N·m)", "=Ts*gear", None, Cc["M_avail"]),
    ("电池能量/(W·h)", "=Vb*Ah", None, Cc["E_bat"]),
    ("80%放电深度续航/h", "=B34*0.8/Pavg", None, Cc["t_run"]),
    ("横摆转动惯量/(kg·m^2)", "=m*(Lb^2+Wb^2)/12", None, Cc["Iz"]),
    ("原地自旋转向角/(°)", "=DEGREES(ATAN2(bb,aa))", None, Cc["delta_spin"]),
]
ws.append(["项目", "数值", "名称", "对照"])
# 名称统一加前缀 p_（Excel 不允许 r、c 等单字母名称）
import re
NAMES = {x[2] for x in rows if x[2]}
rows = [(a, re.sub(r"\b(%s)\b" % "|".join(sorted(NAMES, key=len, reverse=True)), r"p_\1", b)
         if isinstance(b, str) and b.startswith("=") else b, "p_" + nm if nm else nm, c) for a, b, nm, c in rows]
for k, (a, b, nm, c) in enumerate(rows, start=2):
    ws.cell(k, 1, a)
    if b is not None:
        ws.cell(k, 2, b)
    if nm:
        wb.defined_names[nm] = openpyxl.workbook.defined_name.DefinedName(nm, attr_text="设计计算!$B$%d" % k)
        ws.cell(k, 3, nm)
    if c is not None:
        ws.cell(k, 4, c)
    if b is None:
        ws.cell(k, 1).font = Font(bold=True)
assert ws["A27"].value.startswith("平地") and ws["A31"].value.startswith("原地转向阻力矩") and ws["A34"].value.startswith("电池能量")
for col, w in zip("ABCD", (34, 22, 10, 30)):
    ws.column_dimensions[col].width = w
for r in ws.iter_rows():
    for c in r:
        c.font = Font(name="宋体", bold=c.font.bold)
        c.alignment = Alignment(vertical="center")
ws.cell(len(rows) + 3, 1, "说明：B 列计算结果为 Excel 公式，与 D 列 Python 脚本 design_calc.py 的结果应一致，"
                          "论文表1及1.2节的选型数据取自 D 列。")
wb.save(os.path.join(calc_dir, "设计计算表.xlsx"))

# ------------------------------------------------------------------ 参考文献核实表
REFCHK = [
    ("[1]", "专著", "ISBN 9787302598220（清华大学出版社，2022-03，第四版）", "豆瓣读书条目 book.douban.com/subject/35878888：作者、版次、出版社、年份一致", "前言：户外巡检机器人背景、移动机器人基础", "否（纸质教材）"),
    ("[2]", "期刊", "DOI 10.1109/70.481750", "Crossref：作者、题名、1996，12(1)：47-62 一致", "前言：差速与阿克曼底盘的运动约束分类", "否（IEEE 付费）"),
    ("[3]", "专著", "ISBN 9780262015356（MIT Press，2011，第2版）", "Open Library 书目：作者、出版社、2011 年一致", "前言：轮式移动机器人运动学约束", "否（教材）"),
    ("[4]", "会议", "DOI 10.1109/CDC.2008.4738958", "Crossref：作者 Connette、Pott、Hägele、Verl，4976-4983 一致", "前言：伪全向（多转向轮）机器人的瞬心（ICM）约束", "否（IEEE 付费）"),
    ("[5]", "会议", "DOI 10.1109/IROS40897.2019.8967627", "Crossref + IEEE Xplore 摘要：4518-4523，澳门", "前言：双转向轴越野移动机器人的约束 MPC 路径跟踪（含侧滑动力学、转角与附着约束、实车试验）", "否（IEEE 付费）"),
    ("[6]", "会议", "DOI 10.1109/ROBOT.1990.126006", "Crossref：作者、题名、384-389 一致", "前言与4.3节：Kanayama 跟踪控制律，反步法基线", "否（IEEE 付费）"),
    ("[7]", "期刊", "DOI 10.1109/TCST.2007.894653", "Crossref：2007，15(3)：566-580 一致", "前言：MPC 用于车辆主动转向", "否（IEEE 付费）"),
    ("[8]", "专著", "ISBN 9780975937730（Nob Hill，2017，第2版）", "Open Library 书目：三位作者、出版社、2017 年一致", "前言：MPC 约束处理理论", "否（作者主页提供电子版，文件较大未下载，见获取清单）"),
    ("[9]", "期刊", "DOI 10.3390/act13020077", "Crossref + 原文：2024，13(2)：77，摘要一致", "前言：4WID-4WIS 电动汽车以 MPC 跟踪路径并协调横摆力矩与后轮主动转向", "是"),
    ("[10]", "期刊", "DOI 10.1109/TIE.2008.2011621", "Crossref：2009，56(3)：900-906 一致", "前言：自抗扰控制与 ESO", "否（IEEE 付费）"),
    ("[11]", "专著", "ISBN 9787118057959（国防工业出版社，2008-09）", "豆瓣读书条目 book.douban.com/subject/3261327：作者、出版社、年份一致", "前言：自抗扰控制技术", "否（纸质专著）"),
    ("[12]", "会议", "DOI 10.1109/ACC.2003.1242516", "Crossref：2003 ACC，4989-4996 一致", "前言与4.1节：ESO 带宽参数化整定", "否（IEEE 付费）"),
    ("[13]", "期刊", "DOI 10.3390/electronics13081563", "Crossref + 原文：2024，13(8)：1563，摘要一致", "前言：线性 ESO 估计类车移动机器人扰动并结合反步控制补偿", "是"),
    ("[14]", "专著", "DOI 10.1007/978-1-4614-1433-9（Springer，2012，第2版）", "Crossref（章节 DOI，ISBN 9781461414322）与 Open Library 书目", "3.3节：法向力的纵向与横向载荷转移", "否（Springer 付费）"),
    ("[15]", "期刊", "DOI 10.1016/S0959-1524(02)00062-8", "Crossref：2003，13(4)：291-309 一致", "5.6节：SIMC 整定规则", "是（作者在 MIC 期刊 2004 年再版的开放获取版本）"),
]
assert len(REFCHK) == len(pc.REFS)
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "参考文献核实"
ws.append(["序号", "论文中的著录", "类型", "DOI/ISBN", "核实来源与结果", "正文引用位置与内容", "原文是否已下载（05_参考文献原文）"])
for (zh, en), r in zip(pc.REFS, REFCHK):
    ws.append([r[0], zh + ("\n" + en if en else ""), r[1], r[2], r[3], r[4], r[5]])
for col, w in zip("ABCDEFG", (6, 60, 6, 30, 34, 40, 24)):
    ws.column_dimensions[col].width = w
for row in ws.iter_rows():
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(name="宋体", bold=c.row == 1)
wb.save(os.path.join(ref_dir, "参考文献核实表.xlsx"))


# ------------------------------------------------------------------ Word 文档工具
def new_doc():
    d = docx.Document()
    st = d.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(10.5)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    for s in ("Heading 1", "Heading 2", "Title"):
        h = d.styles[s]
        h.font.name = "Times New Roman"
        h.font.color.rgb = None
        h.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            h.element.rPr.rFonts.attrib.pop(qn(a), None)
    return d


def table(d, head, rows, widths=None):
    t = d.add_table(rows=1, cols=len(head))
    t.style = "Table Grid"
    for c, h in zip(t.rows[0].cells, head):
        c.text = h
        c.paragraphs[0].runs[0].bold = True
    for r in rows:
        cells = t.add_row().cells
        for c, v in zip(cells, r):
            c.text = str(v)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for run in p.runs:
                    run.font.size = Pt(9)
    return t


me, mb, mm = pc.me, pc.mb, pc.mm
f2, pct = pc.f2, pc.pct
EV = [
    ("摘要、结论(3)", "100组蒙特卡洛中 MPC-ESO 位置均方根误差 (%s±%s) mm" % (f2(me["rms_p"]["mean"]), f2(me["rms_p"]["std"])),
     "02_MATLAB_Simulink_Simscape仿真/mc_stats.json：MPC_ESO.rms_p.mean / std", "run_mc.m 运行生成，mc.log 为运行日志", "%s、表4" % fig("mc")),
    ("摘要、结论(3)", "较反步法降低 %s，较无 ESO 的 MPC 降低 %s" % (pct(pc.red_bs), pct(pc.red_mpc)),
     "mc_stats.json：MPC_ESO / BS / MPC 的 rms_p.mean，按 1−MPC-ESO/对比方法 计算", "paper_content.py 中 red_bs、red_mpc", "表4"),
    ("摘要、5.3节", "%s 的工况优于反步法，%s 优于 MPC，均无发散" % (pct(pc.MC["ratio_rms_MPCESO_BS"]["frac_better"]), pct(pc.MC["ratio_rms_MPCESO_MPC"]["frac_better"])),
     "mc_stats.json：ratio_rms_MPCESO_BS.frac_better、ratio_rms_MPCESO_MPC.frac_better、diverged", "run_mc.m", "%s(c)、表4" % fig("mc")),
    ("结论(5)、5.3节", "ESO 在原地自旋与湿滑段最大误差增大",
     "mc_stats.json：max_p_spin、max_p_wet（MPC_ESO 与 MPC 对比）", "run_mc.m", "表4"),
    ("摘要、结论(4)、5.4节", "轮速饱和时转弯半径误差由 %s%% 降至 %s%%，滑移速度降低 %s" % (pc.f1(pc.sc["R_err_pct"]), pc.f1(abs(pc.sr["R_err_pct"])), pct(pc.slip_red)),
     "sat_stats.json：clip.R_err_pct、ratio.R_err_pct、slip_rms", "run_sat.m，sat.log", fig("sat")),
    ("摘要、结论(1)、5.5节", "满载 15°坡起步单轮峰值转矩为额定值的 %s" % pct(pc.sl["T_max_ratio_rated"]),
     "simscape_stats.json：slope_start.T_max_ratio_rated", "run_simscape.m，ws_invdyn.slx，simscape.log", "%s、表5" % fig("invdyn")),
    ("结论(2)、5.1节", "Simulink 模型与脚本仿真轨迹最大差 %.2f mm" % pc.nf["max_traj_diff_mm"],
     "slx_check.json：noisefree_MPC_ESO.max_traj_diff_mm", "run_slx.m，ws_closedloop.slx，build_slx.m，slx_check.log", fig("simulink")),
    ("5.2节、表3", "标称工况 MPC-ESO 均方根误差 %s mm、最大误差 %s mm" % (f2(pc.NO["MPC_ESO"]["rms_p"]), f2(pc.NO["MPC_ESO"]["max_p"])),
     "nominal_stats.json：MPC_ESO.rms_p、max_p；Simulink 结果见 slx_check.json", "run_nominal.m，nominal.log", "%s、表3" % fig("track")),
    ("1.2节、表1", "单轮需求转矩 %.2f N·m，选额定 %.1f N·m 电机，续航 %.1f h" % (pc.C["T_req"], pc.MO["T_rated"], pc.C["t_run"]),
     "04_设计计算/design_params.json：calc；设计计算表.xlsx 用 Excel 公式复算", "design_calc.py，design_calc.log", "表1"),
    ("1.1节、1.2节", "整机结构、内部布置与转向驱动轮组",
     "01_三维模型_SolidWorks：4WS巡检机器人_整机.SLDASM、_内部布置.SLDASM、_转向展示.SLDASM，零件目录", "build_4ws.py 参数化建模脚本，build.log", "%s、%s" % (fig("robot_iso"), fig("sw_views"))),
    ("3.2节、5.6节", "原地自旋转向角 ±%.1f°" % pc.C["delta_spin"],
     "design_params.json：calc.delta_spin；velxio_stats.json 中自旋段转角", "design_calc.py，ws4_ctrl.ino", "%s、%s" % (fig("kin"), fig("velxio_track"))),
    ("2节、5.6节", "velxio 下位机：辨识整定、多模式轮速跟踪、避障减速",
     "03_velxio单片机仿真/velxio_stats.json：ident、track、obstacle、saturation", "ws4_ctrl.ino，ws4_inspect.vlx（可在 velxio 中打开），velxio_log.txt", "%s、%s" % (fig("circuit"), fig("velxio_track"))),
    ("5.5节", "三维回放", "02_MATLAB_Simulink_Simscape仿真/replay.mp4", "run_replay.m，ws_draw3d.m", fig("replay")),
]

d = new_doc()
d.add_heading("论文结论—证据文件对照说明", level=1)
d.add_paragraph("论文题目：%s" % TITLE)
d.add_paragraph("作者：【姓名】（【学院】【专业】，学号【学号】）")
d.add_paragraph("论文中的数值均由 06_论文插图与绘图脚本/paper_content.py 在生成论文时直接从下表所列 json 文件读取，"
                "改动仿真后重新运行 build_paper.py 即可得到一致的论文。下表路径均相对于“证明材料”文件夹。")
table(d, ["论文位置", "结论或数值", "证据文件与字段", "生成程序/原始记录", "对应图表"], EV)
d.add_paragraph()
d.add_paragraph("复现方法：在 MATLAB 中依次运行 run_nominal.m、run_mc.m、run_sat.m、run_simscape.m、run_slx.m、run_replay.m，"
                "得到各 *_stats.json；在 Python 中运行 design_calc.py 得到 design_params.json；"
                "运行 fig_*.py 生成插图，再运行 build_paper.py 生成论文，check_paper.py 做格式自查。")
d.save(os.path.join(SUP, "论文结论—证据文件对照说明.docx"))

d = new_doc()
d.add_heading("支撑材料说明", level=1)
d.add_paragraph("论文题目：%s" % TITLE)
d.add_paragraph("作者：【姓名】   学号：【学号】   学院：【学院】   专业：【专业】   日期：【日期】")
d.add_heading("1  目录", level=2)
table(d, ["文件夹/文件", "内容"], [
    ("论文结论—证据文件对照说明.docx", "论文中每个结论与数值对应的证据文件、字段和生成程序"),
    ("01_三维模型_SolidWorks", "整机、内部布置、转向展示三个装配体及全部零件，参数化建模脚本 build_4ws.py，STL 导出与渲染图"),
    ("02_MATLAB_Simulink_Simscape仿真", "运动学、动力学、MPC-ESO、反步法、下层控制的 MATLAB 源程序，Simulink 闭环模型 ws_closedloop.slx，"
                                    "Simscape 逆动力学模型 ws_invdyn.slx，各工况原始数据（.mat）、统计结果（.json）、运行日志（.log）和三维回放视频"),
    ("03_velxio单片机仿真", "下位机固件 ws4_ctrl.ino、velxio 工程 ws4_inspect.vlx、接线表、串口日志与统计结果、电路截图原图"),
    ("04_设计计算", "电机、舵机、电池选型计算脚本与结果，设计计算表.xlsx（Excel 公式复算）"),
    ("05_参考文献核实", "参考文献核实表.xlsx（DOI/ISBN、核实来源、引用位置），Crossref 原始返回数据"),
    ("06_论文插图与绘图脚本", "全部插图、绘图脚本、论文生成脚本 build_paper.py 与内容文件 paper_content.py、封面生成脚本、格式自查脚本与结果"),
    ("07_参考文献原文", "可免费下载的参考文献原文 PDF，以及其余文献的 DOI/ISBN 获取说明"),
])
d.add_heading("2  仿真软件", level=2)
d.add_paragraph("SolidWorks（三维建模）、MATLAB/Simulink/Simscape Multibody（控制仿真与逆动力学）、velxio（单片机电路仿真）、"
                "Python/matplotlib（数据处理与绘图）。")
d.add_heading("3  图片处理说明", level=2)
d.add_paragraph("论文图4为 velxio 电路截图，为满足“图中不出现品牌商标”的要求，用 fig_circuit.py 将开发板丝印上的品牌字样覆盖为“主控板”，"
                "元件、连线和引脚标注未作改动，未处理的原图见 03_velxio单片机仿真/circuit_full.png。其余插图均由本项目的模型与仿真数据生成。")
d.add_heading("4  AI 工具使用说明", level=2)
d.add_paragraph("本作业使用了 AI 编程助手 Claude（Anthropic 公司）辅助完成以下工作：编写 SolidWorks 参数化建模脚本、MATLAB/Simulink 仿真程序、"
                "velxio 下位机程序、Python 绘图与论文排版脚本，检索并核对参考文献，起草论文文字。"
                "选题与总体方案由作者确认，论文中的全部数值均由上述程序实际运行得到，参考文献逐条经 Crossref 或出版社页面核实。"
                "作者对论文内容进行了审阅，并对全文负责。")
d.add_paragraph("（请作者按实际情况核对并修改本节内容。）")
d.save(os.path.join(SUP, "00_支撑材料说明.docx"))

# ------------------------------------------------------------------ 打包
zp = os.path.join(SUB, "支撑材料.zip")
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(SUP):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.join("03_支撑材料", os.path.relpath(full, SUP)))
print("saved", zp, "%.1f MB" % (os.path.getsize(zp) / 2 ** 20))
