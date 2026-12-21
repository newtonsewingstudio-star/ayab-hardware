#pragma once
// Only the nonce is broadcast. The signed reply binds the sender's IPv4 address.
namespace discovery {
static WiFiUDP socket;
static uint8_t query[40]={'A','Y','A','B','F','I','N','D'};
static IPAddress host;
static uint32_t sent, verified;
static bool started, outstanding, valid;

static void reset(){
  if(started) socket.stop();
  started=outstanding=valid=false;
}

static bool resolve(IPAddress& dest){
  const uint32_t now=millis();
  IPAddress local=WiFi.localIP(), mask=WiFi.subnetMask();
  if(!started){
    if(!socket.begin(49109)) return false;
    started=true;
    sent=now-5000;
  }
  int n=socket.parsePacket();
  if(n){
    IPAddress peer=socket.remoteIP();
    uint8_t sig[80], msg[44], digest[32];
    if(outstanding && now-sent<4000 && n>=8 && n<=80 &&
       !((uint32_t(peer)^uint32_t(local))&uint32_t(mask)) &&
       socket.read(sig,n)==n){
      memcpy(msg,query,40);
      for(int i=0;i<4;i++) msg[40+i]=peer[i];
      mbedtls_pk_context key;
      mbedtls_pk_init(&key);
      bool ok=!mbedtls_sha256(msg,sizeof msg,digest,0) &&
        !mbedtls_pk_parse_public_key(&key,pub,sizeof pub) &&
        !mbedtls_pk_verify(&key,MBEDTLS_MD_SHA256,digest,32,sig,n);
      mbedtls_pk_free(&key);
      if(ok){
        host=peer; verified=now; valid=true; outstanding=false;
      }
    }
    while(socket.available()) socket.read();
  }
  if(now-sent>=5000){
    sent=now;
    esp_fill_random(query+8,32);
    IPAddress broadcast(uint32_t(local)|~uint32_t(mask));
    outstanding=socket.beginPacket(broadcast,49108) &&
      socket.write(query,sizeof query)==sizeof query && socket.endPacket();
  }
  dest=host;
  return valid && now-verified<16000;
}
}
