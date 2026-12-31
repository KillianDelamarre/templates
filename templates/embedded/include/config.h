// Pins and settings. Start here when wiring something new.
#pragma once
#include <cstdint>

namespace config {

// Wi-Fi only works alongside pins 32-39 for reading sensors, not 0, 2, 4, 12-15 or 25-27.
constexpr uint8_t kSensorPin = 34;
constexpr uint8_t kLedPin = 2;  // The built-in light on most ESP32 boards.

constexpr uint32_t kReadEveryMs = 1000;

// Readings are in millivolts. The light turns on above kAlarmOn and off below kAlarmOff.
// The gap stops it from flickering when a reading hovers around one value.
constexpr float kAlarmOn = 2000;
constexpr float kAlarmOff = 1800;

}  // namespace config
