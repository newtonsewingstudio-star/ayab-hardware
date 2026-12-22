#include <Arduino.h>
#include "protocol.h"
#include "ayab_station.h"
#include "motion.h"
#include "shadow.h"

static bool fallback=false;
static bool rebootRequested=false;
static void prepareFallback(){
  // Verify the recovery slot without changing the normal boot selection.
  fallback=false;
  auto running=esp_ota_get_running_partition();
  auto saved=esp_partition_find_first(ESP_PARTITION_TYPE_APP,ESP_PARTITION_SUBTYPE_APP_OTA_0,nullptr);
  uint8_t digest[32];
  const uint8_t expected[]={0xaa,0xec,0x61,0x80,0xd5,0x88,0x57,0xe5,0x49,0xa9,0x56,0x05,0x4b,0x38,0x17,0xd9,0x16,0x6e,0xd7,0x6b,0xed,0x30,0x9d,0xab,0x36,0x46,0xd5,0xf7,0xd0,0xbe,0xae,0x69};
  if(!running || running->subtype!=ESP_PARTITION_SUBTYPE_APP_OTA_1 || !saved ||
     esp_partition_get_sha256(saved,digest)!=ESP_OK || memcmp(digest,expected,32))return;
  fallback=true;
}

static bool normalBoot(){
  auto running=esp_ota_get_running_partition();
  auto next=esp_ota_get_boot_partition();
  return running && next && running->address==next->address;
}

static bool selectRecovery(){
  prepareFallback();
  if(!fallback)return false;
  auto saved=esp_partition_find_first(ESP_PARTITION_TYPE_APP,ESP_PARTITION_SUBTYPE_APP_OTA_0,nullptr);
  if(!saved || esp_ota_set_boot_partition(saved)!=ESP_OK)return false;
  auto next=esp_ota_get_boot_partition();
  return next && next->address==saved->address;
}

static shadow::Tracker tracker;
static shadow::Sample snapshotMotion(){
  portENTER_CRITICAL(&motion::lock);
  shadow::Sample s{motion::pos,motion::neg,motion::bad,station::presses,station::releases,millis()};
  portEXIT_CRITICAL(&motion::lock);
  return s;
}
#include "pattern_sim.h"

void setup(){
  prepareFallback();
  for(int i:{1,2,4,5,6,7,36})pinMode(i,INPUT);
  motion::begin();
  station::begin();
}
void loop(){
  station::service(!fallback);
  motion::service();
  tracker.sample(snapshotMotion(),pattern_sim::rows);
  pattern_sim::service();
  if(rebootRequested){delay(200);ESP.restart();}
  delay(1);
}

