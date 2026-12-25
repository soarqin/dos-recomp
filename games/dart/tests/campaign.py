"""Normal menu routes on the five supplied saves and prepared copies."""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from struct import pack_into

from common import replay
from .smoke import click, frame, prepare

SLOTS = (
    "180182df4e2aa965087619a67c7c30ad096d498d38a0659e41cd3f27b74090b8",
    "a55eddd28bd71268231b3f4c24b59a7e62a30e0fcd1448b4b8796c46f947273e",
    "5decbf3932b5ac65e4a4eec505b106ac71bcc0e2988ef19b8221fe91fcc37c96",
    "5de7fac076b1f0a8656d031e974433f4bdc8db5324f1ed3ab5966c48b8f70487",
    "0983b2770dc7e55301bcee4d30c8400954388d785342cb0df6a76a28c78deb3c",
)


def load(slot):
    return click(700, 315, 241) + click(780, 294, 165 + slot * 20)


def key(t, scan):
    return f"{t} k {scan} 1\n{t+6} k {scan} 0\n"


def hold(t, x, y, button=1):
    # Combat redraws the whole field between input samples.
    return f"{t} m {x} {y} 0\n{t+35} m {x} {y} {button}\n{t+90} m {x} {y} 0\n"


def calendar(data, year, month, day):
    # Match the 26-byte slot preview to the date and both simulation clocks.
    pack_into("<3H", data, 20, year, month, day)
    pack_into("<3HIIH", data, 48, year, month, day, 359, day * 360 - 1, 0)


def battle():
    # Wait for all eight orders to resolve, then allow the opposing team
    # to advance across the bridge. Each selection needs a separate press.
    riders = [(160, 112), (224, 112), (160, 144), (224, 144),
              (288, 144), (224, 176), (160, 208), (224, 208)]
    events = ""
    for turn in range(20):
        start = 7600 + turn * 4100 if turn < 4 else 24500 + (turn - 4) * 4100
        for i, (x, y) in enumerate(riders):
            t = start + 340 * i
            events += hold(t, x, y) + hold(t + 170, 316, 284)
        if turn in (0, 3, 8, 13, 18, 19):
            events += f"{start+3800} f\n"
    return events + "92700 f\n"


def cases():
    if replay.coverage_dir:
        yield "rounds", 3, battle()
    for loyalty in (19, 20, 21, 39, 40, 41):
        yield f"loyalty{loyalty}", 0, (
            click(1150, 535, 262) + click(1220, 305, 316) + click(1300, 190, 165)
            + click(1380, 115, 410) + click(1570, 315, 220) + click(1780, 191, 165)
            + click(1880, 112, 410) + click(2080, 110, 100) + click(2160, 47, 397)
            + click(2350, 136, 337) + "2500 f\n"
        )
    yield "applicant", 0, (
        click(1150, 535, 262) + click(1220, 305, 220) + click(1300, 190, 165)
        + click(1380, 115, 410) + click(1660, 315, 207) + "1780 f\n"
        + click(1800, 139, 340) + "1910 f\n"
    )
    yield "cut", 0, (
        click(1150, 535, 262) + click(1220, 305, 252) + click(1300, 200, 165)
        + click(1380, 115, 410) + click(1480, 110, 100) + click(1540, 46, 395)
        + hold(1720, 152, 307) + click(1870, 136, 337) + "2050 f\n"
    )
    yield "automation", 0, (
        click(1150, 535, 262) + click(1220, 305, 348) + click(1300, 190, 165)
        + click(1380, 115, 410) + click(1530, 530, 292) + "3100 f\n6800 f\n"
    )
    yield "center", 4, click(1110, 98, 177, 2) + click(1220, 80, 125) + "1350 f\n"
    # Compare village details from the order screen and from an
    # existing escort's route. The latter uses the left mouse button.
    yield "village-detail", 4, (
        click(1150, 535, 231) + click(1220, 190, 165) + click(1290, 115, 410)
        + hold(1490, 226, 154, 2) + "1690 f\n"
    )
    yield "party-detail", 4, (
        click(1100, 535, 288) + click(1250, 44, 278) + hold(1450, 65, 378)
        + hold(1650, 226, 154) + "1810 f\n"
    )
    yield "route-detail", 4, (
        click(1100, 535, 288) + click(1250, 594, 260) + click(1330, 307, 218)
        + click(1420, 308, 252) + hold(1550, 395, 195) + "1780 f\n"
    )
    yield "riders", 4, (
        click(1100, 535, 288) + click(1250, 44, 278) + "1370 f\n"
        + hold(1450, 561, 379) + "1610 f\n" + hold(1670, 69, 379) + "1830 f\n"
        + click(1900, 270, 230, 2) + click(2150, 213, 225, 2) + "2280 f\n"
    )
    yield "ambush", 2, (
        click(1100, 535, 289) + hold(1240, 449, 370) + hold(1470, 559, 380)
        + "1670 f\n" + hold(1720, 69, 380) + "1880 f\n"
    )
    yield "transfer", 2, (
        click(3150, 315, 254) + click(3340, 94, 100) + click(3470, 46, 393)
        + click(3700, 315, 222) + "3880 f\n" + click(3970, 97, 101)
        + click(4060, 46, 390) + "4210 f\n" + click(4350, 316, 286) + "4900 f\n"
    )
    yield "landmarks", 0, (
        hold(1140, 104, 192) + "1240 f\n" + hold(1350, 416, 272) + "1460 f\n"
        + hold(1540, 416, 96) + "1660 f\n" + hold(1750, 40, 432) + "1920 f\n"
    )
    yield "pause", 0, (
        click(1100, 535, 289) + click(1190, 535, 289) + "1320 f\n"
        + key(1450, 25) + click(1840, 592, 289) + click(1930, 314, 285)
        + click(2020, 592, 289) + click(2130, 314, 285) + "2280 f\n"
    )
    yield "escape", 0, key(1120, 25) + "1250 f\n" + key(1400, 1)

    yield "settings", 0, (
        click(1120, 592, 289) + click(1180, 314, 286) + click(1290, 592, 289)
        + click(1360, 314, 318) + click(1440, 592, 289) + click(1520, 314, 349)
        + click(1620, 592, 289) + "1700 f\n" + click(1740, 314, 381) + "1990 f\n"
    )
    yield "compass", 0, (
        hold(1110, 560, 418) + hold(1290, 598, 370) + "1430 f\n"
        + hold(1490, 536, 443) + "1680 f\n"
    )
    yield "reload", 0, (
        click(1130, 592, 289) + click(1210, 314, 249) + "1300 f\n"
        + click(1350, 294, 225) + "1730 f\n"
    )
    for cash in (999999, 1000000, 1000001):
        yield f"rival{cash}", 0, "1300 f\n1800 f\n2250 f\n"
    yield "weather", 2, "1400 f\n1750 f\n"
    yield "refuse", 1, click(5900, 320, 120, 2) + "6500 f\n"
    yield "contract", 1, (
        click(5900, 320, 120) + click(6400, 150, 452) + click(7000, 387, 164)
        + click(7800, 325, 210) + click(8750, 326, 211) + "9700 f\n"
        + click(9900, 340, 115) + click(10600, 150, 452) + "11500 f\n"
    )
    yield "leave", 2, click(3150, 315, 290) + "3750 f\n5100 f\n"
    yield "help", 2, (
        click(3150, 315, 255) + "3290 f\n" + click(3450, 315, 220)
        + click(3990, 318, 289) + "4300 f\n"
    )
    yield "attack", 3, (
        hold(7600, 288, 144) + hold(7800, 316, 217) + hold(8040, 410, 144)
        + "8230 f\n" + hold(8930, 311, 239) + hold(9140, 480, 208) + "9700 f\n"
    )
    yield "scroll", 0, (
        key(1120, 80) + key(1150, 77) + key(1180, 72) + key(1210, 75)
        + click(1320, 580, 165) + "1440 f\n"
    )
    yield "clock", 0, click(1150, 535, 290) + "2400 f\n9000 f\n"
    yield "offer", 1, (
        "5800 f\n" + click(5900, 320, 120) + "6240 f\n"
        + click(6400, 150, 452) + "6810 f\n"
    )
    yield "rescue", 2, (
        "3100 f\n" + click(3300, 331, 209) + "4100 f\n"
        + click(4210, 75, 82) + click(4320, 47, 397) + "4950 f\n"
    )
    yield "bridge", 3, (
        "7600 f\n" + hold(7620, 162, 122) + hold(7800, 312, 284)
        + "7960 f\n" + hold(8010, 225, 120) + hold(8180, 320, 312) + "8420 f\n"
    )
    yield "victory", 4, "2200 f\n3400 f\n4800 f\n"

    personnel = click(1150, 535, 262)
    finance = click(1150, 591, 231)
    office = click(1300, 200, 165) + click(1380, 115, 410)
    for action, y in (("hire", 220), ("raise", 252), ("dismiss", 284),
                      ("recruit", 316), ("delegate", 348)):
        events = personnel + click(1220, 305, y) + office + "1470 f\n"
        if action in ("raise", "dismiss"):
            events += (click(1480, 110, 96) + click(1540, 48, 398) + "1660 f\n"
                       + click(1720, 138, 338) + "1810 f\n")
        elif action == "recruit":
            events += click(1530, 316, 220) + "1650 f\n"
        yield action, 4, events

    for action, y in (("buy", 222), ("sell", 254)):
        yield action, 4, (
            finance + click(1220, 305, y) + office + click(1480, 230, 198)
            + click(1540, 228, 270) + "1600 f\n" + click(1620, 120, 389) + "1730 f\n"
        )
    for action, y in (("build", 286), ("close", 318)):
        yield action, 4, (
            finance + click(1220, 305, y) + click(1300, 225, 155) + "1380 f\n"
            + click(1420, 150, 455) + "1580 f\n"
        )
    yield "loan", 4, (
        finance + click(1220, 305, 350) + office + click(1480, 115, 410) + "1540 f\n"
        + click(1550, 591, 231) + click(1630, 305, 382) + click(1700, 200, 165)
        + click(1780, 115, 410) + click(1870, 215, 120) + "1960 f\n"
        + click(2010, 115, 400) + "2190 f\n"
    )
    for action, y in (("roster", 220), ("routes", 250)):
        yield action, 4, (
            click(1150, 590, 262) + click(1220, 315, 220) + click(1300, 312, y)
            + click(1380, 181, 165) + click(1460, 113, 410) + "1550 f\n"
        )
    for action, x, y in (("government", 408, 134), ("temple", 292, 357), ("village", 226, 155)):
        yield action, 4, (
            click(1150, 535, 231) + click(1220, 190, 165) + click(1290, 115, 410)
            + click(1450, x, y) + "1540 f\n" + click(1600, 149, 451) + click(1740, 85, 84)
            + click(1810, 80, 103) + "1870 f\n" + click(1880, 46, 390) + "2220 f\n"
        )
    for year in (1, 4, 48, 49):
        yield f"year{year}", 0, "1230 f\n" + click(1350, 220, 180) + "1900 f\n2350 f\n"
    yield "ranking-loss", 0, "1230 f\n" + click(1350, 220, 180) + "1900 f\n3100 f\n"
    yield "bankruptcy", 0, "1400 f\n2660 f\n"


def setup(run, name, slot):
    path = run / f"SAVE_{slot}"
    data = bytearray(path.read_bytes())
    if hashlib.sha256(data).hexdigest() != SLOTS[slot]:
        raise ValueError(f"Campaign needs the original SAVE_{slot} described in docs/port.md")
    if name.startswith("loyalty"):
        # Rival headquarters, first escort. The hiring check at 40E38Ah
        # compares 100 minus loyalty with 60 and 80.
        data[66 + 0x178 + 14] = int(name[7:])
    elif name.startswith("rival"):
        calendar(data, 1, 1, 31)
        # The rival has no loans or accrued wages here. February deducts
        # 100,000 before the comparison with one million at 40F9AAh.
        pack_into("<I", data, 68, int(name[5:]) + 100000)
    elif name == "weather":
        calendar(data, 2, 9, 14)
        # Three days of bad weather centered on a traveling escort.
        pack_into("<5H", data, 0x15CF2, 5, 56, 3, 0, 1)
    elif name.startswith("year"):
        calendar(data, int(name[4:]), 12, 31)
    elif name == "ranking-loss":
        calendar(data, 49, 12, 31)
        # Player headquarters is company three, 1,400 bytes per office.
        for offset in (0, 66 + 3 * 1400 + 6):
            pack_into("<H", data, offset, 10)
    elif name == "bankruptcy":
        calendar(data, 1, 1, 31)
        for offset in (12, 66 + 3 * 1400 + 2):
            pack_into("<i", data, offset, -100000)
        data[66 + 3 * 1400 + 13] = 1
    else:
        return
    path.write_bytes(data)


def save(t):
    """System, Save, second row, then right-click back to the map."""
    return (click(t, 592, 291) + click(t + 60, 314, 224)
            + click(t + 160, 300, 185) + click(t + 240, 300, 185, 2))


def progression(exe, game, work, portrait, expected):
    run = replay.directory(work, f"portrait{portrait}-")
    prepare(game, run)
    slot = run / "SAVE_1"
    slot.unlink(missing_ok=True)
    select = click(1100, 220 + portrait % 2 * 200, 149 + portrait // 2 * 200)
    replay.replay(exe, run, click(700, 315, 221) + select + save(1420) + "1820 q\n")
    company = (3, 0, 2, 1)[portrait]
    for stage in range(4):
        # Only change the date, clocks and reputation. Require the game
        # itself to advance to the next scenario and serialize a new world.
        data = bytearray(slot.read_bytes())
        scenario = company * 4 + stage
        if len(data) != 97957 or data[16] != scenario or data[26:30] != bytes(
                (scenario, 0, company, 0)):
            raise AssertionError(f"Expected company {company}, scenario {scenario}")
        calendar(data, 49, 12, 31)
        for offset in (0, 66 + company * 1400 + 6):
            pack_into("<H", data, offset, 100)
        slot.write_bytes(data)
        events = load(1) + click(1350, 220, 180) + "1950 f\n"
        if stage < 3:
            replay.replay(exe, run, events + save(2050) + "2500 q\n")
        else:
            log = replay.replay(exe, run, events + "2250 f\n5000 q\n", expected_exit=5)
            end = (2431, 3276, 3042, 2269)[portrait]
            if f"exit 5 tick {end}" not in log:
                raise AssertionError(log)
            frame(run, 2250, expected[f"portrait{portrait}-{stage}-2250"])
        frame(run, 1950, expected[f"portrait{portrait}-{stage}-1950"])


def check(exe, game, work):
    expected = dict(line.split() for line in Path(__file__).with_name("checkpoints.txt")
                    .read_text(encoding="ascii").splitlines())

    def exercise(case):
        name, slot, events = case
        run = replay.directory(work, name + "-")
        prepare(game, run)
        setup(run, name, slot)
        ticks = [int(line.split()[0]) for line in events.splitlines() if line.endswith(" f")]
        exit_tick = {"victory": 5068, "year49": 2431, "escape": 1401}.get(name)
        end = exit_tick or ticks[-1] + 12
        code = 5 if exit_tick else 0
        log = replay.replay(exe, run, load(slot) + events + f"{end+100 if code else end} q\n",
                            expected_exit=code, timeout=240 if name == "rounds" else 90)
        if f"exit {code} tick {end}" not in log:
            raise AssertionError(log)
        for tick in ticks:
            frame(run, tick, expected[f"{name}-{tick}"])

    # Queue the long fight first so short cases and the four campaign
    # chains can use the remaining workers while it runs.
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = [pool.submit(exercise, case) for case in cases()]
        runs += [pool.submit(progression, exe, game, work, i, expected) for i in range(4)]
        for run in runs:
            run.result()
    print("Verified management, combat, month and year changes and four campaigns")
