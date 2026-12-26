/*
 * 四麦克纳姆轮全向移动机器人 —— 下位机运动控制固件 V2 (Arduino Mega 2560)
 * 功能：串口指令解析 -> 带等比例限幅的逆运动学 -> 4 路二自由度(前馈+参考模型跟随PI)转速闭环
 *       -> 超声波前向避障减速 -> 20 Hz 状态回传
 * V2 改进：① 4 个车轮全部接入带编码器减速电机模型（2 片 TB6612FNG）；
 *          ② M/T 法测速（计数 + 边沿时间戳），消除 10 ms 窗口的计数量化；
 *          ③ 上电两点阶跃辨识每个电机的一阶加纯滞后模型(K、u0、tau、theta)，按 SIMC 规则整定 PI 增益。
 * 接线：
 *   TB6612 #1（1左前/2右前）: PWMA-D5 AIN1-D22 AIN2-D23 PWMB-D6 BIN1-D24 BIN2-D25 STBY-D26
 *   TB6612 #2（3左后/4右后）: PWMA-D7 AIN1-D27 AIN2-D28 PWMB-D8 BIN1-D29 BIN2-D30 STBY-D31
 *   编码器 A 相（外部中断）: D2 D3 D18 D19      B 相: D40 D41 D42 D43
 *   HC-SR04: TRIG-D14 ECHO-D15
 * 串口指令（115200）：V vx vy wz (m/s, m/s, rad/s) | S 急停 | D 演示模式
 */
#include <Arduino.h>

// ---------------- 机构与采样参数 ----------------
const float R_W = 0.05f;                 // 轮半径 /m
const float L_AB = 0.16f + 0.14f;        // a+b /m
const float TS = 0.01f;                  // 转速环周期 10 ms
const float CPR = 11.0f * 30.0f * 2.0f;  // A 相双边沿计数：11 线 × 30 减速比 × 2
const float RAD_PER_CNT = TWO_PI / CPR;

// ---------------- 引脚 ----------------
const uint8_t PWM_PIN[4] = {5, 6, 7, 8};
const uint8_t IN1_PIN[4] = {22, 24, 27, 29};
const uint8_t IN2_PIN[4] = {23, 25, 28, 30};
const uint8_t STBY_PIN[2] = {26, 31};
const uint8_t ENC_A[4] = {2, 3, 18, 19};
const uint8_t ENC_B[4] = {40, 41, 42, 43};
const uint8_t TRIG_PIN = 14, ECHO_PIN = 15;

// ---------------- 编码器：计数 + 最近一次边沿时间戳（M/T 法） ----------------
volatile long encCnt[4] = {0, 0, 0, 0};
volatile unsigned long encT[4] = {0, 0, 0, 0};
// 该编码器模型正转时 A 相超前 B 相：A、B 电平相同时计 -1
#define ENC_ISR(i) void isrEnc##i() { encCnt[i] += (digitalRead(ENC_A[i]) == digitalRead(ENC_B[i])) ? -1 : 1; encT[i] = micros(); }
ENC_ISR(0) ENC_ISR(1) ENC_ISR(2) ENC_ISR(3)

struct SpeedMeter {
  long c0 = 0;
  unsigned long t0 = 0;
  float w = 0;
  // M/T 法：用两次采样各自最后一个边沿之间的计数差与时间差求速度
  float update(long c, unsigned long tEdge, unsigned long now) {
    long dc = c - c0;
    if (dc != 0) {
      unsigned long dt = tEdge - t0;
      float wn = (dt > 0) ? dc * RAD_PER_CNT / (dt * 1e-6f) : w;
      w = wn;
      c0 = c;
      t0 = tEdge;
    } else {
      // 本周期无边沿：速度上界为“一个计数 / 距上次边沿的时间”，据此衰减；超过 60 ms 视为停转
      float dt = (now - t0) * 1e-6f;
      float wb = RAD_PER_CNT / max(dt, 1e-4f);
      if (dt > 0.06f) w = 0;
      else if (fabs(w) > wb) w = (w > 0 ? wb : -wb);
    }
    return w;
  }
};
SpeedMeter sm[4];

// ---------------- 二自由度转速控制器：前馈 + 死区补偿 + 参考模型跟随 PI + 抗积分饱和 ----------------
// 前馈按辨识增益直接给出稳态占空比；参考模型 y_m = e^{-theta s}/(tau s+1)·ref 给出“理想响应”，
// PI 只校正测量值与 y_m 的偏差，避免纯滞后期间积分累积造成的超调
struct SpeedCtrl {
  float K = 28.0f, u0 = 0.0f, tau = 0.05f, theta = 0.03f;   // 辨识得到的一阶加纯滞后(FOPDT)模型
  float kp = 0.0f, ki = 0.0f;
  float ui = 0, ym = 0;
  float rbuf[32];
  uint8_t ri = 0, nd = 0;
  void tune() {                              // SIMC 整定：tau_c = theta
    float tc = max(theta, 0.03f);
    float kc = tau / (K * (tc + theta));
    float Ti = min(tau, 4.0f * (tc + theta));
    kp = kc;
    ki = kc / Ti;
    nd = (uint8_t)constrain((int)(theta / TS + 0.5f), 0, 31);
  }
  void reset(float y) { ui = 0; ym = y; for (int k = 0; k < 32; k++) rbuf[k] = y; }
  float update(float ref, float y) {
    rbuf[ri] = ref;
    float rd = rbuf[(ri + 32 - nd) % 32];
    ri = (ri + 1) % 32;
    ym += min(TS / tau, 1.0f) * (rd - ym);           // 参考模型（理想响应）
    float e = ym - y;
    float uff = ref / K + (fabs(ref) > 0.2f ? (ref > 0 ? u0 : -u0) : 0.0f);
    ui += ki * TS * e;
    ui = constrain(ui, -0.5f, 0.5f);                  // 抗积分饱和
    return constrain(uff + kp * e + ui, -1.0f, 1.0f);
  }
};
SpeedCtrl ctl[4];

float wRef[4] = {0}, wMeas[4] = {0}, duty[4] = {0};
float wMax = 25.0f;
float cmdVx = 0, cmdVy = 0, cmdWz = 0;
float distCm = 400.0f, kSafe = 1.0f;
bool demo = true;
unsigned long tDemo0 = 0;

// ---------------- 电机驱动 ----------------
void driveMotor(uint8_t i, float u) {
  int pwm = min((int)(fabs(u) * 255.0f + 0.5f), 250);  // 上限 250，保留 PWM 边沿（自举栅极驱动需要）
  digitalWrite(IN1_PIN[i], u >= 0 ? HIGH : LOW);
  digitalWrite(IN2_PIN[i], u >= 0 ? LOW : HIGH);
  analogWrite(PWM_PIN[i], pwm);
}

// ---------------- 逆运动学（等比例限幅，保持合速度方向） ----------------
void inverseKinematics(float vx, float vy, float wz, float w[4]) {
  w[0] = (vx - vy - L_AB * wz) / R_W;   // 左前
  w[1] = (vx + vy + L_AB * wz) / R_W;   // 右前
  w[2] = (vx + vy - L_AB * wz) / R_W;   // 左后
  w[3] = (vx - vy + L_AB * wz) / R_W;   // 右后
  float m = 0;
  for (int i = 0; i < 4; i++) m = max(m, fabs(w[i]));
  if (m > 0.85f * wMax) for (int i = 0; i < 4; i++) w[i] *= 0.85f * wMax / m;
}

// ---------------- 超声波测距 ----------------
float readDistance() {
  digitalWrite(TRIG_PIN, LOW);  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);
  unsigned long d = pulseIn(ECHO_PIN, HIGH, 25000UL);
  return d == 0 ? 400.0f : d / 58.0f;
}

// 以 10 ms 周期读取 4 路 M/T 测速
void sampleSpeeds() {
  noInterrupts();
  long c[4]; unsigned long te[4];
  for (int i = 0; i < 4; i++) { c[i] = encCnt[i]; te[i] = encT[i]; }
  interrupts();
  unsigned long now = micros();
  for (int i = 0; i < 4; i++) {
    float w = sm[i].update(c[i], te[i], now);
    wMeas[i] += 0.6f * (w - wMeas[i]);   // 轻度低通（M/T 测速噪声小，滞后可忽略）
  }
}

// ---------------- 电机参数两点阶跃辨识：K、死区 u0、时间常数 tau ----------------
// 10 ms 采样：u=0.4 保持 1.5 s -> 阶跃到 u=0.8 保持 1.0 s；由第二段响应按两点法(28.3 %、63.2 %)拟合 FOPDT 模型
float crossTime(const float *h, int n, float y0, float th) {
  for (int k = 0; k < n; k++) {
    if (h[k] >= th) {
      float prev = (k == 0) ? y0 : h[k - 1];
      float frac = (h[k] - prev) > 1e-3f ? (th - prev) / (h[k] - prev) : 1.0f;
      return (k + frac) * TS;
    }
  }
  return n * TS;
}

void identifyMotors() {
  const float U1 = 0.4f, U2 = 0.8f;
  const int NA = 150, NB = 100;
  static float hist[4][NB];
  float w1[4] = {0}, w2[4] = {0};
  Serial.println(F("# 两点阶跃辨识: u=0.4 (1.5 s) -> u=0.8 (1.0 s)"));
  unsigned long tk = micros();
  for (int k = 0; k < NA + NB; k++) {
    float u = (k < NA) ? U1 : U2;
    for (int i = 0; i < 4; i++) driveMotor(i, u);
    while (micros() - tk < 10000UL) {}
    tk += 10000UL;
    sampleSpeeds();
    for (int i = 0; i < 4; i++) {
      if (k >= NA - 20 && k < NA) w1[i] += wMeas[i] / 20.0f;
      if (k >= NA) hist[i][k - NA] = wMeas[i];
      if (k >= NA + NB - 20) w2[i] += wMeas[i] / 20.0f;
    }
  }
  for (int i = 0; i < 4; i++) driveMotor(i, 0);
  for (int k = 0; k < NB; k += 2) {                  // 回传 1 号电机阶跃响应（20 ms 间隔）
    Serial.print(F("id:")); Serial.print(k * TS, 2); Serial.print(','); Serial.println(hist[0][k], 2);
  }
  float kmin = 1e9f;
  for (int i = 0; i < 4; i++) {
    SpeedCtrl &c = ctl[i];
    float dw = w2[i] - w1[i];
    float t28 = crossTime(hist[i], NB, w1[i], w1[i] + 0.283f * dw);
    float t63 = crossTime(hist[i], NB, w1[i], w1[i] + 0.632f * dw);
    if (dw > 1.0f) {
      c.K = dw / (U2 - U1);
      c.u0 = constrain(U1 - w1[i] / c.K, 0.0f, 0.3f);
      c.tau = constrain(1.5f * (t63 - t28), 0.005f, 0.5f);
      c.theta = constrain(t63 - c.tau, 0.0f, 0.3f);
    }
    c.tune();
    kmin = min(kmin, c.K * (1.0f - c.u0));
    Serial.print(F("# M")); Serial.print(i + 1);
    Serial.print(F(" w1=")); Serial.print(w1[i], 2);
    Serial.print(F(" w2=")); Serial.print(w2[i], 2);
    Serial.print(F(" K=")); Serial.print(c.K, 2);
    Serial.print(F(" u0=")); Serial.print(c.u0, 3);
    Serial.print(F(" tau=")); Serial.print(c.tau, 3);
    Serial.print(F(" theta=")); Serial.print(c.theta, 3);
    Serial.print(F(" kp=")); Serial.print(c.kp, 4);
    Serial.print(F(" ki=")); Serial.println(c.ki, 4);
  }
  wMax = 0.95f * kmin;
  // 停转并复位控制器状态
  tk = micros();
  for (int k = 0; k < 60; k++) { while (micros() - tk < 10000UL) {} tk += 10000UL; sampleSpeeds(); }
  for (int i = 0; i < 4; i++) ctl[i].reset(wMeas[i]);
}

// ---------------- 演示任务：前进-横移-斜行-原地旋转-后退-停止（各 2 s） ----------------
void demoCommand(float t) {
  float v = 0.45f * wMax * R_W;
  float w = 0.35f * wMax * R_W / L_AB;
  t = fmod(t, 12.0f);
  if      (t < 2.0f)  { cmdVx = v;  cmdVy = 0;  cmdWz = 0; }
  else if (t < 4.0f)  { cmdVx = 0;  cmdVy = v;  cmdWz = 0; }
  else if (t < 6.0f)  { cmdVx = v * 0.707f; cmdVy = -v * 0.707f; cmdWz = 0; }
  else if (t < 8.0f)  { cmdVx = 0;  cmdVy = 0;  cmdWz = w; }
  else if (t < 10.0f) { cmdVx = -v; cmdVy = 0;  cmdWz = 0; }
  else                { cmdVx = 0;  cmdVy = 0;  cmdWz = 0; }
}

// ---------------- 串口指令解析 ----------------
char buf[48]; uint8_t bl = 0;
void parseSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      buf[bl] = 0;
      if (bl > 0) {
        if (buf[0] == 'V') { float a, b, c2; if (sscanf(buf + 1, "%f %f %f", &a, &b, &c2) == 3) { cmdVx = a; cmdVy = b; cmdWz = c2; demo = false; } }
        else if (buf[0] == 'S') { cmdVx = cmdVy = cmdWz = 0; demo = false; }
        else if (buf[0] == 'D') { demo = true; tDemo0 = millis(); }
      }
      bl = 0;
    } else if (bl < sizeof(buf) - 1) buf[bl++] = c;
  }
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 4; i++) {
    pinMode(PWM_PIN[i], OUTPUT); pinMode(IN1_PIN[i], OUTPUT); pinMode(IN2_PIN[i], OUTPUT);
    pinMode(ENC_A[i], INPUT_PULLUP); pinMode(ENC_B[i], INPUT_PULLUP);
  }
  for (int j = 0; j < 2; j++) { pinMode(STBY_PIN[j], OUTPUT); digitalWrite(STBY_PIN[j], HIGH); }
  pinMode(TRIG_PIN, OUTPUT); pinMode(ECHO_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(ENC_A[0]), isrEnc0, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[1]), isrEnc1, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[2]), isrEnc2, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[3]), isrEnc3, CHANGE);
  Serial.println(F("# Mecanum lower controller V2 ready"));
  identifyMotors();
  tDemo0 = millis();
}

void loop() {
  static unsigned long tPrev = micros(), tSonar = 0;
  static uint8_t k = 0;
  parseSerial();

  if (millis() - tSonar >= 100) {                     // 10 Hz 超声波测距
    tSonar = millis();
    distCm = readDistance();
    kSafe = constrain((distCm - 15.0f) / 15.0f, 0.0f, 1.0f);  // 30 cm 起线性减速，15 cm 内禁止前进
  }

  unsigned long now = micros();
  if (now - tPrev < 10000UL) return;
  tPrev += 10000UL;

  if (demo) demoCommand((millis() - tDemo0) * 1e-3f);
  float vx = cmdVx > 0 ? cmdVx * kSafe : cmdVx;      // 仅限制朝向障碍物的前进分量
  inverseKinematics(vx, cmdVy, cmdWz, wRef);

  sampleSpeeds();
  for (int i = 0; i < 4; i++) {
    duty[i] = ctl[i].update(wRef[i], wMeas[i]);
    driveMotor(i, duty[i]);
  }

  if (++k >= 5) {                                     // 20 Hz 状态回传（Serial Plotter 格式）
    k = 0;
    for (int i = 0; i < 4; i++) {
      Serial.print(F("r")); Serial.print(i + 1); Serial.print(':'); Serial.print(wRef[i], 2); Serial.print(',');
      Serial.print(F("w")); Serial.print(i + 1); Serial.print(':'); Serial.print(wMeas[i], 2); Serial.print(',');
    }
    Serial.print(F("d:")); Serial.println(distCm, 0);
  }
}
