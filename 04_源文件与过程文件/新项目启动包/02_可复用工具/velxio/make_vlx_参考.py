# -*- coding: utf-8 -*-
"""生成 velxio 项目文件 mecanum4wd.vlx：Arduino Mega 2560 + 2×TB6612FNG + 4×带编码器减速电机 + HC-SR04"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
code = open(os.path.join(HERE, "mecanum_ctrl_v2.ino"), encoding="utf-8").read()

B = "arduino-mega"
comps = [
    dict(id="drv1", metadataId="pro-tb6612fng", x=600, y=-10, properties={}),
    dict(id="drv2", metadataId="pro-tb6612fng", x=600, y=190, properties={}),
    dict(id="m1", metadataId="pro-gear-motor-encoder", x=820, y=-150, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m2", metadataId="pro-gear-motor-encoder", x=820, y=0, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m3", metadataId="pro-gear-motor-encoder", x=820, y=150, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="m4", metadataId="pro-gear-motor-encoder", x=820, y=300, properties={"ppr": 11, "gearRatio": 30}),
    dict(id="sonar", metadataId="hc-sr04", x=120, y=330, properties={"distance": 100}),
]
PWR, GND, SIG, PWM, ENC, MOT = "#e53935", "#424242", "#1e88e5", "#fb8c00", "#43a047", "#8e24aa"
W = []


def w(a, ap, b, bp, color):
    W.append(dict(id="w%d" % len(W), start=dict(componentId=a, pinName=ap, x=0, y=0),
                  end=dict(componentId=b, pinName=bp, x=0, y=0), waypoints=[], color=color))


# 驱动板 #1（轮 1、2）与 #2（轮 3、4）
for d, pa, pb, a1, a2, b1, b2, stby, gnd in (("drv1", "5", "6", "22", "23", "24", "25", "26", "GND.4"),
                                             ("drv2", "7", "8", "27", "28", "29", "30", "31", "GND.5")):
    w(B, pa, d, "PWMA", PWM)
    w(B, pb, d, "PWMB", PWM)
    w(B, a1, d, "AIN1", SIG)
    w(B, a2, d, "AIN2", SIG)
    w(B, b1, d, "BIN1", SIG)
    w(B, b2, d, "BIN2", SIG)
    w(B, stby, d, "STBY", SIG)
    w(B, "5V.1" if d == "drv1" else "5V.2", d, "VCC", PWR)
    w(B, "5V.1" if d == "drv1" else "5V.2", d, "VM", PWR)
    w(B, gnd, d, "GND", GND)
    w(d, "GND", d, "GND.2", GND)
# 电机绕组
for d, ma, mb in (("drv1", "m1", "m2"), ("drv2", "m3", "m4")):
    w(d, "AO1", ma, "M1", MOT)
    w(d, "AO2", ma, "M2", MOT)
    w(d, "BO1", mb, "M1", MOT)
    w(d, "BO2", mb, "M2", MOT)
# 编码器
for m, a, b in (("m1", "2", "40"), ("m2", "3", "41"), ("m3", "18", "42"), ("m4", "19", "43")):
    w(B, a, m, "A", ENC)
    w(B, b, m, "B", ENC)
    w(B, "5V", m, "VCC", PWR)
    w(B, "GND.2", m, "GND", GND)
# 超声波
w(B, "14", "sonar", "TRIG", SIG)
w(B, "15", "sonar", "ECHO", SIG)
w(B, "5V", "sonar", "VCC", PWR)
w(B, "GND.3", "sonar", "GND", GND)

vlx = dict(format="velxio-project", version=1, exportedAt="2026-12-05T14:00:00.000Z", name="mecanum4wd",
           boards=[dict(id=B, boardKind=B, x=60, y=60, activeFileGroupId="group-arduino-mega",
                        languageMode="arduino", serialBaudRate=0)],
           fileGroups={"group-arduino-mega": [dict(name="sketch.ino", content=code)]},
           components=comps, wires=W, activeBoardId=B)
json.dump(vlx, open(os.path.join(HERE, "mecanum4wd.vlx"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(W), "wires")
