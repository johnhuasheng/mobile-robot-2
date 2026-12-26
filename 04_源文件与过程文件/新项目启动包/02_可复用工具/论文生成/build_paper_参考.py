# -*- coding: utf-8 -*-
"""按《机械工程学报》模板生成课程论文 docx
模板：scratchpad/template.docx（由官方 .doc 模板转换），保留其页面、分栏、样式；
正文按模板段落格式重建，红色格式提示全部去除，公式为 Word 原生 OMML。
"""
import copy
import os
import re
import sys

import docx
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm
from latex2mathml.converter import convert as l2m
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(ROOT, "figures")
TEMPLATE = sys.argv[1]
OUT = sys.argv[2]
XSL = etree.XSLT(etree.parse(r"C:/Program Files/Microsoft Office/root/Office16/MML2OMML.XSL"))
W = nsdecls("w")

# =====================================================================
# 内容
# =====================================================================
TITLE = "麦克纳姆轮全向移动机器人设计与积分滑模控制"
AUTHOR = "×××"
AFFIL = "（×××大学×××学院  ××  ××××××）"
ABSTRACT = (
    "针对差速移动机器人在狭窄空间中机动性不足、麦克纳姆轮在低附着地面易打滑导致跟踪精度下降的问题，"
    "设计一种四麦克纳姆轮全向移动机器人，完成机械结构、硬件电路、运动控制算法与多平台仿真验证。"
    "结构上采用中心摆臂悬挂底盘、45°辊子麦克纳姆轮与带防撞条、状态灯带和载物托盘的封闭式外壳，在SolidWorks中完成整机三维建模，考虑辊子力传递效率完成驱动电机选型，并将模型导入Simscape Multibody进行逆动力学校核，满载1 m/s$^{2}$加速时单轮峰值转矩为额定值的48%；"
    "硬件上构建树莓派4B与Arduino Mega 2560组成的上下位机分层架构；"
    "控制上建立运动学模型，位姿外环采用积分滑模轨迹跟踪控制器，转速内环采用带速度前馈的增量式PID，"
    "并以零速修正卡尔曼滤波估计陀螺仪零偏、以编码器与陀螺仪横摆角速度残差检测车轮打滑。"
    "Python仿真表明：在车轮打滑和外部扰动作用下，“8”字轨迹位置均方根误差为2.50 mm，较PID外环降低87%，"
    "航向估计误差由编码器里程计的12.5°降至0.18°；MATLAB/Simulink独立模型的结果与之相差不足0.5%，"
    "50组参数摄动蒙特卡洛仿真中积分滑模全部优于PID。在velxio平台上完成了下位机电路与固件的联合仿真，"
    "采用M/T法测速与在线辨识、SIMC整定的二自由度转速控制使超调量由15.6%降至2.2%，并验证了避障减速功能。"
)
KEYWORDS = "全向移动机器人；麦克纳姆轮；积分滑模控制；多体动力学；蒙特卡洛仿真；velxio仿真"
CLC = "TP242"
EN_TITLE = ("Design of a Mecanum-Wheeled Omnidirectional Mobile Robot "
            "and Its Integral Sliding Mode Control")
EN_AUTHOR = "×××"
EN_AFFIL = "(School of ×××, ××× University, ××× ××××××, China)"
EN_ABSTRACT = (
    "To address the limited maneuverability of differential-drive robots in narrow spaces and the degraded "
    "tracking accuracy caused by wheel slip of Mecanum wheels on low-adhesion floors, a four-Mecanum-wheeled "
    "omnidirectional mobile robot is designed, and its mechanical structure, hardware circuit, motion control "
    "algorithm and simulation are presented. A chassis with a central swing-arm suspension and 45° roller "
    "Mecanum wheels and an enclosed shell is adopted, and the drive motors are selected with the force transmission "
    "efficiency of the rollers taken into account and checked by inverse dynamics in Simscape Multibody. A hierarchical hardware architecture consisting of a Raspberry Pi 4B and an "
    "Arduino Mega 2560 is constructed. Based on the kinematic model, an integral sliding mode controller is "
    "employed in the outer pose loop, and an incremental PID controller with velocity feedforward is employed in "
    "the inner wheel-speed loop. The gyroscope bias is estimated by a zero-velocity-update Kalman filter, and "
    "wheel slip is detected from the residual between the encoder and gyroscope yaw rates. The robot is "
    "modeled in SolidWorks. Python simulations show that under wheel slip and external disturbance the RMS "
    "position error in figure-eight tracking is 2.50 mm, 87% lower than that of PID control, and the heading "
    "error is reduced from 12.5° with encoder odometry to 0.18°. An independent MATLAB/Simulink model "
    "reproduces these results within 0.5%, and the integral sliding mode controller outperforms PID in all 50 "
    "Monte Carlo runs. Circuit-level co-simulation of the lower-level firmware on the velxio platform shows that "
    "M/T speed measurement with on-line identification and SIMC-tuned two-degree-of-freedom speed control reduces "
    "the overshoot from 15.6% to 2.2%, and obstacle-avoidance deceleration is verified."
)
EN_KEYWORDS = ("omnidirectional mobile robot；Mecanum wheel；integral sliding mode control；"
               "multibody dynamics；Monte Carlo simulation；velxio simulation")

# 正文块： ('h1', 编号, 标题) ('h2', 编号, 标题) ('p', 文本) ('eq', latex) ('fig', 文件, 图题, 宽cm)
#         ('tab', 表题, 表头, 行, 列宽twips)
# 行内标记：$...$ 数学（字母斜体，_ 下标，^ 上标，\b{} 黑斜体，\r{} 正体，\d{} 加点）；@[1] 上标引用
BODY = [
    ("h1", "0", "前言"),
    ("p", "移动机器人是机器人学中发展最为迅速的分支之一，已在仓储物流、智能制造、巡检与服务等领域得到广泛应用@[1]。"
          "在车间、仓库货架等狭窄空间中，差速或阿克曼底盘受非完整约束限制，转向需要较大的回转空间，"
          "难以实现精确的侧向停靠与原地调姿。1975年ILON提出麦克纳姆轮@[2]，在轮毂周向布置与轮轴成45°的被动辊子，"
          "使四轮底盘无需改变车体朝向即可向任意方向平移或原地旋转，成为全向移动平台最常用的方案之一。"),
    ("p", "在建模与控制方面，MUIR等@[3]建立了全向轮式移动机器人的运动学模型，TAHERI等@[4]给出了四麦克纳姆轮机器人正、"
          "逆运动学的解析表达；唐炜等@[5]针对全向移动平台的参数不确定性设计了自适应控制器；王明明等@[6]与杨凌耀等@[7]"
          "分别采用自适应滑模和幂次趋近律滑模提高了轨迹跟踪的鲁棒性。滑模控制对匹配扰动具有不变性@[8-10]，"
          "积分滑模在滑模面中引入误差积分项，可进一步消除常值扰动造成的稳态偏差@[9]。然而，麦克纳姆轮依靠辊子与地面的"
          "摩擦传递驱动力，在低附着地面上容易打滑，编码器里程计的航向误差会迅速累积@[12]，仅依赖轮速反馈的控制器难以保证跟踪精度。"),
    ("p", "为此，本文设计一种面向室内物流场景的四麦克纳姆轮全向移动机器人：完成摆臂悬挂底盘的结构设计与驱动电机选型；"
          "构建基于ROS@[13]的树莓派与Arduino上下位机分层硬件架构；提出“积分滑模位姿外环+带前馈的增量式PID转速内环”的"
          "双闭环控制方案，并利用零速修正卡尔曼滤波@[11]估计陀螺仪零偏、利用编码器与陀螺仪角速度残差检测打滑；"
          "在SolidWorks中完成封闭式整机三维建模并导入Simscape Multibody进行逆动力学校核；最后通过Python与MATLAB/Simulink两套独立数值模型交叉验证控制算法并进行蒙特卡洛鲁棒性分析，在velxio在线单片机仿真平台上完成下位机电路与固件的联合仿真。"),

    ("h1", "1", "总体方案与机械结构设计"),
    ("h2", "1.1", "设计指标与总体布局"),
    ("p", "机器人面向室内仓储搬运与巡检，要求在宽度不大于0.6 m的通道内完成横移和原地调姿，主要设计指标见表1。"
          "整机参照工业AMR采用封闭式布局，SolidWorks三维模型如图{robot3d}所示。内部为“底盘—控制层”两层：底层为铝型材框架底盘，四角安装麦克纳姆轮及直流减速电机；中层安装板布置锂电池组、下位机控制盒、电机驱动板、上位机及前置激光雷达。"
          "外部为深灰色下壳体与白色圆角上壳体，下壳体两侧开轮拱、底板开轮井，腰线处设LED状态灯带；顶部为载物托盘，并预留顶升机构安装空间；前视窗供激光雷达扫描，其上预留深度相机安装位；前后设橡胶防撞条，前防撞条内嵌超声波传感器，四角设橙色护角，尾部设急停开关、状态屏与充电电极。质量较大的电池置于最低层，可降低重心、减小加减速时的俯仰与侧倾，同时便于走线和维护。"),
    ("tab", "主要设计参数", ["参数", "数值"],
     [["外形尺寸（长×宽×高）/mm", "604×404×236"],
      ["整机质量/kg", "15（额定载荷5）"],
      ["麦克纳姆轮直径/mm", "100（辊子偏置角45°）"],
      ["轴距$2a$/mm × 轮距$2b$/mm", "320×280"],
      ["最大速度/(m·s$^{-1}$)", "1.0"],
      ["最大加速度/(m·s$^{-2}$)", "1.0"],
      ["续航时间/h", "≥1.5"]], [2500, 2100]),
    ("fig", "fig_robot3d.png", "四麦克纳姆轮全向移动机器人SolidWorks三维模型", 6.0,
     "1.载荷  2.载物托盘  3.急停开关  4.护角  5.LED状态灯带  6.麦克纳姆轮  7.下壳体  8.防撞条  9.超声波传感器  10.前视窗  11.深度相机  12.上壳体"),
    ("h2", "1.2", "底盘与悬挂设计"),
    ("p", "四个麦克纳姆轮按X形布置，即左前轮与右后轮、右前轮与左后轮的辊子方向分别相同，俯视时四轮触地辊子轴线"
          "构成X形，以保证运动学矩阵列满秩。四轮刚性底盘在地面不平时容易出现某一车轮悬空，使该轮失去驱动力并破坏运动学约束。"
          "为此底盘采用中心摆臂悬挂：后轴两侧轮组固定在可绕纵向销轴摆动的摆臂上，摆角±5°，使四轮在10 mm以内的路面起伏下"
          "保持同时着地。电机经L形支架固定于底盘，输出轴通过联轴器直接驱动轮毂，轮毂与轴之间采用平键加顶丝连接，"
          "避免频繁正反转造成松动。"),
    ("p", "三维建模采用自底向上的装配方法，由Python脚本经SolidWorks API参数化生成全部零件与装配体，整机共31种零件、85个零件实例（含36个辊子）。麦克纳姆轮按实际结构建为子装配体：轮毂两侧轮盘外缘之间沿周向均布9个辊子，辊子轴线相对轮轴偏置45°，辊子母线为圆弧、回转形成鼓形外廓，使车轮滚动时触地轮廓近似连续（图{sw_views}c）；后轴摆臂及其铰轴也按1.2节方案建模。由模型测得整机外形为604 mm×404 mm×236 mm（不含载荷）、轴距320 mm（图{sw_views}a），隐去外壳后的内部布置见图{sw_views}b；装配体同时按零件导出STL网格与位姿清单，供MATLAB多体仿真直接调用。"),
    ("fig", "fig_sw_views.png", "整机侧视图、内部布置与麦克纳姆轮模型", 6.2),
    ("h2", "1.3", "驱动电机选型"),
    ("p", "麦克纳姆轮的驱动力沿辊子轴线方向分解后仅部分转化为车体运动，横移工况效率最低，取力传递效率"
          "$η$=cos45°≈0.707。设满载质量$m$=20 kg，滚动阻力系数$μ$=0.05（辊子与地面近似线接触，"
          "滚动阻力大于普通车轮），按最大加速度$a$$_{\\r{max}}$=1.0 m/s$^{2}$计算，单个车轮所需驱动转矩为"),
    ("eq", r"T=\frac{r}{4\eta}\left(\mu mg+ma_{\mathrm{max}}\right)"),
    ("p", "代入$r$=0.05 m得$T$≈0.53 N·m，取安全系数1.5，单轮转矩应不小于0.80 N·m。车轮转速为", "noindent"),
    ("eq", r"n=\frac{60v_{\mathrm{max}}}{2\pi r}\approx 191\ \mathrm{r/min}"),
    ("p", "单电机输出功率$P$=$Tv$$_{\\r{max}}$/$r$≈16 W。据此选用额定电压24 V、减速比30、额定输出转速200 r/min、额定转矩不小于0.8 N·m的直流减速电机，"
          "电机尾部集成13线霍尔编码器，4倍频后车轮每转输出1 560个计数，角度分辨率0.23°。整机平均功耗约为"
          "4×12 W（电机）+15 W（上位机与传感器）≈63 W，选用6S锂电池（22.2 V/5.2 A·h，约115 W·h），理论续航约1.8 h。"),

    ("h1", "2", "硬件电路设计"),
    ("h2", "2.1", "分层控制架构"),
    ("p", "控制系统采用上下位机分层结构（图{arch}）。上位机为树莓派4B，运行ROS@[13]，负责激光雷达SLAM建图与定位、"
          "全局路径规划与轨迹生成，并以50 Hz周期执行积分滑模轨迹跟踪控制，将车体速度指令($v$$_{x}$, $v$$_{y}$, $ω$$_{z}$)"
          "经UART发送给下位机。下位机为Arduino Mega 2560，以100 Hz周期完成逆运动学解算、四路转速闭环、里程计与IMU融合、"
          "打滑检测，以及超声波避障、电量监测等底层安全功能。这种“上层算力、下层实时”的划分使时序要求严格的转速闭环"
          "不受Linux系统调度抖动的影响；即使上位机异常，下位机也能依靠超声波测距与指令超时机制独立停车。"),
    ("fig", "fig_arch.png", "控制系统分层架构", 6.6),
    ("h2", "2.2", "下位机电路设计"),
    ("p", "下位机硬件连接如图{hw}所示。ATmega2560具有6个外部中断、15路PWM和4个硬件串口，可直接满足四轮驱动需求："
          "四路电机由DRV8871 H桥驱动（6.5~45 V，峰值3.6 A，内置过流与过热保护），IN1/IN2接PWM引脚D4~D11，"
          "通过两路输入的PWM与电平组合实现正反转与制动；四路编码器A相分别接外部中断引脚D2、D3、D18、D19，B相接普通I/O，"
          "在中断服务程序中按A、B相位关系判向计数。MPU6050六轴IMU经I$^{2}$C（D20/D21）接入，提供车体横摆角速度；"
          "3个HC-SR04超声波传感器的Trig/Echo接D30~D35；Serial2与树莓派通信，Serial3连接HC-05蓝牙模块用于手持遥控调试。"
          "电源部分由6S锂电池直接为驱动板供电，经DC-DC模块降压至5 V/5 A为树莓派、主控板及传感器供电，"
          "A0引脚经分压电阻采集电池电压，D26接急停开关。主要元器件选型见表2。"),
    ("fig", "fig_hw.png", "下位机硬件电路连接框图", 7.4),
    ("tab", "主要元器件选型", ["模块", "型号", "主要参数"],
     [["上位机", "树莓派4B", "4核1.5 GHz，4 GB内存"],
      ["下位机", "Arduino Mega 2560", "16 MHz，6路外部中断"],
      ["电机驱动", "DRV8871×4", "6.5~45 V，峰值3.6 A"],
      ["驱动电机", "24 V直流减速电机×4", "200 r/min，0.8 N·m"],
      ["编码器", "霍尔增量式", "13线，1 560计数/转"],
      ["惯性测量", "MPU6050", "±2 000 (°)/s，I$^{2}$C"],
      ["超声波", "HC-SR04×3", "量程2~400 cm"],
      ["激光雷达", "单线激光雷达", "360°扫描，量程12 m"],
      ["电源", "6S锂电池", "22.2 V，5.2 A·h"]], [1000, 1850, 1750]),

    ("h1", "3", "运动学建模与控制算法"),
    ("h2", "3.1", "运动学模型"),
    ("p", "建立如图{kinematics}所示的世界坐标系$XOY$与车体坐标系$x$$_{\\r{B}}$$O$$_{\\r{B}}$$y$$_{\\r{B}}$，车体位姿"
          "$\\b{q}$=[$X$, $Y$, $θ$]$^{\\r{T}}$，车体系速度$\\b{v}$=[$v$$_{x}$, $v$$_{y}$, $ω$$_{z}$]$^{\\r{T}}$。"
          "设车轮半径为$r$，轮心到车体中心的纵、横向距离分别为$a$、$b$，记$L$=$a$+$b$。在辊子与地面纯滚动的假设下，"
          "由各轮轮心速度在辊子轴线方向上的投影关系@[3-4]可得逆运动学方程"),
    ("eq", r"\boldsymbol{\omega}=\boldsymbol{J}\boldsymbol{v},\quad \boldsymbol{J}=\frac{1}{r}\begin{bmatrix}1&-1&-L\\1&1&L\\1&1&-L\\1&-1&L\end{bmatrix}"),
    ("p", "式中，$\\b{ω}$=[$ω$$_{1}$, $ω$$_{2}$, $ω$$_{3}$, $ω$$_{4}$]$^{\\r{T}}$依次为左前、右前、左后、右后轮转速。"
          "$\\b{J}$列满秩，取其伪逆即可由编码器测得的轮速求出车体速度（正运动学）"),
    ("eq", r"\boldsymbol{v}=\boldsymbol{J}^{+}\boldsymbol{\omega}=\frac{r}{4}\begin{bmatrix}1&1&1&1\\-1&1&1&-1\\-\frac{1}{L}&\frac{1}{L}&-\frac{1}{L}&\frac{1}{L}\end{bmatrix}\boldsymbol{\omega}"),
    ("p", "车体速度与世界系位姿变化率满足", "noindent"),
    ("eq", r"\dot{\boldsymbol{q}}=\boldsymbol{R}(\theta)\boldsymbol{v},\quad \boldsymbol{R}(\theta)=\begin{bmatrix}\cos\theta&-\sin\theta&0\\\sin\theta&\cos\theta&0\\0&0&1\end{bmatrix}"),
    ("p", "式(3)表明，4个车轮转速的组合可独立合成3个方向的速度分量，典型运动模式下各轮转向见表3。由于4个轮速对应3个自由度，"
          "式(4)实质上是最小二乘估计：车轮无打滑时残差($\\b{I}$−$\\b{JJ}$$^{+}$)$\\b{ω}$为零，个别车轮打滑时残差不再为零，"
          "可作为打滑判据之一。"),
    ("fig", "fig_kinematics.png", "麦克纳姆轮移动机器人运动学坐标系", 6.6),
    ("tab", "典型运动模式下各轮转向", ["运动模式", "速度指令", "$ω$$_{1}$", "$ω$$_{2}$", "$ω$$_{3}$", "$ω$$_{4}$"],
     [["前进", "$v$$_{x}$>0", "+", "+", "+", "+"],
      ["左横移", "$v$$_{y}$>0", "−", "+", "+", "−"],
      ["左前斜行", "$v$$_{x}$=$v$$_{y}$>0", "0", "+", "+", "0"],
      ["原地左转", "$ω$$_{z}$>0", "−", "+", "−", "+"]], [1000, 1400, 550, 550, 550, 550]),
    ("h2", "3.2", "积分滑模轨迹跟踪控制器"),
    ("p", "将车轮打滑与外部扰动等效为世界系下的集总速度扰动$\\b{d}$，并认为转速内环带宽远高于位姿外环，则位姿运动学可写为"),
    ("eq", r"\dot{\boldsymbol{q}}=\dot{\boldsymbol{q}}_{\mathrm{c}}+\boldsymbol{d},\quad \left|d_{i}\right|\le D_{i}"),
    ("p", "式中，$\\d{\\b{q}}$$_{\\r{c}}$为外环给出的世界系速度指令。定义跟踪误差$\\b{e}$=$\\b{q}$$_{\\r{d}}$−$\\b{q}$与积分滑模面@[9]"),
    ("eq", r"\boldsymbol{s}=\boldsymbol{e}+\lambda\int_{0}^{t}\boldsymbol{e}\,\mathrm{d}\tau"),
    ("p", "设计控制律", "noindent"),
    ("eq", r"\dot{\boldsymbol{q}}_{\mathrm{c}}=\dot{\boldsymbol{q}}_{\mathrm{d}}+\lambda\boldsymbol{e}+\boldsymbol{K}\tanh\left(\boldsymbol{s}/\varphi\right)"),
    ("p", "式中，$λ$>0；$\\b{K}$=diag($k$$_{1}$, $k$$_{2}$, $k$$_{3}$)为切换增益；以双曲正切函数代替符号函数，"
          "$φ$为边界层厚度，用于抑制抖振@[10]。由式(6)~(8)得$\\d{\\b{s}}$=−$\\b{K}$tanh($\\b{s}$/$φ$)−$\\b{d}$，"
          "取Lyapunov函数$V$=$\\b{s}$$^{\\r{T}}$$\\b{s}$/2，则$\\d{V}$=−Σ$s$$_{i}$[$k$$_{i}$tanh($s$$_{i}$/$φ$)+$d$$_{i}$]，从而"),
    ("eq", r"\dot{V}\le-\sum_{i=1}^{3}\left|s_{i}\right|\left[k_{i}\tanh\left(\left|s_{i}\right|/\varphi\right)-D_{i}\right]"),
    ("p", "当$k$$_{i}$>$D$$_{i}$时，$\\d{V}$在|$s$$_{i}$|≤$φ$artanh($D$$_{i}$/$k$$_{i}$)的小邻域之外负定，滑模变量收敛到该邻域内；"
          "在滑模面上$\\d{\\b{e}}$=−$λ\\b{e}$，跟踪误差指数收敛。与常规滑模相比，积分项使常值或慢变扰动"
          "（如持续打滑造成的速度损失）在稳态时由$λ$∫$\\b{e}$d$τ$补偿，从而消除稳态偏差。外环输出经"
          "$\\b{v}$$_{\\r{c}}$=$\\b{R}$$^{\\r{T}}$($θ$)$\\d{\\b{q}}$$_{\\r{c}}$转换为车体速度，再由式(3)得到各轮参考转速；"
          "当某轮参考转速超过限幅值$ω$$_{\\r{max}}$时，4个参考转速按同一比例缩小，以保持合成速度方向不变。"),
    ("h2", "3.3", "转速内环"),
    ("p", "直流减速电机与车轮可近似为一阶惯性环节$τ\\d{ω}$+$ω$=$K$$_{\\r{m}}$($u$−$u$$_{\\r{L}}$)，其中$u$∈[−1, 1]为PWM占空比，"
          "$u$$_{\\r{L}}$为折算负载。内环采用带速度前馈的增量式PID"),
    ("eq", r"u(k)=\frac{\omega_{\mathrm{ref}}(k)}{K_{\mathrm{m}}}+u_{\mathrm{I}}(k)"),
    ("eq", r"\Delta u_{\mathrm{I}}(k)=K_{\mathrm{I}}T_{\mathrm{s}}e_{\omega}(k)-K_{\mathrm{P}}\Delta\omega(k)"),
    ("p", "式中，$e$$_{ω}$=$ω$$_{\\r{ref}}$−$ω$，$Δω$($k$)=$ω$($k$)−$ω$($k$−1)，$T$$_{\\r{s}}$=10 ms，积分状态按"
          "$u$$_{\\r{I}}$($k$)=sat[$u$$_{\\r{I}}$($k$−1)+$Δu$$_{\\r{I}}$($k$)]累加。前馈项直接给出稳态所需占空比，反馈项只需修正模型误差和负载扰动；"
          "比例项作用于测量值而非误差，避免参考转速阶跃时的比例冲击；sat(·)将积分状态限制在"
          "[−1−$u$$_{\\r{ff}}$, 1−$u$$_{\\r{ff}}$]内，防止PWM饱和时积分饱和。转速由编码器在一个周期内的计数差$Δn$计算，"
          "$ω$=2π$Δn$/($NT$$_{\\r{s}}$)，$N$=1 560。"),
    ("h2", "3.4", "航向估计与打滑检测"),
    ("p", "打滑使式(4)给出的里程计横摆角速度失真，航向误差持续累积@[12]；MEMS陀螺仪不受打滑影响，但存在零偏，"
          "直接积分会产生漂移。为此以$\\b{x}$=[$θ$, $b$$_{\\r{g}}$]$^{\\r{T}}$为状态建立卡尔曼滤波器@[11]"),
    ("eq", r"\theta_{k}=\theta_{k-1}+\left(\omega_{\mathrm{g},k}-b_{\mathrm{g},k-1}\right)T_{\mathrm{s}}"),
    ("p", "式中，$ω$$_{\\r{g}}$为陀螺仪输出；零偏按随机游走$b$$_{\\r{g},k}$=$b$$_{\\r{g},k−1}$+$w$$_{\\r{b}}$传播，$w$$_{\\r{b}}$为过程噪声。机器人静止（各轮参考转速与测量转速均为零）时，"
          "车体角速度真值为零，陀螺仪输出即为零偏的直接观测，以$z$$_{k}$=$ω$$_{\\r{g},k}$进行零速修正（ZUPT）更新零偏估计。"
          "运动过程中计算编码器与去零偏陀螺仪的横摆角速度残差"),
    ("eq", r"r_{\omega}=\omega_{z,\mathrm{enc}}-\left(\omega_{\mathrm{g}}-\hat{b}_{\mathrm{g}}\right)"),
    ("p", "对其作0.2 s滑动平均，若|$r$$_{ω}$|>5 (°)/s则判定为打滑，此时屏蔽里程计航向、降低里程计位置量测的权重，"
          "并向上位机上报打滑标志。完整的双闭环控制结构如图{ctrl}所示。"),
    ("fig", "fig_ctrl.png", "双闭环运动控制系统框图", 7.6),

    ("h1", "4", "仿真验证"),
    ("h2", "4.1", "仿真条件"),
    ("p", "在Python中搭建包含电机动态、编码器量化、车轮打滑和测量噪声的数值仿真模型，物理步长1 ms，外环与内环周期分别为"
          "20 ms和10 ms。主要参数为：$r$=0.05 m，$a$=0.16 m，$b$=0.14 m，$K$$_{\\r{m}}$=24 rad/s，$τ$=0.10 s，"
          "$ω$$_{\\r{max}}$=24 rad/s；转速环$K$$_{\\r{P}}$=0.08，$K$$_{\\r{I}}$=1.5；外环$λ$=1.5，"
          "$\\b{K}$=diag(0.12, 0.12, 0.15)，$φ$=0.01。作为对照，以相同结构的PID外环"
          "$\\d{\\b{q}}$$_{\\r{c}}$=$\\d{\\b{q}}$$_{\\r{d}}$+$K$$_{\\r{p}}\\b{e}$+$K$$_{\\r{i}}$∫$\\b{e}$d$τ$"
          "（$K$$_{\\r{p}}$=1.5，$K$$_{\\r{i}}$=0.6）进行比较。"),
    ("h2", "4.2", "转速环性能"),
    ("p", "参考转速在0.1 s时阶跃至15 rad/s，0.7~1.1 s施加相当于18%满占空比的负载扰动，3种方案的"
          "性能指标见表4（上升时间按达到参考值的90%计）。开环前馈控制无超调，但对负载没有抑制能力，转速跌落28.3%且不能恢复；"
          "增量式PID（$K$$_{\\r{P}}$=0.045，$K$$_{\\r{I}}$=0.9）在保证快速性的同时产生8.2%的超调；加入速度前馈后，"
          "上升时间0.096 s，超调量降至2.2%，稳态误差0.03%，负载扰动下的转速跌落减小到7.2%，并在扰动期间恢复至参考值。"
          "可见前馈承担了主要的稳态控制量，使反馈增益可以向抗扰性能倾斜而不增加超调。"),
    ("tab", "转速环性能指标对比", ["控制方案", "上升时间/s", "超调量/%", "稳态误差/%", "负载跌落/%"],
     [["开环前馈", "0.229", "0", "0.41", "28.3"],
      ["增量式PID", "0.097", "8.22", "0.23", "9.46"],
      ["增量式PID+前馈", "0.096", "2.18", "0.03", "7.19"]], [1300, 850, 800, 850, 800]),
    ("h2", "4.3", "轨迹跟踪"),
    ("p", "期望轨迹为“8”字形：$X$$_{\\r{d}}$=1.2sin(π$t$/10)，$Y$$_{\\r{d}}$=0.6sin(π$t$/5)，$θ$$_{\\r{d}}$=0.5sin(π$t$/10)，"
          "周期20 s，同时包含平移与姿态变化，能充分体现全向运动特性。初始位姿偏差为(−80 mm, 60 mm, 0.12 rad)；"
          "各轮存在2%±1%的基础滑转；6~9 s模拟低附着地面，左前与左后轮滑转率升至30%；12~15 s施加世界系等效速度扰动"
          "(0.06 m/s, −0.05 m/s, 0.08 rad/s)；位姿测量叠加标准差为2 mm、2 mm、0.004 rad的白噪声。"),
    ("p", "跟踪结果如图{traj}所示，2 s以后的误差统计见表5。PID外环在打滑段和外扰段分别出现42.5 mm和24.7 mm的位置偏差，"
          "且需要较长时间依靠积分项消除；积分滑模控制在两段的最大偏差分别为5.0 mm和6.9 mm，全程位置均方根误差由19.59 mm"
          "降至2.50 mm（降低87%），航向均方根误差由2.22°降至0.29°。积分滑模进入5 mm误差带略慢（2.02 s），但此后误差始终保持在毫米级。"),
    ("fig", "fig_traj.png", "“8”字轨迹跟踪结果", 6.8),
    ("tab", "轨迹跟踪误差统计", ["指标", "PID", "积分滑模"],
     [["位置均方根误差/mm", "19.59", "2.50"],
      ["最大位置误差/mm", "42.66", "7.06"],
      ["打滑段最大位置误差/mm", "42.54", "5.01"],
      ["外扰段最大位置误差/mm", "24.66", "6.90"],
      ["航向均方根误差/(°)", "2.22", "0.29"],
      ["最大航向误差/(°)", "4.05", "1.36"],
      ["进入5 mm误差带时间/s", "1.22", "2.02"]], [2400, 1100, 1100]),
    ("h2", "4.4", "航向估计"),
    ("p", "对比3种航向估计方法，机器人运动前静止2 s用于零速修正，陀螺仪零偏设为0.12 (°)/s。编码器里程计在打滑段"
          "航向误差迅速增至26.9°，打滑结束后仍残留12.5°；陀螺仪直接积分不受打滑影响，但零偏使误差随时间线性增长，"
          "20 s后达2.36°；零速修正卡尔曼滤波（图中记为“零速修正KF”）估计的零偏为0.109 (°)/s，补偿后全程航向误差不超过0.19°。"
          "基于角速度残差的打滑检测在打滑段的检出率为95%，误报率为1.7%。"),
    ("h2", "4.5", "MATLAB/Simulink交叉验证与蒙特卡洛分析"),
    ("p", "为排除单一仿真程序的实现误差，并检验控制器在参数摄动下的鲁棒性，在MATLAB R2024b/Simulink中按图{simulink}独立重建闭环模型："
          "控制器与逆运动学以离散MATLAB Function模块实现，电机以状态空间模块描述，车体子系统包含打滑、外扰、正运动学与定位噪声。求解器为定步长ode4，步长1 ms，工况与4.3节相同。"
          "标称工况下，积分滑模与PID的位置均方根误差分别为2.51 mm和19.60 mm，与Python结果（2.50 mm、19.59 mm）相差不足0.5%，"
          "两套独立实现相互印证。"),
    ("fig", "fig_simulink.png", "Simulink闭环仿真模型", 6.8),
    ("p", "在此基础上进行50组蒙特卡洛仿真，每组随机抽取：电机增益±15%、时间常数±25%、打滑段滑移率0.15~0.45、"
          "外扰幅值0.5~1.5倍、初始位姿偏差(±100 mm, ±100 mm, ±0.15 rad)以及噪声种子，两种控制器各运行一次，"
          "共100次仿真批量执行仅耗时33.8 s。结果如图{mc}所示：积分滑模的位置均方根误差为"
          "(2.69±0.65) mm，最大4.27 mm，PID为(20.27±4.45) mm；50组中积分滑模全部优于PID，误差比均值为0.134；"
          "打滑段最大位置误差均值由43.1 mm降至5.2 mm。航向误差呈现明显分化：滑移率小于0.3时积分滑模的航向均方根误差仅"
          "0.14°~0.21°，大于0.3时增至0.39°~2.67°，二者相关系数达0.92。原因是强打滑引起的横摆扰动超过了切换增益"
          "$k$$_{3}$=0.15 rad/s，式(9)的到达条件$k$$_{i}$>$D$$_{i}$不再满足，误差只能依靠积分项缓慢消除。"
          "因此应按最大滑移率整定$k$$_{3}$，或结合打滑检测在线增大切换增益。"),
    ("fig", "fig_mc.png", "50组蒙特卡洛仿真误差分布", 6.8),
    ("h2", "4.6", "基于Simscape Multibody的整车逆动力学校核"),
    ("p", "为检验1.3节的电机选型，由SolidWorks导出的STL网格与位姿清单在MATLAB中以脚本自动搭建Simscape Multibody整车模型："
          "车体经平面副与大地相连，4个车轮经转动副与车体相连，各零件以File Solid模块导入几何；车体质量13 kg（含电机与电池）、"
          "载荷5 kg、单轮0.5 kg。以车体位姿和轮转角为运动输入，由模型逆解维持该运动所需的关节力与力矩，"
          "经逆运动学矩阵的伪逆将车体广义力分配到四轮，再叠加滚动阻力矩（$μ$=0.05）和车轮转动惯量力矩，得到单轮驱动转矩。"
          "图{simscape}a为该三维模型按积分滑模仿真结果回放的“8”字运动叠加图。期望“8”字轨迹下（图{simscape}b），"
          "单轮转矩峰值0.21 N·m、均方根0.13 N·m，跳变处为车轮换向时滚动阻力矩反号；满载以1.0 m/s$^{2}$加速至0.65 m/s时（图{simscape}c），"
          "模型求得纵向合力20.00 N，与$ma$一致，单轮转矩峰值0.39 N·m，为额定转矩的48%。该值低于1.3节估算的0.53 N·m，"
          "差值来自估算中按横移工况计入的力传递效率$η$，二者相互印证，表明所选电机留有足够裕量。"),
    ("fig", "fig_simscape.png", "Simscape Multibody整车三维回放与单轮驱动转矩", 6.4),
    ("h2", "4.7", "基于velxio的下位机电路级仿真"),
    ("p", "为验证下位机固件在单片机上的可执行性与实时性，在velxio在线仿真平台搭建下位机电路（图{velxio}），"
          "由于元件库中没有DRV8871，"
          "采用控制逻辑相同的TB6612FNG：2片双H桥驱动4台带霍尔编码器的减速电机（11线、减速比30），"
          "编码器A相仍接外部中断D2、D3、D18、D19，其余引脚按TB6612接口相应调整。"
          "固件经arduino-cli本地编译（Flash 14.9 KB，RAM 2.7 KB）后以HEX文件加载运行。"),
    ("p", "初版固件采用计数差法测速和PI+前馈控制，超调量达15.6%：660计数/转的编码器在10 ms窗口内量化步长约0.95 rad/s，"
          "滤波引入相位滞后；且电机模型存在约40 ms纯滞后，积分项在滞后期间持续累积。为此作3点改进：①M/T法测速，中断服务程序同时记录计数和边沿时间戳，以窗口内首末边沿的时间差计算转速；"
          "②上电自整定，对每台电机施加占空比0.4→0.8的阶跃，以28.3%/63.2%两点法辨识一阶加纯滞后模型"
          "$K$e$^{−θs}$/($τs$+1)，再按SIMC规则@[14]取$K$$_{\\r{c}}$=$τ$/[$K$($τ$$_{\\r{c}}$+$θ$)]、"
          "$T$$_{\\r{i}}$=min{$τ$, 4($τ$$_{\\r{c}}$+$θ$)}，$τ$$_{\\r{c}}$=$θ$；③二自由度结构，令PI只作用于参考模型输出与测量值之差"),
    ("eq", r"u=\frac{\omega_{\mathrm{ref}}}{K}+K_{\mathrm{c}}\left(e_{\mathrm{m}}+\frac{1}{T_{\mathrm{i}}}\int e_{\mathrm{m}}\mathrm{d}t\right)"),
    ("p", "式中，$e$$_{\\r{m}}$=$G$$_{\\r{m}}$($s$)$ω$$_{\\r{ref}}$−$ω$，$G$$_{\\r{m}}$($s$)=e$^{−θs}$/($τs$+1)为参考模型。"
          "参考转速阶跃时，前馈直接给出所需占空比，而参考模型输出与电机响应同步变化，$e$$_{\\r{m}}$在纯滞后期间保持为零，"
          "从结构上避免了积分饱和引起的超调。", "noindent"),
    ("fig", "fig_velxio.png", "velxio平台下位机仿真电路", 6.8),
    ("fig", "fig_velxio_track.png", "velxio下位机电机辨识、转速跟踪与避障减速结果", 5.8),
    ("p", "图{velxio_track}a为1号电机的辨识数据，得到$K$=30.4 rad/s，$τ$=0.212 s，$θ$=0.042 s，拟合决定系数0.995，"
          "4台电机结果相差小于0.5%，$K$$_{\\r{c}}$=0.083、$T$$_{\\r{i}}$=0.212 s。图{velxio_track}b为23.5~48 s的串口记录"
          "，灰色区间内障碍物距离由100 cm设为22 cm。对20个阶跃段的46个车轮响应统计"
          "（3点中值滤波剔除仿真器帧调度抖动造成的12个单点跌落，人工操作的13.9~16 s不计入），"
          "稳态误差平均0.64%，超调量平均2.2%，5%调节时间平均0.91 s；与初版固件（1.67%、15.6%、1.30 s）相比，"
          "超调量降低86%，稳态误差降低62%，调节时间缩短30%。障碍物距离为21.2 cm时，前进段参考转速由12.98 rad/s降至"
          "5.33 rad/s，为无障碍时的41%，与减速律($d$−15)/15一致，横移、旋转与后退不受影响。"
          ""),

    ("h1", "5", "结论"),
    ("p", "（1）设计了X形布置、中心摆臂悬挂、封闭外壳的四麦克纳姆轮全向移动机器人，在SolidWorks中完成整机三维建模；"
          "考虑45°辊子的力传递效率完成驱动电机选型，Simscape Multibody逆动力学校核表明满载1.0 m/s$^{2}$加速时单轮峰值转矩0.39 N·m，为额定值的48%。"),
    ("p", "（2）构建了树莓派4B与Arduino Mega 2560的上下位机分层硬件架构，将50 Hz位姿控制与100 Hz转速闭环分离，"
          "并设置超声波减速/急停、指令超时、电量监测等多重安全机制。"),
    ("p", "（3）提出积分滑模位姿外环与带前馈的增量式PID转速内环相结合的双闭环控制方案。在打滑和外扰作用下“8”字轨迹位置"
          "均方根误差为2.50 mm，较PID外环降低87%，并经MATLAB/Simulink独立模型与50组蒙特卡洛仿真验证；"
          "滑移率超过0.3时切换增益需相应提高。零速修正卡尔曼滤波的航向估计误差小于0.19°。"),
    ("p", "（4）velxio电路级仿真验证了下位机固件功能；M/T法测速、在线辨识与SIMC整定的二自由度转速控制使超调量由15.6%降至2.2%。"
          "后续将完成样机制作与实验，并研究基于打滑检测的在线驱动力分配方法。"),
]

# 参考文献：中文条目附英文译文
REFS = [
    ("谭民，王硕. 机器人技术研究进展[J]. 自动化学报，2013，39(7)：963-972.",
     "TAN Min，WANG Shuo. Research progress on robotics[J]. Acta Automatica Sinica，2013，39(7)：963-972."),
    ("ILON B E. Wheels for a course stable selfpropelling vehicle movable in any desired direction on the ground "
     "or some other base：US3876255[P]. 1975-04-08.", None),
    ("MUIR P F，NEUMAN C P. Kinematic modeling for feedback control of an omnidirectional wheeled mobile robot[C]//"
     "Proceedings of 1987 IEEE International Conference on Robotics and Automation. Raleigh：IEEE，1987：1772-1778.", None),
    ("TAHERI H，QIAO B，GHAEMINEZHAD N. Kinematic model of a four mecanum wheeled mobile robot[J]. "
     "International Journal of Computer Applications，2015，113(3)：6-9.", None),
    ("唐炜，刘勇，胡海秀，等. 全向移动平台运动学分析及自适应控制器设计[J]. 机械科学与技术，2017，36(6)：883-889.",
     "TANG Wei，LIU Yong，HU Haixiu，et al. Kinematics analysis and self-adaptive controller design of "
     "omni-directional movement platform[J]. Mechanical Science and Technology for Aerospace Engineering，2017，36(6)：883-889."),
    ("王明明，朱莹莹，张磊，等. 麦克纳姆轮驱动的移动机器人自适应滑模控制器设计[J]. 西北工业大学学报，2018，36(4)：627-635.",
     "WANG Mingming，ZHU Yingying，ZHANG Lei，et al. An adaptive robust controller for a mobile robot driven by "
     "Mecanum wheels[J]. Journal of Northwestern Polytechnical University，2018，36(4)：627-635."),
    ("杨凌耀，张爱华，徐金龙，等. 基于幂次趋近律的麦克纳姆轮全向移动机器人轨迹跟踪控制[J]. 上海工程技术大学学报，"
     "2022，36(1)：23-30.",
     "YANG Lingyao，ZHANG Aihua，XU Jinlong，et al. Trajectory tracking control of Mecanum wheel omnidirectional "
     "mobile robot based on power reaching law[J]. Journal of Shanghai University of Engineering Science，2022，36(1)：23-30."),
    ("UTKIN V I. Sliding mode control design principles and applications to electric drives[J]. "
     "IEEE Transactions on Industrial Electronics，1993，40(1)：23-36.", None),
    ("UTKIN V，SHI J. Integral sliding mode in systems operating under uncertainty conditions[C]//Proceedings of "
     "35th IEEE Conference on Decision and Control. Kobe：IEEE，1996：4591-4596.", None),
    ("刘金琨. 滑模变结构控制MATLAB仿真：基本理论与设计方法[M]. 3版. 北京：清华大学出版社，2015.",
     "LIU Jinkun. MATLAB simulation for sliding mode control：basic theory and design method[M]. 3rd ed. "
     "Beijing：Tsinghua University Press，2015."),
    ("KALMAN R E. A new approach to linear filtering and prediction problems[J]. Journal of Basic Engineering，"
     "1960，82(1)：35-45.", None),
    ("SIEGWART R，NOURBAKHSH I R，SCARAMUZZA D. Introduction to autonomous mobile robots[M]. 2nd ed. "
     "Cambridge：MIT Press，2011.", None),
    ("QUIGLEY M，CONLEY K，GERKEY B，et al. ROS：an open-source robot operating system[C]//ICRA Workshop on "
     "Open Source Software. Kobe：IEEE，2009.", None),
    ("SKOGESTAD S. Simple analytic rules for model reduction and PID controller tuning[J]. "
     "Journal of Process Control，2003，13(4)：291-309.", None),
]
BIO = ("×××，本科生，主要研究方向为移动机器人运动控制。  E-mail：×××", "")


# =====================================================================
# XML 工具
# =====================================================================
def rpr(sz=None, szcs=None, b=False, i=False, bfalse=False, ifalse=False, east=None, ascii_=None,
        vert=None, hint=True, extra=""):
    f = []
    attrs = []
    if ascii_:
        attrs.append('w:ascii="%s" w:hAnsi="%s"' % (ascii_, ascii_))
    if east:
        attrs.append('w:eastAsia="%s"' % east)
    if hint:
        attrs.append('w:hint="eastAsia"')
    if attrs:
        f.append("<w:rFonts %s/>" % " ".join(attrs))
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
            m = re.match(r"\\(r|b|d)\{", s[k:])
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
            else:  # 加点：在被修饰字符后加组合点 U+0307
                sub = parse_math(inner, flags)
                t, fl = sub[-1]
                sub[-1] = (t + "\u0307", fl)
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
            segs.append((tok[1:], frozenset({"sup"})))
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
PPR_BODY_NOIND = PPR_BODY.replace('<w:ind w:firstLine="425"/>', '<w:ind w:firstLine="0"/>')
PPR_H2 = ('<w:pPr><w:keepNext/><w:topLinePunct/><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/>'
          '<w:spacing w:before="60" w:line="315" w:lineRule="atLeast"/></w:pPr>')
PPR_H1 = '<w:pPr><w:pStyle w:val="2"/></w:pPr>'
PPR_EQ = '<w:pPr><w:pStyle w:val="aff6"/><w:spacing w:before="40" w:after="40" w:line="240" w:lineRule="auto"/></w:pPr>'
PPR_FIG = '<w:pPr><w:pStyle w:val="80"/><w:keepNext/><w:spacing w:before="100" w:line="240" w:lineRule="auto"/></w:pPr>'
PPR_CAP = '<w:pPr><w:pStyle w:val="90"/></w:pPr>'
PPR_TABCAP = '<w:pPr><w:pStyle w:val="aff5"/><w:keepNext/><w:spacing w:before="120" w:after="60"/></w:pPr>'
PPR_REF = ('<w:pPr><w:topLinePunct/><w:adjustRightInd w:val="0"/><w:snapToGrid w:val="0"/>'
           '<w:spacing w:line="240" w:lineRule="atLeast"/><w:ind w:left="442" w:hanging="442"/>'
           '<w:rPr><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr></w:pPr>')


def omml(latex):
    # latex2mathml 会丢失单字母 \mathrm 的正体属性，改用 \text（OMML 中为正体普通文本）
    latex = re.sub(r"\\mathrm\{(\w)\}", r"\\text{\1}", latex)
    # bmatrix 的方括号不随矩阵伸缩，改为 \left[ \right] 定界符（OMML m:d）
    latex = latex.replace(r"\begin{bmatrix}", r"\left[\begin{matrix}").replace(r"\end{bmatrix}", r"\end{matrix}\right]")
    mml = l2m(latex)
    root = XSL(etree.fromstring(mml.encode("utf-8"))).getroot()
    # \dot 被转换为上限结构 limUpp，改为 OMML 重音 m:acc
    M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
    for lu in list(root.iter(M + "limUpp")):
        lim = lu.find(M + "lim")
        if "".join(lim.itertext()).strip() in ("\u02d9", "\u0307", "."):
            acc = etree.Element(M + "acc")
            pr = etree.SubElement(acc, M + "accPr")
            etree.SubElement(pr, M + "chr").set(M + "val", "\u0307")
            acc.append(lu.find(M + "e"))
            lu.getparent().replace(lu, acc)
    return root


eq_no = [0]
fig_no = [0]
tab_no = [0]


def build_eq(latex):
    """显示公式：无框两单元格表格，左格为居中的显示公式（oMathPara），右格为右对齐编号"""
    eq_no[0] += 1
    om = omml(latex)
    M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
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
        '<w:jc w:val="right"/></w:pPr><w:r><w:t>(%d)</w:t></w:r></w:p></w:tc></w:tr></w:tbl>' % (W, eq_no[0]))
    p = tbl.findall(".//" + qn("w:p"))[0]
    para = etree.SubElement(p, "{%s}oMathPara" % M)
    ppr = etree.SubElement(para, "{%s}oMathParaPr" % M)
    etree.SubElement(ppr, "{%s}jc" % M).set("{%s}val" % M, "center")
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
    cap_p = P(PPR_CAP, [run_xml("图%d  " % fig_no[0], rpr()), *markup_runs(cap, {})])
    if not legend:
        return [p, cap_p]
    # 图注（零部件名称），小五号、居中、两侧缩进
    leg_p = P('<w:pPr><w:pStyle w:val="90"/><w:spacing w:before="0" w:after="60" w:line="220" w:lineRule="atLeast"/>'
              '<w:ind w:left="240" w:right="240"/><w:jc w:val="both"/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:pPr>',
              markup_runs(legend, {"sz": 15, "szcs": 15}))
    return [p, cap_p, leg_p]


def cell_xml(text, w, top=None, bottom=None, bold=False, keep=True):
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


def build_table(cap, head, rows, widths):
    tab_no[0] += 1
    cap_p = P(PPR_TABCAP, [run_xml("表", rpr()), run_xml("%d" % tab_no[0], rpr(b=True)), run_xml("  ", rpr()),
                           *markup_runs(cap, {})])
    grid = "".join('<w:gridCol w:w="%d"/>' % w for w in widths)
    trs = []
    trs.append("<w:tr><w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>%s</w:tr>" %
               "".join(cell_xml(h, w, top=12, bottom=4) for h, w in zip(head, widths)))
    for k, row in enumerate(rows):
        last = k == len(rows) - 1
        trs.append("<w:tr><w:trPr><w:cantSplit/></w:trPr>%s</w:tr>" %
                   "".join(cell_xml(c, w, bottom=12 if last else None, keep=not last) for c, w in zip(row, widths)))
    tbl = parse_xml(
        '<w:tbl %s><w:tblPr><w:tblW w:w="%d" w:type="dxa"/><w:jc w:val="center"/>'
        '<w:tblBorders><w:top w:val="single" w:sz="12" w:space="0" w:color="auto"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="auto"/></w:tblBorders>'
        '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="46" w:type="dxa"/><w:right w:w="46" w:type="dxa"/>'
        '</w:tblCellMar><w:tblLook w:val="0000"/></w:tblPr><w:tblGrid>%s</w:tblGrid>%s</w:tbl>'
        % (W, sum(widths), grid, "".join(trs)))
    # 表后留一点空
    after = P('<w:pPr><w:spacing w:line="120" w:lineRule="exact"/><w:rPr><w:sz w:val="10"/></w:rPr></w:pPr>', [])
    return [cap_p, tbl, after]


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


# 中文题名
set_runs(ps[1], [run_xml(TITLE, rpr(extra="<w:bCs/>"))])
# 作者、单位
set_runs(ps[2], [run_xml(AUTHOR, rpr(ascii_="仿宋", east="仿宋_GB2312", szcs=28))])
set_runs(ps[3], [run_xml(AFFIL, rpr())])
ps[4]._p.getparent().remove(ps[4]._p)
# 摘要、关键词、分类号
HEI = dict(ascii_="黑体", east="黑体")
set_runs(ps[6], [run_xml("摘要：", rpr(sz=18, extra="<w:bCs/>", **HEI))] +
         markup_runs(ABSTRACT, {"sz": 18, "szcs": 18}))
set_runs(ps[7], [run_xml("关键词：", rpr(sz=18, szcs=21, east="黑体"))] +
         [run_xml(KEYWORDS, rpr(sz=18, szcs=21))])
set_runs(ps[8], [run_xml("中图分类号：", rpr(sz=18, szcs=21, east="黑体")), run_xml(CLC, rpr(sz=18, hint=False))])
# 英文
set_runs(ps[10], [run_xml(EN_TITLE, rpr(sz=30, szcs=30))])
set_runs(ps[12], [run_xml(EN_AUTHOR, rpr(sz=24, szcs=24, ifalse=True, extra="<w:iCs/>"))])
set_runs(ps[13], [run_xml(EN_AFFIL, rpr(ifalse=True, extra="<w:iCs/>"))])
ps[14]._p.getparent().remove(ps[14]._p)
set_runs(ps[16], [run_xml("Abstract：", rpr(sz=18))] +
         markup_runs(EN_ABSTRACT, {"sz": 18, "szcs": 18, "extra": '<w:b w:val="0"/>'}))
set_runs(ps[17], [run_xml("Key words：", rpr(sz=18, szcs=18, b=True)), run_xml(EN_KEYWORDS, rpr(sz=18, szcs=18))])
# 首节页码从 1 开始
for pg in body.iter(qn("w:pgNumType")):
    pg.set(qn("w:start"), "1")

# 删除模板正文（第 20 段 ~ 第 185 段及其间表格），保留第 186 段（两栏分节符）
start, end = ps[20]._p, ps[186]._p
el = start
to_del = []
while el is not end:
    to_del.append(el)
    el = el.getnext()
for e in to_del:
    body.remove(e)
for r in list(end):
    if r.tag != qn("w:pPr"):
        end.remove(r)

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
        new.append(P(PPR_H2, [run_xml(blk[1] + "  ", rpr(b=True, hint=False)),
                              run_xml(blk[2], rpr(east="黑体"))]))
    elif kind == "p":
        ppr = PPR_BODY_NOIND if len(blk) > 2 and blk[2] == "noindent" else PPR_BODY
        new.append(P(ppr, markup_runs(figref(blk[1]), {"szcs": 21})))
    elif kind == "eq":
        new += build_eq(blk[1])
    elif kind == "fig":
        new += build_fig(doc, *blk[1:])
    elif kind == "tab":
        new += build_table(*blk[1:])

# 参考文献
new.append(P('<w:pPr><w:pStyle w:val="aff2"/><w:spacing w:before="120" w:line="360" w:lineRule="auto"/></w:pPr>',
             [run_xml("参  考  文  献", rpr())]))
R18 = rpr(sz=18, szcs=18)
for k, (zh, en) in enumerate(REFS, 1):
    new.append(P(PPR_REF, [run_xml(" ", R18), run_xml("[%d]" % k, rpr(sz=18, szcs=18, hint=False)),
                           run_xml("\t", rpr(sz=18, szcs=18, extra='<w:w w:val="50"/>')), run_xml(zh, R18)]))
    if en:
        new.append(P(PPR_REF, [run_xml("\t" + en, R18)]))
# 作者简介
new.append(P('<w:pPr><w:spacing w:before="160"/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:pPr>',
             [run_xml("作者简介：", rpr(sz=15, szcs=15, east="黑体", hint=False)),
              run_xml(BIO[0], rpr(sz=15, szcs=15))]))
BIO[1] and new.append(P('<w:pPr><w:ind w:firstLine="600"/><w:rPr><w:sz w:val="15"/><w:szCs w:val="15"/></w:rPr></w:pPr>',
             [run_xml(BIO[1], rpr(sz=15, szcs=15))]))

for e in new:
    end.addprevious(e)

doc.save(OUT)
print("saved", OUT, "eq", eq_no[0], "fig", fig_no[0], "tab", tab_no[0])
