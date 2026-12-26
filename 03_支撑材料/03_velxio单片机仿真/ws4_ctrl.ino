// 4WS 巡检机器人下位机固件（Arduino Mega 2560，velxio 仿真）
// 功能：串口指令解析、4WS 逆运动学（含转角翻转与转向先于驱动联锁）、
//      编码器 4 倍频测速、继电反馈自整定 + SIMC 整定的转速 PI（等比限幅、条件积分抗饱和）、
//      超声波测距速度调节、20 Hz 状态回传。
#include <Servo.h>

// ---------------- 整车参数（与 design_params.json 一致，单位 m、rad） ----------------
const float LA = 0.29f, LB = 0.225f, RW = 0.10f;
const float VMAX = 1.2f, AMAX = 1.0f, ALMAX = 2.0f;     // 线速度、线加速度、角加速度上限
const float STEER_RATE = 3.49f;                         // 转向角速度上限 rad/s（200°/s）
const float DLIM = 1.5708f;                             // 舵机行程 ±90°
// 轮序：1 左前、2 右前、3 左后、4 右后（x 前、y 左）
const float WX[4] = {LA, LA, -LA, -LA};
const float WY[4] = {LB, -LB, LB, -LB};

// ---------------- 引脚 ----------------
const uint8_t PWM_P[4] = {9, 10, 11, 12};
const uint8_t IN1[4] = {30, 32, 34, 36};
const uint8_t IN2[4] = {31, 33, 35, 37};
const uint8_t STBY1 = 38, STBY2 = 39;
const uint8_t ENC_A[4] = {2, 3, 18, 19};                // 外部中断 INT4/INT5/INT3/INT2
// 编码器 B 相：A8–A11（PCINT16–19，端口 K 位 0–3）；超声波 ECHO：A12（PCINT20，位 4）
const uint8_t SERVO_P[4] = {22, 23, 24, 25};
const uint8_t TRIG = 26;

// ---------------- 编码器 ----------------
const float CPR = 11.0f * 30.0f * 4.0f;                 // 11 线 × 30 减速 × 4 倍频
volatile long cnt[4] = {0, 0, 0, 0};
volatile uint8_t pinkPrev = 0;
volatile unsigned long echoUp = 0, echoW = 0;
volatile bool echoNew = false;

inline uint8_t aLevel(uint8_t i) { return digitalRead(ENC_A[i]); }
inline uint8_t bLevel(uint8_t i) { return (PINK >> i) & 1; }
// A 相跳变：A≠B 记正；B 相跳变：A=B 记正（A 超前 B 为正转）
void encA(uint8_t i) { cnt[i] += (aLevel(i) != bLevel(i)) ? 1 : -1; }
void isrA0() { encA(0); }
void isrA1() { encA(1); }
void isrA2() { encA(2); }
void isrA3() { encA(3); }
ISR(PCINT2_vect) {
  uint8_t now = PINK, ch = now ^ pinkPrev;
  pinkPrev = now;
  for (uint8_t i = 0; i < 4; i++)
    if (ch & (1 << i)) cnt[i] += (aLevel(i) == ((now >> i) & 1)) ? 1 : -1;
  if (ch & 0x10) {                                      // ECHO 上升沿记时，下降沿得脉宽
    if (now & 0x10) echoUp = micros();
    else { echoW = micros() - echoUp; echoNew = true; }
  }
}

// ---------------- 电机与舵机 ----------------
Servo sv[4];
int8_t pol[4] = {1, 1, 1, 1};                           // 上电辨识得到的转向极性
void drive(uint8_t i, float u) {                        // u ∈ [-255, 255]
  u *= pol[i];
  int p = (int)constrain(fabs(u), 0, 255);
  digitalWrite(IN1[i], u >= 0 ? HIGH : LOW);
  digitalWrite(IN2[i], u >= 0 ? LOW : HIGH);
  analogWrite(PWM_P[i], p);
}
void steer(uint8_t i, float d) { sv[i].write((int)(90.0f + d * 57.2958f + 0.5f)); }

// ---------------- 测速 ----------------
float w[4] = {0, 0, 0, 0};                              // 滤波后轮速 rad/s
long cPrev[4] = {0, 0, 0, 0};
void measure(float dt) {
  long c[4];
  noInterrupts();
  for (uint8_t i = 0; i < 4; i++) c[i] = cnt[i];
  interrupts();
  for (uint8_t i = 0; i < 4; i++) {
    float raw = (c[i] - cPrev[i]) * (TWO_PI / CPR) / dt;
    cPrev[i] = c[i];
    w[i] += 0.5f * (raw - w[i]);
  }
}

// ---------------- 转速 PI（自整定结果） ----------------
float Kp_[4] = {1, 1, 1, 1};                            // rad/s per PWM 的静态增益
float Kc[4] = {8, 8, 8, 8}, Ti[4] = {0.1f, 0.1f, 0.1f, 0.1f}, I_[4] = {0, 0, 0, 0}, u_[4] = {0, 0, 0, 0};
float WLIM = 12.0f;                                     // 轮速上限（辨识后取 min(12, 0.85·ωmax)）
void pi(uint8_t i, float wr, float dt) {
  float e = wr - w[i];
  float ff = wr / Kp_[i];
  float v = ff + Kc[i] * (e + I_[i]);
  bool sat = fabs(v) > 255.0f;
  if (!sat || (v > 0) != (e > 0)) I_[i] += e * dt / Ti[i];   // 条件积分抗饱和
  v = ff + Kc[i] * (e + I_[i]);
  u_[i] = constrain(v, -255.0f, 255.0f);
  drive(i, u_[i]);
}

// ---------------- 上电辨识与继电反馈自整定 ----------------
float tuneKu[4], tuneTu[4], tuneTau[4], tuneL[4];
void tune() {
  Serial.println(F("# 上电辨识：PWM=180 开环，测静态增益与极性"));
  for (uint8_t i = 0; i < 4; i++) { pol[i] = 1; I_[i] = 0; }
  unsigned long t0 = millis(), tl = micros();
  float acc[4] = {0, 0, 0, 0}; int n = 0;
  while (millis() - t0 < 900) {
    if (micros() - tl >= 10000) {
      float dt = (micros() - tl) * 1e-6f; tl = micros();
      measure(dt);
      for (uint8_t i = 0; i < 4; i++) drive(i, 180);
      if (millis() - t0 > 600) { for (uint8_t i = 0; i < 4; i++) acc[i] += w[i]; n++; }
    }
  }
  for (uint8_t i = 0; i < 4; i++) {
    float wm = acc[i] / n;
    pol[i] = wm >= 0 ? 1 : -1;
    Kp_[i] = fabs(wm) / 180.0f;
    if (Kp_[i] < 1e-3f) Kp_[i] = 1e-3f;
  }
  for (uint8_t i = 0; i < 4; i++) drive(i, 0);
  delay(400);
  // 继电反馈（带滞环）：u = ub ± h，围绕设定 w0 振荡
  Serial.println(F("# 继电反馈自整定：h=60 PWM，滞环 eps=0.3 rad/s"));
  const float h = 60.0f, eps = 0.3f;
  float w0[4], ub[4]; int8_t rs[4];
  float wmax[4], wmin[4]; unsigned long tUp[4]; float per[4]; int nUp[4];
  for (uint8_t i = 0; i < 4; i++) {
    w0[i] = 120.0f * Kp_[i]; ub[i] = 120.0f; rs[i] = 1;
    wmax[i] = -1e9; wmin[i] = 1e9; tUp[i] = 0; per[i] = 0; nUp[i] = 0;
  }
  t0 = millis(); tl = micros();
  while (millis() - t0 < 3000) {
    if (micros() - tl >= 10000) {
      float dt = (micros() - tl) * 1e-6f; tl = micros();
      measure(dt);
      unsigned long tm = millis() - t0;
      for (uint8_t i = 0; i < 4; i++) {
        float e = w0[i] - w[i];
        int8_t old = rs[i];
        if (e > eps) rs[i] = 1; else if (e < -eps) rs[i] = -1;
        drive(i, ub[i] + rs[i] * h);
        if (tm > 1200) {                                 // 跳过起振段
          if (w[i] > wmax[i]) wmax[i] = w[i];
          if (w[i] < wmin[i]) wmin[i] = w[i];
          if (rs[i] == 1 && old == -1) {                 // 继电器上翻沿计周期
            if (tUp[i]) { per[i] += (tm - tUp[i]); nUp[i]++; }
            tUp[i] = tm;
          }
        }
      }
      Serial.print(F("R,")); Serial.print(tm); Serial.print(',');
      Serial.print(w0[0], 2); Serial.print(','); Serial.print(w[0], 3); Serial.print(',');
      Serial.println((int)(ub[0] + rs[0] * h));
    }
  }
  for (uint8_t i = 0; i < 4; i++) drive(i, 0);
  float wmx = 0;
  for (uint8_t i = 0; i < 4; i++) {
    float a = 0.5f * (wmax[i] - wmin[i]);
    float Tu = nUp[i] ? per[i] / nUp[i] * 1e-3f : 0.1f;
    float Ku = 4.0f * h / (PI * sqrt(max(a * a - eps * eps, 1e-4f)));
    float wu = TWO_PI / Tu;
    float KK = Kp_[i] * Ku;
    float tau = KK > 1.0f ? sqrt(KK * KK - 1.0f) / wu : 0.05f;
    float L = (PI - asin(min(eps / a, 1.0f)) - atan(tau * wu)) / wu;
    L = constrain(L, 0.005f, 0.2f);
    // SIMC：τc = max(L, 0.03 s)
    float tc = max(L, 0.03f);
    Kc[i] = tau / (Kp_[i] * (tc + L));
    Ti[i] = min(tau, 4.0f * (tc + L));
    tuneKu[i] = Ku; tuneTu[i] = Tu; tuneTau[i] = tau; tuneL[i] = L;
    wmx += Kp_[i] * 255.0f / 4.0f;
    Serial.print(F("ID,")); Serial.print(i + 1); Serial.print(',');
    Serial.print(pol[i]); Serial.print(','); Serial.print(Kp_[i], 4); Serial.print(',');
    Serial.print(a, 3); Serial.print(','); Serial.print(Tu, 3); Serial.print(',');
    Serial.print(Ku, 2); Serial.print(','); Serial.print(tau, 3); Serial.print(',');
    Serial.print(L, 3); Serial.print(','); Serial.print(Kc[i], 2); Serial.print(',');
    Serial.println(Ti[i], 3);
  }
  WLIM = min(12.0f, 0.85f * wmx);
  Serial.print(F("# 轮速上限 WLIM=")); Serial.println(WLIM, 2);
  // 以整定后的 PI 闭环制动到零速并保持 1 s
  t0 = millis(); tl = micros();
  while (millis() - t0 < 1000) {
    if (micros() - tl >= 10000) {
      float dt = (micros() - tl) * 1e-6f; tl = micros();
      measure(dt);
      for (uint8_t i = 0; i < 4; i++) pi(i, 0.0f, dt);
    }
  }
  for (uint8_t i = 0; i < 4; i++) I_[i] = 0;
}

// ---------------- 指令、限幅与逆运动学 ----------------
float cmd[3] = {0, 0, 0}, ref[3] = {0, 0, 0};          // 目标与斜坡后指令 (vx, vy, wz)
float dc[4] = {0, 0, 0, 0}, de[4] = {0, 0, 0, 0};       // 指令转角、舵机转角估计（限速模型）
float wr[4] = {0, 0, 0, 0};
float distCm = 400.0f, gObs = 1.0f, kSat = 1.0f;
int mode = 0; bool demo = true; unsigned long demoT0 = 0;

void ramp(float dt) {
  for (uint8_t k = 0; k < 3; k++) {
    float lim = (k < 2 ? AMAX : ALMAX) * dt;
    ref[k] += constrain(cmd[k] - ref[k], -lim, lim);
  }
}
void ik(float dt) {
  // 超声波速度调节：前进时距离 70 cm 起按比例减速，25 cm 停车（整体等比缩放以保持瞬心）
  float vx = ref[0], vy = ref[1], wz = ref[2];
  gObs = 1.0f;
  if (vx > 0.02f) gObs = constrain((distCm - 25.0f) / 45.0f, 0.0f, 1.0f);
  vx *= gObs; vy *= gObs; wz *= gObs;
  float mx = 0;
  for (uint8_t i = 0; i < 4; i++) {
    float ux = vx - wz * WY[i], uy = vy + wz * WX[i];
    float s = sqrt(ux * ux + uy * uy);
    if (s > 0.02f) {
      float d = atan2(uy, ux);
      if (d > DLIM) { d -= PI; s = -s; }                // 转角翻转：保持在舵机行程内
      else if (d < -DLIM) { d += PI; s = -s; }
      dc[i] = d;
    } else s = 0;                                       // 低速保持转角
    float step = STEER_RATE * dt;                       // 舵机限速模型
    de[i] += constrain(dc[i] - de[i], -step, step);
    float c = cos(dc[i] - de[i]);
    wr[i] = (fabs(dc[i] - de[i]) < 0.785f) ? s / RW * c : 0.0f;   // 转向先于驱动
    mx = max(mx, fabs(wr[i]));
  }
  kSat = mx > WLIM ? WLIM / mx : 1.0f;                  // 等比限幅
  for (uint8_t i = 0; i < 4; i++) { wr[i] *= kSat; steer(i, de[i]); }
}

// 演示序列：{时长 s, 模式号, vx, vy, wz}；模式 0 静止 1 直行 2 阿克曼 3 蟹行 4 反相 5 自旋 6 避障直行 7 高速反相
const float SEQ[][5] = {
  {2.0f, 0, 0, 0, 0},
  {4.0f, 1, 0.6f, 0, 0},
  {1.5f, 0, 0, 0, 0},
  {4.0f, 3, 0.4f, 0.4f, 0},
  {1.5f, 0, 0, 0, 0},
  {4.0f, 2, 0.5f, 0.145f, 0.5f},
  {1.5f, 0, 0, 0, 0},
  {4.0f, 4, 0.5f, 0, 0.8f},
  {1.5f, 0, 0, 0, 0},
  {4.0f, 5, 0, 0, 1.0f},
  {1.5f, 0, 0, 0, 0},
  {4.0f, 7, 1.1f, 0, 1.2f},                             // 高速反相转弯：外侧轮超限，检验等比限幅
  {1.5f, 0, 0, 0, 0},
  {14.0f, 6, 0.6f, 0, 0},                               // 避障段：拖动 HC-SR04 距离
  {2.0f, 0, 0, 0, 0},
};
const uint8_t NSEQ = sizeof(SEQ) / sizeof(SEQ[0]);
void runDemo() {
  float t = (millis() - demoT0) * 1e-3f, acc = 0;
  for (uint8_t k = 0; k < NSEQ; k++) {
    acc += SEQ[k][0];
    if (t < acc) { mode = (int)SEQ[k][1]; cmd[0] = SEQ[k][2]; cmd[1] = SEQ[k][3]; cmd[2] = SEQ[k][4]; return; }
  }
  demo = false; mode = 0; cmd[0] = cmd[1] = cmd[2] = 0;
  Serial.println(F("# 演示结束"));
}

// ---------------- 串口指令 ----------------
char buf[48]; uint8_t nb = 0;
void parse() {
  buf[nb] = 0;
  char *p = buf;
  while (*p == ' ') p++;
  char c = toupper(*p);
  if (c == 'V') {                                       // V vx vy wz
    char *q = p + 1;
    for (uint8_t k = 0; k < 3; k++) cmd[k] = (float)strtod(q, &q);
    cmd[0] = constrain(cmd[0], -VMAX, VMAX); cmd[1] = constrain(cmd[1], -VMAX, VMAX);
    cmd[2] = constrain(cmd[2], -1.5f, 1.5f);
    demo = false; mode = 9;
    Serial.println(F("# OK V"));
  } else if (c == 'S') { demo = false; mode = 0; cmd[0] = cmd[1] = cmd[2] = 0; ref[0] = ref[1] = ref[2] = 0; Serial.println(F("# STOP")); }
  else if (c == 'D') { demo = true; demoT0 = millis(); Serial.println(F("# DEMO")); }
  else if (c == 'T') { tune(); }
  else if (c == 'K') {
    for (uint8_t i = 0; i < 4; i++) {
      Serial.print(F("# w")); Serial.print(i + 1); Serial.print(F(" Kc=")); Serial.print(Kc[i], 2);
      Serial.print(F(" Ti=")); Serial.println(Ti[i], 3);
    }
  } else Serial.println(F("# ? 指令：V vx vy wz | S | D | T | K"));
}
void serialIn() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { if (nb) parse(); nb = 0; }
    else if (nb < sizeof(buf) - 1) buf[nb++] = ch;
  }
}

// ---------------- 超声波（非阻塞） ----------------
unsigned long tSonar = 0;
void sonar() {
  if (echoNew) {
    noInterrupts(); unsigned long wd = echoW; echoNew = false; interrupts();
    float d = wd / 58.0f;
    if (d > 2.0f && d < 400.0f) distCm = d;
  }
  if (millis() - tSonar >= 60) {
    tSonar = millis();
    digitalWrite(TRIG, HIGH); delayMicroseconds(10); digitalWrite(TRIG, LOW);
  }
}

// ---------------- 主程序 ----------------
unsigned long tCtl = 0, tTx = 0, tStart = 0;
void setup() {
  Serial.begin(115200);
  for (uint8_t i = 0; i < 4; i++) {
    pinMode(PWM_P[i], OUTPUT); pinMode(IN1[i], OUTPUT); pinMode(IN2[i], OUTPUT);
    pinMode(ENC_A[i], INPUT_PULLUP);
    sv[i].attach(SERVO_P[i]); steer(i, 0);
  }
  pinMode(A8, INPUT_PULLUP); pinMode(A9, INPUT_PULLUP); pinMode(A10, INPUT_PULLUP); pinMode(A11, INPUT_PULLUP);
  pinMode(A12, INPUT); pinMode(TRIG, OUTPUT);
  pinMode(STBY1, OUTPUT); pinMode(STBY2, OUTPUT);
  digitalWrite(STBY1, HIGH); digitalWrite(STBY2, HIGH);
  attachInterrupt(digitalPinToInterrupt(ENC_A[0]), isrA0, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[1]), isrA1, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[2]), isrA2, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENC_A[3]), isrA3, CHANGE);
  pinkPrev = PINK;
  PCMSK2 = 0x1F; PCICR |= (1 << PCIE2);
  Serial.println(F("# 4WS 巡检机器人下位机 v1.0  (Mega2560, 100 Hz 控制 / 20 Hz 回传)"));
  tune();
  Serial.println(F("H,t_ms,mode,vx,vy,wz,dist_cm,g_obs,k_sat,d1,d2,d3,d4,wr1,w1,wr2,w2,wr3,w3,wr4,w4,u1,u2,u3,u4"));
  tStart = millis(); demoT0 = millis(); tCtl = micros(); tTx = millis();
}

void loop() {
  serialIn();
  sonar();
  if (micros() - tCtl >= 10000) {                       // 100 Hz 控制周期
    float dt = (micros() - tCtl) * 1e-6f; tCtl = micros();
    if (demo) runDemo();
    ramp(dt);
    ik(dt);
    measure(dt);
    for (uint8_t i = 0; i < 4; i++) pi(i, wr[i], dt);
  }
  if (millis() - tTx >= 50) {                           // 20 Hz 状态回传
    tTx += 50;
    Serial.print(F("S,")); Serial.print(millis() - tStart); Serial.print(','); Serial.print(mode); Serial.print(',');
    Serial.print(ref[0], 3); Serial.print(','); Serial.print(ref[1], 3); Serial.print(','); Serial.print(ref[2], 3); Serial.print(',');
    Serial.print(distCm, 1); Serial.print(','); Serial.print(gObs, 2); Serial.print(','); Serial.print(kSat, 3);
    for (uint8_t i = 0; i < 4; i++) { Serial.print(','); Serial.print(de[i] * 57.2958f, 1); }
    for (uint8_t i = 0; i < 4; i++) { Serial.print(','); Serial.print(wr[i], 2); Serial.print(','); Serial.print(w[i], 2); }
    for (uint8_t i = 0; i < 4; i++) { Serial.print(','); Serial.print((int)u_[i]); }
    Serial.println();
  }
}
