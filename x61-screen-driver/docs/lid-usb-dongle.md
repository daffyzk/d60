# Lid boards: screen-driver + lid-aux

Framework 13 mainboard in an X61 chassis. Only the Framework eDP cable crosses the hinge
(plus Wi-Fi coax and the keyboard flex). Two boards sit in the lid:

| board | KiCad project | layers | contents |
|---|---|---|---|
| screen-driver | `screen-driver/` (this repo) | 4 | PTN3460 eDP → LVDS, panel power switch, TPS92510 LED backlight driver (J4 strip), USB pads + J5 USB link |
| lid-aux | `~/repos/d60/d60_boards/lid-aux/` | 4 (planned), 0.8 mm | bare nRF52833-QDAA ZMK dongle + u.FL, 5 V boost, ThinkLight RGB driver (J10), OLED (J8), SWD pads. Schematic reworked 2026-12-09; PCB waits on bay measurements |
| thinklight | `~/repos/d60/d60_boards/thinklight/` | 2, 0.6 mm | WS2812B-2020 + 100 nF on the original ThinkLight outline (9.75 × 6.5 mm), 3 wire pads. Routed, DRC clean, fab out |
| base-board | `~/repos/d60/d60_boards/base-board/` | 2 | Sprintek SK8707-01-004 TrackPoint (3.3 V, 1 mm FFC), 6x2 Kailh PG1316M matrix, Alps EC05E encoder + tact for push |

eDP at 2.7 Gbps needs impedance-controlled pairs over a solid reference and the PTN3460 is a
0.4 mm QFN, hence 4 layers. lid-aux is slow (USB full speed, BLE) but a bare QFN40 nRF52833 with RF
matching and a 7 mm wide board needs 4 layers too.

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

Fits the old CCFL inverter bay: ~130 mm long, 7 / 7.5 / 8.5 mm wide, ~1.75 mm tall at the thin end and
~4 mm at the fat end. One-sided assembly (hot plate), 0.8 mm board. J5, u.FL and anything tall go in the fat section.

- nRF52833-QDAA (QFN40 5 × 5). The QIAA (7 × 7) doesn't fit the 7 mm end. 512 KB flash / 128 KB RAM is
  enough for a ZMK dongle.
- Normal-voltage mode: VDD = VDDH = +3V3 from 3V_TS through FB501. REG1 DC/DC on: DCC → L502 10 µH →
  L503 15 nH → DEC4 (DEC6 tied to DEC4). DEC1 100 nF, DEC3 100 pF, DEC4 1 µF, DECUSB 4.7 µF, VBUS 4.7 µF.
  32 MHz crystal (2016, 8 pF CL) with 12 pF caps. **Check every value against Nordic's nRF52833 reference
  circuitry/BOM before ordering.** Their docs site blocks scripted downloads, so this hasn't been done yet.
- Antenna: pi match C519 / L504 / C520 (values **TBD** from the Nordic QDAA reference layout) to u.FL J11,
  stick-on FPC antenna placed away from the panel frame.
- **VBUS needs 4.35-5.5 V** or the USB block never starts. U6 TPS610997 boosts +3V3 to 5 V
  (VBUS_5V). It powers nRF VBUS and the ThinkLight.
- No 32.768 kHz crystal: LF clock from the internal RC (`CONFIG_CLOCK_CONTROL_NRF_K32SRC_RC=y`).
- 3V_TS drops in sleep: no wake from the keyboard (opening the lid wakes the laptop). The halves reconnect
  after resume.
- SWD on J7 pads (no header, too tall): +3V3, SWDIO, SWDCLK, RESET, GND. First flash: nice!nano-style
  bootloader over SWD, then UF2 over USB.
- Firmware: new ZMK board for this pin map (nRF52833), with the corne_dongle central config from
  `~/repos/tecladito/zmk`.

| function | nRF pin | QFN40 pin |
|---|---|---|
| user LED | P0.15 | 14 |
| ThinkLight data (TL_DATA) | P0.17 | 15 |
| RESET | P0.18 | 16 |
| OLED power (EXT_POWER, active high) | P0.20 | 17 |
| OLED SDA | P0.28 | 33 |
| OLED SCL | P0.29 | 34 |
| free | P0.00 P0.01 P0.02 P0.03 P0.04 P0.05 P0.09 P0.10 P0.11 P0.30 P0.31 P1.09 | 12 GPIO |

## ThinkLight (lid-aux J10 → thinklight board)

The ThinkLight moved off screen-driver (J6 deleted) and is now driven by the keyboard firmware as an RGB
backlight.

- Bezel board `d60_boards/thinklight/`: 0.6 mm 2-layer FR4 on the original flex outline. The body is
  6.5 × 6.5 mm: a 2.5 mm top band, a 3 mm middle band with 1.625 mm bare wings (9.75 mm overall), and a 1 mm
  bottom band. The original is 0.21 mm flex, 0.55 mm with the stiffener; the 0.6 mm FR4 wings match the latch.
- WS2812B-2020 centred in the top band, its top 1 mm from the top edge. Stack 0.6 + 0.84 = 1.44 mm vs the
  original 1.56-1.9 mm (old LED 1.35 mm tall). C1 100 nF in the middle band.
- Three 30 AWG wires: pad 1 +5V, pad 2 GND, pad 3 DIN (silk on the back).
- lid-aux side: U8 74AHCT1G125 (5 V supply) lifts 3.3 V TL_DATA to 5 V logic, R505 33 Ω series,
  R506 10k pull-down so DIN stays low during boot. ZMK: WS2812 SPI driver on P0.17, `rgb_underglow`,
  chain length 1. ~40 mA worst case from VBUS_5V.

## Status display

- SSD1306 0.91" 128x32 I2C module (0x3C) on J8, pin order GND/VCC/SCL/SDA (check the module).
  The module (~11.5 mm wide) does not fit the bay. It must sit elsewhere in the lid, or be dropped.
- Laptop status (battery, Wi-Fi, caps, etc.) needs a host → dongle path: custom ZMK module reading
  USB CDC serial or HID output reports, plus a small daemon on the laptop.

## Base board (on hold)

J9 (Hirose FH12-20, 13.6 mm wide) was removed from lid-aux because it can't fit the 8.5 mm bay. The base-board
project (TrackPoint, 6x2 matrix, encoder) is unchanged but on hold. It needs 14 GPIO and the nRF52833 has 12
free, so dropping the OLED (3 pins) would cover it. A new hinge flex connector must fit the fat section.

## Still open

- base-board: confirm SK8707 button inputs are active low with internal pull-ups (assumed;
  datasheet does not say), FFC contact side for the TrackPoint cable, switch footprints for the
  X61 TrackPoint button mechanism (TL3342 placeholder).
- lid-aux: nRF52833 reference values and the antenna match (Nordic ref BOM), bay middle-section height,
  exact length, which end faces the hinge / clear of metal, then outline + layout.
- thinklight: confirm the LED fires out of the board face (assumed) and the wires' exit path.
- DF19G-20S-1C footprint on screen-driver: check the retention tabs against the datasheet.
- Board outlines and keep-outs: waiting on the chassis dimensions SVG.
- LED strip PCB (zephray's has no license, reference only).
