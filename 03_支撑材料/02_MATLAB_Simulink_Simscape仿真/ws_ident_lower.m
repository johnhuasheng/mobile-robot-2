function R = ws_ident_lower(doSave)
%WS_IDENT_LOWER  下层闭环（逆运动学 + 转向-驱动协调 + 轮速 PI）阶跃辨识，得到 MPC/反步法预测模型的等效时间常数 τv
%   对车体速度指令 vx、vy、ωz 分别施加阶跃，记录实际车体速度，按一阶惯性 63.2% 法辨识（扣除 1 个上层周期的零阶保持延迟）
if nargin < 1, doSave = true; end
cfg = ws_cfg('nominal'); p = cfg.p; w = cfg.w; w(8:11) = p.r;
dt = p.dt; ni = round(p.Ti / dt);
cases = {[0.5 0 0], [0 0.5 0], [0 0 1.0]};
names = {'vx', 'vy', 'wz'};
R = struct();
for c = 1:3
    vstep = cases{c}(:);
    x = zeros(18, 1);
    L.dc = zeros(4, 1); L.I = zeros(4, 1);
    % 预先把车轮转到目标方向（与正常运行时的零速预转向一致）
    [L.dc, ~] = ws_kin('ik', vstep, zeros(4, 1), p);
    x(7:10) = L.dc;
    cntp = zeros(4, 1); wm = zeros(4, 1); u = zeros(8, 1);
    Tn = 1.5; n = round(Tn / dt); tl = zeros(n / ni, 1); vl = zeros(n / ni, 1); il = 0;
    for k = 0:n - 1
        t = k * dt;
        if mod(k, ni) == 0
            cnt = floor(x(15:18) * p.cpr / (2 * pi));
            if k > 0, wm = (cnt - cntp) * 2 * pi / (p.cpr * p.Ti); end
            cntp = cnt;
            vc = vstep * (t >= 0.1);
            [u, L] = ws_lower(L, vc, vstep, x(7:10), wm, p);
            il = il + 1; tl(il) = t; vl(il) = x(3 + c);
        end
        we = w; we(5:7) = 0;
        k1 = ws_plant(x, u, we); k2 = ws_plant(x + dt / 2 * k1, u, we);
        k3 = ws_plant(x + dt / 2 * k2, u, we); k4 = ws_plant(x + dt * k3, u, we);
        x = x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4);
    end
    yss = mean(vl(tl > 1.2)); y63 = 0.632 * yss;
    i63 = find(vl >= y63, 1);
    t63 = interp1(vl(i63 - 1:i63), tl(i63 - 1:i63), y63) - 0.1;
    R.(names{c}) = struct('tau', t63, 'yss', yss, 'ratio', yss / vstep(c), 't', tl, 'v', vl);
    fprintf('%s: tau = %.3f s, steady/command = %.4f\n', names{c}, t63, yss / vstep(c));
end
R.tau_v = mean([R.vx.tau, R.vy.tau, R.wz.tau]) + p.To / 2;   % 叠加上层零阶保持的平均延迟 Ts/2
fprintf('tau_v (含 ZOH 半周期) = %.3f s\n', R.tau_v);
if doSave
    here = fileparts(mfilename('fullpath'));
    save(fullfile(here, 'ident_lower.mat'), 'R');
    fid = fopen(fullfile(here, 'ident_lower.log'), 'w');
    fprintf(fid, 'vx tau %.4f s, vy tau %.4f s, wz tau %.4f s, tau_v %.4f s\n', R.vx.tau, R.vy.tau, R.wz.tau, R.tau_v);
    fclose(fid);
end
end
