function [u0, U] = ws_mpc(e0, v0, uprev, VD, DB, p, U0)
%WS_MPC  线性时变模型预测轨迹跟踪控制器（凝聚形式 QP，quadprog 有效集法 + 热启动）
%   预测模型（参考系误差 e = R(θd)ᵀ(q − qd)，下层闭环等效一阶滞后 τv）：
%     e(k+1) = (I + Ts·Ae(k))·e(k) + Ts·(v(k) − vd(k)) + Ts·db(k)
%     v(k+1) = (1 − Ts/τv)·v(k) + (Ts/τv)·u(k)
%     Ae(k) = [0 ωd −vyd; −ωd 0 vxd; 0 0 0]
%   代价：Σ eᵀQe + Σ (u − vd)ᵀR(u − vd) + Σ ΔuᵀSΔu，终端权 QN
%   约束：|u| ≤ umax（车速、横摆角速度），|Δu| ≤ Δmax（加速度、角加速度 × Ts），
%         前 Nc 步各轮心速度 |J_i·u| ≤ r·ωmax（内接正八边形线性化）
%   VD：3×N 参考车体速度；DB：3×N 参考系下的集总扰动估计（ESO 输出，无 ESO 时为 0）
N = p.N; Ts = p.To; tv = p.tau_v;
Q = diag(p.mpcQ); QN = 3 * Q; R = diag(p.mpcR); S = diag(p.mpcS);
umax = [p.vmax; p.vmax; p.wzmax];
dmax = [p.amax; p.amax; p.alpmax] * Ts;
nx = 6; nu = 3;
Bk = [zeros(3); Ts / tv * eye(3)];
% ---- 预测矩阵 X = Φ x0 + Γ U + C（逐步递推） ----
Phi = zeros(nx * N, nx); Gam = zeros(nx * N, nu * N); C = zeros(nx * N, 1);
M = eye(nx); G = zeros(nx, nu * N); h = zeros(nx, 1);
x0 = [e0(:); v0(:)];
for k = 1:N
    vd = VD(:, k);
    Ae = [0 vd(3) -vd(2); -vd(3) 0 vd(1); 0 0 0];
    Ak = [eye(3) + Ts * Ae, Ts * eye(3); zeros(3), (1 - Ts / tv) * eye(3)];
    ck = [Ts * (DB(:, k) - vd); zeros(3, 1)];
    M = Ak * M;
    G = Ak * G; G(:, nu * (k - 1) + (1:nu)) = Bk;
    h = Ak * h + ck;
    rows = nx * (k - 1) + (1:nx);
    Phi(rows, :) = M; Gam(rows, :) = G; C(rows) = h;
end
% ---- 代价 ----
Ee = kron(eye(N), [eye(3), zeros(3)]);
Qb = kron(eye(N), Q); Qb(end - 2:end, end - 2:end) = QN;
Rb = kron(eye(N), R); Sb = kron(eye(N), S);
Dm = eye(nu * N) - kron(diag(ones(N - 1, 1), -1), eye(nu));
d0 = [uprev(:); zeros(nu * (N - 1), 1)];
Ge = Ee * Gam; fe = Ee * (Phi * x0 + C);
Vd = VD(:);
H = Ge' * Qb * Ge + Rb + Dm' * Sb * Dm; H = (H + H') / 2;
f = Ge' * Qb * fe - Rb * Vd - Dm' * Sb * d0;
% ---- 约束 ----
lb = -repmat(umax, N, 1); ub = repmat(umax, N, 1);
Ain = [Dm; -Dm];
bin = [repmat(dmax, N, 1) + d0; repmat(dmax, N, 1) - d0];
% 轮速约束：前 Nc 步内每个轮心速度 J_i·u 位于半径 r·ωmax 圆的内接正八边形内
if p.mpcNc > 0
    nd = 8; ang = (0:nd - 1)' * 2 * pi / nd; Nd = [cos(ang), sin(ang)];
    vlim = p.r * p.wwmax * cos(pi / nd);
    Aw = zeros(4 * nd * p.mpcNc, nu * N); bw = vlim * ones(4 * nd * p.mpcNc, 1); rr = 0;
    for k = 1:p.mpcNc
        for i = 1:4
            Ji = [1 0 -p.xy(i, 2); 0 1 p.xy(i, 1)];
            Aw(rr + (1:nd), nu * (k - 1) + (1:nu)) = Nd * Ji; rr = rr + nd;
        end
    end
    Ain = [Ain; Aw]; bin = [bin; bw];
end
if nargin < 7 || isempty(U0), U0 = min(max(repmat(uprev(:), N, 1), lb), ub); end
persistent opts
if isempty(opts)
    opts = optimoptions('quadprog', 'Algorithm', 'active-set', 'Display', 'off', ...
        'MaxIterations', 200, 'ConstraintTolerance', 1e-8, 'OptimalityTolerance', 1e-8);
end
[U, ~, flag] = quadprog(2 * H, 2 * f, Ain, bin, [], [], lb, ub, U0, opts);
if flag <= 0 || isempty(U)                % 失败时退回饱和的上一指令
    U = min(max(repmat(uprev(:), N, 1), lb), ub);
end
u0 = U(1:3);
end
