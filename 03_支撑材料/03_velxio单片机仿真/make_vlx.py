# -*- coding: utf-8 -*-
"""生成 velxio 项目文件 ws4_inspect.vlx
Arduino Mega 2560 + 2×TB6612FNG + 4×带编码器减速电机（驱动）+ 4×舵机（转向）+ HC-SR04（前向测距）"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
code = open(os.path.join(HERE, "ws4_ctrl.ino"), encoding="utf-8").read()

B = "arduino-mega"
# 布局：主控居中，驱动板在右，电机按车轮位置排在最右；舵机排在主控下方；超声波在左
comps = [
    dict(id="sonar", metadataId="hc-sr04", x=130, y=-130, properties={"distance": 200}),
    dict(id="drvF", metadataId="pro-tb6612fng", x=520, y=-70, properties={}),
    dict(id="drvR", metadataId="pro-tb6612fng", x=520, y=180, properties={}),
    dict(id="m1", metadataId="pro-gear-motor-encoder", x=770, y=-150, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m2", metadataId="pro-gear-motor-encoder", x=770, y=10, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m3", metadataId="pro-gear-motor-encoder", x=770, y=170, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m4", metadataId="pro-gear-motor-encoder", x=770, y=330, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="sv1", metadataId="servo", x=30, y=360, properties={}),
    dict(id="sv2", metadataId="servo", x=210, y=360, properties={}),
    dict(id="sv3", metadataId="servo", x=390, y=360, properties={}),
    dict(id="sv4", metadataId="servo", x=570, y=360, properties={}),
]
PWR, GND, SIG, PWM, ENC, MOT, SRV = "#e53935", "#424242", "#1e88e5", "#fb8c00", "#43a047", "#8e24aa", "#fdd835"
W = []
TABLE = []          # 接线表（写入 README）


def w(a, ap, b, bp, color, note=None):
    W.append(dict(id="w%d" % len(W), start=dict(componentId=a, pinName=ap, x=0, y=0),
                  end=dict(componentId=b, pinName=bp, x=0, y=0), waypoints=[], color=color))
    if note:
        TABLE.append((note, bp if a == B else ap, ("D" + ap) if (a == B and ap.isdigit()) else (ap if a == B else bp)))


# TB6612 前（轮 1 左前 A 通道 / 轮 2 右前 B 通道），后（轮 3 左后 / 轮 4 右后）
for d, name, pa, pb, a1, a2, b1, b2, stby, v5, gnd in (
        ("drvF", "TB6612 前", "9", "10", "30", "31", "32", "33", "38", "5V.1", "GND.4"),
        ("drvR", "TB6612 后", "11", "12", "34", "35", "36", "37", "39", "5V.2", "GND.5")):
    w(B, pa, d, "PWMA", PWM, name)
    w(B, a1, d, "AIN1", SIG, name)
    w(B, a2, d, "AIN2", SIG, name)
    w(B, pb, d, "PWMB", PWM, name)
    w(B, b1, d, "BIN1", SIG, name)
    w(B, b2, d, "BIN2", SIG, name)
    w(B, stby, d, "STBY", SIG, name)
    w(B, v5, d, "VCC", PWR)
    w(B, v5, d, "VM", PWR)
    w(B, gnd, d, "GND", GND)
    w(d, "GND", d, "GND.2", GND)
for d, ma, mb in (("drvF", "m1", "m2"), ("drvR", "m3", "m4")):
    w(d, "AO1", ma, "M1", MOT)
    w(d, "AO2", ma, "M2", MOT)
    w(d, "BO1", mb, "M1", MOT)
    w(d, "BO2", mb, "M2", MOT)
# 编码器：A 相接外部中断，B 相接端口 K（PCINT16–19）
for k, (m, a, b) in enumerate((("m1", "2", "A8"), ("m2", "3", "A9"), ("m3", "18", "A10"), ("m4", "19", "A11"))):
    w(B, a, m, "A", ENC, "电机 %d 编码器" % (k + 1))
    w(B, b, m, "B", ENC, "电机 %d 编码器" % (k + 1))
    w(B, "5V", m, "VCC", PWR)
    w(B, "GND.2", m, "GND", GND)
# 转向舵机
for k, (s, p) in enumerate((("sv1", "22"), ("sv2", "23"), ("sv3", "24"), ("sv4", "25"))):
    w(B, p, s, "PWM", SRV, "舵机 %d" % (k + 1))
    w(B, "5V", s, "V+", PWR)
    w(B, "GND.3", s, "GND", GND)
# 超声波：TRIG→D26，ECHO→A12（PCINT20，非阻塞测距）
w(B, "26", "sonar", "TRIG", SIG, "HC-SR04")
w(B, "A12", "sonar", "ECHO", SIG, "HC-SR04")
w(B, "5V", "sonar", "VCC", PWR)
w(B, "GND.1", "sonar", "GND", GND)

vlx = dict(format="velxio-project", version=1, exportedAt="2026-12-09T03:00:00.000Z", name="ws4_inspect",
           boards=[dict(id=B, boardKind=B, x=60, y=60, activeFileGroupId="group-arduino-mega",
                        languageMode="arduino", serialBaudRate=0)],
           fileGroups={"group-arduino-mega": [dict(name="sketch.ino", content=code)]},
           components=comps, wires=W, activeBoardId=B)
json.dump(vlx, open(os.path.join(HERE, "ws4_inspect.vlx"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(TABLE, open(os.path.join(HERE, "wiring_table.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(W), "wires,", len(comps), "components")
