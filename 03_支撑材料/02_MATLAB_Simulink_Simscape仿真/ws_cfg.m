function cfg = ws_cfg(kind, seed)
%WS_CFG  仿真工况：'nominal' 标称工况；'random' 蒙特卡洛随机工况（seed 为随机种子）
%   实际参数向量 w = [m Iz mu vs Fx Fy Mz r1..r4 kT tau_s Jw fr hcg a b ddmax Tpk]
p = ws_params();
cfg.p = p; cfg.kind = kind;
if nargin < 2, seed = 1; end
cfg.seed = seed;
bump = @(t, t1, t2) sm((t - t1) / 0.4) .* (1 - sm((t - t2) / 0.4));
switch kind
    case 'nominal'
        m = p.m; Iz = p.Iz; vs = p.vs; kT = 1.0; tau_s = p.tau_s;
        r = p.r * [0.985 0.990 0.985 0.990];           % 轮胎磨损：实际半径小于标称值
        mu0 = p.mu; muw = 0.20; Fy = -40;
        cfg.q0 = [0.10, -0.08, 0.10];                    % 初始位姿偏差
        cfg.Fe = @(t) [0, Fy * bump(t, 4, 9), 0];        % 4~9 s 侧坡/侧风等效横向力（世界系）
        cfg.mu = @(t) mu0 - (mu0 - muw) * bump(t, 30.5, 35.5);   % 30.5~35.5 s 湿滑路面
    case 'random'
        rs = RandStream('mt19937ar', 'Seed', seed);
        U = @(lo, hi) lo + (hi - lo) * rand(rs);
        m = p.m * U(0.85, 1.20); Iz = p.Iz * U(0.8, 1.2) * m / p.m;
        vs = p.vs * U(0.7, 1.3); kT = U(0.85, 1.15); tau_s = p.tau_s * U(0.7, 1.3);
        r = p.r * arrayfun(@(k) U(0.97, 1.0), 1:4);
        mu0 = U(0.5, 0.9); muw = U(0.10, 0.35);
        Fy = U(20, 60) * sign(U(-1, 1)); Mz = U(-6, 6);
        tw = U(28.5, 33.0);
        cfg.q0 = [U(-0.15, 0.15), U(-0.15, 0.15), U(-0.15, 0.15)];
        cfg.Fe = @(t) [0, Fy * bump(t, 4, 9), Mz * bump(t, 12, 17)];
        cfg.mu = @(t) mu0 - (mu0 - muw) * bump(t, tw, tw + 5);
        cfg.rand = struct('m', m, 'Iz', Iz, 'vs', vs, 'kT', kT, 'tau_s', tau_s, 'r', r, ...
            'mu0', mu0, 'muw', muw, 'Fy', Fy, 'Mz', Mz, 'tw', tw, 'q0', cfg.q0);
end
cfg.w = [m, Iz, mu0, vs, 0, 0, 0, r, kT, tau_s, p.Jw, p.fr, p.hcg, p.a, p.b, p.ddmax, p.Tpk];
end

function y = sm(u)
u = min(max(u, 0), 1);
y = u.^3 .* (10 - 15 * u + 6 * u.^2);
end
