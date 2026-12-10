# thinklight

Replacement for the X61 ThinkLight flex. 0.6 mm 2-layer FR4 on the original outline: 6.5 × 6.5 mm body,
1.625 mm bare wings in the middle 3 mm band (9.75 mm overall). WS2812B-2020 centred in the top band, its top
1 mm from the top edge; C1 100 nF; three wire pads (silk on the back).

| pad | net  | note |
|-----|------|------|
| 1   | +5V  | ~40 mA all white |
| 2   | GND  | twist with DIN |
| 3   | DIN  | 5 V data |

Wiring: ~30 cm of 30-32 AWG stranded wire through hinge hole B (with the Wi-Fi coax) to the base board.
The 74AHCT1G125 level shifter and 33 Ω series resistor sit at the **base** end, so the long wire is driven
from a 5 V buffer. Twist DIN with GND. Driven by ZMK as RGB underglow, chain length 1.

Status: routed, DRC clean, fab files in `fab/`. LED assumed to fire out of the board face.
