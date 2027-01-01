from pathlib import Path
import tempfile
import unittest
import zlib

from soundv_load import image, read_status, scan, upload


class MockCable:
    """Decode complete MPSSE write packets independently of the RTL."""
    def __init__(self, corrupt=False):
        self.state = self.mode = 0
        self.memory = bytearray()
        self.corrupt = corrupt

    def status(self):
        return ((0x5356 << 24) | (len(self.memory)//4 << 11) |
                (self.state << 8) | (self.mode << 4) | int(self.state == 4))

    def send(self, buf):
        while buf:
            if (buf[:6] != bytes.fromhex("4b0201 190400") or
                    buf[11:18] != bytes.fromhex("4b0203 19000000")):
                raise ValueError("unexpected DR transfer")
            value = int.from_bytes(buf[6:10], 'little')
            op = buf[10]
            if op == 0x51 and value == 0x53564c31:
                self.memory.clear()
                self.state = 1
            elif op == 0x52 and self.state == 1:
                self.memory.extend(buf[6:10])
            elif op == 0x53 and self.state == 1:
                if self.corrupt or zlib.crc32(self.memory) != value:
                    self.state = 5
                else:
                    self.state = 3
                    self.memory.extend(bytes(16384-len(self.memory)))
            elif op == 0x54 and self.state == 3:
                self.state, self.mode = 4, value
            else:
                raise ValueError("unexpected request")
            buf = buf[18:]


class LoaderTest(unittest.TestCase):
    def test_clear_tail_on_reload(self):
        cable = MockCable()
        upload(cable, bytes([0xa5])*16384, 1)
        upload(cable, b"1234", 0)
        self.assertEqual(cable.memory, b"1234"+bytes(16380))
        self.assertEqual(read_status(cable), (4, 4096, 0, 1))

    def test_bad_crc_prevents_start(self):
        cable = MockCable(corrupt=True)
        with self.assertRaises(RuntimeError):
            upload(cable, b"1234", 0)
        self.assertEqual(cable.state, 5)

    def test_scan_order(self):
        self.assertEqual(scan(0x52, 0x12345678).hex(), "4b020119040078563412524b020319000000")

    def test_reject_invalid_and_pad_tail(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root)/'test.bin'
            for data in [b'', b'\x7fELF', b'SVI1', bytes(16385)]:
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    image(path)
            path.write_bytes(b'abc')
            self.assertEqual(image(path), b'abc\0')


if __name__ == '__main__':
    unittest.main()
