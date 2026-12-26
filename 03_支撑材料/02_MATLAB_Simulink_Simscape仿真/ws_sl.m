function varargout = ws_sl(op, varargin)
%WS_SL  Simulink 模型 ws_closedloop.slx 中各 MATLAB Function 模块调用的算法核心（extrinsic）
%   与脚本版 ws_sim.m 使用同一组函数（ws_ref/ws_mpc/ws_bs/ws_lower/ws_kin/ws_plant），
%   仅把逐步循环拆成按采样周期触发的模块：
%     'init'  (cfg, ctrl)          初始化：参考轨迹表、ESO、下位机状态、随机数流
%     'ref'   (t)          -> [qd(3); vd(3); mode]
%     'dist'  (t)          -> we(20)       实际参数与扰动向量（侧向力、横摆力矩、路面附着）
%     'loc'   (t, x)       -> y(3)         定位测量（位姿 + 噪声），20 Hz
%     'eso'   (y, vm)      -> [q̂(3); d̂(3)] 离散 ESO：校正后输出，再用 vm 做一步预测，20 Hz
%     'ctrl'  (t, qh, dh, vm) -> vc(3)     上层轨迹跟踪控制器（MPC-ESO / MPC / BS），20 Hz
%     'enc'   (x)          -> [cnt(4); dm(4)] 编码器计数与转角反馈（含噪声），100 Hz
%     'lower' (t, vc, cnt, dm) -> [u(8); vm(3); wr(4); ks]  下位机，100 Hz
persistent S
switch op
    case 'init'
        [cfg, ctrl] = varargin{1:2};
        p = cfg.p;
        S = struct('cfg', cfg, 'p', p, 'ctrl', ctrl);
        S.tg = (0:p.Ti:p.Tf + p.N * p.To + 1)';
        [S.QD, S.DQD, S.DDQD, S.VD, S.MD] = ws_reftab(S.tg, p);
        S.rs = RandStream('mt19937ar', 'Seed', 2000 + cfg.seed);
        S.z = []; lam = exp(-p.wo * p.To); S.l1 = 1 - lam^2; S.l2 = (1 - lam)^2 / p.To;
        S.vc = zeros(3, 1); S.Uws = [];
        S.L = struct('dc', zeros(4, 1), 'I', zeros(4, 1)); S.cnt_prev = []; S.wm = zeros(4, 1);
        varargout = {};
    case 'ref'
        ig = gi(S, varargin{1});
        varargout{1} = [S.QD(ig, :)'; S.VD(ig, :)'; S.MD(ig)];
    case 'dist'
        t = varargin{1}; we = S.cfg.w;
        we(3) = S.cfg.mu(t); we(5:7) = S.cfg.Fe(t);
        varargout{1} = we(:);
    case 'loc'
        x = varargin{2}; p = S.p;
        varargout{1} = x(1:3) + [p.sig_xy; p.sig_xy; p.sig_th] .* randn(S.rs, 3, 1);
    case 'eso'
        [y, vm] = varargin{1:2}; p = S.p;
        if isempty(S.z), S.z = [y(:); zeros(3, 1)]; end
        ey = y(:) - S.z(1:3); ey(3) = wrapToPi(ey(3));
        S.z(1:3) = S.z(1:3) + S.l1 * ey; S.z(4:6) = S.z(4:6) + S.l2 * ey;
        S.z(3) = wrapToPi(S.z(3));
        out = S.z;
        S.z(1:3) = S.z(1:3) + p.To * (Rot(S.z(3)) * vm(:) + S.z(4:6));
        varargout{1} = out;
    case 'ctrl'
        [t, qh, dh, vm] = varargin{1:4}; p = S.p;
        ig = gi(S, t);
        idx = ig + (0:p.N - 1) * round(p.To / p.Ti);
        switch S.ctrl
            case {'MPC-ESO', 'MPC'}
                thd = S.QD(idx(1), 3);
                e0 = Rot(thd)' * (qh(:) - S.QD(idx(1), :)'); e0(3) = wrapToPi(qh(3) - thd);
                DB = zeros(3, p.N);
                if strcmp(S.ctrl, 'MPC-ESO')
                    for j = 1:p.N, DB(:, j) = Rot(S.QD(idx(j), 3))' * dh(:); end
                end
                if ~isempty(S.Uws), U0 = [S.Uws(4:end); S.Uws(end - 2:end)]; else, U0 = []; end
                [S.vc, S.Uws] = ws_mpc(e0, vm(:), S.vc, S.VD(idx, :)', DB, p, U0);
            case 'BS'
                ub = ws_bs(qh(:), vm(:), S.QD(ig, :), S.DQD(ig, :), S.DDQD(ig, :), p);
                umax = [p.vmax; p.vmax; p.wzmax]; dmx = [p.amax; p.amax; p.alpmax] * p.To;
                S.vc = min(max(min(max(ub, S.vc - dmx), S.vc + dmx), -umax), umax);
        end
        varargout{1} = S.vc;
    case 'enc'
        x = varargin{1}; p = S.p;
        cnt = floor(x(15:18) * p.cpr / (2 * pi));
        dm = x(7:10) + p.sig_d * randn(S.rs, 4, 1);
        varargout{1} = [cnt(:); dm(:)];
    case 'lower'
        [t, vc, cnt, dm] = varargin{1:4}; p = S.p;
        if ~isempty(S.cnt_prev), S.wm = (cnt(:) - S.cnt_prev) * 2 * pi / (p.cpr * p.Ti); end
        S.cnt_prev = cnt(:);
        vm = ws_kin('fk', S.wm, dm, p);
        ip = min(gi(S, t) + round(0.5 / p.Ti), numel(S.tg));
        [u, S.L, inf] = ws_lower(S.L, vc(:), S.VD(ip, :)', dm(:), S.wm, p);
        varargout{1} = [u(:); vm(:); inf.wr(:); inf.ks];
end
end

function ig = gi(S, t)
ig = min(round(t / S.p.Ti) + 1, numel(S.tg));
end

function R = Rot(th)
c = cos(th); s = sin(th);
R = [c -s 0; s c 0; 0 0 1];
end
