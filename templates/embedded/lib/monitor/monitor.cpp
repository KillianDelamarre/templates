#include "monitor.h"

namespace {
// How much each new reading counts. Lower is smoother but slower to react.
constexpr float kWeight = 0.2f;
}  // namespace

void Monitor::add(float reading) {
  value_ = started_ ? value_ + kWeight * (reading - value_) : reading;
  started_ = true;

  if (value_ > alarm_on_) alarm_ = true;
  if (value_ < alarm_off_) alarm_ = false;
}
