#pragma once
#include <stdint.h>
// No hardware interface. Each row is a 200-bit selection, bottom first.
// The user measures a complete left-to-right traverse, including its margins.
// Index is normalized travel, never a calibrated actuator address.
namespace shadow {
enum State:uint8_t { IDLE, RUN, COMPLETE, BUTTON, ENCODER, REVERSED, TIMEOUT, LOST, OVERRUN, MEASURE };
struct Sample { uint32_t plus,minus,bad,presses,releases,ms; };
struct Tracker {
  State state=IDLE;
  Sample prev{};
  uint32_t activity=0,heartbeat=0,span=0,travel=0;
  uint16_t total=0,finished=0;
  bool positive=true;
  uint8_t hits[25]{};
  bool active() const {return state==RUN || state==MEASURE;}
  void start(Sample s,uint32_t width,bool sign,uint16_t height){
    *this=Tracker{};
    if(!height || height>1024 || width>1000000 || (width && width<200))return;
    state=width?RUN:MEASURE; prev=s; activity=heartbeat=s.ms;
    span=width;positive=sign;total=height;
  }
  bool right() const {return !(finished&1);}
  unsigned position()const{
    if(!span)return 0;
    unsigned steps=travel>=span?199:(travel*200/span);
    return right()?steps:199-steps;
  }
  void sample(Sample s,const uint8_t rows[][25]){
    if(!active())return;
    uint32_t p=s.plus-prev.plus,m=s.minus-prev.minus;
    if(s.presses!=prev.presses || s.releases!=prev.releases){state=BUTTON;return;}
    if(s.ms-heartbeat>2500){state=LOST;return;}
    if(s.ms-activity>30000){state=TIMEOUT;return;}
    if(s.bad!=prev.bad || (p && m)){state=ENCODER;return;}
    prev=s;
    if(!p && !m)return;
    activity=s.ms;
    if(state==MEASURE){
      if(!travel)positive=p!=0;
      if((p!=0)!=positive){state=REVERSED;return;}
      if(p+m>1000000-travel){state=OVERRUN;return;}
      travel+=p+m;return;
    }
    if((p!=0)!=(positive==right())){state=REVERSED;return;}
    uint32_t delta=p+m;
    if(delta>span-travel){state=OVERRUN;return;}
    unsigned from=travel*200/span;
    travel+=delta;
    unsigned end=travel*200/span;
    if(travel==delta)for(auto &b:hits)b=0;
    for(unsigned i=from;i<end;i++){
      unsigned k=right()?i:199-i;
      hits[k/8]|=rows[finished][k/8]&(1u<<(k%8));
    }
    if(travel==span){
      travel=0;
      if(++finished==total)state=COMPLETE;
    }
  }
};
}

