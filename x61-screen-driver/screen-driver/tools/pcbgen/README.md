# pcbgen: scripts that built screen-driver.kicad_pcb

Run with KiCad's python: `./run.sh <script> args` (python 3.13 + kicad-base site-packages;
system python 3.14 segfaults in pcbnew). Never save straight into the project dir with
pcbnew.SaveBoard (it rewrites .kicad_pro): save elsewhere, then copy.

Order used (2026-12-05):
1. parse.py / gen.py / build.py  - netlist -> placed board
2. labels.py, logo.py            - silkscreen labels, daffy logo (back)
3. pairs.py in out               - rips all routing, moves eDP AC caps to top, hand-routes eDP + LVDS
                                   pairs, under-chip links (U2 pin 6->19, 50->38, 3->EP), GND return vias; all locked
4. exp.py-style DSN export, mark In1/In2 as (type power), then
   freerouting -de x.dsn -do x.ses -mp 30 --gui.enabled=false \
     --router.autorouter.via_in_pad=false --router.autorouter.via_touching_pad=false
   ((control (via_at_smd off)) in the DSN is ignored by freerouting 2.6)
5. imp.py board ses out          - import session, refill
6. pour.py in out                - F/B GND pours + 2 mm grid stitching vias
7. silk.py, lbl2.py              - hide 0402 refs on silk, label fixes
Checks: lens.py (pair lengths/skew), vipchk.py (vias in pads).
Paths inside the scripts point at the session scratchpad: adjust before reuse.
