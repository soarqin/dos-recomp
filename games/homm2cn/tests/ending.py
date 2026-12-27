"""Prepare the next encounter from each previous save, then load normally."""

import hashlib
import struct

from .smoke import LOAD, play


def tile(x, y):
    return 25925 + (36 * y + x) * 12


def reveal(save, x, y, width=11):
    for row in range(y - 5, y + 6):
        for col in range(x - 5, x - 5 + width):
            save[24617 + row * 36 + col] |= 1


def position(save, hero, x, y, *, facing, underneath=0, index=0):
    """Preserve the occupied tile's object so it reappears on departure."""
    old_x, old_y = struct.unpack_from("<II", save, hero)
    origin, target = tile(old_x, old_y), tile(x, y)
    if save[origin + 9] != 0xAA or save[target + 9] != underneath:
        raise AssertionError("Unexpected hero or destination")
    # The tile packs its index above the low three attribute bits.
    save[origin + 4] = save[origin + 4] & 7 | save[hero + 22] << 3
    save[origin + 9] = save[hero + 20]
    save[target + 4] = save[target + 4] & 7 | save[hero - 1] << 3
    save[target + 9] = 0xAA
    struct.pack_into("<II", save, hero, x, y)
    struct.pack_into("<BBHH", save, hero + 18, 0, facing, underneath, index)


def checkpoint(path, digest):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise AssertionError(f"Unexpected saved state in {path}")
    return bytearray(data)


def check(exe, dest, tutorial):
    slot = dest / "GAMES/TUTORIAL.GM1"
    auto = dest / "GAMES/AUTOSAVE.GM1"
    auto.unlink(missing_ok=True)  # Discard the earlier standard scenario autosave.
    hero = 2681
    save = bytearray(tutorial)
    position(save, hero, 9, 27, facing=0)
    struct.pack_into("<3H", save, hero + 81, 120, 180, 80)
    reveal(save, 10, 27, width=10)
    slot.write_bytes(save)
    assault = [(721, 275, 183), (780, 275, 183)]
    siege = [(1150, 26, 452), (4050, 28), (4250, 28), (4420, 28), (4650, 1),
             (4900, 18), (4965, 28)]
    play(exe, dest, "siege", LOAD + assault + siege)

    # Yellow lost Xabran. Move its hero just outside the castle.
    save = checkpoint(auto, "6a3a6b1bc8b7d00a3088a6163f1848a4d098806f77e90c8a113aabe3ef932eed")
    auto.unlink()
    position(save, 8581, 9, 27, facing=2)
    slot.write_bytes(save)
    skoran = [(705, 211, 273), (760, 211, 273), (2010, 27, 452), (3030, 28),
              (3250, 260, 324), (3410, 28), (3660, 31), (3770, 28)]
    play(exe, dest, "skoran", LOAD + skoran)

    # Put the remaining opponent at the gate of the green castle. Restore
    # Gwenneth's movement allowance, keeping the army and level-up choice.
    save = checkpoint(slot, "8b4c541ec30b162820fa2e5001b22be28d64fa1003f513ac5fdadafafe313465")
    position(save, hero, 10, 13, facing=0)
    struct.pack_into("<I", save, hero + 28, 1000)
    position(save, 4569, 11, 11, facing=6, underneath=0xA3)
    reveal(save, 10, 13)
    slot.write_bytes(save)
    finish = [(1930, 27, 452), (3600, 28), (3800, 260, 327), (3980, 28), (4210, 28),
              (4380, 28), (4700, 318, 170), (4750, 30), (4780, 48), (4810, 46), (4930, 28)]
    play(exe, dest, "ending", LOAD + assault + finish)
    checkpoint(dest / "DATA/STANDARD.HS",
               "29c47a24df57f9ea03335f4ed5235919d8ecd50e87107b070b28219390ceb05c")
