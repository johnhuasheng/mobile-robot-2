function Lg = ws_sim(cfg, ctrl)
%WS_SIM  4WS 巡检机器人分层控制闭环仿真（脚本版，与 Simulink 模型 ws_closedloop.slx 结构相同）
%   ctrl：'MPC-ESO'（本文方法）| 'MPC'（无扰动补偿，消融）| 'BS'（反步法基线）
%   被控对象 RK4 积分步长 1 ms；下位机 100 Hz；上层控制器与 ESO 20 Hz（定位测量同频）
p = cfg.p; w = cfg.w;
dt = p.dt; ni = round(p.Ti / dt); no = round(p.To / dt);
Ns = round(p.Tf / dt);
% ---- 参考轨迹表（10 ms 网格上的解析值，导数由解析式中心差分得到） ----
tg = (0:p.Ti:p.Tf + p.N * p.To + 1)';
[QD, DQD, DDQD, VD, MD] = ws_reftab(tg, p);
% ---- 初值 ----
x = zeros(18, 1); x(1:3) = cfg.q0(:);
rs = RandStream('mt19937ar', 'Seed', 1000 + cfg.seed);
L.dc = zeros(4, 1); L.I = zeros(4, 1);
u = zeros(8, 1); vc = zeros(3, 1); vm = zeros(3, 1);
cnt_prev = zeros(4, 1); wm = zeros(4, 1);
% 离散线性 ESO（现时估计器形式），观测器双极点 λ = exp(−ωo·Ts)
z = []; lam = exp(-p.wo * p.To); l1 = 1 - lam^2; l2 = (1 - lam)^2 / p.To;
Uws = [];
nl = Ns / ni + 1; Lg = alloc(nl);
il = 0;
for k = 0:Ns
    t = k * dt;
    ig = round(t / p.Ti) + 1;
    % ================= 上层：定位测量、ESO、轨迹跟踪控制器（20 Hz） =================
    if mod(k, no) == 0
        y = x(1:3) + [p.sig_xy; p.sig_xy; p.sig_th] .* randn(rs, 3, 1);
        if isempty(z), z = [y; zeros(3, 1)]; end
        % ESO 校正：q̂ ← q̂ + l1·(y − q̂)，d̂ ← d̂ + l2·(y − q̂)
        ey = y - z(1:3); ey(3) = wrapToPi(ey(3));
        z(1:3) = z(1:3) + l1 * ey; z(4:6) = z(4:6) + l2 * ey;
        z(3) = wrapToPi(z(3));
        dhat = z(4:6);
        yh = z(1:3);                                     % ESO 位姿估计（三种控制器共用的状态反馈）
        idx = ig + (0:p.N - 1) * (no / ni);
        switch ctrl
            case {'MPC-ESO', 'MPC'}
                thd = QD(idx(1), 3);
                e0 = Rot(thd)' * (yh - QD(idx(1), :)');
                e0(3) = wrapToPi(yh(3) - thd);
                DB = zeros(3, p.N);
                if strcmp(ctrl, 'MPC-ESO')
                    for j = 1:p.N, DB(:, j) = Rot(QD(idx(j), 3))' * dhat; end
                end
                if ~isempty(Uws), U0 = [Uws(4:end); Uws(end - 2:end)]; else, U0 = []; end
                [vc, Uws] = ws_mpc(e0, vm, vc, VD(idx, :)', DB, p, U0);
            case 'BS'
                ub = ws_bs(yh, vm, QD(ig, :), DQD(ig, :), DDQD(ig, :), p);
                umax = [p.vmax; p.vmax; p.wzmax]; dmx = [p.amax; p.amax; p.alpmax] * p.To;
                vc = min(max(min(max(ub, vc - dmx), vc + dmx), -umax), umax);
        end
    end
    if mod(k, no) == 0                                   % ESO 预测：q̂ ← q̂ + Ts·(R(θ̂)v_m + d̂)
        z(1:3) = z(1:3) + p.To * (Rot(z(3)) * vm + z(4:6));
    end
    % ================= 下位机：测量、逆运动学、转速与转向闭环（100 Hz） =================
    if mod(k, ni) == 0
        cnt = floor(x(15:18) * p.cpr / (2 * pi));
        if k > 0, wm = (cnt - cnt_prev) * 2 * pi / (p.cpr * p.Ti); end
        cnt_prev = cnt;
        dm = x(7:10) + p.sig_d * randn(rs, 4, 1);
        vm = ws_kin('fk', wm, dm, p);                    % 轮式里程计（标称半径）
        ip = min(ig + round(0.5 / p.Ti), numel(tg));
        [u, L, inf] = ws_lower(L, vc, VD(ip, :)', dm, wm, p);
        il = il + 1;
        Lg.t(il) = t; Lg.q(il, :) = x(1:3); Lg.qd(il, :) = QD(ig, :); Lg.v(il, :) = x(4:6);
        Lg.vc(il, :) = vc; Lg.vd(il, :) = VD(ig, :); Lg.d(il, :) = x(7:10); Lg.dc(il, :) = u(1:4);
        Lg.w(il, :) = x(11:14); Lg.wr(il, :) = inf.wr; Lg.T(il, :) = u(5:8); Lg.ks(il) = inf.ks;
        if ~isempty(z), Lg.dhat(il, :) = z(4:6); end
        Lg.mode(il) = MD(ig);
        ee = Rot(QD(ig, 3))' * (x(1:3) - QD(ig, :)'); ee(3) = wrapToPi(x(3) - QD(ig, 3));
        Lg.e(il, :) = ee;
    end
    if k == Ns, break; end
    % ================= 被控对象（RK4） =================
    we = w; we(3) = cfg.mu(t + dt / 2); we(5:7) = cfg.Fe(t + dt / 2);
    k1 = ws_plant(x, u, we);
    k2 = ws_plant(x + dt / 2 * k1, u, we);
    k3 = ws_plant(x + dt / 2 * k2, u, we);
    k4 = ws_plant(x + dt * k3, u, we);
    x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
end
Lg = trim(Lg, il);
Lg.ctrl = ctrl; Lg.cfg = rmfield(cfg, {'Fe', 'mu'});
end

function R = Rot(th)
c = cos(th); s = sin(th);
R = [c -s 0; s c 0; 0 0 1];
end

function Lg = alloc(n)
f = {'t', 1; 'q', 3; 'qd', 3; 'v', 3; 'vc', 3; 'vd', 3; 'd', 4; 'dc', 4; 'w', 4; 'wr', 4; 'T', 4; ...
    'ks', 1; 'dhat', 3; 'mode', 1; 'e', 3};
for i = 1:size(f, 1), Lg.(f{i, 1}) = zeros(n, f{i, 2}); end
end

function Lg = trim(Lg, n)
fn = fieldnames(Lg);
for i = 1:numel(fn), Lg.(fn{i}) = Lg.(fn{i})(1:n, :); end
end
