%RUN_REPLAY  三维回放：STL 模型 + 标称工况 MPC-ESO 仿真位姿/转向角/轮转角
%   (1) 多时刻叠加快照图 ../figures/fig_replay.png：(a) 阿克曼 S 弯 (b) 蟹行换道 (c) 原地自旋 (d) 反相转向掉头
%   (2) 跟随视角 MP4 动画 replay.mp4（25 fps，与仿真时间 1:1）
%   渲染：gouraud 光照 + 头灯（camlight headlight），不使用 material dull
here = fileparts(mfilename('fullpath')); cd(here);
A = ws_load3d();
S = load(fullfile(here, 'nominal.mat'), 'Res');
L = S.Res.MPC_ESO;
t = L.t; q = L.q; d = L.d; w = L.w; qd = L.qd;
phi = cumtrapz(t, w);                                    % 车轮转角 = 轮速积分
at = @(tt) find(t >= tt - 1e-9, 1);
fprintf('mesh: body %d colors, faces total %d\n', numel(A.body), sum(arrayfun(@(m) size(m.F, 1), A.body)));

%% ===================== (1) 快照叠加图 =====================
P = struct('ttl', {'(a) 阿克曼S弯', '(b) 蟹行换道', '(c) 原地自旋', '(d) 反相转向掉头'}, ...
    'ts', {[3 5.33 7.67 10], [12 13.67 15.33 17], [19 20.5 22], [29 31.5 34 36.5 39]}, ...
    'tr', {[2.5 10.5], [11.5 17.5], [18 23], [28.5 39.5]}, 'az', {-35, -35, -35, -55}, 'el', {38, 38, 40, 42});
fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'centimeters', 'Position', [1 1 16.6 12], 'Renderer', 'opengl');
pos = [0.00 0.50 0.50 0.50; 0.50 0.50 0.50 0.50; 0.00 0.00 0.50 0.50; 0.50 0.00 0.50 0.50];
for j = 1:4
    ax = axes(fig, 'Position', pos(j, :)); hold(ax, 'on');
    k = t >= P(j).tr(1) & t <= P(j).tr(2);
    xr = [min([q(k, 1); qd(k, 1)]) - 0.8, max([q(k, 1); qd(k, 1)]) + 0.8];
    yr = [min([q(k, 2); qd(k, 2)]) - 0.8, max([q(k, 2); qd(k, 2)]) + 0.8];
    ground(ax, xr, yr);
    plot3(ax, qd(k, 1), qd(k, 2), 0.004 + 0 * qd(k, 1), '--', 'Color', [0.35 0.35 0.35], 'LineWidth', 1.0);
    plot3(ax, q(k, 1), q(k, 2), 0.006 + 0 * q(k, 1), '-', 'Color', [0.8 0.1 0.1], 'LineWidth', 1.0);
    n = numel(P(j).ts);
    for i = 1:n
        ii = at(P(j).ts(i));
        al = 1;
        if j == 3 && i < n, al = 0.35; end               % 自旋各时刻重叠，前两个时刻半透明
        ws_draw3d(ax, A, q(ii, :), d(ii, :), phi(ii, :), [], al);
        if j ~= 3 || i == n
            lbl = sprintf('%.1f s', t(ii));
            if j == 3, lbl = sprintf('%.0f~%.0f s', P(j).ts(1), P(j).ts(end)); end
            text(ax, q(ii, 1), q(ii, 2), 1.25, lbl, 'FontName', 'Times New Roman', 'FontSize', 11, ...
                'HorizontalAlignment', 'center');
        end
    end
    axis(ax, 'equal'); axis(ax, 'off');
    xlim(ax, xr); ylim(ax, yr); zlim(ax, [0 1.4]);
    view(ax, P(j).az, P(j).el); camproj(ax, 'orthographic');
    lighting(ax, 'gouraud'); camlight(ax, 'headlight'); light(ax, 'Position', [0.3 -0.5 1], 'Style', 'infinite');
    title(ax, P(j).ttl, 'FontName', 'SimSun', 'FontSize', 12, 'FontWeight', 'normal', 'Units', 'normalized', ...
        'Position', [0.5 0.92 0]);
end
exportgraphics(fig, fullfile(here, '..', 'figures', 'fig_replay.png'), 'Resolution', 400, 'BackgroundColor', 'white');
close(fig);
fprintf('saved fig_replay.png\n');

%% ===================== (2) MP4 动画 =====================
fps = 25; tv = (0:1 / fps:t(end))';
fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1280 720], 'Renderer', 'opengl');
ax = axes(fig, 'Position', [0 0 1 1]); hold(ax, 'on');
xr = [min(qd(:, 1)) - 2, max(qd(:, 1)) + 2]; yr = [min(qd(:, 2)) - 2, max(qd(:, 2)) + 2];
ground(ax, xr, yr);
plot3(ax, qd(:, 1), qd(:, 2), 0.004 + 0 * qd(:, 1), '--', 'Color', [0.4 0.4 0.4], 'LineWidth', 1.2);
tr = plot3(ax, nan, nan, nan, '-', 'Color', [0.85 0.1 0.1], 'LineWidth', 2);
axis(ax, 'equal'); axis(ax, 'off'); axis(ax, 'vis3d');
lighting(ax, 'gouraud');
h = ws_draw3d(ax, A, q(1, :), d(1, :), phi(1, :), []);
camproj(ax, 'perspective'); camva(ax, 24);
hl = camlight(ax, 'headlight'); light(ax, 'Position', [0.3 -0.5 1], 'Style', 'infinite');
modeName = {'静止', '直行', '阿克曼转向', '蟹行', '原地自旋', '反相转向'};
hud = annotation(fig, 'textbox', [0.015 0.86 0.6 0.12], 'String', '', 'FontName', 'Microsoft YaHei', ...
    'FontSize', 15, 'EdgeColor', 'none', 'BackgroundColor', 'none');
vw = VideoWriter(fullfile(here, 'replay.mp4'), 'MPEG-4'); vw.FrameRate = fps; vw.Quality = 92;
open(vw);
dirv = [cosd(-40 + 180) * cosd(28), sind(-40 + 180) * cosd(28), sind(28)];   % 相机方位（世界系固定）
for f = 1:numel(tv)
    ii = min(at(tv(f)), numel(t));
    h = ws_draw3d(ax, A, q(ii, :), d(ii, :), phi(ii, :), h);
    set(tr, 'XData', q(1:ii, 1), 'YData', q(1:ii, 2), 'ZData', 0.006 + 0 * q(1:ii, 1));
    tg = [q(ii, 1), q(ii, 2), 0.35];
    camtarget(ax, tg); campos(ax, tg + 6.5 * dirv); camup(ax, [0 0 1]);
    camlight(hl, 'headlight');
    e = 1000 * hypot(L.e(ii, 1), L.e(ii, 2));
    hud.String = sprintf('t = %5.2f s    模式：%s\nv_x = %5.2f m/s   v_y = %5.2f m/s   ω = %5.2f rad/s   位置误差 %4.1f mm', ...
        t(ii), modeName{L.mode(ii) + 1}, L.v(ii, 1), L.v(ii, 2), L.v(ii, 3), e);
    fr = getframe(fig);
    writeVideo(vw, fr.cdata(1:720, 1:1280, :));
end
close(vw); close(fig);
fprintf('saved replay.mp4 (%d frames, %d fps)\n', numel(tv), fps);

function ground(ax, xr, yr)
xr = [floor(xr(1)), ceil(xr(2))]; yr = [floor(yr(1)), ceil(yr(2))];
patch(ax, [xr(1) xr(2) xr(2) xr(1)], [yr(1) yr(1) yr(2) yr(2)], [0 0 0 0], [0.95 0.95 0.94], ...
    'EdgeColor', 'none', 'FaceLighting', 'none');
for x = xr(1):0.5:xr(2), plot3(ax, [x x], yr, [0.001 0.001], '-', 'Color', [0.85 0.85 0.85], 'LineWidth', 0.4); end
for y = yr(1):0.5:yr(2), plot3(ax, xr, [y y], [0.001 0.001], '-', 'Color', [0.85 0.85 0.85], 'LineWidth', 0.4); end
end
