function h = amr_draw(ax, A, q, phi, h, showPayload)
%AMR_DRAW  在位姿 q=[x y θ]、轮转角 phi(4) 处绘制/更新 AMR 三维模型
%   首次调用 h=[] 时创建 patch 并返回句柄；之后传入 h 仅更新顶点（用于动画）
if nargin < 6, showPayload = true; end
c = cos(q(3)); s = sin(q(3));
Rw = [c -s 0; s c 0; 0 0 1];
T = @(V) V * Rw' + [q(1) q(2) 0];
parts = {};
for k = 1:numel(A.body), parts{end+1} = {A.body(k).V, A.body(k)}; end %#ok<AGROW>
if showPayload
    for k = 1:numel(A.payload), parts{end+1} = {A.payload(k).V, A.payload(k)}; end %#ok<AGROW>
end
for i = 1:4
    ci = A.wheel(i).c;
    % 绕车体 y 轴（轮轴）转动 phi：正转对应车轮向前滚动
    cp = cos(phi(i)); sp = sin(phi(i));
    Ry = [cp 0 sp; 0 1 0; -sp 0 cp];
    for k = 1:numel(A.wheel(i).mesh)
        m = A.wheel(i).mesh(k);
        parts{end+1} = {(m.V - ci) * Ry' + ci, m}; %#ok<AGROW>
    end
end
create = isempty(h);
if create, h = gobjects(numel(parts), 1); end
for k = 1:numel(parts)
    V = T(parts{k}{1});
    if create
        m = parts{k}{2};
        h(k) = patch(ax, 'Vertices', V, 'Faces', m.F, 'FaceColor', m.C, 'EdgeColor', 'none', ...
            'FaceLighting', 'flat', 'AmbientStrength', 0.45, 'DiffuseStrength', 0.75, ...
            'SpecularStrength', 0.15, 'SpecularExponent', 18, 'BackFaceLighting', 'lit');
    else
        h(k).Vertices = V;
    end
end
end
