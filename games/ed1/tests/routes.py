"""Exercise ED1's original map, dialogue and combat handlers via saved slots."""

import csv
import struct
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import reduce
from hashlib import sha256
from operator import xor
from pathlib import Path

from common import replay as runs
from common.dos import word
from common.replay import replay

from .scenes import CONTINUE, confirm, encounter, fixture
from .smoke import frame, key, prepare, verify_frame

SCANS = {0: 72, 2: 75, 4: 80, 6: 77}


def place(slot, x, y, direction):
    slot[0x201:0x204] = bytes([direction, x, y])
    for i, coord in enumerate((x, y)):
        lower = 6 - i * 2
        slot[i] = max(slot[lower], min(coord - 10, slot[lower + 1]))


def store_slot(data, slot):
    slot[42:44] = b"\0\0"
    slot[-2:] = bytes([sum(slot[:-2]) & 255, reduce(xor, slot[:-2])])
    data[1024:2048] = slot


def world(slot, area, index):
    # Overworld coordinates in event 256 are absolute. The renderer
    # translates the saved 32-cell region and the player's local offset.
    facing, y, x = struct.unpack_from("<HHH", area, 0x30A + index * 12)
    region_x = min(9, max(0, (x - 16) // 32))
    region_y = min(15, max(0, (y - 16) // 32))
    slot[2:4] = bytes([region_x, region_y])
    place(slot, x - 32 * region_x, y - 32 * region_y, facing)
    slot[0x51] = 2


def party(slot, mode, group):
    # Original party records follow the map actors. Keep names and class
    # indices, activate the companions and choose turn order and tactics.
    slot[0x51] = 2
    for i in range(4):
        at = 0x300 + 64 * i
        slot[at] = i
        slot[at + 3] = 70
        slot[at + 4:at + 12] = struct.pack("<4H", 6000, 6000, 1000, 1000)
        strength, speed = [(3600, 145), (320, 35), (650, 75), (1100, 185)][mode]
        slot[at + 16:at + 20] = struct.pack("<2H", strength, 380)
        slot[at + 22] = speed - i
        slot[at + 23] = 64 + i
        slot[at + 25:at + 28] = bytes([0x1F, 0x2C, 0x3A])
        slot[at + 43] = 1 if mode < 3 or i else 0
        if mode >= 2:
            slot[at + 29:at + 36] = bytes(32 * 4 + ((group + i * 7 + n) % 26) for n in range(7))


def capture(exe, run, data, record, offset):
    # Save before the first movement can change the area. The setup uses
    # a fresh arrival and never contributes to the gameplay bitmap.
    resource = bytes([record // 8, 32 + record % 8])
    fixture(run, data, offset, {0x31F: b"\0", 0x309: resource})
    events = CONTINUE + key(22200, 66, 550) + key(23600, 28) + key(24700, 28) + frame(25900)
    trace = replay(exe, run, events, special=True)
    assert "wb+ saveflag.dat" in trace, record
    slot = (run / "DATA.002").read_bytes()[1024:2048]
    assert slot[31] == 1 and slot[9:11] == resource, record
    assert slot[-2:] == bytes([sum(slot[:-2]) & 255, reduce(xor, slot[:-2])])
    return slot


def actor_slot(data, record, offset, table):
    # Scripted arrivals can start a compulsory conversation before F8.
    # Reconstruct the party entrance and actor array copied by MOVSW.
    slot = bytearray(data[1024:2048])
    slot[:31] = data[offset + 3:offset + 34]
    slot[9:11] = bytes([record // 8, 32 + record % 8])
    raw = data[record * 1024:(record + 8) * 1024]
    copy = b"\xbe" + struct.pack("<H", 0xE000 + table) + b"\xbf\x08\x05\xb9"
    site = raw.index(copy)
    length = 2 * word(raw, site + len(copy))
    assert raw[site + 9:site + 11] == b"\xf3\xa5"
    assert length <= 248 and length % 8 == 0
    slot[0x208:0x208 + length] = raw[table:table + length]
    slot[17] = 1 + length // 8
    return slot


def map_route(slot, data, row):
    x, y, facing = (int(row[name]) for name in ("x", "y", "facing"))
    if row["entrance"] != "-":
        # A dungeon record can describe several separately bounded rooms.
        start = int(row["entrance"], 16) + 3
        slot[:9] = data[start:start + 9]
    place(slot, x, y, facing)
    assert 0 <= x - slot[0] < 20 and 0 <= y - slot[1] < 19
    slot[0x51] = 2  # Fast text
    if row["flag"] != "-":
        address, bit = (int(s, 16) for s in row["flag"].split("/"))
        assert 0x400 <= address <= 0x4FB and bit.bit_count() == 1
        slot[address - 0x300] ^= bit
    scan = SCANS[facing] if row["action"] == "step" else 28
    return key(22000, scan, 150) + frame(23000) + confirm(23550, 7) + frame(26600), (23000, 26600)


def fight_route(slot, action, index):
    if action == "revive":
        # Restore the last town from the loss menu after a lethal hit.
        slot[0x34] = index
        slot[0x51] = 2
        slot[0x304:0x306] = b"\x01\0"
        events = frame(24600) + confirm(24900, 16) + frame(31000) + confirm(31500, 14)
        return events + frame(37500), (24600, 31000, 37500)
    mode = ("attack", "defend", "magic", "duel").index(action)
    party(slot, mode, index)
    if action == "duel":
        slot[0x325:0x327] = bytes(divmod(index % 8, 3))
        events = frame(22600) + confirm(23000, 5) + frame(24800) + confirm(25200, 10)
        return events + frame(29200), (22600, 24800, 29200)
    events = frame(22400) + confirm(22800, 18) + frame(29200) + confirm(29500, 20)
    return events + frame(37000), (22400, 29200, 37000)


def reversi():
    events = CONTINUE + key(22000, 28) + confirm(23550, 7)
    events += confirm(27200, 20) + confirm(35000, 20) + confirm(42800, 20)
    for n, scan in enumerate((77,72,75,80,75,72,77,80,77,72,75,80)):
        t = 55000 + n * 4800
        events += key(t, scan) + key(t + 550, scan) + key(t + 1100, 28) + frame(t + 3700)
    return events


def check_routes(exe, game, work, data):
    folder = Path(__file__).parent
    offsets = {int(r): int(o, 16) for r, o, *_ in
               (line.split() for line in (folder / "scenes.tsv").read_text().splitlines()[1:])
               if o != "-"}
    groups = defaultdict(list)
    with (folder / "routes.tsv").open(encoding="ascii") as source:
        for i, row in enumerate(csv.DictReader(source, delimiter="\t")):
            groups[int(row["record"])].append((i, row))
    evidence = runs.directory(work, "ed1-routes-")
    index = {}
    if runs.coverage_dir:
        lines = (runs.coverage_dir / "blocks.txt").read_text(encoding="ascii").splitlines()
        index = {line: n for n, line in enumerate(lines)}
    workers = 10
    assert sum(map(len, groups.values())) == 1677
    buckets = [[] for _ in range(workers)]
    for record in sorted(groups, key=lambda n: -len(groups[n])):
        min(buckets, key=len).extend(groups[record])

    def batch(worker):
        run = prepare(game, work)
        saves = {}
        results = []
        for n, (i, row) in enumerate(buckets[worker], 1):
            record, action = int(row["record"]), row["action"]
            if action in ("npc", "tile", "step", "world"):
                if record not in saves:
                    offset = offsets[record]
                    if row["actors"] == "-":
                        saves[record] = capture(exe, run, data, record, offset)
                    else:
                        saves[record] = actor_slot(data, record, offset, int(row["actors"], 16))
                    if record == 394:
                        board_slot = bytearray(saves[record])
                        place(board_slot, 8, 6, 2)
                        board_slot[0x51] = 2
                        raw = bytearray(data)
                        store_slot(raw, board_slot)
                        (run / "DATA.002").write_bytes(raw)
                        trace = replay(exe, run, reversi(), timeout=150)
                        verify_frame(run, trace, 58700, 5,
                                     "6265d54038937c74a5c87f68c1c90b50907f8af4ad914f4ea95c67cb841b2247")
                slot = bytearray(saves[record])
                if action == "world":
                    world(slot, data[256 * 1024:264 * 1024], int(row["item"]))
                    events = key(22000, 28) + frame(22600) + key(23100, 28) + frame(24800)
                    events += confirm(25200, 10) + frame(29200)
                    times = (22600, 24800, 29200)
                else:
                    events, times = map_route(slot, data, row)
            else:
                item = int(row["item"])
                encounter(run, data, 9 if action == "revive" else item)
                slot = bytearray((run / "DATA.002").read_bytes()[1024:2048])
                events, times = fight_route(slot, action, item)

            raw = bytearray(data)
            store_slot(raw, slot)
            (run / "DATA.002").write_bytes(raw)
            (run / "SAVEFLAG.DAT").write_bytes(b"\x01")
            trace = replay(exe, run, CONTINUE + events)
            visited = [line.split()[1] for line in trace.splitlines() if line.startswith("event ")]
            assert ",".join(visited) == row["events"], (i, row, visited)
            if index:
                hits = (run / "blocks.bin").read_bytes()
                assert hits[index[row["checkpoint"]]], (i, row)
            digest = sha256()
            for t in times:
                assert f"frame {t} module " in trace, (i, row, trace[-300:])
                pixels = (run / f"frame{t}.raw").read_bytes()
                assert len(pixels) == 640 * 400 * 4
                digest.update(pixels)
            digest.update(trace.encode())
            results.append((i, digest.hexdigest()))
            if n % 40 == 0 or n == len(buckets[worker]):
                print(f"ED1 batch {worker + 1} checked {n}/{len(buckets[worker])}", flush=True)
        return results

    with ThreadPoolExecutor(workers) as pool:
        results = sorted(item for batch_results in pool.map(batch, range(workers)) for item in batch_results)
    (evidence / "checkpoints.tsv").write_text(
        "".join(f"{i}\t{digest}\n" for i, digest in results), encoding="ascii")
