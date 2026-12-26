# velxio 下位机仿真说明

平台：<https://velxio.dev/editor>，开发板选 **Arduino Mega 2560**。

## 文件
| 文件 | 说明 |
|---|---|
| `mecanum_ctrl_v2.ino` | 下位机固件 V2（论文中运行的版本） |
| `make_vlx.py` | 生成 velxio 项目文件 `mecanum4wd.vlx`（元件、连线与固件一并写入） |
| `mecanum4wd.vlx` | velxio 项目文件，可直接导入 |
| `circuit_v2_full.png` | velxio 中搭好的完整电路截图 |
| `velxio_log_v2.txt` | velxio 串口监视器原始输出 |
| `plot_velxio_v2.py` | 由日志生成论文图 `figures/fig_velxio.png`、`fig_velxio_track.png` 与 `velxio_stats_v2.json` |
| `velxio_stats_v2.json` | 统计结果：电机辨识参数、跟踪误差、避障减速比 |

## 元件与接线
| 元件 | 引脚 → Mega 2560 |
|---|---|
| TB6612FNG #1（1 左前 / 2 右前） | PWMA→D5，AIN1→D22，AIN2→D23，PWMB→D6，BIN1→D24，BIN2→D25，STBY→D26 |
| TB6612FNG #2（3 左后 / 4 右后） | PWMA→D7，AIN1→D27，AIN2→D28，PWMB→D8，BIN1→D29，BIN2→D30，STBY→D31 |
| 4 × 带编码器减速电机 | A 相→D2、D3、D18、D19（外部中断），B 相→D40、D41、D42、D43 |
| HC-SR04 | TRIG→D14，ECHO→D15 |

## 运行
1. 导入 `mecanum4wd.vlx`（或将 `mecanum_ctrl_v2.ino` 粘贴到 `sketch.ino`），点击运行（▶）。
2. 打开串口监视器（115200）：上电先做两点阶跃辨识并整定 PI，随后自动循环演示各运动模式。
3. 运行中单击 HC-SR04 拖动 Distance 滑块，可观察前向避障减速。
4. 串口指令：`V vx vy wz` 手动速度，`S` 急停，`D` 恢复演示。
