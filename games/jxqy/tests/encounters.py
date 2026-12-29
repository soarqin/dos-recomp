"""Load prepared NPC encounters through TITLE and the first save slot."""

import hashlib
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common.replay import replay
from .campaign import DOWN, ENTER, LEFT, RIGHT, SPACE, UP, prepare, repeat
from .smoke import LOAD, events, stage


def routes():
    # Let the script install its own callbacks. All positions use the first
    # NPC in the area, including maps with an automatic event on entry.
    talk = [(38500, SPACE), *repeat(40000, 12, 800)]
    for area in (17, 19, 20, 22, 28, 31, 32, 35, 43, 47, 57, 63, 67, 70, 79, 81,
                 84, 92, 94, 113, 114, 118, 121, 126, 129, 132, 135, 136, 138,
                 140, 147, 151, 154, 157, 161, 162, 171, 172, 182, 185, 189,
                 195, 207, 213):
        yield f"talk{area}", area, talk, (39800, 46000, 53000), (), ()

    frames = (43000, 45000, 49000, 53000, 57000, 64000, 71000, 82000)
    proceed = talk + repeat(54000, 34, 800, ENTER)
    yield "storyteller", 106, proceed, frames, (), ("rb anim115.anm ", "rb voc/jx1503.voc ")
    dice = [(53900, UP), (54500, LEFT), (55300, ENTER), *repeat(59000, 10, 1400, ENTER)]
    yield "wager", 83, talk + dice, frames, (), ("rb silver.img ",)
    combat = ("CD play 15 ", "rb fight/enemy014.anm ", "rb fight/frien019.anm ")
    yield "ambush", 173, proceed, frames, (), combat
    for hp in (1, 999):
        fields = ((20, hp), (24, 999), (28, 900), (30, 900))
        yield f"ambush{hp}", 173, proceed, frames, fields, combat + ("CD play 20 ",)

    # The Chen Xu conversation reads the board and pieces during a fade.
    # Check the subsequent dialogue/menu separately from those reads.
    for count in (0, 3):
        actions = [(38500, SPACE), *repeat(40000, count, 800)]
        for i in range(12):
            start = 40100 + 800 * count + 1300 * i
            actions.extend([(start, (RIGHT, LEFT, UP, DOWN)[i // 3]),
                            (start + 350, DOWN), (start + 700, ENTER)])
        ticks = (39600, 40400, 41200, 42000, 43000, 45000, 48000, 53000, 57000, 62000)
        yield f"board{count}", 194, actions, ticks, (), (
            "rb go.img ", "rb black.img ", "rb white.img ", "rb cross.img ",
        )


def check(exe, game, work):
    places = (game / "PLACE.BIN").read_bytes()
    cases = list(routes())
    manifest = Path(__file__).with_name("encounters.txt").read_text(encoding="ascii")
    hashes = dict(line.split() for line in manifest.splitlines())
    if list(hashes) != [case[0] for case in cases]:
        raise AssertionError("Encounter manifest does not match the routes")

    def batch(group):
        run = stage(game, work)
        for name, area, actions, ticks, fields, markers in group:
            x, y = struct.unpack_from("<HH", places, area * 2784 + 864 + 20)
            if x == 999 or y == 999:
                raise ValueError(f"No first NPC in area {area}")
            data = prepare(game, area, (x, y + 1, 0), ((1096, 1000), *fields))
            (run / "SAVE0.DAT").write_bytes(data)
            inputs = sorted([*actions, *ticks], key=lambda e: e if isinstance(e, int) else e[0])
            trace = replay(exe, run, events(*LOAD, *inputs), timeout=120)
            for marker in ("rb save0.dat ", "rb map.dat ", *markers):
                if marker not in trace:
                    raise AssertionError(f"{name} missing {marker}")
            digest = hashlib.sha256()
            for tick in ticks:
                frame = run / f"frame{tick}.raw"
                digest.update(frame.read_bytes())
                frame.replace(run / f"{name}-{tick}.raw")
            if digest.hexdigest() != hashes[name]:
                raise AssertionError(f"{name} frames changed in {run}")
            print(f"Verified {name}", flush=True)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(batch, [cases[i::3] for i in range(3)]))
