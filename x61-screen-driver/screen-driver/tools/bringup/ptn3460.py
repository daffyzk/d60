#!/usr/bin/env python3
"""PTN3460 bring-up over I2C (J3 "PTN I2C", Qwiic pinout: 1 GND, 2 +3V3_BR, 3 SDA, 4 SCL).

Linux i2c-dev, no dependencies (Raspberry Pi, CH341/FT232H/MCP2221 USB adapters with a kernel driver).
Address: DEV_CFG pulled down by R108 -> 0x40 8-bit = 0x20 7-bit (open would be 0xC0 = 0x60).

Register map (from coreboot src/drivers/i2c/ptn3460, NXP doesn't publish the programming guide):
  0x00-0x7F  EDID window: the emulation table selected by 0x85 (edid_rom_access_ctrl)
  0x80-0x98  config block, layout CONFIG below; register writes override the CFG pins
  0xE8-0xEB  flash command (not implemented here: writes are RAM only, lost at power-off)
Registers must be written after HPD is high (datasheet 8.3.11). No I2C traffic while VDD(3V3) ramps.

Usage:
  ptn3460.py [-b BUS] probe                  check the chip answers
  ptn3460.py [-b BUS] config                 read and decode the config block
  ptn3460.py [-b BUS] dump                   hex dump 0x00-0xFF
  ptn3460.py [-b BUS] edid N [out.bin]       read emulation table N (0-6), decode, optionally save
  ptn3460.py [-b BUS] write-edid N file.bin  load a 128-byte EDID into table N (RAM)
  ptn3460.py [-b BUS] emulate N|off          serve table N to the source instead of the panel's EEPROM
  ptn3460.py [-b BUS] set REG VAL            write one register (hex or decimal)
  ptn3460.py gen-edid out.bin                N121X5-L06 EDID from its datasheet (for drm.edid_firmware)
  ptn3460.py decode file.bin                 decode an EDID file
  ptn3460.py selftest                        offline checks of the EDID code
"""
import argparse
import ctypes
import fcntl
import os
import struct
import sys

ADDR = 0x20
I2C_RDWR, I2C_M_RD = 0x0707, 0x0001
CFG_OFF, CFG_LEN = 0x80, 0x19

# (offset from 0x80, size, name, note)
CONFIG = [
    (0x00, 1, 'dp_interface_ctrl', ''),
    (0x01, 1, 'lvds_interface_ctrl1', 'coreboot boards: 0x01 single bus, |0x0b dual, |0x20 18 bpp'),
    (0x02, 1, 'lvds_interface_ctrl2', ''),
    (0x03, 1, 'lvds_interface_ctrl3', ''),
    (0x04, 1, 'edid_rom_emulation', 'bit0 = emulation on, bits 3:1 = table served'),
    (0x05, 1, 'edid_rom_access_ctrl', 'table mapped at 0x00-0x7F'),
    (0x06, 3, 'pwm_min', ''),
    (0x09, 3, 'pwm_max', ''),
    (0x0C, 1, 'fast_link_ctrl', ''),
    (0x0D, 1, 'pin_cfg_ctrl1', ''),
    (0x0E, 1, 'pin_cfg_ctrl2', ''),
    (0x0F, 1, 'pwm_default', ''),
    (0x10, 2, 'pwm_value', 'little-endian'),
    (0x12, 1, 'pwm_default_freq', ''),
    (0x13, 1, 't3_timing', 'LVDS video -> BKLTEN'),
    (0x14, 1, 't12_timing', 'PVCCEN low hold'),
    (0x15, 1, 'backlight_ctrl', ''),
    (0x16, 1, 't2_delay', 'PVCCEN -> LVDS video'),
    (0x17, 1, 't4_timing', 'BKLTEN off -> video off'),
    (0x18, 1, 't5_delay', 'video off -> PVCCEN low'),
]


class Msg(ctypes.Structure):
    _fields_ = [('addr', ctypes.c_uint16), ('flags', ctypes.c_uint16),
                ('len', ctypes.c_uint16), ('buf', ctypes.POINTER(ctypes.c_uint8))]


class RdWr(ctypes.Structure):
    _fields_ = [('msgs', ctypes.POINTER(Msg)), ('nmsgs', ctypes.c_uint32)]


class Bus:
    def __init__(self, n, addr=ADDR):
        self.fd = os.open(f'/dev/i2c-{n}', os.O_RDWR)
        self.addr = addr

    def _xfer(self, *msgs):
        arr = (Msg * len(msgs))(*msgs)
        fcntl.ioctl(self.fd, I2C_RDWR, RdWr(arr, len(msgs)))

    def read(self, reg, n):
        """Register read with repeated start; chunks of 32 for adapters with small buffers."""
        out = bytearray()
        while n > 0:
            k = min(n, 32)
            w = (ctypes.c_uint8 * 1)(reg)
            r = (ctypes.c_uint8 * k)()
            self._xfer(Msg(self.addr, 0, 1, w), Msg(self.addr, I2C_M_RD, k, r))
            out += bytes(r)
            reg, n = reg + k, n - k
        return bytes(out)

    def write(self, reg, data):
        for i, v in enumerate(data):        # byte at a time, like coreboot
            b = (ctypes.c_uint8 * 2)(reg + i, v)
            self._xfer(Msg(self.addr, 0, 2, b))


# ---------------------------------------------------------------- EDID

def edid_checksum_ok(e):
    return len(e) == 128 and sum(e) % 256 == 0


def edid_fix_checksum(e):
    e = bytearray(e[:127])
    e.append((-sum(e)) % 256)
    return bytes(e)


def dtd_decode(d):
    clk = struct.unpack('<H', d[0:2])[0] * 10e3
    if clk == 0:
        return None
    ha, hb = d[2] | (d[4] >> 4) << 8, d[3] | (d[4] & 15) << 8
    va, vb = d[5] | (d[7] >> 4) << 8, d[6] | (d[7] & 15) << 8
    hfp, hsw = d[8] | (d[11] >> 6) << 8, d[9] | ((d[11] >> 4) & 3) << 8
    vfp, vsw = d[10] >> 4 | ((d[11] >> 2) & 3) << 4, d[10] & 15 | (d[11] & 3) << 4
    hz = clk / ((ha + hb) * (va + vb))
    return (f'{ha}x{va} @ {hz:.2f} Hz, {clk / 1e6:.2f} MHz, '
            f'H {ha}+{hfp}+{hsw}+{hb - hfp - hsw} V {va}+{vfp}+{vsw}+{vb - vfp - vsw}')


def edid_decode(e):
    lines = []
    if e[:8] != bytes([0, 255, 255, 255, 255, 255, 255, 0]):
        lines.append('header: BAD (not an EDID, or empty table)')
        return lines
    m = struct.unpack('>H', e[8:10])[0]
    mfg = ''.join(chr(((m >> s) & 31) + 64) for s in (10, 5, 0))
    lines.append(f'header ok, manufacturer {mfg}, product 0x{struct.unpack("<H", e[10:12])[0]:04x}, '
                 f'EDID {e[18]}.{e[19]}, checksum {"ok" if edid_checksum_ok(e) else "BAD"}')
    lines.append(f'input 0x{e[20]:02x} ({"digital" if e[20] & 0x80 else "analog"}), '
                 f'size {e[21]} x {e[22]} cm')
    for i in range(4):
        d = e[54 + 18 * i: 72 + 18 * i]
        t = dtd_decode(d)
        if t:
            lines.append(f'timing {i + 1}: {t}')
        elif d[3] in (0xFC, 0xFE, 0xFF):
            lines.append(f'text {i + 1}: {d[5:].decode("ascii", "replace").strip()}')
    return lines


def n121x5_edid():
    """N121X5-L06 EDID, transcribed from its datasheet section 5.5 (bytes 0-9: fixed header + 'AUO' ID).
    Deviations: the datasheet table's timings are 54.16 MHz = 50 Hz and 43.33 MHz = 40 Hz (low-refresh modes);
    here timing 1 is the typical 65 MHz = 60 Hz (section 6 timing table, same 1344 x 806 totals) and timing 2
    is the datasheet's 50 Hz. Bytes 71/89 (sync flags) are not legible: 0x18 = digital separate sync, H-/V-.
    The panel is DE-only, so sync widths don't matter."""
    e = bytearray(128)
    e[0:8] = bytes([0, 255, 255, 255, 255, 255, 255, 0])
    e[8:10] = struct.pack('>H', (ord('A') - 64) << 10 | (ord('U') - 64) << 5 | (ord('O') - 64))
    e[10:54] = bytes.fromhex(
        '0040' '00000000' '3010' '0103' '80191278' 'ea'
        'fe60955551872622' '5054' '210800' + '01' * 16)
    dtd = bytes.fromhex('6419' '004041' '002630' '1888' '3600' 'f6b800' '0000' '18')
    dtd50 = bytes.fromhex('2815' '004041' '002630' '1888' '3600' 'f6b900' '0000' '18')
    e[54:72], e[72:90] = dtd, dtd50
    e[90:108] = bytes.fromhex('0000000f00' '614332' '614328' '0f01' '00' '0daf' '0714')
    e[108:126] = bytes.fromhex('000000fe00') + b'N121X5-L06   '
    e[126] = 0
    return edid_fix_checksum(e)


# ---------------------------------------------------------------- commands

def cmd_config(bus):
    raw = bus.read(CFG_OFF, CFG_LEN)
    for off, n, name, note in CONFIG:
        v = raw[off:off + n]
        val = '0x' + v[::-1].hex() if n > 1 else f'0x{v[0]:02x}'
        print(f'0x{CFG_OFF + off:02x}  {name:22s} {val:10s} {note}')
    return raw


def cmd_dump(bus):
    raw = bus.read(0, 256)
    for i in range(0, 256, 16):
        print(f'{i:02x}: ' + ' '.join(f'{b:02x}' for b in raw[i:i + 16]))


def cmd_edid(bus, n, out=None):
    bus.write(CFG_OFF + 5, [n])
    e = bus.read(0, 128)
    print('\n'.join(edid_decode(e)))
    if out:
        open(out, 'wb').write(e)
        print('saved', out)


def cmd_write_edid(bus, n, path):
    e = open(path, 'rb').read()
    if len(e) < 128:
        sys.exit(f'{path}: {len(e)} bytes, need 128')
    e = e[:128]
    if not edid_checksum_ok(e):
        sys.exit(f'{path}: checksum bad, refusing')
    bus.write(CFG_OFF + 5, [n])
    bus.write(0, e)
    back = bus.read(0, 128)
    print('verify', 'ok' if back == e else 'MISMATCH')


def selftest():
    e = n121x5_edid()
    assert edid_checksum_ok(e)
    d = edid_decode(e)
    assert 'manufacturer AUO' in d[0], d
    assert d[2].startswith('timing 1: 1024x768 @ 60'), d
    print('\n'.join(d))
    print('selftest ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('-b', '--bus', type=int, default=1, help='/dev/i2c-N (default 1, Raspberry Pi)')
    ap.add_argument('-a', '--addr', type=lambda s: int(s, 0), default=ADDR)
    ap.add_argument('cmd')
    ap.add_argument('args', nargs='*')
    a = ap.parse_args()
    num = lambda s: int(s, 0)
    if a.cmd == 'selftest':
        return selftest()
    if a.cmd == 'gen-edid':
        open(a.args[0], 'wb').write(n121x5_edid())
        return print('\n'.join(edid_decode(n121x5_edid())), '\nsaved', a.args[0])
    if a.cmd == 'decode':
        return print('\n'.join(edid_decode(open(a.args[0], 'rb').read()[:128])))
    bus = Bus(a.bus, a.addr)
    try:
        if a.cmd == 'probe':
            v = bus.read(CFG_OFF, 1)
            print(f'PTN3460 at 0x{a.addr:02x} answers (0x80 = 0x{v[0]:02x})')
        elif a.cmd == 'config':
            cmd_config(bus)
        elif a.cmd == 'dump':
            cmd_dump(bus)
        elif a.cmd == 'edid':
            cmd_edid(bus, num(a.args[0]), a.args[1] if len(a.args) > 1 else None)
        elif a.cmd == 'write-edid':
            cmd_write_edid(bus, num(a.args[0]), a.args[1])
        elif a.cmd == 'emulate':
            v = 0 if a.args[0] == 'off' else (num(a.args[0]) << 1) | 1
            bus.write(CFG_OFF + 4, [v])
            print(f'0x84 = 0x{v:02x}; Linux rereads EDID on: echo detect > /sys/class/drm/card*-eDP-1/status (a reboot may cut LCD_VCC = RAM lost)')
        elif a.cmd == 'set':
            bus.write(num(a.args[0]), [num(a.args[1])])
            print(f'0x{num(a.args[0]):02x} = 0x{bus.read(num(a.args[0]), 1)[0]:02x}')
        else:
            ap.error(f'unknown command {a.cmd}')
    except OSError as e:
        sys.exit(f'I2C error: {e} (no ACK at 0x{a.addr:02x}? board powered, HPD high, SDA/SCL not swapped?)')


if __name__ == '__main__':
    main()
