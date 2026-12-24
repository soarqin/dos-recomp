"""Exercise automatic and manual saves, cold loading and unit orders."""

from .campaign import LOAD, campaign
from .menus import menus
from .orders import orders
from .smoke import check as start, play

SYSTEM = [(21500, 300, 270, 2), (22100, 353, 350)]


def check(exe, game, work):
    run = start(exe, game, work)
    save = LOAD + SYSTEM + [
        (22700, 400, 290), (25200, 178, 90), (29400, 307, 192),
        (32000, 300, 270, 2), (32600, 353, 350), (33200, 400, 350),
        (33900, 369, 191), (40200, 318, 350),
    ]
    trace = play(exe, run, save, {
        15000: "2be71f21e9c4ffae", 32300: "897c70a9fbb1f03a",
        32900: "0ceacc95285f4f98", 33500: "18dec4465c7a2569", 42500: "7b331c02e313c759",
    })
    assert "0300 save01.dat" in trace and "exit 1 status 00" in trace
    assert (run / "SAVE01.DAT").read_bytes() == (run / "SAVE14.DAT").read_bytes()
    assert (run / "SAVEFS.IDX").read_bytes()[14:18] == bytes([1, 0, 0, 0])

    move = [(4600, 320, 310), (6800, 180, 90), (21500, 220, 142),
            (22200, 507, 290), (23600, 244, 180)]
    trace = play(exe, run, move, {
        22200: "95307488b2ccd599", 23200: "efc2a86e0531abb1", 25000: "bc0321c673c6edee",
    })
    assert "0200 save01.dat" in trace
    menus(exe, run)
    saves = campaign(exe, run)
    orders(exe, game, work, saves)
