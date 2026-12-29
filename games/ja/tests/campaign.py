"""Isolated saves for normal calendar loads and first-day tactical play."""

from common import replay
from .calendar import BRIEFING
from .smoke import TITLE, click, frame, key


def frontier(slot):
    data = bytearray(slot)
    # 44B9B0 reads sixty nine-byte strategic records. The low bit at
    # 437928 denotes control. Leave Santino's base and the home sector intact.
    for i in range(1, 59):
        p = 0x2534 + i * 9
        data[p] |= 1
        data[p + 1] = 0
        data[p + 2] = 1
    data[0x5144] = 58  # 687784 counts sectors taken, 687788 counts losses.
    return data


def deploy(sector):
    row, col = divmod(sector - 1, 10)
    briefing = BRIEFING
    if sector != 1:
        briefing += click(2730, 156, 74) + click(2810, 150, 72)
    return (briefing
            + click(3050, 25 + col * 30, 16 + row * 23)
            + click(3180, 294, 184) + click(3290, 148, 69) + click(3400, 294, 184)
            + click(3520, 294, 185) + click(3680, 228, 100))


def survey(sector):
    return (deploy(sector) + "4490 f\n4500 m 0 100 0\n4620 m 0 0 0\n"
            "4770 m 319 0 0\n5010 m 319 199 0\n5240 m 0 199 0\n"
            "5460 m 160 100 0\n5500 f\n"
            + key(5550, 81) + "5650 f\n" + click(5720, 207, 124, 2)
            + "5870 f\n5900 q\n")


HOME = (BRIEFING + click(2810, 296, 130) + click(2950, 293, 185) + click(3100, 148, 70)
        + click(3250, 294, 184) + click(3390, 294, 185) + click(3650, 228, 100))
RESUME = TITLE + click(770, 222, 102)


def quick_save(exe, run):
    script = (HOME + click(4300, 215, 8) + click(4430, 72, 166) + "4480 f\n"
              + click(4590, 226, 102) + "4720 f\n4723 q\n")
    replay.replay(exe, run, script)
    frame(run, 4480, "1786e4dd6ca24257ba9a975f6a91c6e531da14fa27c484b34cfba7bf60c169b6")
    if (run / "quick.sav").stat().st_size != 103732:
        raise AssertionError("Unexpected quick save size")
    before = (run / "frame4720.bmp").read_bytes()
    move = (RESUME + "1200 f\n" + click(1260, 197, 100) + click(1370, 197, 100)
            + "1580 f\n" + click(1740, 187, 6) + "1820 f\n1823 q\n")
    replay.replay(exe, run, move)
    if (run / "frame1200.bmp").read_bytes() != before:
        raise AssertionError("Quick load did not reproduce the saved tactical screen")
    frame(run, 1580, "7fa9e2d88c0fc92e28410ce309d1eb87cfc7582db5714fdde48da97f5ee76957")
    frame(run, 1820, "8dac3ccbd14e869d4741fee49f63d109b68856ce95aba67ce4c4d4a8a9e8bb40")
    print("Restored the quick save, moved Gary and opened the strategic map")


def firefight(exe, run):
    # Scroll west, walk to the boundary, transfer from 60 to 59,
    # aim at the sentry, fire and let the enemy take the next turns.
    script = (RESUME + click(1240, 0, 97, 0) + click(1370, 165, 93, 0)
              + click(1500, 72, 94) + click(1640, 72, 94) + click(2850, 96, 7)
              + click(2930, 90, 29) + click(3300, 98, 73, 2)
              + click(3450, 98, 73) + click(3680, 98, 73) + "3980 f\n"
              + click(4100, 65, 8) + "4270 f\n4620 f\n"
              + "".join(click(4900 + i * 710, 64, 8) for i in range(8))
              + "10200 f\n10210 q\n")
    replay.replay(exe, run, script)
    frame(run, 3980, "56cf3fedeafe64c683b2d3b87d581efea35382bc38927d22a5cf54f4e91b3306")
    frame(run, 4270, "5f4bec3284b72e49d793e30593e0b20b1b07704e58fda6f561af9ea2352213d1")
    frame(run, 4620, "347bc8cf84f0c4e011d7f6c8c8c5bd911069c5f7ec0f75828399a92dd65c3c15")
    frame(run, 10200, "b0c119c31979a2f6321423d9c00fc3ad333c2c55878ecd6963f67b9ae58540d2")


def headquarters(exe, run):
    # An all-friendly map omits two briefing messages. The game still
    # requires a deployment choice and loads the sector from the map.
    script = (deploy(1) + click(4300, 215, 8) + click(4430, 72, 166)
              + "4480 f\n" + click(4590, 226, 102) + "4720 f\n4723 q\n")
    replay.replay(exe, run, script)
    if (run / "quick.sav").stat().st_size != 103732:
        raise AssertionError("Missing headquarters quick save")
