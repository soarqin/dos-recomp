"""Regression routes through the title and both supplied campaign states."""

from common.replay import directory
from . import combat, inventory, smoke
from .smoke import MENU, SYSTEM, click, clicks, field, package_assets, play


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "campaign-")
    package_assets(game, run)
    play(exe, run, field(15), {
        12500: "3bafb690d0ae470c",
        15000: "4091af2ebdf8016c",
    })
    end_turn = clicks((14700, 350, 220, 2), (15400, 395, 230), (16100, 380, 190))
    trace = play(exe, run, field(15) + end_turn + combat.advance(17200, 57500),
                 {16700: "b8bac9a0cd68d1b1", 58000: "e0cc09bc4a34a708"})
    assert "MIMIC 0300 save14.dat 16234" in trace
    play(exe, run, click(7600, 320, 330) + "".join(
        click(t, 300, 185) for t in range(8600, 18000, 500)
    ), {
        8350: "dbf0119768780f50",
        13000: "9d69bc8e146bdb7e",
        18500: "b9b72e29b373f374",
    })

    play(exe, run, clicks((7600, 320, 330), (8600, 310, 190)) + combat.advance(9600, 76000),
         {42000: "702e6c4fb89ae74f", 51000: "00e499f019d88a8b", 74000: "f74c02b1e7ac8b12"})
    play(exe, run, clicks((7600, 320, 370), (8100, 319, 350), (8800, 255, 130),
                          (9300, 255, 170), (9800, 255, 210), (10300, 255, 250),
                          (10900, 310, 220, 2)), {10600: "88f630e9ede55fc7"})
    trace = play(exe, run, clicks((7600, 320, 370), (8100, 319, 330), (9700, 150, 70),
                                  (11800, 140, 230), (13900, 130, 302), (16000, 140, 200, 2)),
                 {12800: "e1c2fce81832f84b"})
    for track in ("02", "10", "14"):
        assert f"rb fs{track}.mid " in trace
    # Begin a fresh campaign copy after the game's automatic end-turn saves.
    package_assets(game, run)
    play(exe, run, field(1) + clicks((14700, 300, 207), (15300, 502, 269),
                                     (16100, 305, 145), (18000, 354, 145)),
         {15700: "2e425d4b034a2815", 17700: "5fc0a0a69aca533c", 18900: "60470606e023a09d"})
    for y, expected in (
        (270, {16000: "26ad3066ae018921", 17600: "e79e176281ed9d24"}),
        (290, {16000: "61e404ad75d81037", 17600: "5ecb5350523f30ac"}),
    ):
        play(exe, run, MENU + clicks((15400, 395, y), (17000, 300, 187)), expected)
    play(exe, run, MENU + clicks((15400, 395, 310), (18500, 280, 105), (20200, 330, 230)),
         {17900: "95cf8ec7f1d45ece", 21000: "abaa0a763b31ca44"})
    play(exe, run, SYSTEM + clicks((16100, 440, 330), (18400, 200, 100))
         + combat.advance(19600, 26700), {17800: "c6277e7b02ffc0bb", 19200: "63f5d8ecda241aa3", 22300: "788e025e4220164b"})
    for y, expected in (
        (290, {16200: "94a4221e7a2d4767", 17800: "31c8a6ea032abbe9"}),
        (310, {16200: "8b6eafdb73772dd3", 17800: "fd8334ce66a6bf5c"}),
        (330, {16200: "b5cdf6a9b99ce963", 17800: "3b6e9a456c971bf4"}),
        (350, {16200: "df6c90756c1cc670", 17800: "08fb361b421d7cf5"}),
    ):
        play(exe, run, field(1) + clicks((14700, 300, 207), (15300, 505, y),
                                         (16400, 270, 205)), expected)
    original = (run / "SAVE00.DAT").read_bytes()
    inventory.check(exe, run, original)
    combat.skirmishes(exe, run, original)
    combat.stages(exe, run, original)
    combat.transitions(exe, run, original)
    combat.ending(exe, run, original)
