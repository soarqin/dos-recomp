"""Exercise treasure, the stage-one shop and the shared inventory through the menus."""

from .combat import move, put, unit
from .smoke import clicks, field, play

COMMAND = field(1) + clicks((14700, 300, 207))
ITEMS = COMMAND + clicks((15300, 505, 310))


def check(exe, run, original):
    slot = run / "SAVE00.DAT"
    # Move from the southern neighbour onto the 1,000 Gold chest.
    data = bytearray(original)
    move(data, 1, 31, 26)
    put(data, 0, 22, 20)
    slot.write_bytes(data)
    play(exe, run, field(1) + clicks(
        (14700, 318, 208), (15400, 500, 290), (16200, 302, 175),
        (17800, 355, 170), (19100, 312, 190), (20100, 312, 190),
    ), {18400: "1fcc01669bc3c611", 19500: "04bb0d725ce962e2", 20500: "4afab328b6e3afb3"})

    # Move onto the shop and vary the amount of gold, item and quantity.
    data = bytearray(original)
    move(data, 1, 22, 40)
    put(data, 0, 13, 34)
    for gold, row, quantity, before, after in (
        (99, 50, 342, "8b444d1ec1a4f645", "d0c0e8fe52190a1b"),
        (100, 50, 342, "8e4635532eee7fc5", "d6368f889842c97c"),
        (500, 50, 394, "787897fc7b7d2b42", "d6368f889842c97c"),
        (1000, 50, 454, "9b927f3f9fbfec86", "d6368f889842c97c"),
        (1200, 70, 342, "8e4635532eee7fc5", "d6368f889842c97c"),
        (2699, 90, 410, "1a7d687d8553b4cd", "35b05e0ac461c5e4"),
        (2700, 90, 410, "d1110429fa7a96a2", "d6368f889842c97c"),
    ):
        put(data, 6, gold)
        slot.write_bytes(data)
        play(exe, run, field(1) + clicks(
            (14700, 320, 205), (15300, 505, 270), (16500, 276, row),
            (17500, quantity, 190), (18800, 370, 190), (19800, 320, 260),
        ), {18100: before, 20400: after})

    # The twelve inventory records between the unit array and the occupancy
    # grid each store a 16-bit item number and a 16-bit quantity.
    data = bytearray(original)
    put(data, 9586, 23, 10)
    slot.write_bytes(data)
    for y, expected in (
        (50, {18700: "00a60566fc71d009", 21400: "9299791f3155a401"}),
        (90, {18700: "d44a995704785c3c", 21400: "989317bf53442739"}),
        (110, {18700: "0da1a5c49ac1b36f", 21400: "b14dab57a1795bbd"}),
        (130, {18700: "7b7cd936dddc553f", 21400: "9f8c85a665b81096"}),
    ):
        play(exe, run, ITEMS + clicks((17300, 190, 90), (18100, 282, y),
                                      (19400, 313, 250), (20600, 310, 200)), expected)

    put(data, 9586, 23, 2, 50, 1, 62, 1, 1, 1, 65, 1, 68, 1, 38, 1, 48, 1, 20, 1, 64, 1)
    put(data, unit(1) + 32, 24)
    slot.write_bytes(data)
    for row, message, result in (
        (1, "6d6380cf7c6534a4", "e98b9746da81e2e0"),
        (2, "6f05b89511f684c5", "f1ed04643166df39"),
        (3, "0158aa752af0f550", "f1ed04643166df39"),
        (4, "0ac6daab9a6ba6b4", "1d67a9167131158b"),
        (5, "12a647705c496f81", "058dd0ef380dfb5b"),
        (6, "f2f789685da7a201", "1332fdc4b369d315"),
        (9, "bc9cbd519fbee6d6", "f1ed04643166df39"),
    ):
        play(exe, run, ITEMS + clicks(
            (17300, 190, 70 + row * 20), (18100, 282, 50 + row * 20),
            (20100, 300, 208), (21100, 300, 208), (22100, 380, 190),
        ), {19700: message, 21500: result})

    slot.write_bytes(original)
    play(exe, run, COMMAND + clicks(
        (15300, 505, 330), (16400, 270, 205), (17200, 189, 91), (18000, 354, 91),
    ), {17500: "e2acf395d621758c", 18400: "c51fc57987129eb5"})
