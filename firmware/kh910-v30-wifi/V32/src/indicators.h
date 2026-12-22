#pragma once
#include <esp_system.h>
#include "reva_pins.h"

// Local bench indicators only. Never address the expander or machine pins.
namespace indicators {
constexpr uint8_t lamps[]={reva::LED_RED,reva::LED_GREEN,reva::LED_YELLOW};
constexpr uint8_t sound=reva::BUZZER;
static uint32_t started, lastReport, seen, runs;
static bool running, automatic;
static unsigned step, lampMask, chirps, errors;

static void begin(){
  for(auto pin:lamps){
    pinMode(pin,OUTPUT_OPEN_DRAIN);
    digitalWrite(pin,HIGH);
  }
  pinMode(sound,OUTPUT);
  digitalWrite(sound,LOW);
  automatic=esp_reset_reason()==ESP_RST_SW;
}
static void beep(){
  // Bound the pulse locally so an OTA or reconnect cannot prolong it.
  if(ledcAttach(sound,2700,8)){
    if(ledcWrite(sound,128)){
      delay(160);
      ++chirps;
    } else ++errors;
    if(!ledcWrite(sound,0))++errors;
    if(!ledcDetach(sound))++errors;
  } else ++errors;
  pinMode(sound,OUTPUT);
  digitalWrite(sound,LOW);
}
static void service(){
  uint32_t now=millis();
  bool released=station::releases!=seen;
  seen=station::releases;
  if(!running && (released || (automatic && now>=15000))){
    automatic=false;
    started=now;
    running=true;
    ++runs;
    step=lampMask=chirps=errors=0;
  }
  if(running){
    static constexpr uint16_t times[]={0,1600,2200,3800,4400,6000,6700,7200,7700};
    if(now-started>=times[step]){
      if(step<6){
        unsigned index=step/2;
        uint8_t pin=lamps[index];
        bool off=step%2;
        digitalWrite(pin,off?HIGH:LOW);
        delayMicroseconds(100);
        if(!off){
          if(digitalRead(pin)==LOW)lampMask|=1u<<index;
          else ++errors;
        }
      }else if(step<8)beep();
      else{
        for(auto pin:lamps)digitalWrite(pin,HIGH);
        digitalWrite(sound,LOW);
        running=false;
      }
      ++step;
    }
  }
  if(WiFi.isConnected() && now-lastReport>=500){
    lastReport=now;
    auto& out=station::udp;
    if(out.beginPacket(WiFi.broadcastIP(),49106)){
      out.printf("V30-PANEL-1 %lu %lu %u %u %u %u",(unsigned long)now,
        (unsigned long)runs,step,lampMask,chirps,errors);
      out.endPacket();
    }
  }
}
}


