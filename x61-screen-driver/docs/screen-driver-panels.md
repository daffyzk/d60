# Screen-driver J2: panel compatibility and cables

J2 on the screen-driver is a Hirose **DF19L-20P-1H(52)** header. Its pinout copies the
**CMO N121X5-L02 / L06** panel input connector 1:1, so that panel needs a straight-through cable.
Other panels with the same DF19L-20P-1H connector can use **different pinouts**: they need a
remapped cable. Never plug a straight cable into a panel without checking its pin table first:
with the HV121X03 below, J2 PANEL_VDD lands on a panel GND pin (dead short).

Cable parts (both ends): housing **DF19G-20S-1C(06)** x2, crimp contacts **DF19-2830SCFA** (AWG 28-30).
Keep each LVDS +/- pair twisted together, ~20-40 cm max.

## J2 pinout (board side)

PTN3460 strapped single bus, 18 bpp (VESA/JEIDA identical at 18 bpp), EDID read from panel over DDC.

| J2 pin | Net | Signal |
|---|---|---|
| 1 | GND | |
| 2 | PANEL_VDD | panel 3.3 V (switched by U3) |
| 3 | PANEL_VDD | panel 3.3 V |
| 4 | +3V3_BR | EDID EEPROM 3.3 V (always on) |
| 5 | - | NC |
| 6 | DDC_SCL | EDID clock (2.2k pull-up) |
| 7 | DDC_SDA | EDID data (2.2k pull-up) |
| 8 / 9 | LVDS_A_N / _P | channel 0 (R0-R5, G0) |
| 10 | GND | |
| 11 / 12 | LVDS_B_N / _P | channel 1 (G1-G5, B0-B1) |
| 13 | GND | |
| 14 / 15 | LVDS_C_N / _P | channel 2 (B2-B5, DE, HS, VS) |
| 16 | GND | |
| 17 / 18 | LVDS_CLK_N / _P | clock |
| 19, 20 | GND | |

## Panels

| Panel | Res | Connector | Cable |
|---|---|---|---|
| CMO N121X5-L02, -L06 | 1024x768 | DF19L-20P-1H | straight 1:1 |
| BOE HV121X03-100 | 1024x768 | DF19L-20P-1H | **remapped**, table below |
| BOE HV121P01 | 1400x1050 | see its datasheet | adaptor cable (separate) |

Datasheets: `1024x768-XGA/`, `1400x1050-SXGA/`.

### N121X5-L02 / L06: straight

J2 pin n -> panel pin n, all 20.

### HV121X03-100: remapped

Source: `1024x768-XGA/HV121X03-100-BOE.pdf`, section 5.1 (BOE spec, 2006-12-26).
The HYDIS English PDF in the same folder is a scan; its table was not cross-checked.

| J2 pin | Signal | -> HV121X03 pin | Panel symbol |
|---|---|---|---|
| 2 | PANEL_VDD | 1 | VDD |
| 3 | PANEL_VDD | 2 | VDD |
| 1 | GND | 3 | VSS |
| 10 | GND | 4 | VSS |
| 8 | LVDS_A_N | 5 | RIN0- |
| 9 | LVDS_A_P | 6 | RIN0+ |
| 13 | GND | 7 | VSS |
| 11 | LVDS_B_N | 8 | RIN1- |
| 12 | LVDS_B_P | 9 | RIN1+ |
| 16 | GND | 10 | VSS |
| 14 | LVDS_C_N | 11 | RIN2- |
| 15 | LVDS_C_P | 12 | RIN2+ |
| 19 | GND | 13 | VSS |
| 17 | LVDS_CLK_N | 14 | RCLKIN- |
| 18 | LVDS_CLK_P | 15 | RCLKIN+ |
| 20 | GND | 16 | VSS |
| 4 | +3V3_BR | 17 | EDID 3.3V |
| - | GND | 18 | VSS: jumper to panel pin 16 inside the panel-side housing (J2 has 6 GND, panel has 7) |
| 6 | DDC_SCL | 19 | EDID Clk |
| 7 | DDC_SDA | 20 | EDID Data |
| 5 | NC | - | unused |

Check before first power-up: with the cable plugged into J2 only, beep panel-end pins 1/2 vs
3/4/7/10/13/16/18. They must not be shorted.
