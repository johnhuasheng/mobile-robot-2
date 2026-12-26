# -*- coding: utf-8 -*-
"""论文内容（四轮独立转向巡检机器人）。所有数字从仿真输出 json 读取，避免与结果文件不一致。
块格式：("h1", 编号, 标题) ("h2", 编号, 标题) ("p", 文本) ("eq", latex, 标签) ("fig", 文件, 图题, 宽cm[, 图注])
("tab", 表题, 表头, 行, 列宽, 标签)。正文中 图{名} / 式(标签) / 表{标签} 自动换成编号，@[n] 为上标引文。
写作约定（老师板书）：正文不用分号，式中说明写成一句话，分条列举用 (1) ……；(2) ……。"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ML = os.path.join(ROOT, "MATLAB仿真")


def js(p):
    return json.load(open(p, encoding="utf-8"))


DP = js(os.path.join(HERE, "design_params.json"))
NO = js(os.path.join(ML, "nominal_stats.json"))
MC = js(os.path.join(ML, "mc_stats.json"))
SA = js(os.path.join(ML, "sat_stats.json"))
SS = js(os.path.join(ML, "simscape_stats.json"))
SL = js(os.path.join(ML, "slx_check.json"))
VX = js(os.path.join(ROOT, "velxio仿真", "velxio_stats.json"))
C = DP["calc"]
MO = DP["motor"]
f1 = lambda x: "%.1f" % x
f2 = lambda x: "%.2f" % x
pct = lambda x: "%.0f%%" % (100 * x)

me, mm, mb = MC["MPC_ESO"], MC["MPC"], MC["BS"]
red_bs = 1 - me["rms_p"]["mean"] / mb["rms_p"]["mean"]
red_mpc = 1 - me["rms_p"]["mean"] / mm["rms_p"]["mean"]
sr, sc = SA["ratio"], SA["clip"]
slip_red = 1 - sr["slip_rms"] / sc["slip_rms"]
tr, fl, sl = SS["trajectory"], SS["flat_accel"], SS["slope_start"]
nf, nme, nbs = SL["noisefree_MPC_ESO"], SL["nominal_MPC_ESO"], SL["nominal_BS"]
idn = VX["ident"]
rng = lambda k, fmt="%.2f": (fmt % min(d[k] for d in idn)) + "～" + (fmt % max(d[k] for d in idn))
rel = [v["rel_rms"] for v in VX["track"].values()]
ob = VX["obstacle"]
# 文中“MPC-ESO 均方根误差与最大误差均为最小”的依据
assert all(NO["MPC_ESO"][k] <= min(NO["MPC"][k], NO["BS"][k]) for k in ("rms_p", "max_p"))

TITLE = "四轮独立转向巡检机器人设计与\n扰动补偿模型预测控制"
# 个人信息一律为占位符，填写方法见 01_提交文件/个人信息填写说明.txt
AUTHOR = "【姓名】"
AFFIL = "（无锡太湖学院【学院】  【学校地址】  【邮编】）"
ABSTRACT = (
    "针对户外园区与变电站巡检中狭窄通道机动困难、侧坡与湿滑路面扰动导致轨迹跟踪精度下降的问题，"
    "设计一种四轮独立转向（4WS）巡检机器人，并提出扩张状态观测器（ESO）补偿的线性时变模型预测控制（LTV-MPC）方法。"
    "结构上采用转向-驱动一体轮组、纵臂独立悬挂和±100°转向范围，在SolidWorks中完成参数化建模，并按爬坡起步工况完成电机选型。"
    "建立4WS正逆运动学、以瞬心统一描述的四种运动模式和含轮胎滑移的平面动力学模型。"
    "上层以ESO估计集总扰动并前馈至LTV-MPC预测模型，下层采用转向-驱动协调、等比例轮速限幅与抗饱和PI控制。"
    "MATLAB脚本闭环模型的100组参数摄动蒙特卡洛仿真中，位置均方根误差为(%s±%s) mm，较反步法降低%s，%s的工况优于反步法。"
    "轮速饱和时，等比例限幅使转弯半径误差由%s%%降至%s%%，接地点滑移速度降低%s。"
    "Simscape Multibody逆动力学校核表明，满载15°坡起步时单轮峰值转矩为额定值的%s。"
    "Velxio电路级仿真中，下位机固件完成了辨识整定、多模式轮速跟踪与避障减速。"
    % (f2(me["rms_p"]["mean"]), f2(me["rms_p"]["std"]), pct(red_bs), pct(MC["ratio_rms_MPCESO_BS"]["frac_better"]),
       f1(sc["R_err_pct"]), f1(abs(sr["R_err_pct"])), pct(slip_red), pct(sl["T_max_ratio_rated"])))
assert pct(red_bs) == pct(red_mpc), "正文写“均降低约”，两者需相同"
KEYWORDS = "四轮独立转向；巡检机器人；模型预测控制；扩张状态观测器；等比例限幅；多体动力学"
CLC = "TP242"
EN_TITLE = ("Design of a Four-Wheel Independent Steering Inspection Robot and "
            "Disturbance-Compensated Model Predictive Control")
EN_AUTHOR = "【Name in pinyin】"
EN_AFFIL = "(【School of ×××】, Wuxi Taihu University, 【City】 【Postcode】)"
EN_ABSTRACT = (
    "Outdoor inspection robots in parks and substations must manoeuvre in narrow passages and keep accurate tracking "
    "on side slopes and wet pavement. A four-wheel independent steering (4WS) inspection robot is designed, and a "
    "linear time-varying model predictive controller (LTV-MPC) compensated by an extended state observer (ESO) is "
    "proposed. Integrated steer-drive wheel modules, trailing-arm suspensions and a ±100° steering range are adopted, "
    "the robot is modelled parametrically in SolidWorks, and the drive motors are sized by the slope-start case. "
    "The forward and inverse kinematics, four motion modes described by the instantaneous centre of rotation, and a "
    "planar dynamic model with tyre slip are established. In the upper layer the ESO estimates the lumped disturbance "
    "and feeds it forward into the MPC prediction model. The lower layer performs steer-drive coordination, "
    "proportional wheel-speed limiting and anti-windup PI control. In 100 Monte Carlo runs of the MATLAB script closed-loop model with perturbed parameters "
    "the RMS position error is (%s±%s) mm, %s lower than that of a backstepping controller, which is outperformed in "
    "%s of the runs. Under wheel-speed saturation the proportional limiting reduces the turning-radius error from "
    "%s%% to %s%% and the contact slip velocity by %s. Simscape Multibody inverse dynamics shows that the peak wheel "
    "torque in a fully loaded 15° slope start is %s of the rated value. In a Velxio circuit-level simulation the "
    "lower-level firmware performs identification-based tuning, multi-mode wheel-speed tracking and obstacle slow-down."
    % (f2(me["rms_p"]["mean"]), f2(me["rms_p"]["std"]), pct(red_bs), pct(MC["ratio_rms_MPCESO_BS"]["frac_better"]),
       f1(sc["R_err_pct"]), f1(abs(sr["R_err_pct"])), pct(slip_red), pct(sl["T_max_ratio_rated"])))
EN_KEYWORDS = ("four-wheel independent steering; inspection robot; model predictive control; "
               "extended state observer; proportional limiting; multibody dynamics")

# ---------------------------------------------------------------- 表
t1 = ("主要设计参数", ["参数", "数值"], [
    ["外形尺寸（长×宽×高）", "%d mm×%d mm×%d mm" % (DP["L_total"], DP["W_total"], DP["H_total"])],
    ["整机质量/满载校核质量", "%d kg/%d kg" % (DP["m"], 1.2 * DP["m"])],
    ["车轮半径/轴距/轮距", "%d mm/%d mm/%d mm" % (DP["r"], 2 * DP["a"], 2 * DP["b"])],
    ["转向范围/主销最大角速度", "±%d°/%d°·s$^{-1}$" % (DP["steer_range"], round(C["steer_rate"] * 57.2958))],
    ["最高车速/最大加速度", "%.1f m/s/%.1f m/s$^{2}$" % (DP["v_max"], DP["a_max"])],
    ["爬坡/越障", "%d°/%d mm" % (DP["slope"], DP["step"])],
    ["轮毂伺服电机", "%d W，%.1f/%.0f N·m，%d r/min" % (MO["P_rated"], MO["T_rated"], MO["T_peak"], MO["n_rated"])],
    ["转向舵机（经1:2齿轮副）", "%.1f N·m×%.0f=%.1f N·m" % (DP["servo"]["T_rated"], DP["servo"]["gear"], C["M_avail"])],
    ["电池/续航", "%.1f V %.0f A·h/%.1f h" % (DP["battery"]["V"], DP["battery"]["Ah"], C["t_run"])],
    ["横摆转动惯量 $I_z$", "%.2f kg·m$^{2}$" % C["Iz"]],
], [2236, 2400])
t2 = ("控制器参数", ["参数", "数值"], [
    ["上层/下层/对象积分周期", "50 ms/10 ms/1 ms"],
    ["预测时域 $N$", "20（1 s）"],
    ["权重 $\\b{Q}$，$\\b{W}$，$\\b{S}$", "diag(30,30,15)，diag(0.2,0.2,0.1)，diag(3,3,1.5)"],
    ["速度约束", "|$v_x$|,|$v_y$|≤1.2 m/s，|ω|≤1.5 rad/s"],
    ["增量约束", "1.0 m/s$^{2}$×$T_{\\r{s}}$，2.0 rad/s$^{2}$×$T_{\\r{s}}$"],
    ["下层等效时间常数 $τ_{\\r{v}}$", "0.07 s（阶跃辨识）"],
    ["ESO带宽 $ω_{\\r{o}}$", "4 rad/s"],
    ["轮速PI $K_{\\r{p}}$/$K_{\\r{i}}$", "4.0 N·m·s/rad/30 N·m/rad"],
    ["反步法 $\\b{K}_1$/$\\b{K}_2$", "diag(5,5,5)/diag(12,12,12)"],
], [1736, 2900])
row = lambda nm, s: [nm, f2(s["rms_p"]), f2(s["max_p"]), "%.3f" % s["rms_th"], f2(s["t_conv"]),
                     f1(s["max_p_slope"]), f1(s["max_p_wet"])]
t3 = ("标称工况跟踪性能（统计区间 $t$≥3 s）", ["控制器", "RMS/mm", "最大/mm", "航向RMS/(°)", "收敛/s", "侧坡段/mm",
                                       "湿滑段/mm"],
      [row("MPC-ESO", NO["MPC_ESO"]), row("MPC", NO["MPC"]), row("反步法", NO["BS"]),
       ["Simulink", f2(nme["simulink_rms"]), f2(nme["simulink_max"]), "%.3f" % nme["simulink_rms_th"],
        f2(nme["simulink_tconv"]), "—", "—"]],
      [820, 700, 560, 680, 520, 678, 678])
ms = lambda s, k: "%s±%s" % (f2(s[k]["mean"]), f2(s[k]["std"]))
t4 = ("100组蒙特卡洛仿真统计（均值±标准差）", ["指标", "MPC-ESO", "MPC", "反步法"], [
    ["位置RMS/mm", ms(me, "rms_p"), ms(mm, "rms_p"), ms(mb, "rms_p")],
    ["位置RMS 95%分位/mm", f2(me["rms_p"]["p95"]), f2(mm["rms_p"]["p95"]), f2(mb["rms_p"]["p95"])],
    ["最大位置误差/mm", ms(me, "max_p"), ms(mm, "max_p"), ms(mb, "max_p")],
    ["侧坡段最大/mm", ms(me, "max_p_slope"), ms(mm, "max_p_slope"), ms(mb, "max_p_slope")],
    ["自旋段最大/mm", ms(me, "max_p_spin"), ms(mm, "max_p_spin"), ms(mb, "max_p_spin")],
    ["湿滑段最大/mm", ms(me, "max_p_wet"), ms(mm, "max_p_wet"), ms(mb, "max_p_wet")],
    ["发散组数", "%d" % MC["diverged"]["MPC_ESO"], "%d" % MC["diverged"]["MPC"], "%d" % MC["diverged"]["BS"]],
], [1336, 1100, 1100, 1100])
t5 = ("驱动电机转矩校核（额定 %.1f N·m，峰值 %.0f N·m）" % (MO["T_rated"], MO["T_peak"]),
      ["工况", "质量/kg", "解析/(N·m)", "Simscape/(N·m)", "峰值/额定"], [
    ["巡检轨迹（图{track}）", "%d" % DP["m"], "—", f2(tr["T_max"]), f2(tr["T_max_ratio_rated"])],
    ["平地加速1.0 m/s$^{2}$", "%d" % fl["m"], f2(fl["T_analytic"]), f2(fl["T_max"]), f2(fl["T_max_ratio_rated"])],
    ["15°坡起步0.3 m/s$^{2}$", "%d" % sl["m"], f2(sl["T_analytic"]), f2(sl["T_max"]), f2(sl["T_max_ratio_rated"])],
], [1336, 650, 850, 1000, 800])

BODY = [
    ("h1", "0", "前言"),
    ("p", "移动机器人在户外巡检中需要在园区道路、设备间狭窄通道和带坡度的场地上长时间自主运行@[1]。"
          "差速与阿克曼底盘结构简单，但分别受侧向不可移动和最小转弯半径的约束@[2,3]。"
          "四轮独立转向（4WS）底盘的每个车轮都能独立转向和驱动，可在阿克曼转向、反相转向、蟹行与原地自旋之间切换，"
          "兼具全向机动性和越野能力，但各轮转角必须满足统一瞬心约束，否则车轮相互拖拽@[4]。"
          "FNADI等@[5]针对前后双转向轴的越野移动机器人建立了含轮地侧向滑移的动力学模型，"
          "以模型预测控制（MPC）在转向角限位与轮胎附着约束下求解前后轮转角，并完成了仿真与实车路径跟踪试验。"),
    ("p", "轨迹跟踪方面，KANAYAMA等@[6]提出的基于Lyapunov函数的跟踪控制律奠定了反步法设计的基础。"
          "MPC能显式处理速度和加速度约束，已用于车辆主动转向@[7,8]。"
          "QIAO等@[9]对四轮独立驱动-独立转向电动汽车以MPC跟踪路径，并按扩展动态稳定域协调横摆力矩与后轮主动转向。"
          "户外巡检机器人还受侧坡分力、路面附着突变、轮胎磨损等难以建模的扰动影响，"
          "自抗扰控制以扩张状态观测器（ESO）把这些因素视为集总扰动实时估计并补偿@[10,11]，带宽参数化方法使其整定只需一个参数@[12]。"
          "ZHU等@[13]用线性ESO估计类车移动机器人的建模误差与外部扰动，并在反步控制器中加以补偿。"
          "上述工作多针对乘用车或单一控制器，ESO与MPC在4WS巡检机器人上的结合以及轮速饱和时的瞬心保持问题讨论较少。"),
    ("p", "本文设计一台4WS户外巡检机器人，完成结构设计与电机选型，建立运动学与动力学模型，"
          "提出ESO补偿的线性时变MPC（LTV-MPC）上层控制和含等比例限幅的下层控制，"
          "在MATLAB/Simulink、Simscape Multibody与Velxio平台上完成闭环、蒙特卡洛、逆动力学和电路级仿真，"
          "并与Kanayama系反步法和无ESO的MPC对比。"),

    ("h1", "1", "总体方案与机械结构"),
    ("h2", "1.1", "设计指标与整体布局"),
    ("p", "机器人面向园区与变电站沥青、水泥路面，要求通过15°坡道与40 mm台阶，最高车速1.2 m/s，连续巡检6 h以上。"
          "整机三维模型如图{robot_iso}所示，主要参数见表{par}。车身由铝型材车架、底板与中层安装板组成，"
          "四角设凹口容纳轮组转向扫掠。上壳体悬伸遮盖轮组，腰线设LED状态灯带，前后设防撞条、超声波视窗和急停开关，"
          "顶部为升降立柱与双光谱云台、3D激光雷达和声光报警灯。"
          "如图{sw_views}b所示，磷酸铁锂电池组置于底层中部，工控机、运动控制盒、电机驱动器与配电模块布置在中层，"
          "整机质心高度约0.30 m。"),
    ("fig", "fig_robot_iso.png", "四轮独立转向巡检机器人三维模型", 6.6),
    ("tab",) + t1 + ("par",),
    ("fig", "fig_sw_views.png", "整机侧视尺寸、内部布置与转向驱动轮组", 7.4),
    ("h2", "1.2", "转向驱动轮组与选型"),
    ("p", "轮组（图{sw_views}c）由8 in实心轮胎、轮毂伺服电机、U形叉架和过轮心的竖直主销组成，"
          "主销偏距为零，转向时只需克服轮胎接地面的扭转摩擦。数字舵机经1:2齿轮副驱动转向大齿轮，转向范围±100°。"
          "轮组经纵臂安装板与减振器独立悬挂，保证不平路面上四轮同时着地。"
          "驱动电机按平地加速和满坡起步两种工况选型，单轮需求转矩按式(motor)计算："),
    ("eq", r"T_{\mathrm{req}}=\frac{n_{\mathrm{s}}r}{4}\left(mg\sin\alpha+fmg\cos\alpha+m\dot{v}\right)", "motor"),
    ("p", "式中，$n_{\\r{s}}$=1.25为安全系数，$r$为车轮半径，$m$为整机质量，$f$=%.2f为滚动阻力系数，"
          "α为坡度角，$\\d{v}$为车体加速度。"
          "平地以1.0 m/s$^{2}$加速时单轮转矩为%.2f N·m，15°坡以0.3 m/s$^{2}$起步时为%.2f N·m，计入安全系数后为%.2f N·m，"
          "故选用额定转矩%.1f N·m、峰值%.0f N·m的轮毂伺服电机，最高车速对应轮速%.1f r/min，低于额定转速%d r/min。"
          "原地转向时接地面扭转阻力矩为%.2f N·m，按1.5倍裕量需%.2f N·m，舵机经齿轮副输出%.1f N·m，满足要求。"
          "整机平均功耗约%d W，1 024 W·h电池按80%%放电深度可续航%.1f h。"
          % (DP["f_roll"], C["T_A"], C["T_B"], C["T_req"], MO["T_rated"], MO["T_peak"], C["n_max"], MO["n_rated"],
             C["M_scrub"], C["M_req"], C["M_avail"], C["P_avg"], C["t_run"])),

    ("h1", "2", "控制系统架构与下位机硬件"),
    ("p", "控制系统分为上下两层（图{arch}）。上层工控机以20 Hz运行激光雷达/IMU定位融合、ESO和轨迹跟踪控制器，"
          "输出车体速度指令$\\b{v}_{\\r{c}}$=($v_x$, $v_y$, ω)$^{\\r{T}}$。"
          "下层运动控制器以100 Hz完成逆运动学、等比例限幅、4路轮速PI和4路舵机位置控制，并计算里程计速度$\\b{v}_{\\r{m}}$回传上层。"
          "下位机电路在Velxio平台上搭建（图{circuit}），主控板采用Arduino Mega 2560，经2块TB6612FNG驱动4台带霍尔编码器的电机，"
          "编码器A、B相均接入中断实现4倍频计数，4路舵机控制转向，HC-SR04超声波模块用于近距避障，共62根连线。"
          "仿真中以小功率减速电机代替轮毂电机，实车功率级由轮毂电机驱动器承担。"),
    ("fig", "fig_arch.png", "控制系统分层架构", 7.8),
    ("fig", "fig_circuit.png", "Velxio平台中的下位机仿真电路", 6.8),

    ("h1", "3", "运动学与动力学建模"),
    ("h2", "3.1", "正逆运动学"),
    ("p", "如图{kin}a所示，车体坐标系原点位于几何中心，第$i$个轮组主销位于($x_i$, $y_i$)=(±$a$, ±$b$)。"
          "由刚体速度关系，给定车体速度时各轮心速度、转角与轮速如式(ik)所示。"),
    ("eq", r'\begin{array}{l}\boldsymbol{v}_i=\begin{pmatrix}v_x-\omega y_i\\v_y+\omega x_i\end{pmatrix}\\\delta_i=\arctan\frac{v_y+\omega x_i}{v_x-\omega y_i},\ \omega_i=\frac{\left|\boldsymbol{v}_i\right|}{r}\end{array}', "ik"),
    ("p", "当|$δ_i$|超过100°时将转角翻转180°并令轮速反号，使舵机始终就近转动。"
          "由4个轮组的转角与轮速反求车体速度是超定问题，按式(fk)取最小二乘解。"),
    ("eq", r'\begin{array}{l}\boldsymbol{v}=\left(\boldsymbol{J}^{\mathrm{T}}\boldsymbol{J}\right)^{-1}\boldsymbol{J}^{\mathrm{T}}\boldsymbol{w}\\\boldsymbol{J}_i=\begin{pmatrix}1&0&-y_i\\0&1&x_i\end{pmatrix},\ \boldsymbol{w}_i=r\omega_i\begin{pmatrix}\cos\delta_i\\\sin\delta_i\end{pmatrix}\end{array}', "fk"),
    ("p", "式中，$\\b{J}$与$\\b{w}$分别由$\\b{J}_{i}$、$\\b{w}_{i}$按行堆叠，该解也是轮式里程计速度$\\b{v}_{\\r{m}}$。"
          "世界坐标系下位姿$\\b{q}$=($X$, $Y$, θ)$^{\\r{T}}$满足式(world)。"),
    ("eq", r"\dot{\boldsymbol{q}}=\boldsymbol{R}(\theta)\boldsymbol{v},\quad "
           r"\boldsymbol{R}(\theta)=\begin{pmatrix}\cos\theta&-\sin\theta&0\\\sin\theta&\cos\theta&0\\0&0&1\end{pmatrix}", "world"),
    ("h2", "3.2", "四种运动模式"),
    ("p", "当ω≠0时各轮法线交于瞬心$\\b{p}$=(−$v_y$/ω, $v_x$/ω)，按瞬心位置可得图{kin}b～e四种模式。"
          "阿克曼转向时$v_y$=$a$ω，瞬心位于后轴延长线上，后轮转角为零。"
          "反相转向时$v_y$=0，前后轮转角反号，转弯半径约为阿克曼转向的一半。"
          "蟹行时ω=0，瞬心在无穷远处，四轮同向。原地自旋时$v_x$=$v_y$=0，转角为±arctan($a$/$b$)=±%.1f°。"
          "巡检中直道采用阿克曼转向或蟹行换道，狭窄通道掉头采用反相转向，设备前采用原地自旋调整拍摄角度。" % C["delta_spin"]),
    ("fig", "fig_kin.png", "4WS运动学定义与四种运动模式", 7.4),
    ("h2", "3.3", "平面动力学"),
    ("p", "仿真对象采用18状态平面动力学模型，状态包括位姿、车体速度、4个转向角、4个轮速和4个轮转角，"
          "车体平动与横摆方程如式(dyn)所示。"),
    ("eq", r'\begin{array}{l}m(\dot{v}_x-\omega v_y)=\sum_i F_{x,i}+F_{\mathrm{e}x}\\m(\dot{v}_y+\omega v_x)=\sum_i F_{y,i}+F_{\mathrm{e}y}\\I_z\dot{\omega}=\sum_i\left(x_iF_{y,i}-y_iF_{x,i}\right)+M_{\mathrm{e}}\end{array}', "dyn"),
    ("p", "式中，$F_{x,i}$、$F_{y,i}$为第$i$个轮胎力在车体系下的分量，$F_{\\r{e}x}$、$F_{\\r{e}y}$与$M_{\\r{e}}$为侧坡分力等外部扰动。"
          "轮胎力采用以滑移速度表示、经tanh函数光滑的库仑摩擦模型，车轮转动方程见式(tire)。"),
    ("eq", r'\begin{array}{l}\boldsymbol{F}_i=\mu F_{z,i}\tanh\left(\frac{\left|\boldsymbol{s}_i\right|}{v_{\mathrm{s}}}\right)\frac{\boldsymbol{s}_i}{\left|\boldsymbol{s}_i\right|}\\J_{\mathrm{w}}\dot{\omega}_i=T_i-rF_{\mathrm{l},i}-T_{\mathrm{f},i}\end{array}', "tire"),
    ("p", "式中，$\\b{s}_{i}$为接地点相对路面的滑移速度，$v_{\\r{s}}$=0.08 m/s为饱和滑移速度，μ为附着系数，"
          "$J_{\\r{w}}$为车轮转动惯量，$T_i$为驱动转矩，$F_{\\r{l},i}$为轮胎纵向力，$T_{\\r{f},i}$为滚动阻力矩。"
          "法向力$F_{z,i}$计入纵向与横向载荷转移@[14]，转向角按时间常数0.04 s、角速度上限200°/s跟随指令。"),

    ("h1", "4", "分层控制算法"),
    ("h2", "4.1", "ESO补偿的LTV-MPC"),
    ("p", "以参考位姿$\\b{q}_{\\r{d}}$为原点定义参考系误差$\\b{e}$=$\\b{R}$$^{\\r{T}}$($θ_{\\r{d}}$)($\\b{q}$−$\\b{q}_{\\r{d}}$)，"
          "下层速度闭环用一阶惯性等效（时间常数$τ_{\\r{v}}$由阶跃响应辨识），"
          "在参考速度$\\b{v}_{\\r{d}}$处线性化得到式(err)和式(lag)所示的时变预测模型。"),
    ("eq", r'\begin{array}{l}\boldsymbol{e}_{k+1}=\left(\boldsymbol{I}+T_{\mathrm{s}}\boldsymbol{A}_k\right)\boldsymbol{e}_k+T_{\mathrm{s}}\left(\boldsymbol{v}_k-\boldsymbol{v}_{\mathrm{d},k}\right)\\\quad\quad+T_{\mathrm{s}}\boldsymbol{R}^{\mathrm{T}}(\theta_{\mathrm{d},k})\hat{\boldsymbol{d}}\\\boldsymbol{A}_k=\begin{pmatrix}0&\omega_{\mathrm{d},k}&-v_{y\mathrm{d},k}\\-\omega_{\mathrm{d},k}&0&v_{x\mathrm{d},k}\\0&0&0\end{pmatrix}\end{array}', "err"),
    ("eq", r"\boldsymbol{v}_{k+1}=\left(1-\frac{T_{\mathrm{s}}}{\tau_{\mathrm{v}}}\right)\boldsymbol{v}_k+\frac{T_{\mathrm{s}}}{\tau_{\mathrm{v}}}\boldsymbol{u}_k", "lag"),
    ("p", "式中，$\\b{u}$为速度指令，$\\h{\\b{d}}$为ESO给出的世界系集总扰动，$T_{\\r{s}}$为上层周期，下标$k$为预测步。"
          "每个控制周期求解式(cost)所示的二次规划。"),
    ("eq", r'\begin{array}{l}\mathrm{min}_{\boldsymbol{U}}\ J=\sum_{k=1}^{N}\boldsymbol{e}_k^{\mathrm{T}}\boldsymbol{Q}\boldsymbol{e}_k\\\quad+\sum_{k=0}^{N-1}\left(\tilde{\boldsymbol{u}}_k^{\mathrm{T}}\boldsymbol{W}\tilde{\boldsymbol{u}}_k+\Delta\boldsymbol{u}_k^{\mathrm{T}}\boldsymbol{S}\Delta\boldsymbol{u}_k\right)\end{array}', "cost"),
    ("p", "式中，$\\t{\\b{u}}_{k}$=$\\b{u}_{k}$−$\\b{v}_{\\r{d},k}$，$\\b{Q}$、$\\b{W}$、$\\b{S}$为权重矩阵，$N$为预测时域。"
          "约束为速度上限|$\\b{u}_{k}$|≤$\\b{u}_{\\r{max}}$与增量上限|$Δ\\b{u}_{k}$|≤$Δ\\b{u}_{\\r{max}}$，"
          "终端权重取3$\\b{Q}$，采用有效集法并以上一时刻解平移作热启动，只执行第1步指令。"
          "ESO以定位测量$\\b{y}$为输入、以里程计速度$\\b{v}_{\\r{m}}$为已知输入，按校正—预测形式离散实现，"
          "见式(eso)，观测器增益按式(gain)选取。"),
    ("eq", r'\begin{array}{l}\boldsymbol{\varepsilon}=\boldsymbol{y}-\hat{\boldsymbol{q}},\ \hat{\boldsymbol{q}}\leftarrow\hat{\boldsymbol{q}}+l_1\boldsymbol{\varepsilon},\ \hat{\boldsymbol{d}}\leftarrow\hat{\boldsymbol{d}}+l_2\boldsymbol{\varepsilon}\\\hat{\boldsymbol{q}}\leftarrow\hat{\boldsymbol{q}}+T_{\mathrm{s}}\left(\boldsymbol{R}(\hat{\theta})\boldsymbol{v}_{\mathrm{m}}+\hat{\boldsymbol{d}}\right)\end{array}', "eso"),
    ("eq", r"l_1=1-\lambda^2,\quad l_2=\frac{(1-\lambda)^2}{T_{\mathrm{s}}},\quad \lambda=\mathrm{e}^{-\omega_{\mathrm{o}}T_{\mathrm{s}}}", "gain"),
    ("p", "式中，$l_1$、$l_2$为观测器增益，$ω_{\\r{o}}$为观测器带宽。式(gain)使观测误差的两个闭环极点均位于λ，"
          "整定只需带宽$ω_{\\r{o}}$一个参数@[12]。"
          "$\\h{\\b{d}}$包含侧坡分力、轮胎半径偏差、附着变化引起的滑移等所有使实际位姿偏离里程计积分的因素，"
          "将其写入预测模型后MPC能提前补偿。校正后的估计$\\h{\\b{q}}$同时作为位姿反馈，抑制定位噪声。控制器参数见表{ctl}。"),
    ("tab",) + t2 + ("ctl",),
    ("h2", "4.2", "下层转向-驱动协调与等比例限幅"),
    ("p", "转向电机响应慢于驱动电机，若直接按式(ik)驱动，转角尚未到位的车轮会产生侧滑。"
          "下层把期望轮心速度投影到实测车轮方向作为轮速指令，并在任一轮超限时4轮同比缩小，见式(ratio)。"),
    ("eq", r'\begin{array}{l}\omega_i^{*}=\frac{\boldsymbol{v}_i^{\mathrm{T}}\boldsymbol{n}(\delta_{\mathrm{m},i})}{rk_{\mathrm{s}}}\\k_{\mathrm{s}}=\mathrm{max}\left(1,\ \frac{\mathrm{max}_i\left|\boldsymbol{v}_i^{\mathrm{T}}\boldsymbol{n}(\delta_{\mathrm{m},i})\right|}{r\omega_{\mathrm{max}}}\right)\end{array}', "ratio"),
    ("p", "式中，$\\b{n}$(δ)=(cosδ, sinδ)$^{\\r{T}}$为车轮方向单位向量，$δ_{\\r{m},i}$为实测转角，$k_{\\r{s}}$为限幅系数，"
          "$ω_{\\r{max}}$为轮速上限。投影使轮速随转角误差按余弦衰减，误差超过90°时停驶待转。"
          "同比缩小保持4轮速度比例，即保持瞬心位置不变，而各轮独立削顶会改变转弯半径。"
          "轮速环采用式(pi)所示的条件积分抗饱和PI控制。"),
    ("eq", r'T_i=\mathrm{sat}\left(K_{\mathrm{p}}e_i+I_i\right),\quad I_i\leftarrow I_i+K_{\mathrm{i}}T_{\mathrm{l}}e_i', "pi"),
    ("p", "式中，$e_i$为轮速误差，$I_i$为积分项，$T_{\\r{l}}$=0.01 s为下层周期。"
          "仅当|$K_{\\r{p}}e_i$+$I_i$|≤$T_{\\r{pk}}$或$e_i$与输出异号时才累加积分，$T_{\\r{pk}}$为电机峰值转矩，以此避免积分饱和。"),
    ("h2", "4.3", "对比方法"),
    ("p", "基线采用Kanayama系反步法@[6]，第1步以运动学误差$\\t{\\b{q}}$=$\\b{q}$−$\\b{q}_{\\r{d}}$设计虚拟速度，"
          "第2步计入下层一阶惯性，控制律如式(bs)所示。"),
    ("eq", r'\begin{array}{l}\boldsymbol{\alpha}=\boldsymbol{R}^{\mathrm{T}}(\theta)\left(\dot{\boldsymbol{q}}_{\mathrm{d}}-\boldsymbol{K}_1\tilde{\boldsymbol{q}}\right)\\\boldsymbol{u}=\boldsymbol{v}+\tau_{\mathrm{v}}\left(\dot{\boldsymbol{\alpha}}-\boldsymbol{R}^{\mathrm{T}}\tilde{\boldsymbol{q}}-\boldsymbol{K}_2\boldsymbol{z}\right)\end{array}', "bs"),
    ("p", "式中，$\\b{z}$=$\\b{v}$−$\\b{α}$，$\\b{K}_{1}$、$\\b{K}_{2}$为对角增益矩阵。取$V$=($\\t{\\b{q}}$$^{\\r{T}}$$\\t{\\b{q}}$+$\\b{z}$$^{\\r{T}}$$\\b{z}$)/2可得"
          "$\\d{V}$=−$\\t{\\b{q}}$$^{\\r{T}}$$\\b{K}_{1}$$\\t{\\b{q}}$−$\\b{z}$$^{\\r{T}}$$\\b{K}_{2}$$\\b{z}$≤0。"
          "增益按与MPC-ESO相同的指令增量均方根整定，并与MPC-ESO共用ESO位姿估计和相同的速度、增量限幅。"
          "增大到$\\b{K}_{1}$=10$\\b{I}$、$\\b{K}_{2}$=20$\\b{I}$时标称误差减小，但在随机工况下最大误差达%.0f mm，故不采用。"
          "此外以去掉ESO前馈的MPC作为消融对照。" % NO["BS_K10_20"]["rand3_max"]),

    ("h1", "5", "仿真结果与分析"),
    ("h2", "5.1", "仿真模型与仿真条件"),
    ("p", "闭环仿真模型有两种实现，二者结构与参数相同。一种是MATLAB脚本模型，参考轨迹、定位测量、ESO、控制器、下位机与传感器按各自采样周期离散执行，"
          "被控对象以4阶龙格-库塔法定步长1 ms积分，单次运行快，用于标称工况、蒙特卡洛和轮速饱和仿真。"
          "另一种是按图{arch}结构在Simulink中搭建的模型（图{simulink}），被控对象以ode4定步长1 ms积分，只用于标称工况。参考轨迹总长43 s，依次为加速、阿克曼S弯、直行、蟹行换道、减速停车、原地自旋±90°、"
          "反相转向掉头和停车，巡航速度0.8 m/s。4～9 s施加40 N侧向力模拟侧坡，30.5～35.5 s附着系数由0.7降至0.2模拟湿滑路面，"
          "车轮实际半径比标称值小1.0%%～1.5%%，初始位姿偏差为(100 mm, −80 mm, 0.1 rad)，定位噪声标准差为5 mm和0.005 rad，转角反馈噪声为0.2°。"
          "无噪声时两种实现的轨迹最大差为%.2f mm，航向最大差为%.2f°，只能说明两种实现之间没有明显的建模错误，不能代替实物试验。"
          % (nf["max_traj_diff_mm"], nf["max_heading_diff_deg"])),
    ("fig", "fig_simulink.png", "Simulink闭环仿真模型", 8.0),
    ("h2", "5.2", "标称工况"),
    ("p", "标称工况结果见图{track}和表{nom}，其中图{track}和表{nom}前3行由脚本模型得到，表{nom}第4行为Simulink模型中MPC-ESO的结果。3种控制器都在%s s内把初始偏差收敛到20 mm以内，此后位置误差保持在毫米级，"
          "MPC-ESO的均方根误差%s mm、最大误差%s mm均为最小，Simulink模型的均方根误差为%s mm。"
          "3种控制器航向误差均方根均不超过%s°，峰值出现在原地自旋与反相掉头的转角大幅变化段。"
          "Simulink与脚本仿真的噪声序列不同，二者之差在定位噪声引起的波动范围内。单次标称仿真中定位噪声的影响与扰动相当，"
          "侧坡与湿滑段的峰值差异不足以区分各方法，需要用蒙特卡洛统计比较。"
          % (f2(max(NO[k]["t_conv"] for k in ("MPC_ESO", "MPC", "BS"))), f2(NO["MPC_ESO"]["rms_p"]), f2(NO["MPC_ESO"]["max_p"]),
             f2(nme["simulink_rms"]), f2(max(NO[k]["rms_th"] for k in ("MPC_ESO", "MPC", "BS"))))),
    ("tab",) + t3 + ("nom",),
    ("fig", "fig_track.png", "标称工况多模式轨迹跟踪结果", 7.8,
     "(a) 参考与实际轨迹  (b) 位置误差（0.5 s滑动均方根）  (c) 航向误差，阴影为扰动区间"),
    ("h2", "5.3", "蒙特卡洛仿真"),
    ("p", "对质量（−15%%～+20%%）、转动惯量（±20%%）、饱和滑移速度（±30%%）、电机转矩系数（±15%%）、舵机时间常数（±30%%）、"
          "各轮半径（−3%%～0）、附着系数（0.5～0.9，湿滑段0.10～0.35）、侧向力（20～60 N，方向随机）、横摆扰动力矩（±6 N·m）"
          "和初始偏差（±0.15 m和±0.15 rad）随机抽样100组，在脚本模型中运行，3种控制器使用相同的随机工况。"
          "结果见图{mc}和表{mcs}，MPC-ESO的位置均方根误差均值较反步法和MPC均降低约%s，标准差不足后两者的40%%，"
          "95%%分位值由%s mm降至%s mm。逐组比较，MPC-ESO在%s的工况中优于反步法，在%s的工况中优于MPC，3种方法均无发散。"
          "分段看，ESO在侧坡段将最大误差均值降低约10%%，但在原地自旋与湿滑段最大误差反而增大，"
          "原因是这两段车轮滑移明显，里程计速度$\\b{v}_{\\r{m}}$本身有偏差，ESO把滑移造成的速度误差当作扰动估计，带宽不足时补偿滞后。"
          % (pct(red_bs), f2(mb["rms_p"]["p95"]), f2(me["rms_p"]["p95"]),
             pct(MC["ratio_rms_MPCESO_BS"]["frac_better"]), pct(MC["ratio_rms_MPCESO_MPC"]["frac_better"]))),
    ("fig", "fig_mc.png", "100组蒙特卡洛仿真结果", 7.8,
     "(a) 位置误差均方根  (b) 最大位置误差（三角为均值）  (c) 逐组对比，对角线下方表示MPC-ESO优于反步法"),
    ("tab",) + t4 + ("mcs",),
    ("h2", "5.4", "轮速饱和处理"),
    ("p", "为检验式(ratio)，在脚本模型的下位机与被控对象上开环施加车体速度指令$v_x$=1.1 m/s、ω=1.2 rad/s（指令转弯半径%.3f m），外侧轮速超出上限%.0f%%。"
          "如图{sat}所示，等比例限幅下实际转弯半径为%.3f m，与指令一致，车速按同一比例降为%.0f%%。"
          "各轮独立削顶时内侧轮未缩小，4轮速度比例被破坏，转弯半径增大到%.3f m（+%.1f%%），"
          "稳态接地点滑移速度均方根由%.1f mm/s增至%.1f mm/s。等比例限幅以牺牲速度为代价保持路径几何，"
          "适合巡检中路径精度优先的场合。闭环中若参考速度长期超限，沿轨迹方向会出现速度滞后，可在MPC中加入轮速约束解决。"
          % (sr["R_cmd"], 100 * (sr["ks"] - 1), sr["R_real"], 100 * sr["speed_scale"], sc["R_real"], sc["R_err_pct"],
             1000 * sr["slip_rms"], 1000 * sc["slip_rms"])),
    ("fig", "fig_sat.png", "轮速饱和时两种限幅方式对比", 7.8),
    ("h2", "5.5", "三维回放与Simscape逆动力学"),
    ("p", "将SolidWorks模型按零件组导出STL，在MATLAB中按脚本模型标称工况（MPC-ESO）得到的位姿、各轮转角和轮转角驱动，生成25 帧/s的三维回放视频，"
          "关键帧见图{replay}。"
          "在Simscape Multibody中建立车架、4个转向叉和4个车轮的多体模型，巡检轨迹工况的各关节施加上述脚本模型标称工况的运动，满载校核工况施加给定的加速度曲线，"
          "由逆动力学求出地面对整车的合力需求，再按最小范数分配到各轮并换算为电机转矩（图{invdyn}，表{mot}）。"
          "逆动力学合力与$m\\b{a}$的最大相对误差为10$^{-15}$量级，满载工况的解析计算值与Simscape结果相同，二者采用同一运动输入，只说明多体模型的质量与几何参数设置没有明显错误。"
          "巡检轨迹中单轮峰值转矩为%.2f N·m，平均驱动功率为%.1f W。满载15°坡起步时单轮峰值转矩为%.2f N·m，达额定值的%s，"
          "说明按坡道工况选型是必要的，且仍有%s的峰值转矩裕量用于越障。"
          % (tr["T_max"], tr["P_tot_mean"], sl["T_max"], pct(sl["T_max_ratio_rated"]), pct(1 - sl["T_max_ratio_peak"]))),
    ("fig", "fig_replay.png", "三维回放关键帧", 7.0),
    ("fig", "fig_invdyn.png", "Simscape Multibody逆动力学结果", 7.8,
     "(a) 巡检轨迹各轮电机转矩  (b) 驱动总功率  (c)(d) 满载校核工况单轮转矩"),
    ("tab",) + t5 + ("mot",),
    ("h2", "5.6", "Velxio下位机仿真"),
    ("p", "在Velxio中运行图{circuit}电路的下位机固件（图{velxio_track}）。上电后先开环测得各轮静态增益$K$=%.3f rad·s$^{-1}$/PWM，"
          "再做带滞环的继电反馈试验，得到临界周期%s s、临界增益%s，拟合一阶加纯滞后模型（τ=%s s，$L$=%s s）后按SIMC规则@[15]"
          "整定PI参数$K_{\\r{c}}$=%s、$T_{\\r{i}}$=%s s。随后依次执行直行、蟹行、阿克曼、反相、自旋和高速反相转弯，"
          "各模式稳态轮速跟踪相对误差均方根为%.1f%%～%.1f%%，自旋时四轮转角为±%.1f°，与式(ik)一致。"
          "高速反相转弯时等比例限幅系数为%.3f。避障段障碍距离降至%.1f cm时开始减速、%.1f cm时停车，最小距离为%.1f cm。"
          % (idn[0]["K"], rng("Tu", "%.2f"), rng("Ku", "%.0f"), rng("tau", "%.2f"), rng("L", "%.3f"), rng("Kc", "%.1f"),
             rng("Ti", "%.2f"), 100 * min(rel), 100 * max(rel), C["delta_spin"], VX["saturation"]["k_sat_min"],
             ob["d_first_slow"], ob["d_stop"], ob["d_min"])),
    ("fig", "fig_velxio_track.png", "Velxio下位机仿真结果", 7.8,
     "(a) 继电反馈试验  (b) 四轮转向角  (c) 轮速指令与实测  (d) 避障距离、减速增益与归一化轮速"),

    ("h1", "6", "结论"),
    ("p", "(1) 设计了采用转向-驱动一体轮组、纵臂独立悬挂和±100°转向范围的4WS户外巡检机器人，"
          "完成了参数化三维建模与电机、舵机、电池选型，Simscape逆动力学表明满载15°坡起步单轮峰值转矩为额定值的%s；"
          % pct(sl["T_max_ratio_rated"])),
    ("p", "(2) 建立了4WS正逆运动学、以瞬心统一描述的四种运动模式和含轮胎滑移的18状态动力学模型，在此基础上提出ESO补偿的LTV-MPC，"
          "脚本模型的100组蒙特卡洛仿真中位置均方根误差为(%s±%s) mm，较反步法和无ESO的MPC均降低约%s，%s的工况优于反步法；"
          % (f2(me["rms_p"]["mean"]), f2(me["rms_p"]["std"]), pct(red_bs), pct(MC["ratio_rms_MPCESO_BS"]["frac_better"]))),
    ("p", "(3) 轮速饱和时等比例限幅使转弯半径误差由%s%%降至%s%%，接地点滑移速度降低%s；"
          % (f1(sc["R_err_pct"]), f1(abs(sr["R_err_pct"])), pct(slip_red))),
    ("p", "(4) ESO在原地自旋与湿滑等强滑移段的补偿效果有限，且本文结果均来自仿真，轮胎-路面参数为假设的典型值。"),
]

REFS = [
    ("蔡自兴，谢斌. 机器人学[M]. 4版. 北京：清华大学出版社，2022.",
     "CAI Zixing，XIE Bin. Robotics[M]. 4th ed. Beijing：Tsinghua University Press，2022."),
    ("CAMPION G，BASTIN G，D'ANDRÉA-NOVEL B. Structural properties and classification of kinematic and dynamic "
     "models of wheeled mobile robots[J]. IEEE Transactions on Robotics and Automation，1996，12(1)：47-62.", None),
    ("SIEGWART R，NOURBAKHSH I R，SCARAMUZZA D. Introduction to autonomous mobile robots[M]. 2nd ed. "
     "Cambridge：MIT Press，2011.", None),
    ("CONNETTE C P，POTT A，HÄGELE M，et al. Control of an pseudo-omnidirectional，non-holonomic，mobile robot based "
     "on an ICM representation in spherical coordinates[C]//Proceedings of the 47th IEEE Conference on Decision and "
     "Control. Cancún：IEEE，2008：4976-4983.", None),
    ("FNADI M，PLUMET F，BENAMAR F. Model predictive control based dynamic path tracking of a four-wheel steering "
     "mobile robot[C]//Proceedings of 2019 IEEE/RSJ International Conference on Intelligent Robots and Systems. "
     "Macau：IEEE，2019：4518-4523.", None),
    ("KANAYAMA Y，KIMURA Y，MIYAZAKI F，et al. A stable tracking control method for an autonomous mobile robot[C]//"
     "Proceedings of 1990 IEEE International Conference on Robotics and Automation. Cincinnati：IEEE，1990：384-389.", None),
    ("FALCONE P，BORRELLI F，ASGARI J，et al. Predictive active steering control for autonomous vehicle systems[J]. "
     "IEEE Transactions on Control Systems Technology，2007，15(3)：566-580.", None),
    ("RAWLINGS J B，MAYNE D Q，DIEHL M M. Model predictive control：theory，computation，and design[M]. 2nd ed. "
     "Madison：Nob Hill Publishing，2017.", None),
    ("QIAO Yiran，CHEN Xinbo，YIN Dongxiao. Coordinated control for the trajectory tracking of four-wheel independent "
     "drive-four-wheel independent steering electric vehicles based on the extension dynamic stability domain[J]. "
     "Actuators，2024，13(2)：77.", None),
    ("HAN Jingqing. From PID to active disturbance rejection control[J]. IEEE Transactions on Industrial Electronics，"
     "2009，56(3)：900-906.", None),
    ("韩京清. 自抗扰控制技术——估计补偿不确定因素的控制技术[M]. 北京：国防工业出版社，2008.",
     "HAN Jingqing. Active disturbance rejection control technique：the technique for estimating and compensating "
     "the uncertainties[M]. Beijing：National Defense Industry Press，2008."),
    ("GAO Zhiqiang. Scaling and bandwidth-parameterization based controller tuning[C]//Proceedings of the 2003 American "
     "Control Conference. Denver：IEEE，2003：4989-4996.", None),
    ("ZHU Changfu，LI Baoquan，ZHAO Chenyang，et al. Trajectory tracking control of car-like mobile robots based on "
     "extended state observer and backstepping control[J]. Electronics，2024，13(8)：1563.", None),
    ("RAJAMANI R. Vehicle dynamics and control[M]. 2nd ed. New York：Springer，2012.", None),
    ("SKOGESTAD S. Simple analytic rules for model reduction and PID controller tuning[J]. Journal of Process "
     "Control，2003，13(4)：291-309.", None),
]
BIO = ("【姓名】，【性别】，【出生年】年出生，无锡太湖学院【学院】【专业】专业学生。主要研究方向为移动机器人设计与控制。",
       "E-mail：【邮箱】")

# ---------------------------------------------------------------- 编号解析：式(标签)、表{标签}
EQNUM, TABNUM = {}, {}
_body = []
for blk in BODY:
    if blk[0] == "eq":
        EQNUM[blk[2]] = len(EQNUM) + 1
        _body.append(("eq", blk[1], blk[2]))
    elif blk[0] == "tab":
        TABNUM[blk[5]] = len(TABNUM) + 1
        _body.append(blk[:5] + (blk[5],))
    else:
        _body.append(blk)


def _res(t):
    t = re.sub(r"式\((\w+)\)", lambda m: "式(%d)" % EQNUM[m.group(1)] if m.group(1) in EQNUM else m.group(0), t)
    return re.sub(r"表\{(\w+)\}", lambda m: "表%d" % TABNUM[m.group(1)], t)


# 每个公式、表格必须先在正文中被引用（式(n) / 表n 出现在该公式/表格之前）
_seen_eq, _seen_tab = set(), set()
for b in _body:
    if b[0] == "p":
        _seen_eq |= set(re.findall(r"式\((\w+)\)", b[1]))
        _seen_tab |= set(re.findall(r"表\{(\w+)\}", b[1]))
    elif b[0] == "eq":
        assert b[2] in _seen_eq, "公式 %s 未在其前被引用" % b[2]
    elif b[0] == "tab":
        assert b[5] in _seen_tab, "表 %s 未在其前被引用" % b[5]

BODY = [(b[0], _res(b[1])) + tuple(b[2:]) if b[0] == "p" else b for b in _body]
BODY = [b[:2] if b[0] == "eq" else (b[:5] if b[0] == "tab" else b) for b in BODY]
# 表内单元格中的图引用在引擎外处理
_FIGS = [b[1][4:-4] for b in BODY if b[0] == "fig"]
BODY = [("tab", b[1], b[2], [[re.sub(r"图\{(\w+)\}", lambda m: "图%d" % (_FIGS.index(m.group(1)) + 1), c) for c in r]
                             for r in b[3]], b[4]) if b[0] == "tab" else b for b in BODY]
# 每个图必须先在正文中被引用
_seen_fig = set()
for b in BODY:
    if b[0] == "p":
        _seen_fig |= set(re.findall(r"图\{(\w+)\}", b[1]))
    elif b[0] == "fig":
        assert b[1][4:-4] in _seen_fig, "图 %s 未在其前被引用" % b[1]


# 引文检查：正文按首次出现顺序引用全部文献
def cite_nums(g):
    out = []
    for part in g.split(","):
        lo, _, hi = part.partition("-")
        out += list(range(int(lo), int(hi or lo) + 1))
    return out


_cites = []
for b in BODY:
    if b[0] == "p":
        for g in re.findall(r"@\[([\d,\-]+)\]", b[1]):
            for k in cite_nums(g):
                if k not in _cites:
                    _cites.append(k)
assert _cites == list(range(1, len(REFS) + 1)), _cites


# ---------------------------------------------------------------- 正文中裸露的希腊字母按数学斜体排
def _greek(t):
    parts = re.split(r"(\$[^$]+\$)", t)
    return "".join(x if x.startswith("$") else re.sub(r"([αβγδεηθλμνξπρστφψωΔΩ])", r"$\1$", x) for x in parts)


def _g(b):
    if b[0] == "p":
        return ("p", _greek(b[1])) + tuple(b[2:])
    if b[0] == "fig":
        return b[:2] + (_greek(b[2]),) + b[3:4] + tuple(_greek(x) for x in b[4:])
    if b[0] == "tab":
        return ("tab", _greek(b[1]), [_greek(h) for h in b[2]], [[_greek(c) for c in r] for r in b[3]], b[4])
    return b


BODY = [_g(b) for b in BODY]
