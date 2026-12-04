# POC: Tang Nano 9K driving the N121X5-L06 (XGA LVDS) panel

Goal: FPGA generates a test pattern and drives the panel over LVDS. No video input, no backlight.
Proves the LVDS output half of the final driver, and is the Verilog learning project.
Panel facts: [1024x768-XGA/N121X5-L06-notes.md](1024x768-XGA/N121X5-L06-notes.md).

## Why the 9K is enough for this (and not for the whole product)

| job | 9K | Mega 60K |
|---|---|---|
| LVDS out, XGA (455 Mbps/lane, 4 pairs) | yes | yes |
| LVDS out, SXGA+ HV121P01 (1-ch, 594 Mbps/lane) | probably (untested, HDMI 720p at 742 Mbps works on same pins) | yes |
| framebuffer (XGA 18-bit = 1.7 MB, SXGA+ = 3.3 MB) | no (58 KB BSRAM; 8 MB PSRAM, weak apicula support) | yes (DDR3) |
| HDMI / eDP / DP **input** (1.2–2.7 Gbps/lane, SerDes) | no | yes (transceivers) |

The POC code (timing, pattern, serializer) ports to the 60K unchanged. Both boards have an
HDMI-out port on Gowin LVDS-capable pins, so the same cable / adapter works on both.

Note: the SXGA+ panel in this repo (HV121P01-101) is **single channel** LVDS, not dual. Same
design, faster clock. If a real dual-channel panel shows up: one 9K still does it (8 pairs,
each at half the pixel rate). Two 9Ks in parallel is a bad idea: both links must share one
pixel clock cycle-exact.

## Toolchain

Open-source flow, installed system-wide (see `~/repos/fpga/tn9k`):
yosys `synth_gowin` → `nextpnr-himbaechel` → `gowin_pack` (apicula) → `openFPGALoader -b tangnano9k`.
All needed Gowin primitives are supported by apicula on GW1N-9C:
`rPLL`, `CLKDIV` (3.5 mode), `OVIDEO` (7:1 video serializer), `ELVDS_OBUF`, `TLVDS_OBUF`.

## Architecture

```
27 MHz xtal ─► rPLL ─► FCLK (3.5 × PCLK) ─┬─► CLKDIV ÷3.5 ─► PCLK ─► timing ─► pattern
                                          │                                       │
                                          └─► OVIDEO ×4 (3 data + clk lane) ◄─────┘
                                                    │
                                              ELVDS_OBUF ×4 ─► HDMI port pins
```

Modules:
1. `pll`: 27 MHz → FCLK.
2. `clkdiv`: FCLK ÷ 3.5 → PCLK (hardware `CLKDIV`, `DIV_MODE="3.5"`).
3. `timing`: H/V counters at PCLK. Outputs DE, x, y. Typ 1344 × 806. Panel is DE-mode,
   HS/VS bits are sent but don't matter.
4. `pattern`: (x, y, frame) → R/G/B 6-bit. First: black/white flash. Then color bars.
5. `lvds_tx`: pack 18 bit + DE/HS/VS into 3 × 7-bit words (map below), 4 × `OVIDEO`,
   clock lane sends constant `1100011`, 4 × `ELVDS_OBUF`.

Bit map per lane (first sent = leftmost), from the datasheet:
```
Rxin0:  G0 R5 R4 R3 R2 R1 R0
Rxin1:  B1 B0 G5 G4 G3 G2 G1
Rxin2:  DE VS HS B5 B4 B3 B2
```

## Clocks

Panel accepts 43.3–68 MHz pixel clock. Start slow.

| PCLK | FCLK | rPLL from 27 MHz | serial/lane | frame rate (1344×806) |
|---|---|---|---|---|
| 50.1 MHz | 175.5 MHz | ×13 ÷2 (FBDIV_SEL=12, IDIV_SEL=1), VCO 702 MHz (ODIV 4) | 351 Mbps | 46 Hz |
| 65.0 MHz | 227.6 MHz | ×59 ÷7 (FBDIV_SEL=58, IDIV_SEL=6), VCO 910 MHz (ODIV 4) | 455 Mbps | 60 Hz |

rPLL: fout = 27 × (FBDIV_SEL+1) / (IDIV_SEL+1). VCO = fout × ODIV_SEL, keep 400–1200 MHz.

## 9K pins (HDMI port, emulated LVDS `LVDS25E`)

| lane | 9K pins (p/n) | HDMI plug pins (+/−) |
|---|---|---|
| clk | 69 / 68 | 10 / 12 |
| d0 | 71 / 70 | 7 / 9 |
| d1 | 73 / 72 | 4 / 6 |
| d2 | 75 / 74 | 1 / 3 |

HDMI shield/GND pins: 2, 5, 8, 11, 17. Fallback if the ELVDS levels are wrong: true LVDS pair
on pins 25/26 (`TLVDS_OBUF`, `IO_TYPE=LVDS25`) proves the serializer, then a resistor board.

Skip the 9K's 40-pin FPC "LCD" connector: parallel RGB, single-ended, not usable for LVDS.

## Cable: HDMI → DF19, hand-made for the POC

Parts (Ali / Digikey):
- HDMI **male** breakout board with screw terminals or pin header (plugs into the 9K directly).
- "DF19 20-pin LVDS cable", pre-crimped, ~30 cm. One end into the panel, cut the other end.
- 3.3 V supply: USB→3.3 V breakout or bench supply. Panel: ~300 mA, 1.5 A inrush. **Not from
  the 9K's regulator, not from HDMI.**

Wiring:

| panel DF19 pin | signal | HDMI breakout |
|---|---|---|
| 18 / 17 | CLK+ / CLK− | CLK+ / CLK− (10 / 12) |
| 9 / 8 | Rxin0+ / − | D0+ / D0− (7 / 9) |
| 12 / 11 | Rxin1+ / − | D1+ / D1− (4 / 6) |
| 15 / 14 | Rxin2+ / − | D2+ / D2− (1 / 3) |
| 1, 10, 13, 16, 19, 20 | GND | GND / shield pins, and 3.3 V supply GND, and 9K GND |
| 2, 3 | Vcc 3.3 V | external 3.3 V |
| 4, 6, 7 | EDID | leave open |
| 5 | NC | open |

Rules:
- Trust the breakout board's silkscreen over the HDMI pin numbers above.
- Keep each +/− pair twisted (3–4 turns/cm), total length under ~20–30 cm.
- Polarity swap on a lane = wrong colors, no damage, fixable in Verilog.
- One common ground between 9K, breakout, 3.3 V supply, panel.

Later, once it works: small KiCad adapter board, HDMI female + DF19G-20S-1C, short differential
traces, 3.3 V jack, P-MOSFET high-side switch for panel power (sequencing), bulk cap for inrush,
optional EDID pull-ups + header, optional JST 2-pin for the CCFL inverter. Reusable on the 60K.

## Power sequence (datasheet says damage otherwise)

1. 9K powered and running, LVDS outputs toggling with valid timing.
2. Panel 3.3 V on. LVDS must be valid within 50 ms of Vcc, so FPGA first, panel second.
3. Backlight: not used in the POC. If ever: on ≥200 ms after LVDS valid, off before LVDS stops.
4. Shutdown: panel 3.3 V off, then FPGA.

Never leave the panel powered with LVDS floating.

## Viewing without backlight

Panel is transmissive, works with no CCFL. Shine light from the **back** (white reflector
sheet side): flashlight, lamp, or a phone at full white pressed against the back. Front-side
flashlight at a steep angle works but is faint. Use high-contrast patterns for first light
(full white / full black flashing, fat color bars), not gradients.

## Validation ladder

1. **Sim, no hardware.** iverilog testbench on `timing` + `pattern`. In surfer: DE high 1024
   clocks, line 1344, frame 806.
2. **Clocks on the board.** Route PCLK to a GPIO, confirm ~50 MHz (logic analyzer, scope,
   or a second 9K counting edges). Proves rPLL + CLKDIV.
3. **Electrical check.** Breakout wired, 100 Ω across each pair, panel NOT connected.
   Multimeter DC on each pair: ~1.2 V average on both wires. Panel wants common mode
   1.125–1.375 V, swing 100–600 mV. If far off → TLVDS pins 25/26 fallback.
4. **First light.** Panel on, black/white flash. Then bars. Then a moving pattern.
5. **Text mode.** Font ROM in BSRAM, tile map, fill it over UART from the PC. Slow, fine.
6. **Speed up.** 65 MHz PCLK, 60 Hz. Then try the SXGA+ HV121P01 at 84.8 MHz.

## Open questions

- ELVDS common-mode on the 9K's TMDS resistor network into an LVDS receiver (step 3 answers it).
- Scope / logic analyzer available? Decides how blind step 2 is.
- X61 LVDS cable on hand, or order a DF19 cable?
