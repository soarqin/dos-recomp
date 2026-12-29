"""ED2 full opening and DOS save replays."""

import hashlib

from common.dos import checked_file
from common.replay import replay

from ..generate import HASHES, members
from .smoke import BOOT, check_frames, frame, key, opening, prepare
from .survey import battles, ending, record, survey, travel


ENTER, ESC, UP, DOWN = 0x1C, 1, 0x48, 0x50


def keys(t, *scans):
    return "".join(key(t + i * 300, scan) for i, scan in enumerate(scans))


def initial(game):
    return record(checked_file(game, "PROG.JUN", HASHES)[0x8300:0x8700])


def check(exe, game, work):
    run = prepare(game, work)
    trace = replay(exe, run, BOOT + frame(300000) + frame(475000), timeout=180)
    assert "overlay 5" in trace and "rb SCENA/T_000.JUN" in trace
    opening(run, trace)
    check_frames(run, trace, {
        300000: "60f1ffec10108e3df9a409647f11617bba1087705965f32c47fd3f49d9da639f",
        475000: "2204b8379d5ab6c01b28fe9a1ebb2fb45331b27da931e1abc09ccefe2417e720",
    })
    data = save_and_reload(exe, game, run)
    scenes = {name: blob for name, _, blob in members(game)}
    locations(exe, run, data, scenes)
    battles(exe, run, data, scenes)
    ending(exe, run, data, scenes)
    survey(exe, game, work, data, scenes)


def save_and_reload(exe, game, run):
    resume = run / "SAVE/S_00@.DAT"
    slot = run / "SAVE/S_000.DAT"
    resume.write_bytes(initial(game))
    # Advance the tutor's dialogue, open Other, choose Save and confirm slot one.
    events = (key(16500, ENTER) + keys(23000, *([ENTER] * 118)) + frame(59000)
              + key(61000, ESC) + frame(62000) + keys(63000, *([DOWN] * 5), ENTER)
              + frame(65000) + key(65000, ENTER) + frame(65700)
              + key(65700, ENTER) + frame(66500) + key(66500, ENTER) + frame(67300))
    trace = replay(exe, run, events)
    assert "rb SCENA/T_000.JUN" in trace and "CD play 5 at 28859" in trace
    assert "wb+ SAVE/S_000.DAT" in trace and "wb+ SAVE/S_00@.DAT" in trace
    check_frames(run, trace, {
        59000: "e0f9c5d77fe2c58c01f9b1443049d0b4b78de27073fbed55df7a04573ce069c8",
        62000: "33fae72f21229421e5aa05c1d67e8b2ff52fb29753fa218bb58a27854a5d3eea",
        66500: "7e2ca76a6643efc092c73a4d9ac86ed5ab1ef77ba253e989b63e3ac0baa046a5",
    })
    data = slot.read_bytes()
    assert data == resume.read_bytes() == record(data)
    assert hashlib.sha256(data).hexdigest() == "39db1e0e123a434bdd6ff7d4962d52ddfe1c1e442bc75138a31abc926c20e996"

    # Continue in a new process, move away, reload slot one and exit to DOS.
    other = [ESC, *([DOWN] * 5), ENTER]
    events = (key(16500, ENTER) + frame(22500) + key(24000, DOWN, 700) + frame(25500)
              + keys(26000, *other, DOWN, ENTER) + frame(29200) + key(29200, ENTER)
              + frame(30000) + key(30000, ENTER) + frame(34500)
              + keys(35000, *other, *([DOWN] * 5), ENTER) + frame(39300)
              + keys(39300, UP, ENTER) + frame(43000))
    trace = replay(exe, run, events)
    assert trace.count("rb SAVE/S_000.DAT ") >= 2 and "exit 5 4c00" in trace
    check_frames(run, trace, {
        22500: "8bb1f84b6a072fb1be371941f5a37281fd545daa61ffc020756a71c789624cff",
        25500: "4a9289eb1b5459e15ac3dee9779cbcf5130a5553e754587196c1693997993262",
        34500: "07bcb0dbf944f82f0aa9f8f0594b73ab21bb8e0785048455da8b1e6403b163a0",
    })
    return data


def locations(exe, run, data, scenes):
    resume = run / "SAVE/S_00@.DAT"
    resume.write_bytes(travel(data, scenes["C_000.JUN"], 0x12E))
    trace = replay(exe, run, key(16500, ENTER) + frame(24000) + key(25000, DOWN, 2800)
                   + frame(29000) + key(30000, 0x4D, 2300) + frame(33000))
    assert "rb SCENA/F_000.JUN" in trace
    check_frames(run, trace, {
        24000: "9924edb207ec59e9066864a1fdf1a93b1325fe3e68234ad4a7888eac6c57c0cc",
        33000: "21be07180540e8f17456f1f79e50bdcacc85ce8ea4feef300e0195af014968a2",
    })
    resume.write_bytes(travel(data, scenes["C_624.JUN"], 0x3FD))
    trace = replay(exe, run, key(16500, ENTER) + frame(22500) + key(23500, 0x4B, 3200)
                   + frame(27500) + key(28000, DOWN, 2300) + frame(31000)
                   + keys(31500, ENTER, ENTER, ENTER) + frame(34000))
    assert trace.index("rb SCENA/C_625.JUN") < trace.index("rb SCENA/C_624.JUN")
    check_frames(run, trace, {
        22500: "b89f071084799f6733864f80b0656d4b80e9ac62c1d68067f89553478f7d86e1",
        34000: "cbb1a018193c652969a2d5cafd3200c0f51e94f8f5eceabc893c2a985fa55f88",
    })
