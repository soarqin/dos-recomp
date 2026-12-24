"""Check the settings, map, roster, help, herbs and the first village's shop."""

from struct import pack_into

from .campaign import LOAD, place, remove_enemies, unit
from .smoke import play


def menus(exe, run):
    play(exe, run, [
        (4600, 320, 330), (5400, 270, 130), (5900, 270, 170), (6400, 270, 210),
        (6900, 270, 250), (7900, 260, 270, 2),
    ], {7300: "2b22dcb8c1d44baf", 9600: "1459f6928b92c013"})

    menu = LOAD + [(21500, 300, 270, 2)]
    play(exe, run, menu + [(22100, 352, 290), (24200, 319, 120)],
         {23500: "351067bd90a9a1bc", 25400: "f7460408251ecc57"})
    play(exe, run, menu + [(22100, 352, 310), (24500, 154, 92)],
         {23600: "ce5bd696b27cb42b", 25500: "d75516001c482ed1"})
    play(exe, run, menu + [(22100, 352, 270), (24200, 270, 185),
                           (26700, 300, 270, 2), (27500, 352, 250)],
         {23600: "7f234e6bc4e9ce49", 28400: "548f4e224fe850df"})
    play(exe, run, menu + [(22100, 353, 350), (22700, 409, 329),
                           (24800, 180, 120), (26600, 272, 200)],
         {24000: "71415320b495bef4", 25600: "cd0c08e3752ad7ac", 28000: "2ab6955e5db6d798"})

    slot = run / "SAVE14.DAT"
    original = slot.read_bytes()
    data = bytearray(original)
    pack_into("<H", data, unit(1) + 18, 1)
    slot.write_bytes(data)
    play(exe, run, LOAD + [
        (21500, 224, 142), (22200, 515, 310), (23500, 337, 157), (24600, 318, 151),
        (27000, 223, 143), (32000, 224, 142),
    ], {26000: "098bd54fac6ef105", 32500: "68f2d61cdea729e4"})  # 21/42 HP

    data = bytearray(original)
    remove_enemies(data, range(19, 28))
    place(data, 1, 20, 12)
    pack_into("<HH", data, 0, 11, 6)
    for gold, message, balance in (
        (799, "31cd7dd009cabe69", "01a08972c2293220"),
        (800, "ceeba25811c8529b", "35df7475be49ce7f"),
    ):
        pack_into("<H", data, 6, gold)
        slot.write_bytes(data)
        play(exe, run, LOAD + [
            (21500, 320, 208), (22200, 510, 290), (23500, 352, 208), (25500, 352, 208),
            (27400, 510, 290), (29400, 314, 276), (32900, 284, 130),
            (34000, 353, 230), (35700, 328, 264),
        ], {35200: message, 36500: balance})
    slot.write_bytes(original)
