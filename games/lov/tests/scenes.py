"""Cold starts with the original menus, device choices and isolated saves."""

import re
import struct

from common.replay import replay
from .smoke import BOOT, START, click, frame, fresh, key, pixels


def intro(exe, game, work):
    run = fresh(game, work, "intro")
    shots = {30000: "9062db5fba58", 41000: "d74c73e3e9f0", 54400: "f3df4b017ee4",
             93000: "7e2c7465e2e4", 115000: "60cde311eb4b"}
    trace = replay(exe, run, "".join(map(frame, shots)))
    for name in ("land2", "eagle", "dragon2", "mantarae"):
        assert f"rb {name}.fli " in trace
    for ms, digest in shots.items():
        pixels(run, ms, digest)
    for device, x in enumerate((55, 155, 252)):
        (run / "SNDDVR").unlink()
        trace = replay(exe, run, BOOT + frame(1200) + click(1400, x, 152) + frame(2450)
                       + click(2600, 48, 174) + frame(8200))
        assert (run / "SNDDVR").read_bytes() == bytes((0, device))
        pixels(run, 1200, "adeb7183b2e6")
        assert "frame 8200 module 1" in trace and re.search(r"peak [1-9]", trace)


def designer(exe, game, work):
    run = fresh(game, work, "designer")
    (run / "CHAR02.DAT").unlink(missing_ok=True)
    # Female elf, portrait controls, reroll, confirmation, name, general
    # store and smith. Save the character and select her in a new process.
    events = BOOT + click(1800, 208, 172)
    for ms, x, y in [
        (4900, 282, 140), (5400, 228, 185), (5800, 261, 35), (6050, 261, 45),
        (6300, 263, 56), (6550, 263, 68), (6800, 270, 77), (7050, 300, 40),
        (7300, 268, 9), (7550, 185, 185), (8000, 260, 88), (8600, 174, 106),
    ]:
        events += click(ms, x, y)
    events += key(9600, 38) + key(9800, 24) + key(10000, 47) + frame(10200) + key(10300, 28)
    events += (click(12000, 150, 120) + click(13000, 146, 52) + click(13500, 248, 153)
               + click(14100, 196, 67) + click(14600, 245, 153) + frame(15000)
               + click(15200, 270, 183) + click(16500, 282, 148) + frame(17900)
               + click(18000, 149, 60) + click(18400, 245, 153) + click(19000, 270, 183)
               + click(20400, 100, 76) + click(22000, 180, 91) + click(23400, 105, 63)
               + frame(24600))
    trace = replay(exe, run, events)
    assert "wb+ char02.dat" in trace and "frame 24600 module 1" in trace
    for ms, digest in [(10200, "f8345e4a9eed"), (15000, "547cdd2653d8"), (17900, "12eac5ab6739")]:
        pixels(run, ms, digest)
    record = (run / "CHAR02.DAT").read_bytes()
    assert len(record) == 24224 and record.startswith(b"lov\xff")
    trace = replay(exe, run, BOOT + click(1800, 128, 175) + frame(2890)
                   + click(3100, 100, 63) + frame(9870))
    assert trace.count("rb+ char02.dat ") == 2
    pixels(run, 9870, "af93a46eb84e")


def prepare(run, fields, device=1):
    # Each save is a DS snapshot ending immediately before the sound table.
    # The numbers are little-endian words. Keep the paired CHAR09 record.
    data = bytearray((run / "LOV1_1.SAV").read_bytes())
    assert len(data) == 0xD682
    for offset, value in fields.items():
        struct.pack_into("<H", data, offset, value)
    (run / "LOV1_1.SAV").write_bytes(data)
    (run / "AUTOLOAD").write_bytes(b"\1\0")
    (run / "SNDDVR").write_bytes(bytes((0, device)))


def inn(exe, game, work):
    enter = START + key(8500, 72, 1100)
    run = fresh(game, work, "food")
    prepare(run, {})
    trace = replay(exe, run, enter + click(10400, 80, 78) + click(11900, 142, 96)
                   + frame(12500) + click(12800, 244, 120) + frame(15100)
                   + click(16500, 200, 51) + click(17600, 244, 120) + frame(18600))
    assert trace.count("rb table.fcb") == 3
    for ms, digest in [(12500, "85f4150795b0"), (15100, "530f2772d0b5"), (18600, "9739e2fab586")]:
        pixels(run, ms, digest)

    # Room one costs 170 gold per week. Check the refusal, exact payment
    # and one coin left, then dismiss the message and leave the inn.
    for gold, digest in [(169, "607ccfb5171c"), (170, "170bb387ffcd"), (171, "f2c432ebd77c")]:
        run = fresh(game, work, f"rent{gold}")
        prepare(run, {0xB1F: gold})
        trace = replay(exe, run, enter + click(10400, 81, 95) + click(11900, 192, 70)
                       + click(13100, 240, 118) + frame(15000) + click(15600, 194, 120)
                       + click(18000, 83, 110) + frame(20500))
        assert "rb m04.fab" in trace and "rb surround.fcb" in trace
        pixels(run, 15000, digest)


def sentences(exe, game, work):
    for device, driver in enumerate(("speaker", "adlib", "roland")):
        run = fresh(game, work, driver)
        prepare(run, {0xF69: 1}, device)
        trace = replay(exe, run, START + frame(10900) + frame(29000) + key(30200, 72, 1800)
                       + key(33200, 77, 900) + frame(36000) + key(37000, 72, 2100)
                       + frame(40800))
        assert trace.count(f"rb {driver}.eff ") == 2 and f"rb {driver}.mus " in trace
        assert "rb court.fcb" in trace and "rb MAPU0009.DAT" in trace
        assert re.search(r"peak [1-9]", trace)
        if device == 2:
            assert re.search(r"MIDI [1-9]", trace)
        pixels(run, 29000, "f5e63a2c50d0")
        assert pixels(run, 36000) != pixels(run, 40800)

    for field, value in [(0xCB2C, 0), (0xCA72, 51)]:
        run = fresh(game, work, "reaper")
        prepare(run, {field: value})
        trace = replay(exe, run, START + frame(12400) + frame(20800)
                       + key(21500, 28) + frame(22800))
        assert "rb reaper.fcb" in trace and "rb tombst.fcb" in trace
        pixels(run, 20800, "341061a8210a")
        pixels(run, 22800, "99a020d9f299")


def discard_character(exe, game, work):
    """Revisit the intro and leave the dwarf designer without committing a slot."""
    run = fresh(game, work, "discard")
    before = {p.name: p.read_bytes() for p in run.glob("CHAR??.DAT")}
    trace = replay(exe, run, BOOT + click(1800, 206, 90) + frame(3230) + key(3430, 1, 100)
                   + frame(4600) + click(4800, 212, 174) + click(8050, 284, 121)
                   + click(8500, 260, 88) + click(9000, 143, 104) + click(9400, 260, 88)
                   + click(9920, 175, 104) + key(11300, 20) + key(11500, 45) + key(11700, 14)
                   + key(11900, 24) + key(12100, 50) + frame(12260) + key(12300, 28)
                   + click(14100, 253, 85) + click(16000, 245, 57) + frame(16600)
                   + click(17500, 243, 153) + click(19000, 170, 100) + frame(19500)
                   + click(20300, 243, 153) + click(22100, 273, 183) + click(23500, 173, 65)
                   + click(24800, 143, 91) + frame(26700))
    assert trace.count("load 0\n") == 2 and trace.count("load 1\n") == 3
    assert {p.name: p.read_bytes() for p in run.glob("CHAR??.DAT")} == before
    pixels(run, 12260, "4e8d6b9b3a70")
    pixels(run, 16600, "ce350c791fbd")
    pixels(run, 19500, "8e7cde7c6832")
    pixels(run, 26700, "3c4f0a8d6fc2")
