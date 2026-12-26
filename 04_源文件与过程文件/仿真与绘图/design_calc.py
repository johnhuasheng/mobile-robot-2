# -*- coding: utf-8 -*-
"""4WS 巡检机器人总体参数与设计计算（全项目唯一参数源）
输出 design_params.json（SolidWorks 建模、MATLAB 仿真、论文参数表共用）与 design_calc.log
运行：python design_calc.py
"""
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
g = 9.81

P = dict(
    # ---------- 几何（mm） ----------
    L_body=820.0, W_body=600.0,          # 车身外廓 长×宽
    a=290.0, b=225.0,                    # 轮心到中心的纵/横向距离 → 轴距 2a、轮距 2b
    r=100.0, w_tire=60.0,                # 车轮半径、轮宽（8 in 轮毂电机 + 实心胎）
    clearance=95.0,                      # 最小离地间隙（底板下表面）
    y_shell=335.0, y_top=525.0,          # 上壳体下沿/顶面高度
    L_total=886.0, W_total=604.0,        # 整机外廓（含防撞条、轮组），由 STL 包围盒实测
    H_total=1012.0,                      # 含云台遮阳罩总高（STL 包围盒实测）
    steer_range=100.0,                   # 转向角范围 ±(°)
    # ---------- 质量 ----------
    m=60.0,                              # 设计计算质量（整机 ≈55 kg，留余量）
    h_cg=0.30,                           # 质心高度 /m
    # ---------- 指标 ----------
    v_max=1.2, a_max=1.0,                # m/s, m/s^2
    slope=15.0, a_slope=0.3,             # 爬坡角(°)及坡上起步加速度
    step=40.0,                           # 越障高度 /mm
    # ---------- 环境 ----------
    f_roll=0.03,                         # 实心胎滚动阻力系数（水泥/沥青路面）
    mu_peak=0.7,                         # 干燥路面附着系数
    mu_scrub=0.8,                        # 原地转向接地面滑动摩擦系数
    k_dyn=1.2,                           # 轮荷动载/不均匀系数
    patch_l=60.0, patch_w=60.0,          # 接地印迹长×宽 /mm
    SF_drive=1.25, SF_steer=1.5,         # 安全系数
    # ---------- 选型结果（按下方计算确定） ----------
    motor=dict(name="24 V 8 in 轮毂伺服电机", P_rated=150, T_rated=6.5, T_peak=18.0, n_rated=220,
               encoder=1024, cpr=4096),
    servo=dict(name="24 V 数字舵机", T_rated=3.5, T_stall=6.0, speed_60deg=0.15, gear=2.0),
    battery=dict(name="LiFePO4", V=25.6, Ah=40.0),
    P_elec=dict(drive=24.0, steer=8.0, ipc=25.0, lidar=12.0, ptz=20.0, comm=6.0, misc=10.0),
)

log = []


def out(s):
    print(s)
    log.append(s)


m, r = P["m"], P["r"] / 1000
# 1) 驱动转矩 —— 工况 A：平地最大加速度
FA = m * (P["a_max"] + P["f_roll"] * g)
TA = FA / 4 * r
# 工况 B：15° 坡道起步（加速度 a_slope）
al = math.radians(P["slope"])
FB = m * (g * math.sin(al) + P["f_roll"] * g * math.cos(al) + P["a_slope"])
TB = FB / 4 * r
T_req = max(TA, TB) * P["SF_drive"]
# 附着校核（坡道，后轴载荷转移后前轮法向力最小）
L2 = 2 * P["a"] / 1000
Nf = m * g * (math.cos(al) * 0.5 - math.sin(al) * P["h_cg"] / L2 - P["a_slope"] / g * P["h_cg"] / L2) / 2
Fx_need = FB / 4
# 车轮转速与功率
n_max = 60 * P["v_max"] / (2 * math.pi * r)
P_slope = FB / 4 * 0.8                       # 坡道 0.8 m/s
P_cruise = m * g * P["f_roll"] * P["v_max"] / 4
out("== 驱动电机 ==")
out("工况A 平地加速: F=%.1f N, 单轮 T=%.2f N·m" % (FA, TA))
out("工况B %.0f°坡起步: F=%.1f N, 单轮 T=%.2f N·m" % (P["slope"], FB, TB))
out("需求转矩(×%.2f) = %.2f N·m ; 选型额定 %.1f N·m, 峰值 %.1f N·m, 额定/需求=%.2f"
    % (P["SF_drive"], T_req, P["motor"]["T_rated"], P["motor"]["T_peak"], P["motor"]["T_rated"] / T_req))
out("坡道前轮最小法向力 %.1f N, 可用附着力 %.1f N ≥ 需求 %.1f N" % (Nf, P["mu_peak"] * Nf, Fx_need))
out("最高车速对应轮速 n=%.1f r/min (额定 %d r/min)" % (n_max, P["motor"]["n_rated"]))
out("单轮功率: 坡道 0.8 m/s %.1f W, 平地巡航 %.1f W" % (P_slope, P_cruise))
# 越障：台阶高 h 时车轮需要的驱动力系数（单轮爬台阶，忽略其余车轮推力）
h = P["step"] / 1000
phi = math.acos((r - h) / r)
k_step = math.tan(phi)
out("越障 %.0f mm: 接触角 %.1f°, 需 Fx/Fz = %.2f（由其余三轮推力协助）" % (P["step"], math.degrees(phi), k_step))

# 2) 转向阻力矩：均布压力圆形接地面的原地转向摩擦矩 M = 2/3 μ Fz Rc
Fz = m * g / 4 * P["k_dyn"]
Rc = math.sqrt(P["patch_l"] * P["patch_w"] / math.pi) / 1000
M_scrub = 2.0 / 3.0 * P["mu_scrub"] * Fz * Rc
M_req = M_scrub * P["SF_steer"]
sv = P["servo"]
M_avail = sv["T_rated"] * sv["gear"]
rate = math.radians(60) / sv["speed_60deg"] / sv["gear"]
out("== 转向舵机 ==")
out("单轮动载 Fz=%.1f N, 等效接地半径 Rc=%.1f mm, 原地转向阻力矩 %.2f N·m, 需求(×%.1f) %.2f N·m"
    % (Fz, Rc * 1000, M_scrub, P["SF_steer"], M_req))
out("舵机 %.1f N·m × 减速比 %.1f = %.1f N·m ; 主销最大转向角速度 %.2f rad/s (%.0f °/s)"
    % (sv["T_rated"], sv["gear"], M_avail, rate, math.degrees(rate)))

# 3) 续航
pe = P["P_elec"]
P_avg = sum(pe.values())
E = P["battery"]["V"] * P["battery"]["Ah"]
t_run = E * 0.8 / P_avg
out("== 能源 ==")
out("平均功耗 %.0f W, 电池 %.0f W·h, 80%%放电深度续航 %.1f h" % (P_avg, E, t_run))

# 4) 惯量（长方体近似）
Iz = m * ((P["L_body"] / 1000) ** 2 + (P["W_body"] / 1000) ** 2) / 12
out("横摆转动惯量 Iz≈%.2f kg·m²" % Iz)
# 自旋模式转向角
d_spin = math.degrees(math.atan2(P["a"], P["b"]))
out("原地自旋转向角 ±%.1f°" % d_spin)

P.update(calc=dict(T_A=TA, T_B=TB, T_req=T_req, F_B=FB, n_max=n_max, P_slope=P_slope, P_cruise=P_cruise,
                   Nf_min=Nf, M_scrub=M_scrub, M_req=M_req, M_avail=M_avail, steer_rate=rate,
                   P_avg=P_avg, E_bat=E, t_run=t_run, Iz=Iz, delta_spin=d_spin, k_step=k_step))
json.dump(P, open(os.path.join(HERE, "design_params.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(HERE, "design_calc.log"), "w", encoding="utf-8").write("\n".join(log) + "\n")
