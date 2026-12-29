"""Menu-driven travel, dialogue and inventory cases from DOS save records."""

from common.dos import word
from common.replay import replay
from .scenes import prepare
from .smoke import START, click, frame, fresh, key, pixels


def position(cell, floor=0, direction=2):
    # Packed (y, x) map index, two 8.8 coordinates, heading in quarter
    # degrees, octant, and the signed 2.14 sine and cosine from 0200:0CBE.
    sine = (0, 0x4000, 0, 0xC000)
    fields = {
        0xACD: (cell & 255) * 256 + 128, 0xACF: (cell & 0xFF00) + 128,
        0xADB: cell, 0xADD: floor & 0xFFFF, 0xAFB: floor & 0xFFFF,
        0xAD1: direction * 360, 0xAD5: direction * 2,
        0xAD7: sine[direction], 0xAD9: sine[(direction + 1) % 4],
    }
    if floor < 0:
        # Below ground RUN uses the 128-row map and its own wall tables.
        fields.update({0x2616: 128, 0x2718: 0x26F8, 0x4F0C: 0x4F62})
    return fields


def visit(exe, game, work, name, fields, actions, shots):
    run = fresh(game, work, name)
    prepare(run, fields)
    trace = replay(exe, run, START + actions)
    assert "rb+ lov1_1.sav " in trace
    for ms, digest in shots.items():
        pixels(run, ms, digest)
    return trace


def business(exe, game, work):
    # Start one cell away and walk into the counter. RUN looks up the
    # business in its table at 9B50h. Slot 38 sells a stone for seven gold.
    for name, cell, facing, number, prompt, outcome in [
        ("guild", 0x1227, 0, 0, "1fd216c2723c", "bf5d6225c6aa"),
        ("army", 0x3151, 1, 2, "572ea248fe5f", "f18a0f3536bf"),
        ("trade", 0x4B2C, 3, 33, "eeeec2f0d278", "530505085d86"),
        ("stone", 0x7739, 0, 38, "64bbd73dfbe3", "6b25f6c6b451"),
    ]:
        end = 35000 if name == "army" else 30600
        actions = (key(8700, 72, 1700) + click(13200, 80, 77) + click(16000, 244, 120)
                   + click(19000, 244, 120) + frame(20500) + click(24500, 194, 120)
                   + click(28000, 80, 95))
        if name == "army":
            actions += click(31700, 244, 120)
        trace = visit(exe, game, work, name, position(cell, direction=facing),
                      actions + frame(end), {20500: prompt, end: outcome})
        assert f"rb h{number:02}.fab " in trace
        if number >= 25:
            assert "rb TITLE.EXE " in trace and "TITLE.EXE failed" not in trace

    trace = visit(exe, game, work, "tavern", position(0xA1C, direction=0),
                  key(8700, 72, 1700) + click(13200, 81, 88) + frame(15000)
                  + click(15700, 140, 72) + click(17600, 162, 55) + click(19300, 244, 120)
                  + frame(19800),
                  {15000: "d3fb251c679b", 19800: "7561a85391d5"})
    assert "rb infowork.fab " in trace


def travel(exe, game, work):
    for cell, floor, shot in [
        (0x1230, 0, "df9983f4564d"), (0x6C0A, 0, "e7bd21baf3ab"),
        (0x3B48, 1, "b8e1848b8312"), (0x7621, -1, "f703c6f80942"),
        (0x3846, -1, "75db185dbfdf"), (0x2922, -1, "6a16ccb3d1c9"),
        (0x5F11, -1, "617912d30056"), (0x3E30, -1, "804160cf88cb"),
    ]:
        trace = visit(exe, game, work, f"map{cell:04x}", position(cell, floor),
                      key(10400, 72, 1350) + key(14800, 59, 200) + key(15720, 59, 200)
                      + key(16640, 59, 200) + frame(17100) + key(18300, 61)
                      + key(21200, 62) + key(22800, 28) + frame(24800), {17100: shot})
        assert f"rb MAP{('G', 'F', 'U')[floor]}0009.DAT " in trace

    # Standing on the hatch causes a real floor change, unlike starting below.
    trace = visit(exe, game, work, "hatch", position(0x4D51),
                  key(8400, 59, 300) + key(9800, 72, 800) + key(11700, 61) + frame(13600)
                  + key(15400, 62) + key(19700, 64) + key(22500, 59, 250)
                  + key(24000, 59, 250) + frame(26500),
                  {13600: "d2065d146b4b", 26500: "8a080a11af93"})
    assert "rb MAPU0009.DAT" in trace and "rb spideru.fcb" in trace


def controls(exe, game, work):
    visit(exe, game, work, "map-rest", {},
          key(9000, 60) + frame(10000) + key(10800, 1) + key(12500, 63) + frame(13900)
          + click(14100, 104, 57) + key(18000, 64) + key(20300, 65) + key(21400, 66)
          + key(22800, 28) + frame(24300),
          {10000: "6df8f3c72cd5", 13900: "3da4772ae754", 24300: "c6a0c8075b40"})
    visit(exe, game, work, "turn", {},
          click(8700, 132, 166, 2) + "9880 m 221 161 0\n" + click(10700, 275, 160, hold=1520)
          + frame(13000) + click(13200, 281, 162, 2) + click(15100, 116, 150)
          + click(16200, 144, 154) + click(17700, 112, 166) + click(18900, 145, 165)
          + click(20300, 129, 184) + click(21200, 114, 183) + click(23100, 125, 153)
          + frame(24800), {13000: "67e15b6d9baa", 24800: "3daf401e1680"})
    run = fresh(game, work, "options")
    prepare(run, {})
    replay(exe, run, START + click(8600, 14, 191) + click(10100, 120, 60)
           + click(10600, 160, 60) + click(11500, 120, 101) + click(12000, 161, 104)
           + click(12500, 198, 103) + frame(13000) + click(13100, 200, 60)
           + frame(14500) + click(15800, 160, 156) + click(18500, 170, 100, 2)
           + frame(22000))
    assert (run / "SNDDVR").read_bytes() == b"\1\1"
    pixels(run, 13000, "c29e339fe725")
    pixels(run, 14500, "4dd2425e4f9e")

    for cell, shot, dropped in [(0x2039, "8d05f3fb12e8", "520e33a3c75a"),
                                (0x2C3A, "b8d2355cd3d7", "843828c9a900")]:
        visit(exe, game, work, f"item{cell:04x}", position(cell),
              click(9150, 14, 167) + frame(9800) + click(10200, 290, 82)
              + click(11800, 14, 167) + click(13200, 298, 190) + "14600 k 0 0 29\n"
              + key(14700, 28) + "15080 k 0 0 157\n"
              + click(17000, 135, 117, hold=1400) + frame(17700)
              + click(19800, 120, 150, 2) + frame(21700),
              {9800: shot, 17700: "7bb73bf3e4f1", 21700: dropped})


def conversation(exe, game, work):
    run = fresh(game, work, "conversation")
    replay(exe, run, START + frame(25300) + click(26500, 69, 151) + click(28000, 130, 167)
           + frame(29000) + click(34500, 70, 160) + frame(35400) + click(35500, 132, 150)
           + frame(39200) + click(42500, 69, 191) + frame(45000))
    for ms, digest in [(25300, "3efcc2e4205a"), (29000, "9c97abf8f2d8"),
                       (35400, "3b6a796cb351"), (39200, "865cdfe0a634"), (45000, "ae829281552a")]:
        pixels(run, ms, digest)


def promotion(exe, game, work):
    # Take a real contract, leave the counter and save it in slot two.
    run = fresh(game, work, "promotion")
    prepare(run, position(0x1227, direction=0))
    (run / "LOV1_2.SAV").unlink(missing_ok=True)
    trace = replay(exe, run, START + key(8700, 72, 1700) + click(13200, 80, 77)
                   + click(16000, 244, 120) + click(19000, 244, 120) + click(24500, 194, 120)
                   + click(28000, 80, 110) + click(31400, 14, 191) + click(33500, 160, 140)
                   + click(35100, 127, 64) + frame(37000))
    assert "wb+ lov1_2.sav" in trace
    slot = run / "LOV1_2.SAV"
    record = bytearray(slot.read_bytes())
    assert len(record) == 0xD682
    assert word(record, 0xD430) == 0 and word(record, 0xB1F) == 138
    assert (run / "AUTOLOAD").read_bytes() == b"\x02\0"

    # Put the assigned object on the player's tile. Pickup, walking to
    # the guild and handing it in use ordinary inputs after a cold load.
    obj = word(record, 0xD439)
    assert obj == 0x8A44 and record[obj + 11] == 0x1B
    record[obj + 2:obj + 6] = record[0xACD:0xAD1]
    record[obj + 6:obj + 8] = record[0xADB:0xADD]
    slot.write_bytes(record)
    turn_in = START + click(8700, 14, 167) + frame(9900) + key(10700, 72, 1000) + click(13600, 80, 77)
    trace = replay(exe, run, turn_in + frame(15800) + click(18100, 193, 120) + frame(21200))
    assert "rb guild01.fab" in trace
    pixels(run, 9900, "f8a70e62a8d4")
    pixels(run, 15800, "9d1fcf3ea693")
    pixels(run, 21200, "b822f5516c2c")

    # Isolate the fifth promotion. The saved assignment and its completion
    # flag are reconstructed from the guild table, without the earlier jobs.
    record[0xBB8] = 4
    guild = 0xA119
    record[0xD42E:0xD434] = bytes((4, 0, 4, 0, record[guild + 12] + 1, 0))
    record[0xD437] = record[obj + 11] = record[obj + 12] = record[guild + 17]
    record[0xD43B:0xD43D] = record[guild + 26:guild + 28]
    record[0xD477:0xD479] = b"\xff\xff"
    slot.write_bytes(record)
    trace = replay(exe, run, turn_in + frame(16500) + frame(39000) + frame(65000), special=True)
    assert "rb magician.fcb" in trace and "rb adlib.mus" in trace
    pixels(run, 16500, "22168d7904b7")
    pixels(run, 39000, "fba760d4bb90")
    pixels(run, 65000, "49d3da85be70")
