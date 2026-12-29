"""Extra menu and campaign paths from the original installation."""

from common.replay import replay
from .smoke import LOAD, MENU, click, expect, frame, key, stage


def inspect_party(exe, game, work):
    run = stage(game, work)
    events = LOAD + click(12600, 202, 34) + frame(13200) + click(13500, 271, 15)
    events += click(14400, 275, 101, 2) + frame(15000) + click(15400, 197, 11)
    events += click(16500, 239, 25, 2) + frame(17000) + click(17500, 68, 77) + frame(18200)
    events += click(19000, 30, 72) + click(20000, 189, 81) + click(21000, 307, 159)
    trace = replay(exe, run, events + frame(21600))
    assert "PCM 95420 1024" in trace
    # Equipment, attack cooldown, response to touching the grave, statistics.
    expect(run, {13200: "f4e567e78f21cf5f8c95", 15000: "df685dba9d044f49000b",
                 17000: "eda5776513526bc8da67", 18200: "ffc60cfdf6d1058e8c3e",
                 21600: "e751f9aa4cbc54d532a8"})


def camp(exe, game, work):
    run = stage(game, work)
    events = LOAD + click(12700, 304, 185) + frame(13500)
    # The zero answer changes the question to D, column 8, row 2.
    # Use normal number keys and Return for both manual prompts.
    for start, scans in ((14000, (11,) * 5), (17000, (2, 2, 9, 11, 5))):
        for i, scan in enumerate(scans):
            events += key(start + 200 * i, scan)
        events += frame(start + 1000) + key(start + 1200, 28) + frame(start + 1800)
    events += click(19300, 304, 185) + frame(20100)
    # Memorize a spell, change spell level, select the priest, prepare a
    # blessing, then toggle sound and switch health bars to numbers.
    events += click(21000, 50, 54) + frame(21600) + click(22100, 34, 25) + frame(22800)
    events += click(23300, 36, 112) + frame(23900) + click(24500, 138, 110)
    events += click(25600, 46, 39) + click(26500, 278, 96) + frame(27200)
    events += click(27600, 42, 24) + frame(28200) + click(28900, 137, 112)
    events += click(29700, 130, 69) + frame(30200) + click(30800, 135, 85) + frame(31400)
    replay(exe, run, events)
    expect(run, {13500: "08c3258dc27b4c3a009e", 15000: "5300366f641ab04b5b0e",
                 15800: "a0ee33796662d4789566", 18800: "5e7ca7ba122f7e9f8c58",
                 20100: "4002120129d2f2fbdb15", 22800: "933a929aac51febfc649",
                 23900: "bf81fc7e6e8432f71a38", 27200: "b1ee5cb39b14ace5af70",
                 28200: "57f0ab246164fcb1c170", 31400: "bff27c46a83643239fe6"})


def menus(exe, game, work):
    run = stage(game, work)
    events = MENU + click(2500, 134, 140) + frame(3000) + click(3400, 155, 186)
    events += frame(4200) + click(4800, 134, 155) + frame(5500)
    trace = replay(exe, run, events)
    assert "rb TRANSFER.SAV failed" in trace and "exit 4c00" in trace
    expect(run, {3000: "5e2a7980ee23a3a02876", 4200: "a8d69568dd88b5ef69e4"})

    run = stage(game, work)
    events = MENU + click(2500, 140, 125) + click(3850, 30, 78) + click(4650, 200, 85)
    events += click(5600, 165, 85) + click(6600, 170, 86) + click(7600, 194, 80)
    events += click(8500, 200, 75) + frame(9200) + click(9500, 156, 71) + frame(10000)
    events += click(10200, 175, 71) + frame(10900) + click(11100, 169, 153)
    events += click(11400, 156, 71) + click(12100, 209, 72) + click(13000, 162, 89)
    replay(exe, run, events + click(15000, 160, 72) + frame(15800))
    # Strength 15 -> 16 -> 15, then browse the portrait selection.
    expect(run, {9200: "2daa922cc305960975ee", 10000: "38c1f69971ef713de8f4",
                 10900: "369a2ca9d3c4e03bc753", 15800: "30d370288d5c8690b666"})
