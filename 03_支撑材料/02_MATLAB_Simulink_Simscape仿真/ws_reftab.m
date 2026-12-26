function [QD, DQD, DDQD, VD, MD] = ws_reftab(tg, p)
%WS_REFTAB  参考轨迹表：在时间网格 tg 上取 ws_ref 解析值，一、二阶导数由解析式中心差分得到（逐列）
%   QD 位姿、DQD 速度、DDQD 加速度（世界系），VD 参考车体速度，MD 运动模式
n = numel(tg); QD = zeros(n, 3); DQD = QD; DDQD = QD; VD = QD; MD = zeros(n, 1);
h1 = 1e-4; h2 = 1e-3;
for i = 1:n
    t = tg(i);
    [q0, MD(i)] = ws_ref(t, p);
    qp = ws_ref(t + h1, p); qm = ws_ref(t - h1, p);
    q2p = ws_ref(t + h2, p); q2m = ws_ref(t - h2, p);
    dq = (qp - qm) / (2 * h1); dq(3) = wrapToPi(qp(3) - qm(3)) / (2 * h1);
    ddq = (q2p - 2 * q0 + q2m) / h2^2;
    ddq(3) = (wrapToPi(q2p(3) - q0(3)) - wrapToPi(q0(3) - q2m(3))) / h2^2;
    QD(i, :) = q0; DQD(i, :) = dq; DDQD(i, :) = ddq;
    VD(i, :) = (Rot(q0(3))' * dq(:))';
end
end


function R = Rot(th)
c = cos(th); s = sin(th);
R = [c -s 0; s c 0; 0 0 1];
end
