#include <WiFi.h>
#include <Preferences.h>
#include <esp_http_server.h>
#include <atomic>
static httpd_handle_t web=nullptr;
static String keyAP;
static bool readyAP=false;
static std::atomic<unsigned> hits{0};
static portMUX_TYPE lockData=portMUX_INITIALIZER_UNLOCKED;
static char sample[180]="{}";
static void updateSample(){
  char temp[180]={};
  snprintf(temp,sizeof temp,"{\"ms\":%lu,\"left\":%d,\"right\":%d,\"sense\":%d,\"a\":%d,\"b\":%d,\"bp\":%d,\"user\":%d}",(unsigned long)millis(),analogRead(1),analogRead(2),analogRead(4),digitalRead(5),digitalRead(6),digitalRead(7),digitalRead(36));
  portENTER_CRITICAL(&lockData); memcpy(sample,temp,sizeof temp); portEXIT_CRITICAL(&lockData);
}
static esp_err_t serve(httpd_req_t *r){
  hits++;
  httpd_resp_set_hdr(r,"Cache-Control","no-store");
  if(!strcmp(r->uri,"/inputs")){
    char copy[180];portENTER_CRITICAL(&lockData);memcpy(copy,sample,sizeof copy);portEXIT_CRITICAL(&lockData);
    httpd_resp_set_type(r,"application/json");return httpd_resp_sendstr(r,copy);
  }
  return httpd_resp_sendstr(r,R"PAGE(<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>AYAB KH910</title>
<style>body{background:#102433;color:#f8fafc;font:18px system-ui;margin:8vh auto;padding:0 6%;max-width:480px}small,b{color:#7ceace}section{padding:18px 0;border-bottom:1px solid #486070}b{float:right}h1{margin:10px 0}</style>
<small>AYAB / KH910 &nbsp; REV B V30</small><h1>Bench diagnostics</h1>Stage 6 &middot; Machine outputs disabled
<p id="state">Connecting...</p><section>USER button<b id="u"></b></section><section>Encoder A / B / BP<b id="e"></b></section><section>Hall L / R (raw)<b id="h"></b></section><section>Power sense (raw)<b id="s"></b></section>
<script>function show(id,v){document.getElementById(id).textContent=v}
async function poll(){try{let x=await(await fetch('/inputs',{signal:AbortSignal.timeout(2500)})).json();show('state','Live | Uptime '+Math.floor(x.ms/1000)+' s');show('u',x.user?'Released':'Pressed');show('e',[x.a,x.b,x.bp].join(' / '));show('h',x.left+' / '+x.right);show('s',x.sense)}catch{show('state','Disconnected | Last readings shown')}setTimeout(poll,300)}poll()</script>)PAGE");
}
static void startBench(){
  for(int i:{1,2,4,5,6,7,36})pinMode(i,INPUT);
  WiFi.persistent(false);
  if(!WiFi.mode(WIFI_AP))return;
  Preferences pref;if(!pref.begin("ayab-bench",false))return;
  keyAP=pref.getString("key","");
  if(keyAP.length()!=16){char k[17];snprintf(k,sizeof k,"%08x%08x",(unsigned)esp_random(),(unsigned)esp_random());keyAP=k;if(!pref.putString("key",keyAP))return;}
  pref.end();
  if(!WiFi.softAP("AYAB-V30-0000",keyAP.c_str(),6,false,2))return;
  httpd_config_t config=HTTPD_DEFAULT_CONFIG();
  if(httpd_start(&web,&config)!=ESP_OK)return;
  for(auto path:{"/","/inputs"}){httpd_uri_t route={};route.uri=path;route.method=HTTP_GET;route.handler=serve;if(httpd_register_uri_handler(web,&route)!=ESP_OK)return;}
  readyAP=true;
}
