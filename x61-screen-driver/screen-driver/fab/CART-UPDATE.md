# DigiKey cart update (pending, 2026-12-09)

The cart was loaded from the pre-refactor `digikey-bom-plus-upload.csv` (commit `0243f51`). Changes since then:
the LED driver moved onto screen-driver, J5 (10-pin, later the 4-pin USB link), J6 and the touch pads were removed.
Simplest: clear the cart and re-upload the current `digikey-bom-plus-upload.csv`. Or edit it by hand:

## Remove

| MPN | was | why |
|---|---|---|
| SM10B-SRSS-TB(LF)(SN) | 2 | old 10-pin J5 link |
| SHR-10V-S-B | 15 | its cable housings |

## Change quantity

| MPN | old → new | why |
|---|---|---|
| SM04B-SRSS-TB(LF)(SN) | 4 → 2 | only J3 left |
| CL05A105KA5NQNC | 10 → 5 | C301 gone, only C119 |
| SHR-04V-S-B | 30 → 20 | J3 + OLED cable housings only |

## Add (LED driver, check stock)

| MPN | qty | refs |
|---|---|---|
| TPS92510DGQR | 3 | U4 |
| GRM31CR6YA106KA12L | 10 | C201, C202, C207 |
| GRM188R71H104KA93D | 10 | C203 |
| GRM155R71H103KA88D | 10 | C204 |
| GRM155R71H223KA12D | 10 | C205 |
| GRM188R71E104KA01D | 10 | C206 |
| SS24-E3/52T | 5 | D201 |
| SRN6045TA-330M | 3 | L201 (Isat ≥ 0.7 A needed) |
| RC0402FR-07100KL | 10 | R201, R202 |
| RC0402FR-07330KL | 10 | R203 |
| RC0402FR-071KL | 10 | R204 |
| RL1206FR-070R4L | 5 | R205 |
| SM02B-SRSS-TB(LF)(SN) | 3 | J4 |

Unchanged: SHR-02V-S-B ×20, SSH-003T-P0.2-H ×200.

If the cart came from `digikey-bom-upload.csv` (non-plus) instead: remove SHR-10V-S-B ×6, SHR-04V-S-B → 10,
and add SHR-02V-S-B ×6.

Not in any DigiKey BOM yet: ThinkLight board (WS2812B-2020 + 0402 100 nF, JLC assembly) and the base board
(nRF52840-QIAA, CH334, Kyocera 046809610110846+, Amphenol 10156001-051100LF, ...), added after its schematic.
