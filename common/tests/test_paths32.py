"""Exercise the DOS/4GW comparison loop without a game or a native library."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from common.tests import paths32


class ExampleProbe(paths32.Probe):
    module = "test"
    base = 0x400000
    fpu_control = 0x127F
    rotate_counts = (", 0x10",)
    masked_ops = ("mul", "bt")

    def fixture(self, block, variant, s):
        if not variant:
            self.words(0x10000, 99)
            raise ValueError("missing reference state")
        if self.ram[0x10000:0x10004] != bytes(4):
            raise AssertionError("stale fixture")
        self.words(0x10000, variant)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=".work")))
        (self.root / "blocks.txt").write_text("test 00400000\n")
        self.blocks = {ExampleProbe.base: [SimpleNamespace(
            address=ExampleProbe.base, end_address=ExampleProbe.base + 1,
            mnemonic="nop", bytes=b"\x90",
        )]}
        with patch.object(paths32.ct, "CDLL"), patch.object(paths32, "SIZE", 0x500000):
            self.runner = ExampleProbe("test", b"\x90")

    def test_retry_and_rollback(self):
        def step(memory, state, control, comparison):
            self.assertEqual(memory[0x10000:0x10004], b"\1\0\0\0")
            self.assertEqual((control, comparison), (0x127F, 1))
            state[8] += 1
            return 0

        self.runner.probe.side_effect = step
        reached = self.runner.check(self.root, self.blocks, "test", 2)
        self.assertEqual(reached, {"test 00400000"})
        self.assertEqual(self.runner.ram[0x10000:0x10004], bytes(4))
        self.assertIn("00400000\t1\t1\t00400001", (self.root / "probes.tsv").read_text())

    def test_disagreement_is_never_retried(self):
        self.runner.probe.return_value = 1
        with self.assertRaisesRegex(AssertionError, "fixture 1: hit 1 != 0"):
            self.runner.check(self.root, self.blocks, "test", 3)
        self.runner.probe.assert_called_once()
        self.assertEqual(self.runner.native[0x10000:0x10004], bytes(4))

    def test_reject_changed_inventory_before_comparison(self):
        (self.root / "blocks.txt").write_text("test 00400001\n")
        with self.assertRaisesRegex(AssertionError, "block map"):
            self.runner.check(self.root, self.blocks, "test", 2)
        self.runner.probe.assert_not_called()

    def test_defined_flags(self):
        def mask(*ops):
            return self.runner.flag_mask(
                SimpleNamespace(mnemonic=m, op_str="eax, 0x10") for m in ops
            )

        self.assertEqual(mask("mul"), 0xE01)
        self.assertEqual(mask("bt", "inc"), 0xED5)
        self.assertEqual(mask("rol"), 0x6D5)
        self.assertEqual(mask("div", "add"), 0xED5)
