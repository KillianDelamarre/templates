// Smooths sensor readings and decides when to raise the alarm. It doesn't use the hardware, so it
// can be tested on a computer.
#pragma once

class Monitor {
 public:
  Monitor(float alarm_on, float alarm_off) : alarm_on_(alarm_on), alarm_off_(alarm_off) {}

  // Call with each new reading.
  void add(float reading);

  float value() const { return value_; }
  bool alarm() const { return alarm_; }

 private:
  float alarm_on_;
  float alarm_off_;
  float value_ = 0;
  bool alarm_ = false;
  bool started_ = false;
};
