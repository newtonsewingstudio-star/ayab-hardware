#include <Arduino.h>
#include <esp_heap_caps.h>
#include <esp_partition.h>
#include <esp_ota_ops.h>
void setup(){Serial.begin(115200);}
void loop(){
 static unsigned cycle=0;
 Serial.printf("S3 DIAG cycle=%u uptime=%lu cpu=%uMHz cores=%u flash=%u psram=%u\n",++cycle,millis(),ESP.getCpuFreqMHz(),ESP.getChipCores(),ESP.getFlashChipSize(),ESP.getPsramSize());
 for(int ext=0;ext<2;ext++){
 size_t n=ext?393216:8192;
 volatile uint32_t *p=(volatile uint32_t*)heap_caps_malloc(n*4,(ext?MALLOC_CAP_SPIRAM:MALLOC_CAP_INTERNAL)|MALLOC_CAP_8BIT);
 unsigned errors=0;
 if(p){
 for(unsigned mask:{0xaaaaaaaaU,0x55555555U}){
 for(size_t i=0;i<n;i++)p[i]=mask^(i*2654435761U);
 for(size_t i=0;i<n;i++)if(p[i]!=(mask^(i*2654435761U)))errors++;
 }
 heap_caps_free((void*)p);
 }
 Serial.printf("%s bytes=%u errors=%u %s\n",ext?"PSRAM":"SRAM",unsigned(n*4),errors,p&&!errors?"PASS":"FAIL");
 }
 uint8_t sha[32];
 Serial.printf("app integrity=%s heap=%s\n",esp_partition_get_sha256(esp_ota_get_running_partition(),sha)==ESP_OK?"PASS":"FAIL",heap_caps_check_integrity_all(false)?"PASS":"FAIL");
 delay(2000);
}
