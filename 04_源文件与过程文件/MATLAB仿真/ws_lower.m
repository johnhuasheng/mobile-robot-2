function [u, L, info] = ws_lower(L, vc, vpre, dm, wm, p)
%WS_LOWER  下位机（100 Hz）：逆运动学 → 转向-驱动协调 → 等比例限幅 → 轮速 PI（抗积分饱和）
%   L：状态（L.dc 上次转角指令，L.I 积分项）；vc 车体速度指令；vpre 预瞄速度（零速预转向）
%   dm, wm：转角与轮速测量值；u = [δcmd(4); T(4)]
% 逆运动学 + 转向-驱动协调：轮速为期望轮心速度在实测车轮方向上的投影，
% 等价于按 cos(转角误差) 衰减；转角误差 ≥ 90° 时投影为负，置零停驶待转
[dc, wr] = ws_kin('ik', vc, L.dc, p, vpre, dm);
nd = abs(wrapToPi(dc - dm(:))) > pi / 2;
wr(nd) = 0;
% 等比例限幅：任一轮超限时 4 轮同比缩小，保持合成速度方向
ks = max(1, max(abs(wr)) / p.wwmax);
if strcmp(p.satmode, 'clip')
    wr = max(min(wr, p.wwmax), -p.wwmax);         % 对比：各轮独立削顶（破坏 4 轮速度比例）
else
    wr = wr / ks;
end
% 轮速 PI + 条件积分抗饱和
e = wr - wm(:);
T = p.Kp_w * e + L.I + p.Ki_w * p.Ti * e;
Ts = max(min(T, p.Tpk), -p.Tpk);
unsat = abs(T) <= p.Tpk | sign(e) ~= sign(T);
L.I(unsat) = L.I(unsat) + p.Ki_w * p.Ti * e(unsat);
L.dc = dc;
u = [dc; Ts];
info = struct('wr', wr, 'ks', ks);
end
