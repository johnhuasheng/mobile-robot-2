%RUN_MC  蒙特卡洛仿真：100 组随机参数摄动 + 扰动工况，每组分别运行 MPC-ESO、MPC、反步法（共 300 次闭环仿真）
%   随机量（见 ws_cfg 'random'）：质量 0.85~1.2 倍、Iz ±20%、轮胎滑移速度 ±30%、电机转矩系数 ±15%、
%   舵机时间常数 ±30%、4 轮实际半径 0.97~1.0 倍、干/湿附着系数、侧向力 20~60 N（随机方向）、
%   横摆扰动力矩 ±6 N·m、湿滑段起始时刻、初始位姿偏差（±0.15 m, ±0.15 m, ±0.15 rad）、噪声种子
here = fileparts(mfilename('fullpath')); cd(here);
Nmc = 100; C = {'MPC-ESO', 'MPC', 'BS'};
f = {'rms_p', 'max_p', 'rms_th', 'max_th', 't_conv', 'max_p_slope', 'max_p_crab', 'max_p_spin', 'max_p_wet', 'max_ks', 'max_T'};
M = zeros(Nmc, numel(C), numel(f)); P = cell(Nmc, 1);
try, pool = gcp('nocreate'); if isempty(pool), parpool('Processes'); end, catch, end
tic
parfor s = 1:Nmc
    cfg = ws_cfg('random', s);
    row = zeros(numel(C), numel(f));
    for j = 1:numel(C)
        Lg = ws_sim(cfg, C{j});
        S = ws_stats(Lg, cfg.rand.tw);
        for q = 1:numel(f), row(j, q) = S.(f{q}); end
    end
    M(s, :, :) = row; P{s} = cfg.rand;
end
el = toc;
fprintf('MC %d x %d runs: %.1f s\n', Nmc, numel(C), el);
key = {'MPC_ESO', 'MPC', 'BS'};
Out = struct('N', Nmc, 'runtime_s', el);
for j = 1:numel(C)
    for q = 1:numel(f)
        x = M(:, j, q);
        Out.(key{j}).(f{q}) = struct('mean', mean(x, 'omitnan'), 'std', std(x, 'omitnan'), 'min', min(x), 'max', max(x), ...
            'p95', prctile(x, 95));
    end
end
r = M(:, 1, 1) ./ M(:, 3, 1);
Out.ratio_rms_MPCESO_BS = struct('mean', mean(r), 'min', min(r), 'max', max(r), 'frac_better', mean(r < 1));
r2 = M(:, 1, 1) ./ M(:, 2, 1);
Out.ratio_rms_MPCESO_MPC = struct('mean', mean(r2), 'frac_better', mean(r2 < 1));
r3 = M(:, 1, 2) ./ M(:, 3, 2);
Out.ratio_max_MPCESO_BS = struct('mean', mean(r3), 'frac_better', mean(r3 < 1));
Out.diverged = struct('MPC_ESO', sum(M(:, 1, 2) > 100), 'MPC', sum(M(:, 2, 2) > 100), 'BS', sum(M(:, 3, 2) > 100));
save(fullfile(here, 'mc.mat'), 'M', 'P', 'C', 'f', 'Out');
fid = fopen(fullfile(here, 'mc_stats.json'), 'w'); fprintf(fid, '%s', jsonencode(Out, 'PrettyPrint', true)); fclose(fid);
for j = 1:numel(C)
    fprintf('%-8s rms %.2f±%.2f (max %.2f) | maxerr %.2f±%.2f (max %.2f) | th rms %.3f±%.3f | tconv %.2f±%.2f\n', C{j}, ...
        mean(M(:, j, 1)), std(M(:, j, 1)), max(M(:, j, 1)), mean(M(:, j, 2)), std(M(:, j, 2)), max(M(:, j, 2)), ...
        mean(M(:, j, 3)), std(M(:, j, 3)), mean(M(:, j, 5), 'omitnan'), std(M(:, j, 5), 'omitnan'));
end
fprintf('MPC-ESO/BS rms ratio mean %.3f, better in %.0f%%; MPC-ESO/MPC %.3f (%.0f%%)\n', ...
    Out.ratio_rms_MPCESO_BS.mean, 100 * Out.ratio_rms_MPCESO_BS.frac_better, Out.ratio_rms_MPCESO_MPC.mean, 100 * Out.ratio_rms_MPCESO_MPC.frac_better);
