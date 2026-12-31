#include "connection.h"

#include <WiFi.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

void wifi_begin() {
  if (sizeof(WIFI_NAME) == 1) {
    Serial.println("Wi-Fi is off. To use it, copy include/secrets.example.h to include/secrets.h.");
    return;
  }
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_NAME, WIFI_PASSWORD);
}

bool wifi_connected() { return WiFi.status() == WL_CONNECTED; }
