"""Cold loads and DOS comparisons for the Chinese CD edition."""

import subprocess

from common import replay
from . import scenarios, smoke
from .smoke import CHEST, LOAD, events, frame


def check(exe, game, work):
    bad = replay.directory(work, "no-disc-")
    binary = replay.stage_binary(exe, bad)
    (bad / "replay.txt").write_text("1 q\n", encoding="ascii")
    (bad / "CD").mkdir()
    for invalid in (False, True):
        if invalid:
            (bad / "CD/HEROES.iso").write_bytes(bytes(2048 * 17))
        result = subprocess.run([binary, "--replay"], capture_output=True, timeout=10)
        if result.returncode != 1 or b"Missing or invalid CD/HEROES.iso" not in result.stderr:
            raise AssertionError(result)
    run = smoke.check(exe, game, work)
    # Leave both Smacker movies uninterrupted through the first menu.
    trace = replay.replay(exe, run, "580 f\n1710 f\n2410 f\n2950 f\n3450 f\n3650 q\n")
    if "disc D: opens=4 bytes=4149652" not in trace:
        raise AssertionError(trace)
    frame(run, 1710, "a0169cb7b8f6a41b83221437404f7cf7f28ffa7f38102eaad56b4b6f5487a5b9")
    frame(run, 3450, "6cd750004b46dad69ef9a4b8e08a96ec6d609c2533b068b228f0db9fdd80fe15")
    # Take the gold, end the day and let the AI move.
    replay.replay(exe, run, events(*LOAD, *CHEST, (1380, 176, 295), 1520,
                                   (1570, 503, 387), (1660, 162, 162), 1820, 2200) + "2202 q\n")
    frame(run, 1520, "89f077ec950cea6278d16e411ce3e30e35e970295141a91e31573347a4e4e3fe")
    frame(run, 1820, "546fcaa87f4d442fbc823afd5f6cc959bf238c149f781008a4a36459f9e7fe0a")
    frame(run, 2200, "f44b0af0f70fd1bb81b9352b6e4433856a4cb25728264345217c59d58228880f")
    if (run / "GAMES/AUTOSAVE.GM1").stat().st_size != 77663:
        raise AssertionError("Missing end-of-day save")
    scenarios.check(exe, run)
    if replay.coverage_dir:
        from . import paths
        for pc in (0x45D7E0, 0x45D800):
            replay.check_no_disc_prompt("hommcn", pc)
        return paths.check(exe, game, replay.coverage_dir)
