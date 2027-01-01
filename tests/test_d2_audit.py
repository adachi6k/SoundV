"""Exercise the D2 timing and integrity checks without an RTL toolchain."""
import unittest

from d2_audit import check_samples, parse_trace, performance

TRACE = """WRITE 0 1 01000000
PCM 0 10 8 00000000
PCM 1 572 6 00000001
PCM 2 1135 5 00000000
"""
PCM = bytes(4) + b"\1" + bytes(7)
EVENTS = {0: 0x01000000}


class AuditChecks(unittest.TestCase):
    def test_budget(self):
        _, levels, writes, gaps = parse_trace(TRACE, False, PCM, EVENTS)
        self.assertEqual((min(levels), writes[0], gaps), (5, 1, [562, 563]))
        self.assertEqual(performance([562, 563, 700, 400, 650]),
                         dict(mean_cycles=575, max_cycles=700, longest_over_budget=2))

    def test_trace_errors(self):
        for old, new, reason in (
            ("PCM 1", "PCM 2", "missing or duplicated"),
            ("00000001", "00000002", "PCM mismatch"),
            ("572 6", "572 0", "invalid FIFO"),
            ("572 6", "572 9", "invalid FIFO"),
            ("1135", "1134", "cadence"),
            ("PCM 2 1135 5 00000000", "", "incomplete PCM"),
            ("WRITE 0 1 01000000", "", "missing command"),
            ("01000000", "01000001", "unexpected command"),
        ):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                parse_trace(TRACE.replace(old, new), False, PCM, EVENTS)

    def test_rails_and_length(self):
        check_samples(PCM, 3)
        for sample in (-32768, 32767):
            with self.assertRaisesRegex(ValueError, "rail"):
                check_samples(sample.to_bytes(2, "little", signed=True) + bytes(2), 1)
        with self.assertRaisesRegex(ValueError, "short or long"):
            check_samples(PCM[:-1], 3)


if __name__ == "__main__":
    unittest.main()
