# embedded

C++ for an ESP32 board, using the Arduino framework and PlatformIO.

- `platformio.ini`: board, framework and compiler settings
- `include/config.h`: pins, timing and limits
- `include/secrets.h`: Wi-Fi details, not in git. `secrets.example.h` shows its shape
- `src/main.cpp`: setup and the main loop. Reads hardware and passes values to `lib/`
- `src/connection.cpp`: connects to Wi-Fi and reconnects in the background
- `lib/monitor/`: example logic, meant to be replaced. No hardware or Arduino code
- `test/`: tests for `lib/`, run on the computer. One folder per test program
- `.github/workflows/`: `ci.yml` runs every check on GitHub

Rules:

- Decisions and calculations go in `lib/`, without `Arduino.h`, and get a test.
- Don't name a file like a library header, even in other letter case: on a Mac, `wifi.h` hides `WiFi.h`.
- Never block the main loop with a long `delay()` or a wait. Compare `millis()` by subtracting.
- Avoid `String` and `new` in code that runs repeatedly: memory fragments and the board crashes
  after days.
- Warnings in `src/` stop the build. Fix them instead of turning them off.
- A passing build doesn't prove the wiring or timing. Say what still needs trying on the board.

Run `./check.sh` after changes.
