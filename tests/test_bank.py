"""Check the host-generated data bank independently of the RISC-V toolchain."""
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench/game"))
from pack import pack


class BankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = (ROOT / "build/game/bank.bin").read_bytes()

    def test_code_and_bank_use_separate_regions(self):
        engine = bytes(range(256))
        image = pack(engine, self.bank)
        self.assertEqual(image[:4096], engine.ljust(4096, b"\0"))
        self.assertEqual(image[4096:], self.bank)
        self.assertEqual(len(image), 14144)

    def test_rejects_invalid_sizes(self):
        for code, data in [(b"", self.bank), (bytes(4097), self.bank),
                           (b"x", self.bank[:-1]), (b"x", self.bank + b"x")]:
            with self.assertRaises(ValueError):
                pack(code, data)

    def test_rejects_out_of_range_table_indices_and_lengths(self):
        for offset, fmt, value in [(2, "H", 1153), (4, "H", 0), (6, "H", 4),
                                   (24, "I", 0), (28, "I", 4), (3008, "B", 96),
                                   (3136, "B", 96), (3139, "B", 160)]:
            with self.subTest(offset=offset):
                data = bytearray(self.bank)
                struct.pack_into("<" + fmt, data, offset, value)
                with self.assertRaises(ValueError):
                    pack(b"x", data)
