"""Replay each mission from the campaign list and restore its own in-game save."""

from concurrent.futures import ThreadPoolExecutor
import shutil
import struct

from common import replay
from common.dos import checked_file
from le_parse import LEImage

from ..generate import BASE, HASHES, package_assets
from . import scenarios
from .smoke import LOAD, SKIP, battle, events


def progress(image, completed):
    # The progress file contains two 48-character records. The loader at
    # 401E80 reads the count and 15 redundant three-digit fields per side.
    fields = []
    for side, offset in enumerate((47, 69)):
        table = struct.unpack_from("<15I", image, 0x4A9EC4 - BASE + side * 60)
        fields.append(completed)
        fields.extend(n ^ (offset - completed) for n in table)
    return "".join(f"{n:03d}" for n in fields).encode("ascii")


def mission(exe, run, image, level):
    side, index = divmod(level - 2, 15)
    (run / "KKND.SVE").write_bytes(progress(image, index))
    for name in ("game0.sav", "save.lst"):
        (run / name).unlink(missing_ok=True)
    # Play Mission selects the last unlocked map. Toggle the side for Evolved.
    actions = [(870, 320, 325)]
    if side:
        actions.append((1100, 224, 77))
    actions.extend(((1250, 173, 420), (1500, 1), 2040, (2100, 621, 80), (2260, 326, 154),
                    (2400, 295, 228), (2500, 37), (2540, 37), (2580, 49), (2620, 32),
                    (2660, 28), 2750))
    trace = replay.replay(exe, run, events(*SKIP, *actions))
    battle(trace, level, 2040)
    archive = run / f"level-{level:02}"
    archive.mkdir(exist_ok=True)
    for name in ("replay.txt", "trace.txt", "frame2040.bmp", "game0.sav", "save.lst", "KKND.SVE"):
        shutil.copyfile(run / name, archive / name)
    if (archive / "save.lst").read_text().splitlines() != ["ActiveSlot=0", f"Slot 0 = kknd {level}"]:
        raise AssertionError(f"Unexpected save for {level} at {run}")
    # A separate process must restore through Load Game. Probe the center
    # and issue a second map click in different directions on each side.
    move = (260, 140) if side else (440, 340)
    trace = replay.replay(exe, run, events(
        *SKIP, *LOAD, 1750, (1850, 320, 245), (2000, *move), 2250,
    ))
    battle(trace, level, 2250)
    for name in ("replay.txt", "trace.txt", "frame1750.bmp", "frame2250.bmp"):
        shutil.copyfile(run / name, archive / ("load-" + name))
    print(f"Restored level {level} at {archive}", flush=True)


def check(exe, game, work):
    le = LEImage.from_dos4g(checked_file(game, "KKND.EXE", HASHES))
    image = le.build(BASE)[0]

    def group(start):
        run = replay.directory(work, f"missions-{start}-")
        package_assets(game, run)
        for level in range(start, 32, 3):
            mission(exe, run, image, level)
        scenarios.check(exe, run, start)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(group, range(2, 5)))
