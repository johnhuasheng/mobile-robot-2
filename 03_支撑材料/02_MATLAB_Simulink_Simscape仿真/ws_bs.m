function u = ws_bs(q, v, qd, dqd, ddqd, p)
%WS_BS  反步法轨迹跟踪控制器（基线）：运动学虚拟控制 + 下层一阶滞后的第二步反步
%   第 1 步：ẽ = q − qd，虚拟控制 α = R(θ)ᵀ(q̇d − K1·ẽ)，使 ẽ̇ = −K1·ẽ + R·z
%   第 2 步：z = v − α，下层模型 v̇ = (u − v)/τv，取 u = v + τv·(α̇ − Rᵀẽ − K2·z)
%   Lyapunov 函数 V = ½ẽᵀẽ + ½zᵀz，V̇ = −ẽᵀK1ẽ − zᵀK2z ≤ 0
K1 = diag(p.K1); K2 = diag(p.K2);
th = q(3); c = cos(th); s = sin(th);
R = [c -s 0; s c 0; 0 0 1];
S = [0 -1 0; 1 0 0; 0 0 0];
e = q(:) - qd(:); e(3) = wrapToPi(e(3));
al = R' * (dqd(:) - K1 * e);
z = v(:) - al;
de = R * v(:) - dqd(:);
dal = -v(3) * S * al + R' * (ddqd(:) - K1 * de);
u = v(:) + p.tau_v * (dal - R' * e - K2 * z);
end
