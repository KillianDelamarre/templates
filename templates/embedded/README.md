# My App

Code for an ESP32 board: reads a sensor, turns a light on when the value is high, and connects to
Wi-Fi. You need [uv](https://docs.astral.sh/uv/), and a C++ compiler for the tests (on a Mac:
`xcode-select --install`).

```sh
uv sync
./check.sh                       # tests the logic and builds, no board needed
uv run pio run -t upload         # builds and puts it on the board, connected by USB
uv run pio device monitor        # shows what it prints. Stop with Ctrl+C
```

The first build downloads the ESP32 tools, which take about 5 GB of disk space in `~/.platformio`. Every
project shares them.

- **Wiring:** connect the sensor's output to pin 34, and its power to 3V3 and GND. Pins break above
  3.3 volts. Change pins and limits in `include/config.h`.
- **Wi-Fi:** copy `include/secrets.example.h` to `include/secrets.h` and fill it in. Anyone holding
  the board can read the password from it.
- **Another board:** set `board` in `platformio.ini`.
- **Upload fails?** Use a USB cable that carries data, not only power. On some boards, hold the BOOT
  button while it connects.
