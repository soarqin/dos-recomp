"""Save on the map, exit to DOS and reopen slot one from the title menu."""

from common import replay

from .campaign import survey
from .smoke import LOAD, PAY, play, stage
from .smoke import check as smoke

SAVE = PAY + [(22300, 11, 174), (23000, 220, 270), (23700, 211, 226), (24300, 370, 407)]
SIZES = {"WORLD": 83466, "HEROS": 6004, "TRIBE": 12320, "LPORD": 62, "ETCDT": 42, "MOVDT": 560}


def check(exe, game, work):
    smoke(exe, game, work)
    run = stage(game, work)
    trace = play(exe, run, SAVE + [(25400, 210, 344), (26100, 372, 307)], {
        23500: "8453db7da75b1fed9cb83497bf124c465c9533a363e42185ee486ce065f16f02",
        24700: "9956e395413e3a285f189d98e4c5b1ea0b9a84aa8724a591fc528335b182049b",
    }, stop=30000)
    assert "exit 6 4c00" in trace
    for name, size in SIZES.items():
        path = f"XM/KP{name}1.DAT"
        assert "wb+ " + path in trace and (run / path).stat().st_size == size
    trace = play(exe, run, LOAD + [(11200, 12, 175), (11800, 210, 344), (12500, 372, 307)], {
        8700: "79d779abe6c0a7b9b8ea3671b3eb38aec9d5b3d83a9a82514728853516ef5806",
        11000: "69efbf32f47cc9e2df406971908560e0e5f169cb4fcefb05d8788c672bdbd0e0",
        14600: "e21b665e82d1653c15fb078b3cf7a004303e4e0f665f91eca7dd1a1562d94d8a",
    }, stop=16000)
    assert "exit 6 4c00" in trace
    assert all(f"rb XM/KP{name}1.DAT" in trace for name in SIZES)
    print("Verified slot one, cold reload and exit to DOS")
    survey(exe, game, work, run, SIZES)
    if replay.coverage_dir is not None:
        ending(exe, game, work)


def ending(exe, game, work):
    # Exercise ENDING after CHECKSYS. Normally CT writes the four-byte
    # marker when a campaign ends and passes control back to KOEI.BAT.
    run = stage(game, work)
    marker = run / "XM/ENDID.INF"
    marker.write_bytes(b"END" + bytes(5))
    trace = play(exe, run, [], {
        1000: "22e00f050391e6ca2ca5d79a87ea3fa2c5c1c3811e202b1bbbd1b188aebe3fb6",
        5000: "3d21e87988efbe6375e4812a7c8efb7f92cdea4ea257dd47bf14b8364c56d5ae",
        12000: "7ff5c94040cf67fc5eb02050cc7c8087175d21eca660aaed7a5027ddc364aa21",
    }, modules="01237", stop=22000, ending=True)
    assert "exit 7 4c00" in trace and marker.read_bytes() == bytes(8)
