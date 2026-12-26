function [q, mode] = ws_ref(t, p)
%WS_REF  多模式巡检参考轨迹（车体中心位姿 q=[X Y θ]，分段解析式，各段衔接处 C2 连续）
%   段落：静止→加速→阿克曼 S 弯→直行→蟹行换道→减速停车→原地自旋 +90°→停留（拍摄）
%         →自旋 −90°→加速→反相转向掉头→减速停车
%   mode：0 静止 1 直行 2 阿克曼 3 蟹行 4 自旋 5 反相
%   σ7 为七次平滑函数（端点 1~3 阶导数为零），Σ7 为其积分
if nargin < 2, p = ws_params(); end
v = p.vref; a = p.a; h = 1.2; D = 1.0; c = 10 * v; H = 2.6;
s7 = @(u) 35*u.^4 - 84*u.^5 + 70*u.^6 - 20*u.^7;
S7 = @(u) 7*u.^5 - 14*u.^6 + 10*u.^7 - 2.5*u.^8;
T = [0 1 3 10 12 17 19 22 24 27 29 39 41 43];
% 各段起点位姿（按段终点递推，保证位置连续）
persistent P0 key
k0 = [v a h D c H];
if isempty(P0) || ~isequal(key, k0)
    key = k0;
    P0 = zeros(numel(T), 3);
    for s = 1:numel(T) - 1
        P0(s + 1, :) = seg(s, T(s + 1) - T(s), P0(s, :), true);
    end
end
t = min(max(t, 0), T(end));
s = find(t >= T(1:end - 1), 1, 'last');
[q, mode] = seg(s, t - T(s), P0(s, :), false);

    function [q, md] = seg(s, tl, q0, isEnd)
        Ts = T(s + 1) - T(s); u = tl / Ts; x0 = q0(1); y0 = q0(2); th0 = q0(3);
        switch s
            case 1, q = q0; md = 0;                                          % 静止
            case 2, q = [x0 + v*Ts*S7(u), y0, 0]; md = 1;                     % 加速
            case 3                                                           % 阿克曼 S 弯：后轴中点沿路径
                xr = x0 - a + v*tl; yr = y0 + h*s7(u);
                th = atan(h*ds7(u)/Ts / v);
                q = [xr + a*cos(th), yr + a*sin(th), th]; md = 2;
            case 4, q = [x0 + v*tl, y0, 0]; md = 1;                           % 直行
            case 5, q = [x0 + v*tl, y0 - D*s7(u), 0]; md = 3;                 % 蟹行换道
            case 6, q = [x0 + v*Ts*(u - S7(u)), y0, 0]; md = 1;               % 减速
            case 7, q = [x0, y0, th0 + pi/2*s7(u)]; md = 4;                   % 自旋 +90°
            case 8, q = q0; md = 0;                                          % 停留拍摄
            case 9, q = [x0, y0, th0 - pi/2*s7(u)]; md = 4;                   % 自旋 −90°
            case 10, q = [x0 + v*Ts*S7(u), y0, 0]; md = 1;                    % 加速
            case 11                                                          % 反相转向掉头（五次 Bézier）
                B = [0 0; c/5 0; 2*c/5 0; 2*c/5 H; c/5 H; 0 H];
                [P, dP] = bez5(B, u);
                q = [x0 + P(1), y0 + P(2), atan2(dP(2), dP(1))]; md = 5;
                if isEnd, q(3) = pi; end
            case 12, q = [x0 - v*Ts*(u - S7(u)), y0, pi]; md = 1;             % 减速
            otherwise, q = q0; md = 0;
        end
    end
end

function d = ds7(u)
d = 140*u.^3 - 420*u.^4 + 420*u.^5 - 140*u.^6;
end

function [P, dP] = bez5(B, u)
c = [1 5 10 10 5 1];
w = c .* u.^(0:5) .* (1 - u).^(5:-1:0);
P = w * B;
c4 = [1 4 6 4 1];
w4 = c4 .* u.^(0:4) .* (1 - u).^(4:-1:0);
dP = 5 * w4 * diff(B);
end
