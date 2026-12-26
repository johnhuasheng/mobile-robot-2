%RUN_SM  Simscape Multibody 逆动力学：由运动求驱动力矩，校核电机选型（额定 0.8 N·m）
%   工况 A：ISMC 标称“8”字轨迹实际位姿 q(t) 与轮转角 φ(t)（来自 nominal.mat）
%   工况 B：满载 1.0 m/s^2 加速前进至 0.65 m/s（设计工况）
here = fileparts(mfilename('fullpath'));
cd(here);
mdl = 'amr_multibody';
if ~exist(fullfile(here, [mdl '.slx']), 'file'), build_sm(false); end
load_system(mdl);
try, set_param(mdl, 'SimscapeMultibodyOpenEditorOnUpdate', 'off'); catch, end
mBody = 13; mLoad = 5; mWheel = 0.5;               %#ok<NASGU> 模型工作区参数
r = 0.05; L = 0.30; mu = 0.05; g = 9.80665; mTot = mBody + mLoad + 4 * mWheel;
H = [1 -1 -L; 1 1 L; 1 1 -L; 1 -1 L];             % ω = H·v_b / r

S = load(fullfile(here, 'nominal.mat'));
cases = struct();
% ---- 工况 A：期望“8”字轨迹 qd(t)（前馈逆动力学，用于电机校核） ----
W0 = 2 * pi / 20; t = (0:0.002:22)';                   % 解析轨迹（与 Simulink 期望轨迹模块相同）
qd = [1.2 * sin(W0 * t), 0.6 * sin(2 * W0 * t), 0.5 * sin(W0 * t)];
vw = [1.2 * W0 * cos(W0 * t), 1.2 * W0 * cos(2 * W0 * t), 0.5 * W0 * cos(W0 * t)];
vb = [cos(qd(:, 3)) .* vw(:, 1) + sin(qd(:, 3)) .* vw(:, 2), -sin(qd(:, 3)) .* vw(:, 1) + cos(qd(:, 3)) .* vw(:, 2), vw(:, 3)];
cases(1).name = 'figure8_ref'; cases(1).t = t; cases(1).q = qd; cases(1).phi = cumtrapz(t, (H * vb')' / r); cases(1).Tend = t(end);
% ---- 工况 C：ISMC 实际位姿（含初始纠偏、打滑与扰动） ----
t = S.ISMC.t; q = S.ISMC.q; q(:, 3) = unwrap(q(:, 3));
cases(3).name = 'figure8_ismc'; cases(3).t = t; cases(3).q = q; cases(3).phi = cumtrapz(t, S.ISMC.w); cases(3).Tend = t(end);
% ---- 工况 B：梯形速度 ----
tb = (0:0.002:2.6)'; amax = 1.0; vmax = 0.65; ta = vmax / amax; tc = 1.0;
v = min([amax * tb, vmax * ones(size(tb)), max(vmax - amax * (tb - ta - tc), 0)], [], 2);
xb = cumtrapz(tb, v);
cases(2).name = 'accel'; cases(2).t = tb; cases(2).q = [xb, 0 * xb, 0 * xb];
cases(2).phi = repmat(xb / r, 1, 4); cases(2).Tend = tb(end);

R = struct();
for c = 1:3
    C = cases(c);
    ts_x = timeseries(C.q(:, 1), C.t); ts_y = timeseries(C.q(:, 2), C.t); ts_th = timeseries(C.q(:, 3), C.t); %#ok<NASGU>
    for i = 1:4, eval(sprintf('ts_phi%d = timeseries(C.phi(:, %d), C.t);', i, i)); end
    Tend = C.Tend; %#ok<NASGU>
    simIn = Simulink.SimulationInput(mdl);
    vars = {'ts_x', 'ts_y', 'ts_th', 'ts_phi1', 'ts_phi2', 'ts_phi3', 'ts_phi4', 'Tend', 'mBody', 'mLoad', 'mWheel'};
    for k = 1:numel(vars), simIn = simIn.setVariable(vars{k}, eval(vars{k})); end
    tic; out = sim(simIn); el = toc;
    W = out.wrench;
    tt = W.Time; D = squeeze(W.Data); if size(D, 1) == 7, D = D'; end
    tq = (0:0.01:C.Tend)';
    D = interp1(tt, D, tq, 'linear', 'extrap');
    th = interp1(C.t, C.q(:, 3), tq);
    % 世界系关节力 -> 车体系广义力
    Fb = [cos(th) .* D(:, 1) + sin(th) .* D(:, 2), -sin(th) .* D(:, 1) + cos(th) .* D(:, 2), D(:, 3)];
    % 由功率平衡 F_b = Hᵀτ/r 求最小范数轮力矩，再叠加轮自身转动惯量力矩与滚动阻力矩
    tauDyn = (r * H / (H' * H) * Fb')';
    Pq = interp1(C.t, C.phi, tq); wq = zeros(size(Pq));
    for j = 1:4, wq(:, j) = gradient(Pq(:, j), tq); end
    tauRoll = mu * mTot * g * r / 4 * tanh(wq / 0.5);
    tau = tauDyn + D(:, 4:7) + tauRoll;
    R(c).name = C.name; R(c).t = tq; R(c).Fb = Fb; R(c).tauDyn = tauDyn; R(c).tauJ = D(:, 4:7);
    R(c).tauRoll = tauRoll; R(c).tau = tau; R(c).wq = wq;
    R(c).P = tau .* wq;                                 % 单轮机械功率
    % 加速度一致性校核：F = m·a（工况 B 纵向）
    acc = gradient(gradient(interp1(C.t, C.q(:, 1), tq))) ./ gradient(tq).^2;
    R(c).acc = acc;
    fprintf('%s: sim %.1f s | max|tau| = %.3f N*m (dyn %.3f, wheel-J %.4f, roll %.3f) | max P = %.1f W | max|Fx_b| = %.2f N\n', ...
        C.name, el, max(abs(tau(:))), max(abs(tauDyn(:))), max(abs(R(c).tauJ(:))), max(abs(tauRoll(:))), ...
        max(abs(R(c).P(:))), max(abs(Fb(:, 1))));
    ks = tq >= 2;
    R(c).p95 = prctile(max(abs(tau(ks, :)), [], 2), 95);
    fprintf('   t>=2s: max|tau| = %.3f N*m, rms|tau| = %.3f, max|w| = %.1f rad/s, max P = %.1f W\n', ...
        max(max(abs(tau(ks, :)))), sqrt(mean(tau(ks, :).^2, 'all')), max(max(abs(wq(ks, :)))), max(max(abs(R(c).P(ks, :)))));
end
k = R(2).t > 0.1 & R(2).t < 0.6;
fprintf('accel check: mean Fx_b = %.2f N, m_tot*a = %.2f N\n', ...
    mean(R(2).Fb(k, 1)), mTot * 1.0);
save(fullfile(here, 'sm_result.mat'), 'R');
close_system(mdl, 0);
fprintf('done\n');
