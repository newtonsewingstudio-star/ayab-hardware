#pragma once
#include <esp_ota_ops.h>
#include <mbedtls/pk.h>
#include <mbedtls/sha256.h>
#include "ota_pub.h"
namespace wireless_update {
static bool receive(WiFiClient& c,uint8_t* p,size_t len){
  size_t pos=0;uint32_t start=millis();
  while(pos<len && millis()-start<6000){
    int n=c.read(p+pos,len-pos);
    if(n>0)pos+=n;
    else if(!c.connected())return false;
    else delay(2);
  }
  return pos==len;
}
static void poll(IPAddress host){
  static uint32_t last=0;
  if(millis()-last<15000)return;
  last=millis();
  WiFiClient c;if(!c.connect(host,49107,350))return;
  uint8_t header[80]={ 'A','Y','A','B','V','3','0',1 };
  esp_fill_random(header+8,32);
  const auto* running=esp_ota_get_running_partition();
  auto* next=esp_ota_get_next_update_partition(nullptr);
  if(!next||!running||next==running)return;
  uint8_t hello[73];memcpy(hello,header,40);hello[40]=running->subtype;
  if(esp_partition_get_sha256(running,hello+41)!=ESP_OK)return;
  if(c.write(hello,sizeof hello)!=sizeof hello)return;
  uint8_t sig[80],n=0,digest[32];
  if(!receive(c,header+40,36)||!receive(c,&n,1)||n<8||n>sizeof sig||!receive(c,sig,n))return;
  uint32_t size=0;memcpy(&size,header+40,4);
  if(size<1024||size>next->size||mbedtls_sha256(header,76,digest,0))return;
  mbedtls_pk_context key;mbedtls_pk_init(&key);
  bool ok=!mbedtls_pk_parse_public_key(&key,pub,sizeof pub)&&!mbedtls_pk_verify(&key,MBEDTLS_MD_SHA256,digest,32,sig,n);
  mbedtls_pk_free(&key);if(!ok)return;
  esp_ota_handle_t h;
  if(esp_ota_begin(next,size,&h)!=ESP_OK)return;
  mbedtls_sha256_context sha;mbedtls_sha256_init(&sha);
  ok=!mbedtls_sha256_starts(&sha,0);
  static uint8_t buf[2048];uint32_t start=millis();
  while(ok&&size){
    size_t chunk=size>sizeof buf?sizeof buf:size;
    ok=millis()-start<90000&&receive(c,buf,chunk)&&!mbedtls_sha256_update(&sha,buf,chunk)&&esp_ota_write(h,buf,chunk)==ESP_OK;
    size-=chunk;
  }
  ok=ok&&!mbedtls_sha256_finish(&sha,digest)&&!memcmp(digest,header+44,32);
  mbedtls_sha256_free(&sha);
  if(!ok){esp_ota_abort(h);return;}
  if(esp_ota_end(h)!=ESP_OK||esp_ota_set_boot_partition(next)!=ESP_OK)return;
  c.print("OK");delay(300);c.stop();ESP.restart();
}
}
