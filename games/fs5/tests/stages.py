"""Prepare late-turn snapshots using the installed maps, enemy records and event tables."""

import struct

from common.dos import word


def expand(path):
    data = path.read_bytes()
    if data[:4] != b"SLZ1":
        return data
    length = int.from_bytes(data[4:8], "little")
    window = bytearray(4096)
    out = bytearray()
    stream = iter(data[8:])
    for flags in stream:
        for bit in range(8):
            if len(out) == length:
                break
            value = next(stream)
            if flags & (1 << bit):
                window[(len(out) - 18) & 4095] = value
                out.append(value)
            else:
                tail = next(stream)
                source = value + ((tail & 240) << 4)
                for j in range((tail & 15) + 3):
                    value = window[(source + j) & 4095]
                    window[(len(out) - 18) & 4095] = value
                    out.append(value)
    assert len(out) == length
    return out


def prepare(game, run, stage, *, enemy=-1, weak=True):
    data = bytearray((game / "SAVE14.DAT").read_bytes())
    index = bytearray((game / "SAVEFS.IDX").read_bytes())
    assert len(data) == 10634 and len(index) == 210
    arena = expand(game / f"STAGE{stage:02}.MAP")
    width, height = struct.unpack_from("<HH", arena, 6)
    assert len(arena) == 48 + width * height and width <= 60 and height <= 60
    data[38:3686] = bytes(3648)
    data[38:86] = arena[:48]
    for row in range(height):
        start = 48 + width * row
        data[86 + row * 60:86 + row * 60 + width] = arena[start:start + width]
    units = expand(game / "STAGE.UNT")
    start = word(units, 2 * (stage - 1))
    roster = list(struct.iter_unpack("<15H", units[start+2:start+2+30*word(units, start)]))
    target = roster[enemy]
    assert target[2] > 8
    target_id = 18 + sum(row[2] > 8 for row in roster[:enemy % len(roster) + 1])
    data[3786:6786] = bytes(3000)
    data[6834:] = bytes(3800)
    # Preserve the original two leaders in slots 1 and 2. Place the remaining
    # opponent one tile north, keeping the 60-column occupancy plane in sync.
    x, y = 18, 12
    struct.pack_into("<3H", data, 0, x - 9, y - 6, stage - 1)
    for slot, col, row in ((1, x, y), (2, x + 1, y), (target_id, x, y - 1)):
        at = 3686 + (slot - 1) * 50
        struct.pack_into("<3H", data, at + 2, slot, col, row)
        data[6834 + row * 60 + col] = slot
        if slot == 2 and stage >= 22:
            struct.pack_into("<H", data, at + 26, 3)
        if slot == target_id:
            struct.pack_into("<13H", data, at + 24, *target[2:])
            struct.pack_into("<H", data, at + 16, target[-1])
            if weak:
                struct.pack_into("<H", data, at + 32, 1)
        if slot == 1 and weak:
            for field, value in ((28, 60), (30, 120), (32, 120), (36, 99), (38, 95), (44, 99)):
                struct.pack_into("<H", data, at + field, value)
    if stage == 25:
        # Stage 25's post-battle conversation looks up the other party members.
        for slot, chapter in ((3, 2), (4, 3), (5, 10), (7, 17), (8, 21)):
            start = word(units, 2 * (chapter - 1))
            member = units[start + 6:start + 32]
            assert word(member, 0) == slot
            at = 3686 + (slot - 1) * 50
            col, row = x - 5 + slot, y + 3
            struct.pack_into("<3H", data, at + 2, slot, col, row)
            data[at + 24:at + 50] = member
            struct.pack_into("<H", data, at + 16, word(member, 24))
            data[6834 + row * 60 + col] = slot
    # The MZ revision was checked during generation. Copy the matching
    # ten-byte map triggers from the shared stage table in DGROUP.
    raw = (game / "GAME1.EXE").read_bytes()
    ds = 16 * word(raw, 8)
    ds += 16 * word(raw, ds + 16)
    trigger = word(raw, ds + 0x165E + 2 * (stage - 1))
    if trigger:
        for j in range(20):
            at = ds + trigger + j * 10
            if not word(raw, at):
                break
            data[10434 + j * 10:10444 + j * 10] = raw[at:at+10]
    struct.pack_into("<H", index, 14 * 14 + 2, stage - 1)
    (run / "SAVE14.DAT").write_bytes(data)
    (run / "SAVEFS.IDX").write_bytes(index)


def duel(game, run, stage, actor, form, enemy):
    prepare(game, run, stage, enemy=enemy, weak=False)
    path = run / "SAVE14.DAT"
    data = bytearray(path.read_bytes())
    if actor > 1:
        # Keep the leader on the map and place the selected ally at the cursor.
        units = expand(game / "STAGE.UNT")
        chapter = {2: 1, 3: 2, 4: 3, 5: 10, 7: 17, 8: 21}[actor]
        offset = word(units, (chapter - 1) * 2) + (30 if actor == 2 else 0) + 6
        member = units[offset:offset+26]
        assert word(member, 0) == actor
        struct.pack_into("<H", data, 3690, 17)
        data[6834 + 12 * 60 + 17] = 1
        data[6834 + 12 * 60 + 18] = actor
        if actor == 2:
            data[6834 + 12 * 60 + 19] = 0
        at = 3686 + (actor - 1) * 50
        struct.pack_into("<3H", data, at + 2, actor, 18, 12)
        data[at + 24:at + 50] = member
        struct.pack_into("<H", data, at + 16, word(member, 24))
    at = 3686 + (actor - 1) * 50
    struct.pack_into("<H", data, at + 26, form)
    # Leave the enemy alive for a counterattack.
    struct.pack_into("<HH", data, at + 30, 125, 125)
    foe = data[6834 + 11 * 60 + 18]
    struct.pack_into("<HH", data, 3686 + (foe - 1) * 50 + 30, 120, 120)
    path.write_bytes(data)
