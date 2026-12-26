%RUN_NOMINAL  标称工况：MPC-ESO / MPC / 反步法三种控制器闭环仿真，结果写入 nominal.mat 与 nominal_stats.json
%   另做执行器饱和对比：巡航 1.15 m/s 时等比例限幅与各轮独立削顶
here = fileparts(mfilename('fullpath')); cd(here);
cfg = ws_cfg('nominal');
C = {'MPC-ESO', 'MPC', 'BS'}; key = {'MPC_ESO', 'MPC', 'BS'};
Res = struct(); St = struct();
for j = 1:3
    tic; Lg = ws_sim(cfg, C{j}); el = toc;
    S = ws_stats(Lg); S.runtime = el;
    k = Lg.t >= 3;
    S.dvc_rms = rms(vecnorm(diff(Lg.vc(k, 1:2)), 2, 2));       % 指令增量均方根（平滑性）
    S.dd_rms = rms(diff(Lg.d(k, :)), 'all') / cfg.p.Ti;         % 转向角速度均方根 rad/s
    Res.(key{j}) = Lg; St.(key{j}) = S;
    fprintf('%-8s rms %.2f max %.2f mm | th %.3f/%.3f deg | tconv %.2f s | slope %.1f crab %.1f spin %.1f wet %.1f | %.1fs\n', ...
        C{j}, S.rms_p, S.max_p, S.rms_th, S.max_th, S.t_conv, S.max_p_slope, S.max_p_crab, S.max_p_spin, S.max_p_wet, el);
end
% ---- 执行器饱和对比 ----
for sm = {'ratio', 'clip'}
    c2 = cfg; c2.p.vref = 1.15; c2.p.satmode = sm{1};
    Lg = ws_sim(c2, 'MPC-ESO'); S = ws_stats(Lg);
    S.frac_sat = mean(Lg.ks > 1);
    St.(['sat_' sm{1}]) = S; Res.(['sat_' sm{1}]) = Lg;
    fprintf('sat %-5s v=1.15: rms %.2f max %.2f mm, th max %.3f deg, ks max %.2f, 饱和时间占比 %.3f\n', sm{1}, S.rms_p, S.max_p, S.max_th, S.max_ks, S.frac_sat);
end
% ---- 反步法高增益在随机摄动下的表现（说明增益整定依据） ----
for G = [5 12; 10 20]'
    c3 = ws_cfg('random', 3); c3.p.K1 = G(1) * [1 1 1]; c3.p.K2 = G(2) * [1 1 1];
    c0 = cfg; c0.p.K1 = c3.p.K1; c0.p.K2 = c3.p.K2;
    S0 = ws_stats(ws_sim(c0, 'BS')); S3 = ws_stats(ws_sim(c3, 'BS'), c3.rand.tw);
    nm = sprintf('BS_K%d_%d', G(1), G(2));
    St.(nm) = struct('nominal_rms', S0.rms_p, 'nominal_max', S0.max_p, 'rand3_rms', S3.rms_p, 'rand3_max', S3.max_p);
    fprintf('%s: nominal rms %.2f max %.2f | random#3 rms %.2f max %.2f\n', nm, S0.rms_p, S0.max_p, S3.rms_p, S3.max_p);
end
save(fullfile(here, 'nominal.mat'), 'Res', 'St', 'cfg');
fid = fopen(fullfile(here, 'nominal_stats.json'), 'w'); fprintf(fid, '%s', jsonencode(St, 'PrettyPrint', true)); fclose(fid);
fprintf('saved nominal.mat / nominal_stats.json\n');
