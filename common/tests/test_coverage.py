"""Test merging without game assets or a generated binary."""

from contextlib import redirect_stdout
from io import StringIO
import tempfile
import unittest
from pathlib import Path

from common.coverage import report


class CoverageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(".work"))
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        (self.path / "blocks.txt").write_text(
            "0 1000:0000\n1 1000:0000\n1 1000:0002\n1 1000:0004\n"
        )
        (self.path / "a.bin").write_bytes(bytes([1, 0, 0, 0]))
        (self.path / "b.bin").write_bytes(bytes([1, 1, 0, 0]))

    def test_union(self):
        report(self.path, {"1 1000:0002"})
        text = (self.path / "uncovered.md").read_text()
        self.assertIn("| Total | 2 | 3 | 1 | 66.67% |", text)
        self.assertIn("## Module 1 uncovered\n\n`1000:0004`", text)

    def test_bad_exclusion(self):
        for key in ("1 1000:0000", "2 1000:0000"):
            with self.assertRaises(ValueError):
                report(self.path, {key})

    def test_special_and_compared_only_extend_the_union(self):
        (self.path / "special-c.bin").write_bytes(bytes([0, 1, 1, 0]))
        report(self.path, compared={"1 1000:0002", "1 1000:0004"})
        text = (self.path / "uncovered.md").read_text()
        self.assertIn("| Total | 2 | 4 | 2 | 50.00% |", text)
        self.assertIn("| Total | 2 | 2 | 2 | 4 | 4 | 100.00% |", text)
        self.assertIn("Total,2,2,2,4,4", (self.path / "summary.csv").read_text())
        with self.assertRaises(ValueError):
            report(self.path, {"1 1000:0002"})
        with self.assertRaises(ValueError):
            report(self.path, {"1 1000:0004"}, {"1 1000:0004"})
        with self.assertRaises(ValueError):
            report(self.path, compared={"2 1000:0000"})

    def test_full_comparison_does_not_certify_save_coverage(self):
        output = StringIO()
        with redirect_stdout(output):
            report(self.path, compared=(self.path / "blocks.txt").read_text().splitlines())
        text = output.getvalue()
        self.assertIn("Gameplay 2/4 (50.00%) | All tests 100.00%", text)
        self.assertIn("uncovered.md", text)
        self.assertIn("pcrecomp review", text)
        self.assertNotIn("Complete", text)

    def test_bad_bitmap(self):
        for data in (bytes(3), bytes([0, 1, 2, 0])):
            (self.path / "a.bin").write_bytes(data)
            with self.assertRaises(ValueError):
                report(self.path)

    def test_no_eligible_blocks(self):
        for bitmap in self.path.glob("*.bin"):
            bitmap.write_bytes(bytes(4))
        with self.assertRaisesRegex(ValueError, "No eligible blocks"):
            report(self.path, (self.path / "blocks.txt").read_text().splitlines())
        self.assertFalse((self.path / "summary.csv").exists())
