"""Test cold restarts without running a game."""

import tempfile
import unittest
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

from common import replay
from common.replay import stage_binary


class ReplayTests(unittest.TestCase):
    def test_cold_restart_requires_fresh_trace_and_coverage(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=".work")))
        run = root / "run"
        run.mkdir()
        (run / "trace.txt").write_text("old trace")
        (run / "blocks.bin").write_bytes(b"\1")
        self.enterContext(patch.object(replay, "coverage_dir", root))
        self.enterContext(patch.object(replay, "stage_binary", return_value=run / "game"))
        child = self.enterContext(patch.object(replay.subprocess, "run"))
        child.return_value = CompletedProcess([], 0)
        with self.assertRaises(FileNotFoundError):
            replay.replay(root / "game", run, "")

        def write_trace(*args, **kwargs):
            (run / "trace.txt").write_text("new trace")
            return CompletedProcess([], 0)

        child.side_effect = write_trace
        with self.assertRaises(FileNotFoundError):
            replay.replay(root / "game", run, "")
        self.assertEqual(list(root.glob("*.bin")), [])

        def write_both(*args, **kwargs):
            (run / "blocks.bin").write_bytes(b"\0")
            return write_trace()

        child.side_effect = write_both
        self.assertEqual(replay.replay(root / "game", run, "0 e 0 0 1"), "new trace")
        self.assertEqual([p.read_bytes() for p in root.glob("special-*.bin")], [b"\0"])

    def test_reuse_only_unchanged_files(self):
        with tempfile.TemporaryDirectory(dir=".work") as temp:
            root = Path(temp)
            run = root / "run"
            run.mkdir()
            exe = root / "port.exe"
            exe.write_bytes(b"build")
            (root / "audio-libraries.txt").write_text("audio.dll\n")
            (root / "audio.dll").write_bytes(b"audio")
            target = stage_binary(exe, run)
            with patch("common.replay.shutil.copy", side_effect=PermissionError):
                self.assertEqual(stage_binary(exe, run), target)
                with self.assertRaises(PermissionError):
                    stage_binary(exe, run, verify=True)
            exe.write_bytes(b"new build")
            (run / "audio.dll").write_bytes(b"stale")
            stage_binary(exe, run)
            self.assertEqual(target.read_bytes(), b"new build")
            self.assertEqual((run / "audio.dll").read_bytes(), b"audio")
