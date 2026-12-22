#include "src/shadow.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do {if(!(x)){printf("Failed line %d\n",__LINE__);return 1;}}while(0)
using namespace shadow;
int main(){
 uint8_t rows[1024][25];
 for(int i=0;i<1024;i++)for(int j=0;j<25;j++)rows[i][j]=(i*19+37*j)&255;
 Tracker t;
 Sample a{};
 unsigned lengths[]={200,801,1000};for(unsigned width: lengths){
  for(int sign=0;sign<2;sign++){
   a={};t.start(a,width,sign,1024);
   for(unsigned r=0;r<1024;r++){
    for(unsigned k=0;k<width;k++){
      if(bool(sign)!=bool(r%2))a.plus++;else a.minus++;
      t.heartbeat=++a.ms;
      t.sample(a,rows);
      CHECK(t.finished==r+(k==width-1));
      CHECK(t.position()<200);
    }
    CHECK(!memcmp(rows[r],t.hits,25));
   }
   CHECK(t.state==COMPLETE);
  }
 }
 a={};t.start(a,0,1,1);a.minus=672;t.sample(a,rows);CHECK(t.state==MEASURE && !t.positive && t.travel==672 && !t.finished);
 a.plus++;t.sample(a,rows);CHECK(t.state==REVERSED);
 #define CASE(change,expected) a={};t.start(a,800,1,2);change;t.sample(a,rows);CHECK(t.state==expected && !t.finished);t.sample({},rows);CHECK(t.state==expected)
 CASE(a.presses++,BUTTON);
 CASE(a.releases++,BUTTON);
 CASE(a.ms=2501,LOST);
 CASE(a.ms=t.heartbeat=30001,TIMEOUT);
 CASE(a.bad++,ENCODER);
 CASE(a.plus=a.minus=1,ENCODER);
 CASE(a.minus++,REVERSED);
 CASE(a.plus=801,OVERRUN);
 a={};a.ms=0xfffffff0;a.plus=0xfffffff0;t.start(a,800,1,1);a.ms=10;a.plus=4;t.sample(a,rows);CHECK(t.travel==20);
 t.start(a,199,1,1);CHECK(t.state==IDLE);
 puts("PASS: 6144 full passes, both polarities, measurement, faults, rollover");
}

