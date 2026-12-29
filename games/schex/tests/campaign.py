"""Longer campaign routes, prepared checkpoints and presentation requests."""

import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from common import replay
from common.dos import checked_file
from ..generate import package_assets
from .smoke import frame
from .controls import SAVES, START, click, load, system


@dataclass(frozen=True)
class Case:
    name: str
    events: str
    tracks: tuple
    markers: tuple = ()
    funds: int | None = None
    chapter: int | None = None
    counters: tuple = ()
    support: int | None = None


def change_sum(lines, line, delta):
    old = int(lines[line][-6:-2], 16)
    lines[line] = lines[line][:-6] + f"{(old + delta) & 65535:04X}\r\n".encode()


def deploy(lines, slot, x, y):
    fleet = 287 + slot
    row = lines[fleet]
    old_x, old_y = int(row[3:7]), int(row[8:12])
    lines[fleet] = f"00[{x:04d}:{y:04d}]".encode() + row[13:]
    change_sum(lines, 367, x + y - old_x - old_y)


def restore_capital(lines):
    # Give country 2 one system again, with a minimal planetary defense,
    # and put the player's first fleet one step from the capital.
    lines[71] = lines[71].replace(b"[-1]", b"[08]")
    change_sum(lines, 89, 9)
    lines[141] = lines[141].replace(b"[00]", b"[02]")
    change_sum(lines, 197, 2)
    previous = sum(map(int, re.findall(rb"\d+", lines[207])))
    lines[207] = b"[0001:00]" * 6 + b"\r\n"
    change_sum(lines, 263, 6 - previous)
    deploy(lines, 0, 17, 56)


def last_system(lines, support):
    # Chapter 4, flag 8 set, flag 16 requests the encounter. Once flags
    # 14 and 18 are set the game evaluates the final assault instead.
    flags = b"DC8080" if support is None else b"DC82A0"
    lines[62] = flags + lines[62][6:]
    lines[63] = b"[04]" + lines[63][4:-6] + b"[02]\r\n"
    lines[64] = b"[01]" + lines[64][4:]
    change_sum(lines, 66, sum(bytes.fromhex(flags.decode())[1:]) + 2 + 2 + 1 - 0x27)
    # Activate system 63 as country 18's capital. The two countries are
    # at war, the attacker has researched special ships and the target is inert.
    lines[87] = lines[87].replace(b"[-1]", b"[63]")
    lines[69] = lines[69].replace(b"1020/4500", b"4500/4500")
    change_sum(lines, 89, 64 + 4500 - 1020)
    lines[91] = lines[91][:68] + b"[03]" + lines[91][72:]
    change_sum(lines, 111, 3)
    lines[196] = lines[196].replace(b"[-001:-001]", b"[0028:0032]")
    change_sum(lines, 197, 28 + 32 + 2)
    lines[262] = b"[0000:04]" * 6 + b"\r\n"
    change_sum(lines, 263, -6 * 900)
    # MAIN 4465:003C counts type 17 only in the two flanking fleets.
    for slot, (x, y) in enumerate(((27, 32), (28, 30), (28, 36))):
        deploy(lines, slot, x, y)
        row = 369 + slot
        old = sum(map(int, re.findall(rb"\d+", lines[row])))
        first = 399 if slot == 2 and support == 3199 else 400
        lines[row] = f"00[17:{first:04d}]".encode() + b"[17:0400]" * 3 + b"\r\n"
        change_sum(lines, 449, 4 * 17 + first + 1200 - old)


def checkpoint(game, run, case):
    """Keep the game's fixed widths, line endings and per-section sums."""
    if case.name in ("capital", "encounter", "shortfall", "victory"):
        name = "SCHWA05.SAV"
        lines = checked_file(game, name, SAVES).splitlines(keepends=True)
        if case.name == "capital":
            restore_capital(lines)
        else:
            last_system(lines, case.support)
    elif case.funds is not None:
        name = "SCHWA01.SAV"
        lines = checked_file(game, name, SAVES).splitlines(keepends=True)
        assert b"[004163]" in lines[69]
        lines[69] = lines[69].replace(b"[004163]", f"[{case.funds:06d}]".encode())
        change_sum(lines, 89, case.funds - 4163)
    elif case.chapter is not None:
        name = "SCHWA04.SAV"
        lines = checked_file(game, name, SAVES).splitlines(keepends=True)
        assert lines[63].startswith(b"[02]")
        lines[63] = f"[{case.chapter:02X}]".encode() + lines[63][4:]
        delta = case.chapter - 2
        if case.counters:
            # Flag 8 records the first chapter-four presentation. The next
            # row of counters advances the corresponding narrative events.
            assert lines[62].startswith(b"DC00") and lines[64].startswith(b"[1F][00][00][00]")
            lines[62] = b"DC80" + lines[62][4:]
            values = b"".join(f"[{v:02X}]".encode() for v in case.counters)
            lines[64] = values + lines[64][len(values):]
            delta += 0x80 + sum(case.counters) - 0x1F
        change_sum(lines, 66, delta)
    else:
        for name in SAVES:
            (run / name).write_bytes(checked_file(game, name, SAVES))
        return
    (run / name).write_bytes(b"".join(lines))


def advance(t, count, x=260, y=190, interval=900):
    return "".join(click(t + i * interval, x, y) for i in range(count))


def command(row, points, start=35000, step=1550):
    events = load(1) + click(32600, 411, 179, 2) + click(33800, 415, 62 + 20 * row)
    for i, point in enumerate(points):
        x, y = point if isinstance(point, tuple) else (411, point)
        events += click(start + i * step, x, y)
    return events


def orders():
    for name, row, points in (
        ("research", 0, [82, 62, 82]),
        ("sell", 0, [102, 62, (383, 88), (448, 96), (270, 213)]),
        ("counsel", 1, [62, 62, 82, (260, 234), (260, 140)]),
        ("war", 2, [82, 122, (264, 194), (266, 154), (260, 180)]),
        ("aid", 2, [82, 142, (384, 88), (448, 97), (260, 191)]),
        ("transfer", 3, [62, 122, 62, 82, (265, 191)]),
        ("trade", 4, [62, 102, 63, 81, (266, 194)]),
        ("technology", 5, [101, 63, 82, 101, (260, 195)]),
    ):
        yield Case(name, command(row, points), (6,))
    yield Case("options", load(1) + system(32600) + click(35200, 412, 101)
               + click(38000, 410, 105) + click(40500, 400, 123) + click(43000, 402, 61), (6,))

    for price, row, prefix, points in (
        (6, 0, "cash", [(410, 62), (385, 89), (448, 97), (261, 213)]),
        (5560, 2, "pact", [(422, 82), (416, 62), (263, 193), (348, 251), (264, 187)]),
    ):
        actions = command(row, [(414, 62)])
        actions += "".join(click(37500 + i * 1700, *p) for i, p in enumerate(points))
        for money in (price - 1, price, price + 1):
            yield Case(f"{prefix}{money}", actions, (6,), funds=money)


def turn(slot):
    return load(slot) + click(32900, 360, 376) + click(34100, 393, 51)


def battles():
    # Two fleet encounters in one month. Confirm each line-up and formation.
    first = turn(1) + advance(57500, 19, 146, 270, 1000) + click(80000, 539, 216)
    yield Case("bnext", first + advance(85500, 43, 146, 270, 1040)
               + click(132000, 539, 216) + advance(136000, 86, 146, 270, 1130),
               (16, 10), ("frame 235000 module 8", "exit 9 4c00"))
    second = turn(5) + advance(57500, 19, 146, 270, 1000) + click(80000, 539, 216)
    yield Case("second", second + advance(85500, 95, 146, 270, 1040)
               + click(189000, 310, 220, 2) + click(190000, 310, 220, 2)
               + click(191000, 360, 376) + click(192200, 393, 51), (17, 10))

    # The April 4000 defense offers separate automatic and manual orders.
    defense = turn(4) + advance(62000, 16, 151, 277, 1100)
    yield Case("manual", defense + click(80500, 466, 137) + click(81800, 466, 158)
               + click(83200, 462, 215) + click(92000, 178, 161, 2) + click(95000, 143, 270),
               (17,), ("frame 98000 module 9",))
    automatic = defense + click(80500, 462, 215)
    yield Case("battle4", automatic + advance(85000, 94, 143, 270, 1090),
               (17,), ("exit 9 4c00", "frame 190000 module 8"))
    for chapter in (1, 3, 4):
        track = {1: (12,), 3: (), 4: (11,)}[chapter]
        yield Case(f"chapter{chapter}", automatic + advance(85000, 103, 143, 270, 1090),
                   (17,) + track, ("exit 9 4c00",), chapter=chapter)

    for scene, counters, track in ((3, (3,), 7), (5, (1, 1), 15), (6, (1, 0, 3, 1, 2), 15)):
        yield Case(f"scene{scene}", automatic + advance(85000, 125, 143, 270, 1090),
                   (track,), (f"exit 8 4c0{scene}", f"exec INTER.EXE  /a /t {scene} "),
                   chapter=4, counters=counters)

    # Slot 5, same fleet menu and attack confirmation in both systems.
    attack = (load(5) + click(32600, 410, 170, 2) + click(34000, 412, 121)
              + click(36000, 411, 62) + click(38000, 411, 82) + click(42000, 273, 155)
              + click(43500, 235, 142) + click(45500, 261, 154))
    yield Case("capital", attack + advance(54000, 12, 315, 244, 980)
               + click(70000, 617, 216) + click(76000, 147, 152)
               + advance(82500, 97, 215, 251, 1150), (17, 9),
               ("exit 8 4c02", "exit 10 4c00", "frame 250000 module 8"))
    yield Case("encounter", attack + advance(47500, 16), (8,),
               ("exit 8 4c07", "exit 10 4c00", "frame 165000 module 8"))
    yield Case("shortfall", attack + advance(47500, 5), (6,),
               ("frame 51800 module 8",), support=3199)
    yield Case("victory", attack + advance(47500, 16) + "555000 f 0 0 555000\n", (18,),
               ("exit 8 4c4f", "exit 11 4c00", "exit 4 4c00"), support=3200)


def cases():
    yield Case("longopen", click(575000, 310, 170) + click(580000, 315, 180, 2),
               (2, 3), ("exit 7 4c00", "frame 593000 module 8"))
    new = START + click(23000, 410, 82) + advance(26000, 55)
    new += click(79000, 360, 376) + click(80300, 393, 51)
    yield Case("startturn", new + advance(103000, 47), (4,))
    yield Case("newturn", new + advance(83500, 54) + click(138000, 360, 376)
               + click(139400, 393, 51) + advance(142000, 49), (4, 17))
    yield from battles()
    yield from orders()


def check(exe, game, work):
    expected = {}
    for line in Path(__file__).with_name("frames.txt").read_text(encoding="ascii").splitlines():
        name, timestamp, digest = line.split()
        expected.setdefault(name, {})[int(timestamp)] = digest

    def play(case):
        run = replay.directory(work, f"{case.name}-")
        package_assets(game, run)
        checkpoint(game, run, case)
        inputs = case.events.splitlines()
        inputs.extend(f"{ms} f 0 0 {ms}" for ms in expected[case.name])
        events = "\n".join(sorted(inputs, key=lambda s: int(s.split()[0]))) + "\n"
        trace = replay.replay(exe, run, events, timeout=360)
        if case.name == "shortfall":
            assert "exec ED.EXE" not in trace
        if case.name in ("chapter1", "chapter4", "scene3", "scene5", "scene6"):
            assert "exit 10 4c00" in trace, case.name
        for item in (*case.markers, *(f"CD play {t} " for t in case.tracks)):
            assert item in trace, (case.name, item, trace[-500:])
        for ms, digest in expected[case.name].items():
            frame(run, ms, digest)

    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(play, cases()))
