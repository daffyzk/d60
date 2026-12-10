# System split: base + lid

Framework 13 (AMD Ryzen 7040) mainboard in an X61 chassis. Decided 2026-12-09: everything with firmware or
fast signals lives in the **base**. The lid holds only the panel, its LED backlight strip, the ThinkLight and
a small OLED, all fed by cables through the hinge. System map: https://claude.ai/artifact/8ESNniu2eiCFCAKDmVQNXH

| board | where | KiCad project | layers | contents |
|---|---|---|---|---|
| screen-driver | base | `screen-driver/` (this repo) | 4 | PTN3460 eDP → LVDS, panel power switch, TPS92510 LED backlight driver (J4 strip), J3 Qwiic debug |
| base board | base | `~/repos/d60/d60_boards/base-board/` | TBD | schematic done 2026-12-09: input cover breakout, CH334R USB hub, fingerprint reader + power button, nRF52840 ZMK dongle + antenna module, TrackPoint / 6x2 keys / encoder, ThinkLight driver, OLED I2C, keyboard dock charging (pogo + hall, added 2026-12-10). PCB not started |
| thinklight | lid (top bezel) | `~/repos/d60/d60_boards/thinklight/` | 2, 0.6 mm | WS2812B-2020 on the original ThinkLight outline. Routed, DRC clean, fab out |
| lid-aux | — | `~/repos/d60/d60_boards/lid-aux/` | — | **Shelved.** Was the lid dongle (nRF52833-QDAA in the CCFL inverter bay) |

## Why the dongle moved to the base

The plan was to feed a lid dongle from the eDP connector's touchscreen pins (29/30 = 3V_TS, 31/32 = USB on
USB port 2 of the 7040 board). Two problems:

- The stock non-touch display cable has no wires on those pins.
- Framework's touch display (which ships with its own cable and works on the 7040 after BIOS 3.20 +
  "load defaults") uses **I2C** touch. The Core Ultra Series 3 schematic shows the display connector carrying
  `+3VS_TS`, `SOC_TS_0_EN/RST` and `SOC_TS_I2C_0_SDA/SCL/INT#`, and no USB. So that cable won't carry USB either.

The fingerprint reader's USB on the input cover connector is a port Framework definitely populates. A hub on the
base board shares it between the fingerprint reader and the dongle, and 5VALW is a real 5 V supply (no boost).

## Hinge crossings

| path | carries | note |
|---|---|---|
| left bezel slot | LVDS cable | screen-driver J2 → panel, 20-40 cm twisted pairs, see `lvds-cable.md` |
| hinge hole A | LED_P, LED_N | J4 → strip, 500 mA DC (C207 sits at J4), twisted pair, ~0.1 V drop over 30 cm |
| hinge hole B | 5V, GND, DIN, SDA, SCL | shares the hole with the Wi-Fi coax. 30-32 AWG stranded wire, service loop. Twist DIN with GND |

Wi-Fi antennas stay in the lid. The Framework eDP cable now stays inside the base (fold the spare length away
from the fan).

## Screen-driver (base)

eDP in on J1 from the Framework cable, LVDS out on J2 (DF19G-20S-1C, see `lvds-cable.md`). Backlight: BL_VIN
12-17 V through F301 → U4 TPS92510 buck → J4 (pin 1 LED+, pin 2 LED-), 500 mA. Enable / PWM from the Framework
(BLK_OFF_N / BLK_PWM_LCD) via R116 / R118. One solid ground plane; the buck keeps its switching loop compact in
its own corner (no split ground: a split forces return currents around the gap).

Open: if the stock X61 LVDS cable is reused, J2 must match its base-end connector.

## Base board (to design)

Plugs into the mainboard's input cover connector (JTP, Amphenol 10156000-051100LF) through a flex carrying
the mating **10156001-051100LF** header (BergStak 0.5 mm, ~3 mm stack), like Framework's own input cover cable.
Pinout: FrameworkComputer/Framework-Laptop-13 `Mainboard/README.md`. That table uses Framework's odd/even
schematic numbering, not the Amphenol footprint numbering: the README lists both.

| JTP pin | signal | use |
|---|---|---|
| 39 | 5VALW | 5 V always on: hub, nRF (via LDO), ThinkLight, fingerprint |
| 40 / 42 | USB_DM / USB_DP | hub upstream |
| 43 | FPR_CTRL | to fingerprint module pin 5 |
| 44 | SWITCH | power button, from fingerprint module pin 6 |
| 45-48 | FPR_LED_R / W / G / COM | to fingerprint module pins 9 / 7 / 8 / 10 |
| 38 | 5VS | 5 V switched (off in sleep), unused for now |
| 34 / 36 / 35 | TP_SCL / TP_SDA / TP_INT | touchpad I2C, free (no Framework touchpad) |
| 1, 26, 29, 31, 33, 41, 49 | GND | |

- **USB hub:** CH334R (QSOP-16, KiCad symbol in Interface_USB), V5 straight from 5VALW, VDD33 is its own
  regulator output. Downstream 1 → fingerprint reader, downstream 2 → nRF52840, ports 3/4 unused. 12 MHz
  crystal footprint (Y1) fitted only if the datasheet says it's needed (not yet checked: WCH site blocks scripts).
- **Input cover flex at the board end:** FH12-14S 0.5 mm (J1): 1,4,7,14 GND | 2,3 5VALW | 5 D+ | 6 D− |
  8 FPR_CTRL | 9 SWITCH | 10 LED_R | 11 LED_W | 12 LED_G | 13 LED_COM.
- **3.3 V:** AP2112K-3.3 from 5VALW (nRF, TrackPoint, pull-ups).
- **Fingerprint reader + power button:** Framework module mounted on the printed shell. Its flex plugs into a
  **Kyocera 046809610110846+**: 1 VBUS 5 V, 2 USB_DP, 3 USB_DM, 4 GND, 5 FPR_CTRL, 6 SWITCH (open collector),
  7 FPR_LED_W, 8 FPR_LED_G, 9 FPR_LED_R, 10 FPR_LED_COM (5 V).
- **Dongle:** nRF52840-QIAA (aQFN73 7 × 7; space isn't tight in the base), u.FL to an antenna module on top of the
  3D-printed base. VBUS from the hub port, VDD 3.3 V from an LDO on 5VALW. 5VALW stays on in sleep: a few mA of
  drain, accepted, and wake-from-keyboard may work.
- **Inputs:** Sprintek SK8707-01-004 TrackPoint (3.3 V, PS/2, 10k pull-ups on CLK/DATA, RST driven by the
  nRF), 6x2 matrix (diodes on board, `row2col`), Alps EC05E encoder + separate tact for push. All on nRF GPIO.
  ZMK needs an out-of-tree PS/2 mouse driver.
- **ThinkLight:** 74AHCT1G125 on 5 V lifts the nRF's 3.3 V data to 5 V, 33 Ω series, 10k pull-down so DIN stays
  low at boot. The buffer sits at the base end so it drives the 30 cm wire. ZMK WS2812 SPI driver,
  `rgb_underglow`, chain length 1. ~40 mA worst case.
- **OLED:** SSD1306 0.91" 128x32 I2C module (0x3C) in the lid, powered from the 5V hinge wire (module has
  its own regulator and pull-ups; R12/R13 DNP), put to sleep over I2C when idle. No power switch (keeps it to 5 wires). Laptop status (battery, Wi-Fi, caps) needs a host → dongle path: custom ZMK module
  reading USB CDC serial or HID output reports, plus a small daemon on the laptop.
- **Keyboard dock charging:** the corne halves sit on the base and charge through 2 pogo pins each (5 V + GND
  into the half's VBUS; the halves already have MCP73831 100 mA + B5819W, so no change there). Each side has a
  small satellite board at the pogo spot: 2 pogo pins + AH1806 omnipolar hall sensor (3.3 V, output low with the
  magnet in the half) + 100n. 4 wires to the base board (J7 left / J8 right): VKB, GND, +3V3, DOCK_N.
  DOCK_N low enables a TPS2041B (active-low EN, ~0.5 A limit, reverse blocking) from 5VALW, so the pogo pins are
  dead with no half on them and the halves charge while the laptop sleeps. PESD5V0S1BA ESD on each VKB.
  nRF reads KB_L_DOCK_N (P0.20), KB_R_DOCK_N (P0.24) and the shared OC fault KB_CHG_FLT_N (P1.02).
- **SWD** on pads. First flash: nice!nano-style bootloader over SWD, then UF2 over USB.
- Firmware: ZMK board for this pin map with the corne_dongle central config from `~/repos/tecladito/zmk`.

## Lid

- Panel: N121X5 (test) over LVDS. LED strip retrofit inside the panel, 30 parallel × 3 series, ~9.5 V.
- ThinkLight board (`d60_boards/thinklight/`): 3 wires 5V / GND / DIN.
- OLED module: spot TBD, 4 wires (5V, GND, SDA, SCL; module has its own regulator).
- The old CCFL inverter bay (~130 mm, 7 / 7.5 / 8.5 mm wide, 1.75-4 mm tall) is now free.

## Still open

- Reusing the stock X61 LVDS cable? Decides J2.
- Stock: CH334 (5 V variant), nRF52840-QIAA, Kyocera 046809610110846+, Amphenol 10156001-051100LF; screen-driver
  LED parts.
- Base board: confirm SK8707 button inputs are active low with internal pull-ups (assumed; the datasheet
  doesn't say), FFC contact side for the TrackPoint cable, switch footprints for the X61 TrackPoint buttons.
- OLED location in the lid.
- Keyboard halves (decided 2026-12-10): new 2-layer boards from the movi half shape + the d60keeb circuit
  (`~/repos/tecladito/movi/pcb/d60keeb`), E73 module replaced by bare nRF52833-QDAA, 2 pogo pads + magnet.
  Base board stays nRF52840-QIAA on 4 layers.
- Dock satellites: pogo pin part, pogo/magnet positions in the printed base and in the halves (halves need
  2 contact pads on VBUS/GND + a magnet), satellite PCB not drawn. Check TPS2041B EN# high threshold at 3.3 V.
- LED strip PCB for inside the panel (zephray's has no license, reference only).
- DF19G-20S-1C footprint: check the retention tabs against the datasheet.
