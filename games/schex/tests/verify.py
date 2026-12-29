"""Exercise the installed saves through the startup and system menus."""

from common import replay
from common.dos import checked_file
from ..generate import package_assets
from . import campaign, media, smoke
from .controls import SAVES, click, load, system


def check(exe, game, work):
    smoke.check(exe, game, work)
    media.check(exe, game, work)
    run = replay.directory(work, "campaign-")
    package_assets(game, run)
    for name in SAVES:
        (run / name).write_bytes(checked_file(game, name, SAVES))

    save = (load(1) + "32000 f 0 0 10\n" + system(32600)
            + click(35700, 429, 62) + click(37200, 417, 102) + click(38800, 260, 193)
            + "40000 f 0 0 11\n" + click(41500, 258, 197))
    leave = system(43700) + click(46200, 421, 162) + click(48100, 394, 51)
    trace = replay.replay(exe, run, save + leave + "51200 f 0 0 12\n")
    assert "wb+ SCHWA03.SAV" in trace and "exit 4 4c00" in trace, trace[-500:]
    assert (run / "SCHWA03.SAV").read_bytes() == (run / "SCHWA01.SAV").read_bytes()
    smoke.frame(run, 10, "3071194790806b3f10cc6b68b18908300228db854415c73855d3af4487223c8c")
    smoke.frame(run, 11, "0f81691e987e803888a9276d617a82ad7bc66cdb97bff7f4a100372f58862b70")
    trace = replay.replay(exe, run, load(3) + "32000 f 0 0 13\n")
    assert "CD play 6 " in trace and "frame 13 module 8" in trace
    assert (run / "frame13.raw").read_bytes() == (run / "frame10.raw").read_bytes()
    campaign.check(exe, game, work)
