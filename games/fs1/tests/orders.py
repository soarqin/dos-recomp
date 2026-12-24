"""Independent orders using turn-one autosaves made by the campaign."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into, unpack_from

from .campaign import LOAD, advance, place, unit
from .events import events, later_turns
from .smoke import play, prepare

# Stage, party slot, opponent, distance, weapon override (0 keeps the original),
# position on the visible map, combat frame and SHA-256 prefix.
BATTLES = (
    (1, 1, 19, 1, 3, 224, 208, 36000, "996c2e14b8e1c151"),
    (1, 1, 19, 1, 25, 224, 208, 36000, "db74dc37f156cf0b"),
    (1, 1, 27, 1, 0, 224, 208, 36000, "eb1d47ffa02b27f0"),
    (1, 2, 19, 2, 9, 224, 208, 36000, "5bf1457fa393ec9a"),
    (3, 1, 40, 1, 0, 320, 208, 36000, "b392f3aca972b810"),
    (3, 2, 34, 2, 4, 320, 208, 39800, "d639537b92ebe1b1"),
    (3, 4, 25, 1, 24, 320, 208, 39800, "ba02510d4d8fcbd2"),
    (4, 1, 26, 1, 0, 176, 304, 36000, "049a81098476e448"),
    (4, 2, 39, 2, 4, 304, 304, 36000, "0987dbef0148bb1f"),
    (4, 4, 35, 2, 32, 304, 304, 39800, "36d04562cdf160ac"),
    (6, 1, 19, 1, 0, 320, 272, 39800, "8e0a9333a7ad8171"),
    (6, 2, 32, 1, 0, 320, 272, 39800, "8e36c85e468c6e4a"),
    (7, 1, 47, 1, 0, 304, 272, 39800, "e4e378f2b8a4b4ab"),
    (8, 1, 44, 1, 0, 320, 272, 39800, "62f480b38763528b"),
    (8, 6, 26, 1, 24, 320, 272, 36000, "7f4983d7adcaed90"),
    (8, 6, 26, 2, 34, 320, 272, 36000, "1f2cd5d04c9283f0"),
    (9, 3, 54, 1, 0, 320, 272, 39800, "f2c7bc0e9bdcab4a"),
    (9, 7, 39, 1, 0, 320, 272, 39800, "db2111ba0d23e351"),
    (13, 1, 47, 1, 0, 320, 272, 36000, "d7357a7ea3e74e31"),
    (13, 1, 54, 1, 0, 320, 272, 39800, "20edb16d17984a68"),
    (13, 2, 52, 1, 0, 320, 272, 36000, "7d8cbf8910a16082"),
    (14, 8, 29, 1, 0, 256, 272, 36000, "91a6221a8c3f5a36"),
)


def orders(exe, game, work, saves):
    def stage_orders(stage):
        run = prepare(game, work)
        slot = run / "SAVE14.DAT"
        index = run / "SAVEFS.IDX"
        original, records = saves[stage]
        events(exe, run, stage, original, records)
        for n, ally, foe, distance, weapon, px, py, time, digest in BATTLES:
            if stage != n:
                continue
            data = bytearray(original)
            left, top = unpack_from("<HH", data)
            y = top + py // 32
            x = left + (px + (y % 2) * 16) // 32 - 1
            place(data, ally, x, y)
            place(data, foe, x + distance, y)
            if weapon:
                pack_into("<H", data, unit(ally) + 34, weapon)
            # Let the defender survive the first hit to exercise counterattacks.
            pack_into("<H", data, unit(ally) + 22, 10)
            pack_into("<HH", data, unit(foe) + 16, 85, 85)
            slot.write_bytes(data)
            index.write_bytes(records)
            # The view recentres on the attacker unless constrained by a map edge.
            cx, cy = (px, py) if stage in (1, 4) else (320 - (y % 2) * 16, 208)
            clicks = [(28000, px, py), (28800, 511, 290 if ally == 1 else 310),
                      (29900, cx + distance * 32, cy)]
            play(exe, run, LOAD + clicks + advance(31500, 50500), {time: digest})

        # Use the unmodified autosave for the enemy turn. Confirm the next turn on disk.
        slot.write_bytes(original)
        index.write_bytes(records)
        end = [(29000, 300, 270, 2), (29700, 352, 230), (30800, 370, 190)]
        trace = play(exe, run, LOAD + end + advance(33500, 74500, 1000), {})
        result = slot.read_bytes()
        assert "0300 save14.dat" in trace and result[4] == stage - 1
        assert unpack_from("<H", result, 20)[0] == 1
        if stage == 1:
            later_turns(exe, run, original, records)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(stage_orders, saves))
