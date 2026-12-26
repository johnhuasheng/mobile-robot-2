%AMR_SIM3D  将 SolidWorks AMR 三维模型导入 MATLAB，按 ISMC 标称仿真结果驱动车体位姿与四轮转角，
%           生成“8”字轨迹三维回放（多时刻叠加快照图 + MP4 动画）
here = fileparts(mfilename('fullpath'));
cd(here);
A = amr_load();
S = load(fullfile(here, 'nominal.mat'));
r = S.ISMC;
t = r.t; q = r.q; qd = r.qd;
phi = cumtrapz(t, r.w);                         % 轮转角 = ∫ω dt
fprintf('body patches %d, wheel patches %d\n', numel(A.body), numel(A.wheel(1).mesh));

% ---------------- 1) 多时刻叠加快照 ----------------
fig = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1800 1000]);
ax = axes(fig, 'Position', [0 0 1 1]); hold(ax, 'on');
axis(ax, 'equal'); axis(ax, 'off');
% 地面与网格
gx = -1.65:0.3:1.65; gy = -1.05:0.3:1.05;
fill3(ax, [gx(1) gx(end) gx(end) gx(1)], [gy(1) gy(1) gy(end) gy(end)], -1e-3 * [1 1 1 1], ...
    [0.965 0.965 0.97], 'EdgeColor', 'none');
for x = gx, plot3(ax, [x x], gy([1 end]), [0 0], '-', 'Color', [0.84 0.84 0.86], 'LineWidth', 0.6); end
for y = gy, plot3(ax, gx([1 end]), [y y], [0 0], '-', 'Color', [0.84 0.84 0.86], 'LineWidth', 0.6); end
plot3(ax, qd(:, 1), qd(:, 2), 2e-3 * ones(size(t)), '--', 'Color', [0.15 0.15 0.15], 'LineWidth', 1.6);
plot3(ax, q(:, 1), q(:, 2), 3e-3 * ones(size(t)), '-', 'Color', [0.85 0.33 0.10], 'LineWidth', 2.2);
snapT = [0 3.4 7.6 12.4 16.6];
for ts = snapT
    k = find(t >= ts, 1);
    amr_draw(ax, A, q(k, :), phi(k, :), [], true);
end
view(ax, 148, 34);
camproj(ax, 'perspective');
lighting(ax, 'flat');
light(ax, 'Position', [0.5 0.3 3], 'Style', 'infinite', 'Color', 0.85 * [1 1 1]);
light(ax, 'Position', [-1 2 1.5], 'Style', 'infinite', 'Color', 0.30 * [1 1 1]);
camlight(ax, 'headlight'); hl = findobj(ax, 'Type', 'light'); set(hl(1), 'Color', 0.62 * [1 1 1]);
xlim(ax, [-1.7 1.7]); ylim(ax, [-1.1 1.1]); zlim(ax, [0 0.6]);
camva(ax, 7.2);
exportgraphics(ax, fullfile(here, 'amr_3d_snapshots.png'), 'Resolution', 300, 'BackgroundColor', 'w');
fprintf('snapshots saved\n');

% ---------------- 2) 单车近景（展示 STL 导入效果） ----------------
cla(ax); hold(ax, 'on');
fill3(ax, [-0.5 0.5 0.5 -0.5], [-0.4 -0.4 0.4 0.4], -1e-3 * [1 1 1 1], [0.96 0.96 0.965], 'EdgeColor', 'none');
amr_draw(ax, A, [0 0 0], [0 0 0 0], [], true);
view(ax, 142, 22); camproj(ax, 'perspective');
light(ax, 'Position', [0.5 0.3 3], 'Style', 'infinite', 'Color', 0.85 * [1 1 1]);
light(ax, 'Position', [-1 2 1.5], 'Style', 'infinite', 'Color', 0.30 * [1 1 1]);
camlight(ax, 'headlight'); hl = findobj(ax, 'Type', 'light'); set(hl(1), 'Color', 0.62 * [1 1 1]); axis(ax, 'equal', 'off'); camva(ax, 9);
exportgraphics(ax, fullfile(here, 'amr_3d_close.png'), 'Resolution', 250, 'BackgroundColor', 'w');

% ---------------- 3) MP4 动画（跟随视角） ----------------
if ~exist('makeVideo', 'var') || makeVideo
    fig2 = figure('Visible', 'off', 'Color', 'w', 'Units', 'pixels', 'Position', [0 0 1280 720]);
    ax2 = axes(fig2, 'Position', [0 0 1 1]); hold(ax2, 'on'); axis(ax2, 'equal', 'off');
    fill3(ax2, [gx(1) gx(end) gx(end) gx(1)], [gy(1) gy(1) gy(end) gy(end)], -1e-3 * [1 1 1 1], ...
        [0.965 0.965 0.97], 'EdgeColor', 'none');
    for x = gx, plot3(ax2, [x x], gy([1 end]), [0 0], '-', 'Color', [0.84 0.84 0.86]); end
    for y = gy, plot3(ax2, gx([1 end]), [y y], [0 0], '-', 'Color', [0.84 0.84 0.86]); end
    plot3(ax2, qd(:, 1), qd(:, 2), 2e-3 * ones(size(t)), '--', 'Color', [0.2 0.2 0.2], 'LineWidth', 1.2);
    trail = plot3(ax2, nan, nan, nan, '-', 'Color', [0.85 0.33 0.10], 'LineWidth', 2);
    hh = amr_draw(ax2, A, q(1, :), phi(1, :), [], true);
    view(ax2, 148, 30); camproj(ax2, 'perspective');
    light(ax2, 'Position', [0.5 0.3 3], 'Style', 'infinite', 'Color', 0.85 * [1 1 1]);
    light(ax2, 'Position', [-1 2 1.5], 'Style', 'infinite', 'Color', 0.30 * [1 1 1]);
    camlight(ax2, 'headlight'); hl = findobj(ax2, 'Type', 'light'); set(hl(1), 'Color', 0.62 * [1 1 1]);
    xlim(ax2, [-1.7 1.7]); ylim(ax2, [-1.1 1.1]); zlim(ax2, [0 0.6]); camva(ax2, 7.5);
    ttl = text(ax2, 0.02, 0.95, '', 'Units', 'normalized', 'FontSize', 16, 'FontName', 'Microsoft YaHei');
    vw = VideoWriter(fullfile(here, 'amr_3d_ISMC.mp4'), 'MPEG-4');
    vw.FrameRate = 25; vw.Quality = 92;
    open(vw);
    for k = 1:4:numel(t)
        amr_draw(ax2, A, q(k, :), phi(k, :), hh, true);
        set(trail, 'XData', q(1:k, 1), 'YData', q(1:k, 2), 'ZData', 3e-3 * ones(k, 1));
        ttl.String = sprintf('ISMC  t = %5.2f s   e_p = %4.1f mm', t(k), 1000 * hypot(qd(k, 1) - q(k, 1), qd(k, 2) - q(k, 2)));
        writeVideo(vw, getframe(fig2));
    end
    close(vw);
    fprintf('video saved\n');
end
