function p = ws_params()
%WS_PARAMS  4WS 巡检机器人仿真标称参数（几何、质量来自 ../仿真与绘图/design_params.json）
%   车体系：x 前、y 左、z 上；轮号 1 左前 2 右前 3 左后 4 右后
here = fileparts(mfilename('fullpath'));
J = jsondecode(fileread(fullfile(here, '..', '仿真与绘图', 'design_params.json')));
p.a = J.a / 1000; p.b = J.b / 1000; p.r = J.r / 1000;
p.xy = [p.a, p.b; p.a, -p.b; -p.a, p.b; -p.a, -p.b];   % 轮心（主销）在车体系的坐标
p.m = J.m; p.Iz = J.calc.Iz; p.hcg = J.h_cg; p.g = 9.81;
% ---- 指标与约束 ----
p.vmax = J.v_max;                 % 车体最大速度 m/s
p.wzmax = 1.5;                    % 最大横摆角速度 rad/s
p.amax = J.a_max;                 % 最大加速度 m/s^2
p.alpmax = 2.0;                   % 最大横摆角加速度 rad/s^2
p.wwmax = p.vmax / p.r;           % 车轮转速限幅 rad/s（等比例限幅阈值）
p.dmax = deg2rad(J.steer_range);  % 转向角范围
p.ddmax = J.calc.steer_rate;      % 主销最大转向角速度 rad/s
p.tau_s = 0.04;                   % 舵机位置环等效时间常数 s
% ---- 驱动 ----
p.Jw = 0.025;                     % 车轮+轮毂电机转子转动惯量 kg*m^2
p.Tpk = J.motor.T_peak; p.Trated = J.motor.T_rated;
p.cpr = J.motor.cpr;              % 编码器 4 倍频计数/转
p.fr = J.f_roll;                  % 滚动阻力系数
p.Kp_w = 4.0; p.Ki_w = 30.0;      % 轮速 PI（输出转矩 N*m）
% ---- 轮胎（速度型摩擦模型） ----
p.mu = J.mu_peak; p.vs = 0.08;    % 附着系数，饱和滑移速度 m/s
% ---- 采样 ----
p.dt = 1e-3;                      % 被控对象积分步长（RK4）
p.Ti = 0.01;                      % 下位机周期（转速/转向闭环、逆运动学）
p.To = 0.05;                      % 上层周期（MPC/反步法/ESO）
p.N = 20;                         % MPC 预测时域
p.tau_v = 0.07;                   % 下层闭环等效一阶时间常数（由 ws_ident_lower 阶跃辨识）
p.mpcQ = [30 30 15]; p.mpcR = [0.2 0.2 0.1]; p.mpcS = [3 3 1.5];   % MPC 权重（误差、速度偏差、增量）
p.mpcNc = 0;                      % 轮速约束作用步数（0：不在 QP 中加轮速约束，由下层等比例限幅处理）
p.wo = 4;                         % ESO 带宽 rad/s
p.K1 = [5 5 5]; p.K2 = [12 12 12];   % 反步法增益（按与 MPC-ESO 相同的指令增量均方根整定）
p.satmode = 'ratio';              % 轮速限幅方式：'ratio' 等比例 | 'clip' 各轮独立削顶（对比用）
p.vth = 0.03;                     % 低速阈值：低于此轮心速度时转向保持/预转向 m/s
% ---- 传感器 ----
p.sig_xy = 0.005; p.sig_th = 0.005;   % 定位噪声 m, rad
p.sig_d = deg2rad(0.2);               % 转角反馈噪声
p.Tf = 43;                            % 仿真时长 s
p.vref = 0.8;                         % 巡航速度 m/s
end
