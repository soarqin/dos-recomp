"""PLAY.BAT, the FLI logo, CD-backed opening and first campaign dialogue."""

import hashlib
import re

from common import replay
from ..generate import package_assets


def frame(run, number, digest):
    data = (run / f"frame{number}.raw").read_bytes()
    assert len(data) == 640 * 400 * 4
    actual = hashlib.sha256(data).hexdigest()
    assert actual == digest, (number, actual)


def check(exe, game, work):
    run = replay.directory(work)
    package_assets(game, run)
    trace = replay.replay(exe, run, (
        "1000 f 0 0 1\n8000 f 0 0 2\n8100 m 320 200 2\n8200 m 320 200 0\n"
        "12000 m 320 200 2\n12100 m 320 200 0\n30000 f 0 0 3\n"
    ))
    assert "CD 18 tracks, 200819 sectors" in trace and "CD play 2 at 12949 length 455" in trace
    assert "CD play 4 " in trace and re.search(r"peak [1-9]\d*", trace)
    assert "frame 3 module 8" in trace, trace[-600:]
    frame(run, 1, "b2dadc725f5c9d18e8ebbf1fffca0d16c61131269a6d6f89047668e299a5fe21")
    frame(run, 2, "4418b1198a7e5f9275ccf8c42fdf737022a9c9c7290c6d96171ef81272f53019")
    frame(run, 3, "528968f2e61995034e1bce87e149e8371cf17fcb827c7712c93f92d02f34ab9e")
