# Lid boards: screen-driver + lid-aux

Framework 13 mainboard in an X61 chassis. Only the Framework eDP cable crosses the hinge
(plus Wi-Fi coax and the keyboard flex). Two boards sit in the lid:

| board | KiCad project | layers | contents |
|---|---|---|---|
| screen-driver | `screen-driver/` (this repo) | 4 | PTN3460 eDP → LVDS, panel power switch, TPS92510 LED backlight driver (J4 strip), USB pads + J5 USB link |
| lid-aux | `~/repos/d60/d60_boards/lid-aux/` | 4 (planned) | **to be reworked:** bare nRF52840-QIAA ZMK dongle + u.FL / FPC antenna, 5 V VBUS boost, OLED, SWD pads. Schematic still has the old LED driver + E73; base-board flex dropped for now |
| base-board | `~/repos/d60/d60_boards/base-board/` | 2 | Sprintek SK8707-01-004 TrackPoint (3.3 V, 1 mm FFC), 6x2 Kailh PG1316M matrix, Alps EC05E encoder + tact for push |

eDP at 2.7 Gbps needs impedance-controlled pairs over a solid reference and the PTN3460 is a
0.4 mm QFN, hence 4 layers. Everything on lid-aux is slow (370 kHz buck, USB full speed,
module with its own antenna), so 2 layers was fine; the bare QIAA rework (0.5 mm aQFN-ish fan-out + RF) moves it to 4.

**2026-12-09 refactor:** the LED backlight driver moved from lid-aux onto screen-driver (the backlight is an
LED strip inside the panel, two wires, so it belongs next to the panel connector). The link between the
boards shrank to USB only.

## Board link: screen-driver J5 ↔ lid-aux

JST-SH 4-pin (SM04B-SRSS-TB) on both boards, straight 1:1 cable (SHR-04V-S-B both ends).

| pin | net | notes |
|---|---|---|
| 1 | GND | |
| 2 | 3V_TS | 3.3 V, fused on the mainboard, **S0 only** |
| 3 | USB_DP | 90 Ω pair with pin 4, keep the cable short and twisted |
| 4 | USB_DN | |

Backlight (on screen-driver now): BL_VIN 12-17 V through F301 → U4 TPS92510 buck → J4 (pin 1 LED+, pin 2
LED-), 500 mA. Enable / PWM from the Framework (BLK_OFF_N / BLK_PWM_LCD) via R116 / R118.

## USB source

Framework mainboard eDP connector (IPEX 20879-040E) pins 29/30 = 3V_TS, 31/32 = USB_DP/USB_DN.
A plain USB 2.0 port from the CPU/SoC ("USB2.0 Port 8, Touch" in the Framework interface
schematics), one device, no hub. https://github.com/FrameworkComputer/Mainboard

Open problem: the stock non-touch display cable does not carry these pins. screen-driver takes
them on solder pads (TP301-TP304) until the touchscreen display cable (or a custom one) is probed.
Its panel-side pinout is not published (forum reports a 50-pin connector).

## Dongle (lid-aux)

- E73-2G4M08S1C (nRF52840), normal-voltage mode: VDD = VDH = +3V3 from 3V_TS through FB501.
- **VBUS needs 4.35-5.5 V** or the USB block never starts. U6 TPS610997 boosts +3V3 to 5 V for
  VBUS only (few mA).
- 3V_TS drops in sleep: no wake from keyboard (opening the lid wakes the laptop), halves reconnect
  after resume.
- Antenna end of the E73 at the board edge over a copper keep-out, away from the panel's metal frame.
- First flash: nice!nano (Adafruit nRF52) bootloader over SWD (J7), then UF2 over USB.
- Firmware: needs a ZMK board definition for this pin map (E73 + nRF52840, nice!nano-style
  bootloader), with the corne_dongle central config from `~/repos/tecladito/zmk`.

| function | nRF pin | E73 pad |
|---|---|---|
| OLED SDA | P0.24 | 35 |
| OLED SCL | P1.09 | 17 |
| OLED power (EXT_POWER, active high) | P0.13 | 33 |
| user LED | P0.15 | 28* |
| RESET | P0.18 | 26 |
| base board (J9) | 14 edge pads, see below | |

`*` = inner bottom pad, needs reflow. Everything else is on edge pads; the other inner bottom pads
are unused. No 32.768 kHz crystal: P0.00/P0.01 go to the flex, LF clock from the internal RC
(`CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y`, fine on USB power).

## Status display

- SSD1306 0.91" 128x32 I2C module (0x3C) on J8, pin order GND/VCC/SCL/SDA (check the module).
- Laptop status (battery, Wi-Fi, caps, etc.) needs a host → dongle path: custom ZMK module reading
  USB CDC serial or HID output reports, plus a small daemon on the laptop.

## Base board flex (J9)

lid-aux J9 ↔ base-board J1, same pinout on both. The base board (`~/repos/d60/d60_boards/base-board/`) carries a
TrackPoint, a 6x2 key matrix and a rotary encoder, all driven by the dongle over a flex through the
hinge. Both connectors in the same orientation need a type B FFC (contacts on opposite sides) so
pin 1 meets pin 1: check against the real board placement before ordering.

Hirose FH12-20S-0.5SH, 20-pin 0.5 mm FPC:

| FPC pin | net | nRF pin | E73 pad |
|---|---|---|---|
| 1 | GND | | |
| 2 | +3V3 | | |
| 3 | 5 V (VBUS_5V from U6) | | |
| 4 | TP_RST | P0.31 | 9 |
| 5 | TP_CLK | P0.02 | 7 |
| 6 | TP_DATA | P0.29 | 8 |
| 7 | GND | | |
| 8 | ROW0 | P1.11 | 1 |
| 9 | ROW1 | P1.10 | 2 |
| 10 | COL0 | P0.03 | 3 |
| 11 | COL1 | P0.28 | 4 |
| 12 | COL2 | P1.13 | 6 |
| 13 | COL3 | P0.30 | 10 |
| 14 | COL4 | P0.05 | 15 |
| 15 | COL5 | P0.09 (NFC1) | 41 |
| 16 | GND | | |
| 17 | ENC_A | P0.10 (NFC2) | 43 |
| 18 | ENC_B | P0.00 (XL1) | 11 |
| 19 | ENC_SW | P0.01 (XL2) | 13 |
| 20 | GND | | |

- Matrix diodes on the base board, `diode-direction = "row2col"` like movi.
- Encoder A/B/SW switch to GND, internal pull-ups.
- P0.09/P0.10 need `CONFIG_NFCT_PINS_AS_GPIOS=y`.
- TrackPoint: Sprintek SK8707-01-004 (3.3 V, ~2 mA, datasheet DS0048 v1.04), no level shifting.
  10k pull-ups on CLK/DATA, RST (active high, internal pull-down) driven from the nRF. Connected with
  its 8-pin 1 mm FFC pinout (1 DATA, 2 RST, 3 MIDDLE, 4 RIGHT, 5 LEFT, 6 CLK, 7 GND, 8 VCC).
  X61 TrackPoint buttons SW14-SW16 switch the module's LEFT/MIDDLE/RIGHT inputs to GND (active
  low), reported in the PS/2 packet; 10k pull-ups R3-R5 DNP unless the module lacks its own. The 5 V pin on the flex is unused
  on the base board (kept for the 5 V SK8707-01-001). ZMK needs an out-of-tree PS/2 mouse driver.
- Encoder: Alps EC05E1220401 (~3 mm tall, same as d60keeb). It has no push switch, so ENC_SW
  goes to a separate SMD tact (SW13), an optional extra button next to the knob. Low-profile
  encoders with a built-in push are hard to find; revisit if one turns up.
- Long flex through the hinge: RC/ESD on the base side if lines glitch.

- Power button stays in the base on the Framework input cover connector SWITCH pin
  (Amphenol 10156000-051100LF, schematic pin 44).

## Still open

- base-board: confirm SK8707 button inputs are active low with internal pull-ups (assumed;
  datasheet does not say), FFC contact side for the TrackPoint cable, switch footprints for the
  X61 TrackPoint button mechanism (TL3342 placeholder).
- E73 footprint (`boards:E73-2G4M08S1C` in `~/repos/d60/footprints/boards.pretty`, 13 × 18 mm,
  1.27 mm pitch) does not exist yet, same TODO as d60keeb.
- DF19G-20S-1C footprint on screen-driver: check the retention tabs against the datasheet.
- Board outlines and keep-outs: waiting on the chassis dimensions SVG.
- LED strip PCB (zephray's has no license, reference only).
