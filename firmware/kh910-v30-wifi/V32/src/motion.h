#pragma once
#include "soc/soc.h"
#include "soc/gpio_reg.h"
#include "reva_pins.h"

namespace motion {
static_assert(reva::ENC_A==5 && reva::ENC_B==6 && reva::ENC_BP==7);
static portMUX_TYPE lock=portMUX_INITIALIZER_UNLOCKED;
static volatile uint32_t pos=0,neg=0,bad=0,belt=0;
static volatile uint8_t previous,kl;
static volatile uint32_t kEdges=0,lEdges=0;
static_assert(reva::KH910_R_K==17 && reva::KH910_R_L==18);
static void IRAM_ATTR endEdge(){
  portENTER_CRITICAL_ISR(&lock);
  uint8_t now=(REG_READ(GPIO_IN_REG)>>17)&3;
  if((now^kl)&1)kEdges=kEdges+1;
  if((now^kl)&2)lEdges=lEdges+1;
  kl=now;
  portEXIT_CRITICAL_ISR(&lock);
}
static DRAM_ATTR int8_t delta[16]={0,1,-1,0,-1,0,0,1,1,0,0,-1,0,-1,1,0};

static void IRAM_ATTR edge(){
  portENTER_CRITICAL_ISR(&lock);
  uint8_t now=(REG_READ(GPIO_IN_REG)>>5)&7;
  uint8_t old=previous;
  previous=now;
  int d=delta[((old&3)<<2)|(now&3)];
  if(d>0)pos=pos+1;
  if(d<0)neg=neg+1;
  if(((old^now)&3)==3)bad=bad+1;
  if((old^now)&4)belt=belt+1;
  portEXIT_CRITICAL_ISR(&lock);
}

static void begin(){
  pinMode(reva::KH910_R_K,INPUT);
  pinMode(reva::KH910_R_L,INPUT);
  kl=(REG_READ(GPIO_IN_REG)>>17)&3;
  attachInterrupt(reva::KH910_R_K,endEdge,CHANGE);
  attachInterrupt(reva::KH910_R_L,endEdge,CHANGE);
  previous=(REG_READ(GPIO_IN_REG)>>5)&7;
  for(int pin:{reva::ENC_A,reva::ENC_B,reva::ENC_BP})attachInterrupt(pin,edge,CHANGE);
}
struct Range {
  int lo=4096, hi=-1, value=0;
  void sample(int pin){
    value=analogRead(pin);
    if(value<lo)lo=value;
    if(value>hi)hi=value;
  }
};
static uint16_t minL=4095,maxL=0,minR=4095,maxR=0;
static void service(){
  static Range left,right;
  static uint32_t epoch=0,last=0,samples=0,stamp=0,gap=0;
  if(epoch!=station::releases){
    epoch=station::releases;
    portENTER_CRITICAL(&lock);
    pos=0;neg=0;bad=0;belt=0;kEdges=0;lEdges=0;
    kl=(REG_READ(GPIO_IN_REG)>>17)&3;
    previous=(REG_READ(GPIO_IN_REG)>>5)&7;
    portEXIT_CRITICAL(&lock);
    left={};right={};samples=0;gap=0;
  }
  uint32_t now=millis();
  if(samples && now-stamp>gap)gap=now-stamp;
  stamp=now;
  left.sample(reva::HALL_L_ADC);
  right.sample(reva::HALL_R_ADC);
  if(left.value<minL)minL=left.value;
  if(left.value>maxL)maxL=left.value;
  if(right.value<minR)minR=right.value;
  if(right.value>maxR)maxR=right.value;
  ++samples;
  if(now-last<200 || !WiFi.isConnected())return;
  last=now;
  portENTER_CRITICAL(&lock);
  uint32_t p=pos,n=neg,b=bad,t=belt;
  uint8_t state=previous,ends=kl;
  uint32_t k=kEdges,l=lEdges;
  portEXIT_CRITICAL(&lock);
  auto& out=station::udp;
  if(out.beginPacket(WiFi.broadcastIP(),49106)){
    out.printf("V30-MOTION-1 %u %u %u %u %u %u %u %d %d %d %d %d %d %u %u %u %u %u",
      unsigned(now),unsigned(epoch),unsigned(p),unsigned(n),unsigned(b),unsigned(t),
      unsigned(state),left.value,left.lo,left.hi,right.value,right.lo,right.hi,
      unsigned(samples),unsigned(gap),unsigned(ends),unsigned(k),unsigned(l));
    out.endPacket();
  }
}
}
