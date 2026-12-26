function A = ws_load3d(stlDir)
%WS_LOAD3D  读取 SolidWorks 导出的 STL 与装配清单 manifest.json，组装为 4WS 机器人三维回放模型
%   （在启动包 amr_load.m 的基础上改写：增加转向组 steer_i 绕主销转动、车轮组 wheel_i 转向+滚动）
%   坐标约定：装配系 (X 前, Y 上, Z 右, mm) -> 车体系 (x 前, y 左, z 上, m)
%   A.body      : 静止部件（按颜色合并）{V, F, C}
%   A.steer(i)  : 第 i 个转向组（U 形叉架、主销、大齿轮），绕过轮心的竖直主销转 δ_i
%   A.wheel(i)  : 第 i 个车轮组（轮胎、轮毂电机、端盖），先绕轮轴滚动 φ_i 再随转向组转 δ_i
%   A.c(i,:)    : 主销/轮心位置（车体系 m）；轮号 1 左前 2 右前 3 左后 4 右后
if nargin < 1
    stlDir = fullfile(fileparts(mfilename('fullpath')), '..', 'SolidWorks模型', 'STL');
end
txt = fileread(fullfile(stlDir, 'manifest.json'));
man = jsondecode(txt);
% jsondecode 会把中文键名改写成合法字段名，颜色表与转轴表直接用正则从原文解析
tok = regexp(txt, '"([^"]+)":\s*\[\s*([-\d.eE]+),\s*([-\d.eE]+),\s*([-\d.eE]+)\s*\]', 'tokens');
colmap = containers.Map();
for k = 1:numel(tok), colmap(tok{k}{1}) = str2double(tok{k}(2:4)); end
M = [1 0 0; 0 0 -1; 0 1 0];          % 装配系 -> 车体系
cache = containers.Map();
groups = struct();
items = man.items;
if ~iscell(items), items = num2cell(items); end
for k = 1:numel(items)
    it = items{k};
    if ~cache.isKey(it.part)
        f = fullfile(stlDir, [it.part '.stl']);
        if ~exist(f, 'file'), f = fullfile(stlDir, [it.part '.STL']); end
        tr = stlread(f);
        cache(it.part) = {tr.Points, tr.ConnectivityList};
    end
    g = cache(it.part);
    V = (it.R * g{1}' + it.t(:))';        % 装配系 mm（jsondecode：R 第 i 行 = R[i]）
    key = it.group;
    if ~isfield(groups, key), groups.(key) = {}; end
    col = colmap(it.part);
    if max(col) > 1, col = col / 255; end
    groups.(key){end+1} = struct('V', V, 'F', g{2}, 'C', col(:)');
end
A.body = merge_by_color(groups, {'body'}, M);
for i = 1:4
    A.steer(i).mesh = merge_by_color(groups, {sprintf('steer%d', i)}, M);
    A.wheel(i).mesh = merge_by_color(groups, {sprintf('wheel%d', i)}, M);
    pv = man.pivots.(sprintf('x%d', i));
    A.c(i, :) = (M * pv(:))' / 1000;
end
A.a = man.a / 1000; A.b = man.b / 1000; A.r = man.r / 1000;
end

function S = merge_by_color(groups, keys, M)
S = struct('V', {}, 'F', {}, 'C', {});
for k = 1:numel(keys)
    if ~isfield(groups, keys{k}), continue; end
    for j = 1:numel(groups.(keys{k}))
        e = groups.(keys{k}){j};
        V = (M * e.V')' / 1000;
        idx = find(arrayfun(@(s) isequal(s.C, e.C), S), 1);
        if isempty(idx)
            S(end+1) = struct('V', V, 'F', e.F, 'C', e.C); %#ok<AGROW>
        else
            n = size(S(idx).V, 1);
            S(idx).V = [S(idx).V; V];
            S(idx).F = [S(idx).F; e.F + n];
        end
    end
end
end
