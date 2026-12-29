"""Save, quit through the game's menu, then reload in a separate process."""

from common.dos import checked_file
from common.replay import directory
from ..generate import package_assets
from . import campaign, smoke
from .smoke import click, load_slot, play

SAVES = {
    "GAME00.DAT": "8ff9cb64ffb0dea0f14d9cb18ccd36fce5ac260df8b932d160a093c9dfdb5bd2",
    "GAME01.DAT": "b0c208bce226792c465f5473ce87c5ce8ed8b02015d85135c7e15827a8ee9cfe",
}


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "save-")
    package_assets(game, run)
    original = checked_file(game, "GAME01.DAT", SAVES)
    (run / "GAME01.DAT").write_bytes(original)
    save = click(24400, 300, 200, 2) + click(25400, 370, 280) + click(27000, 450, 120)
    leave = click(30400, 300, 200, 2) + click(31500, 350, 344) + click(32600, 365, 313)
    trace = play(exe, run, load_slot() + save + leave, {
        23500: "3c80cd0912c4e3d181411a1bf144c94233c7a4dcd5f0667091eb847547285468",
        24900: "b330a0e7d1f95fd31c3ecb96d79b0d79d6ed06d84b23791dfdd4ca9b1cb22114",
        34000: "046201be09c963e4fb3d29f89cfec37dc6a206a80c515e780d6e30c82374c2d8",
    })
    assert "exit 1 status 00" in trace and "exit 0 status 00" in trace
    assert "vector 08=f000:0008" in trace
    assert (run / "GAME02.DAT").read_bytes() == original
    trace = play(exe, run, load_slot(2) + click(24500, 255, 335), {
        25300: "5040b36c76993f6f58a7aab0581c02731f8ffe3c8afdac8f2fcb5263047daa29",
    })
    assert trace.count("rb GAME02.DAT ") == 2 and "rb dfpcg.bnd " in trace
    campaign.survey(exe, game, work, checked_file(game, "GAME00.DAT", SAVES), original)
