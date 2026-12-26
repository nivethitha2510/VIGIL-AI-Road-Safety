// UNTESTED, never compiled. Polls the backend; LEDs on GPIO 16/17/18, buzzer (via transistor) on 25.
#include <WiFi.h>
#include <HTTPClient.h>
const char *SSID="your-wifi", *PASS="your-password", *URL="http://LAPTOP_IP:8000/api/hardware";
long lastAlarm=0;
void setup(){ for(int p:{16,17,18,25}) pinMode(p,OUTPUT); WiFi.begin(SSID,PASS); }
void show(int y,int o,int r){ digitalWrite(16,y); digitalWrite(17,o); digitalWrite(18,r); }
void loop(){
  HTTPClient h; h.begin(URL);
  if(WiFi.status()==WL_CONNECTED && h.GET()==200){
    String b=h.getString(); show(b.indexOf("\"YELLOW\"")>0, b.indexOf("\"ORANGE\"")>0, b.indexOf("\"RED\"")>0);
    long id=b.substring(b.indexOf("\"alarm_id\":")+11).toInt();
    if(id>lastAlarm){ digitalWrite(25,1); delay(800); digitalWrite(25,0); }
    lastAlarm=id;
  } else { show(1,1,1); }  // all on = link lost
  h.end(); delay(200);
}
