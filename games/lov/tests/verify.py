"""Load a DOS save through the switches, turn, save, exit and reload."""

import hashlib

from common.dos import word
from common.replay import replay
from . import scenes, smoke, survey
from .smoke import START, click, frame, fresh, key, pixels

SAVE = "d8b68afac32a0b636ce50a0b5180114931b3a72bb65bc04f0efe2212fb7beb0f"
LOAD = START + click(6600, 14, 191) + click(8100, 120, 138) + click(9300, 100, 49)
ROOM = LOAD + click(12200, 160, 120, 2)


def view(run, ms):
    data = pixels(run, ms)
    return b"".join(data[(y * 320 + 48) * 4:(y * 320 + 264) * 4] for y in range(16, 116))


def round_trip(exe, run):
    old = (run / "LOV1_1.SAV").read_bytes()
    (run / "LOV1_2.SAV").unlink(missing_ok=True)
    trace = replay(exe, run, ROOM + frame(13600) + key(14000, 77, 360) + frame(15100)
                   + click(15200, 14, 191) + click(16600, 160, 140) + frame(17900)
                   + click(18000, 130, 64) + click(20200, 200, 140) + frame(20700)
                   + click(20900, 150, 147) + frame(21900) + click(22200, 280, 181)
                   + frame(25000) + frame(25001))
    assert "frame 25000 module 1 0200:02fe" in trace and "frame 25001" not in trace
    assert "wb+ lov1_2.sav" in trace
    assert (run / "LOV1_1.SAV").read_bytes() == old
    saved = (run / "LOV1_2.SAV").read_bytes()
    assert len(saved) == 0xD682 and saved[0x3D:0x55] == old[0x3D:0x55]
    assert saved[0xACD:0xAD1] == old[0xACD:0xAD1]
    assert word(saved, 0xAD1) != word(old, 0xAD1) and word(saved, 0x9E0) == 9
    assert (run / "CHAR10.DAT").read_bytes() == (run / "CHAR09.DAT").read_bytes()
    assert (run / "AUTOLOAD").read_bytes() == b"\x02\0"
    assert view(run, 13600) != view(run, 15100)
    pixels(run, 15100, "25c05faf7168")
    pixels(run, 21900, "99a020d9f299")
    trace = replay(exe, run, START + frame(9400) + click(9650, 14, 191)
                   + click(11000, 120, 140) + frame(11900) + click(12200, 100, 64)
                   + click(15000, 160, 95, 2) + frame(16800))
    assert trace.count("rb+ lov1_2.sav ") == 3
    assert view(run, 15100) == view(run, 9400) == view(run, 16800)


def overwrite(exe, game, work):
    run = fresh(game, work, "overwrite")
    slot = run / "LOV1_1.SAV"
    old = slot.read_bytes()
    select = START + click(6600, 14, 191) + click(8100, 160, 138) + click(9300, 100, 49)
    cancel = select + frame(10100) + click(10600, 165, 98) + frame(11300)
    trace = replay(exe, run, cancel)
    assert "wb+ lov1_1.sav" not in trace and slot.read_bytes() == old
    pixels(run, 10100, "bd35fd8e93bd")
    pixels(run, 11300, "4763ac315bfb")

    trace = replay(exe, run, cancel + click(11900, 100, 49) + click(13100, 150, 98)
                   + frame(15000))
    assert "wb+ lov1_1.sav" in trace and slot.read_bytes() != old
    assert (run / "AUTOLOAD").read_bytes() == b"\x01\0"
    assert (run / "CHAR09.DAT").read_bytes() == (run / "CHAR00.DAT").read_bytes()
    trace = replay(exe, run, START + frame(9500))
    assert "rb+ lov1_1.sav " in trace
    pixels(run, 9500, "a7346ba94d67")


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = fresh(game, work, "roundtrip")
    slot = run / "LOV1_1.SAV"
    if not slot.exists() or hashlib.sha256(slot.read_bytes()).hexdigest() != SAVE:
        raise ValueError("The extended LOV suite requires the original Tony save in LOV1_1.SAV")
    round_trip(exe, run)
    overwrite(exe, game, work)
    scenes.intro(exe, game, work)
    scenes.designer(exe, game, work)
    scenes.discard_character(exe, game, work)
    scenes.inn(exe, game, work)
    scenes.sentences(exe, game, work)
    survey.business(exe, game, work)
    survey.travel(exe, game, work)
    survey.controls(exe, game, work)
    survey.conversation(exe, game, work)
    survey.promotion(exe, game, work)
