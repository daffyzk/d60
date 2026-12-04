# N121X5-L06 (Chi Mei) — facts for the FPGA driver

Source: N121X5-L06.pdf, doc 1406X064 v3.1, 2007-01-10.

## Interface
- LVDS, 1 channel, 6-bit/color (18-bit, 262k colors), 1 pixel per clock, 7:1 serialization
- DE mode timing (Hsync/Vsync bits exist in stream, DE is what matters)
- Receiver: VCM 1.125–1.375 V, |VID| 100–600 mV, 100 Ω termination
- Vcc 3.3 V (3.0–3.6), ~240–340 mA typ, inrush 1.5 A
- Connector on panel: Hirose DF19L-20P-1H. Mating: DF19G-20S-1C. "First pixel is even."

## 20-pin pinout
| pin | signal | pin | signal |
|---|---|---|---|
| 1 | Vss | 11 | Rxin1- |
| 2 | Vcc 3.3 | 12 | Rxin1+ |
| 3 | Vcc 3.3 | 13 | Vss |
| 4 | VEDID 3.3 | 14 | Rxin2- |
| 5 | NC | 15 | Rxin2+ |
| 6 | CLKEDID | 16 | Vss |
| 7 | DATAEDID | 17 | CLK- |
| 8 | Rxin0- | 18 | CLK+ |
| 9 | Rxin0+ | 19 | Vss |
| 10 | Vss | 20 | Vss |

## Bit mapping per lane (7 slots per pixel clock, first sent = leftmost)
```
Rxin0:  G0  R5  R4  R3  R2  R1  R0
Rxin1:  B1  B0  G5  G4  G3  G2  G1
Rxin2:  DE  VS  HS  B5  B4  B3  B2
```
(standard 18-bit VESA/SPWG map, same as THC63LVDM83 / SN75LVDS83)

## Timing (unit Tc = pixel clock)
| item | min | typ | max |
|---|---|---|---|
| DCLK | 43.3 MHz | 65 MHz | 68 MHz |
| H total | 1200 | 1344 | 1500 |
| H active | 1024 | 1024 | 1024 |
| V total (lines) | 771 | 806 | 850 |
| V active | 768 | 768 | 768 |

typ: 65 MHz / 1344 / 806 = 60.0 Hz. Serial rate = 7 × DCLK = 455 Mbps/lane at 65 MHz,
303 Mbps at 43.3 MHz (min). Blanking split (front/back porch) unconstrained in DE mode.

## Power sequence (or panel damage)
- Vcc rise t1 < 10 ms
- LVDS valid within 0–50 ms after Vcc (t2); never leave LVDS floating while Vcc up
- backlight ON only after LVDS valid (t5 = 200 ms after data valid)
- backlight OFF before LVDS invalid, LVDS stops before Vcc drops
- restart wait t4 = 150 ms

## Backlight
- single CCFL, inverter NOT included (X61 used a Sumida inverter board)
- 5 mA rms typ (2.0–6.5), ~624 Vrms running, strike voltage higher, 45–80 kHz
- keep lamp freq away from H freq (48.4 kHz @ typ timing) and harmonics
- connector JST BHSR-02VS-1 (HV white, LV black)

## EDID (DDC on pins 4/6/7): detailed timing block says 65 MHz, 1024+320 blank, 768+38 blank,
hsync offset 24 width 136, vsync offset 3 width 6.
