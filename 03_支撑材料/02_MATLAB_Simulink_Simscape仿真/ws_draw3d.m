function h = ws_draw3d(ax, A, q, d, phi, h, alpha)
%WS_DRAW3D  在位姿 q=[x y θ]、转向角 d(4)、车轮转角 phi(4) 处绘制/更新 4WS 机器人三维模型
%   首次调用 h=[] 时创建 patch 并返回句柄；之后传入 h 只更新顶点（用于动画）
%   alpha：面透明度（快照叠加图中用于区分时刻），缺省 1
if nargin < 7, alpha = 1; end
c = cos(q(3)); s = sin(q(3));
Rw = [c -s 0; s c 0; 0 0 1];
T = @(V) V * Rw' + [q(1) q(2) 0];
parts = {};
for k = 1:numel(A.body), parts{end+1} = {A.body(k).V, A.body(k)}; end %#ok<AGROW>
for i = 1:4
    ci = A.c(i, :);
    cd = cos(d(i)); sd = sin(d(i));
    Rz = [cd -sd 0; sd cd 0; 0 0 1];                    % 绕主销（竖直轴）转向
    cp = cos(phi(i)); sp = sin(phi(i));
    Ry = [cp 0 sp; 0 1 0; -sp 0 cp];                    % 绕轮轴（车体 y 轴）滚动，正转向前
    for k = 1:numel(A.steer(i).mesh)
        m = A.steer(i).mesh(k);
        parts{end+1} = {(m.V - ci) * Rz' + ci, m}; %#ok<AGROW>
    end
    for k = 1:numel(A.wheel(i).mesh)
        m = A.wheel(i).mesh(k);
        parts{end+1} = {(m.V - ci) * Ry' * Rz' + ci, m}; %#ok<AGROW>
    end
end
create = isempty(h);
if create, h = gobjects(numel(parts), 1); end
for k = 1:numel(parts)
    V = T(parts{k}{1});
    if create
        m = parts{k}{2};
        h(k) = patch(ax, 'Vertices', V, 'Faces', m.F, 'FaceColor', m.C, 'EdgeColor', 'none', ...
            'FaceAlpha', alpha, 'FaceLighting', 'gouraud', 'AmbientStrength', 0.5, 'DiffuseStrength', 0.7, ...
            'SpecularStrength', 0.2, 'SpecularExponent', 15, 'BackFaceLighting', 'lit');
    else
        h(k).Vertices = V;
    end
end
end
