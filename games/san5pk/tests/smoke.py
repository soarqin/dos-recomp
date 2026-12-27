"""Launch the original shell in an isolated game directory."""

import hashlib
import re
import shutil

from common.dos import dos_file
from common.replay import directory, replay

from ..generate import package_assets


def stage(game, run):
    package_assets(game, run)
    for name in ("NBDATA.S5", "NIDATA.S5", "SAVEDATA.S5", "SAVEDATA.S5P", "SWAPFILE.S5",
                 "ENDDATA.S5"):
        shutil.copyfile(dos_file(game, name), run / name)


def play(exe, run, clicks, frames, keys=(500,)):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t in keys:
        events += [(t, "k", 0, 0, 28), (t + 50, "k", 0, 0, 156)]
    for t, x, y, *button in clicks:
        mask = button[0] if button else 1
        events += [(t - 50, "m", x, y, 0), (t, "m", x, y, mask), (t + 75, "m", x, y, 0)]
    script = "".join(f"{t} {op} {x} {y} {v}\n" for t, op, x, y, v in sorted(events))
    return replay(exe, run, script, timeout=180)


def check(exe, game, work):
    run = directory(work)
    stage(game, run)
    trace = play(exe, run, [], [450, 6000])
    for t, digest in (
        (450, "f37fc1a6b9de8b5663face49742aa74eea1382ca23ca0afb4a043f68e4d5404c"),
        (6000, "0d188022ba53936be0f1e093d6da116fc66a8f252c4d9a1306ccd78d6da93816"),
    ):
        actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
        assert actual == digest, (t, actual)
    assert "mouse 1 06c0:583b" in trace and "failed" not in trace, trace
    assert re.findall(r"^\d+ load (\d+)", trace, re.MULTILINE) == list("02134567"), trace
    assert re.search(r"OPL [1-9]\d* PCM \d+ peak [1-9]", trace), trace
