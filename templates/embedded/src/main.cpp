// Connects the hardware to the logic in lib/. Keep decisions there, where they can be tested.
#include <Arduino.h>

#include "config.h"
#include "monitor.h"
#include "connection.h"

static Monitor monitor(config::kAlarmOn, config::kAlarmOff);
static uint32_t last_read = 0;

void setup() {
  Serial.begin(115200);
  pinMode(config::kLedPin, OUTPUT);
  wifi_begin();
  Serial.println("Ready");
}

void loop() {
  // Never wait with a long delay() here: Wi-Fi, buttons and everything else would stall too.
  // Subtracting also stays correct when millis() starts over, after about 50 days.
  if (millis() - last_read < config::kReadEveryMs) {
    delay(1);
    return;
  }
  last_read = millis();

  monitor.add(analogReadMilliVolts(config::kSensorPin));
  digitalWrite(config::kLedPin, monitor.alarm() ? HIGH : LOW);
  Serial.printf("millivolts=%.0f alarm=%d wifi=%d\n", monitor.value(), monitor.alarm(),
                wifi_connected());
}
