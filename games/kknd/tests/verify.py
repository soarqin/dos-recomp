"""Test the CD requirement, normal game paths and compiled DOS blocks."""

import subprocess

from common import replay
from . import campaign, paths, smoke


def media(exe, work):
    run = replay.directory(work, "media-")
    binary = replay.stage_binary(exe, run)
    (run / "replay.txt").write_text("1 q\n", encoding="ascii")
    (run / "CD").mkdir()
    for missing in (True, False):
        if not missing:
            (run / "CD/kknd.iso").write_bytes(bytes(32768))
        result = subprocess.run([binary, "--replay"], cwd=work, capture_output=True, timeout=10)
        if result.returncode != 1 or b"Cannot mount CD/kknd.iso" not in result.stderr:
            raise AssertionError(result)


def check(exe, game, work):
    media(exe, work)
    smoke.check(exe, game, work)
    campaign.check(exe, game, work)
    if replay.coverage_dir:
        return paths.check(exe, game, replay.coverage_dir)
