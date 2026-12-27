"""Prepared SC2 balances, municipal finances, construction and scenario outcomes."""

from common.dos import checked_file

from .smoke import click, key, load, menu, start

HASHES = {
    "NEWCITY.SC2": "3c57855cfd99109a473eaf36ed18ace9d706d7aee9a28229b905c8645e4d0b37",
    "HAPPYLND.SC2": "1df656cf8384d36ad8f99d0d4d19356cd58ab2158e9c258cd0783c834e36a9a8",
    "DULLSVIL.SCN": "a82315db6996e3046cc4c299d087b3537d7e22783ad2c4b0d75956aaca71c8de",
}


def flatten(path):
    data = bytearray(checked_file(path.parent, path.name, HASHES))
    data[32:34] = (2090).to_bytes(2, "big")
    # Fill the 128 x 128 map with level, dry tiles and remove vegetation.
    for tag, values in ((b"ALTM", b"\x00\x06" * 16384),
                        (b"XTER", b"\xff\x00" * 128), (b"XBLD", b"\xff\x00" * 128),
                        (b"XBIT", b"\xff\x00" * 128)):
        pos = data.index(tag) + 4
        stop = pos + 4 + int.from_bytes(data[pos:pos + 4], "big")
        data[pos:stop] = len(values).to_bytes(4, "big") + values
    data[4:8] = (len(data) - 8).to_bytes(4, "big")
    path.write_bytes(data)


def prepare_fixture(run, label):
    if label.startswith("flat-"):
        flatten(run / "NEWCITY.SC2")
    if label.startswith("funds-"):
        amount = int(label.split("-")[1])
        city = bytearray(checked_file(run, "HAPPYLND.SC2", HASHES))
        # MISC +20 is a big-endian balance. The original has a two-zero
        # run and a two-byte literal. Replacing the literal keeps all sizes.
        if city[39:44] != b"\x81\x00\x02\x4b\x12":
            raise AssertionError("Unexpected MISC packing")
        city[42:44] = amount.to_bytes(2, "big")
        (run / "HAPPYLND.SC2").write_bytes(city)
    if label.startswith("ending-"):
        directory = run / "SCENARIO"
        scenario = bytearray(checked_file(directory, "DULLSVIL.SCN", HASHES))
        pos = scenario.index(b"SCEN\x00\x00\x004") + 8
        scenario[pos + 8:pos + 10] = (1).to_bytes(2, "big")
        if label == "ending-win":
            scenario[pos + 10:pos + 14] = (1).to_bytes(4, "big")
            scenario[pos + 30:pos + 34] = bytes(4)
        (directory / "DULLSVIL.SCN").write_bytes(scenario)
        return True  # altered scenario, outside the normal save survey
    return False


def hold(x, y, px, py):
    return f"2100 m {x} {y} 1\n2155 m {px} {py} 1\n2174 m {px} {py} 0\n"


def cases():
    for amount, expected in (
        (9, "34e26374c5b94ba26a8a54f9"), (10, "b83fa459daf6459aa1a7f6cb"),
        (11, "92d92b9fe2b8bad890eba0a0"),
    ):
        road = load(0) + click(2110, 23, 104) + click(2150, 327, 262)
        yield f"funds-{amount}", road, 2310, (295, 113, 144, 14, expected)

    budget = load(0) + click(2100, 44, 296)
    for i, expected in enumerate((
        "3e1a3deb9c633dd7339fb361", "56bf68f6ddf2cc2ea04a9178", "43df47ab984b98f8a11992d7",
        "f8774c0d840a72e3043126f6", "e7a2d46ca8a12d03cd085199", "42bf5ea20e2fa34231e1f780",
        "f495fc9710b0a8e3274bb4f1", "ea8df378340ba733b21ae664",
    )):
        yield (f"budget-{i}", budget + click(2260, 442, 152 + i * 19), 2420,
               (172, 129, 242, 21, expected))
    debt = budget + click(2260, 442, 190)
    yield "rating", debt + click(2480, 184, 342), 2610, (166, 126, 107, 88, "62772e588e185ac89dd251e6")
    yield ("bond", debt + click(2480, 263, 342) + key(2690, 28), 2850,
           (181, 142, 242, 152, "cb8d9acfdbd45036e38f26bb"))
    yield ("fast", load(0) + menu(2130, 274, 168) + menu(2280, 115, 72), 6400,
           (190, 113, 48, 14, "82b21de8df0f1358b3a34984"))

    for label, events, tick, expected in (
        ("rail", click(2100, 46, 104) + click(2180, 302, 250), 2300, "a567b8f6e8a019f2d51b4e3e"),
        ("highway", hold(23, 105, 40, 135) + "2250 m 176 247 1\n2290 m 193 208 1\n2310 m 193 208 0\n",
         2510, "8615fda569241ab21f850c30"),
        ("underground", hold(45, 106, 59, 134) + click(2310, 312, 247), 2520, "2c0c466c993b4b3fc32b87b9"),
        ("drag", click(2100, 23, 106) + "2210 m 153 238 1\n2240 m 191 202 1\n2270 m 191 202 0\n",
         2350, "f56ec65ae3f70eb6f6a474db"),
        ("park", click(2100, 68, 147) + click(2180, 245, 212), 2310, "5449e282a32c2123119b3247"),
    ):
        yield label, load(0) + events, tick, (276, 113, 181, 14, expected)
    yield ("tunnel", load(0) + hold(23, 106, 38, 155) + click(2310, 312, 247), 2510,
           (212, 222, 212, 40, "5ded66c4ba12b9e04f4ed0c5"))
    yield ("plant", load(0) + hold(23, 85, 42, 113) + click(2320, 180, 154)
           + click(2420, 273, 252), 2580, (86, 43, 150, 16, "521c6b57a17d871091905911"))
    yield ("query", load(0) + click(2100, 61, 180) + click(2180, 245, 212), 2310,
           (164, 164, 224, 84, "450ffd4016497fed791a9a26"))
    yield ("sign", load(0) + click(2100, 30, 180) + click(2180, 245, 212) + key(2350, 30)
           + key(2370, 48) + key(2390, 46) + key(2430, 28), 2600,
           (228, 205, 30, 12, "cf15eed9d53fc447d529eaa2"))
    yield ("generate", start(238) + click(1920, 30, 142) + click(2190, 36, 215)
           + click(2250, 322, 220) + click(2450, 34, 346), 2640,
           (235, 198, 163, 81, "00e7e444771b4422d6db6805"))
    for result, expected in (("win", "1ffb4531e55d7860fc165f51"), ("loss", "28275ac0a215de2623e1317e")):
        events = start(272) + click(1800, 108, 218) + click(1870, 210, 90) + key(2180, 28)
        yield f"ending-{result}", events, 2570, (149, 169, 336, 87, expected)

    # A road dragged onto the river opens the two bridge choices.
    crossing = (load(0) + click(2110, 23, 105) + "2260 m 177 173 1\n2290 m 198 182 1\n"
                "2320 m 203 185 0\n")
    for x, expected in ((251, "9049e0b39aa936caf5ba77ce"), (355, "96f78593723d8d9c9ac48230")):
        yield f"bridge-{x}", crossing + click(2570, x, 289), 2860, (276, 113, 181, 14, expected)

    # Clear terrain avoids failing the footprint check before placement.
    for label, item, expected in (
        ("stadium", (66, 153, 89, 221), "1b66e67c0c447e1740b5a597"),
        ("school", (23, 153, 49, 164), "c5876794d2fc9158da8eaf07"),
        ("police", (46, 153, 70, 163), "9770717f3a04c355f75d96f0"),
        ("airport", (66, 105, 90, 134), "ea8bbf8739bec319479ef340"),
        ("dense", (66, 130, 95, 159), "f2b227027a9ea8efbd4b0a3a"),
        ("library", (23, 153, 47, 204), "9770717f3a04c355f75d96f0"),
        ("museum", (23, 153, 44, 222), "42fd17ee3fc76cacfbe86b1b"),
    ):
        events = load(3) + hold(*item) + click(2440, 306, 247)
        yield f"flat-{label}", events, 2650, (280, 113, 179, 14, expected)
    yield ("flat-marina", load(3) + hold(66, 153, 80, 245) + click(2440, 306, 247),
           2650, (250, 229, 140, 25, "7f0c2bf565b4cbaded1277dd"))

    layers = "".join(click(2300 + 125 * i, 243, 226 + 13 * i) for i in range(8))
    yield ("layers", load(0) + click(2110, 20, 258) + click(2180, 304, 248) + layers,
           3400, (256, 318, 115, 14, "1a463644663155233bd83416"))
    trends = "".join(click(2390 + 100 * i, 280 + 76 * (i // 5), 359 + 20 * (i % 5))
                     for i in range(15))
    yield ("trends", load(0) + click(2110, 44, 258) + click(2280, 520, 403) + trends,
           3960, (325, 350, 214, 53, "ae8b042e2f5702b400f9f83f"))

    for y, expected in ((88, "269f57cf83f5109e50a1a6e7"), (109, "2c0c466c993b4b3fc32b87b9"),
                        (132, "a567b8f6e8a019f2d51b4e3e"), (151, "f01b83be1a03789648386698")):
        events = load(0) + hold(21, 58, 49, y) + click(2250, 304, 249)
        # Level terrain needs no work on this tile. Raising, lowering and
        # removing zoning change the balance by $100, $25 and $1.
        area = (85, 41, 145, 19) if y == 88 else (276, 113, 181, 14)
        yield f"ground-{y}", events, 2390, (*area, expected)
    yield ("neighbors", load(0) + menu(2110, 342, 102) + click(2340, 318, 236), 2500,
           (390, 124, 185, 37, "6b2d28438f1b00a0e40472a3"))
    yield ("law", load(0) + menu(2110, 342, 40) + click(2340, 264, 100), 2510,
           (129, 86, 171, 115, "e059a5e1f733078f4749221c"))
    yield ("repay", debt + click(2480, 263, 342) + key(2690, 28) + click(2870, 342, 342)
           + key(3150, 28), 3370, (185, 145, 234, 148, "e4e79fa1770826b2452c6134"))
    yield ("big-map", load(0) + click(2110, 20, 258) + click(2180, 304, 248)
           + click(2350, 373, 198) + click(2640, 300, 248), 2800,
           (277, 234, 190, 192, "bcfe84b39c9a00622e0fc77d"))
