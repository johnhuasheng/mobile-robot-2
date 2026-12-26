function build_sm(openExplorer)
%BUILD_SM  以 SolidWorks 导出的 STL 搭建 Simscape Multibody 整车模型 amr_multibody.slx
%   车体：Planar Joint（Px、Py、Rz）连接大地，位姿由仿真轨迹 q(t) 运动驱动（逆动力学：关节力/力矩自动求解）
%   车轮：4 个 Revolute Joint，轮转角 φ_i(t) 运动驱动，求解维持该运动所需的轮轴力矩
%   质量：车体 13 kg（含电机、电池），载荷 5 kg，单轮 0.5 kg
if nargin < 1, openExplorer = false; end
here = fileparts(mfilename('fullpath'));
cd(here);
mdl = 'amr_multibody';
A = amr_load();
gdir = fullfile(here, 'sm_geom');
if ~exist(gdir, 'dir'), mkdir(gdir); end

% ---------- 1) 写出 File Solid 使用的 STL（车体系 / 轮系） ----------
body = [A.body, A.payload];
for k = 1:numel(body)
    stlwrite(triangulation(double(body(k).F), body(k).V), fullfile(gdir, sprintf('body_%02d.stl', k)));
end
Rx = [1 0 0; 0 0 1; 0 -1 0];      % 轮关节系 -> 车体系：关节 z 轴 = 车体 y 轴（轮轴）
for i = 1:4
    for k = 1:numel(A.wheel(i).mesh)
        m = A.wheel(i).mesh(k);
        Vw = (m.V - A.wheel(i).c) * Rx;      % 车体系 -> 轮关节系
        stlwrite(triangulation(double(m.F), Vw), fullfile(gdir, sprintf('wheel%d_%d.stl', i, k)));
    end
end

% ---------- 2) 搭建模型 ----------
if bdIsLoaded(mdl), close_system(mdl, 0); end
if exist(fullfile(here, [mdl '.slx']), 'file'), delete(fullfile(here, [mdl '.slx'])); end
new_system(mdl); load_system('sm_lib'); load_system('nesl_utility'); load_system('simulink');
set_param(mdl, 'StopTime', 'Tend', 'Solver', 'ode23t', 'MaxStep', '0.005', 'RelTol', '1e-4');
set_explorer(mdl, openExplorer);
add = @(src, name, pos) add_block(src, [mdl '/' name], 'Position', pos);
add('sm_lib/Frames and Transforms/World Frame', 'World', [30 200 70 240]);
add('sm_lib/Utilities/Mechanism Configuration', 'Mech', [30 300 70 340]);
add('nesl_utility/Solver Configuration', 'Solver', [30 380 70 420]);
set_param([mdl '/Mech'], 'GravityVector', '[0 0 -9.80665]');
add('sm_lib/Joints/Planar Joint', 'Planar', [200 190 260 250]);
pj = [mdl '/Planar'];
for ax = {'Px', 'Py', 'Rz'}
    set_param(pj, [ax{1} 'MotionActuationMode'], 'InputMotion', ...
        [ax{1} 'TorqueActuationMode'], 'ComputedTorque', [ax{1} 'SenseTorqueForce'], 'on');
end
cl(mdl, 'World', 'RConn', 1, 'Planar', 'LConn', 1);
cl(mdl, 'Solver', 'RConn', 1, 'World', 'RConn', 1);
cl(mdl, 'Mech', 'RConn', 1, 'World', 'RConn', 1);

% 车体可视化（点质量近似为 0）+ 集中惯量
nb = numel(body);
for k = 1:nb
    nm = sprintf('Shell%02d', k);
    add('sm_lib/Body Elements/File Solid', nm, [420 40 + 45 * (k - 1) 460 70 + 45 * (k - 1)]);
    set_param([mdl '/' nm], 'ExtGeomFileName', fullfile('sm_geom', sprintf('body_%02d.stl', k)), ...
        'UnitType', 'Custom', 'ExtGeomFileUnits', 'm', 'InertiaType', 'PointMass', 'Mass', '1e-6', ...
        'GraphicType', 'FromGeometry', 'GraphicDiffuseColor', mat2str(body(k).C, 3));
    cl(mdl, 'Planar', 'RConn', 1, nm, 'RConn', 1);
end
add('sm_lib/Body Elements/Inertia', 'ChassisMass', [300 40 340 70]);
set_param([mdl '/ChassisMass'], 'InertiaType', 'Custom', 'Mass', 'mBody', 'CenterOfMass', '[0 0 0.11]', ...
    'MomentsOfInertia', '[mBody/12*(0.40^2+0.18^2) mBody/12*(0.58^2+0.18^2) mBody/12*(0.58^2+0.40^2)]', ...
    'ProductsOfInertia', '[0 0 0]', 'GraphicType', 'None');
cl(mdl, 'Planar', 'RConn', 1, 'ChassisMass', 'RConn', 1);
add('sm_lib/Body Elements/Inertia', 'PayloadMass', [300 100 340 130]);
set_param([mdl '/PayloadMass'], 'InertiaType', 'Custom', 'Mass', 'mLoad', 'CenterOfMass', '[0 0 0.32]', ...
    'MomentsOfInertia', '[mLoad/12*(0.25^2+0.17^2) mLoad/12*(0.34^2+0.17^2) mLoad/12*(0.34^2+0.25^2)]', ...
    'ProductsOfInertia', '[0 0 0]', 'GraphicType', 'None');
cl(mdl, 'Planar', 'RConn', 1, 'PayloadMass', 'RConn', 1);

% 车体位姿输入
names = {'x', 'y', 'th'};
for j = 1:3
    y0 = 470 + 60 * (j - 1);
    add('simulink/Sources/From Workspace', ['In_' names{j}], [30 y0 110 y0 + 30]);
    set_param([mdl '/In_' names{j}], 'VariableName', ['ts_' names{j}], 'Interpolate', 'on', ...
        'OutputAfterFinalValue', 'Holding final value');
    add('nesl_utility/Simulink-PS Converter', ['S2P_' names{j}], [150 y0 180 y0 + 30]);
    set_param([mdl '/S2P_' names{j}], 'FilteringAndDerivatives', 'filter', 'SimscapeFilterOrder', '2', ...
        'InputFilterTimeConstant', '0.01', 'Unit', ternary(j < 3, 'm', 'rad'));
    add_line(mdl, ['In_' names{j} '/1'], ['S2P_' names{j} '/1']);
    cl(mdl, ['S2P_' names{j}], 'RConn', 1, 'Planar', 'LConn', 1 + j);
end
% 关节力/力矩输出
add('simulink/Signal Routing/Mux', 'MuxF', [600 470 605 640]);
set_param([mdl '/MuxF'], 'Inputs', '7');
for j = 1:3
    y0 = 470 + 60 * (j - 1);
    add('nesl_utility/PS-Simulink Converter', ['P2S_F' num2str(j)], [500 y0 530 y0 + 30]);
    set_param([mdl '/P2S_F' num2str(j)], 'Unit', ternary(j < 3, 'N', 'N*m'));
    cl(mdl, 'Planar', 'RConn', 1 + j, ['P2S_F' num2str(j)], 'LConn', 1);
    add_line(mdl, ['P2S_F' num2str(j) '/1'], ['MuxF/' num2str(j)]);
end

% ---------- 车轮 ----------
for i = 1:4
    y0 = 700 + 150 * (i - 1);
    tf = sprintf('WheelTF%d', i); rj = sprintf('Wheel%d', i);
    add('sm_lib/Frames and Transforms/Rigid Transform', tf, [300 y0 340 y0 + 40]);
    set_param([mdl '/' tf], 'RotationMethod', 'StandardAxis', 'RotationStandardAxis', '+X', ...
        'RotationAngle', '-90', 'RotationAngleUnits', 'deg', ...
        'TranslationMethod', 'Cartesian', 'TranslationCartesianOffset', mat2str(A.wheel(i).c, 5), ...
        'TranslationCartesianOffsetUnits', 'm');
    cl(mdl, 'Planar', 'RConn', 1, tf, 'LConn', 1);
    add('sm_lib/Joints/Revolute Joint', rj, [400 y0 460 y0 + 50]);
    set_param([mdl '/' rj], 'MotionActuationMode', 'InputMotion', 'TorqueActuationMode', 'ComputedTorque');
    dp = fieldnames(get_param([mdl '/' rj], 'DialogParameters'));
    st = dp(contains(dp, 'Sense') & contains(dp, 'Torque') & ~contains(dp, 'Limit') & ~contains(dp, 'Constraint') & ~contains(dp, 'Total'));
    set_param([mdl '/' rj], st{1}, 'on');
    cl(mdl, tf, 'RConn', 1, rj, 'LConn', 1);
    for k = 1:numel(A.wheel(i).mesh)
        nm = sprintf('W%dSolid%d', i, k);
        add('sm_lib/Body Elements/File Solid', nm, [520 y0 + 45 * (k - 1) 560 y0 + 30 + 45 * (k - 1)]);
        set_param([mdl '/' nm], 'ExtGeomFileName', fullfile('sm_geom', sprintf('wheel%d_%d.stl', i, k)), ...
            'UnitType', 'Custom', 'ExtGeomFileUnits', 'm', 'InertiaType', 'PointMass', 'Mass', '1e-6', ...
            'GraphicType', 'FromGeometry', 'GraphicDiffuseColor', mat2str(A.wheel(i).mesh(k).C, 3));
        cl(mdl, rj, 'RConn', 1, nm, 'RConn', 1);
    end
    wm = sprintf('W%dMass', i);
    add('sm_lib/Body Elements/Inertia', wm, [520 y0 + 100 560 y0 + 130]);
    set_param([mdl '/' wm], 'InertiaType', 'Custom', 'Mass', 'mWheel', 'CenterOfMass', '[0 0 0]', ...
        'MomentsOfInertia', '[mWheel*(3*0.05^2+0.045^2)/12 mWheel*(3*0.05^2+0.045^2)/12 mWheel*0.05^2/2]', ...
        'ProductsOfInertia', '[0 0 0]', 'GraphicType', 'None');
    cl(mdl, rj, 'RConn', 1, wm, 'RConn', 1);
    % 轮转角输入与力矩输出
    add('simulink/Sources/From Workspace', sprintf('In_phi%d', i), [30 y0 + 60 110 y0 + 90]);
    set_param([mdl sprintf('/In_phi%d', i)], 'VariableName', sprintf('ts_phi%d', i), 'Interpolate', 'on', ...
        'OutputAfterFinalValue', 'Holding final value');
    add('nesl_utility/Simulink-PS Converter', sprintf('S2P_phi%d', i), [150 y0 + 60 180 y0 + 90]);
    set_param([mdl sprintf('/S2P_phi%d', i)], 'FilteringAndDerivatives', 'filter', 'SimscapeFilterOrder', '2', ...
        'InputFilterTimeConstant', '0.01', 'Unit', 'rad');
    add_line(mdl, sprintf('In_phi%d/1', i), sprintf('S2P_phi%d/1', i));
    cl(mdl, sprintf('S2P_phi%d', i), 'RConn', 1, rj, 'LConn', 2);
    add('nesl_utility/PS-Simulink Converter', sprintf('P2S_T%d', i), [500 y0 + 140 530 y0 + 170]);
    set_param([mdl sprintf('/P2S_T%d', i)], 'Unit', 'N*m');
    cl(mdl, rj, 'RConn', 2, sprintf('P2S_T%d', i), 'LConn', 1);
    add_line(mdl, sprintf('P2S_T%d/1', i), sprintf('MuxF/%d', 3 + i));
end
add('simulink/Sinks/To Workspace', 'ToWS', [660 540 740 570]);
set_param([mdl '/ToWS'], 'VariableName', 'wrench', 'SaveFormat', 'Timeseries');
add_line(mdl, 'MuxF/1', 'ToWS/1');
save_system(mdl, fullfile(here, [mdl '.slx']));
fprintf('model built: %s\n', mdl);
end

function cl(mdl, b1, t1, n1, b2, t2, n2)
p1 = get_param([mdl '/' b1], 'PortHandles'); p2 = get_param([mdl '/' b2], 'PortHandles');
add_line(mdl, p1.(t1)(n1), p2.(t2)(n2), 'autorouting', 'on');
end

function set_explorer(mdl, b)
for nm = {'SimscapeMultibodyOpenEditorOnUpdate', 'SimMechanicsOpenEditorOnUpdate'}
    try, set_param(mdl, nm{1}, onoff(b)); return; catch, end
end
end

function s = onoff(b)
if b, s = 'on'; else, s = 'off'; end
end

function v = ternary(c, a, b)
if c, v = a; else, v = b; end
end
