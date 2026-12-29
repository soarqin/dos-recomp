"""Follow a new adventure into the castle and restore a DOS save after exit."""

from functools import reduce
from operator import xor

from common.replay import replay

from .routes import check_routes
from .scenes import CONTINUE, ending, side_events, survey
from .smoke import OPENING, frame, key, opening, prepare, verify_frame

CASTLE = "cbd499e67ccaedda6274085170ea548d0fcd612de8e62f26d4d5575f0184e7da"


def save_game(exe, run):
    original = bytearray((run / "DATA.002").read_bytes())
    original[2:4] = b"\xff\xff"
    original[1024:2048] = bytes(1024)
    (run / "DATA.002").write_bytes(original)
    (run / "ED1.INI").write_bytes(b"\xff")
    events = (OPENING + frame(180000) + frame(248000)
              + "".join(key(249000 + i * 500, 0x1C) for i in range(38))
              + frame(272000) + key(273000, 0x50, 750) + key(275000, 1) + frame(275500)
              + key(276000, 1) + key(277000, 0x42, 600) + frame(278000)
              + key(279000, 0x1C) + frame(280000) + key(281000, 0x1C) + frame(282000))
    trace = replay(exe, run, events, timeout=120)
    opening(run, trace)
    assert "CD play 7 at 74910 length 11879" in trace
    verify_frame(run, trace, 180000, 4, "e4cfa061201a4cc0995da00dd7a5d0bedc93ae6a2bce43182f89dc095c9fbf5f")
    verify_frame(run, trace, 248000, 5, "e7d679e51b7df344e175ef5304d8086a67a0752821b267d12b86033abb05956b")
    verify_frame(run, trace, 275500, 5, "784368633d38ca5252be5eeb664bad74b2e32d68b64a5e0c62c22787b2057120")
    verify_frame(run, trace, 282000, 5, CASTLE)
    assert (run / "SAVEFLAG.DAT").read_bytes() == b"\x01"
    data = (run / "DATA.002").read_bytes()
    slot = data[1024:2048]
    assert data[2048:] == original[2048:]
    assert slot[0x1FC:0x200] == b"DS-6"
    assert slot[-2:] == bytes([sum(slot[:-2]) & 255, reduce(xor, slot[:-2])])
    assert slot[9:12] == b"\x22\x20\x02"


def check(exe, game, work):
    run = prepare(game, work)
    save_game(exe, run)
    guard = key(23000, 0x50, 7000) + key(31000, 0x4B) + key(31450, 0x1C) + frame(33000)
    trace = replay(exe, run, CONTINUE + frame(22000) + guard)
    verify_frame(run, trace, 22000, 5, CASTLE)
    verify_frame(run, trace, 33000, 5, "e1dc9c16fa875c0dbea4399f9ec88666604da4033f70cf50109a80ecfb1043f4")
    print("Verified ED1 new game, cold load and castle guard", flush=True)
    data = (run / "DATA.002").read_bytes()
    # F9 reloads the slot in-game. Check equipment and change each of
    # the six system options before returning to the title in a new process.
    options = CONTINUE + key(23000, 67, 400) + key(25000, 28) + key(27000, 28)
    options += frame(28000) + key(29000, 63, 400) + key(31000, 1) + key(34000, 64, 400)
    options += "".join(key(36000 + i * 550, (28, 80)[i % 2]) for i in range(11))
    trace = replay(exe, run, options + frame(42500))
    verify_frame(run, trace, 28000, 5, CASTLE)
    verify_frame(run, trace, 42500, 5, "6ca09d43584e5462439d4b5530df3ca95dc6961be77274dd3c08d1b10d39f539")
    settings = (key(16000, 80) + key(16450, 80) + key(16900, 28)
                + "".join(key(18000 + i * 450, scan) for i, scan in enumerate((28, 80, 28, 80, 28)))
                + key(22000, 28) + key(24000, 1) + key(24450, 80) + key(24900, 28))
    trace = replay(exe, run, settings + frame(26700))
    assert "exit 3 4c00" in trace and (run / "ED1.INI").read_bytes() == b"\xfa"
    (run / "ED1.INI").write_bytes(b"\xff")
    side_events(exe, run, data)
    ending(exe, run, data)
    survey(exe, game, work, data)
    check_routes(exe, game, work, data)
