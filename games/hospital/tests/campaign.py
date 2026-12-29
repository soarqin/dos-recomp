"""Repeatable menu input and prepared saves for the Chinese MAX installation."""

import struct

from common.dos import dos_file
from .smoke import CONTINUE, MENU, file_menu

# Hold the pointer through both levels of Options > Game speed.
FAST = CONTINUE + [
    (895, 90, 6, 0), (920, 90, 6, 1), (955, 101, 130, 1), (980, 214, 130, 1),
    (1010, 236, 176, 1), (1050, 236, 188, 1), (1080, 236, 188, 0), (1110, 320, 240, 0),
]
NEW = MENU + [(520, 85, 42), (620, 57)]
ROOM = FAST + [
    (1220, 230, 457), (1300, 225, 77), (1360, 390, 79), (1440, 310, 120, 0),
    (1470, 310, 120, 1), (1500, 310, 200, 1), (1550, 310, 231, 1), (1580, 310, 231, 0),
    (1660, 576, 153), (1740, 242, 175), (1830, 585, 150),
]


def prepare(run, case):
    """Set calendar, cash and treatment counters in the isolated Continue slot."""
    path = dos_file(run / "SAVE", "JIN.H99")
    data = bytearray(path.read_bytes())
    if len(data) != 420314 or data[:8] != b"\x03\x00\x01FULL\x00" or data[399968:399972] != b"JIN\0":
        raise ValueError("Expected JIN's first hospital")
    if case in ("year", "failcash", "faildeath", "failrep"):
        data[399030:399032] = bytes((28, 11))
    if case in ("advance", "stay", "threshold") or case.startswith("cures"):
        data[399030:399032] = bytes((28, 2))
        # The test at 43CB85 requires over ten arrivals before it evaluates
        # the cure rate. Both financial tests use signed dollar amounts.
        struct.pack_into("<i", data, 399968 + 0x35, 75000)
        struct.pack_into("<i", data, 399968 + 0x1BB, 85000)
        struct.pack_into("<4H", data, 399968 + 0x1E9, 12, 0, 14, 12)
    if case == "threshold":
        struct.pack_into("<H", data, 399968 + 0x1E9, 9)
    if case.startswith("cures"):
        count = int(case[-2:])
        struct.pack_into("<4H", data, 399968 + 0x1E9, count, 0, 14, count)
    if case == "debt":
        struct.pack_into("<i", data, 399968 + 0x35, -20001)
    if case == "failcash":
        struct.pack_into("<i", data, 400021, -30000)
    if case == "faildeath":
        struct.pack_into("<4H", data, 399968 + 0x1E9, 1, 10, 14, 1)
    if case == "failrep":
        struct.pack_into("<i", data, 403166, 120)
    path.write_bytes(data)


def chart(y, at):
    return [(at, 238, 6, 0), (at + 25, 238, 6, 1),
            (at + 50, 238, y, 1), (at + 75, 238, y, 0)]


def routes():
    for slot in (1, 8):
        yield f"slot{slot}", CONTINUE + file_menu(False, slot) + [(1210, 340, 250, 0)], [1075, 1490]
    yield "start", NEW + [
        (900, 375, 395), (1100, 180, 375), (1300, 57), (1540, 57), (1800, 612, 460),
        (2020, 300, 375), (2290, 200, 200), (2450, 28), (2690, 1), (2890, 57), (3070, 57),
    ], [920, 1320, 2130, 3150]
    yield "hire", FAST + [
        (1210, 341, 455), (1270, 214, 63), (1340, 307, 114), (1400, 350, 325),
        (1490, 335, 220), (1550, 1), (1650, 389, 458), (1830, 1), (1910, 426, 455),
        (2040, 1), (2130, 461, 452), (2250, 1), (2350, 503, 454), (2500, 1),
        (2600, 542, 457), (2720, 1), (2840, 581, 455), (2960, 1), (3100, 618, 458), (3250, 1),
    ], [1360, 1530, 1780, 2200, 2670, 2910, 3200, 3400]
    yield "items", FAST + [
        (1210, 265, 455), (1300, 496, 108), (1360, 490, 108), (1440, 431, 310),
        (1520, 329, 288, 0), (1570, 329, 288), (1660, 303, 292), (1720, 340, 292, 2),
        (1790, 1), (1900, 230, 456), (1960, 232, 111), (2030, 380, 77), (2110, 1),
    ], [1330, 1620, 1750, 2010, 2100, 2260]
    yield "office", ROOM + [
        (1940, 325, 135), (2000, 352, 150), (2060, 315, 190), (2150, 293, 118),
        (2220, 340, 112), (2300, 379, 151), (2380, 260, 136), (2450, 296, 165),
        (2530, 370, 113), (2600, 582, 150), (2710, 320, 255, 0),
    ], [1560, 1710, 1880, 2110, 2660, 2890]
    yield "ledger", CONTINUE + chart(24, 900) + [
        (1110, 1), (1280, 428, 458), (1550, 40, 340), (1660, 1),
    ], [1060, 1450, 1600, 1810]
    yield "debt", FAST + chart(113, 1600) + [
        (1980, 1), (2100, 321, 240, 0),
    ], [920, 1890, 2310, 5100]
    yield "year", FAST + [
        (1520, 616, 461), (1750, 616, 461), (1980, 616, 461), (2170, 616, 461),
        (2450, 616, 461), (2750, 320, 240, 0),
    ], [1440, 1680, 1850, 2140, 3050]
    yield "stay", FAST + [
        (1670, 57), (1960, 57), (2210, 360, 420), (2500, 360, 420), (2850, 620, 456),
        (3150, 57), (3500, 620, 455), (3800, 57),
    ], [900, 1400, 2050, 2400, 2790, 3100, 3450, 4000]
    for name in ("failcash", "faildeath", "failrep"):
        yield name, FAST + [
            (1520, 616, 461), (1750, 616, 461), (2050, 57), (2360, 57),
            (2710, 28), (2910, 410, 417),
        ], [1450, 1680, 1990, 2240, 2530, 3080]
    rounds = FAST + [
        (1250, 28, 340), (1430, 320, 260, 0), (1840, 18, 384), (2170, 1), (2330, 318, 230, 0),
        (3400, 275, 287), (3710, 1), (4380, 313, 326), (4800, 1), (5700, 236, 170, 0), (7050, 1),
    ]
    yield "clinic", rounds, [1690, 2270, 3800, 4770, 6500, 8100, 10300]
    yield "desk", CONTINUE + [
        (935, 89, 5, 0), (970, 90, 5, 1), (1010, 104, 143, 1), (1050, 104, 143, 0),
        (1200, 300, 260), (1300, 1), (1500, 152, 5, 0), (1540, 157, 5, 1),
        (1580, 173, 24, 1), (1620, 173, 24, 0), (1710, 311, 234, 0), (1810, 280, 440),
        (1960, 1), (2100, 26, 380), (2390, 1), (2580, 231, 10, 0), (2610, 231, 6, 1),
        (2640, 250, 137, 1), (2680, 250, 137, 0), (2860, 1),
    ], [1030, 1170, 1590, 1910, 2300, 2770, 3020]
    yield "training", NEW + [
        (910, 372, 316), (980, 376, 393), (1260, 610, 456), (1500, 57), (1810, 611, 454),
        (2190, 441, 306), (2430, 57), (2650, 1), (2800, 340, 312, 0),
    ], [950, 1400, 1780, 2140, 2400, 2900, 3510]

    yield "finance", FAST + chart(113, 1200) + [
        (1460, 205, 278), (1540, 205, 278), (1640, 65, 278), (1720, 1),
        (1890, 340, 455), (1990, 220, 274), (2100, 351, 325), (2200, 379, 251),
        (2510, 1), (2800, 319, 433, 0),
    ], [1390, 1490, 1590, 1700, 2040, 2280, 3020]
    yield "queue", FAST + [
        (1220, 340, 454), (1270, 208, 200), (1340, 350, 326), (1430, 360, 248),
        (1580, 160, 324), (1780, 1), (1900, 405, 412), (2150, 1), (2230, 328, 324, 0),
        (2930, 308, 348), (3190, 1), (3850, 320, 343), (3990, 1), (4610, 325, 365),
        (4970, 1), (5650, 13, 410), (6130, 178, 324), (6470, 1), (6900, 281, 340),
        (7480, 1), (7800, 15, 415), (8110, 295, 235), (8480, 1),
    ], [1300, 1500, 1690, 2010, 3100, 3900, 4700, 5900, 6300, 7090, 8030, 8820]
    yield "threshold", FAST + [
        (1210, 232, 457), (1300, 225, 145), (1380, 395, 80), (1500, 1),
        (1660, 310, 461), (1780, 150, 329), (1960, 1), (2190, 16, 382), (2520, 1),
    ], [1200, 1350, 1450, 1870, 2390, 2820]
    for count in (9, 10, 11):
        yield f"cures{count:02d}", FAST, [1140, 1560, 1800]

    # Drag a large blueprint. Use the same set of furniture positions for
    # each room so both accepted placements and collisions are exercised.
    for name, category, y in (("ward", 110, 111), ("staffroom", 145, 79), ("medication", 110, 124)):
        plan = FAST + [
            (1220, 230, 457), (1300, 225, category), (1360, 390, y), (1440, 322, 72, 0),
            (1470, 322, 72, 1), (1510, 324, 184, 1), (1550, 322, 235, 1), (1580, 322, 235, 0),
            (1660, 576, 153), (1740, 200, 145), (1830, 585, 150),
            (1960, 322, 116), (2040, 352, 148), (2110, 225, 121), (2180, 353, 108),
            (2250, 290, 158), (2360, 258, 138), (2450, 400, 142), (2530, 321, 168),
            (2610, 250, 113), (2700, 325, 190), (2790, 353, 156), (2890, 583, 148),
            (3010, 321, 250, 0), (3140, 340, 454), (3210, 218, 135), (3300, 357, 327),
            (3410, 343, 143), (3570, 318, 270, 0),
        ]
        if name != "medication":
            yield name, plan, [1410, 1610, 1890, 2320, 2850, 3470, 4300]
        else:
            yield name, plan + [
                (3800, 1), (3950, 342, 456), (4010, 218, 129), (4100, 344, 330),
                (4200, 324, 175), (4380, 290, 250, 0), (6890, 292, 245, 0),
                (7670, 17, 412), (8000, 510, 293), (8650, 16, 412), (9010, 510, 294),
                (9410, 1), (10500, 16, 413), (10900, 511, 293), (11800, 1),
            ], [1410, 1710, 1890, 2290, 2990, 4120, 4360, 5110, 7280, 7910, 8810, 10600, 12100, 15900]
    yield "decision", rounds + [
        (8102, 255, 378), (8360, 512, 294), (8700, 16, 415), (9070, 511, 294),
        (9460, 17, 410), (9900, 511, 245), (10100, 1), (10800, 14, 411),
        (11100, 509, 294), (11550, 1),
    ], [8220, 8520, 8930, 9310, 9740, 10310, 11020, 11900, 14800]


def later_hospitals(run):
    """Load the actual promotion saves after restoring JIN's original profile."""
    for level in (3, 6, 9, 12, 7):
        data = bytearray((run / f"stage{level}.sav").read_bytes())
        if len(data) != 420314 or data[:7] != bytes([3, 0, level]) + b"FULL":
            raise AssertionError(f"Unexpected hospital {level}")
        # Start on July 25 with enough cash to hire staff. Let the game
        # advance the calendar through the first annual report.
        data[399030:399032] = bytes((25, 6))
        struct.pack_into("<i", data, 399968 + 0x35, 275000)
        if level == 7:
            for y in (24, 39, 69, 84, 99, 129):
                yield f"chart{y}", data, FAST + chart(y, 1250) + [
                    (1490, 280, 250, 0), (1630, 200, 202), (1810, 410, 237),
                    (2010, 162, 149), (2230, 390, 320), (2520, 1),
                ]
        else:
            yield f"late{level}", data, FAST + [
                (1430, 320, 240, 0), (2440, 18, 380), (2800, 1), (3100, 341, 457),
                (3360, 217, 120), (3570, 338, 325), (3720, 355, 212), (3900, 1),
                (4320, 386, 458), (4600, 1), (5150, 230, 458),
            ]


def promotion(run, level):
    """Promote from a normal Continue load and save the new map in slot two."""
    case = f"level{level}"
    save = run / "SAVE"
    target = dos_file(save, "JIN.H99")
    slot = dos_file(save, "JIN.H2")
    if level == 1:
        prepare(run, "advance")
    else:
        data = bytearray(slot.read_bytes())
        if len(data) != 420314 or data[:7] != bytes([3, 0, level]) + b"FULL":
            raise AssertionError(f"Expected the previous promotion to save level {level}")
        (run / f"stage{level}.sav").write_bytes(data)
        data[399030:399032] = bytes([28, 11 if level == 12 else 2])
        for offset, value in ((0x35, 900000), (0x1BB, 950000), (0xC7E, 900)):
            struct.pack_into("<i", data, 399968 + offset, value)
        struct.pack_into("<4H", data, 399968 + 0x1E9, 785, 0, 808, 785)
        if level == 12:
            # The annual review recomputes value from equipment, land and reputation.
            struct.pack_into("<ii", data, 399968 + 0x1BB, 337575, 300000)
        target.write_bytes(data)
    slot.unlink(missing_ok=True)
    if level == 12:
        return "ending", FAST + [
            (1520, 616, 461), (1750, 616, 461), (2090, 57), (2520, 57),
            (2920, 409, 419), (3230, 409, 419), (3520, 57),
        ]
    actions = FAST + [
        (1670, 57), (1960, 57), (2210, 410, 420), (2500, 410, 420), (2850, 620, 456),
        (3150, 57), (3500, 620, 455), (3800, 57), (3910, 1),
    ]
    actions.extend((at + 3140, *args) for at, *args in file_menu(True, 2))
    return case, actions
