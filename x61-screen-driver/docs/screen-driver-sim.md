# Screen-driver PCB: validation

Board: `screen-driver/screen-driver.kicad_pcb`, 42 x 40 mm, 4 layers, JLC04161H-3313 stackup
(L1 35 um / 3313 prepreg 0.0994 mm er 4.1 / In1 GND / core 1.265 / In2 GND / 3313 / L4 35 um).
Scripts in `screen-driver/tools/sim/`.

## 1. Impedance (2D field solver, `zsolve.py`)

Finite-difference quasi-static solver, solder mask 15 um er 3.8, grid 5 um (2.5 um changes < 0.1 ohm).

| geometry | result |
|---|---|
| single 0.127 | Z0 58.0 ohm, 5.82 ps/mm |
| single 0.15 | Z0 51.7 ohm |
| **LVDS** 0.127 / gap 0.15, coupled | **Zdiff 97.3 ohm** (with GND pour 0.3 mm away: 97.1) |
| **eDP** 0.15, gap 0.35 / 0.6 / 0.85 (loosely coupled) | **Zdiff 99.7 / 102.2 / 102.9 ohm** |

Sensitivity (LVDS): no mask 103.8, worst-case etch (-0.025 mm width) 105.9. All inside 100 ohm +-10 %
(eDP spec 85-100 +-15 %, LVDS panel termination 100). Order with JLC impedance control on this stackup
and quote "100 ohm diff, 0.127/0.15 on L1/L4" so they adjust the etch.

## 2. Current capacity (IPC-2221, `current.py`)

| net | I assumed | worst | DC drop (upper bound) |
|---|---|---|---|
| BL_PWR | 1.0 A (F301 rating) | 0.25 mm neck, 2 mm long: +13.6 C; main 0.5 mm: +4.3 C | 46 mV |
| BL_VIN | 1.0 A | +4.3 C | 19 mV |
| LCD_VCC | 1.0 A (panel IIS, 100 ms) | neck +13.6 C, main +4.3 C | 21 mV |
| PANEL_VDD | 1.0 A (panel IIS, 100 ms) | +4.3 C, vias 0.3 mm: +3.8 C | 33 mV |
| 3V_TS | 0.5 A | +0.9 C | 16 mV |
| +3V3_BR | 0.25 A | +1.3 C | 52 mV |
| VDD_1V8 | 0.15 A | +0.4 C | 11 mV |

Pass. Necks are short and sit on pads (heat-sinked), real rise lower.

## 3. Panel power-up through U3 (TPS22917, datasheet SLVSDW8B)

CT = C118 1 nF, QOD = R120 100 ohm, C119 1 uF + panel input caps.

| item | panel spec (N121X5 / HV121X03 / HV121P01) | board | |
|---|---|---|---|
| VDD rise T1 | <= 10 ms | ~1.6 ms (1.6 us/pF at 3.6 V) | pass |
| inrush | <= 1.5 A | ~40 mA (1.9 V/ms x ~20 uF) | pass |
| initial current | 1.0 A for 100 ms | U3 RON ~90 mOhm -> panel >= ~3.15 V (min 3.0) | pass |
| VDD fall (N121X5 only, "suggested") | 5 - 300 ms | ~0.5 - 6 ms, depends on panel caps; panel load speeds it up | soft: if a flash shows at power-off, raise R120 or drop it (internal 150 ohm) |

No SPICE needed: the switch is slew-limited far below any limit.

Panel LVDS input: |VID| 100-600 mV, VCM 1.125-1.375 V, 100 ohm termination. PTN3460 default swing fits;
check the PTN_CFG straps for 6-bit/18 bpp single channel.

## 4. Via transition, 3D FDTD (openEMS, `via_fdtd.py`)

Differential via pair L1 -> L4 through In1/In2 antipads (0.3 mm rule), real GND return via spacing,
2 x 50 ohm lumped ports, 4 mm leads, 0-12 GHz. Mesh 0.5 M cells, ~4 min per case.
Env: `nix-shell -p "python312.withPackages(ps:[ps.numpy ps.scipy ps.matplotlib ps.python-openems ps.python-csxcad])"`
(python-openems does not build on 3.13).

| case | TDR Zdiff (35 ps edge) | Sdd11 @1.35 GHz | Sdd21 @1.35 GHz |
|---|---|---|---|
| eDP: 0.15 mm, via pitch 0.6, GND via 1.35 mm away (DP1) | 98 - 104 ohm | -35.7 dB | -0.01 dB |
| LVDS: coupled pair splitting to vias at 1.0 mm pitch | 97 - 116 ohm (via pair) | -26 dB | -0.01 dB |

The LVDS hump is the via pair itself (1.0 mm pitch, merged antipads); widening the J2 stubs to 0.15 mm
(done) did not change it. ~30 ps long vs a 1.3 ns bit: irrelevant. Smaller antipads or a closer GND via
would flatten it if ever needed.

## 5. Eye (`tdr_eye.py`)

Periodic PRBS7 through the simulated Sdd21, Gaussian edges (eDP 80 ps, LVDS 250 ps).

| link | rate | eye height |
|---|---|---|
| eDP HBR | 2.7 Gbps | 100 % (fully open) |
| LVDS, SXGA+ worst case (108 MHz x 7) | 756 Mbps | 100 % |

![TDR and eye](screen-driver-tdr-eye.png)

Conclusion: the PCB is not the limit. What is not simulated and dominates in practice: the Framework
eDP flex + J1 connector, the PTN3460 driver itself (no IBIS model), and the 20-40 cm DF19 LVDS cable.
Bench check order: EDID/AUX read over J3, eDP link training status, then picture.

## 6. Crosstalk (`xtalk_geom.py` + `xtalk.py`)

`xtalk_geom.py` pulls every parallel run (< 10 deg, gap <= 1 mm, same layer) between a high-speed net and
any other net from the routed board. `xtalk.py` solves the N-conductor Maxwell C matrix of each
cross-section (same finite-difference core as `zsolve.py`, LVDS pair check: 98.0 ohm) and applies weak
coupling: NEXT = (Cm/C + Lm/L)/4 (saturating at 2 x len x tpd = tr), FEXT = (Cm/C - Lm/L)/2 x len x tpd / tr.
Edges: eDP 80 ps, LVDS 250 ps. Slow single-ended victims (straps, reset, enables) bounded by the
capacitive divider Cm/C x aggressor leg swing.

| aggressor -> victim | run | gap | result |
|---|---|---|---|
| DP0_P_C -> AUX_P_C (F.Cu) | 2.4 mm | 0.45 mm | 0.4 mV diff (0.1 % of swing) |
| LVDS_A <-> LVDS_B, LVDS_C <-> LVDS_CLK (B.Cu) | 8-10 mm | 0.27 mm (min) | 0.3 mV diff (0.1 %) |
| DP0 <-> DP1 pairs | 2.3-2.6 mm | 0.45-0.85 mm | <= 0.3 mV diff |
| LVDS_C_N -> PTN_DEV_CFG (strap, B.Cu) | 6.5 mm | 0.13 mm | <= 18 mV spike on a static strap, read only at reset |
| DP1_N_C -> PTN_RST_N | 1.3 mm | 0.25 mm | <= 7 mV spike (RST_N threshold ~1 V) |

Pass: worst high-speed victim 0.4 mV against a 100 mV LVDS / ~40 mV eDP budget. Output of the run:
`python3 xtalk.py geom.json` (geom from `xtalk_geom.py` via `tools/pcbgen/run.sh`).

## 7. Power distribution (`pdn_geom.py` + `pdn.py`)

`pdn_geom.py` walks the routed copper (tracks, vias, T-junctions) from each PTN3460 power pin to every cap
on the rail. `pdn.py` builds a lumped branch per cap: DC-bias-derated C, ESR, ESL, trace L
(0.110 nH / (w + 0.22 mm) per mm, fitted to `zsolve.py`), 0.4 nH per via, GND via. Sources: internal LDO
at pin 19 (assumed 50 mOhm + 160 nH), +3V3_BR through FB101 from LCD_VCC.
Targets: VDD_1V8 1.0 ohm (93 mA core, 50 % step, 3 %), +3V3_BR 2.5 ohm (130 mA, 50 % step, 5 %).
Currents from datasheet Table 18 (430 mW single supply, 290 mW dual: the difference is the 1V8 core).

Routed path to the nearest cap: pin 19 C115 2.8 mm, pin 45 C120 1.7 mm, pin 50 C121 2.8 mm,
pin 38 C121 4.8 mm, pins 13/14 C108 ~4 mm, **pin 6 C115 9.2 mm**. C113/C114 are 14-20 mm and 2 vias from
every pin: they act as bulk only.

| rail / pin | 1 k - 1 MHz | 1 - 10 MHz | 10 - 100 MHz | target |
|---|---|---|---|---|
| VDD_1V8 p6 | 0.77 @ 200 kHz | 0.55 | 0.63 | 1.0 |
| VDD_1V8 p19 | 0.76 | 0.33 | 0.37 | 1.0 |
| VDD_1V8 p45 | 0.77 | 0.70 | 0.47 | 1.0 |
| +3V3_BR p13/14 | **2.32 @ 50 kHz** | 0.63 | 0.28 | 2.5 |
| +3V3_BR p38/50 | **2.32 @ 50 kHz** | 1.54 @ 2.4 MHz | 0.62 | 2.5 |

![PDN impedance](screen-driver-pdn.png)

Pass up to ~150 MHz on every pin; above that the die / package capacitance (not modelled) takes over.
- Pin 6 is the weakest at high frequency. NXP's example decoupling puts 2.2 uF + 100 nF on pin 6: with that
  pair 2 mm away pin 6 drops to 0.23 ohm at 100 MHz (dashed curve). No room on this layout; not needed
  to pass. Do it on the shaped board.
- +3V3_BR: FB101 resonates with C107 (10 uF) near 50 kHz, close to the XGA line rate (48.4 kHz).
  Peak depends on the ferrite's low-frequency inductance (not specified): 1.5 uH -> 2.3 ohm, 3 uH -> 4.6 ohm.
  Worst case ~0.2-0.4 V ringing on a 100 mA step; PTN3460 VDD min 3.0 V. Bench fallback: bridge FB101
  (0 ohm: 0.12 ohm peak) or swap to BLM18PG221SN1D (~0.5 uH: 1.1 ohm).
