"""Career, match and club management replays. All processes launch through the logo."""

from concurrent.futures import ThreadPoolExecutor

from common import replay
from common.replay import directory
from ..generate import package_assets
from .smoke import LOAD, NAME, TAKE, check as smoke, play


def check(exe, game, work):
    run = smoke(exe, game, work)
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(scenario, exe, game, work, run, name, *case)
                for name, case in sorted(CASES.items(), key=lambda item: item[0] != "weeks")]
        for job in jobs:
            job.result()


def scenario(exe, game, work, source, name, actions, frames):
    run = directory(work, name + "-")
    package_assets(game, run)
    if actions[:len(LOAD)] == LOAD:
        slot = "GAMESAVE/FC96SAVE.A"
        data = bytearray((source / slot).read_bytes())
        if name == "renewal":
            # Last completed round (zero based) followed by the division.
            # The slot caption is separate from the calendar in 4515:03A8.
            assert data[63:67] == bytes.fromhex("ff ff 04 00")
            data[63:65] = (20).to_bytes(2, "little")
            data[10:12], data[14:16] = b"11", b"10"
        (run / slot).write_bytes(data)
    trace = play(exe, run, actions, frames)
    if name == "match":
        assert "PCM 100000 33960" in trace
    elif name == "weeks":
        assert "PCM 0 peak " in trace
        spring(exe, run)


def rounds(start, count):
    events = []
    for t in range(start, start + 90000 * count, 90000):
        events.extend([(t, 379, 307), (t + 1500, 382, 242)])
        events.extend((t + delay, 1) for delay in (24000, 33000, 45000, 55000, 65000, 74000, 80500))
    return events


def spring(exe, run):
    # Read the April save in independent launches. The transfer market and
    # scorers now contain entries that were absent in the opening week.
    slot = run / "GAMESAVE/FC96SAVE.B"
    assert slot.read_bytes()[4:18] == "1996年04月28日".encode("gbk")
    load = LOAD[:-1] + [(14600, 80), (15100, 28)]
    play(exe, run, load + [
        (17900, 230, 308), (20100, 350, 46, 2), (21900, 552, 397), (23500, 28),
    ], {16600: "d09588a4707a78b5", 23200: "165b8b9c2daeecde", 24700: "729a2852531ebd01"})
    play(exe, run, load + [
        (17900, 379, 375), (21100, 234, 29), (23000, 164, 429), (25000, 149, 33),
        (26500, 130, 139), (28500, 1), (30000, 507, 31), (31500, 300, 380),
    ], {22400: "dd8ed1cff4d64d7a", 27900: "cc91e4f48218f59a", 33500: "7d0ec24b7aba3fa9"})
    if replay.coverage_dir is None:
        return
    # Keep the longer campaign in the coverage survey.
    play(exe, run, load + rounds(19000, 6) + [
        (559000, 375, 442), (560500, 218, 310), (562000, 80), (562500, 80),
        (564000, 28), (566000, 1),
    ], {
        105000: "0f1dcf5b39b5045d",
        285000: "901f4dda47d4fc3e",
        555000: "de078cda827b1356",
        568000: "d0b2c3dce1c283f4",
    })
    slot = run / "GAMESAVE/FC96SAVE.C"
    assert slot.read_bytes()[4:18] == "1996年06月09日".encode("gbk")
    load = LOAD[:-1] + [(14300, 80), (14800, 80), (15400, 28)]
    play(exe, run, load + SETTINGS + rounds(24000, 9), {
        16600: "72abbefb6e79d8ff",
        110000: "a74f16b3d3c14cd6",
        290000: "8579cc387255e44d",
        650000: "9d495f45f03d4961",
        740000: "e290201484f19729",
        830000: "1fe07f2999377b7a",
    })


SETTINGS = [(17200, 372, 437), (18500, 222, 201), (19500, 305, 204), (20500, 400, 204), (22000, 1)]
MATCH = LOAD + [(17200, 380, 305), (18500, 381, 242),
                (49200, 1), (62800, 1), (78500, 1), (91000, 1)]

CASES = {
    # A final fixture, league awards, contract inspection and pay rise.
    "renewal": (LOAD + SETTINGS + [
        (23500, 381, 307), (24700, 373, 241), (49000, 1), (55000, 1), (61000, 1),
        (68000, 1), (75000, 1), (85000, 1), (94000, 380, 310), (96400, 378, 240),
        (99700, 28), (103000, 28), (107000, 28), (111000, 1), (119000, 300, 422),
        (125000, 170, 330), (128000, 1), (130000, 472, 350), (131500, 474, 268),
        (133500, 168, 355),
    ], {
        16800: "abf69a6a90821d4d",
        91000: "56e9116844b9bb89",
        118000: "6117a2f8fa49f466",
        124000: "428e407971e4241b",
        127000: "109a2ff11a5a0db2",
        135000: "d4343fc073e23139",
    }),
    # Select a replacement during the injury stoppage and resume the match.
    "substitute": (MATCH[:6] + [
        (49100, 107, 103, 2), (51200, 103, 104, 2), (53500, 1),
    ], {50400: "df74784a95c94a74", 54800: "2692e7ede49223f9"}),
    "match": (MATCH, {
        35000: "e9b3757305aa4a3a",
        48000: "c3dffa7234f40536",
        90000: "8e44c435d345f70a",
        103000: "5472e3987ff87d79",
    }),
    # Let the credits run to the menu without skipping TITLE.
    "title": ([], {
        83000: "57a12c30b0ce24ed",
        112000: "5bc8f5652cb9c995",
    }),
    # Sign an advertiser, borrow funds and order extra seating.
    "seats": (LOAD + [
        (17200, 230, 241), (18400, 142, 322, 2), (19900, 28), (21300, 241, 122),
        (23300, 565, 146), (24100, 540, 146), (25000, 542, 200), (25900, 540, 200),
        (27600, 525, 359), (29700, 335, 125), (31200, 562, 210), (33100, 522, 275),
        (35900, 521, 314),
    ], {
        19600: "c31bb60c0a5a21ad",
        22700: "51e3b0c735a0f1e3",
        37800: "b12f4a12716e74bf",
    }),
    # Spend the same loan on a stadium upgrade.
    "grade": (LOAD + [
        (17200, 230, 241), (18400, 142, 322, 2), (19900, 28), (21300, 241, 122),
        (23300, 565, 146), (24100, 540, 146), (25000, 542, 200), (25900, 540, 200),
        (27600, 525, 359), (29700, 292, 125), (31200, 562, 210), (33100, 522, 275),
        (35900, 521, 314),
    ], {
        37800: "d983f9569b2cbb57",
    }),
    # Attempt construction with insufficient funds.
    "shortfall": (LOAD + [
        (17200, 230, 241), (18400, 142, 322, 2), (19900, 28), (21300, 241, 122),
        (23300, 545, 147), (24000, 539, 196), (24800, 608, 304), (25600, 521, 360), (27500, 28),
        (28000, 290, 125), (30500, 565, 209), (32400, 28), (34600, 333, 125), (37000, 564, 213),
        (38900, 28), (41100, 350, 50),
    ], {
        31800: "b2362352d4a48ff9",
    }),
    # Inspect the keeper, praise him, list and withdraw a player, then open rename.
    "swaps": (LOAD + [
        (17200, 227, 306), (18800, 224, 48), (20600, 1), (21800, 225, 106), (23800, 538, 100),
        (25000, 1), (25800, 1), (26800, 111, 82, 2), (29200, 349, 45, 2), (31100, 28),
        (33400, 228, 171),
    ], {
        20300: "86adeae4e10ccebd",
        23100: "e004de353fcb2ec4",
        28200: "e30ca22fa65b7d85",
        35000: "5b1ccf78d1850cb6",
    }),
    # Attempt a bonus and put the keeper on the market.
    "award": (LOAD + [
        (17200, 227, 306), (18800, 224, 48), (20600, 1), (21800, 225, 106), (23800, 539, 188),
        (26000, 28), (28400, 601, 66), (29900, 105, 61, 2), (32000, 28), (34800, 299, 43, 2),
    ], {
        25000: "d1eadd50fec508a9",
        31200: "35d05efea15f3a87",
    }),
    # Change training and all four investment controls.
    "workout": (LOAD + [
        (17200, 235, 379), (18500, 134, 219), (19600, 545, 219), (20700, 137, 246),
        (21800, 544, 236), (22900, 124, 277), (24000, 536, 255), (25900, 160, 350),
        (26900, 164, 420), (27900, 515, 349), (28900, 518, 417), (31000, 586, 427),
    ], {
        30200: "91d0914f5db4e730",
    }),
    # Change formation, tactics and intensity. Inspect the substitute.
    "strategy": (LOAD + [
        (17200, 235, 444), (18500, 477, 331), (19300, 313, 139), (20100, 317, 338),
        (20900, 409, 402), (21700, 100, 86, 2), (23500, 218, 317),
    ], {
        22700: "116ee64d3baee443",
        24800: "90448fba8c1b2e31",
    }),
    # Financial, standings, scorers, history, strength and fixtures reports.
    "info": (LOAD + [
        (17300, 379, 375), (20500, 57, 30), (22400, 149, 30), (24100, 236, 30),
        (25800, 321, 32), (27500, 422, 28), (29200, 512, 28), (31500, 351, 378),
        (33000, 198, 375), (35000, 173, 166), (37400, 1), (39000, 57, 32), (41000, 556, 225),
        (44000, 553, 285),
    ], {
        21800: "8bf4eabca93351a0",
        23700: "31ec9781be135c74",
        25400: "5d3055442088b761",
        27100: "205eb229561cdd5f",
        28800: "f81e815bb6f93f43",
        30500: "d412577cd6a22f95",
        36700: "bceffe9d1bc5103f",
        45500: "3c8f30c012a039f3",
    }),
    # Follow manual links to the history of Shanghai.
    "teams": (LOAD + [
        (17200, 370, 241), (18600, 214, 318), (20200, 243, 315), (22100, 443, 374),
        (23900, 457, 380), (25900, 211, 298), (27600, 238, 305), (30000, 265, 277),
        (32000, 500, 440), (34200, 456, 380),
    ], {
        21600: "dfcb251b463094e6",
        31100: "80f32d56c0eaa031",
    }),
    # Select an empty slot, cancel and reload from the system menu.
    "reload": (LOAD + [
        (17200, 372, 437), (18500, 305, 310), (19600, 80), (20700, 28), (22700, 1),
        (24800, 305, 310), (26000, 28),
    ], {
        21900: "e01ee819c03270eb",
        27800: "3878763ee56e8d3b",
    }),
    # Create a club with five-star difficulty and play a match.
    "club": (NAME + [
        (27000, 273, 242), (28500, 38), (28700, 23), (28900, 10),
        (29100, 30), (29300, 2), (30000, 264, 257), (32100, 77), (32700, 28), (34800, 271, 240),
        (36500, 38), (36700, 23), (36900, 10), (37100, 30), (37300, 2), (38000, 261, 258),
        (40200, 77), (40900, 28), (42800, 391, 242), (43800, 391, 242), (44800, 391, 242),
        (45800, 391, 242), (47800, 270, 278), (48900, 203, 275), (52200, 380, 305),
        (53600, 380, 245),
    ], {
        46900: "bb7f8ca15cfd3c53",
        68600: "374c6bb6879462fb",
    }),
    # Hand control to Beijing and watch both teams play.
    "two": (TAKE[:-1] + [
        (29700, 165, 167), (31000, 38), (31200, 23), (31400, 3), (31700, 30),
        (31900, 2), (32500, 265, 255), (34000, 77), (34500, 28), (35700, 380, 238), (36800, 80),
        (37600, 28), (39600, 202, 275), (42500, 378, 305), (45100, 380, 239), (48400, 28),
        (52000, 379, 305), (53300, 379, 243),
    ], {
        38900: "4724012ebfd5b79f",
        46900: "da88a450424794aa",
        72900: "746a33d6676d39c4",
    }),
    # Put a player on the market in Shanghai, switch to Beijing and bid.
    "bid": (TAKE[:-1] + [
        (29700, 165, 167), (31000, 38), (31200, 23), (31400, 3), (31700, 30),
        (31900, 2), (32500, 265, 255), (34000, 77), (34500, 28), (35700, 380, 238),
        (36800, 80), (37600, 28), (39600, 202, 275), (42500, 230, 305), (44200, 100, 82, 2),
        (46400, 222, 237), (47900, 380, 305), (49200, 380, 241), (50600, 235, 303),
        (52800, 350, 45, 2), (55000, 555, 396),
    ], {52000: "fbef5f09ab874fe2", 54500: "bc8f092f852139ea", 56700: "89dce8e83b615b61"}),
    # Disable music, effects and animation, then advance three rounds.
    "weeks": (LOAD + SETTINGS + [
        (23500, 381, 307), (24700, 373, 241), (49900, 1), (56500, 1), (63200, 1), (71700, 1),
        (82500, 1), (96100, 380, 309), (97700, 380, 240), (119000, 1), (129000, 1), (140000, 1),
        (152000, 1), (164000, 1), (181000, 376, 306), (182500, 384, 240), (205000, 1),
        (215000, 1), (226000, 1), (237000, 1), (248000, 1), (259000, 1),
        (273000, 375, 442), (274500, 218, 310), (276000, 80), (277000, 28), (279000, 1),
    ], {
        21500: "9be9390b3723c44c",
        92400: "235aa61943f0353e",
        175000: "0d5ee306158e05e5",
        270000: "3eb56bfef0b163a7",
        281000: "5862016913f6eccd",
    }),
}
