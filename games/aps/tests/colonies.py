"""Additional keyboard, map and colony scenarios using the campaign saves."""

from concurrent.futures import ThreadPoolExecutor
import shutil
from struct import pack_into, unpack_from

from common import replay
from .campaign import date, save, scenario
from .smoke import click, key, load, menu


def actions(*steps):
    return "".join(key(*item) if len(item) == 2 else click(*item) for item in steps)


def routes():
    yield "strike", load(3) + actions(
        (1880, 212, 119), (2010, 602, 316), (2140, 498, 97), (2320, 266, 209),
    ), [1950, 2220, 2600, 7800, 13300, 17600, 31000]
    yield "rival", load(8) + actions(
        (1880, 494, 103),
    ), [3300, 6000, 21000, 32000]
    yield "landing", menu() + actions(
        (1180, 110, 133), (1240, 28), (1560, 233, 222), (1750, 233, 222),
        (2020, 233, 222), (2100, 280, 240), (2470, 132, 347), (2690, 340, 343),
        (2910, 512, 59), (3220, 230, 344), (3520, 638, 202, 0), (3770, 302, 200, 0),
        (3900, 2, 3, 0), (4210, 300, 201, 0),
    ), [2640, 2840, 3100, 4320]
    yield "text", menu() + actions(
        (1180, 110, 133), (1240, 30), (1280, 31), (1320, 20), (1370, 57), (1470, 2),
        (1540, 14), (1580, 15), (1620, 30), (1640, 19), (1660, 31), (1710, 1),
    ), [1440, 1680, 1850]
    yield "vehicle", load(6) + actions(
        (1860, 360, 198), (1990, 555, 316), (2080, 405, 278), (2500, 412, 184),
        (2650, 508, 316), (3400, 152, 225),
    ), [1910, 2430, 2770, 3620]
    yield "map", load(4) + actions(
        (1880, 638, 200, 0), (2240, 330, 218, 0), (2340, 1, 479, 0), (2800, 290, 213, 0),
        (2880, 525, 78), (3190, 235, 405), (3310, 238, 465), (3680, 238, 184, 2),
    ), [2290, 2850, 3510]
    yield "housing", load(0) + actions(
        (1860, 23, 404), (2020, 410, 182), (2140, 326, 212), (2260, 350, 210, 2),
        (2340, 24, 402), (2530, 150, 295), (2630, 412, 187), (2780, 365, 211),
        (3100, 322, 250, 2), (3280, 354, 206),
    ), [2990, 3480, 8750]
    yield "build", load(4) + actions(
        (1850, 22, 402), (2040, 180, 295), (2130, 410, 188), (2220, 346, 209),
        (2310, 365, 209, 2), (2680, 340, 211), (3100, 115, 405), (3500, 265, 330, 2),
        (10980, 342, 207),
    ), [2850, 3260, 8320, 11150]
    yield "reports", load(4) + actions(
        (1860, 600, 405), (2020, 145, 68), (2180, 195, 68), (2340, 240, 68),
        (2490, 303, 68), (2660, 364, 68),
    ), [2080, 2240, 2410, 2570, 2740]
    yield "missions", load(6) + actions(
        (1850, 604, 461), (2100, 240, 230, 2), (2480, 600, 430),
    ), [2040, 2600]
    yield "long", load(8), [5510, 12800, 22000]
    yield "screen", load(8) + actions(
        (1850, 605, 38), (1990, 607, 64), (2100, 608, 84), (2280, 605, 113),
        (2500, 445, 468), (2700, 515, 466), (2900, 600, 460),
    ), [2620, 3040]
    yield "unit", load(4) + actions(
        (1850, 144, 128), (1960, 506, 318), (2160, 366, 250), (2920, 600, 70),
        (3160, 510, 50), (3540, 70, 402), (3770, 110, 405), (4020, 20, 430),
        (4210, 64, 432), (4400, 110, 434),
    ), [2050, 3330, 4530]
    yield "base", load(0) + actions(
        (1860, 23, 404), (2020, 410, 182), (2140, 326, 212), (2260, 350, 210, 2),
        (3650, 326, 212), (3860, 230, 183), (4200, 593, 280), (4470, 311, 404),
        (4690, 180, 405), (4900, 610, 53),
    ), [3730, 4010, 5070]
    yield "settings", load(4) + actions(
        (1850, 114, 460), (2040, 203, 117), (2100, 230, 147), (2160, 177, 178),
        (2220, 305, 207), (2280, 295, 238), (2400, 302, 282), (2680, 20, 465),
        (2940, 89, 109),
    ), [2340, 2870, 3500]


def facilities():
    yield "demolition", load(1) + actions(
        (2140, 345, 202), (2400, 65, 404), (2750, 349, 197), (2960, 595, 242),
        (3450, 320, 210, 2), (3660, 22, 405), (3820, 183, 320), (4010, 409, 177),
        (4120, 355, 215),
    ), [2650, 3220, 3940, 4320]
    yield "laboratory", load(2) + actions(
        (2140, 345, 202), (2400, 110, 404), (2740, 120, 330), (2860, 115, 198),
        (2980, 412, 182), (3420, 110, 403), (3700, 222, 292), (3770, 102, 221),
        (3840, 222, 290), (3910, 420, 287), (4050, 240, 233, 2),
    ), [2650, 3300, 3600, 5800]
    yield "intelligence", load(3) + actions(
        (2140, 345, 202), (2400, 20, 433), (2740, 118, 254), (2820, 322, 170),
        (2890, 333, 211), (3000, 410, 181), (3390, 23, 434), (3750, 116, 192),
        (3820, 333, 183), (3950, 411, 176),
    ), [2650, 3620, 5000]
    yield "education", load(5) + actions(
        (2140, 345, 202), (2400, 110, 433), (2740, 164, 177), (2820, 317, 206),
        (2910, 317, 253), (3010, 409, 177), (3360, 113, 435), (3690, 216, 232, 2),
    ), [2650, 2970, 3600, 5120]


def drag(*samples):
    return "".join(f"{t} m {x} {y} {buttons}\n" for t, x, y, buttons in samples)


def more_routes():
    yield "tabs", load(4) + actions(
        (1860, 600, 403), (2040, 160, 116), (2092, 312, 301), (2144, 120, 194),
        (2196, 312, 183), (2248, 419, 186), (2300, 419, 294), (2352, 397, 184),
        (2404, 254, 115), (2456, 312, 298), (2508, 110, 220), (2560, 398, 214),
        (2612, 312, 184), (2664, 83, 117), (2716, 311, 298), (2768, 419, 298),
        (2820, 400, 160), (2872, 314, 182), (2924, 315, 70), (2976, 95, 170),
        (3028, 358, 164), (3080, 394, 168), (3132, 414, 181), (3184, 414, 284),
        (3236, 133, 199), (3288, 601, 400),
    ), [2174, 2486, 2798, 3006, 3214, 3318]
    yield "box", load(6) + drag(
        (1900, 110, 40, 0), (1910, 110, 40, 1), (1940, 181, 97, 1),
        (1950, 339, 180, 1), (1960, 385, 231, 1), (1970, 385, 231, 0),
    ) + actions((2210, 372, 305), (2880, 220, 145, 2)), [1955, 2120, 2540, 3000]
    yield "group", load(8) + drag(
        (1850, 395, 257, 0), (1880, 395, 257, 1), (1900, 253, 174, 1),
        (1910, 103, 57, 1), (1930, 103, 57, 0),
    ) + actions((2110, 560, 313), (2290, 410, 330)), [1915, 2040, 2780, 3400]
    yield "rank", menu() + actions(
        (1180, 110, 282), (1520, 420, 370), (1710, 110, 233), (1830, 338, 170),
        (2050, 342, 211), (2190, 410, 364),
    ), [1470, 1930, 2300]
    yield "cangjie", menu() + actions(
        (1180, 110, 133), (1230, 14), (1250, 14), (1270, 14), (1300, 15), (1330, 30),
        (1360, 31), (1400, 57), (1470, 2), (1500, 14), (1530, 30), (1560, 57), (1670, 3),
        (1700, 28),
    ), [1430, 1600, 1900]
    yield "phonetic", menu() + actions(
        (1180, 110, 133), (1230, 14), (1250, 14), (1270, 14), (1300, 2), (1330, 57),
        (1390, 2), (1420, 14), (1450, 30), (1480, 31), (1500, 57), (1590, 2), (1620, 28),
    ), [1360, 1560, 1820]
    yield "finance", load(4) + actions(
        (1900, 600, 405), (2050, 138, 115), (2210, 315, 200), (2310, 412, 204),
        (2550, 254, 115), (2750, 411, 204), (2980, 362, 70), (3050, 370, 279),
    ), [2110, 2640, 3190]
    yield "history", load(6) + actions(
        (1860, 600, 403), (2110, 366, 72), (2230, 365, 254), (2480, 367, 232),
        (2660, 250, 70), (2760, 296, 126), (2950, 368, 171), (3180, 406, 179),
    ), [2350, 2890, 3340]
    yield "defend", load(6) + actions(
        (1860, 360, 198), (2000, 500, 340), (2100, 263, 151), (2340, 355, 197),
        (2500, 547, 340), (2680, 323, 239), (3100, 370, 181), (3210, 604, 313),
        (3490, 600, 345),
    ), [2210, 3050, 3620]
    yield "factory", load(3) + actions(
        (2150, 65, 432), (2320, 119, 207), (2420, 197, 328), (2490, 197, 328),
        (2650, 408, 182), (3000, 64, 432), (3380, 150, 324), (3450, 130, 169),
        (3540, 200, 327), (3630, 412, 177),
    ), [2530, 3200, 4100, 10500]
    yield "hill", load(6) + actions(
        (2170, 360, 188), (2290, 595, 317), (2440, 382, 217), (2830, 390, 190),
        (3030, 548, 340), (3180, 506, 345), (3480, 603, 342), (3930, 522, 179),
        (4320, 536, 250),
    ), [2730, 3700, 4550]
    yield "ship", load(1) + actions(
        (2700, 66, 404), (2880, 87, 228), (2960, 119, 285), (3050, 150, 302),
        (3100, 181, 269), (3220, 410, 182), (3630, 67, 404), (3850, 248, 271),
        (3960, 411, 290),
    ), [2830, 3150, 3390, 3900, 4860]


def construction(exe, run, x, building, slot):
    # Place the building next to the administration centre on the second
    # planet and save the job using the game's allocator and map renderer.
    events = load(4) + actions(
        (1850, 22, 402), (2040, x, 322 if building == 37 else 295), (2130, 410, 188), (2220, 346, 209),
        (2310, 365, 209, 2), (3220, 64, 466), (3420, 85, 129),
    )
    save(run, 1).unlink(missing_ok=True)
    replay.replay(exe, run, events + "3602 q\n")
    data = bytearray(save(run, 1).read_bytes())
    # The second 36-byte building record. Finish four phases and
    # leave one day for the game to activate the building and its menu.
    record = 0x280AA
    if unpack_from("<4H", data, record) != (building, 37, 20, 2597):
        raise AssertionError(f"Unexpected building at {x}")
    pack_into("<H", data, record + 18, 4)
    pack_into("<HH", data, record + 22, 1, 1)
    pack_into("<H", data, record + 30, 100)
    save(run, slot).write_bytes(data)


def extended(exe, source, work):
    def fresh():
        run = replay.directory(work, "colony-")
        shutil.copytree(source, run, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.bmp", "*.exe", "*.dll", "*.txt", "blocks.bin"))
        return run

    def play(case):
        name, events, frames = case
        run = fresh()
        if name == "strike":
            # Wait for the fourth planet's enemy to land and let APS create
            # the vehicle records before preparing a late-campaign date.
            save(run, 1).unlink(missing_ok=True)
            events_save = load(8) + actions((4880, 64, 466), (5110, 85, 129))
            replay.replay(exe, run, events_save + "5352 q\n")
            data = bytearray(save(run, 1).read_bytes())
            if data[0x219E0] != 1:
                raise AssertionError("Rival colony did not land")
            date(data, 5, 4, 29, hour=15)
            save(run, 3).write_bytes(data)
        if name.startswith("cost"):
            balance = int(name[4:])
            data = bytearray(save(run, 0).read_bytes())
            pack_into("<i", data, 0x3DA, balance + 1)
            save(run, 1).write_bytes(data)
        if name in ("debt", "warning"):
            data = bytearray(save(run, 0).read_bytes())
            date(data, 1, 1, 14)
            pack_into("<i", data, 0x3DA, -499)
            pack_into("<iii", data, 0x656CE, 0, -170 if name == "debt" else 0, -300)
            save(run, 1).write_bytes(data)
        if name in SITES:
            construction(exe, run, *SITES[name])
        if name == "ship":
            data = bytearray(save(run, 1).read_bytes())
            date(data, 1, 2, 29)
            save(run, 1).write_bytes(data)
        scenario(exe, run, name, events, frames, effects=name in ("build", "housing", "ship", "factory", "strike"))

    cases = [*routes(), *facilities(), *more_routes()]
    for balance in (29, 30, 31):
        events = load(1) + actions((1860, 23, 404), (2020, 410, 182), (2140, 326, 212), (2260, 350, 210, 2))
        cases.append((f"cost{balance}", events, [2000, 2440]))
    cases.extend((name, load(1), [1950, 4090]) for name in ("debt", "warning"))

    def research(subject):
        run = fresh()
        data = bytearray(lab_save)
        # A 52-byte technology definition includes the point requirement.
        # Continue one point short and check the persisted level and progress.
        needed, = unpack_from("<H", data, 0x6661C + 52 * subject + 44)
        pack_into("<H", data, 0x66614, subject)
        pack_into("<H", data, 0x32910, 0)
        pack_into("<H", data, 0x32910 + 2 * subject, needed - 1)
        save(run, 1).write_bytes(data)
        events = load(1) + actions((2250, 350, 310, 2), (2670, 64, 466), (2930, 85, 150))
        save(run, 2).unlink(missing_ok=True)
        replay.replay(exe, run, events + "3102 q\n")
        result = save(run, 2).read_bytes()
        if unpack_from("<H", result, 0x32950 + 2 * subject)[0] != 1:
            raise AssertionError(f"Research subject {subject} did not advance")
        if unpack_from("<H", result, 0x32910 + 2 * subject)[0]:
            raise AssertionError(f"Research subject {subject} retained its cost")

    lab = fresh()
    construction(exe, lab, 245, 9, 2)
    events = load(2) + actions(
        (2290, 110, 404), (2500, 116, 176), (2580, 410, 182),
        (2820, 110, 404), (3110, 213, 205, 2), (3620, 64, 466), (3870, 85, 129),
    )
    save(lab, 1).unlink(missing_ok=True)
    replay.replay(exe, lab, events + "4172 q\n")
    lab_save = save(lab, 1).read_bytes()
    if not unpack_from("<H", lab_save, 0x32910)[0]:
        raise AssertionError("The laboratory has not started research")
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(play, cases))
        list(pool.map(research, range(32)))
    print("Verified all 32 research subjects via saved levels")


SITES = {
    "ship": (210, 8, 1),
    "factory": (310, 37, 3),
    "demolition": (210, 8, 1),
    "laboratory": (245, 9, 2),
    "intelligence": (345, 12, 3),
    "education": (375, 13, 5),
}
