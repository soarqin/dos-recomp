"""Exercise mobile and web staging without a DOS installation."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from common.assets import copy_assets, copy_files, copy_folders, package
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

    def test_dos_path_resolves_parent_and_leaf(self):
        folder = self.game / "Driver"
        folder.mkdir()
        (folder / "Sound.Drv").write_bytes(b"driver")
        self.assertEqual(dos_file(self.game, r"DRIVER\sound.drv").read_bytes(), b"driver")
        with self.assertRaises(FileNotFoundError):
            dos_file(self.game, "missing/file").read_bytes()

    def test_required_folders_keep_spelling_and_filter_recursively(self):
        folder = self.game / "dAtA" / "Maps"
        folder.mkdir(parents=True)
        (folder / "Scenario.Dat").write_bytes(b"map")
        (folder / "setup.exe").touch()
        (folder / ".hidden").touch()
        copy_folders(self.game, self.assets, "DATA", exclude="*.EXE")
        dest = self.assets / "DATA/Maps"
        self.assertEqual([p.name for p in dest.iterdir()], ["Scenario.Dat"])
        self.assertEqual((dest / "Scenario.Dat").read_bytes(), b"map")
        with self.assertRaises(FileNotFoundError):
            copy_folders(self.game, self.assets, "MISSING")
        with self.assertRaisesRegex(ValueError, "source"):
            copy_folders(self.game, folder, "DATA")

    def test_named_disc_tracks_are_required(self):
        disc = self.game / "cd"
        disc.mkdir()
        (disc / "TRACK 02.OGG").write_bytes(b"track")
        copy_files(self.game, self.assets, ["Track 02.ogg"], folder="CD")
        self.assertEqual([p.name for p in (self.assets / "CD").iterdir()], ["Track 02.ogg"])
        with self.assertRaises(FileNotFoundError):
            copy_files(self.game, self.assets, ["Track 03.ogg"], folder="CD")

    def test_directory_links_are_not_traversed(self):
        data = self.game / "DATA"
        linked = data / "linked"
        linked.mkdir(parents=True)
        (linked / "private.bin").touch()
        with patch.object(Path, "is_junction", lambda p: p == linked):
            copy_folders(self.game, self.assets, "DATA")
            self.assertFalse((self.assets / "DATA/linked").exists())
            with self.assertRaisesRegex(ValueError, "Linked resource"):
                copy_folders(data, self.assets, "linked")


if __name__ == "__main__":
    unittest.main()
