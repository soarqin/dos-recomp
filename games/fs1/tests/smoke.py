"""Run the FS.BAT launch with the Sound Blaster preset and a fresh save index."""

import re
from hashlib import sha256
from shutil import copyfile
from struct import pack

from common.replay import directory, replay


def prepare(game, work):
    run = directory(work)
    for src in game.iterdir():
        if src.is_file() and src.suffix.upper() in {
            ".GEM", ".SPZ", ".CHP", ".MCP", ".MPZ", ".OJZ", ".MAP", ".MSG",
            ".PCM", ".MOR", ".MD", ".MF2", ".MFM", ".MGS", ".ML2", ".ML3",
        }:
            copyfile(src, run / src.name.upper())
    (run / "MCONF.DAT").write_bytes(pack("<6H", 2, 1, 0, 0, 1, 1))
    (run / "SAVEFS.IDX").write_bytes(bytes(210))
    return run


def play(exe, run, clicks, frames):
    events = [(t, "f", 0, 0, t) for t in frames]
    for t, x, y, *buttons in clicks:
        events.extend([(t, "m", x, y, 0), (t + 55, "m", x, y, buttons[0] if buttons else 1),
                       (t + 170, "m", x, y, 0)])
    for t in frames:
        (run / f"frame{t}.raw").unlink(missing_ok=True)
    trace = replay(exe, run, "".join("%d %s %d %d %d\n" % event for event in sorted(events)))
    assert re.search(r"OPL [1-9]\d* PCM [1-9]\d* peak [1-9]", trace)
    for t, digest in frames.items():
        pixels = (run / f"frame{t}.raw").read_bytes()
        actual = sha256(pixels).hexdigest()[:16]
        assert len(pixels) == 640 * 400 * 4 and actual == digest, (t, actual, digest)
    return trace


def check(exe, game, work):
    run = prepare(game, work)
    intro = [(4600, 320, 290)] + [(t, 314, 276) for t in range(14800, 40000, 400)]
    trace = play(exe, run, intro, {
        1500: "a07e27d2c63ef79d", 4500: "9d43f818d61528f5",
        30000: "76fdd0e948a18bea", 52000: "16db8303d87fe601",
    })
    assert "0300 save14.dat" in trace
    assert sha256((run / "SAVE14.DAT").read_bytes()).hexdigest() == (
        "5049b0720e4e4c48e1762a041a9cb62f76c0a278e33b17b37c73f9e99482a15b"
    )
    return run
