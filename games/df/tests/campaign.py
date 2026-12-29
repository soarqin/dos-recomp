"""Construct DSV0 records and exercise the game's own chapter transitions."""

from concurrent.futures import ThreadPoolExecutor
from struct import pack_into

from common.replay import directory
from ..generate import package_assets
from .smoke import click, key, load_slot, play, startup


# Frame times and SHA-256 prefixes for each chapter opening and conclusion.
CHAPTERS = (
    (
        {25000: "d451c8171216b446", 55500: "a7ff97bb2368c496", 94000: "62775a4478c63787"},
        {25000: "742a89571ae789c4", 51000: "a45ca7e1be4d93f7", 94000: "448685b6bdeb969f"},
    ),
    (
        {25000: "043fd3c4a28de4a6", 55500: "4bc3846980521e5b", 94000: "f44b02c21aa2e3f5"},
        {25000: "107bcefc46b8eeca", 51000: "5a52822115cde488"},
    ),
    (
        {25000: "37887ebcd919824b", 55500: "62597f9e50aefc1f", 94000: "88b2186b92cfee84"},
        {25000: "83f1381a643d9b6a", 51000: "9ba26fadb9a84eda"},
    ),
    (
        {25000: "23ea1f66b24e6a09", 55500: "1dc23b6288e89896"},
        {51000: "ce6454c402f17fc5", 94000: "4a2c6837138d4a31"},
    ),
    (
        {25000: "1022beee5ceb0bf6", 55500: "d6b3ef5e73760456", 94000: "6e1c573832b6b23e"},
        {25000: "95d739caadb2553e", 51000: "e4345ccbeddd8720"},
    ),
    (
        {25000: "17fa4855d25544d6", 55500: "f0dee656fd5d34cf", 94000: "ad354984801ea969"},
        {25000: "a3a5a4cdc868db8a", 51000: "72f360d6e679e1f4"},
    ),
    (
        {25000: "361b27dfbdec85ab", 55500: "52bf8a7a1cda0de1", 94000: "14149b7d5a1eac11"},
        {25000: "65880659f071e043", 51000: "7765779d8a2be8c1"},
    ),
    (
        {25000: "35e8a66d03a4ee44", 55500: "386706d5a6ff4b2c"},
        {25000: "76fb867f81295764", 51000: "1aa29bd591e587ba"},
    ),
    (
        {25000: "eb18ee7a89de2543", 55500: "70335f1ed24768f9"},
        {25000: "e1621f6c617a7d75", 51000: "ad9ccd8db1faacdf"},
    ),
    (
        {25000: "e9ddfe805825ee7f", 55500: "a1eb2bab46ac994b", 94000: "3a9c0770326497d7"},
        {25000: "fa3937b8debec562", 51000: "69c55f88a4eb6053", 94000: "93e28a57acedd557"},
    ),
    (
        {25000: "19d724b21dafb14c", 55500: "3cfbbaa0a2522666", 94000: "a0c276eff82e970b"},
        {25000: "bf4b3fed53c0b219", 51000: "03cc98cd37f20364"},
    ),
    (
        {25000: "03d894773edf9628", 55500: "03cc98cd37f20364", 94000: "f854cba6988a54bd"},
        {25000: "2b2afc15256d974a", 51000: "47b3d21aef2c6a2b"},
    ),
    (
        {25000: "0e4cbf7f4f44fae1", 55500: "6d3e791c0608793d", 94000: "56c85f8dd5122274"},
        {55000: "bfec45c686626a12", 98000: "f26d251f461126f2", 160000: "4651b15f6e8c763a"},
    ),
)


# Chapter, protagonist screen X, companion slot and dialogue checkpoint.
COMPANIONS = {
    4: (512, {
        4: "4224192afdd1a70b",
    }),
    5: (416, {
        4: "e109a7210ad0f826",
    }),
    8: (416, {
        4: "cd18d8da6c36b9f1",
    }),
    11: (320, {
        8: "b3cb8f09f3b1dbf3",
    }),
    13: (320, {
        4: "e084b74f7cb160bb",
        8: "6339149b2b52fc15",
        12: "80f86acf9bd43ea1",
        16: "b47c29ebf5bfca2c",
        20: "c61c98180c084f26",
        24: "eb241d5ff95ba473",
        28: "f89956b06d8d2752",
        32: "13dc4a1542367dd7",
        36: "d4a266da17002f3f",
        40: "7021cd956627483a",
        44: "57d08b2ebe0284eb",
    }),
}

ROSTERS = {
    4: "3323844f4d164733",
    5: "697ee8fd37cf0360",
    8: "a375c91fa240cb1e",
    11: "428eaf5423ea8693",
    13: "0bc7f794343c7428",
}


def advance(first, stop, step=320):
    return [event for t in range(first, stop, step) for event in click(t, 310, 200, 2)]


def chapter(seed, number, phase):
    # The game reads the common header as 4 + 10 + 26 bytes. Use the
    # initial party and let DF read its own map, event and unit tables.
    data = bytearray(seed)
    pack_into("<H", data, 6, number - 1)
    pack_into("<H", data, 12, phase)
    return data


def battle(original, phase, *fields):
    data = bytearray(original)
    pack_into("<H", data, 12, phase)
    for unit, offset, value in fields:
        pack_into("<H", data, 40 + 292 * unit + offset, value)
    return data


def cases(seed, original):
    for number, (start, finish) in enumerate(CHAPTERS, 1):
        for phase, expected in ((0, start), (12, finish)):
            name = f"chapter-{number:02}-{phase}"
            actions = load_slot() + advance(21000, min(max(expected), 92001))
            if phase == 0 and number in COMPANIONS:
                # Open Save from the system menu and write a real chapter roster.
                actions = load_slot() + advance(21000, 92001)
                actions += click(95100, 375, 282) + click(97200, 460, 120)
                expected = {**expected, 99500: ROSTERS[number]}
            if phase == 12 and number == 13:
                expected = {**expected, 202000: "a55e3b4ffa3db6ff", 245000: "7b331c02e313c759"}
            yield name, chapter(seed, number, phase), actions, expected

    menu = load_slot()
    select = menu + click(24500, 256, 335)
    system = menu + click(24400, 300, 200, 2)
    scans = (72, 75, 77, 80, 28, 1, 57, 1)
    times = (24000, 24500, 25000, 25500, 26000, 27000, 28000, 29000)
    keys = [event for t, scan in zip(times, scans) for event in key(t, scan)]
    yield "keyboard", original, menu + keys, {24300: "79c515c7909ac1cc", 26200: "48a564c1c3ed0cb2", 29600: "6d703159b5d815d7"}
    yield "inspect", battle(original, 6), (
        menu + click(24400, 352, 208) + click(26500, 300, 200, 2)
        + click(27600, 255, 144, 2) + click(28600, 255, 144) + click(30400, 255, 144)
    ), {25000: "a3161540b175fe56", 27000: "c2991d35122735b4", 31500: "b2b616785d0836ac"}
    yield "help", battle(original, 6), (
        select + click(25400, 505, 326) + click(27000, 354, 330)
        + click(28900, 354, 327) + click(30500, 310, 200, 2)
    ), {27700: "2178ffa7f2a8f6ca", 29500: "74a8ca81ba8ac5b6"}
    yield "overwrite", original, (
        system + click(25400, 370, 280) + click(27000, 450, 104) + click(29300, 442, 109)
    ), {27300: "5d34296c68fa1824", 30100: "8609e2cbbb471310", 34000: "90570bf95877560d"}
    yield "reload", original, (
        system + click(25400, 370, 310) + click(27100, 460, 105)
    ), {26300: "b5341545020e9551", 28500: "246b0772dc4d28d2", 34500: "01455c834a423463"}
    yield "cancel", original, (
        startup() + click(12600, 390, 323) + click(17100, 310, 200, 2)
        + click(19300, 310, 200, 2) + click(21600, 310, 200, 2)
    ), {17400: "4aec4bce8ffdd47c", 19900: "c5255880cf2d9457", 24100: "e7563083cd3b1ab0"}
    yield "produce", original, (
        menu + click(24500, 255, 335) + click(25600, 410, 348) + click(26700, 495, 338)
        + click(28200, 410, 350) + click(30200, 310, 200, 2)
        + click(31500, 372, 278) + click(33400, 460, 120)
    ), {31200: "61bb9197d4f7df22", 32600: "029643c864ca41ae", 36500: "e9634a67ca2c9253"}
    yield "levy", battle(original, 5), (
        select + click(25400, 410, 345) + click(26600, 455, 345)
    ), {25200: "6f550223aa6a3935", 26000: "bff2a19295d5ca35", 30000: "ec221a7fba8fdc2f"}
    yield "move", battle(original, 6, (0, 30, 10)), (
        menu + click(24500, 256, 239) + click(25400, 380, 329) + click(27500, 256, 208)
    ), {26300: "f44cda7bb7830815", 32000: "da5639f4f2edceb2"}
    # Exchange the positions of a guard and a monk to put the enemy in reach.
    adjacent = ((1, 28, 7), (1, 30, 7), (61, 28, 6), (61, 30, 13))
    attack = select + click(25400, 441, 326) + click(27000, 224, 337) + click(29000, 225, 336)
    yield "attack", battle(original, 6, *adjacent), attack, {
        27800: "d0382003dfbdef24", 30600: "f127aba4156bb846", 35000: "3282d221b23e3fe8",
    }

    yield "kill", battle(original, 6, *adjacent, (61, 120, 1)), attack, {
        29300: "bd3f3b2cc7a3e75f", 32400: "24d1a0ca8ec84a6e", 40000: "2a7858d87ac6dcf5",
    }
    yield "scroll", battle(original, 6), (
        menu + click(24200, 629, 200, 0) + click(25800, 334, 389, 0) + click(27100, 320, 200, 0)
    ), {25300: "080ed0940ac5aa0e", 28500: "6146f15b558d902d"}
    yield "options", original, (
        menu + click(24400, 300, 200, 2) + click(25600, 375, 247)
        + click(26500, 518, 294) + click(27000, 519, 327) + click(27500, 517, 358)
        + click(28600, 330, 160, 2)
    ), {26300: "e2b416f5b5cfc178", 28100: "94e19b94efc1be59", 30000: "c377fd18524b2f01"}
    yield "medicine", battle(original, 6, (0, 120, 7)), (
        select + click(25400, 505, 326) + click(26700, 413, 330)
        + click(28000, 495, 290) + click(29400, 256, 335)
    ), {
        27200: "ed275dcb4b6ce455", 28500: "c53bf16482f9dee0",
        30000: "081e33c66e8f2668", 33000: "a203aec6cf5e8ad0",
    }
    defeated = battle(original, 7)
    defeated[40:916] = bytes(3 * 292)
    yield "defeat", defeated, menu + advance(21000, 54501, 600), {
        22300: "48dac46bf4ca0f2e", 32300: "24c20c2a44c4f006",
    }
    yield "opening", None, (
        startup() + click(12600, 300, 323) + click(290500, 320, 200) + click(293500, 320, 200)
        + click(296000, 169, 326) + click(296600, 190, 326) + click(297200, 478, 346)
        + click(297800, 205, 326) + click(298400, 478, 305) + click(299100, 169, 326)
        + click(299800, 478, 346)
    ), {290000: "144f0541b07e4798", 296900: "131296e264438388", 312000: "76e23f758cfb676a"}

    quick = battle(original, 6, *adjacent)
    quick[16] = 0
    yield "skip-fight", quick, attack, {
        27800: "7e9d26ceb93de5a9", 31000: "943ff816a952209f", 33000: "8d2346c8ca5fb717",
    }
    yield "transfer", battle(original, 6), (
        select + click(25400, 505, 326) + click(26700, 413, 330)
        + click(28000, 495, 323) + click(29800, 224, 335)
    ), {28500: "9cf48ea5f3775dcd", 30700: "eb290118818c1818", 33000: "3dbf715256ebe95a"}
    yield "early-capsule", battle(original, 6, (0, 180, 6)), (
        select + click(25400, 505, 326) + click(26700, 413, 330) + click(28000, 495, 290)
    ), {28700: "b0b036698b6625b6"}
    yield "recruit", battle_with_vacancy(original), (
        select + click(25500, 406, 344) + click(29200, 310, 200, 2)
        + click(30700, 375, 280) + click(32600, 460, 120)
    ), {28400: "1651cdc850a0bc96", 31500: "51a6b8205681326e", 35000: "cf6ef9d4035805e0"}
    yield "levy-start", battle_with_vacancy(original), (
        select + click(25500, 406, 344) + click(27000, 310, 200, 2)
        + click(28600, 375, 218) + click(30900, 310, 200, 2) + click(32600, 375, 218)
        + advance(36500, 62601, 500)
    ), {26000: "2d57f800e083b1ee", 29700: "0734a84a92e599d3", 63000: "a4282b0f6ad4e214"}
    yield "counterattack", battle(original, 8, *adjacent), (
        menu + advance(21000, 78001, 410)
    ), {
        24500: "c187492e5af24119", 32200: "c79de8df492ffccf",
        49800: "c656ad8a3faa1862", 81000: "6868b5a35ce63ecc",
    }
    yield "orders", battle(original, 6), (
        select + click(25400, 375, 360) + click(27000, 443, 310)
        + click(28800, 315, 202, 2) + click(30200, 383, 215) + advance(32800, 80501, 450)
    ), {35000: "3504ad9df2605fd8", 43900: "fe6819e768318972", 81500: "fe6819e768318972"}
    yield "conference", battle(original, 6, (4, 30, 12), (5, 30, 11)), (
        select + click(25400, 440, 360) + click(27000, 256, 306)
        + click(28700, 256, 306) + advance(31000, 41201, 500)
    ), {31000: "2c07f21307469994", 42000: "2cce633e7915de3a"}
    # Spell zero costs 30 MP. Keep the target injured and vary current MP.
    for mp, expected in (
        (29, {26500: "4e3e8ea93204c84e", 27500: "6e8ae77cc37f7459", 32600: "e51024c2502b162f"}),
        (30, {
            26500: "5845c1a5ac65951a", 27500: "ddd43d8769697031", 29500: "5053c1f48af75680",
            32600: "09b531e588617ad4",
        }),
        (31, {26500: "f4a107b6e32e3685", 27500: "ddd43d8769697031", 32600: "09b531e588617ad4"}),
    ):
        data = battle(original, 6, (0, 144, 0), (0, 108, 60), (0, 122, mp), (0, 120, 7))
        actions = select + click(25400, 568, 326) + click(26700, 476, 296) + click(28700, 256, 335)
        yield f"heal-{mp}", data, actions, expected


def battle_with_vacancy(original):
    data = battle(original, 5, (0, 264, 1))
    data[624:916] = bytes(292)
    return data


def conversations(rosters):
    for n, (x, companions) in COMPANIONS.items():
        roster = rosters[n]
        assert roster[6] == n - 1 and roster[12] == 4
        for unit, digest in companions.items():
            # Swap a guard and an active companion so the conversation is in range.
            data = battle(roster, 6)
            pos = 68 + 292 * unit
            assert data[pos - 12] == 1
            data[360:364], data[pos:pos + 4] = data[pos:pos + 4], data[360:364]
            button = {320: 441, 416: 120, 512: 280}[x]
            actions = load_slot() + click(24600, x, 208) + click(25600, button, 360)
            actions += click(27300, x - 32, 208) + click(29000, x - 32, 208)
            actions += advance(31100, 43001, 560)
            yield f"talk-{n}-{unit}", data, actions, {30000: digest}
    yield "edges", rosters[13], (
        load_slot() + click(24600, 633, 202, 0) + click(26200, 320, 390, 0)
        + click(28100, 6, 210, 0) + click(30600, 320, 8, 0) + click(33000, 320, 210, 0)
    ), {26000: "fd85b96ed2e80a44", 34200: "f0fa5fef68d52d42"}
    yield "final-enemy", battle(rosters[13], 8), (
        load_slot() + advance(24000, 93501, 510)
    ), {24500: "991721f2567fc598", 61000: "be53aebfdb27b3b6", 96000: "be53aebfdb27b3b6"}
    yield "capsule", battle(rosters[13], 6, (0, 180, 6)), (
        load_slot() + click(24600, 320, 208) + click(25400, 505, 326)
        + click(26700, 413, 330) + click(28000, 495, 290)
        + click(30400, 288, 208) + click(32500, 352, 208)
        + click(40700, 315, 200) + click(42600, 310, 200, 2)
        + click(44200, 375, 280) + click(46100, 460, 120)
    ), {33800: "3b47a3840129ec29", 48500: "cc432b6070b9657d"}


# The pending action and countdown live at offsets F6h and F8h of the unit.
# Carry the rest of the game's own record, including pending result fields.
PENDING = {
    "produce": (0, 1, 2, {21000: "19e840a9881b4649", 23500: "aede87ad170bb63d", 26500: "7795cb7a35f2d389"}),
    "recruit": (0, 2, 1, {21000: "090843d62a833990", 23500: "19df492305666b4c", 26500: "c08f2f91bb7b2465"}),
    "capsule": (1, 4, 1, {21000: "9eb39fe334e3dfab", 23500: "ffa4f3aeba9d1cd0", 26500: "4ebb77cde285b41c"}),
}


def complete_order(name, data):
    unit, action, turns, frames = PENDING[name]
    at = 40 + unit * 292 + 246
    assert data[at:at + 4] == bytes((action, 0, turns, 0))
    data[at + 2] = 0
    data[8] += turns
    clicks = [e for t in range(25000, 37001, 1400) for e in click(t, 314, 200)]
    return name + "-complete", data, load_slot() + clicks, frames


def survey(exe, game, work, seed, original):
    rosters = {}

    def check(case):
        name, save, actions, expected = case
        run = directory(work, name + "-")
        package_assets(game, run)
        if save is not None:
            assert len(save) == 32208 and save[:4] == b"DSV0"
            (run / "GAME01.DAT").write_bytes(save)
        trace = play(exe, run, actions, expected)
        assert "no memory" not in trace and "exit 1 status 02" not in trace
        if name == "cancel":
            assert "rb GAME00.DAT " in trace
        elif save is not None:
            assert trace.count("rb GAME01.DAT ") >= 2

        if name == "overwrite":
            assert "rb+ GAME01.DAT " in trace and (run / "GAME01.DAT").read_bytes() == original
        if name == "reload":
            assert trace.count("rb GAME01.DAT ") >= 4
        if name in PENDING:
            saved = bytearray((run / "GAME02.DAT").read_bytes())
            check(complete_order(name, saved))
        if name.startswith("chapter-") and name.endswith("-0"):
            number = int(name.split("-")[1])
            if number in COMPANIONS:
                rosters[number] = (run / "GAME02.DAT").read_bytes()
        if name.startswith("talk-"):
            assert "rb VISUAL.MSG " in trace
        if name == "chapter-13-12":
            assert "rb STAFF.CGA " in trace and "exit 0 status 00" in trace

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(check, cases(seed, original)))
        list(pool.map(check, conversations(rosters)))
