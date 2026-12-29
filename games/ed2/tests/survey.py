"""Load game transitions and combat records through the Continue menu."""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from functools import reduce
from operator import xor
from pathlib import Path

from common.replay import replay

from .smoke import check_frames, frame, key, prepare


def record(data, mode=1):
    """PROG:329F marks the record and stores its sum and XOR at 84FE."""
    result = bytearray(data)
    assert len(result) == 1024 and result[0x1FA:0x1FE] == b"ED-2"
    result[0x1F] = mode
    result[0x1FE:0x200] = bytes(2)
    result[0x1FE:0x200] = bytes((sum(result) & 255, reduce(xor, result)))
    return result


def travel(data, source, at):
    """Apply a 34-byte scene transition just as PROG:2A2D does."""
    dest = bytearray(data)
    dest[0x201:0x204] = source[at:at + 3]
    dest[:31] = source[at + 3:at + 34]
    return record(dest)


def cases(name):
    for line in Path(__file__).with_name(name).read_text(encoding="ascii").splitlines():
        if line and not line.startswith("#"):
            yield line.split()


def encounter(data, number, strong=True):
    # C_625's moving guard stands one step left of the entrance. The
    # chapter and the guard's encounter index select MON/M_xxx.JUN.
    party = bytearray(data)
    party[0x11] = 2
    party[0x41] = number // 100
    party[0xDB] |= 1
    party[0x7C] = 0
    party[0x208:0x210] = bytes((0, 62, 61, 31, 6, 1, 0, 0))
    party[0x274] = number % 100
    if strong:
        party[0x303] = 50
        party[0x304:0x308] = (999).to_bytes(2, "little") * 2
        party[0x310:0x314] = (999).to_bytes(2, "little") * 2
        party[0x315:0x318] = bytes([204] * 3)
    return party


def battles(exe, run, data, scenes):
    # The short cases deliberately exercise TITLE's missing-movie fallback.
    # Leave the original movie in the full opening and save checks.
    (run / "TANDON.TTN").unlink()
    resume = run / "SAVE/S_00@.DAT"
    entrance = travel(data, scenes["C_624.JUN"], 0x3FD)
    start = key(2500, 0x1C)
    approach = start + key(9400, 0x4B, 600)
    resume.write_bytes(record(encounter(entrance, 511, strong=False)))
    trace = replay(exe, run, approach + key(12000, 0x1C) + frame(14000) + frame(18000))
    assert "rb MON/M_511.JUN" in trace and "CD play 4 at 18568" in trace
    check_frames(run, trace, {
        18000: "5873c260941dcb62f26c131096d1dfbdce219dc7425606230a599a68882bab99",
    })
    # PROG:A11E has four different rescue destinations after defeat.
    for number, field, town in (
        (111, "F_002", "T_000"), (211, "F_202", "T_003"),
        (411, "F_402", "T_004"), (511, "F_502", "T_006"),
    ):
        save = encounter(entrance, number, strong=False)
        save[0x304:0x306] = (1).to_bytes(2, "little")
        resume.write_bytes(record(save))
        events = approach + "".join(key(12000 + i * 300, 0x1C) for i in range(60))
        trace = replay(exe, run, events + frame(34500), special=True)
        assert "CD play 4 at 18568" in trace
        assert trace.index(f"rb SCENA/{field}.JUN") < trace.index(f"rb SCENA/{town}.JUN")

    resume.write_bytes(record(encounter(entrance, 511)))
    events = (approach + frame(14500) + key(15000, 0x1C) + frame(15700)
              + "".join(key(16000 + 420 * i, 0x1C) for i in range(32))
              + frame(30000) + frame(34500)
              + "".join(key(35000 + 500 * i, 0x1C) for i in range(6)) + frame(39500))
    trace = replay(exe, run, events)
    assert "CD play 3 at 10094" in trace and trace.count("CD play 15 at 103416") >= 2
    check_frames(run, trace, {
        14500: "2e4bc3c2fae15b1876fead66ebea0635ae2c1cf3ab07e260f53865a4497fd641",
        30000: "86fcecfcc9e46114e38fde7be56cb662dd2fd066e4fe7498ca046814dc19a15a",
        39500: "80aa4eefbf5a06cc973cfc6cbcd9c2558055285b2b4bfdb11edce9e3db7176cd",
    })


def survey(exe, game, work, data, scenes):
    from .events import checks

    # Every batch owns a complete private installation and a single
    # save slot. Limit concurrency on small machines.
    workers = min(10, os.cpu_count() or 1)
    visits = list(cases("scenes.txt"))
    fights = list(cases("battles.txt"))
    variants = list(cases("variants.txt"))
    sources = {name: (source, int(offset, 16)) for name, source, offset, _ in visits}
    entrance = travel(data, scenes["C_624.JUN"], 0x3FD)
    start = key(2500, 0x1C)
    field = start + frame(9200) + key(9500, 0x1C) + key(10100, 0x48, 750) + frame(12500)
    fight = (start + key(9400, 0x4B, 600) + frame(14500)
             + "".join(key(15000 + i * 300, 0x1C) for i in range(14)) + frame(20500))

    def batch(index):
        run = prepare(game, work)
        (run / "TANDON.TTN").unlink()

        def check(save, asset, inputs, last, digest, special=False):
            (run / "SAVE/S_00@.DAT").write_bytes(record(save))
            trace = replay(exe, run, inputs, special=special)
            assert f"rb {asset}.JUN \n" in trace and f"frame {last} module 5" in trace, asset
            actual = hashlib.sha256((run / f"frame{last}.raw").read_bytes()).hexdigest()
            assert actual.startswith(digest), (asset, actual)

        for name, source, offset, digest in visits[index::workers]:
            save = travel(data, scenes[source + ".JUN"], int(offset, 16))
            # These loops subtract the number of fixed actors before
            # updating enemies. Leave the extra fixed slots inactive.
            if name in ("C_616", "C_632", "D_200"):
                save[0x11] = 3 if name == "D_200" else 2
            if name == "D_500":
                # This room restores the pointer and count together. Its
                # update loop at DE9Ah walks the saved actor source table.
                save[0x11] = 13
                save[0x74:0x78] = bytes((0x0F, 0xE0, 13, 0))
                save[0x208:0x268] = scenes["D_500.JUN"][0x36B:0x3CB]
            check(save, "SCENA/" + name, field, 12500, digest)

        # No standalone travel record for these alternate scripts was
        # found. Preserve a nearby room's geometry and change the scene ID.
        for name, template, digest in variants[index::workers]:
            source, offset = sources[template]
            save = travel(data, scenes[source + ".JUN"], offset)
            scene = int(name[2:], 16) + (0x7000 if name[0] == "T" else 0)
            save[9:11] = scene.to_bytes(2, "little")
            check(save, "SCENA/" + name, field, 12500, digest, special=True)

        for name, digest in fights[index::workers]:
            # Other chapters' encounters in this room are artificial.
            save = encounter(entrance, int(name[2:]))
            check(save, "MON/" + name, fight, 20500, digest, special=True)

        # Restore the matching story flag just before each chapter break.
        # The last transition resumes a won encounter (record type 2).
        chapters = (
            ("T_212", 0x120, 0x11, 22), ("D_410", 0x210, 0x80, 24),
            ("C_504", 0x120, 0x80, 30), ("F_200", 0xBF, 0x68, 26),
            ("T_555", 0x1F, 2, 28),
        )
        for number in range(index, len(chapters), workers):
            name, flag, value, track = chapters[number]
            source, offset = sources[name]
            save = travel(data, scenes[source + ".JUN"], offset)
            save[flag] = value
            (run / "SAVE/S_00@.DAT").write_bytes(record(save, save[0x1F]))
            events = start + frame(9200) + "".join(key(9500 + i * 300, 0x1C) for i in range(75))
            trace = replay(exe, run, events + frame(33500))
            assert f"rb SCENA/V_{number}00.JUN " in trace and f"CD play {track} " in trace
            assert "frame 33500 module 5 " in trace

        return checks(exe, run, data, scenes, sources, index, workers)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        count = sum(pool.map(batch, range(workers)))
    print(f"Verified {count} additional room, exit and NPC events")
    print(f"Verified {len(visits)} locations, {len(variants)} alternate scripts, "
          f"{len(fights)} encounter fixtures and five chapter breaks")


def ending(exe, run, data, scenes):
    # Enter the last room with the confrontation flag set. The first battle
    # hands off to M_501, which calls back into this specific room's table.
    save = travel(data, scenes["F_502.JUN"], 0x70C)
    save[0x11] = 17
    save[0x41] = 5
    save[0xE1] = 1
    save[0x7C] = 0
    # Four strengthened actors allow the replay to use only normal attacks.
    save[0x303] = 50
    save[0x304:0x308] = (30000).to_bytes(2, "little") * 2
    save[0x310:0x314] = (12000).to_bytes(2, "little") * 2
    save[0x315:0x318] = bytes([238] * 3)
    save[0x319] = 16
    for actor in (1, 2, 3):
        at = 0x300 + actor * 64
        save[at:at + 64] = save[0x300:0x340]
        save[at] = actor
    (run / "SAVE/S_00@.DAT").write_bytes(record(save))

    events = key(2500, 0x1C)
    for start, count, stop in (
        (9000, 170, 60500), (61000, 100, 92000), (92500, 200, 153000),
        (154000, 300, 245000), (246000, 500, 397000),
    ):
        events += "".join(key(start + 300 * i, 0x1C) for i in range(count)) + frame(stop)
    events += frame(549000) + frame(701000) + frame(805000) + frame(900000)
    events += key(910000, 0x1C) + frame(920000)
    trace = replay(exe, run, events, timeout=240)
    assert trace.index("rb MON/M_500.JUN") < trace.index("rb MON/M_501.JUN")
    assert "overlay 6" in trace and "CD play 32 at 228350" in trace
    assert "exit 6 4c00" in trace, trace[-500:]
    check_frames(run, trace, {
        245000: "961db2eaaf1c6a8f122a44c1c1633c4b8cffd85bcb8ba4dae7c8f0017553ca9e",
        397000: "6a74fa506345bc4d2558259e00c184771acd055c6595a0b05da2cac9ca97b7a1",
        805000: "8b0da27cdcf9279e69cda10f8bc95d7ea8e2dfece1d1053df8fbb1c67c630d21",
        900000: "5456d6f50fe0012a022cece36036757e128c5f635c990be21b429109f794602c",
    })
