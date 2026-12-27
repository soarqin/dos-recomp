"""Exercise disc access, saves, battles, campaigns and local multiplayer."""

import hashlib
import subprocess

from common import replay
from common.dos import checked_file, dos_file
from . import ending, paths, smoke


def encounter(data, x, y):
    """Move a wandering stack to clear grass southwest of Gwenneth."""
    src, dest = ending.tile(x, y), ending.tile(31, 22)
    if data[src + 9] != 0x98 or data[dest + 9] or any(data[dest + 10:dest + 12]):
        raise AssertionError("Unexpected tutorial object layout")
    save = bytearray(data)
    # Keep terrain, flags and addon links at their original coordinates.
    for off in (2, 3, 4, 5, 9):
        save[src + off], save[dest + off] = save[dest + off], save[src + off]
    return save


def check_media(exe, work):
    """Reject missing and wrong media without waiting for a keypress."""
    dest = replay.directory(work, "media-")
    binary = replay.stage_binary(exe, dest)
    (dest / "replay.txt").write_text("5 q\n", encoding="ascii")
    cd = dest / "CD"
    cd.mkdir()
    for error in (b"Cannot open CD/HEROES2.cue", b"Cannot mount ISO 9660"):
        result = subprocess.run([binary, "--replay"], cwd=work, capture_output=True, timeout=10)
        if result.returncode != 1 or error not in result.stderr:
            raise AssertionError(result.stderr[-300:])
        if not (cd / "HEROES2.cue").exists():
            (cd / "HEROES2.cue").write_text(
                'FILE "Track01.iso" BINARY\nTRACK 01 MODE1/2048\nINDEX 01 00:00:00\n',
                encoding="ascii",
            )
            (cd / "Track01.iso").write_bytes(bytes(2048 * 18))


def check(exe, game, work):
    check_media(exe, work)
    dest = smoke.check(exe, game, work)
    slot = dest / "GAMES/TUTORIAL.GM1"
    tutorial = slot.read_bytes()
    intro = smoke.play(exe, dest, "movie", [])
    if "pcm=0 " in intro or "peak=0 " in intro or "first=42" not in intro:
        raise AssertionError("No movie audio or menu music")

    # Right-button information, kingdom overview, puzzle and digging.
    overview = [(700, 240, 236, 2), (740, 241, 205, 2), (788, 110, 299, 2),
                (820, 246, 426, 2), (869, 26), (962, 1), (1090, 37), (1240, 1),
                (1320, 25), (1430, 1), (1510, 32)]
    smoke.play(exe, dest, "overview", smoke.LOAD + overview)
    hire = [(705, 114, 305), (742, 114, 305), (870, 28), (975, 584, 189),
            (1040, 584, 189), (1170, 101, 120), (1280, 491, 309), (1410, 28)]
    exchange = [(1610, 85, 122), (1740, 83, 192), (1870, 28), (2100, 438, 159),
                (2280, 28), (2440, 1), (2600, 1), (2700, 146, 274), (2780, 146, 274),
                (3030, 106, 288), (3160, 540, 288), (3320, 1), (3420, 37)]
    smoke.play(exe, dest, "exchange", smoke.LOAD + hire + exchange)
    # The chest adds 1,000 before the 2,500 gold recruitment check.
    for gold in (1499, 1500, 1501):
        save = bytearray(tutorial)
        save[872:876] = gold.to_bytes(4, "little")
        slot.write_bytes(save)
        smoke.play(exe, dest, f"gold{gold}", smoke.LOAD + hire)
    slot.write_bytes(tutorial)

    advance = [(680, 18), (740, 28), (1040, 31), (1120, 28), (1200, 28)]
    smoke.play(exe, dest, "day", smoke.LOAD + advance)
    saved = "ad8e2250836002cb76c59fd73a9b1f21b748b404679554b0222500cbfbda643f"
    if hashlib.sha256(slot.read_bytes()).hexdigest() != saved:
        raise AssertionError("The next turn was not saved")
    (dest / "GAMES/AUTOSAVE.GM1").unlink()
    castle = [(690, 580, 192), (730, 580, 192), (880, 228, 165), (990, 400, 282),
              (1080, 87, 122), (1225, 84, 127), (1330, 28), (1566, 221, 162)]
    smoke.play(exe, dest, "castle", smoke.LOAD + castle)

    fight = [(680, 211, 310), (724, 211, 310), (1140, 27, 450)]
    for case, x, y, track in (("victory", 34, 12, 29), ("defeat", 23, 16, 30)):
        slot.write_bytes(encounter(tutorial, x, y))
        trace = smoke.play(exe, dest, case, smoke.LOAD + fight)
        if f"track={track} " not in trace:
            raise AssertionError(trace[-500:])
    # Tutorial hero at (32,20). Grant the spell book, spell flags,
    # spell power 7, knowledge 9 and 90 points before a normal load.
    mage = encounter(tutorial, 23, 16)
    hero = 2681
    mage[hero + 188] = 0x51
    mage[hero + 123:hero + 188] = bytes([1]) * 65
    mage[hero + 211] = 90
    mage[hero + 40:hero + 42] = bytes((7, 9))
    slot.write_bytes(mage)
    lightning = fight[:2] + [(1120, 46), (1240, 170, 216), (1350, 546, 95),
                             (1480, 544, 174), (1620, 545, 261), (1740, 28),
                             (1840, 28), (1930, 27, 452)]
    smoke.play(exe, dest, "lightning", smoke.LOAD + lightning)
    world = [(701, 46), (881, 246, 287), (1090, 1), (1200, 46), (1275, 245, 214),
             (1435, 1), (1570, 46), (1650, 169, 291), (1820, 1), (1950, 46),
             (2020, 163, 133)]
    smoke.play(exe, dest, "world", smoke.LOAD + world)
    portal = [(701, 46), (810, 393, 212), (919, 236, 332), (1140, 46),
              (1220, 457, 217), (1410, 28), (1590, 37)]
    smoke.play(exe, dest, "portal", smoke.LOAD + portal)
    slot.write_bytes(tutorial)

    name = "\u5b50\u5b59\u540e\u4ee3.GXC"
    campaign = "07a0cbd3e91fa3c94ff9a16fc3e3da2dba33925dd89feb0b6598792d5dd1f228"
    data = checked_file(dos_file(game, "GAMES"), name, {name: campaign})
    (dest / "GAMES" / name).write_bytes(data)
    expansion = [(370, 237, 222), (418, 530, 138), (465, 530, 136), (520, 379, 126),
                 (551, 28), (796, 600, 212), (840, 422, 445), (920, 28), (1030, 28)]
    smoke.play(exe, dest, "campaign", smoke.SKIP + expansion)

    # Broken Alliance on easy: collect gold, visit the campfire and pass a day.
    new = [(370, 518, 222), (421, 525, 71), (481, 525, 75), (538, 262, 151),
           (585, 289, 375), (740, 241, 275), (780, 241, 275), (922, 370, 218),
           (975, 370, 218), (1070, 28), (1130, 18), (1200, 28)]
    smoke.play(exe, dest, "standard", smoke.SKIP + new)
    succession = [(370, 518, 222), (420, 530, 138), (505, 525, 72), (865, 1),
                  (1070, 487, 210), (1380, 1), (1580, 599, 209), (1690, 424, 443),
                  (1940, 28)]
    smoke.play(exe, dest, "succession", smoke.SKIP + succession)
    hotseat = [(370, 518, 222), (420, 530, 205), (498, 526, 76), (585, 528, 74),
               (694, 381, 146), (780, 522, 137), (890, 552, 93), (1030, 28),
               (1100, 28), (1270, 18), (1360, 28), (1460, 28), (1580, 28),
               (1750, 1), (1810, 24), (1940, 330, 115)]
    smoke.play(exe, dest, "hotseat", smoke.SKIP + hotseat)
    if not (dest / "GAMES/AUTOSAVE.GX2").is_file():
        raise AssertionError("Missing hotseat autosave")
    scores = [(380, 451, 146), (530, 1), (660, 46, 453), (745, 28), (915, 48, 451)]
    smoke.play(exe, dest, "scores", smoke.SKIP + scores, exit_tick=923)
    ending.check(exe, dest, tutorial)
    if replay.coverage_dir:
        return paths.check(exe, game, replay.coverage_dir)
