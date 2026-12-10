# screen-driver bring-up

Goal: prove the PTN3460 turns the Framework 13's eDP into LVDS the X61 panel shows. Go stage by stage;
don't move on until a stage passes. Expensive parts (Framework mainboard, panel) come in last.

Tool: `screen-driver/tools/bringup/ptn3460.py` (Linux i2c-dev, no dependencies). `ptn3460.py --help`.

## What the straps should give

| pin | net | part | level | meaning |
|---|---|---|---|---|
| 56 EPS_N | PTN_EPS_N | R101 10k up | high | 3.3 V only, internal 1.8 V regulator |
| 12 DEV_CFG | PTN_DEV_CFG | R108 10k down | low | I2C slave at 0x40 (8-bit) = **0x20** (7-bit) |
| 20 TESTMODE | PTN_TESTMODE | R104 10k down | low | CFG1-4 are config pins, not JTAG |
| 21 CFG1 | PTN_CFG1 | R105 10k down | low | single LVDS bus |
| 22 CFG2 | PTN_CFG2 | R106 10k up | high | 18 bpp |
| 23 CFG3 | PTN_CFG3 | R107 10k down | low | 2-lane eDP |
| 27 CFG4 | PTN_CFG4 | R113 10k up (R114 not fitted) | high | EDID from the panel's EEPROM (no emulation) |
| 10 PD_N | PTN_PD_N | R102 10k up | high | never sleeps |
| 9 RST_N | PTN_RST_N | R103 10k up + C116 100n | RC | power-on reset; short TP102 to GND to reset |

Backlight: the LED driver (U4 TPS92510) is on this board. BL_EN / BL_PWM come from the Framework
(BL_ENABLE / BL_PWM_DIM) through R116 / R118 (0R). The PTN3460's BKLTEN / PWMO are not used (no-connect).
LED strip on J4 (pin 1 = LED+, pin 2 = LED-), 500 mA set by R205 (0.4 ohm). The board sits in the base:
J4's two wires run ~30 cm through a hinge hole to the strip (twisted pair). No USB link any more (J5 and
the TP301-304 touch pads were removed 2026-12-09; the dongle lives on the base board).

## Stage 0: bare board (before soldering)

Meter on ohms, between each net and GND (TP105). Expect open / high kOhm, never a short:
+3V3_BR (J3 pin 2), VDD_1V8 (TP101), LCD_VCC (C117), PANEL_VDD (TP103), BL_PWR / BL_VIN (F301 ends, TP201),
LED+ / LED- (TP202 / TP203). BL_SW (D201 cathode) to GND too.

## Stage 1: after assembly, unpowered

1. Look at U2 (bottom side) under a loupe: no bridges between its 56 pins, all four sides wetted.
   The exposed pad can't be seen: check it in stage 3 (current and 1.8 V).
2. Resistance to GND again. Now chips are on, so expect hundreds of ohms to kOhms, still never < 10 Ohm.
   LCD_VCC to +3V3_BR: < 1 Ohm (FB101).
3. Check the straps with the meter against the table above (pull-up = ~10 k to +3V3_BR, pull-down = ~10 k to GND).

## Stage 2: bench power, no Framework, no panel

Feed 3.3 V into **J3 pin 2 (+3V3_BR), pin 1 GND** from a bench supply, **current limit 150 mA**.
This also back-feeds LCD_VCC through FB101 (harmless, J1 is unplugged).

| check | where | expect | if not |
|---|---|---|---|
| supply current | bench supply | well under the limit, steady (PTN3460 idle, no eDP link) | at the limit = short: off, recheck stage 1 |
| 1.8 V | TP101 | 1.7 - 1.9 V | 0 V: EPS_N low (R101) or regulator pins 17/18/19; 3.3 V: short to +3V3_BR |
| RST_N | TP102 | 3.3 V | |
| HPD | TP104 | goes high < 90 ms after power-on (no source needed) | stuck low: chip not running (EP not soldered, 1.8 V, reset) |
| PANEL_VDD | TP103 | 0 V (PVCCEN only rises with video) | 3.3 V: U3 / R115 problem |
| U2 temperature | finger | lukewarm at most | |

## Stage 3: I2C

Host: Raspberry Pi (bus 1) or any USB-I2C adapter with a Linux driver. Wire **GND, SDA, SCL only**
(J3 pins 1, 3, 4). Leave J3 pin 2 off the host, or the host's 3.3 V fights the bench supply.

**The PTN3460's I2C pins are not failsafe.** Power the board first, then connect or start the host.
No I2C traffic while the board's 3.3 V comes up.

```
ptn3460.py -b 1 probe          # "PTN3460 at 0x20 answers"
ptn3460.py -b 1 config | tee ptn-config-default.txt
ptn3460.py -b 1 dump   | tee ptn-dump-default.txt
i2cdetect -y 1                 # 20 should show (and nothing at 60)
```

Keep the default dumps: they are the factory config, useful to compare after any experiment.
Register writes are RAM only (lost at power-off); the flash-write sequence isn't implemented.

No ACK: SDA/SCL swapped, HPD not high yet (chip not up), wrong bus number, or DEV_CFG not low (try `-a 0x60`).

## Stage 4: Framework, no panel

1. **Disconnect the bench supply.** From here the board runs on LCD_VCC from the Framework.
2. Plug the eDP cable (J1), leave J2 / J4 empty. Boot Linux.
3. **Before connecting anything to J4:** measure BL_VIN (TP201) to GND. It's the
   Framework's backlight supply, well above 3.3 V (12-17 V expected; the 3-LED strings need > ~10.5 V).
   J4 stays unplugged until stage 6.
4. Checks:
   - TP104 HPD high, VDD_1V8 still 1.7 - 1.9 V.
   - `cat /sys/class/drm/card*-eDP-1/status` -> `connected`.
   - `dmesg | grep -iE 'edp|dp aux|link train'`: AUX transfers ok. With no panel there is no EDID, so the
     kernel may give up on the mode. That's expected at this stage.
   - Optional: the PTN3460 registers through the eDP AUX channel too (DPCD vendor area at 0x510, if the kernel
     has `CONFIG_DRM_DP_AUX_CHARDEV`: `/dev/drm_dp_aux*`).

## Stage 5: panel

1. Power off. Plug the DF19 panel cable into J2 and the X61 panel. Leave J4 (LED strip) unplugged for now:
   **to see the picture, shine a flashlight at the panel** at an angle. Backlight is stage 6.
2. Boot. Expect, in order:
   - EDID read from the panel: `edid-decode /sys/class/drm/card*-eDP-1/edid` shows AUO, 1024x768.
   - Link training ok (dmesg), PVCCEN high -> **TP103 PANEL_VDD = 3.3 V**.
   - Image (flashlight). Text console or a full-screen colour test (`ptn3460.py` doesn't drive video).
3. Scope, if available: LVDS clock pair at J2 ~65 MHz (60 Hz) or ~54 MHz (50 Hz).

### If something fails

| symptom | likely | try |
|---|---|---|
| no EDID / wrong modes | DDC to panel (J2 pins 6, 7, 4), panel EEPROM | fallback EDID, below |
| link training fails | eDP lanes / AC caps C101-C106 / cable | dmesg; try 1 lane: CFG3 high (swap R107 for a pull-up) |
| PANEL_VDD stays 0 V | no video detected, U3 | PTN `config`, check HPD stays high |
| image garbled / wrong colours | 18 vs 24 bpp, bus mapping | CFG2 (R106), `lvds_interface_ctrl1` (0x81) |
| image shifted / unstable | timing | try the 50 Hz mode (`xrandr` / `modetest`) |

### Fallback EDID

The panel's datasheet EDID is built into the tool (timing 1 = 60 Hz typical, timing 2 = 50 Hz from the
datasheet table):

```
ptn3460.py gen-edid n121x5.bin
```

- Easiest, Linux side: copy to `/lib/firmware/edid/n121x5.bin`, boot with
  `drm.edid_firmware=eDP-1:edid/n121x5.bin`.
- Or PTN3460 emulation (RAM): `ptn3460.py write-edid 0 n121x5.bin && ptn3460.py emulate 0`, then
  make the kernel re-read it: `echo detect | sudo tee /sys/class/drm/card*-eDP-1/status`. A reboot may cut
  LCD_VCC and wipe the RAM copy. (CFG4 says emulation off, but register writes override pins.)

## Stage 6: LED backlight (U4)

The panel's CCFL is replaced by an LED strip (30 parallel x 3 series, ~9.5 V at 500 mA). First test into a
dummy load, then the strip.

1. Power off. On J4 put a dummy: 3 white LEDs in series with a 10 ohm resistor, or the strip itself if you
   trust its wiring (pin 1 = LED+). With J4 open the buck output just sits at BL_VIN (a buck can't go above
   its input), so open load is safe, but **never plug the strip in while powered**: C207 charged to BL_VIN
   dumps straight into the LEDs.
2. Boot. With the backlight on in Linux (`/sys/class/backlight/*/brightness` > 0):
   - BL_EN (at R116) high, BL_PWM (at R118) toggling.
   - TP202 (LED+) ~9-10 V, TP203 (LED-) ~0.2 V at full brightness (0.2 V / 0.4 ohm = 500 mA).
   - U4 / L201 / D201 warm, not hot. Supply current from the Framework rail ~0.5 A at 12 V.
3. Dim to minimum and back: the brightness should follow PWM with no flicker; buzz from L201 at low duty
   is normal-ish, ceramic caps may sing.
4. Only then plug the strip into J4 inside the panel.

| symptom | likely | try |
|---|---|---|
| LED+ = BL_VIN, no current | strip open / reversed, J4 pinout | check polarity, meter the strip with the diode range |
| current far from 500 mA | R205 value / solder, sense pin | measure TP203 voltage |
| U4 does nothing | EN low (R116 missing), BL_VIN too low, EP not soldered | BL_EN on R116, TP201 |
| hot D201 / L201 | wrong inductor (saturating), shorted strip | L201 Isat >= 0.7 A |

## Record

Note for each board: supply current in stage 2, TP101 voltage, the default config dump, the EDID the
Framework read, and what the panel showed. Those go into the shaped-board revision.
