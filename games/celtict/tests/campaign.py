"""Menu replays with a saved first turn and nearby resource thresholds."""

import shutil
import struct
from concurrent.futures import ThreadPoolExecutor

from common import replay

from .checkpoints import frames
from .smoke import LOAD, MEDB, START, TITLE, play, stage

# Each replay starts a new process. Frame checks cover a decision and its result.
FIGHT = START + [(19200, 208, 394), (20100, 320, 232), (21200, 310, 220)]
COUNCIL = LOAD + [(11300, 630, 180)]
BURG = LOAD + [(11300, 229, 269)]
CRAFT = BURG + [(12300, 491, 356), (13600, 310, 234), (14500, 375, 425)]
SELECT = CRAFT + [(16000, 203, 207), (17300, 376, 411)]
DEMO = TITLE + [(8000, 300, 223), (8950, 300, 220), (9400, 253, 222), (10000, 496, 44),
                (10500, 565, 43), (11200, 426, 121)]


SPRING = TITLE + [(8000, 250, 197), (8900, 210, 287), (9400, 370, 407)]
TURNS = [(11300 + 1800 * i, 630, 420) for i in range(30)]
ENVOY = LOAD + TURNS + [
    (66000, 205, 327), (67200, 310, 235), (68600, 205, 329),
    (70000, 308, 219), (72000, 205, 327),
]
SAVE_SPRING = ENVOY + [
    (74400, 318, 224), (76300, 320, 220), (78000, 11, 181),
    (79100, 205, 271), (79700, 209, 287), (80400, 370, 408),
]


def spring_cases():
    # Grainne rules Sligo in the second save. Gort is now known.
    hall = SPRING + [(11300, 317, 390)]
    target = [(13400, 298, 223), (14600, 253, 204)]
    chief = target + [(15600, 210, 241), (16800, 370, 424)]
    party = chief + [
        (18200, 370, 305), (19400, 312, 235), (20400, 370, 424),
        (21600, 371, 305), (22800, 310, 224), (24400, 370, 424),
    ]
    advance = [(32500, 320, 192)] + [(t, 628, 417) for t in (34100, 36400, 39400, 43500)]
    raid = hall + [(12200, 454, 200)] + party + [(27800, 380, 360), (29000, 321, 221)]
    raid += advance + [(47500 + 1450 * i, 312, 226) for i in range(22)]
    yield "cattle raid", raid, frames("afterRaidFinish", 54000, 69000, 81000)

    def war(y):
        return hall + [(12200, 175, 408)] + party + [
            (27700, 271, y), (28700, 373, 352), (30100, 375, 401), (31600, 310, 229),
        ] + advance

    yield "empty granary", war(274) + [(48000, 628, 417)], frames("afterWarUpEnd", 30900, 42200, 51000)
    # The same attack with 2,000 grain. Check absent targets and the
    # next time of day after defending or resting.
    for route, x, y in (("afterAttack", 500, 212), ("afterScroll", 428, 245),
                        ("afterMagic", 425, 308), ("afterFlee", 498, 310)):
        clicks = war(301) + [
            (47000, x, y), (48900, 380, 315), (51000, 326, 229),
            (52800, 367, 302), (54900, 324, 239),
        ]
        yield f"battle order {x},{y}", clicks, frames(route, 47900, 56500)
    yield "power rune", hall + [(12200, 386, 311)] + chief + [
        (18600, 373, 405), (19800, 371, 309), (21000, 306, 216),
    ], frames("afterTalk2b", 19300, 22000)
    goods = [(18000, 242, 294), (19100, 271, 274), (19700, 371, 354)]
    yield "tribute", hall + [(12200, 451, 389)] + target + [
        (15400, 370, 306), (16200, 305, 239), (16800, 370, 424),
    ] + goods, frames("afterGiftTrade", 20400)
    yield "caravan", SPRING + [
        (11300, 425, 343), (12200, 175, 408), (13400, 298, 223), (14300, 253, 204),
        (15300, 370, 306), (16200, 210, 241), (16800, 370, 424),
    ] + goods, frames("afterCaravanTrade", 20400)


def cases():
    # Each record gives a route, visible checkpoints, module sequence
    # and optional (metal, wood) for province 7.
    yield "seasons", DEMO, frames("demo", 32000, 52000, 80000, 115000)
    if replay.coverage_dir is not None:
        yield "year three", DEMO, frames("years", 155000, 190000, 315000, 410000, 480000)
    yield "opening loop", [], frames("op", 14000, 25000, 53500, 75000), "01234"
    yield from spring_cases()
    yield "overwrite", LOAD + [
        (11200, 11, 175), (11800, 213, 271), (12400, 207, 223),
        (13000, 369, 410), (14200, 371, 303),
    ], frames("overwrite", 13600, 14900)
    yield "sixth slot", LOAD + [
        (11200, 11, 175), (11800, 213, 271), (12400, 365, 350), (13000, 369, 410),
        (14300, 213, 296), (15000, 365, 350), (15800, 369, 410),
    ], frames("slot", 13700, 18200), "01234566"
    yield "empty slot", TITLE + [
        (8000, 262, 197), (8900, 220, 292), (9400, 370, 407),
    ], frames("zero", 9900), "012345"
    yield "decline envoy", LOAD + TURNS + [
        (66000, 210, 397), (67500, 314, 229), (69000, 311, 221),
        (70500, 207, 226), (72300, 312, 221),
    ], frames("decline", 67000, 73000)

    for name, x, frame in (("duel2", 310, 30100), ("win", 217, 32200), ("duel3", 410, 28200)):
        duel = FIGHT + [(22000, x, 245), (22700, 371, 423)]
        duel += [(23700 + 1200 * i, 310, 226) for i in range(13)]
        yield f"champion at {x}", duel, frames(name, frame, 36500 if x != 310 else 38300)
    yield "bargain", START + [
        (19200, 210, 362), (20100, 320, 232), (21200, 210, 362),
        (22500, 310, 221), (24000, 210, 360), (25500, 310, 221),
    ], frames("trade", 22000, 22900, 26000)
    yield "two players", MEDB[:-3] + [
        (10000, 495, 42), (10500, 495, 44), (11200, 137, 229), (11900, 493, 43),
        (12500, 564, 42), (13600, 421, 121), (14300, 313, 222), (16900, 310, 215),
    ], frames("multi", 13200, 18500)

    yield "restart", LOAD + [
        (11200, 11, 175), (11800, 210, 320), (12500, 371, 307),
    ], frames("restart", 12300, 15100), "01234565"
    yield "reload in game", LOAD + [
        (11200, 11, 175), (11800, 210, 296), (12400, 209, 223), (13000, 367, 407),
    ], frames("reload", 14100, 15100), "01234566"
    yield "options", LOAD + [
        (11300, 11, 257), (12000, 206, 291), (13000, 366, 306),
    ], frames("settings", 12500, 13600)
    yield "map", LOAD + [(11300, 11, 430)], frames("map", 12100)
    yield "champion", LOAD + [(11300, 627, 269), (12000, 413, 357)], frames("hero", 12700)
    yield "hurling", LOAD + [
        (11300, 282, 306), (12000, 50, 188), (12800, 393, 412),
        (14200, 312, 213), (15400, 628, 421),
    ], frames("hurl", 13500, 17300)
    yield "building", LOAD + [(11300, 282, 306), (12000, 118, 184)], frames("mound", 12800)
    yield "axe on grass", LOAD + [(11300, 282, 306), (12000, 86, 154)], frames("champion", 12600)
    yield "audience", LOAD + [
        (11300, 310, 308), (12200, 175, 268), (13400, 310, 230),
        (14100, 369, 425), (15300, 312, 216), (17000, 206, 268),
    ], frames("court", 14900, 17800)
    yield "tribal ties", COUNCIL + [(12200, 390, 258)], frames("capital", 13100)
    yield "assignments", LOAD + [(11300, 629, 180), (12200, 146, 329)], frames("left", 13000)
    yield "battle help", COUNCIL + [
        (12200, 485, 337), (13300, 310, 230), (14100, 102, 160),
    ], frames("help", 14900)
    yield "migration", BURG + [(12300, 438, 216), (13600, 312, 215)], frames("market", 13100, 14200)
    yield "rumours", BURG + [
        (12300, 172, 346), (13600, 310, 234), (15000, 210, 217),
    ], frames("cattle", 13100, 15900)

    # A battle axe needs 20 wood and 40 metal. A club needs 30 wood.
    for name, metal, wood in (("w19", 278, 19), ("w20", 278, 20),
                              ("m39", 39, 20), ("m40", 40, 20)):
        yield name, SELECT, frames(name, 15400, 18100), "0123456", (metal, wood)
    for wood in (29, 30, 31):
        name = f"wood{wood}"
        yield name, SELECT + [(18300, 376, 411)], frames(name, 17900, 19200), "0123456", (278, wood)


def survey(exe, game, work, saved, sizes):
    def copy_slot(src, dst, slot):
        for file in ["KEEP.DAT", *(f"KP{k}{slot}.DAT" for k in sizes)]:
            shutil.copyfile(src / "XM" / file, dst / "XM" / file)

    spring = stage(game, work)
    copy_slot(saved, spring, 1)
    trace = play(exe, spring, SAVE_SPRING, frames("late", 66800, 69100, 75700, 81100))
    assert all(f"wb+ XM/KP{name}2.DAT" in trace for name in sizes)
    print(f"Verified spring save in {spring.name}", flush=True)

    def run_case(case):
        name, clicks, expected, *options = case
        modules = options[0] if options else "0123456"
        run = stage(game, work)
        slot = 0
        if clicks[:len(LOAD)] == LOAD:
            slot = 1
            copy_slot(saved, run, 1)
        elif clicks[:len(SPRING)] == SPRING:
            slot = 2
            copy_slot(saved, run, 1)
            copy_slot(spring, run, 2)
        if len(options) > 1:
            world = run / "XM/KPWORLD1.DAT"
            data = bytearray(world.read_bytes())
            assert struct.unpack_from("<5H", data, 82014) == (4408, 278, 334, 2707, 137)
            struct.pack_into("<HH", data, 82016, *options[1])
            world.write_bytes(data)
        trace = play(exe, run, clicks, expected, modules=modules)
        if slot:
            assert f"rb XM/KPWORLD{slot}.DAT" in trace
        if name == "sixth slot":
            assert "wb+ XM/KPWORLD6.DAT" in trace and "rb XM/KPWORLD6.DAT" in trace
        if name == "overwrite":
            assert "wb+ XM/KPWORLD1.DAT" in trace
        print(f"Verified {name} in {run.name}", flush=True)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run_case, cases()))
