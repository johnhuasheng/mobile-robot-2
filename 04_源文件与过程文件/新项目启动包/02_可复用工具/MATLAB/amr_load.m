function A = amr_load(stlDir)
%AMR_LOAD  读取 SolidWorks 导出的 STL 与装配清单 manifest.json，组装为 MATLAB 三维模型
%   坐标约定：SolidWorks 装配系 (X 前, Y 上, Z 右, mm) -> 车体系 (x 前, y 左, z 上, m)
%   A.body(k)  : 静止部件，按颜色合并后的 {V(n×3, 车体系), F, C}
%   A.wheel(i) : 第 i 个麦克纳姆轮（1 左前, 2 右前, 3 左后, 4 右后），含轮心 c 与按颜色合并的网格
%   A.payload  : 载荷纸箱与胶带（可选显示）
if nargin < 1
    stlDir = fullfile(fileparts(mfilename('fullpath')), '..', 'SolidWorks模型', 'STL');
end
txt = fileread(fullfile(stlDir, 'manifest.json'));
man = jsondecode(txt);
% 颜色表键为中文零件名，jsondecode 会把不同中文名规整为相同字段名，故直接从原文解析
tok = regexp(txt, '"([^"]+)":\s*\[\s*([\d.]+),\s*([\d.]+),\s*([\d.]+)\s*\]', 'tokens');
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
        tr = stlread(fullfile(stlDir, [it.part '.STL']));
        cache(it.part) = {tr.Points, tr.ConnectivityList};
    end
    g = cache(it.part);
    R = it.R;                              % jsondecode: 第 i 行 = R[i]
    V = (R * g{1}' + it.t(:))';           % 装配系 mm
    key = matlab.lang.makeValidName(it.group);
    if ~isfield(groups, key), groups.(key) = {}; end
    col = colmap(it.part);
    groups.(key){end+1} = struct('V', V, 'F', g{2}, 'C', col(:)', 'part', it.part);
end

A.body = merge_by_color(groups, setdiff(fieldnames(groups), [{'payload'}; strcat('wheel', {'1';'2';'3';'4'})]), M);
A.payload = merge_by_color(groups, {'payload'}, M);
for i = 1:4
    key = sprintf('wheel%d', i);
    A.wheel(i).mesh = merge_by_color(groups, {key}, M);
    hub = groups.(key){1};
    A.wheel(i).c = (M * mean([min(hub.V); max(hub.V)])')' / 1000;   % 轮心（车体系 m）
end
A.a = man.a / 1000; A.b = man.b / 1000; A.r = man.r / 1000;
end

function S = merge_by_color(groups, keys, M)
S = struct('V', {}, 'F', {}, 'C', {});
for k = 1:numel(keys)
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
