"""Prepare menu-loadable APS saves. All continuations use normal input."""

from pathlib import Path
import re
from struct import pack_into, unpack_from

from common import replay
from .smoke import click, digest, load


def save(run, slot):
    return run / f"GAME{slot}.SAV"


def date(data, year, month, day, hour=33):
    # Both the load-menu header and the full player record carry the date.
    for base in (0, 0x1D8B6):
        data[base + 0x3C2:base + 0x3C4] = bytes((year, month))
    data[0x3CE:0x3D4] = bytes((year, month, day, hour, 11, 94))
    pack_into("<I", data, 0x3D6, (year - 1) * 360 + (month - 1) * 30 + day - 1)


def scenario(exe, run, name, events, frames, *, effects=False):
    # A checkpoint must be captured by this process.
    for t in frames:
        (run / f"frame{t}.bmp").unlink(missing_ok=True)
    stop = max(frames) + 2
    lines = events.splitlines() + [f"{t} f" for t in frames] + [f"{stop} q"]
    script = "\n".join(sorted(lines, key=lambda line: int(line.split()[0]))) + "\n"
    log = replay.replay(exe, run, script, timeout=180)
    if f"exit 0 tick {stop}" not in log or (effects and not re.search(r"nonzero=[1-9]", log)):
        raise AssertionError(log)
    with (Path(__file__).parent / "checkpoints.txt").open(encoding="ascii") as source:
        checks = dict(line.split() for line in source)
    for t in frames:
        digest(run / f"frame{t}.bmp", checks[f"{name}-{t}"])
    print(f"Checked {name} at {frames}", flush=True)


def campaign(exe, run):
    scenario(exe, run, "opening", "", [560, 1300, 2500, 4000])
    # Month 12, day 30 at the five-year limit. Let the original clock roll over.
    data = bytearray(save(run, 0).read_bytes())
    date(data, 5, 12, 30)
    save(run, 2).write_bytes(data)
    scenario(exe, run, "deadline", load(2) + click(4320, 300, 300), [4250, 4700], effects=True)

    # Continue from a resolved objective on each planet. Carry the actual
    # rank history, player and new map into the next save via the game's UI.
    for stage, source in enumerate((0, 4, 6, 8)):
        data = bytearray(save(run, source).read_bytes())
        goal, enemy = unpack_from("<H2xH", data, 0x656DA)
        if (data[0x3C1], goal, enemy) != (stage, (6000, 10000, 16000, 22000)[stage], stage % 2):
            raise AssertionError(f"Wrong mission in slot {source + 1}")
        # Save routine 401066h adds one to population. 406E18h advances
        # the pending victory counter on subsequent in-game days.
        pack_into("<I", data, 0x3E2, goal + 1)
        pack_into("<h", data, 0x1DCF4, 1)
        if enemy:
            pack_into("<hhh", data, 0x219E0, 2, *data[0x3CE:0x3D0])
        data[0x3D1:0x3D4] = bytes((33, 11, 94))
        slot = 3 + stage * 2
        save(run, slot).write_bytes(data)
        events = load(slot)
        events += "".join(click(t, 346, 250) for t in (3670, 4070, 4460, 4850))
        events += click(5200, 220, 200)
        if stage == 3:
            scenario(exe, run, "finale", events, [4747, 5667, 6617, 9047, 10000, 12000], effects=True)
            break
        events += click(5840, 240, 201) + click(6270, 240, 201) + click(6850, 230, 346)
        events += click(7370, 230, 346) + click(7760, 64, 466) + click(7980, 85, 108 + 21 * (slot + 1))
        save(run, slot + 1).unlink(missing_ok=True)
        scenario(exe, run, f"planet{stage+2}", events, [7700, 8210], effects=True)
