"""Menu, strategic and tactical replays starting in fresh native processes."""

import hashlib
import struct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import replay

from . import scenarios, smoke


def clicks(points, start=16000, interval=1400):
    return [(start + i * interval, x, y) for i, (x, y) in enumerate(points)]


# Expedition from Xiapi to Beihai with Liu Bei, Guan Yu and Mi Fang.
WAR = clicks([
    (556, 164), (322, 310), (260, 265), (260, 286), (260, 307), (576, 197),
    (330, 237), (436, 280),
])
DEPLOY = clicks([
    (540, 562), (180, 545), (217, 545), (225, 580), (210, 575), (570, 573),
], 38000, 1350)
BATTLE = WAR + DEPLOY + [(59000, 528, 568)]
FIELD_MENU = BATTLE + [(61500, 396, 294), (63100, 390, 257), (64200, 700, 210)]
HOME = clicks([(737, 303), (345, 330), (580, 260)])


def calendar():
    # Decline the visiting officer, dismiss notices and end three more turns.
    yield (16000, 738, 166)
    yield (17400, 701, 164)
    for t in (31000, 34000, *range(38000, 96000, 3000)):
        yield (t, 700, 189)
    for start in (99000, 185000, 271000):
        yield (start, 734, 165)
        yield (start + 1550, 705, 162)
        for t in range(start + 8000, start + 83000, 3000):
            yield (t, 701, 188)


def check(exe, game, work, load, saved):
    hashes = {}
    for line in Path(__file__).with_suffix(".sha256").read_text().splitlines():
        case, t, digest = line.split()
        hashes.setdefault(case, {})[int(t)] = digest

    def play_case(case):
        name, moves, campaign, gold, opening, held, expected = case
        folder = replay.directory(work, name + "-")
        smoke.stage(game, folder)
        if campaign:
            data = bytearray(saved)
            if held is not None:
                slot = slice(44346, 88680)
                data[slot] = scenarios.realm(data[slot], held)
            if gold is not None:
                # Treasury in the ruler record for Liu Bei in this scenario.
                offset = 12 + 44334 + 0xFA6
                assert struct.unpack_from("<I", data, offset)[0] == 6100
                struct.pack_into("<I", data, offset, gold)
            (folder / "SAVEDATA.S5P").write_bytes(data)
        trace = smoke.play(exe, folder, (load if campaign else []) + moves, expected,
                           keys=() if opening else (500,))
        assert "failed" not in trace and "rb MUSIC.S5" in trace, trace
        for t, digest in expected.items():
            actual = hashlib.sha256((folder / f"frame{t}.raw").read_bytes()).hexdigest()
            assert actual == digest, (name, t, actual)
        if name == "book":
            assert "rb+ NIDATA.S5" in trace
            items = (folder / "NIDATA.S5").read_bytes()
            assert items[750:755] == bytes((2, 0x82, 0xC0, 0x82, 0xC1))  # AB
        if name == "quit":
            for text in ("exit 7 4c01", "vector 08=f000:0008", "vector 2f=f000:002f", "exit 0 "):
                assert text in trace, trace
        if held == 46:
            assert "load 8" not in trace
        if held == 47:
            for text in ("rb+ ENDDATA.S5", "exit 7 4c00", "load 8", "rb ENDDATA.S5",
                         "rb ENDSCR.S5", "exit 8 4c00", "exit 0 "):
                assert text in trace, trace
        print(f"Verified {name}", flush=True)

    cases = []

    def run(name, moves, *, campaign=True, gold=None, opening=False, held=None):
        cases.append((name, moves, campaign, gold, opening, held, hashes.pop(name)))

    run("intro", [], campaign=False, opening=True)
    run("home", HOME)
    for gold in (99, 100, 101):
        run(f"gold{gold}", HOME[:1] if gold == 99 else HOME + [(20200, 400, 346)],
            gold=gold)
    # Commerce, tour, transport, sabotage, troop distribution and diplomacy.
    run("merchant", clicks([(525, 303), (407, 124), (410, 290), (329, 315), (329, 315),
                            (342, 341), (342, 341), (440, 315), (332, 238), (435, 320),
                            (440, 305), (412, 287)]))
    run("tour", clicks([(525, 303), (444, 124), (350, 333), (350, 333), (350, 311),
                        (433, 322), (400, 290)]))
    run("carry", clicks([(720, 240), (450, 124), (350, 333), (350, 333), (350, 311),
                         (350, 311), (435, 323), (320, 330), (320, 330)]))
    run("sabotage", clicks([(528, 270), (445, 124), (300, 110), (300, 110), (375, 335),
                            (375, 335), (436, 323), (400, 310)]))
    run("distribution", clicks([(587, 164), (443, 124), (350, 333), (350, 333), (350, 311),
                                (350, 311), (454, 326), (418, 246), (333, 237), (544, 219)]))
    run("gift", clicks([(529, 237), (443, 124), (300, 224), (300, 224), (339, 352),
                        (339, 352), (440, 324), (420, 315)] + [(400, 325)] * 4 + [(398, 340)] * 18))
    run("exchange", clicks([(535, 235), (410, 120), (250, 176), (250, 176), (358, 331),
                            (358, 331), (439, 320), (329, 310), (329, 310), (433, 322),
                            (316, 331), (316, 331), (434, 310)]))
    run("treason", clicks([(530, 270), (475, 124), (310, 147), (310, 147),
                           (355, 332), (355, 332), (438, 320)]))

    # Power Up Kit editors, each starting from a fresh copy of the second slot.
    edit = [(700, 165), (440, 121)]
    run("ruler_change", clicks(edit + [(400, 280), (288, 154), (300, 180), (300, 180),
                                      (333, 257), (450, 250), (330, 238)]))
    run("city_change", clicks(edit + [(400, 301), (300, 330), (300, 330), (332, 239),
                                     (506, 231), (332, 239), (544, 174)]))
    run("officer_change", clicks(edit + [(400, 322), (300, 330), (300, 330), (333, 239),
                                        (214, 356), (214, 356), (554, 171)]))
    run("training", clicks([(727, 240), (409, 124), (360, 330), (580, 260),
                            (350, 315), (350, 315)]))
    run("map", clicks([(655, 165), (345, 122), (456, 287)]))
    run("search_xiapi", clicks([(735, 267), (345, 124), (330, 330), (330, 330), (430, 317)]))
    run("search_xuzhou", clicks([(735, 275), (344, 119), (356, 349), (356, 349), (434, 321)]))
    run("appointment", clicks([(586, 164), (345, 124), (330, 311), (330, 311)]))
    run("plot", clicks([(530, 273), (350, 124), (182, 115), (182, 115),
                        (380, 336), (380, 336), (444, 302), (406, 296)]))
    run("deal", clicks([(533, 236), (345, 124), (207, 229), (207, 229),
                        (353, 239), (355, 240), (420, 242), (360, 320), (360, 320)]))
    run("enlist", clicks([(735, 267), (380, 124), (330, 330), (330, 330), (354, 336)]) + [
        (23000, 334, 404), (24200, 505, 243), (25500, 428, 307),
        (27700, 435, 290), (32000, 390, 280),
    ])
    run("recruit", [(16000, 734, 165), (17400, 719, 166), (31700, 700, 166)] +
        [(t, 405, 305) for t in (35400, 39000, 43000, 47000, 51000, 55000, 59000)])
    run("year", list(calendar()))
    run("move", BATTLE + [(61300, 364, 294), (63000, 364, 294), (65000, 528, 540)])
    run("delegate", FIELD_MENU + [(69500, 392, 301), (72000, 400, 264), (74500, 400, 264)])
    run("retreat", FIELD_MENU + [(69500, 392, 324), (72000, 400, 286), (75000, 400, 286)])
    run("quit", clicks([(700, 164), (475, 124), (400, 282),
                                (400, 282), (400, 310), (401, 300)]))
    run("other", [(6500, 400, 250), (8000, 390, 199), (9700, 518, 148),
                  (11000, 650, 106), (12300, 478, 207), (13500, 505, 204)], campaign=False)
    for name, y in (("destiny", 338), ("campaign", 378)):
        run(name, [(6500, 400, 250), (7900, 400, y), (9600, 520, 145), (10900, 650, 105),
                   (12200, 475, 210), (13600, 500, 200)], campaign=False)
    # Create a book called AB, select its skills and icon, then right-click
    # back to the registration menu and save the new treasure.
    run("book", [
        (6500, 400, 336), (8000, 465, 286), (9350, 400, 260), (10900, 292, 265),
        (12300, 511, 245), (13700, 536, 245), (15100, 599, 127), (16400, 286, 320),
        (17600, 263, 267), (18900, 302, 268), (20300, 503, 230), (21600, 495, 350),
        (22800, 313, 319), (24100, 492, 242), (25500, 485, 241), (28000, 406, 313, 2),
        (29700, 406, 313, 2), (31800, 405, 312), (33500, 400, 314),
    ], campaign=False)
    run("custom_officer", [(6500, 400, 294), (8100, 465, 286), (9100, 503, 244), (10100, 594, 129),
                    (11600, 422, 282), (12700, 360, 282), (13800, 328, 235),
                    (15800, 350, 302), (17300, 402, 304), (20000, 471, 243),
                    (21200, 530, 220), (22400, 469, 292), (25000, 525, 220)], campaign=False)
    duel = [(6500, 400, 314)]
    run("watch", duel + [(8000, 400, 262), (9500, 341, 112), (10800, 345, 132),
                         (12100, 480, 45), (13500, 480, 47)], campaign=False)
    run("group", duel + [(8000, 400, 302), (9500, 341, 112), (10800, 345, 132),
                         (12100, 345, 154)], campaign=False)
    run("auto", duel + [(8000, 400, 282), (9300, 400, 287), (10700, 514, 188),
                        (12200, 439, 189), (14000, 462, 189), (15600, 554, 185),
                        (17200, 542, 190), (20000, 566, 129), (22000, 535, 134)], campaign=False)
    turn = clicks([(734, 165), (706, 165)])
    run("realm46", turn, held=46)
    run("realm47", turn + [(27500, 400, 309), (570000, 400, 300)], held=47)
    assert not hashes, list(hashes)
    # Each process has its own saves, scratch space and coverage file.
    cases.sort(key=lambda case: max(case[-1]), reverse=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(play_case, cases))
