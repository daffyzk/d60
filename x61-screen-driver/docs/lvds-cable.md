# LVDS cable: screen-driver J2 to panel

J2 on the screen-driver is a **male** DF19L-20P-1H(52) header with the **X61 XGA pinout** (CMO N121X5 layout).
The cable is **female on both ends** (DF19G-20S-1C), straight, pin *n* to pin *n*, 20-40 cm.

```
J2 (male) -> straight F-F DF19 cable -> XGA panel
J2 (male) -> straight F-F DF19 cable -> XGA->SXGA+ adapter (male in, female out) -> HV121P01 SXGA+ panel
```

Straight F-F DF19 cables are hard to buy (the "LVDS 1ch 8bit" ones are DF19 to some JST). Make one from two of
those: re-pin both DF19 ends to the layout below, cut a few cm from the JST ends, splice colour to colour.

## Target layout (both ends identical)

Pin 1 = triangle mark on the housing, hold it on the left.

| slot | colour | signal |
|---|---|---|
| 1 | black | GND |
| 2, 3 | red | 3.3 V panel |
| 4 | red / spare | EDID 3.3 V (optional) |
| 5 | empty | NC |
| 6, 7 | spare | EDID CLK / DATA (optional, PTN3460 can emulate EDID) |
| 8 / 9 | blue / white, pair 1 | LVDS A - / + |
| 10 | black | GND |
| 11 / 12 | blue / white, pair 2 | LVDS B - / + |
| 13 | black | GND |
| 14 / 15 | blue / white, pair 3 | LVDS C - / + |
| 16 | black | GND |
| 17 / 18 | blue / white, pair 4 | LVDS CLK - / + |
| 19, 20 | black / empty | GND |

Minimum: 2 power, 4 pairs, 3-4 grounds (10, 13, 16 at least). The 8-bit cable's 5th pair is spare.

## Re-pinning

- Release a contact: press its locking tab through the housing window with a needle, pull the wire from the back.
  Bend the tab out a little before reinserting so it locks.
- Move a twisted pair as a set (blue to -, white to +). Confirm the pairing by continuity, not colour.
- Same colour order on both ends, so the splice is colour to colour.

## Rules (no impedance measurement needed)

- 20-40 cm. Keep each pair twisted through the splice; cut and join all pairs at the same point
  (pair-to-pair length within ~2 cm, ~50 ps/cm).
- Multimeter before first use: pin *n* to pin *n* end to end; 3.3 V (2, 3) not shorted to GND (1, 10, 13, 16, 19, 20).
- Sparkles / flicker / wrong colours on the panel: suspect the cable first.

## Before first power-up

Check the adapter by continuity: its SXGA+ output pins 1-2 (VDD) should ring to input pins 2-3. If they ring to
input 1-2 instead, the X61 uses the other (HV121) pinout and J2's map must be swapped back.
