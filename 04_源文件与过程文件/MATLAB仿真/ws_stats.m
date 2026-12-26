function S = ws_stats(Lg, tw)
%WS_STATS  跟踪性能指标（统计区间 t ≥ 3 s，排除初始纠偏段；收敛时间单独统计）
%   ep 位置误差 = hypot(ex, ey)，eth 航向误差
%   tw：湿滑段起始时刻（蒙特卡洛工况随机），缺省 30.5 s
if nargin < 2, tw = 30.5; end
t = Lg.t; ep = 1000 * hypot(Lg.e(:, 1), Lg.e(:, 2)); eth = rad2deg(abs(Lg.e(:, 3)));
k = t >= 3;
S.rms_p = sqrt(mean(ep(k).^2)); S.max_p = max(ep(k));
S.rms_th = sqrt(mean(eth(k).^2)); S.max_th = max(eth(k));
% 收敛时间：位置误差进入并保持在 20 mm 带内（持续 1 s）的时刻
band = ep < 20; S.t_conv = NaN;
dtl = t(2) - t(1); nh = round(1 / dtl);
for i = 1:numel(t) - nh
    if all(band(i:i + nh)), S.t_conv = t(i); break; end
end
seg = @(a, b) t >= a & t <= b;
S.max_p_slope = max(ep(seg(4, 10)));       % 侧坡横向力段
S.max_p_crab = max(ep(seg(12, 17)));       % 蟹行换道段
S.max_p_spin = max(ep(seg(19, 27)));       % 自旋段
S.max_th_spin = max(eth(seg(19, 27)));
S.max_p_wet = max(ep(seg(tw, tw + 6)));     % 湿滑段（掉头）
S.max_ks = max(Lg.ks);
S.max_T = max(abs(Lg.T(:)));
S.max_w = max(abs(Lg.w(:)));
S.max_dd = max(max(abs(diff(Lg.d)))) / dtl;  % 最大转向角速度 rad/s
end
