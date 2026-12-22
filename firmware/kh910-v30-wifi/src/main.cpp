// Stage 6 read-only MCP23017 address probe. GPL-3.0-or-later.
// Do not use as a knitting-machine controller.
#include <Arduino.h>
#include "protocol.h"
#include "ayab_station.h"
#include "reva_i2c.h"
#include "reva_pins.h"
#include "motion.h"
#include "pattern_sim.h"

namespace {
constexpr uint8_t REQ_I2C_PROBE = 0xF0;
constexpr uint8_t CNF_I2C_PROBE = 0xF1;
constexpr uint8_t REQ_INPUT_SNAPSHOT = 0xF2;
constexpr uint8_t CNF_INPUT_SNAPSHOT = 0xF3;
constexpr uint8_t REQ_MCP_REGISTERS = 0xF4;
constexpr uint8_t CNF_MCP_REGISTERS = 0xF5;
constexpr uint8_t INPUT_SNAPSHOT_VERSION = 1;
constexpr uint8_t MCP23017_ADDRESS = 0x20;

ayab::Decoder decoder;
bool i2cInitialized = false;

void sendSlip(const uint8_t* data, size_t length) {
  Serial.write(ayab::END);
  for (size_t i = 0; i < length; ++i) {
    if (data[i] == ayab::END) {
      Serial.write(ayab::ESC);
      Serial.write(ayab::ESC_END);
    } else if (data[i] == ayab::ESC) {
      Serial.write(ayab::ESC);
      Serial.write(ayab::ESC_ESC);
    } else {
      Serial.write(data[i]);
    }
  }
  Serial.write(ayab::END);
}

void sendInputSnapshot() {
  pinMode(reva::HALL_L_ADC, INPUT);
  pinMode(reva::HALL_R_ADC, INPUT);
  pinMode(reva::MACHINE_PWR_SENSE, INPUT);
  pinMode(reva::ENC_A, INPUT);
  pinMode(reva::ENC_B, INPUT);
  pinMode(reva::ENC_BP, INPUT);
  pinMode(reva::USER_BUTTON, INPUT);
  analogReadResolution(12);

  const uint16_t hallLeft = static_cast<uint16_t>(analogRead(reva::HALL_L_ADC));
  const uint16_t hallRight = static_cast<uint16_t>(analogRead(reva::HALL_R_ADC));
  const uint16_t machinePower = static_cast<uint16_t>(analogRead(reva::MACHINE_PWR_SENSE));
  const uint8_t digitalMask =
      (digitalRead(reva::ENC_A) ? 1 : 0) |
      (digitalRead(reva::ENC_B) ? 2 : 0) |
      (digitalRead(reva::ENC_BP) ? 4 : 0) |
      (digitalRead(reva::USER_BUTTON) ? 8 : 0);
  const uint8_t response[] = {
      CNF_INPUT_SNAPSHOT,
      INPUT_SNAPSHOT_VERSION,
      static_cast<uint8_t>(hallLeft & 0xFF),
      static_cast<uint8_t>(hallLeft >> 8),
      static_cast<uint8_t>(hallRight & 0xFF),
      static_cast<uint8_t>(hallRight >> 8),
      static_cast<uint8_t>(machinePower & 0xFF),
      static_cast<uint8_t>(machinePower >> 8),
      digitalMask,
  };
  sendSlip(response, sizeof(response));
}

bool readMcpRegister(uint8_t reg, uint8_t& value) {
  Wire.beginTransmission(MCP23017_ADDRESS);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(MCP23017_ADDRESS, static_cast<uint8_t>(1)) != 1) return false;
  value = static_cast<uint8_t>(Wire.read());
  return true;
}

void snapshot(uint8_t (&response)[13]) {
  response[0]=CNF_MCP_REGISTERS;
  response[1]=INPUT_SNAPSHOT_VERSION;
  response[2]=MCP23017_ADDRESS;
  const bool configurationRead =
      readMcpRegister(0x00, response[3]) &&
      readMcpRegister(0x01, response[4]) &&
      readMcpRegister(0x0A, response[5]) &&
      readMcpRegister(0x04, response[6]) &&
      readMcpRegister(0x05, response[7]) &&
      readMcpRegister(0x0C, response[8]) &&
      readMcpRegister(0x0D, response[9]);

  if (configurationRead) {
    response[12] |= 0x01;
    if (response[3] == 0xFF && response[4] == 0xFF &&
        response[5] == 0 && response[6] == 0 && response[7] == 0 &&
        readMcpRegister(0x12, response[10]) &&
        readMcpRegister(0x13, response[11])) {
      response[12] |= 0x02;
    }
  }
}

void sendMcpRegisters() {
  if (!i2cInitialized) {
    reva::initI2C0();
    i2cInitialized = true;
  }
  uint8_t response[13]{};
  snapshot(response);
  sendSlip(response, sizeof(response));
}

// One transaction sequence per boot. Repeat the cached report, never poll the bus.
void benchMcp() {
  static uint32_t sampled=0, last=0;
  static uint8_t data[13]{};
  static bool ack=false;
  uint32_t now=millis();
  if (!WiFi.isConnected() || now<8000 || now-last<2000) return;
  last=now;
  if (!sampled) {
    sampled=now;
    if (!i2cInitialized) {
      reva::initI2C0();
      i2cInitialized=true;
    }
    Wire.setTimeOut(50);
    ack=reva::probeI2C0(MCP23017_ADDRESS);
    if (ack) snapshot(data);
  }
  auto& out=station::udp;
  if (out.beginPacket(WiFi.broadcastIP(),49106)) {
    out.printf("V30-MCP-1 %lu %02x %u ",(unsigned long)sampled,MCP23017_ADDRESS,unsigned(ack));
    for (auto value:data) out.printf("%02x",unsigned(value));
    out.endPacket();
  }
}

void onPacket(const uint8_t* packet, size_t length) {
  if(station::command(packet,length,sendSlip))return;
  if (length == 1 && packet[0] == REQ_I2C_PROBE) {
    if (!i2cInitialized) {
      reva::initI2C0();
      i2cInitialized = true;
    }

    const bool acknowledged = reva::probeI2C0(MCP23017_ADDRESS);
    const uint8_t response[] = {
        CNF_I2C_PROBE,
        MCP23017_ADDRESS,
        static_cast<uint8_t>(acknowledged ? 1 : 0),
    };
    sendSlip(response, sizeof(response));
    return;
  }

  if (length == 1 && packet[0] == REQ_INPUT_SNAPSHOT) {
    sendInputSnapshot();
    return;
  }

  if (length == 1 && packet[0] == REQ_MCP_REGISTERS) {
    sendMcpRegisters();
    return;
  }

  uint8_t response[22]{};
  const size_t responseLength = ayab::handle(packet, length, response, sizeof(response));
  if (responseLength) sendSlip(response, responseLength);
}
}

void setup() {
  Serial.begin(115200); for(int i:{1,2,4,5,6,7,36})pinMode(i,INPUT); motion::begin(); station::begin();
}

void loop() { station::service();
  benchMcp();
  motion::service();
  pattern_sim::service();
  while (Serial.available()) {
    decoder.feed(static_cast<uint8_t>(Serial.read()), onPacket);
  }
  delay(1);
}




