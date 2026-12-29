"""Load isolated first-slot fixtures through the title and slot menus."""

from concurrent.futures import ThreadPoolExecutor
from functools import reduce
from hashlib import sha256
from operator import xor
from pathlib import Path

from common.replay import replay

from .smoke import frame, key, prepare, verify_frame

CONTINUE = key(16000, 0x50) + key(16450, 0x1C) + key(18500, 0x1C) + key(20500, 0x1C)


def fixture(run, data, transition, changes):
    # PROG:4153 copies the facing, position and 31-byte map descriptor.
    # Preserve the remaining fields from the first native save.
    slot = bytearray(data[1024:2048])
    slot[0x201:0x204] = data[transition:transition + 3]
    slot[:31] = data[transition + 3:transition + 34]
    for address, value in changes.items():
        offset = address - 0x300
        slot[offset:offset + len(value)] = value
    slot[-2:] = bytes([sum(slot[:-2]) & 255, reduce(xor, slot[:-2])])
    (run / "DATA.002").write_bytes(data[:1024] + slot + data[2048:])
    (run / "SAVEFLAG.DAT").write_bytes(b"\x01")


def confirm(t, count):
    return "".join(key(t + i * 350, 0x1C) for i in range(count))


def encounter(run, data, group):
    # The world event tests contact with the adjacent actor. Its sixth
    # byte selects the enemy group through PROG:70E5.
    fixture(run, data, 0x4409D, {
        0x311: b"\x02", 0x470: b"\0",
        0x508: bytes([0, 0x36, 29, 19, 2, group, 0, 0]),
    })


def ending(exe, run, data):
    # Enter the final room from its western approach. The first four
    # sprites come from the map's own actor table. Equip the sword checked
    # at DDECh by the final boss and use a strong single-character party.
    fixture(run, data, 0xC9DD4, {
        0x300: b"\x00\x0f", 0x317: b"\0", 0x351: b"\x02", 0x456: b"\x01",
        0x501: b"\x00\x07\x1a", 0x508: data[807 * 1024 + 0x341:807 * 1024 + 0x381],
        0x603: b"\x63", 0x604: b"\x0f\x27" * 4,
        0x610: b"\x0f\x27" * 2 + b"\x00\x00\xe6\xe6", 0x619: b"\x1f\x2c\x3a",
    })
    events = CONTINUE + confirm(23000, 162) + frame(75000) + frame(220000) + frame(480000)
    trace = replay(exe, run, events + frame(580000) + frame(600000), timeout=240)
    assert "event 807\n" in trace and "vector 65=ffff:0003" in trace
    assert "CD play 16 at 220855 length 1162" in trace
    assert "CD play 20 at 275321 length 18705" in trace
    verify_frame(run, trace, 75000, 6, "61438e343609c7312f0d481ac55bb951816777af20ce33401e9902f86a218224")
    verify_frame(run, trace, 220000, 6, "25f55681bda7443cc2c3cb02bcf8c105ecbde0a71bc11d286b9c99b0bf83271d")
    verify_frame(run, trace, 480000, 7, "5a36d9d13cefafa9ac3f1041cd400cdd86b5bf19ef77e27b7f13fe80b652268a")
    verify_frame(run, trace, 580000, 7, "a474312fae89c147f3d303c57e1b050e6f891686a703e629b2b9bb04f819fd49")
    assert "exit 7 4cff" in trace and "exit 3 4c00" in trace
    print("Verified the prepared final encounter, both ending programs and exit", flush=True)


def side_events(exe, run, data):
    # Save in front of the dice player, then the royal storyteller.
    # Each dialogue loads an extra event without changing the map ID.
    talk = CONTINUE + key(23000, 28) + key(25800, 28) + key(28500, 28)
    actors = 500 * 1024 + 0x1FA
    fixture(run, data, 0x42F61, {
        0x300: b"\x02\x17", 0x311: b"\x10", 0x41A: b"\x01",
        0x501: b"\x06\x0c\x21", 0x508: data[actors:actors + 120],
    })
    rounds = "".join(key(31500 + i * 400, 28) for i in range(73))
    cancel = "".join(key(69000 + i * 750, 1) for i in range(7))
    events = talk + frame(30500) + rounds + frame(63000) + key(65000, 1) + frame(67500)
    trace = replay(exe, run, events + cancel + frame(75000))
    assert trace.count("event 500\n") == 2 and "event 512\n" in trace
    verify_frame(run, trace, 75000, 5, "07bdb77bcb36b15774c2991ecba8b48ccb0de8a3502663935eaf3b495bb5f063")
    verify_frame(run, trace, 30500, 5, "429e35dd68848afb71282ce5fc1755a91c013fec8dc15381abf00d08ed14fafa")

    actors = 613 * 1024 + 0x288
    fixture(run, data, 0x974ED, {
        0x300: b"\x19\x2a", 0x311: b"\x04", 0x480: b"\x02",
        0x501: b"\x06\x23\x34", 0x508: data[actors:actors + 24],
    })
    trace = replay(exe, run, talk + "".join(key(31500 + i * 400, 28) for i in range(30)) + frame(45500))
    assert "event 613\n" in trace and "event 618\n" in trace
    verify_frame(run, trace, 45500, 5, "0b6ef20b4e5f193b471dbdeb5bf9262108793c730a2e6b1678aedf66cc9985a7")


    dialogue = "".join(key(31500 + i * 320, 28) for i in range(680))
    trace = replay(exe, run, talk + frame(30500) + dialogue + frame(255000), timeout=150)
    assert trace.count("event 613\n") == 2 and "event 618\n" in trace
    verify_frame(run, trace, 255000, 5, "173174a2231e38677c82ddc1462a304858adb58da4a5eedf85040abadcd88b55")


def arrival(exe, run, data, record, offset, follow):
    # Clear the saved-actor flag so the map builds its actors. In towns
    # with story-dependent variants the world script also changes 0309h.
    changes = {0x31F: b"\0", 0x309: bytes([record // 8, 32 + record % 8])}
    fixture(run, data, offset, changes)
    events = CONTINUE + frame(22500) + key(23000, 28) + key(23800, 80, 450)
    events += key(24500, 28) + frame(25900)
    if follow != "-":
        events += key(26800, 66, 550) + key(28500, 28) + key(30000, 28) + frame(31500)
    trace = replay(exe, run, events, special=True)
    assert f"event {record}\n" in trace and "frame 25900 module 5 " in trace, record
    if follow != "-":
        if record in (582, 622, 786):
            # These scenes are still in dialogue. Command 15h calls the
            # embedded event function before saving is possible.
            verify_frame(run, trace, 31500, 5, follow)
        else:
            assert "wb+ saveflag.dat" in trace, record
            slot = (run / "DATA.002").read_bytes()[1024:2048]
            assert slot[31] == 1 and slot[9:11] == changes[0x309], record
            # Cold start with the native save. No setup is applied to it.
            events = CONTINUE + key(23000, 28) + key(23800, 77, 500) + key(24600, 28)
            resumed = replay(exe, run, events + frame(27000))
            assert f"event {record}\n" in resumed
            verify_frame(run, resumed, 27000, 5, follow)


def survey(exe, game, work, data):
    # Freeze the descriptors and visible checkpoints selected on this CD.
    # Each worker has an independent game tree and save state.
    rows = Path(__file__).with_name("scenes.tsv").read_text(encoding="ascii").splitlines()
    cases = [line.split() for line in rows[1:]]
    assert len(cases) == 329
    workers = 6

    def batch(worker):
        run = prepare(game, work)
        for record, offset, expected, follow in cases[worker::workers]:
            record = int(record)
            if record >= 896:
                encounter(run, data, record - 896)
                t = 24500
                events = CONTINUE + key(23000, 0x4D) + frame(t) + confirm(25000, 18) + frame(32000)
                trace = replay(exe, run, events)
                assert "event 256\n" in trace and "CD play 3 " in trace, record
                assert "frame 32000 module 5 " in trace, record
                assert f"frame {t} module 5 " in trace, record
            else:
                t = 25900
                arrival(exe, run, data, record, int(offset, 16), follow)
            actual = sha256((run / f"frame{t}.raw").read_bytes()).hexdigest()
            assert actual == expected, (record, actual)
        print(f"Verified ED1 scene batch {worker + 1}/{workers}", flush=True)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        list(pool.map(batch, range(workers)))
