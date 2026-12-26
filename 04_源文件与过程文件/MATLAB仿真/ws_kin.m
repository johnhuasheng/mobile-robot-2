function varargout = ws_kin(op, varargin)
%WS_KIN  4WS 运动学
%   W = ws_kin('J', p)                         8×3 运动学矩阵：轮心速度 [vix; viy] = J_i·[vx; vy; wz]
%   [dc, wr] = ws_kin('ik', v, dcur, p, vpre, dm)  逆运动学：车体速度 -> 转向角指令 δ 与轮速 ω
%       含转角翻转优化、低速（< vth）保持/按预瞄速度预转向；轮速为期望轮心速度在实测车轮方向 dm 上的投影
%   v = ws_kin('fk', w, d, p, r)              正运动学：轮速与转角 -> 车体速度（最小二乘，J 的伪逆）
switch op
    case 'J'
        p = varargin{1};
        varargout{1} = Jmat(p);
    case 'ik'
        [v, dcur, p] = varargin{1:3};
        vpre = []; dm = dcur;
        if numel(varargin) >= 4, vpre = varargin{4}; end
        if numel(varargin) >= 5, dm = varargin{5}; end
        dc = dcur(:); wr = zeros(4, 1);
        for i = 1:4
            vi = [v(1) - v(3) * p.xy(i, 2); v(2) + v(3) * p.xy(i, 1)];
            sp = hypot(vi(1), vi(2));
            if sp > p.vth
                dt = atan2(vi(2), vi(1));
            elseif ~isempty(vpre)                     % 零速：按预瞄速度预先转向
                vp = [vpre(1) - vpre(3) * p.xy(i, 2); vpre(2) + vpre(3) * p.xy(i, 1)];
                if hypot(vp(1), vp(2)) > p.vth, dt = atan2(vp(2), vp(1)); else, dt = dcur(i); end
            else
                dt = dcur(i);
            end
            % 转角翻转优化：δ 与 δ±π 中取 |δ|≤δmax 且离当前转角最近者，轮速相应反号
            cand = [dt, dt - pi, dt + pi]; sg = [1, -1, -1];
            ok = abs(cand) <= p.dmax + 1e-9;
            cost = abs(wrapToPi(cand - dcur(i))) + 1e3 * ~ok;
            [~, j] = min(cost);
            dc(i) = cand(j);
            % 轮速取期望轮心速度在实际车轮方向上的投影（自然实现转角未到位时的余弦衰减）
            wr(i) = (vi(1) * cos(dm(i)) + vi(2) * sin(dm(i))) / p.r;
        end
        varargout = {dc, wr};
    case 'fk'
        [w, d, p] = varargin{1:3};
        r = p.r;
        if numel(varargin) >= 4, r = varargin{4}; end
        u = r .* w(:);
        wv = reshape([u .* cos(d(:)), u .* sin(d(:))]', [], 1);
        J = Jmat(p);
        varargout{1} = (J' * J) \ (J' * wv);
end
end

function J = Jmat(p)
J = zeros(8, 3);
for i = 1:4
    J(2*i - 1, :) = [1 0 -p.xy(i, 2)];
    J(2*i, :) = [0 1 p.xy(i, 1)];
end
end
