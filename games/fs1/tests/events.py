"""Map triggers, the defeat sequence, and a second enemy turn."""

from struct import pack, pack_into, unpack_from

from .campaign import LOAD, advance, place, remove_enemies, unit
from .smoke import play

# Move onto an event hex from the west. Keep its guards unless already defeated.
# Stage, destination, defeated enemy slots, frame after the move.
HEXES = (
    (5, 29, 3, (), "3e03f304a4f6b5dd"),
    (6, 45, 9, (), "f5309aad8d850da3"),
    (9, 10, 6, (51,), "003119b3acf69344"),
    (9, 42, 2, (), "8beb3ca6216798f8"),
    (9, 26, 14, (55,), "ee22a09aa2e2e2cf"),
    (9, 26, 14, (57,), "707bc045444df080"),
    (11, 8, 38, (), "0cac4996c4991950"),
    (11, 35, 38, (), "8e6a02af811878d9"),
    (11, 11, 44, (), "3104cc368eb9ef2b"),
    (11, 22, 39, (), "8862cbd3dcadebab"),
    (13, 6, 6, (), "5882c5a4e8942345"),
    (13, 42, 14, (44,), "4cf1fc5aa7468a87"),
    (13, 14, 50, (), "e9f3da734ef64d1d"),
    (13, 17, 36, (), "9d8cf603b4b7cf0e"),
    (13, 18, 15, (53,), "b659a1f39f17eea9"),
    (13, 19, 10, (), "e115fafddda8eec9"),
)


def events(exe, run, stage, original, records):
    for n, x, y, defeated, digest in HEXES:
        if n != stage:
            continue
        data = bytearray(original)
        width, height = unpack_from("<HH", data, 40)
        left = max(0, min(x - 10, width - 19))
        top = max(0, min(y - 6, height - 12))
        pack_into("<HH", data, 0, left, top)
        remove_enemies(data, defeated)
        if stage == 11:
            if y == 38:  # Put the companion on the other pressure plate.
                place(data, 2, 43 - x, y)
            elif y == 39:  # Reach the last door without the key.
                pack_into("<H", data, unit(47) + 12, 22)
        place(data, 1, x - 1, y)
        (run / "SAVE14.DAT").write_bytes(data)
        (run / "SAVEFS.IDX").write_bytes(records)
        px, py = (x - left) * 32 - (y % 2) * 16, (y - top) * 32 + 16
        clicks = [(28000, px, py), (28800, 511, 290),
                  (29900, px + 32, py), (31800, px + 32, py)]
        frames = {39000: digest}
        if stage == 11 and y == 38:
            frames[46500] = "a4f18d78c683bbed"
        play(exe, run, LOAD + clicks + advance(33000, 61200), frames)


def later_turns(exe, run, original, records):
    slot = run / "SAVE14.DAT"
    data = bytearray(original)
    pack_into("<H", data, unit(1) + 18, 1)
    place(data, 19, 7, 4)
    slot.write_bytes(data)
    (run / "SAVEFS.IDX").write_bytes(records)
    attack = [(22000, 224, 144), (22800, 511, 290), (23900, 256, 144)]
    play(exe, run, LOAD + attack + advance(25500, 56200),
         {34500: "70d88d454605b1d7", 48600: "8b4d0b4827dbf058"})

    slot.write_bytes(original)
    end = [(21500, 300, 270, 2), (22100, 352, 230), (23000, 370, 190),
           (48500, 300, 270, 2), (49200, 352, 230), (50200, 370, 190)]
    play(exe, run, LOAD + end + advance(54500, 135000, 1100),
         {65000: "d55840cf08c135a1", 105000: "b4a6182f4611b94e", 126000: "544a950b92f8baf0"})
    assert unpack_from("<H", slot.read_bytes(), 20)[0] == 2

    # Reopen the resulting position with MCONF's General MIDI device.
    (run / "MCONF.DAT").write_bytes(pack("<6H", 0, 1, 0, 0, 1, 1))
    trace = play(exe, run, [(7000, 320, 310), (9500, 200, 350)],
                 {6700: "9d43f818d61528f5", 22500: "5b567d1b49ffc85f"})
    assert "0200 fs01.mgs" in trace and "MIDI " in trace
