"""Exercise a new campaign, a save, and a normal load in another process."""

import hashlib

from common import replay

from . import overlays, routes, smoke

# 196, Liu Bei, default rules, unification.
NEW = [
    (6000, 400, 250), (6900, 400, 240), (8600, 593, 146), (9400, 643, 110),
    (10800, 476, 206), (12000, 507, 202),
]
SAVE = [(32000, 700, 165), (33000, 381, 125), (34000, 400, 232), (35000, 400, 232)]
LOAD = [(6600, 400, 273), (8000, 400, 232), (9600, 400, 232)]


def check_frame(run, t, digest):
    actual = hashlib.sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
    assert actual == digest, (t, actual)


def check(exe, game, work):
    overlays.check(game)
    smoke.check(exe, game, work)
    run = replay.directory(work)
    smoke.stage(game, run)
    # Twelve-byte header and ten fixed-length records including autosave.
    save = run / "SAVEDATA.S5P"
    data = bytearray(save.read_bytes())
    assert len(data) == 443352
    slot = slice(44346, 88680)
    data[slot] = bytes(44334)
    save.write_bytes(data)
    trace = smoke.play(exe, run, NEW + SAVE, [30500, 36500])
    assert "rb+ SAVEDATA.S5P" in trace and "failed" not in trace, trace
    record = save.read_bytes()[slot]
    assert record[:5] == bytes((196, 0, 9, 1, 3))
    check_frame(run, 30500, "ae6045099f438e34764ee984aa8d744b82ec3ed44eab03d5c6b7951618d9f759")
    check_frame(run, 36500, "c4cdaa0ab8086cb2643f8cab15fd257fae8cb5a222641cc3bf4a9b7bf25de6eb")
    trace = smoke.play(exe, run, LOAD, [15700])
    assert "rb SAVEDATA.S5P" in trace and "failed" not in trace, trace
    check_frame(run, 15700, "477fae3a5a183abfa011ef603aae8338c04463a1ff82020679304e89af3f1dbf")
    assert save.read_bytes()[slot] == record
    routes.check(exe, game, work, LOAD, save.read_bytes())
    if replay.coverage_dir:
        rows = (replay.coverage_dir / "blocks.txt").read_text().splitlines()
        dialog = rows.index("7 8DFC:0255")
        for bitmap in replay.coverage_dir.glob("play-*.bin"):
            assert not bitmap.read_bytes()[dialog], bitmap
    print("Verified Liu Bei in September 196, slot 2 save and cold reload")
