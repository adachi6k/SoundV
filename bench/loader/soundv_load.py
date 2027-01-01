"""Load a trusted RV32I_Zmmul binary through SoundV's private Gowin ER2 protocol.

Run on Windows with the FTDI D2XX driver. No FPGA programming instructions
are used. The user-chain register is specific to the loader board image.
"""
import argparse
import ctypes as c
from pathlib import Path
import os
import time
import zlib

STATES = ('empty', 'loading', 'clearing', 'ready', 'running', 'error')
RESET = bytes.fromhex('4b053f 4b0000')
IDLE = bytes.fromhex('19000000')
DR = bytes.fromhex('4b0201')
END = bytes.fromhex('4b0203') + IDLE


def ir(value):
    return bytes.fromhex('4b0303 1b06') + bytes([value]) + END


def scan(op, data=0, read=False):
    # 40 LSB-first bits followed by a padding bit on Exit1-DR.
    return DR + bytes([0x39 if read else 0x19, 4, 0]) + data.to_bytes(4, 'little') + bytes([op]) + END


def image(path):
    b = path.read_bytes()
    if not 0 < len(b) <= 16384 or b.startswith((b'\x7fELF', b'SVI1')):
        raise ValueError('expected 1..16384 bytes of flat firmware, not ELF or SVI1')
    return b.ljust((len(b)+3) & ~3, b'\0')


class Cable:
    def __init__(self, serial):
        self.dll = c.WinDLL(str(Path(os.environ['SystemRoot']) / 'System32/ftd2xx.dll'))
        self.h = c.c_void_p()
        self.latency = c.c_ubyte()
        self.check(self.dll.FT_OpenEx(c.c_char_p(serial.encode('ascii')), 1, c.byref(self.h)))

    @staticmethod
    def check(code):
        if code:
            raise OSError(f'FTDI error {code}')

    def connect(self):
        d, h = self.dll, self.h
        self.check(d.FT_GetLatencyTimer(h, c.byref(self.latency)))
        self.check(d.FT_SetLatencyTimer(h, 2))
        self.check(d.FT_SetTimeouts(h, 3000, 3000))
        self.check(d.FT_SetBitMode(h, 0, 0))
        self.check(d.FT_SetBitMode(h, 0x0b, 2))
        time.sleep(.08)
        self.check(d.FT_Purge(h, 3))
        # Enable divide by five explicitly. 12 MHz / (2 * 12) = 500 kHz.
        self.send(bytes.fromhex('8b 86 0b00 80 08 0b'))
        time.sleep(.06)
        self.check(d.FT_Purge(h, 3))
        self.send(RESET)
        if self.code(0x11) != 0x1081b:
            raise RuntimeError('expected GW5AST-138')
        status = self.code(0x41)
        user = self.code(0x13)
        print(f'USERCODE={user:08X} STATUS={status:08X}', flush=True)
        if status & 0x82001 != 0x2000:
            raise RuntimeError('FPGA not configured cleanly')
        self.send(ir(0x43))

    def close(self):
        if self.latency.value:
            self.dll.FT_SetLatencyTimer(self.h, self.latency.value)
        self.dll.FT_SetBitMode(self.h, 0, 0)
        self.dll.FT_Close(self.h)

    def send(self, data):
        n = c.c_ulong()
        self.check(self.dll.FT_Write(self.h, data, len(data), c.byref(n)))
        if n.value != len(data):
            raise IOError('short FT_Write')

    def receive(self, req):
        self.send(req + b'\x87')
        n = c.c_ulong()
        buf = c.create_string_buffer(5)
        self.check(self.dll.FT_Read(self.h, buf, 5, c.byref(n)))
        if n.value != 5:
            raise IOError('short FT_Read')
        return buf.raw

    def code(self, op):
        r = self.receive(ir(op) + DR + bytes.fromhex('390200000000 3b0600 6b0001 4b0101') + IDLE)
        return int.from_bytes(r[:3], 'little') | ((r[3] >> 1 | r[4] & 128) << 24)

    def status(self):
        raw = self.receive(scan(0, read=True))
        return int.from_bytes(raw, 'little')


def read_status(cable):
    # Cross-domain reply can be changing during a scan. Require two matches.
    last = None
    for _ in range(10):
        value = cable.status()
        if value == last and value >> 24 == 0x5356:
            state = value >> 8 & 7
            if state < len(STATES):
                return state, (value >> 11) & 8191, value >> 4 & 15, value & 15
        last = value
    raise RuntimeError(f'no stable SoundV signature, ER2={last:010X}')


def report(s):
    state, words, mode, flags = s
    print(f'{STATES[state]} words={words} mode={mode} flags={flags:x}', flush=True)


def expect(cable, state, words):
    s = read_status(cable)
    if s[:2] != (state, words) or s[3] & 8:
        report(s)
        raise RuntimeError('unexpected loader state')
    return s


def upload(cable, data, mode):
    cable.send(scan(0x51, 0x53564c31))
    expect(cable, 1, 0)
    for offset in range(0, len(data), 512):
        chunk = data[offset:offset+512]
        cable.send(b''.join(scan(0x52, int.from_bytes(chunk[i:i+4], 'little'))
                            for i in range(0, len(chunk), 4)))
        expect(cable, 1, (offset + len(chunk)) // 4)
    crc = zlib.crc32(data)
    cable.send(scan(0x53, crc))
    time.sleep(.01)
    expect(cable, 3, 4096)
    print(f'CRC32={crc:08X} accepted, {len(data)} bytes, tail cleared', flush=True)
    cable.send(scan(0x54, mode))
    time.sleep(.02)
    s = expect(cable, 4, 4096)
    if s[2] != mode or not s[3] & 1:
        raise RuntimeError('start not confirmed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serial', required=True, help='FTDI channel A serial')
    parser.add_argument('file', type=Path, nargs='?')
    parser.add_argument('--recital', action='store_true', help='enable the matching recital display')
    parser.add_argument('--command', type=lambda x: int(x, 0))
    args = parser.parse_args()
    if args.recital and not args.file:
        parser.error('--recital requires a firmware image')
    if args.command is not None and not 0 <= args.command <= 0xffffffff:
        parser.error('command outside uint32')
    data = image(args.file) if args.file else None
    cable = Cable(args.serial)
    try:
        cable.connect()
        report(read_status(cable))
        if data:
            upload(cable, data, int(args.recital))
        if args.command is not None:
            s = expect(cable, 4, 4096)
            if s[3] & 2:
                raise RuntimeError('command FIFO full')
            cable.send(scan(0x55, args.command))
        if data or args.command is not None:
            time.sleep(.2)
            report(expect(cable, 4, 4096))
        cable.send(RESET)
    finally:
        cable.close()


if __name__ == '__main__':
    main()
