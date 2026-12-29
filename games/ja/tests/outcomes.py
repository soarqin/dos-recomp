"""Prepare saved campaign conditions and let the DOS program resolve them."""

import struct

from common import replay
from .calendar import LOAD, SLEEP
from .campaign import HOME, RESUME
from .smoke import click, frame


def payroll(exe, run, cash):
    data = bytearray((run / "game0.sav").read_bytes())
    struct.pack_into("<i", data, 0x50F0, cash)
    (run / "game0.sav").write_bytes(data)
    events = HOME.replace(click(3390, 294, 185), "3340 f\n" + click(3390, 294, 185))
    replay.replay(exe, run, events + "4410 f\n4413 q\n")
    day = run / "DAY.SAV"
    if cash < 595:
        frame(run, 3340, "8e3a16215806de2ff399507275ad2528000ebaba5a4354a1eed6340f51ef7f16")
        if day.exists():
            raise AssertionError("Deployed without meeting payroll")
    else:
        if struct.unpack_from("<iii", day.read_bytes(), 0x50F0) != (cash, cash - 595, -595):
            raise AssertionError("Unexpected balance after deployment")
        frame(run, 4410, "93660d5685d09597a89a31a52582c6d94dadc25ea0d608682c7b01ee1a4179ce")


# The quick save has no slot description and includes 48 actor records
# instead of eight. 423897 through 42390E write these tables in order.
SECTORS = 2 + 48 * 512 + 60 * 90
STATE = SECTORS + 60 * (9 + 177)


def evening(exe, run, outcome):
    path = run / "quick.sav"
    data = bytearray(path.read_bytes())
    # 41371F rolls over minutes and 41376E ends the day after twelve hours.
    struct.pack_into("<BBBI", data, STATE + 0x154, 11, 59, 6, 719)
    if outcome == "win":
        # After the event at 46E68D. 401710 checks the state at dusk.
        data[STATE + 0x122] = 2
        struct.pack_into("<i", data, STATE + 0x68, 0)
    if outcome == "loss":
        # 45FC9E checks the plague flag and looks for surviving trees.
        data[STATE + 0xAA] = 1
        data[SECTORS + 59 * 9 + 6] = 0
    path.write_bytes(data)
    if outcome == "report":
        replay.replay(exe, run, RESUME + "3020 f\n" + click(3120, 148, 75)
                      + click(3410, 279, 183) + "3900 f\n" + click(3980, 291, 175)
                      + "4240 f\n" + click(4400, 160, 105) + click(5700, 64, 149)
                      + click(5820, 64, 149) + "6660 f\n6663 q\n")
        frame(run, 3020, "bb754f0152f4efc0fcdb06bacac4fc345784b73e02f2167a21026eaaf07951ba")
        frame(run, 3900, "677ccfe4fbbec473de3d59788e4d81a2c9df5bb578946935b6946e2e9f294fc5")
        frame(run, 4240, "ef3d9d8aadd454078489b7ba57be8e62ea671de6e70b0247b6bcdbbb80e835e8")
        frame(run, 6660, "7345289dd14ac46a936ae33e357b8c59ed3e9165a71e30ddefca6bbb7649ef9d")
        record = (run / "OFFICE.SAV").read_bytes()
        if len(record) != 39976 or record[:2] != b"\x01\0":
            raise AssertionError("Missing end-of-day sector record")
        return record
    events = "".join(click(3120 + i * 180, 147, 75) for i in range(12))
    if outcome == "win":
        replay.replay(exe, run, RESUME + "3020 f\n" + events + "5400 f\n6230 f\n12500 f\n12510 q\n")
        frame(run, 3020, "4381b3093a3b1a098fdb8a014819388d3606c21e5bdbab3b66c2a0d9fa9f0d17")
        frame(run, 5400, "8be4b3453f08765d4a0f4ab0b71162e75c8bb1c820d27322de4cba15c9459d34")
        frame(run, 6230, "6a68ece8aa2bbdc745ba0b2796297abd6011d8c0ed1e4dc147ea28805f835c97")
        frame(run, 12500, "2741a6ee76af4d2867e752a0f5002a67b1182dbf3f1dff37a0b4294109f195af")
    else:
        replay.replay(exe, run, RESUME + "3020 f\n" + events + "5400 f\n10100 f\n10110 q\n")
        frame(run, 3020, "2878ded51dae93a72819986ef62e9e4ab233f4280145e858bf0ddf75984df534")
        frame(run, 5400, "fd0994c648a6e9f3238b86afedf2b738281d609eba1fbf2e1c81a634fa7a6a85")
        frame(run, 10100, "54f1953655f4d9bb438e80820ea538b036cce1335ff989af22194ddb9c29c3a8")


def guide(exe, run, accept):
    # This calendar save includes the sector 60 record from yesterday.
    script = (LOAD + SLEEP + click(2490, 155, 72) + click(2750, 149, 72)
              + click(2910, 143, 70) + "3050 f\n" + click(3150, 221 if accept else 157, 99)
              + click(3520, 293, 130) + click(3680, 294, 185) + click(3820, 153, 87)
              + click(3980, 294, 185) + click(4130, 294, 185) + click(4350, 228, 100)
              + "5100 f\n5103 q\n")
    replay.replay(exe, run, script)
    frame(run, 3050, "b3a901b48caa73205c1b25857de582d9c0e1304072cf228b1a3d20fedf920d8c")
    if accept:
        frame(run, 5100, "d1c612c4cdf2d7d7269c17ab2d9813b6ef248bd751b872e02fad07dba59821c5")
    else:
        frame(run, 5100, "359199fd9c7396e8f17358bd74f409d2c73937d818499a78f074508caacbe92b")
