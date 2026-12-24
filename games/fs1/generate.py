"""Static translation of FS.BAT's resident sound driver and FSMAIN.EXE."""

import blocks16
from analyze import load_dos

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "FS1Native"
VERIFY_TARGETS = ()
HASHES = {
    "FMP3.COM": "907e5cc8ea249e9a9a1d5c04ec4df260360c8244e663f9ca61448a3a4cfc702d",
    "FSMAIN.EXE": "f1926abebf23803291697ed8952a19b01712d612d827904b13e5ac75b1987263",
}


def images(game):
    for module, (name, base) in enumerate(zip(HASHES, (0x700, 0x1000))):
        raw = checked_file(game, name, HASHES)
        com = name.endswith(".COM")
        yield module, base, *load_dos(raw, base, entry=(base, 0x100 if com else 0), com=com)


def analyze(module, base, data):
    roots = [(base, 0x100 if module == 0 else 0)]
    if module == 0:
        # IRQ0, INT D2h, channel writers and score command dispatchers.
        roots.extend([(base, 0x2ED), (base, 0x10FD)])
        for start, count in ((0x199, 22), (0x1C5, 54), (0x233, 57), (0x2A7, 29)):
            roots.extend(blocks16.near_table(data, base, start, count))
    else:
        # Ctrl-Break, sound card IRQ and mouse callback.
        roots.extend([(base, 0x3021), (0x1F4F, 8), (0x1E9B, 0x208)])
        # Selection highlight callbacks, passed as far pointers.
        roots.extend([(0x1C91, 0x6C9), (0x1C91, 0x70D), (0x15A9, 0x514)])
        # Relocated stage and battle animation callbacks in DGROUP.
        for start, end in ((0x1236, 0x13BE), (0x5B20, 0x5BC8)):
            for offset in range(start, end, 4):
                at = 0x29030 + offset
                roots.append((word(data, at + 2), word(data, at)))
    switch = blocks16.bx_switch_hook(module, base, data)
    # These sparse switches scan keys with LOOP before indexing the second half.
    sparse = {
        (0x3733, 0xE73): (0x1021, 4),
        (0x3733, 0xCE3): (0x10B5, 4),
        (0x3733, 0xCA0): (0x10C5, 7),
        (0x1B05, 0x10D0): (0x148E, 9),
    }

    def indirect(cs, inst, add):
        if (cs, inst.address) in sparse:
            keys, count = sparse[cs, inst.address]
            for target in blocks16.near_tables(data, base, [(cs, cs, keys + 2 * count, count)]):
                add(*target)
        else:
            switch(cs, inst, add)

    return blocks16.discover(module, base, data, roots, indirect=indirect)


def generate(game, out):
    generate_images(out, images(game), analyze)
