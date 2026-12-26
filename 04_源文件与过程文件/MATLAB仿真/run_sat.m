%RUN_SAT  执行器饱和专项对比（下位机 + 被控对象，开环给定超限车体速度指令）
%   指令 v_c = [1.1 m/s, 0, 1.2 rad/s]（与 velxio 高速反相段相同），外侧轮速需求超过 ω_max
%   'ratio' 等比例限幅：4 轮同比缩小，合成速度方向与瞬心（转弯半径 R = v/ω）保持不变
%   'clip'  各轮独立削顶：只削外侧轮，4 轮速度比例被破坏，瞬心漂移、轮胎相互拖拽
%   指标：稳态转弯半径相对误差、横摆角速度/车速比、侧偏角、各轮滑移速度 RMS（轮胎拖拽）
%   结果写入 sat_stats.json / sat.log
here = fileparts(mfilename('fullpath')); cd(here);
cfg = ws_cfg('nominal'); p = cfg.p; w = cfg.w; w(3) = p.mu; w(5:7) = 0;
w(8:11) = p.r;                                         % 名义半径，排除磨损影响
vc = [1.1; 0; 1.2]; Tend = 4; dt = p.dt; ni = round(p.Ti / dt);
Rcmd = vc(1) / vc(3);
fid = fopen(fullfile(here, 'sat.log'), 'w'); out = struct();
for sm = {'ratio', 'clip'}
    p.satmode = sm{1};
    x = zeros(18, 1); L = struct('dc', zeros(4, 1), 'I', zeros(4, 1));
    % 先把转向角置于指令对应的稳态值，排除转向过渡的影响
    [dc0, ~] = ws_kin('ik', vc, zeros(4, 1), p); x(7:10) = dc0;
    n = round(Tend / dt); lg = zeros(n / ni, 10); il = 0; u = zeros(8, 1); cntp = zeros(4, 1); wm = zeros(4, 1);
    for k = 0:n - 1
        if mod(k, ni) == 0
            cnt = floor(x(15:18) * p.cpr / (2 * pi));
            if k > 0, wm = (cnt - cntp) * 2 * pi / (p.cpr * p.Ti); end
            cntp = cnt;
            [u, L, inf] = ws_lower(L, vc, vc, x(7:10), wm, p);
            [~, aux] = ws_plant(x, u, w);
            il = il + 1; lg(il, :) = [k * dt, x(4:6)', aux(5:8)', inf.ks, max(abs(inf.wr))];
        end
        k1 = ws_plant(x, u, w); k2 = ws_plant(x + dt / 2 * k1, u, w);
        k3 = ws_plant(x + dt / 2 * k2, u, w); k4 = ws_plant(x + dt * k3, u, w);
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
    end
    ss = lg(:, 1) >= 2;                                   % 稳态段
    V = mean(lg(ss, 2:4));
    Rr = hypot(V(1), V(2)) / V(3);
    s = struct('vx', V(1), 'vy', V(2), 'wz', V(3), 'R_real', Rr, 'R_cmd', Rcmd, 'R_err_pct', 100 * (Rr - Rcmd) / Rcmd, ...
        'beta_deg', rad2deg(atan2(V(2), V(1))), 'ratio_wz_v', V(3) / hypot(V(1), V(2)), 'ratio_cmd', vc(3) / vc(1), ...
        'slip_rms', sqrt(mean(lg(ss, 5:8).^2, 'all')), 'slip_max', max(lg(ss, 5:8), [], 'all'), 'ks', mean(lg(ss, 9)), ...
        'speed_scale', hypot(V(1), V(2)) / vc(1));
    out.(sm{1}) = s; LG.(sm{1}) = lg(1:il, :);   % 列：t vx vy wz slip1..4 ks max|wr|
    msg = sprintf('%-5s: v=(%.3f, %.3f) m/s, ω=%.3f rad/s, 转弯半径 %.3f m（指令 %.3f, 误差 %+.1f%%）, 侧偏角 %.2f°, 滑移速度 RMS %.4f m/s, k=%.3f\n', ...
        sm{1}, V(1), V(2), V(3), Rr, Rcmd, s.R_err_pct, s.beta_deg, s.slip_rms, s.ks);
    fprintf('%s', msg); fprintf(fid, '%s', msg);
end
fclose(fid);
save(fullfile(here, 'sat.mat'), 'LG', 'out', 'vc');
f2 = fopen(fullfile(here, 'sat_stats.json'), 'w'); fprintf(f2, '%s', jsonencode(out, 'PrettyPrint', true)); fclose(f2);
