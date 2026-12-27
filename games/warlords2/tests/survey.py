"""Normal menu routes. Each replay starts from its own copy of the DOS files."""

import hashlib
from concurrent.futures import ThreadPoolExecutor

from common.replay import replay
from .smoke import click, digest, keys, play, prepare


def menu(t, x, y):
    # Hold the button as the pointer moves onto the menu item.
    return (f"{t-50} m {x} 8 0\n{t} m {x} 8 1\n"
            f"{t+125} m {x+10} {y} 1\n{t+245} m {x+10} {y} 0\n")


def clicks(*events):
    return "".join(click(*event) for event in events)


def choose(index):
    return clicks((6000, 140, 183), (7000, 133, 163 + index * 20),
                  (8000, 230, 380), (9000, 140, 400))


def campaigns():
    # Five regular campaigns. Wait for the first turn before opening the hero offer.
    for i, name in enumerate(("Tutoria", "Dragon", "Sorcery", "Erythea", "Hadesha", "Isladia")):
        if i:
            begin = click(6000, 134, 400) if i == 3 else choose(i)
            yield name, begin + click(24000, 510, 240) + click(150000, 310, 240), 157000, None
    yield "Tutoria", (choose(0) + clicks((20500, 350, 210), (24000, 290, 195),
                                         (45700, 330, 190), (51500, 320, 280))
                      + keys(53600, 17) + keys(54000, 3) + keys(54400, 28)
                      + clicks((56100, 516, 350), (58000, 325, 158), (59400, 532, 345))), \
        60600, "17bdc350f548c3c1"
    random = clicks((6000, 147, 316), (7070, 455, 226), (8500, 159, 402))
    save = menu(66000, 65, 115) + clicks((69200, 145, 143), (70200, 248, 230),
                                        (72100, 248, 230), (74500, 430, 268))
    load = menu(84000, 65, 133) + clicks((85500, 146, 142), (86500, 250, 230))
    yield "Random", random + save + load, 119000, "85348bfadd3c5f60"
    yield "Options", clicks((6000, 134, 400), (22000, 521, 157)), 23200, "866b915bdbcddc91"


def saves():
    # The DOS copy has eight named slots. Page down leaves slots 3..7 visible.
    for slot, expected in enumerate((
        "4f1e95d4ac800701", "796aabb2019fedca", "9c20047558729d0f", "9bae3ee896f2f4dc",
        "bf6fa711086acf24", "d8afafdc13c9deba", "83c49c167d8180e7", "6f2df343993f7e7c",
    )):
        page = click(6850, 166, 193) if slot >= 5 else ""
        row = slot - 3 if slot >= 5 else slot
        load = click(6000, 133, 266) + page + click(7700, 144, 81 + row * 20) + click(8700, 252, 228)
        events = load + click(23000, 261, 216) + menu(24500, 382, 26)
        if slot == 1:
            events += click(81000, 260, 220) + click(87600, 347, 255)
        elif slot >= 2:
            # Advance through the next turn notices and watch the AI battles.
            for t in (54000, 86000, 118000):
                events += clicks((t + 1000, 282, 198), (t + 3000, 300, 207), (t + 5000, 432, 270))
                events += menu(t + 8000, 382, 26)
        checkpoint = {0: 72700, 1: 93000}.get(slot, 135000)
        yield f"save{slot}", events, checkpoint, expected


def actions():
    # The last human can resign and let the computer factions keep fighting.
    for name, choice, notices, checkpoint, expected in (
        ("Peaceful retirement", 217, 5, 212000, "2ccbc68896028af6"),
        ("Destructive retirement", 240, 3, 212000, "f6bfd9a54fc62179"),
    ):
        events = menu(21000, 110, 97) + click(23300, 315, choice)
        events += "".join(click(26000 + i * 1800, 275, 211) for i in range(notices))
        if notices == 3:
            events += click(33400, 528, 345)
        events += menu(35500, 382, 26)
        events += "".join(click(38000 + i * 2400, 300, 213) for i in range(9))
        yield name, events, checkpoint, expected
    # Hold Alt while pressing E to hand the turn to the computer.
    yield "End turn", ("21000 k 0 0 56\n21100 k 0 0 18\n21150 k 0 0 146\n"
                       "21250 k 0 0 184\n"), 25800, "8898242f5455fa6f"
    # Each report has a different selector in the original DOS menu.
    for name, x, y, expected in (
        ("Levels", 210, 60, "3085b75457bd6996"),
        ("Recruitment", 260, 57, "6967d4cbcc7bd908"),
        ("Vectoring", 260, 109, "3e79eb5d5d536cdd"),
        ("Events", 325, 44, "10d1e62609e115bd"),
        ("Victory", 325, 95, "c8bc02b9437a13b9"),
    ):
        yield name, menu(21000, x, y), 23900, expected
    yield "Context help", click(21000, 423, 439, 2), 23900, "223c2cc0014ae243"
    yield "Switch map", (menu(20500, 64, 91) + click(21800, 148, 146)
                         + click(22900, 254, 230)), 38700, "db6eeb58e71f07a8"
    yield "New game", menu(21000, 59, 62) + click(22900, 434, 269), 23900, "3ef64e15cd9016a7"
    yield "Disband", (click(20100, 199, 207) + menu(21800, 110, 60)
                      + click(25300, 429, 269)), 27300, "5b7b64c19044801a"
    yield "Defense", (menu(21000, 260, 58) + click(22500, 361, 342)
                      + click(25200, 435, 337)), 26900, "1e2a956cbbdfb719"
    yield "Move and cycle armies", clicks((20000, 193, 220), (20900, 163, 201),
                                           (21800, 163, 201), (23700, 450, 377)), 24500, "7dd351f8951be2f0"
    yield "Diplomacy", clicks((20000, 590, 440), (21000, 128, 392)), 22400, "59cb1923d84702d8"
    yield "Reports", menu(21000, 156, 26) + clicks((23000, 379, 103), (24800, 423, 105),
                                                  (26600, 470, 105), (28400, 516, 105)), \
        29300, "897c88be6c1522ee"
    yield "History", menu(21000, 326, 58), 22600, "a6f54f4393c5558c"
    yield "About", menu(21000, 18, 26), 22500, "f30e50cf633fa7cf"
    yield "Shortcuts", menu(21000, 62, 43), 22500, "0029393367c11b3e"
    yield "Map", menu(21000, 256, 138), 24300, "28cb7417f835a3f6"
    yield "Quests", menu(21000, 155, 129), 23600, "208509d53bd72fc7"
    yield "Load from map", menu(21000, 61, 90), 22500, "60abbe0602a4ccbf"
    yield "Messages", menu(21000, 260, 45), 22800, "d0b809982ebefbf9"
    for name, x, y, tx, ty, expected in (
        ("Stack order", 110, 9, 115, 30, "a900e3c49175d620"),
        ("Hero", 210, 8, 210, 29, "e8c0dc559b788c4f"),
        ("Forces", 260, 9, 280, 27, "80914d3ae886ee9b"),
        ("Settings", 65, 9, 79, 26, "cab4aa1bea16a67c"),
    ):
        yield name, click(21000, x, y) + click(22400, tx, ty), 23400, expected


def check(exe, game, work, first_map):
    run = prepare(game, work)
    trace = replay(exe, run, "5400 f 0 0 5400\n")
    assert "prelude PCM " in trace and "prelude PCM 0 " not in trace
    assert "frame 5400 module 0" in trace

    # Slot 2 has just two surviving sides. Retire from the Orders menu
    # and advance the last player notice to reach the original ending.
    end = clicks((6000, 133, 266), (7700, 144, 121), (8700, 252, 228), (23000, 261, 216))
    end += menu(25500, 110, 97) + click(28100, 308, 239)
    end += "".join(click(30000 + 1900 * i, 290, 214) for i in range(5))
    end += menu(43000, 380, 26)
    end += "".join(click(46000 + 2200 * i, 300, 213) for i in range(5))
    end += click(75000, 473, 412) + click(83000, 480, 401)
    run = prepare(game, work)
    trace = play(exe, run, end, 73000, 86700)
    assert "rb pics/resignye.pck" in trace and digest(run, 73000).startswith("8bd8a6d41cb0bc2f")
    assert digest(run, 86700).startswith("258cc54327b43afd")

    def verify(case):
        name, events, t, expected = case
        run = prepare(game, work)
        trace = play(exe, run, events, t)
        if name == "Context help":
            assert "rb help/warlord2.hlp" in trace
        if name == "Switch map":
            assert "rb+ save/save3.dat" in trace
        if name.startswith("save"):
            assert f"rb+ save/{name}.dat " in trace
        elif name == "Random":
            assert "wb+ save/rmaptemp.dat" in trace
            assert "wb+ save/rmap3.dat" in trace and "rb+ save/rmap3.dat" in trace
            checksum = hashlib.sha256((run / "SAVE/RMAP3.DAT").read_bytes()).hexdigest()
            assert checksum == "432e51a036dda0822025ba0d505134a68d4a979d3ea82e2f1f3e8d2f29d20f14"
        elif not expected:
            assert f"rb {name.lower()}/" in trace and "rb sound/turn.8sn " in trace
            assert "rb pics/mhero.pck " in trace
        actual = digest(run, t)[:16]
        print(f"{name} {actual} {run.name}", flush=True)
        if expected:
            assert actual == expected, (name, expected, actual, run)

    production = clicks((6000, 135, 263), (7100, 166, 194), (8100, 140, 160), (9000, 253, 230),
                        (23800, 266, 226), (25000, 196, 203), (27000, 135, 195),
                        (28400, 135, 195), (30500, 424, 260))
    cases = [*campaigns(), *saves(), ("Production", production, 32300, "773088d2381b608d")]
    cases.extend((name, first_map + events, t, expected) for name, events, t, expected in actions())
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(verify, cases))
