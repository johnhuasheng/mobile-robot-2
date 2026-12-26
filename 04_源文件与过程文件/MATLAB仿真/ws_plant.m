function [dx, aux] = ws_plant(x, u, w)
%WS_PLANT  4WS 车辆平面动力学（18 状态），供 RK4 积分与 Simulink 积分器共用
%   x = [X Y θ vx vy wz  δ1..δ4  Ω1..Ω4  φ1..φ4]（Ω 车轮转速，φ 车轮转角，供编码器计数）
%   u = [δcmd(4); T(4)]  转向角指令与轮毂电机转矩指令
%   w = 环境/实际参数向量（见 ws_wvec）：[m Iz mu vs Fx Fy Mz r1..r4 kT tau_s Jw fr hcg a b ddmax Tpk]
%   车体系 x 前 y 左；轮胎为速度型摩擦模型：F = μFz·tanh(|s|/vs)·s/|s|，s 为接地点滑移速度
m = w(1); Iz = w(2); mu = w(3); vs = w(4); Fe = w(5:7); r = w(8:11); kT = w(12); tau_s = w(13);
Jw = w(14); fr = w(15); hcg = w(16); a = w(17); b = w(18); ddmax = w(19); Tpk = w(20);
th = x(3); vx = x(4); vy = x(5); wz = x(6); d = x(7:10); Om = x(11:14);
xy = [a b; a -b; -a b; -a -b];
g = 9.81;
% 载荷转移（用上一时刻名义加速度近似：此处取稳态 ax≈wz*vy 修正略去，仅静载 + 横摆离心项）
ay_c = wz * vx; ax_c = -wz * vy;
Fz = m * g / 4 * ones(4, 1) ...
    - m * ax_c * hcg / (4 * a) * [1; 1; -1; -1] ...
    - m * ay_c * hcg / (4 * b) * [1; -1; 1; -1];
Fz = max(Fz, 0.2 * m * g / 4);
Fb = zeros(2, 4); dOm = zeros(4, 1); sl = zeros(4, 1);
for i = 1:4
    vc = [vx - wz * xy(i, 2); vy + wz * xy(i, 1)];          % 接地点速度（车体系）
    c = cos(d(i)); s = sin(d(i));
    ul = c * vc(1) + s * vc(2); wl = -s * vc(1) + c * vc(2);  % 轮系纵/横向速度
    sx = r(i) * Om(i) - ul; sy = -wl;                       % 滑移速度
    sn = sqrt(sx^2 + sy^2 + 1e-12);
    Fm = mu * Fz(i) * tanh(sn / vs);
    Fx = Fm * sx / sn; Fy = Fm * sy / sn;
    Fb(:, i) = [c * Fx - s * Fy; s * Fx + c * Fy];
    Tm = kT * max(min(u(4 + i), Tpk), -Tpk);
    Troll = fr * Fz(i) * r(i) * tanh(Om(i) / 0.5);
    dOm(i) = (Tm - r(i) * Fx - Troll) / Jw;
    sl(i) = sn;
end
Fsum = sum(Fb, 2);
Mz = sum(xy(:, 1)' .* Fb(2, :) - xy(:, 2)' .* Fb(1, :));
% 外部扰动 Fe 为世界系力 [Fx Fy] 与力矩 Mz
cth = cos(th); sth = sin(th);
Feb = [cth * Fe(1) + sth * Fe(2); -sth * Fe(1) + cth * Fe(2)];
dvx = (Fsum(1) + Feb(1)) / m + wz * vy;
dvy = (Fsum(2) + Feb(2)) / m - wz * vx;
dwz = (Mz + Fe(3)) / Iz;
dd = max(min((u(1:4) - d) / tau_s, ddmax), -ddmax);
dx = [cth * vx - sth * vy; sth * vx + cth * vy; wz; dvx; dvy; dwz; dd; dOm; Om];
aux = [Fz; sl; Fb(:)];
end
