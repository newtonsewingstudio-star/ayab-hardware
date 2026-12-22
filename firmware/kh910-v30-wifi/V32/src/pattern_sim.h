#pragma once
// KH910 simulation endpoint. No machine, GPIO, I2C, NVS or USB callbacks.
#include <WiFi.h>
#include <mbedtls/md.h>
extern "C" {
#include <mbedtls/constant_time.h>
}
#include "protocol.h"
#include "pattern_key.h"

namespace pattern_sim {
constexpr unsigned LIMIT=1024;
static uint8_t rows[LIMIT][25];
static uint16_t count, cursor;
static uint8_t first,last;
enum Phase { INFO, INIT, START, LOAD, PLAY, DONE };
static Phase phase;
static WiFiServer server(49110);
static WiFiClient client;
static bool listening=false, busy=false;
static uint32_t touched,seq;
static uint8_t nonce[32],wire[98];
static size_t used;
static bool escapeByte;

static bool mac(uint8_t dir, const uint8_t *body,size_t n,uint8_t *out){
  uint8_t data[37+64];
  if(n>64)return false;
  memcpy(data,nonce,32);
  data[32]=dir;
  for(unsigned i=0;i<4;++i)data[33+i]=uint8_t(seq>>(8*i));
  memcpy(data+37,body,n);
  const auto *md=mbedtls_md_info_from_type(MBEDTLS_MD_SHA256);
  return md && !mbedtls_md_hmac(md,patternKey,sizeof patternKey,data,37+n,out);
}

static bool sendFrame(const uint8_t *body,size_t n){
  uint8_t tag[32],buf[196];
  if(!mac('S',body,n,tag))return false;
  size_t len=0;
  buf[len++]=ayab::END;
  for(size_t i=0;i<n+32;i++){
    uint8_t c=i<n?body[i]:tag[i-n];
    if(c==ayab::END||c==ayab::ESC){
      buf[len++]=ayab::ESC;
      buf[len++]=c==ayab::END?ayab::ESC_END:ayab::ESC_ESC;
    }else buf[len++]=c;
  }
  buf[len++]=ayab::END;
  if(client.write(buf,len)!=len)return false;
  ++seq;
  return true;
}

static bool reject(uint8_t reason){
  uint8_t msg[]={0xee,reason};
  sendFrame(msg,sizeof msg);
  return false;
}

// Each request receives one envelope. 0x70 requests the next pending device
// message. 0x71 advances exactly one virtual pass in the committed job.
static bool dispatch(const uint8_t *p,size_t n){
  static bool pendingState=false,pendingLine=false;
  if(n==1 && p[0]==0x0c){
    uint8_t quit[]={0xcc,0};
    tracker={}; phase=INFO; count=cursor=0;
    return sendFrame(quit,2);
  }
  if(phase==INFO && n==1 && p[0]==3){
    pendingState=pendingLine=false;
    uint8_t info[22]={0xc3,6,1,0,0};
    info[4]=(fallback?1:0)|(normalBoot()?2:0);
    memcpy(info+5,"v32-sim-only",12);
    phase=INIT;
    return sendFrame(info,sizeof info);
  }
  // Read-only V32 snapshot. Channel 1..16 is a pure arithmetic test.
  // The returned bitmap never reaches a device register.
  if(phase==INIT && n==2 && p[0]==0x77 && p[1]<=16){
    auto s=snapshotMotion();
    uint32_t counters[]={s.ms,s.plus,s.minus,s.bad,s.presses,s.releases};
    uint16_t adc[]={uint16_t(analogRead(1)),uint16_t(analogRead(2)),uint16_t(analogRead(4)),
                    motion::minL,motion::maxL,motion::minR,motion::maxR,
                    uint16_t(p[1]?1u<<(p[1]-1):0)};
    motion::minL=motion::minR=4095;
    motion::maxL=motion::maxR=0;
    uint8_t out[41]={0xf7};
    memcpy(out+1,counters,sizeof counters);
    memcpy(out+25,adc,sizeof adc);
    return sendFrame(out,sizeof out);
  }
  if(phase==INIT && n==1 && p[0]==0x75 && fallback){
    if(!selectRecovery())return reject(8);
    uint8_t ack[]={0xf5,0};
    rebootRequested=true;
    return sendFrame(ack,sizeof ack);
  }
  if(phase==INIT && n==1 && p[0]==0x76 && normalBoot()){
    uint8_t ack[]={0xf6,0};
    rebootRequested=sendFrame(ack,sizeof ack);
    return rebootRequested;
  }
  if(phase==DONE && n==6 && p[0]==0x72 && tracker.state==shadow::IDLE && fallback){
    uint32_t span=0;
    memcpy(&span,p+1,4);
    if(p[5]>1 || digitalRead(36)==0)return reject(6);
    tracker.start(snapshotMotion(),span,p[5]!=0,count);
    if(!tracker.active())return reject(7);
    uint8_t ok[]={0xf2,0};
    return sendFrame(ok,2);
  }
  if(phase==DONE && n==1 && p[0]==0x73 && tracker.state!=shadow::IDLE){
    auto s=snapshotMotion();
    tracker.sample(s,rows);
    tracker.heartbeat=s.ms;
    uint8_t out[42]={0xf3,uint8_t(tracker.state)};
    memcpy(out+2,&tracker.finished,2);
    memcpy(out+4,&count,2);
    memcpy(out+6,&tracker.travel,4);
    uint16_t pos=tracker.span?tracker.position()+1:0;
    memcpy(out+10,&pos,2);
    out[12]=tracker.positive;
    uint16_t l=analogRead(1),r=analogRead(2);
    memcpy(out+13,&l,2);memcpy(out+15,&r,2);
    memcpy(out+17,tracker.hits,25);
    return sendFrame(out,sizeof out);
  }

  if(phase==INIT && n==3 && p[0]==5 && p[1]==0 && ayab::crc8(p,2)==p[2]){
    uint8_t ok[]={0xc5,0};
    phase=START; pendingState=true;
    return sendFrame(ok,2);
  }
  if(phase==START && pendingState && n==1 && p[0]==0x70){
    uint8_t ready[]={0x84,0,0,0,0,0,0,0,0,1};
    pendingState=false;
    return sendFrame(ready,10);
  }
  if(phase==START && !pendingState && n==5 && p[0]==1 && p[1]<p[2] && p[2]<200
     && p[3]<=3 && ayab::crc8(p,4)==p[4]){
    first=p[1]; last=p[2]; count=cursor=0;
    phase=LOAD; pendingLine=true;
    uint8_t ok[]={0xc1,0};
    return sendFrame(ok,2);
  }
  if(phase==LOAD && pendingLine && n==1 && p[0]==0x70){
    uint8_t req[]={0x82,uint8_t(count)};
    pendingLine=false;
    return sendFrame(req,2);
  }
  if(phase==LOAD && !pendingLine && n==30 && p[0]==0x42){
    if(ayab::crc8(p,29)!=p[29])return reject(2);
    if(count>=LIMIT || p[1]!=uint8_t(count) || p[2]!=0 || p[3]>1)return reject(3);
    for(int i=0;i<200;i++){
      if((i<first || i>last) && (p[4+i/8]&(1u<<(i%8))))return reject(4);
    }
    memcpy(rows[count++],p+4,25);
    if(p[3]){
      phase=PLAY;
      uint8_t done[]={0xf2,uint8_t(count),uint8_t(count>>8)};
      return sendFrame(done,3);
    }
    if(count>=LIMIT)return reject(5);
    uint8_t req[]={0x82,uint8_t(count)};
    return sendFrame(req,2);
  }
  if(phase==PLAY && n==3 && p[0]==0x71 && (p[1]+256u*p[2])==cursor && cursor<count){
    uint8_t result[31]={0xf1,p[1],p[2],uint8_t(cursor%2?0:1),0,0};
    for(int i=0;i<200;i++){
      int needle=cursor%2?199-i:i;
      if(rows[cursor][needle/8]&(1u<<(needle%8))){
        result[6+needle/8]|=1u<<(needle%8);
        ++result[4];
      }
    }
    result[5]=++cursor==count;
    if(result[5])phase=DONE;
    return sendFrame(result,sizeof result);
  }
  return reject(1);
}

static bool consume(uint8_t c){
  if(c==ayab::END){
    if(escapeByte)return false;
    if(!used)return true;
    if(used<33 || used>96)return false;
    size_t n=used-32;
    used=0;
    uint8_t tag[32];
    if(!mac('C',wire,n,tag) || mbedtls_ct_memcmp(tag,wire+n,32)!=0)return false;
    touched=millis();
    return dispatch(wire,n);
  }
  if(escapeByte){
    if(c==ayab::ESC_END)c=ayab::END;
    else if(c==ayab::ESC_ESC)c=ayab::ESC;
    else return false;
    escapeByte=false;
  }else if(c==ayab::ESC){
    escapeByte=true;
    return true;
  }
  if(used>=96)return false;
  wire[used++]=c;
  return true;
}

static void closeSession(){
  tracker={}; client.stop();
  busy=false; count=cursor=0; phase=INFO;
}
static void service(){
  if(!WiFi.isConnected()){
    if(busy)closeSession();
    if(listening){server.end();listening=false;}
    return;
  }
  if(!listening){server.begin();listening=true;}
  if(!busy){
    client=server.accept();
    if(!client)return;
    if((uint32_t(client.remoteIP())^uint32_t(WiFi.localIP()))&uint32_t(WiFi.subnetMask())){
      client.stop();return;
    }
    busy=true;
    client.setNoDelay(true);
    phase=INFO; used=seq=count=cursor=0; escapeByte=false;
    touched=millis();
    esp_fill_random(nonce,32);
    if(client.write(nonce,32)!=32)closeSession();
    return;
  }
  if(!client.connected() || millis()-touched>10000){closeSession();return;}
  int available=client.available();
  if(available>256)available=256;
  while(available-->0){
    int c=client.read();
    if(c<0 || !consume(uint8_t(c))){closeSession();return;}
  }
}
}


