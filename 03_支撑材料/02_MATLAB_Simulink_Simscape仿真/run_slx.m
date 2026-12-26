%RUN_SLX  运行 Simulink 闭环模型 ws_closedloop.slx，并与脚本版 ws_sim 交叉校验
%   (1) 无噪声标称工况：两种实现的轨迹逐点对比（验证模型搭建正确）
%   (2) 含噪声标称工况：Simulink 版跟踪指标，与脚本版统计量对比
%   结果写入 slx_check.json / slx_check.log，模型截图导出到 ../figures/simulink_model.png
here = fileparts(mfilename('fullpath')); cd(here);
mdl = 'ws_closedloop';
if ~exist(fullfile(here, [mdl '.slx']), 'file'), build_slx(); end
load_system(mdl);
fid = fopen(fullfile(here, 'slx_check.log'), 'w');
out = struct();
cases = {'noisefree', 'MPC-ESO'; 'nominal', 'MPC-ESO'; 'nominal', 'BS'};
for c = 1:size(cases, 1)
    cfg = ws_cfg('nominal');
    if strcmp(cases{c, 1}, 'noisefree')
        cfg.p.sig_xy = 0; cfg.p.sig_th = 0; cfg.p.sig_d = 0;
    end
    ctrl = cases{c, 2};
    tic; Ls = ws_sim(cfg, ctrl); t_script = toc;
    ws_sl('init', cfg, ctrl);
    x0 = zeros(18, 1); x0(1:3) = cfg.q0(:);
    assignin('base', 'x0', x0); assignin('base', 'Tf', cfg.p.Tf);
    tic; so = sim(mdl); t_sl = toc;
    Lk = sl2log(so, cfg);
    Ss = ws_stats(Ls); Sk = ws_stats(Lk);
    n = min(numel(Ls.t), numel(Lk.t));
    dq = 1000 * max(vecnorm(Ls.q(1:n, 1:2) - Lk.q(1:n, 1:2), 2, 2));
    dth = rad2deg(max(abs(wrapToPi(Ls.q(1:n, 3) - Lk.q(1:n, 3)))));
    key = matlab.lang.makeValidName([cases{c, 1} '_' ctrl]);
    out.(key) = struct('script_rms', Ss.rms_p, 'script_max', Ss.max_p, 'simulink_rms', Sk.rms_p, ...
        'simulink_max', Sk.max_p, 'simulink_rms_th', Sk.rms_th, 'simulink_tconv', Sk.t_conv, ...
        'max_traj_diff_mm', dq, 'max_heading_diff_deg', dth, 't_script', t_script, 't_simulink', t_sl);
    msg = sprintf(['%-9s %-7s | 脚本 rms %.2f max %.2f mm | Simulink rms %.2f max %.2f mm, th rms %.3f deg, tconv %.2f s ' ...
        '| 轨迹最大差 %.3f mm, 航向最大差 %.4f deg | 耗时 %.1f / %.1f s\n'], cases{c, 1}, ctrl, Ss.rms_p, Ss.max_p, ...
        Sk.rms_p, Sk.max_p, Sk.rms_th, Sk.t_conv, dq, dth, t_script, t_sl);
    fprintf('%s', msg); fprintf(fid, '%s', msg);
    if c == 2, Lslx = Lk; save(fullfile(here, 'slx_nominal.mat'), 'Lslx'); end
end
fclose(fid);
f2 = fopen(fullfile(here, 'slx_check.json'), 'w'); fprintf(f2, '%s', jsonencode(out, 'PrettyPrint', true)); fclose(f2);
% ---- 模型截图 ----
open_system(mdl);
print(['-s' mdl], '-dpng', '-r300', fullfile(here, '..', 'figures', 'fig_simulink.png'));
print(['-s' mdl], '-dsvg', fullfile(here, 'simulink_model.svg'));
close_system(mdl, 0);
fprintf('saved slx_check.json / simulink_model.png\n');

function Lg = sl2log(so, cfg)
p = cfg.p;
X = arr(so.sl_x); R = arr(so.sl_ref); n = size(X, 1);
Lg.t = (0:n - 1)' * p.Ti;
Lg.q = X(:, 1:3); Lg.v = X(:, 4:6); Lg.d = X(:, 7:10); Lg.w = X(:, 11:14);
Lg.qd = R(:, 1:3); Lg.vd = R(:, 4:6); Lg.mode = R(:, 7);
Lg.vc = arr(so.sl_vc); U = arr(so.sl_u); Lg.dc = U(:, 1:4); Lg.T = U(:, 5:8);
Lg.wr = arr(so.sl_wr); Lg.ks = arr(so.sl_ks); Lg.dhat = arr(so.sl_dh);
Lg.e = zeros(n, 3);
for i = 1:n
    th = Lg.qd(i, 3); c = cos(th); s = sin(th);
    ee = [c s; -s c] * (Lg.q(i, 1:2) - Lg.qd(i, 1:2))';
    Lg.e(i, :) = [ee' wrapToPi(Lg.q(i, 3) - th)];
end
end

function Y = arr(X)
% To Workspace 'Array'：二维信号 [k×1] 存为 k×1×N，统一转成 N×k
if ndims(X) == 3, Y = reshape(permute(X, [3 1 2]), size(X, 3), []); else, Y = X; end
end
