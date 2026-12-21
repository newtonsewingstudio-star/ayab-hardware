#include <WiFi.h>
#include <Preferences.h>
#include <WiFiUdp.h>
#include "ayab_ota.h"
namespace station {
Preferences prefs;
struct Config {char ssid[33];char pass[64];uint8_t host[4];};
Config active{},pending{};
bool saved=false;
uint32_t lastAttempt=0;
WiFiUDP udp;
void connect(){
  lastAttempt=millis();
  if(active.ssid[0]) WiFi.begin(active.ssid,active.pass);
}
void begin(){
  WiFi.persistent(false);
  WiFi.setHostname("ayab-v30-0bfc");
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  if(prefs.begin("ayab-client",false)&&prefs.getBytesLength("cfg")==sizeof(active)){
    saved=prefs.getBytes("cfg",&active,sizeof(active))==sizeof(active);
    active.ssid[32]=0;active.pass[63]=0;
    if(saved) connect();
  }
}
void service(){
  if(!active.ssid[0])return;
  if(!WiFi.isConnected()){
    if(millis()-lastAttempt>30000)connect();
    return;
  }
  static uint32_t last=0;
  if(millis()-last<1000)return;
  last=millis();
  if(!saved)saved=prefs.putBytes("cfg",&active,sizeof(active))==sizeof(active);
  IPAddress dest(active.host);
  if(!active.host[0]||((uint32_t(dest)^uint32_t(WiFi.localIP()))&uint32_t(WiFi.subnetMask())))return;
  wireless_update::poll(dest);
  if(udp.beginPacket(dest,49106)){
    udp.printf("AYAB-V30-0BFC %lu %d %d %d %d %d %d %d",(unsigned long)millis(),analogRead(1),analogRead(2),analogRead(4),digitalRead(5),digitalRead(6),digitalRead(7),digitalRead(36));
    udp.endPacket();
  }
}
template<class F> bool command(const uint8_t*p,size_t n,F send){
  if(n==1&&p[0]==0xe0){
    IPAddress ip=WiFi.localIP();
    uint8_t q[]={0xe1,1,uint8_t(WiFi.status()),uint8_t(WiFi.getMode()),ip[0],ip[1],ip[2],ip[3],uint8_t(saved),uint8_t(WiFi.RSSI())};
    send(q,sizeof q);return true;
  }
  if(n<2||(p[0]!=0xe2&&p[0]!=0xe4))return false;
  uint8_t q[]={0xe5,1};
  if(ayab::crc8(p,n-1)==p[n-1]){
    if(p[0]==0xe2&&n>=5&&p[1]<2){
      char* s=p[1]?pending.pass:pending.ssid;
      size_t cap=p[1]?63:32;
      if(p[2]+n-4<=cap){
        if(!p[2])memset(s,0,cap+1);
        memcpy(s+p[2],p+3,n-4);q[1]=0;
      }
    }else if(p[0]==0xe4&&n==6&&pending.ssid[0]&&strlen(pending.pass)>=8){
      memcpy(pending.host,p+1,4);active=pending;pending={};saved=false;
      WiFi.disconnect();connect();q[1]=0;
    }
  }
  send(q,2);return true;
}
}

