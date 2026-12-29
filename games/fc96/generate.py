"""FC96 resident Sound Blaster driver and Borland MZ programs."""

import re

import blocks16
from analyze import load_dos

from common.assets import copy_assets
from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Fc96Native"
VERIFY_TARGETS = ()
HASHES = {
    "INITMEM.COM": "30ef81df2b452bd1d1a398f9ea922436f7bde0356e38f956b4635663a149ea14",
    "START.EXE": "fa787ab5232fb166be06f15fc9ecaaa27ebef55e8ee444add484ae623ed82fa7",
    "TITLE.EXE": "4def024edaf17e6178fe8db3197597cbe34607f78ccdfb9dfeac878bd305b03f",
    "FOOTBALL.EXE": "27bd508378a3bdab9a04810b62d5192de89aa9e5bf66b98c24e79016b6e9f283",
}


# The Borland hardware-only 8087 probes are disabled by 87=N and INT 11h.
DEAD_BLOCKS = {
    f"{module} 0400:03{ip}" for module in (2, 3)
    for ip in "97 99 9E A0 A5 A8 AD B1 B3 BD C0 C2 D0 DA DD DF E7".split()
}


def images(game):
    for module, name in enumerate(HASHES):
        base = 0x400 if module else 0x200
        yield module, base, *load_dos(checked_file(game, name, HASHES), base,
                                      entry=(base, 0 if module else 0x100), com=not module)


def analyze(module, base, data):
    roots = []
    if not module:
        # Timer, keyboard, FM service and calibration IRQ, then event and command tables.
        roots.extend((base, ip) for ip in (0x100, 0x1226, 0x12B2, 0x12E6, 0x1826))
        for offset, count in ((0x33A, 28), (0x17CA, 2), (0x372, 16), (0x392, 5)):
            roots.extend(blocks16.near_table(data, base, offset, count))
    else:
        roots.append((base, 0))
        # Borland initialization and cleanup records.
        ds = (word(data, 1) - base) * 16
        for off in range(word(data, 0x11E), word(data, 0x150), 6):
            pos = ds + off
            roots.append((word(data, pos + 4) if data[pos] else base, word(data, pos + 2)))

        roots.append((base, 0x134D if module >= 2 else 0x2EA))
    if module == 1:
        # FLIC decoder virtual methods.
        roots.extend([(base, 0x2913), (0x6C7, 0x12B), (0x6DB, 0x55E)])
    if module >= 2:
        # Timer and mouse handlers, stream cleanup and software 8087 tables.
        roots.extend([(0x1041, 9), (0xDB3, 0x223), (base, 0x40E5), (base, 0x412D)]
                     if module == 2 else
                     [(0x3EDE, 6), (0x3C79, 0x22A), (base, 0x54FE), (base, 0x5546)])
        sound = 0x10B7 if module == 2 else 0x3F1C
        roots.extend((sound, ip) for ip in (0x34F, 0x42E))
        fp = word(data, 0x424)
        roots.extend((fp, ip) for ip in (0x2152, 0x26E0, 0x2692, 0x2697, 0x269C))
        for offset, count in ((0x209C, 48), (0x2435, 16), (0x2520, 32), (0x257B, 6), (0x26C6, 13)):
            roots.extend(blocks16.near_table(data, fp, (fp - base) * 16 + offset, count))
    if module == 3:
        # File and string callbacks, then menu handlers passed as far pointers.
        roots.extend((base, ip) for ip in (0x3EAA, 0x52C7, 0x4A07, 0x4A36, 0x453C, 0x496F))
        for seg, offsets in {
            0x2137: (0x1402, 0x9D4, 0x1E73, 0x1F4D, 0x1E93, 0x243C, 0x1A70, 0x24C8, 0xBA3, 0xF57),
            0x2410: (0, 0x456),
            0x2A92: (0x2A4, 0x5EC, 6, 0x122A, 0xB15),
            0x2CF0: (0x9F, 0x3E7, 0xFDD, 0x8FB, 6),
            0x306C: (0xC,),
            0x32AA: (9, 0x127, 0x245, 0x3FE, 0x542, 0x5BE, 0x657, 0x6F0),
            0x3585: (0xB9A, 0xBF6, 0xC52, 0xCB0),
        }.items():
            roots.extend((seg, ip) for ip in offsets)
        roots.extend(blocks16.near_table(data, base, 0xB4C, 3))
        roots.extend((base, m.end()) for m in re.finditer(rb"\xe8\0\0\xe9..", data[:0x2500], re.S))
        roots.extend(blocks16.near_table(data, base, ds + 0x61A, 5))

    def replace(cs, inst):
        if not module:
            # The first delta read enables the playback store and replaces
            # the checksum comparison with RET for subsequent calls.
            if inst.address == 0xC8D:
                return inst.length, (
                    "if (mem_read8(cpu,cpu->cs,0xc8d)==0xc3) { cpu->ip=pop16(cpu); return; }"
                    "flags_cmp8(cpu,mem_read8(cpu,cpu->ds,0x101),0); cpu->ip=0xc92;"
                )
            if inst.address == 0xDEF:
                return inst.length, (
                    "mem_write8(cpu,cpu->ds,0x2f2,mem_read8(cpu,cpu->cs,0xdf3)); cpu->ip=0xdf4;"
                )
        if cs == base and module >= 2 and inst.fpu and not inst.emu87_int:
            if not 0x397 <= inst.address < 0x3E9:
                raise ValueError(f"Unexpected x87 instruction at {cs:04X}:{inst.address:04X}")
            return inst.length, "missing(cpu);"
        if module and cs == base and inst.raw == b"\xff\x5e\xfc":
            blocks16.stack_interrupt(inst, -12)

    def indirect(cs, inst, add):
        for target in blocks16.switch_targets(data, base, cs, inst):
            add(*target)

    return blocks16.discover(module, base, data, roots, indirect=indirect, replace=replace,
                             emu87_ints=module >= 2,
                             # The saved DS follows Borland's fatal exit call.
                             noreturn_calls={(base, 0x281)} if module else ())


def generate(game, out):
    generate_images(out, images(game), analyze)


def package_assets(game, out):
    copy_assets(game, out, "", folders="GAMEBMP GAMEDOC GAMERES GAMEVIEW GAMEVOC")
    (out / "GAMESAVE").mkdir(exist_ok=True)
