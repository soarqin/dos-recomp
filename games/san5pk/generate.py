"""Translate the SAN586 shell, resident drivers and three DOS children."""

import shutil
import struct

from analyze import (
    Analyzer,
    link_mz_overlays,
    load_dos,
    relocated_far_immediates,
    relocated_far_pointers,
    relocated_far_tables,
)
from blocks16 import bx_switch_targets, discover, near_table
from step16 import msem87_probe, staged_emu87, static_bx_jump

from common.dos import checked_file, dos_file
from common.translate import generate_images

TARGET = "San5pkNative"
VERIFY_TARGETS = ()
HASHES = {
    "SAN586.COM": "56b171930c8f47ae321c149a2b561dd7d6ec3602f3e580b5d8a246360aff8778",
    "TIMERPC.COM": "7a26b1dc14bfb2bb01aaf5d09bf0e449e7a3d20293736c6617c82b6c949d6f43",
    "TSRMAN.COM": "1cf55216cba0118745c4a4ef2ca6f1c9349b75ca0b5b7606cbb6b4a13de4eb3e",
    "BGMSEQ.COM": "33f1c86fc8d5a35166ce1667338cdfb24de3d141a90c9b8b8abaabef913ca959",
    "FMOPL2.COM": "5791a8d2a39d394b869861521f3410623fe051d72a8d0d21cf618565e9b22125",
    "GRP600C.EXE": "59667fc133dedf8d1a118f81709c6c9275254885a60ab2bf0cc3d005d9d36012",
    "OPEN.EXE": "fcb2e597b088ba40fdea104e63abf06a6341aaa896ccf95d4e14003c42eab87b",
    "MAIN.EXE": "1996fad66ebf9d19bf1cd449ffd9c8ebbba1e083bf367b47e28efe6ebfef0ecd",
    "END.EXE": "4ee78b56ed1cdec607b3420c2f6bc9e638cc5a1fce17d6532c953fac74ffcdb9",
}
BASE = (0x200, 0x300, 0x390, 0x400, 0x590, 0x6C0, 0xD40, 0xD40, 0xD40)
ENTRY = (0x100,) * 5 + (0, 0x140E, 0x1F7C, 0xD28)
OVERLAY = 0x7000
MATH = BASE[7] + 0x1008
EMU87_RETF = (0xD000, 8)

# The 386 has neither a writable AC bit nor CPUID. MSEM87 always
# dispatches to the software routines after the failed x87 probe.
DEAD_BLOCKS = {
    f"3 0400:{ip:04X}" for ip in (
        0x1556, 0x155F, 0x1567, 0x156D, 0x1579, 0x1588, 0x1592, 0x159E, 0x15A1,
        0x15AB, 0x15AE, 0x15FE, 0x1622, 0x1630, 0x163B,
    )
} | {
    f"7 {MATH:04X}:{ip:04X}" for ip in (
        0x1BF, 0x1D6, 0x1E6, 0x25F, 0x268, 0x6EC, 0x6F2, 0x707,
        0x727, 0x72C, 0x73E, 0x741, 0x76C, 0x771, 0x783, 0x788,
    )
}

# Entries published through the IVT and the KOEI process manager.
EXTRA = (
    (0x98A, 0x9C6),
    (0x1BC, 0x1EE, 0x5AF),
    (0x1A2, 0x247, 0x276),
    (0x2B8, 0x6A8, 0x713, 0xF7F, 0xFD9),
    (0x23C, 0x365, 0x411, 0x2C7, 0x34D, 0x29C, 0x8AE),
    (0x18, 0x2345, 0x2368, 0x2369, 0x28A1, 0x56B5, 0x583B, 0x5C5E,
     0x4271, 0x4282, 0x418F, 0x41F7, 0x40AB, 0x3DDF, 0x3E1D, 0x4476, 0x445C, 0x4738, 0x48BF, 0x4BFC),
    (0x14DB, 0x74B9, 0x758D, 0x7600),
    (0x2049,),
    (0xDF5, 0x6EC7, 0x6F9B, 0x700E),
)
TABLES = (
    ((0x6DA, 3),),
    ((0x21C, 13),),
    (),
    ((0x20E, 5), (0x21A, 8), (0x22A, 5), (0x12FE, 24)),
    ((0xDB4, 11), (0xDCB, 11)),
    ((0x3D, 39), (0x4257, 12)),
    ((0xA9, 5), (0xE87, 5)),
    ((0x1380, 5), (0x1B6B, 5)),
    ((0x1DA, 5), (0x9C5, 5)),
)


def prepare(module, raw):
    base = BASE[module]
    entry = (base + 0x1400, 0xBE5) if module == 7 else (base, ENTRY[module])
    data, ss, sp = load_dos(raw, base, entry=entry, com=module < 5)
    image = module, base, data, ss, sp
    roots = [(base, ip) for ip in (ENTRY[module], *EXTRA[module])]
    for start, count in TABLES[module]:
        roots.extend(near_table(data, base, start, count))
    if module < 6:
        return image, data, roots

    ds, limit = {6: (0xBEA0, 1), 7: (0x51CB0, 0x36CF), 8: (0xB8A0, 1)}[module]
    sites = tuple(Analyzer(raw).relocation_sites())
    for _, targets in relocated_far_tables(data, sites, 0, ds, min_count=6):
        roots.extend(t for t in targets if t[0] < base + limit)
    roots.extend(t for _, t in relocated_far_pointers(data, sites, ds, ds + 0x6690 if module == 7 else len(data))
                 if t[0] < base + limit and t[0] != base + 0x1400)

    def callbacks(part, relocs):
        roots.extend(t for _, _, t in relocated_far_immediates(part, relocs)
                     if t[0] < base + limit and t[0] != base + 0x1400)

    callbacks(data, sites)
    if module == 7:
        roots.extend((base + 0x3CE, ip) for ip in (0x7A5, 0x879, 0x8EC))
        # The LINK handler at 1400:07CA uses two parallel DGROUP tables.
        body, stubs = link_mz_overlays(
            raw, base, data, OVERLAY, 0x12776, 1021,
            bias_table=ds + 0x66A4, number_table=ds + 0x677A, on_overlay=callbacks,
        )
        roots.extend(stubs)
        resident = bytearray(data)
        # The static dispatch replaces the loader and its termination hook.
        struct.pack_into("<I", resident, ds + 0x6690, 0)
        image = module, base, resident, ss, sp
        for pos, n in ((0x20, 13), (0x874, 164), (0xC14, 4), (0xC31, 4)):
            roots.extend(near_table(data, MATH, 0x10080 + pos, n))
        roots.extend((MATH, ip) for ip in (0x3A, 0xCB0, 0xC39, 0xC1C, 0xE68, 0xE8C))
        body.extend(bytes((EMU87_RETF[0] - base) * 16 + EMU87_RETF[1] - len(body)))
        body.append(0xCB)
        roots.append(EMU87_RETF)
        data = bytes(body)
    return image, data, roots


def analyze(module, base, data, roots):
    def indirect(cs, inst, add):
        if module < 6 or cs == MATH:
            return
        targets = bx_switch_targets(data, base, cs, inst)
        for target in targets:
            add(*target)
        if targets and cs >= OVERLAY:
            static_bx_jump(inst, targets, invalid="missing")

    def replace(cs, inst):
        if module == 3 and inst.address == 0x15CA:
            # BGMSEQ writes F000h through POPF then reads it with PUSHF.
            # Bit 15 is reserved and reads as zero on a 386.
            return inst.length, "cpu->flags=pop16(cpu)&0x7fd7;cpu->ip=0x15cb;"
        if module == 3 and inst.address == 0x1628:
            # CPUID is unreachable on the host's 386 (AC and ID are fixed).
            return 8, "missing(cpu);"
        if cs == MATH:
            if inst.address == 0xF0:
                return msem87_probe(data, base, inst)
            if inst.fpu and not inst.emu87_int:
                return inst.length, "missing(cpu);"
        if cs >= OVERLAY and inst.emu87_operand_ip is not None:
            return staged_emu87(inst, *EMU87_RETF, interrupt="interrupt")

    noreturn = {(base, ENTRY[module] + 0x104)} if module >= 6 else ()
    return discover(
        module, base, data, roots, indirect=indirect, replace=replace,
        noreturn_calls=noreturn, emu87_ints=module == 7,
    )


def programs(game):
    return [prepare(i, checked_file(game, name, HASHES)) for i, name in enumerate(HASHES)]


def generate(game, out):
    prepared = programs(game)

    def translate(module, base, data):
        return analyze(module, base, *prepared[module][1:])

    generate_images(out, (p[0] for p in prepared), translate)


def package_assets(game, out):
    """Keep user records, saves and the scratch file separate from assets."""
    assets = """
        BTNGRP.S5 BUDOUKAI.S5 CALC.S5 CANMA.S5 CANMB.S5 CANMD.S5 EDPAL.S5
        END1.S5 END2.S5 END3.S5 END4.S5 ENDSCR.S5 ESTL.S5 FMAP.S5
        FONT.S5 GRAPH.S5 HANIME.S5 HEGRP.S5 HENV.S5 HEXGRP.S5 HEXMAP.S5
        HIBACK.S5 HIGRP.S5 HUNIT.S5 HWGRP.S5 IKKI1.S5 IKKI2.S5 IKKIHAI.S5
        IMDATA.S5 IMODE.S5 ITEM.S5 KAODATA.S5 KAODATAP.S5 KAOEX.S5 LOGO.S5
        MAINMAP.S5 MAINWIN.S5 MAP256.S5 MAPANM.S5 MESSAGE.S5 MUSIC.S5 MUSIC21.S5
        OPEN1.S5 OPEN2.S5 OPEN3.S5 OPENPLD.S5 OPMONO.S5 OPMONO2.S5 OPMONO3.S5
        OPTITLE.S5 OPV.S5 PACKGRP.S5 PAL256.S5 PCM.S5 SNDATA.S5 TAIKEN1.S5
        TAIKEN2.S5 TAIKI.S5 VERSION.S5 ZIKU.16P
    """
    out.mkdir(exist_ok=True)
    for name in assets.split():
        shutil.copyfile(dos_file(game, name), out / name)


def seed_files(game, out):
    for name in ("NBDATA.S5", "NIDATA.S5", "SAVEDATA.S5", "SAVEDATA.S5P", "SWAPFILE.S5",
                 "ENDDATA.S5"):
        shutil.copyfile(dos_file(game, name), out / name)
