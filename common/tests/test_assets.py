"""Exercise mobile and web staging without a DOS installation."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from common.assets import copy_assets, package
from common.dos import dos_file


class AssetsTest(unittest.TestCase):
    def setUp(self):
        work = Path(".work")
        work.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=work)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = self.root / "dos"
        self.game.mkdir()
        self.assets = self.root / "assets"

    def test_stage_and_replace(self):
        (self.game / "Track01.Iso").write_bytes(b"disc")
        (self.game / "slot.sav").write_bytes(b"private")
        (self.game / "unused.txt").write_text("not a resource")
        (self.game / "dRv").mkdir()
        (self.game / "dRv/Sound.com").write_bytes(b"driver")

        def stage(game, out):
            copy_assets(game, out, "*.ISO *.SAV", folders="DRV", exclude="*.SAV")
            (out / "SAVE").mkdir()

        port = SimpleNamespace(TARGET="Game", package_assets=stage)
        package(port, self.game, self.root)
        self.assertEqual((self.assets / "dosports.lst").read_bytes(),
                         b"DRV/\nDRV/SOUND.COM\nSAVE/\nTRACK01.ISO\n")
        self.assertEqual((self.root / "target.txt").read_text().strip(), "Game")
        self.assertEqual((self.root / "title.txt").read_text(encoding="utf-8").strip(), "Game")
        (self.game / "Track01.Iso").unlink()
        package(port, self.game, self.root)
        self.assertFalse((self.assets / "TRACK01.ISO").exists())
        self.assertEqual((self.game / "slot.sav").read_bytes(), b"private")

    def test_invalid_package_preserves_previous_assets(self):
        self.assets.mkdir()
        previous = self.assets / "old"
        previous.write_bytes(b"valid")

        def invalid(game, out):
            (out / "DOSPORTS.LST").write_bytes(b"not an index")

        with self.assertRaises(ValueError):
            package(SimpleNamespace(TARGET="Game", package_assets=invalid), self.game, self.root)
        with self.assertRaisesRegex(ValueError, "original installation"):
            package(SimpleNamespace(TARGET="Game", package_assets=invalid), self.assets, self.root)
        self.assertEqual(previous.read_bytes(), b"valid")

    def test_ambiguous_names(self):
        (self.game / "Track01.iso").touch()
        self.assertTrue(dos_file(self.game, "track01.ISO").is_file())
        if (self.game / "TRACK01.ISO").exists():
            self.skipTest("Requires a case-sensitive filesystem")
        (self.game / "TRACK01.ISO").touch()
        with self.assertRaises(ValueError):
            copy_assets(self.game, self.assets, "*.ISO")


if __name__ == "__main__":
    unittest.main()
