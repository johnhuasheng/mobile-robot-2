%RUN_SIMSCAPE  Simscape Multibody 逆动力学：按轨迹求驱动转矩与功率、满载加速/爬坡校核、F = m·a 一致性校验
%   模型 ws_invdyn.slx（脚本搭建）：世界系 → 平面关节(Px,Py,Rz 运动输入，力自动计算) → 车架
%     → 4×[转向旋转副(δ_i 输入) → 转向叉 → 车轮旋转副(φ_i 输入) → 车轮]
%   全部自由度给定运动 → Simscape 求出各关节所需驱动力/力矩（逆动力学）
%   平面关节力 = 地面对整车的合力需求 → 按最小范数分配到 4 个轮胎（纵向/侧向），
%   电机转矩 T_i = r·F_li + T_roll,i + 车轮旋转副惯性力矩，功率 P_i = T_i·ω_i
%   结果：simscape_stats.json / simscape.log / simscape.mat
here = fileparts(mfilename('fullpath')); cd(here);
p = ws_params(); J = jsondecode(fileread(fullfile(here, '..', '仿真与绘图', 'design_params.json')));
mdl = 'ws_invdyn';
build_model(mdl);
fid = fopen(fullfile(here, 'simscape.log'), 'w');
lg = @(varargin) cellfun(@(f) fprintf(f, varargin{:}), {1, fid}, "UniformOutput", false);
St = struct();

%% ---------- 工况 1：标称巡检轨迹（参考轨迹解析式 + 标称仿真的实际转向角） ----------
dt = 1e-3; tt = (0:dt:p.Tf)';
[QD, DQD, DDQD, VD] = ws_reftab(tt, p);
S = load(fullfile(here, 'nominal.mat'), 'Res'); Ln = S.Res.MPC_ESO;
dl = interp1(Ln.t, Ln.d, tt, 'pchip', 'extrap');              % 实际转向角（舵机一阶+限速响应，光滑）
dd = grad_cols(dl, dt); ddd = grad_cols(dd, dt);               % 按列求导
w = zeros(numel(tt), 4);
for i = 1:4
    vix = VD(:, 1) - VD(:, 3) * p.xy(i, 2); viy = VD(:, 2) + VD(:, 3) * p.xy(i, 1);
    w(:, i) = (vix .* cos(dl(:, i)) + viy .* sin(dl(:, i))) / p.r;   % 轮心速度在车轮方向投影
end
dw = grad_cols(w, dt); ph = cumtrapz(tt, w);
R1 = run_case(mdl, p, J, tt, QD, DQD, DDQD, dl, dd, ddd, ph, w, dw, p.m, 0);
St.trajectory = summarize(R1, p, J);
lg('[轨迹工况] m=%.0f kg: 单轮转矩峰值 %.2f N·m (额定 %.1f, 峰值 %.1f) → 峰值/额定 %.2f, 峰值/峰值 %.2f; RMS %.2f N·m; 单轮功率峰值 %.1f W, 整车驱动功率峰值 %.1f W, 平均 %.1f W, 能耗 %.1f J\n', ...
    p.m, St.trajectory.T_max, J.motor.T_rated, J.motor.T_peak, St.trajectory.T_max / J.motor.T_rated, ...
    St.trajectory.T_max / J.motor.T_peak, St.trajectory.T_rms, St.trajectory.P_wheel_max, St.trajectory.P_tot_max, ...
    St.trajectory.P_tot_mean, St.trajectory.E_J);
lg('  F=m·a 校验: Fx 最大相对误差 %.2e, Fy %.2e, |F| RMS 残差 %.3f N; Mz−Iz·θ̈ RMS 残差 %.3f N·m（转向组绕主销惯性项）\n', ...
    St.trajectory.Fma_relerr_x, St.trajectory.Fma_relerr_y, St.trajectory.Fma_rms_res, St.trajectory.Mz_rms_res);
save(fullfile(here, 'simscape.mat'), 'R1');

%% ---------- 工况 2/3：满载加速（平地 a=1.0 m/s²）与满载爬坡起步（15°, a=0.3 m/s²） ----------
mf = 1.2 * p.m;                                              % 满载：设计质量上浮 20%（与蒙特卡洛上界一致）
cases = {'flat_accel', J.a_max, J.v_max, 0; 'slope_start', J.a_slope, 0.8, deg2rad(J.slope)};
for c = 1:2
    [amax, vmax, alpha] = cases{c, 2:4};
    Tm = vmax * 2.1875 / amax;                                % σ7 速度曲线峰值加速度 = 2.1875·v/T
    t2 = (0:dt:Tm + 1)'; u = min(t2 / Tm, 1);
    s7 = 35*u.^4 - 84*u.^5 + 70*u.^6 - 20*u.^7;
    S7 = 7*u.^5 - 14*u.^6 + 10*u.^7 - 2.5*u.^8;
    x = vmax * Tm * S7 + vmax * max(t2 - Tm, 0);
    v = vmax * s7; acc = grad_cols(v, dt);
    Q2 = [x, 0 * x, 0 * x]; D2 = [v, 0 * x, 0 * x]; DD2 = [acc, 0 * x, 0 * x];
    z4 = zeros(numel(t2), 4);
    w2 = repmat(v / p.r, 1, 4); dw2 = grad_cols(w2, dt); ph2 = cumtrapz(t2, w2);
    R2 = run_case(mdl, p, J, t2, Q2, D2, DD2, z4, z4, z4, ph2, w2, dw2, mf, alpha);
    s = summarize(R2, p, J);
    s.m = mf; s.a_max = max(acc); s.slope_deg = rad2deg(alpha);
    % 解析校核：F = m·a + m·g·sinα + f·m·g·cosα（四轮均分）
    s.T_analytic = (mf * max(acc) + mf * 9.81 * sin(alpha) + J.f_roll * mf * 9.81 * cos(alpha)) * p.r / 4 + p.Jw * max(acc) / p.r;
    St.(cases{c, 1}) = s;
    lg('[%s] m=%.0f kg, a=%.2f m/s², 坡度 %.0f°: 单轮转矩峰值 %.2f N·m（解析 %.2f）→ 峰值/额定 %.2f, 峰值/峰值 %.2f；单轮功率峰值 %.1f W；F=m·a 最大相对误差 %.2e\n', ...
        cases{c, 1}, mf, max(acc), rad2deg(alpha), s.T_max, s.T_analytic, s.T_max / J.motor.T_rated, s.T_max / J.motor.T_peak, ...
        s.P_wheel_max, s.Fma_relerr_x);
    if c == 1, R_flat = R2; else, R_slope = R2; end
end
save(fullfile(here, 'simscape.mat'), 'R1', 'R_flat', 'R_slope');
fclose(fid);
f2 = fopen(fullfile(here, 'simscape_stats.json'), 'w'); fprintf(f2, '%s', jsonencode(St, 'PrettyPrint', true)); fclose(f2);
% 模型截图
open_system(mdl);
print(['-s' mdl], '-dpng', '-r200', fullfile(here, 'simscape_model.png'));
close_system(mdl, 0);
fprintf('saved simscape_stats.json\n');

%% ======================================================================
function R = run_case(mdl, p, J, tt, Q, DQ, DDQ, dl, dd, ddd, ph, w, dw, m, alpha)
% 质量分配：车轮组(轮胎+轮毂电机) mw、转向组(U 叉+大齿轮) ms，其余为车架；Iz 按总质量比例缩放
mw = 3.0; ms = 0.8; Jw = p.Jw;
Iw = [mw * (3 * p.r^2 + 0.06^2) / 12, mw * (3 * p.r^2 + 0.06^2) / 12, Jw];
Is = [0.004 0.004 0.003];
Iz = J.calc.Iz * m / p.m;
mc = m - 4 * (mw + ms);
Izc = Iz - 4 * ((mw + ms) * (p.a^2 + p.b^2) + Iw(1) + Is(3));   % 车轮绕 z 的惯量（轴线沿 y）≈ Iw(1)
assert(Izc > 0);
Ixc = mc * (0.6^2 + 0.4^2) / 12; Iyc = mc * (0.82^2 + 0.4^2) / 12;
V = struct('mc', mc, 'Ic', [Ixc Iyc Izc], 'mw', mw, 'Iw', Iw, 'ms', ms, 'Is', Is, 'hcg', p.hcg, ...
    'gvec', [-9.81 * sin(alpha), 0, -9.81 * cos(alpha)], 'r', p.r, 'a', p.a, 'b', p.b);
mk = @(u, du, ddu) [tt, u, du, ddu];
V.sx = mk(Q(:, 1), DQ(:, 1), DDQ(:, 1)); V.sy = mk(Q(:, 2), DQ(:, 2), DDQ(:, 2));
th = unwrap(Q(:, 3)); V.sth = mk(th, DQ(:, 3), DDQ(:, 3));
for i = 1:4
    V.(sprintf('sd%d', i)) = mk(dl(:, i), dd(:, i), ddd(:, i));
    V.(sprintf('sp%d', i)) = mk(ph(:, i), w(:, i), dw(:, i));
end
fn = fieldnames(V);
for k = 1:numel(fn), assignin('base', fn{k}, V.(fn{k})); end
assignin('base', 'Tend', tt(end));
so = sim(mdl, 'StopTime', num2str(tt(end)));
n = size(so.F_j, 1); t = (0:n - 1)' * 0.01; t = t(t <= tt(end)); n = numel(t);
R.t = t; R.Fw = so.F_j(1:n, 1:2); R.Mz = so.F_j(1:n, 3);         % 平面关节：世界系 Fx Fy 与 Mz
R.Tsp = so.T_sp(1:n, :); R.Tst = so.T_st(1:n, :);               % 车轮旋转副/转向旋转副驱动力矩
ip = @(X) interp1(tt, X, t);
R.q = ip(Q); R.ddq = ip(DDQ); R.th = ip(th); R.d = ip(dl); R.w = ip(w); R.m = m; R.Iz = Iz; R.alpha = alpha;
% ---- 地面力需求按最小范数分配到 4 个轮胎：车体系 [Fx; Fy; Mz] = B(δ)·[F_l; F_s] ----
R.Fl = zeros(n, 4); R.Fs = zeros(n, 4);
for k = 1:n
    c = cos(R.th(k)); s = sin(R.th(k));
    Fb = [c s; -s c] * R.Fw(k, :)';
    B = zeros(3, 8);
    for i = 1:4
        cd = cos(R.d(k, i)); sd = sin(R.d(k, i)); xi = p.xy(i, 1); yi = p.xy(i, 2);
        B(:, i) = [cd; sd; xi * sd - yi * cd];
        B(:, 4 + i) = [-sd; cd; xi * cd + yi * sd];
    end
    f = pinv(B) * [Fb; R.Mz(k)];
    R.Fl(k, :) = f(1:4)'; R.Fs(k, :) = f(5:8)';
end
Fz = m * 9.81 * cos(alpha) / 4;
R.Troll = J.f_roll * Fz * p.r * tanh(R.w / 0.5);
R.T = p.r * R.Fl + R.Troll + R.Tsp;                             % 电机转矩
R.P = R.T .* R.w;                                              % 电机机械功率
% F = m·a 一致性：平面关节合力 vs m·(a_cg − g_∥)
R.Fma = m * R.ddq(:, 1:2) - m * [-9.81 * sin(alpha), 0];
end

function s = summarize(R, p, J)
s.T_max = max(abs(R.T(:))); s.T_rms = sqrt(mean(R.T(:).^2));
s.T_max_ratio_rated = s.T_max / J.motor.T_rated; s.T_max_ratio_peak = s.T_max / J.motor.T_peak;
s.P_wheel_max = max(R.P(:)); s.P_tot_max = max(sum(R.P, 2)); s.P_tot_mean = mean(max(sum(R.P, 2), 0));
s.E_J = trapz(R.t, max(sum(R.P, 2), 0));
s.Tsp_max = max(abs(R.Tsp(:))); s.Tst_max = max(abs(R.Tst(:)));
s.w_max = max(abs(R.w(:))); s.n_max_rpm = s.w_max * 60 / (2 * pi);
den = max(abs(R.Fma), [], 1); den(den < 1) = 1;
s.Fma_relerr_x = max(abs(R.Fw(:, 1) - R.Fma(:, 1))) / den(1);
s.Fma_relerr_y = max(abs(R.Fw(:, 2) - R.Fma(:, 2))) / den(2);
s.Fma_rms_res = sqrt(mean(sum((R.Fw - R.Fma).^2, 2)));
s.Mz_rms_res = sqrt(mean((R.Mz - R.Iz * R.ddq(:, 3)).^2));
s.Mz_max = max(abs(R.Mz)); s.F_max = max(vecnorm(R.Fw, 2, 2));
end

function D = grad_cols(X, dt)
D = zeros(size(X));
for j = 1:size(X, 2), D(:, j) = gradient(X(:, j), dt); end
end

%% ======================================================================
function build_model(mdl)
if bdIsLoaded(mdl), close_system(mdl, 0); end
new_system(mdl); load_system(mdl);
load_system('sm_lib'); load_system('nesl_utility');
set_param(mdl, 'Solver', 'ode15s', 'MaxStep', '2e-3', 'RelTol', '1e-6', 'StopTime', 'Tend', ...
    'ReturnWorkspaceOutputs', 'on', 'SaveTime', 'off', 'SaveOutput', 'off');
ab = @(src, name, pos) add_block(src, [mdl '/' name], 'Position', pos);
ab('sm_lib/Frames and Transforms/World Frame', '世界坐标系', [30 300 70 340]);
ab('sm_lib/Utilities/Mechanism Configuration', '机构配置', [30 380 90 420]);
set_param([mdl '/机构配置'], 'GravityVector', 'gvec');
ab('nesl_utility/Solver Configuration', '求解器配置', [30 460 90 500]);
ab('sm_lib/Frames and Transforms/Rigid Transform', '质心高度', [130 300 170 340]);
set_param([mdl '/质心高度'], 'TranslationMethod', 'StandardAxis', 'TranslationStandardAxis', '+Z', 'TranslationStandardOffset', 'hcg');
ab('sm_lib/Joints/Planar Joint', '平面关节', [230 290 290 350]);
pj = [mdl '/平面关节'];
for ax = {'Px', 'Py', 'Rz'}
    set_param(pj, [ax{1} 'MotionActuationMode'], 'InputMotion');
    set_param(pj, [ax{1} 'TorqueActuationMode'], 'ComputedTorque');
    set_param(pj, [ax{1} 'SenseTorqueForce'], 'on');
end
ab('sm_lib/Body Elements/Brick Solid', '车架', [360 290 420 350]);
set_param([mdl '/车架'], 'BrickDimensions', '[0.82 0.6 0.4]', 'InertiaType', 'Custom', 'Mass', 'mc', ...
    'CenterOfMass', '[0 0 0]', 'MomentsOfInertia', 'Ic', 'ProductsOfInertia', '[0 0 0]');
ph = @(b) get_param([mdl '/' b], 'PortHandles');
cn = @(a, b) add_line(mdl, a, b, 'autorouting', 'smart');
P = ph('世界坐标系'); Q = ph('质心高度'); cn(P.RConn(1), Q.LConn(1));
M = ph('机构配置'); cn(P.RConn(1), M.RConn(1));
Sv = ph('求解器配置'); cn(P.RConn(1), Sv.RConn(1));
J1 = ph('平面关节'); cn(Q.RConn(1), J1.LConn(1));
C = ph('车架'); cn(J1.RConn(1), C.RConn(1));
% 平面关节运动输入（x, y, θ 及一、二阶导数）
sig = {'sx', 'sy', 'sth'}; un = {'m', 'm', 'rad'};
for k = 1:3
    feed(mdl, sig{k}, un{k}, [120 40 + 70 * (k - 1)], J1.LConn(1 + k));
end
% 平面关节力输出
out_ps(mdl, J1.RConn(2:4), 'F_j', [330 60]);
Tsp = zeros(1, 4); Tst = Tsp;
xy = [1 1; 1 -1; -1 1; -1 -1];
for i = 1:4
    y0 = 560 + 230 * (i - 1);
    nm = @(s) sprintf('%s%d', s, i);
    ab('sm_lib/Frames and Transforms/Rigid Transform', nm('轮位'), [460 y0 500 y0 + 40]);
    set_param([mdl '/' nm('轮位')], 'TranslationMethod', 'Cartesian', 'TranslationCartesianOffset', ...
        sprintf('[%d*a %d*b r-hcg]', xy(i, 1), xy(i, 2)));
    ab('sm_lib/Joints/Revolute Joint', nm('转向副'), [560 y0 - 10 620 y0 + 50]);
    ab('sm_lib/Body Elements/Brick Solid', nm('转向叉'), [680 y0 - 70 740 y0 - 20]);
    set_param([mdl '/' nm('转向叉')], 'BrickDimensions', '[0.05 0.08 0.15]', 'InertiaType', 'Custom', 'Mass', 'ms', ...
        'CenterOfMass', '[0 0 0]', 'MomentsOfInertia', 'Is', 'ProductsOfInertia', '[0 0 0]');
    ab('sm_lib/Frames and Transforms/Rigid Transform', nm('轮轴'), [680 y0 750 y0 + 40]);
    set_param([mdl '/' nm('轮轴')], 'RotationMethod', 'StandardAxis', 'RotationStandardAxis', '+X', 'RotationAngle', '-90');
    ab('sm_lib/Joints/Revolute Joint', nm('车轮副'), [800 y0 - 10 860 y0 + 50]);
    ab('sm_lib/Body Elements/Cylindrical Solid', nm('车轮'), [920 y0 980 y0 + 40]);
    set_param([mdl '/' nm('车轮')], 'CylinderRadius', 'r', 'CylinderLength', '0.06', 'InertiaType', 'Custom', ...
        'Mass', 'mw', 'CenterOfMass', '[0 0 0]', 'MomentsOfInertia', 'Iw', 'ProductsOfInertia', '[0 0 0]');
    for jn = {nm('转向副'), nm('车轮副')}
        b = [mdl '/' jn{1}];
        set_param(b, 'MotionActuationMode', 'InputMotion', 'TorqueActuationMode', 'ComputedTorque', ...
            'SenseTorqueForce', 'on');
    end
    T1 = ph(nm('轮位')); R1 = ph(nm('转向副')); Sb = ph(nm('转向叉')); T2 = ph(nm('轮轴'));
    R2 = ph(nm('车轮副')); W = ph(nm('车轮'));
    cn(C.RConn(1), T1.LConn(1)); cn(T1.RConn(1), R1.LConn(1)); cn(R1.RConn(1), Sb.RConn(1));
    cn(R1.RConn(1), T2.LConn(1)); cn(T2.RConn(1), R2.LConn(1)); cn(R2.RConn(1), W.RConn(1));
    feed(mdl, nm('sd'), 'rad', [330 y0], R1.LConn(2));
    feed(mdl, nm('sp'), 'rad', [330 y0 + 120], R2.LConn(2));
    Tst(i) = R1.RConn(2); Tsp(i) = R2.RConn(2);
end
out_ps(mdl, Tst, 'T_st', [1050 560]);
out_ps(mdl, Tsp, 'T_sp', [1050 760]);
save_system(mdl, fullfile(fileparts(mfilename('fullpath')), [mdl '.slx']));
end

function v = pick(op, prm, key)
e = op.(prm).Enum;
k = find(contains(e, key, 'IgnoreCase', true), 1);
v = e{k};
end

function feed(mdl, var, unit, xy, dst)
% From Workspace [t u u' u''] → Demux → Simulink-PS（用户提供一、二阶导数）→ 关节运动输入
b1 = [mdl '/' var]; b2 = [mdl '/' var '_dm']; b3 = [mdl '/' var '_ps'];
add_block('simulink/Sources/From Workspace', b1, 'Position', [xy(1) - 100, xy(2), xy(1) - 40, xy(2) + 30], ...
    'VariableName', var, 'Interpolate', 'on', 'OutputAfterFinalValue', 'Holding final value');
add_block('simulink/Signal Routing/Demux', b2, 'Position', [xy(1) - 25, xy(2) - 5, xy(1) - 20, xy(2) + 35], 'Outputs', '3');
add_block('nesl_utility/Simulink-PS Converter', b3, 'Position', [xy(1), xy(2), xy(1) + 30, xy(2) + 30]);
op = get_param(b3, 'ObjectParameters');
set_param(b3, 'Unit', unit);
fa = op.FilteringAndDerivatives.Enum; set_param(b3, 'FilteringAndDerivatives', fa{find(contains(fa, 'provide', 'IgnoreCase', true), 1)});
set_param(b3, 'UdotUserProvided', '2');
add_line(mdl, [var '/1'], [var '_dm/1']);
P = get_param(b3, 'PortHandles'); D = get_param(b2, 'PortHandles');
for k = 1:3, add_line(mdl, D.Outport(k), P.Inport(k)); end
add_line(mdl, P.RConn(1), dst, 'autorouting', 'smart');
end

function out_ps(mdl, src, var, xy)
n = numel(src);
mx = [mdl '/' var '_mux'];
add_block('simulink/Signal Routing/Mux', mx, 'Position', [xy(1) + 60, xy(2), xy(1) + 65, xy(2) + 40 * n], 'Inputs', num2str(n));
for k = 1:n
    b = sprintf('%s/%s_ps%d', mdl, var, k);
    add_block('nesl_utility/PS-Simulink Converter', b, 'Position', [xy(1), xy(2) + 40 * (k - 1), xy(1) + 30, xy(2) + 40 * (k - 1) + 25]);
    P = get_param(b, 'PortHandles');
    add_line(mdl, src(k), P.LConn(1), 'autorouting', 'smart');
    M = get_param(mx, 'PortHandles');
    add_line(mdl, P.Outport(1), M.Inport(k));
end
add_block('simulink/Sinks/To Workspace', [mdl '/' var], 'Position', [xy(1) + 100, xy(2), xy(1) + 160, xy(2) + 30], ...
    'VariableName', var, 'SaveFormat', 'Array', 'SampleTime', '0.01');
add_line(mdl, [var '_mux/1'], [var '/1']);
end
