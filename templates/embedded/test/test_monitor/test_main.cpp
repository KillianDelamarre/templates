#include <monitor.h>
#include <unity.h>

void setUp() {}
void tearDown() {}

void test_first_reading_is_used_as_it_is() {
  Monitor monitor(2000, 1800);
  monitor.add(1000);
  TEST_ASSERT_EQUAL_FLOAT(1000, monitor.value());
}

void test_one_spike_does_not_raise_the_alarm() {
  Monitor monitor(2000, 1800);
  monitor.add(1000);
  monitor.add(3300);
  TEST_ASSERT_FALSE(monitor.alarm());
  for (int i = 0; i < 20; i++) monitor.add(3300);
  TEST_ASSERT_TRUE(monitor.alarm());
}

void test_alarm_does_not_flicker_between_the_limits() {
  Monitor monitor(2000, 1800);
  monitor.add(1900);
  TEST_ASSERT_FALSE(monitor.alarm());
  for (int i = 0; i < 50; i++) monitor.add(2100);
  TEST_ASSERT_TRUE(monitor.alarm());
  for (int i = 0; i < 50; i++) monitor.add(1900);
  TEST_ASSERT_TRUE(monitor.alarm());
  for (int i = 0; i < 50; i++) monitor.add(1700);
  TEST_ASSERT_FALSE(monitor.alarm());
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_first_reading_is_used_as_it_is);
  RUN_TEST(test_one_spike_does_not_raise_the_alarm);
  RUN_TEST(test_alarm_does_not_flicker_between_the_limits);
  return UNITY_END();
}
