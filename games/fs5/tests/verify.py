"""Exercise the original menu, opening, player and enemy actions and campaign saves."""

import struct

from common.dos import word
from common.replay import directory
from ..generate import package_assets
from . import campaign, smoke
from .smoke import FIELD, MENU, TITLE, click, clicks, load, play


def check(exe, game, work):
    smoke.check(exe, game, work)
    run = directory(work, "field-")
    package_assets(game, run)
    config = clicks((500, 454, 190), (1600, 310, 205), (3000, 315, 190, 2))
    trace = play(exe, run, config, {1150: "a53615fb8357d05f", 4300: "4e0bddf384a3bf09"})
    assert "MIMIC 0300 mconf.dat 12" in trace
    assert (run / "MCONF.DAT").read_bytes() == (game / "MCONF.DAT").read_bytes()
    music = TITLE + clicks((9400, 320, 370), (10400, 320, 350), (13300, 100, 50),
                           (15800, 100, 170), (19400, 310, 220, 2))
    trace = play(exe, run, music, {14400: "0d3bd0e93a2d80a0", 17200: "937a10c3cf285747",
                                  24200: "6e84d596ae435ba0"})
    assert "CD play 4795 length 9242" in trace and "CD play 63159 length 12830" in trace
    opening = TITLE + click(9400, 320, 330) + campaign.advance(14500, 64501)
    play(exe, run, opening, {20600: "a7ec8941af69c2e0", 32600: "df29fd009f69181b",
                             50600: "76b95975f929f537"})
    play(exe, run, campaign.ATTACK, {31000: "34fdd40af29995ff", 34000: "2f8f564d184c042f",
                                     39500: "daf7c49a6a09ae2e"})
    simplified = load(15) + MENU + clicks(
        (24000, 390, 330), (25300, 446, 330), (27600, 253, 130), (28300, 253, 170),
        (29000, 253, 210), (29700, 253, 250), (31000, 310, 190, 2), (32000, 310, 190, 2),
        (33000, 310, 190, 2), (34000, 315, 202), (35200, 477, 268), (36200, 317, 168),
    )
    play(exe, run, simplified, {30100: "f532d385e16a989b", 37000: "1c5da4dbd2a6e29d",
                                39500: "8668fdd5e706d680"})
    overview = load(15) + MENU + clicks((24100, 390, 270), (26300, 315, 180),
                                       (28500, 310, 200, 2), (29800, 350, 220, 2), (30900, 390, 290))
    play(exe, run, overview, {25300: "97f7157c74323a9a", 27400: "968e58e1c239396b",
                               32200: "c63058733d146f1f"})
    items = load(15) + FIELD + clicks((23000, 315, 202), (24500, 477, 310), (26500, 300, 89))
    play(exe, run, items + clicks((28600, 277, 69), (30700, 316, 202)), {
        25700: "31e0b5312879ac53", 27500: "1722b9c34d33d4b7", 31400: "21f6a4ddfbaabfc1",
    })
    sell = items + clicks((28600, 277, 90), (30800, 384, 250))
    play(exe, run, sell, {
        29600: "f79df03ca2550bd2", 31500: "d166b5a2e94a6876",
    })
    reload_slot = load(15) + MENU + clicks((24100, 390, 330), (25300, 442, 290),
                                           (28100, 200, 350), (29500, 390, 190))
    trace = play(exe, run, reload_slot, {31100: "77b3ef7671216280", 35600: "fd82b921f181b9ad",
                                        38700: "7b95db0066b341ce"})
    assert "exit 2 0000 next 1" in trace and trace.count("load 2\n") == 2
    end_turn = load(15) + MENU + clicks((24100, 390, 230), (25200, 416, 190))
    trace = play(exe, run, end_turn + campaign.advance(26300, 63501, 1100), {
        35000: "4c646361c2302e87", 67000: "795688b73cf56373",
    })
    assert "MIMIC 0300 save14.dat 10634" in trace
    assert word((run / "SAVE14.DAT").read_bytes(), 20) == 2
    # Give the leader 99 experience and leave the adjacent enemy on one HP.
    path = run / "SAVE14.DAT"
    data = bytearray((game / "SAVE14.DAT").read_bytes())
    (run / "SAVEFS.IDX").write_bytes((game / "SAVEFS.IDX").read_bytes())
    struct.pack_into("<H", data, 3686 + 34, 99)
    struct.pack_into("<H", data, 4936 + 32, 1)
    path.write_bytes(data)
    play(exe, run, campaign.ATTACK, {35500: "72bd52eb19a207c3"})

    # Start a new enemy turn with both leaders vulnerable.
    data = bytearray((game / "SAVE14.DAT").read_bytes())
    for at in (3686, 3736):
        for field in (32, 38, 44):
            struct.pack_into("<H", data, at + field, 1)
    for at in (4686, 4786, 4936):
        struct.pack_into("<H", data, at + 36, 75)
        struct.pack_into("<H", data, at + 44, 60)
    path.write_bytes(data)
    trace = play(exe, run, end_turn + campaign.advance(26300, 48300, 1000), {
        47000: "c1652f242772b358", 60000: "af6367f687b64504",
    })
    assert "MIMIC 0202 gameover.gem" in trace and "exit 2 0000 next 0" in trace
    campaign.north_gate(exe, game, run)
    campaign.check(exe, game, work, simplified, sell, end_turn, overview)
