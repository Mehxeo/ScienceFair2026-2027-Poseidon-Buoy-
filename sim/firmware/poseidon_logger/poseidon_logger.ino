/*
  POSEIDON field logger  (AI-generated, Claude, Nov 2026 - disclose on Form 2A)
  Board : Adafruit Feather ESP32-S3 (or any ESP32) + Adalogger FeatherWing (microSD + RTC)
  Logs at 100 Hz to microSD, one CSV per power-up:

    t_us, qw,qx,qy,qz, ax,ay,az, gx,gy,gz, enc1_raw, enc2_raw, v_load, i_load_mA, flags

  Sensors (all I2C):
    BNO085  (Adafruit 4754)  mounted AT THE PENDULUM HINGE, axes: x = forward (toward the waves),
            z = up when the buoy is level. Logs Game Rotation Vector (quaternion, no magnetometer:
            a steel keel would corrupt magnetic heading), raw accelerometer (includes gravity),
            calibrated gyro.
    AS5600  magnetic encoder #1 on hinge 1 (upper arm vs hull)           -> Wire  (0x36)
    AS5600  magnetic encoder #2 on the elbow (lower arm vs upper arm)     -> Wire1 (0x36), optional
    INA219  (Adafruit 904) high side of the LOAD resistor after the bridge: load voltage + current

  Why these: field_analysis.py feeds the measured hinge motion into the same model used in the
  simulations and predicts the electrical energy, then compares with what the INA219 measured.
  The encoders let you compare predicted vs measured pendulum ANGLES too (much stronger test).

  Libraries (Arduino Library Manager): Adafruit BNO08x, Adafruit INA219, SD (built in), RTClib.
  Wiring: STEMMA QT chain for BNO085 + INA219 + AS5600 #1 on Wire (SDA/SCL);
          AS5600 #2 on Wire1 (pins below). LED = status. Button on BUTTON_PIN = event marker.
*/
#include <Wire.h>
#include <SPI.h>
#include <SD.h>
#include <Adafruit_BNO08x.h>
#include <Adafruit_INA219.h>
#include <RTClib.h>

// ---------------- pins (Feather ESP32-S3 + Adalogger) ----------------
const int SD_CS = 10;          // Adalogger FeatherWing CS on Feather ESP32-S3
const int WIRE1_SDA = 5;       // second I2C bus for elbow encoder (change to suit)
const int WIRE1_SCL = 6;
const int BUTTON_PIN = 9;      // to GND, internal pull-up; press = event marker in flags
const int LED = LED_BUILTIN;

const uint32_t PERIOD_US = 10000;      // 100 Hz
const uint8_t AS5600_ADDR = 0x36;

Adafruit_BNO08x bno;
sh2_SensorValue_t sv;
Adafruit_INA219 ina;
RTC_PCF8523 rtc;
File logf;

float q[4] = {1, 0, 0, 0}, acc[3] = {0, 0, 0}, gyr[3] = {0, 0, 0};
bool have_enc2 = false, have_rtc = false;
uint32_t lines = 0, dropped = 0;

static int readAS5600(TwoWire &bus) {           // 12-bit raw angle, -1 on error
  bus.beginTransmission(AS5600_ADDR);
  bus.write(0x0C);                              // RAW ANGLE register (high byte)
  if (bus.endTransmission(false) != 0) return -1;
  if (bus.requestFrom((int)AS5600_ADDR, 2) != 2) return -1;
  int hi = bus.read(), lo = bus.read();
  return ((hi & 0x0F) << 8) | lo;
}

static void fail(int blinks) {                  // blink code forever: 2 = SD, 3 = IMU, 4 = INA219
  while (true) {
    for (int i = 0; i < blinks; i++) { digitalWrite(LED, HIGH); delay(150); digitalWrite(LED, LOW); delay(150); }
    delay(1000);
  }
}

static void enableReports() {
  bno.enableReport(SH2_GAME_ROTATION_VECTOR, 10000);   // us
  bno.enableReport(SH2_ACCELEROMETER, 10000);
  bno.enableReport(SH2_GYROSCOPE_CALIBRATED, 10000);
}

void setup() {
  pinMode(LED, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  Serial.begin(115200);
  Wire.begin();
  Wire.setClock(400000);
  Wire1.begin(WIRE1_SDA, WIRE1_SCL, 400000);

  if (!SD.begin(SD_CS)) fail(2);
  if (!bno.begin_I2C()) fail(3);
  enableReports();
  if (!ina.begin()) fail(4);
  ina.setCalibration_32V_1A();                 // pick the range that matches your load current
  have_enc2 = readAS5600(Wire1) >= 0;
  have_rtc = rtc.begin();

  // new file each power-up: LOG000.CSV, LOG001.CSV, ...
  char name[16];
  for (int i = 0; i < 1000; i++) {
    snprintf(name, sizeof(name), "/LOG%03d.CSV", i);
    if (!SD.exists(name)) break;
  }
  logf = SD.open(name, FILE_WRITE);
  if (!logf) fail(2);
  // header comment lines start with '#': field_analysis.py reads them as metadata
  logf.println("# POSEIDON logger v1, 100 Hz, IMU at hinge (x fwd, z up), enc counts 0-4095");
  if (have_rtc) {
    DateTime n = rtc.now();
    logf.printf("# start_utc %04d-%02d-%02dT%02d:%02d:%02d\n", n.year(), n.month(), n.day(), n.hour(), n.minute(), n.second());
  }
  logf.printf("# elbow_encoder %s\n", have_enc2 ? "yes" : "no");
  logf.println("t_us,qw,qx,qy,qz,ax,ay,az,gx,gy,gz,enc1_raw,enc2_raw,v_load,i_load_mA,flags");
  logf.flush();
  Serial.printf("logging to %s\n", name);
}

void loop() {
  static uint32_t next = micros();
  static uint32_t lastFlush = millis();

  // drain every IMU report that has arrived (they come asynchronously)
  if (bno.wasReset()) enableReports();
  while (bno.getSensorEvent(&sv)) {
    switch (sv.sensorId) {
      case SH2_GAME_ROTATION_VECTOR:
        q[0] = sv.un.gameRotationVector.real; q[1] = sv.un.gameRotationVector.i;
        q[2] = sv.un.gameRotationVector.j;    q[3] = sv.un.gameRotationVector.k; break;
      case SH2_ACCELEROMETER:
        acc[0] = sv.un.accelerometer.x; acc[1] = sv.un.accelerometer.y; acc[2] = sv.un.accelerometer.z; break;
      case SH2_GYROSCOPE_CALIBRATED:
        gyr[0] = sv.un.gyroscope.x; gyr[1] = sv.un.gyroscope.y; gyr[2] = sv.un.gyroscope.z; break;
    }
  }

  uint32_t now = micros();
  if ((int32_t)(now - next) < 0) return;
  if ((int32_t)(now - next) > (int32_t)PERIOD_US) { dropped++; next = now; }   // fell behind: record it
  next += PERIOD_US;

  int e1 = readAS5600(Wire);
  int e2 = have_enc2 ? readAS5600(Wire1) : -1;
  float v = ina.getBusVoltage_V();
  float i = ina.getCurrent_mA();
  uint8_t flags = (digitalRead(BUTTON_PIN) == LOW ? 1 : 0) | (dropped ? 2 : 0);

  logf.printf("%lu,%.5f,%.5f,%.5f,%.5f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d,%d,%.4f,%.3f,%u\n",
              (unsigned long)now, q[0], q[1], q[2], q[3], acc[0], acc[1], acc[2],
              gyr[0], gyr[1], gyr[2], e1, e2, v, i, flags);
  lines++;
  digitalWrite(LED, (lines / 50) % 2);         // slow blink = logging OK
  if (millis() - lastFlush > 2000) { logf.flush(); lastFlush = millis(); }   // lose at most 2 s on power cut
}
