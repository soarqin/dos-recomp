"""Menu replays and prepared positions for the default map."""

from common.replay import replay
from . import campaign
from .smoke import CHEST, LOAD, events, frame


def position(saved, x, y, troops=None):
    """Move hero 16 on AES31000, preserving the objects under both tiles."""
    data = bytearray(saved)
    campaign.move(data, 16, x, y, (troops, troops) if troops else None)
    return data


def check(exe, run):
    slot = run / "GAMES/NEWGAME.GM1"
    saved = slot.read_bytes()
    config = (run / "HEROES.CFG").read_bytes()

    def play(name, *steps, save=saved):
        print(name, flush=True)
        slot.write_bytes(save)
        (run / "HEROES.CFG").write_bytes(config)
        (run / "GAMES/AUTOSAVE.GM1").unlink(missing_ok=True)
        stop = steps[-1] + 2
        trace = replay(exe, run, events(*steps) + f"{stop} q\n")
        if f"exit 0 tick {stop}" not in trace:
            raise AssertionError(trace)
        tick, digest = CHECKS[name]
        frame(run, tick, digest)

    play("scores", (620, 490, 240), 800, (860, 32, 421), 980,
         (1060, 615, 420), (1200, 498, 304), 1430, 2000)
    play("experience", *LOAD, 1080, *CHEST, (1380, 310, 295),
         (1500, 513, 194), (1560, 513, 194), 1660, (1740, 163, 363), 1870)
    play("expert", (625, 490, 108), (710, 500, 105), (861, 581, 85),
         (930, 343, 192), (1000, 541, 304), (1100, 590, 374), 1240,
         (1350, 476, 130), 1450, (1540, 390, 304), 1660, (1770, 378, 436), 2040)
    play("kingdom", *LOAD, (1110, 595, 352), 1275, (1300, 595, 465),
         (1450, 555, 390), (1590, 388, 105), 1800)
    play("hire", *LOAD, (1100, 575, 190), (1150, 575, 190), (1310, 300, 46),
         (1410, 550, 192), 1540, (1630, 261, 234), 1760, save=position(saved, 35, 52))
    for gold in (1999, 2000):
        budget = bytearray(saved)
        budget[0x187:0x18B] = gold.to_bytes(4, "little")
        play(f"guild {gold}", *LOAD, (1100, 575, 190), (1150, 575, 190),
             (1310, 300, 46), (1410, 80, 34), 1510, (1550, 245, 330), 1700, save=budget)
    play("guild", *LOAD, (1100, 575, 190), (1150, 575, 190), (1310, 300, 46),
         (1410, 80, 34), (1550, 245, 330), (1800, 340, 130),
         (1960, 245, 295), 2110, (2240, 28), 2490, (2550, 590, 439), (2650, 600, 379),
         (2760, 254, 145), (2860, 28), 3010)
    book = position(slot.read_bytes(), 40, 47)
    cast = (*LOAD, (1090, 240, 205), (1150, 240, 205), (1550, 44, 210), (1770, 230, 221))
    play("curse", *cast, 1940, (2040, 375, 198), 2160, (2230, 532, 84), 2280, 2390, save=book)
    # The spell book holds 29 slots followed by a count byte for each.
    book[0xDA2D:0xDA4A] = bytes(range(29))
    book[0xDA4A:0xDA67] = bytes([1]) * 29
    play("fireball", *cast, 1900, (2040, 230, 198), 2160, (2230, 530, 85), 2310, 2470, save=book)
    play("hot seat", (625, 490, 108), (710, 490, 239), 850, (880, 490, 105),
         980, (1050, 490, 106), (1280, 365, 435), 1420, (1500, 504, 390),
         (1600, 165, 160), 1750, (1860, 28), 2070)
    # Both .GM1 and .GM2 match the DOS load dialog's *.GM* search.
    (run / "GAMES/AUTOSAVE.GM2").rename(run / "AUTOSAVE.GM2")
    play("campaign", (625, 490, 108), (710, 500, 175), (830, 496, 108), 975,
         (1200, 28), 1430, (1500, 594, 380), (1580, 250, 144), 1700, (1740, 28), 1900)
    if (run / "GAMES/NEWGAME.CGM").stat().st_size != 77663:
        raise AssertionError("Campaign save")
    play("campaign reload", (625, 490, 173), (710, 490, 174), (830, 463, 61),
         (910, 390, 306), (1130, 28), 1310, (1400, 240, 337), (1460, 240, 337), 1640)
    campaign.check(play, run)
    month = bytearray(saved)
    month[0xEC], month[0xEE] = 7, 4
    play("month", *LOAD, (1200, 505, 387), (1330, 165, 160), 1870, 2240, save=month)
    fight = (*LOAD, (1090, 240, 205), (1150, 240, 205))
    for name, x, y in (
        ("alchemy", 29, 49), ("cave", 24, 21), ("gazebo", 26, 45),
        ("graveyard", 32, 46), ("hut", 37, 48), ("crystal", 30, 43),
        ("obelisk", 35, 48), ("sawmill", 36, 34), ("shrine", 32, 44),
    ):
        play(name, *fight, 1380, (1460, 28), 1620, save=position(saved, x, y))
    peasants = position(saved, 40, 47)
    # The last castle has changed hands. Losing the only remaining hero
    # must now eliminate blue and play the defeat movie.
    homeless = position(saved, 36, 46)
    homeless[0x148], homeless[0x14B] = 0, 255
    homeless[0x205], homeless[0x209], homeless[0xE8C9] = 2, 3, 1
    play("game over", *fight, (1550, 22, 470, 1, 20), 2020, (2190, 22, 470, 1, 20),
         2800, (2930, 320, 430), 3100, (3250, 28), 3440, (3600, 28), 4060, save=homeless)
    play("retreat", *fight, (1550, 44, 210), 1730, (1800, 294, 218), 1990,
         (2100, 28), 2290, save=peasants)
    play("peasants", *fight, (1550, 22, 470, 1, 20), 4300, (4400, 320, 430), 4650,
         save=peasants)
    play("defeat", *fight, (1550, 22, 470, 1, 20), 2020, (2190, 22, 470, 1, 20),
         2800, 4500, save=position(saved, 36, 46))
    play("neutral town", *fight, (1640, 33, 470, 1, 26), 2090, 3450,
         save=position(saved, 37, 41, 60))

    # Save after each conquest. Carry the actual casualties, hero progression
    # and ownership forward, shortening the march to the next castle.
    play("yellow", *fight, (2180, 25, 470, 1, 28), (3100, 320, 431), 3220,
         (3310, 28), 3500, (3560, 28), (3860, 600, 375), (3950, 255, 144),
         (4080, 28), 4220, save=position(saved, 37, 27, 60))
    play("green", *fight, (2180, 24, 468, 1, 24), 3400, (3500, 320, 431), 3650,
         (3780, 28), 3900, (4000, 28), 4150, (4260, 600, 376), (4370, 254, 145),
         (4490, 28), 4610, save=position(slot.read_bytes(), 50, 27))
    play("red", *fight, (2180, 24, 468, 1, 24), 3440, (3600, 320, 431), 3750,
         (3900, 28), 4100, (4200, 28), 4450, (4620, 28), 4910, (5050, 35),
         (5080, 24), (5110, 50), (5140, 50), (5190, 28), 5410, (5520, 28), 5780,
         save=position(slot.read_bytes(), 24, 27))


CHECKS = {
    "scores": (980, "06b9ba4b664c2166ff075c20a3dc3c33dce37bc6770e89da8784599bcf4b2f16"),
    "experience": (1660, "7f72202ef00e3e55651658ac62cbf928f99773bd1ecb66fd204ab62c53450747"),
    "guild": (2490, "bf99862485d0efb7be6c40a2d01b45889c61d49aff2ed56cd2a6f515e2328bd1"),
    "campaign": (1900, "7f67ae8ba18069c3117f415d8279b56bb1e42ba5e912a1fcc09fbb33b8a30762"),
    "campaign reload": (1640, "22ff5562c99cabbe632a0ccd6218653216d0a6e5665f4b1456e9552c15971965"),
    "month": (1870, "f92d60d34bae333b4737a390b390c2b83a13c4eebbf62c9cad9580b15b368376"),
    "retreat": (2290, "07d0d8c627ce1227adc6ed0354a1a70d1751ef03ab009126f1bd7c0bb87fff6d"),
    "peasants": (4300, "58b9f179125d51d208a99e3de0bbe1be73616d29ed1959d88c5c1e51b132f818"),
    "defeat": (2800, "e5b6af049726a7814337f194568a898add68f65cc5b6307971e481091eed1234"),
    "neutral town": (3450, "b1e13f041cb5f894d553197f4edbe27598b6d4e317d8cde713c441002fdc2f1c"),
    "yellow": (3500, "7f2cbf4ff83e60f5754f54cef1dc210c9e28238eb31485360ea920c6b8345474"),
    "green": (3900, "b784633706e45f53f837ba2616bc524af794bed9f6fac657e44347f641dee1ec"),
    "red": (5410, "4f6d38b8c9c15a90ebfdc3ddfc5a7a71ea90331959316ae1030b5c27fb272d2f"),
    "scenario 1": (3490, "7e6d7457d6ebcea0dd3cf94854fbb3bd49f8f05c833cf89b3500fdd95a51c2f7"),
    "scenario 2": (4790, "3674e648d0c4ea35ecb048b08cffe9f00cb4aa9ee86eccc63830748cf309c0f4"),
    "scenario 3": (1760, "505f210a9175f549289522acf3961d33f788ab26d2bbb7e03521c07916faf0a3"),
    "scenario 4": (5450, "6e973b0934597dcdacb01f2d0f1b6d57f2520fc00dea258ed0351d2611b4ed9a"),
    "scenario 5": (6770, "21877f4e30c3b301503492ca955e03912eb2a3371de68b5a582645f19e170e74"),
    "scenario 6": (6530, "a88dc6031fe225473f1b26b381ce745ca2ea7bfc83b4aff51216506541ba9b44"),
    "scenario 7": (6530, "309be298e433941db9ffd0ac924650886291c837c4d3bb2bf7113c2d780bb339"),
    "scenario 8": (8340, "b6698b074faf824151e61fbfd6bb5dafa51c99d487d3b1215bd2eb22d791849a"),
    "hot seat": (2070, "3b66b853f9dd90a79396f23489199f35157237f38388434f352c5b6956723a02"),
    "curse": (2280, "98bed78774d78e2e981d25615b26a2097eb2cb545faf378270c6e93c89816d6a"),
    "fireball": (2310, "f1773590d1a5556e4182a5762a526e8b3a5373ec498ae08492ed71f2e924d65b"),
    "game over": (3440, "cdd759ba18122504ce617b20588e2480f4301d75db29f90a9bb81857cc1c0814"),
    "alchemy": (1380, "db40455599b63587f1fe04a333d9206a7f6fcca15e174a4714981f76baadde3e"),
    "cave": (1620, "e06d14f89b2104cbd76223c8b8712e0efa49f2fd917b13eb7ff04a750ce856d4"),
    "gazebo": (1620, "16b2a7cd82e0bc5cbb8d972f270f0423ec3a7cd21a789fb6d0dc388b86436fa2"),
    "graveyard": (1620, "b23570427c8a9bad77f604dc4a2a1b416ea9517bc59ce2d9aabffcfea9963518"),
    "hut": (1380, "0d99a0ec2987db3ad04e635b08eef9c3310e0fe2c2922335deacccbde0603cfc"),
    "crystal": (1380, "b2e606e70c1504d5ecfc59cee49f9198ac7b367af6db412ef27a17a33e212450"),
    "obelisk": (1620, "078650b2a2dc98f01624c6df96799377122757c441aef6af671c4cff028297a3"),
    "sawmill": (1380, "b2cd7c70ef94cf7d3d092e60f1a86c54b89cd474dceba57973a45a31dddb527a"),
    "shrine": (1380, "2a1b3fdd02a8b2ecd81bdacf044b23c13d8d685ec50abebfbcd019d258c0ca62"),
    "expert": (2040, "3a580851495aebf6748d24f88d2fd56e63a2f6140de5f62527941910ed0a45b9"),
    "hire": (1760, "eb230f5ddd0585777bcadb16b68e3910571aa32eba3d197f1fd735517c6163f0"),
    "kingdom": (1800, "6c35f45146060fe78f35f8973d6f3b9dd4f537da746512cf8ee7f0a0023bfcde"),
    "guild 1999": (1700, "676782dc8688c78d05f988b31b981f9808d27f0b40adf7b3126536d23f919d28"),
    "guild 2000": (1700, "1e4fc1f12cf0de103d91adc1baf17c8bd7dae02491df03aab1ce04f1cb832f98"),
}
