function build_slx()
%BUILD_SLX  用脚本搭建 Simulink 闭环模型 ws_closedloop.slx 并导出模型截图
%   结构：参考轨迹 → 上层（定位测量、ESO、轨迹跟踪控制器，20 Hz）→ 下位机（逆运动学、
%   等比例限幅、轮速 PI，100 Hz）→ 4WS 车辆动力学（18 状态，ode4 定步长 1 ms）→ 传感器反馈
%   各 MATLAB Function 模块通过 ws_sl.m 调用与脚本仿真相同的算法函数
here = fileparts(mfilename('fullpath')); cd(here);
mdl = 'ws_closedloop';
if bdIsLoaded(mdl), close_system(mdl, 0); end
if exist(fullfile(here, [mdl '.slx']), 'file'), delete(fullfile(here, [mdl '.slx'])); end
new_system(mdl); load_system(mdl);
set_param(mdl, 'SolverType', 'Fixed-step', 'Solver', 'ode4', 'FixedStep', '1e-3', 'StopTime', 'Tf', ...
    'EnableMultiTasking', 'off', 'ReturnWorkspaceOutputs', 'on', 'SaveTime', 'off', 'SaveOutput', 'off', ...
    'SignalLogging', 'off', 'AlgebraicLoopMsg', 'error');

add_block('simulink/Sources/Clock', [mdl '/时钟'], 'Position', [30 285 60 315]);
fb(mdl, '参考轨迹', [130 60 270 120], '0.01', ...
    {'function ref = f(t)', 'coder.extrinsic(''ws_sl'');', 'ref = zeros(7, 1);', 'ref = ws_sl(''ref'', t);'});
fb(mdl, '扰动与路面', [130 560 270 620], '1e-3', ...
    {'function we = f(t)', 'coder.extrinsic(''ws_sl'');', 'we = zeros(20, 1);', 'we = ws_sl(''dist'', t);'});
fb(mdl, '定位测量', [340 300 470 370], '0.05', ...
    {'function y = f(t, x)', 'coder.extrinsic(''ws_sl'');', 'y = zeros(3, 1);', 'y = ws_sl(''loc'', t, x);'});
fb(mdl, '扩张状态观测器 ESO', [540 280 690 390], '0.05', ...
    {'function [qh, dh] = f(y, vm)', 'coder.extrinsic(''ws_sl'');', 'z = zeros(6, 1);', ...
    'z = ws_sl(''eso'', y, vm);', 'qh = z(1:3); dh = z(4:6);'});
fb(mdl, '轨迹跟踪控制器（MPC-ESO 或 BS）', [780 70 950 390], '0.05', ...
    {'function vc = f(t, ref, qh, dh, vm)', 'coder.extrinsic(''ws_sl'');', 'vc = zeros(3, 1);', ...
    'vc = ws_sl(''ctrl'', t, qh, dh, vm);'});
fb(mdl, '下位机 逆运动学+等比例限幅+轮速PI', [1060 130 1240 390], '0.01', ...
    {'function [u, vm, wr, ks] = f(t, vc, cnt, dm)', 'coder.extrinsic(''ws_sl'');', 'o = zeros(16, 1);', ...
    'o = ws_sl(''lower'', t, vc, cnt, dm);', 'u = o(1:8); vm = o(9:11); wr = o(12:15); ks = o(16);'});
fb(mdl, '4WS车辆动力学', [1360 200 1510 320], '-1', ...
    {'function dx = f(x, u, we)', 'dx = ws_plant(x, u, we);'});
fb(mdl, '编码器与转角传感器', [1360 440 1510 510], '0.01', ...
    {'function [cnt, dm] = f(x)', 'coder.extrinsic(''ws_sl'');', 'o = zeros(8, 1);', ...
    'o = ws_sl(''enc'', x);', 'cnt = o(1:4); dm = o(5:8);'});
add_block('simulink/Continuous/Integrator', [mdl '/积分器'], 'Position', [1570 242 1610 278], ...
    'InitialCondition', 'x0');
add_block('simulink/Discrete/Unit Delay', [mdl '/单位延迟'], 'Position', [930 480 970 520], ...
    'SampleTime', '0.01');
set_param([mdl '/单位延迟'], 'Orientation', 'left');
tw = {'sl_x', [1680 245 1750 275]; 'sl_ref', [340 75 410 105]; 'sl_vc', [1060 40 1130 70]; ...
    'sl_u', [1360 60 1430 90]; 'sl_wr', [1360 110 1430 140]; 'sl_ks', [1360 560 1430 590]; 'sl_dh', [780 430 850 460]};
for i = 1:size(tw, 1)
    add_block('simulink/Sinks/To Workspace', [mdl '/' tw{i, 1}], 'Position', tw{i, 2}, ...
        'VariableName', tw{i, 1}, 'SaveFormat', 'Array', 'SampleTime', '0.01');
end
C = '轨迹跟踪控制器（MPC-ESO 或 BS）'; LW = '下位机 逆运动学+等比例限幅+轮速PI'; E = '扩张状态观测器 ESO';
ln = {'时钟/1', '参考轨迹/1'; '时钟/1', '扰动与路面/1'; '时钟/1', '定位测量/1'; '时钟/1', [C '/1']; ...
    '时钟/1', [LW '/1']; '参考轨迹/1', [C '/2']; '参考轨迹/1', 'sl_ref/1'; ...
    '定位测量/1', [E '/1']; [E '/1'], [C '/3']; [E '/2'], [C '/4']; [E '/2'], 'sl_dh/1'; ...
    [C '/1'], [LW '/2']; [C '/1'], 'sl_vc/1'; ...
    [LW '/1'], '4WS车辆动力学/2'; [LW '/1'], 'sl_u/1'; [LW '/3'], 'sl_wr/1'; [LW '/4'], 'sl_ks/1'; ...
    [LW '/2'], '单位延迟/1'; '单位延迟/1', [E '/2']; '单位延迟/1', [C '/5']; ...
    '扰动与路面/1', '4WS车辆动力学/3'; '4WS车辆动力学/1', '积分器/1'; ...
    '积分器/1', 'sl_x/1'; '积分器/1', '4WS车辆动力学/1'; '积分器/1', '定位测量/2'; '积分器/1', '编码器与转角传感器/1'; ...
    '编码器与转角传感器/1', [LW '/3']; '编码器与转角传感器/2', [LW '/4']};
for i = 1:size(ln, 1)
    add_line(mdl, ln{i, 1}, ln{i, 2}, 'autorouting', 'smart');
end
% 信号名
nm = {[C '/1'], 'v_c'; [E '/1'], 'q̂'; [E '/2'], 'd̂'; '定位测量/1', 'y'; [LW '/1'], 'u=[δ_c; T]'; ...
    '积分器/1', 'x'; '扰动与路面/1', 'w_e'; '单位延迟/1', 'v_m'; '编码器与转角传感器/1', 'cnt'; ...
    '编码器与转角传感器/2', 'δ_m'; '参考轨迹/1', 'q_d, v_d'};
for i = 1:size(nm, 1)
    ph = get_param([mdl '/' nm{i, 1}(1:find(nm{i, 1} == '/', 1, 'last') - 1)], 'PortHandles');
    k = str2double(nm{i, 1}(find(nm{i, 1} == '/', 1, 'last') + 1:end));
    set_param(get_param(ph.Outport(k), 'Line'), 'Name', nm{i, 2});
end
% 分区注释
note(mdl, '上层：定位测量 + ESO + 轨迹跟踪控制器（20 Hz）', [340 10]);
note(mdl, '下位机（100 Hz）', [1060 10]);
note(mdl, '被控对象与传感器（ode4，1 ms）', [1360 10]);
save_system(mdl, fullfile(here, [mdl '.slx']));
fprintf('saved %s.slx\n', mdl);
end

function fb(mdl, name, pos, ts, code)
blk = [mdl '/' name];
add_block('simulink/User-Defined Functions/MATLAB Function', blk, 'Position', pos);
ch = find(sfroot, '-isa', 'Stateflow.EMChart', 'Path', blk);
ch.Script = strjoin(code, newline);
if ~strcmp(ts, '-1'), ch.ChartUpdate = 'DISCRETE'; ch.SampleTime = ts; end
end

function area(mdl, txt, pos)
% 分区框：优先用 Area 注释块，失败则退回普通文字注释
try
    add_block('built-in/Area', [mdl '/' txt], 'Position', pos, 'BackgroundColor', 'lightBlue', ...
        'ForegroundColor', 'black', 'FontSize', '12');
catch err
    warning('area block failed: %s', err.message);
    a = Simulink.Annotation([mdl '/' txt]);
    a.Position = [pos(1) pos(2)];
end
end

function note(mdl, txt, pos)
a = Simulink.Annotation([mdl '/' txt]);
a.Position = [pos(1) pos(2) pos(1) + 10 * numel(txt) + 40 pos(2) + 22];
a.FontSize = 14; a.FontWeight = 'bold';
end
