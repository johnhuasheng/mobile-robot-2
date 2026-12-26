%RUN_MC  蒙特卡洛鲁棒性仿真：电机参数摄动 + 打滑程度 + 外部扰动幅值 + 初始偏差 + 噪声种子随机化
%  对每个随机工况分别仿真 PID 与 ISMC，统计位置/航向误差分布
here = fileparts(mfilename('fullpath'));
cd(here);
mdl = 'mecanum_robot';
load_system(fullfile(here, [mdl '.slx']));
params_nominal;
N = 50;
rng(2026);
sc = struct('Km', {}, 'tau', {}, 'sev', {}, 'dsc', {}, 'q0', {}, 'ph', {}, 'seed', {});
for i = 1:N
    sc(i).Km = 24 * (1 + 0.15 * (2 * rand(4, 1) - 1));     % 电机增益 ±15 %
    sc(i).tau = 0.10 * (1 + 0.25 * (2 * rand(4, 1) - 1));  % 时间常数 ±25 %
    sc(i).sev = 0.15 + 0.30 * rand;                          % 打滑段滑移率 0.15~0.45
    sc(i).dsc = 0.5 + rand;                                  % 外扰幅值 0.5~1.5 倍
    sc(i).q0 = [0.1 * (2 * rand - 1); 0.1 * (2 * rand - 1); 0.15 * (2 * rand - 1)];
    sc(i).ph = 2 * pi * rand(4, 1);
    sc(i).seed = randi(1e5);
end
in = Simulink.SimulationInput.empty;
for m = 1:2
    for i = 1:N
        s = Simulink.SimulationInput(mdl);
        s = s.setVariable('ctrlMode', m);
        s = s.setVariable('Am', -diag(1 ./ sc(i).tau));
        s = s.setVariable('Bm', diag(sc(i).Km ./ sc(i).tau));
        s = s.setVariable('slipSev', sc(i).sev);
        s = s.setVariable('dMag', [0.06; -0.05; 0.08] * sc(i).dsc);
        s = s.setVariable('q0', sc(i).q0);
        s = s.setVariable('slipPhase', sc(i).ph);
        s = s.setVariable('noiseSeed', sc(i).seed);
        in(end + 1) = s; %#ok<SAGROW>
    end
end
t0 = tic;
out = sim(in, 'ShowProgress', 'off', 'UseFastRestart', 'off');
fprintf('MC runs: %d, %.1f s\n', numel(out), toc(t0));
M = zeros(2, N, 5);   % rmse_p, max_p, rmse_th, max_th, max_p_slip
t = (0:0.01:Tsim)';
for m = 1:2
    for i = 1:N
        o = out((m - 1) * N + i);
        if ~isempty(o.ErrorMessage), fprintf('err %d %d: %s\n', m, i, o.ErrorMessage); M(m, i, :) = NaN; continue; end
        q = grab(o.logsout, 'q', t); qd = grab(o.logsout, 'qd', t);
        e = qd - q; e(:, 3) = mod(e(:, 3) + pi, 2 * pi) - pi;
        ep = hypot(e(:, 1), e(:, 2)) * 1000; k = t >= 2;
        M(m, i, :) = [sqrt(mean(ep(k).^2)), max(ep(k)), sqrt(mean(rad2deg(e(k, 3)).^2)), max(abs(rad2deg(e(k, 3)))), ...
            max(ep(t >= 6 & t < 9))];
    end
end
names = {'PID', 'ISMC'};
for m = 1:2
    v = squeeze(M(m, :, :));
    fprintf('%s: rmse_p mean %.2f std %.2f max %.2f | max_p mean %.2f max %.2f | rmse_th mean %.3f max %.3f | max_th max %.3f\n', ...
        names{m}, mean(v(:, 1)), std(v(:, 1)), max(v(:, 1)), mean(v(:, 2)), max(v(:, 2)), mean(v(:, 3)), max(v(:, 3)), max(v(:, 4)));
end
save(fullfile(here, 'mc.mat'), 'M', 'sc');
fprintf('done\n');

function x = grab(ls, name, t)
ts = ls.getElement(name).Values;
x = ts.Data;
if ndims(x) == 3, x = permute(x, [3 1 2]); end
x = interp1(ts.Time, x, t, 'previous', 'extrap');
end
