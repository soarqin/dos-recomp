"""Schwarzschild EX, Chinese CD edition. Translate the PLAY.BAT chain."""

import re

import blocks16
import step16
from analyze import load_dos

from common.assets import copy_assets
from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "SchexNative"
VERIFY_TARGETS = ()

HASHES = {
    "XHD.COM": "7c9e81a2a11c9c02b7277d69a8149dbb40c7d5efbe357d5ff5c4d61354e99c76",
    "CDP.COM": "3a6492f1c31fb36d81557ab882b440755d501004cac64f94a050a500e00674a0",
    "TSR1.EXE": "2f86a3a6191e0b96813272b63f525a4f93731ecc28c250abe1fe0ac8a57f3032",
    "TSR.EXE": "86d24982640291c8a8bcca47d1b903e02dcac6e5819eac47873bd762990dc97b",
    "START.EXE": "0379dfa475b1cb64d729a1da605d164f6ff106c9cee973a724286e67dd1165df",
    "FLI.EXE": "a521d987e8343af39dd61568d3dc9719cfc97f67106edbb76592c1e582d390c6",
    "XLD.EXE": "b2faf7e1262db931728d0a935e714f634f99d2297992cb61a67267f85072c0c8",
    "OP.EXE": "47bcc62923b57030d9a09a58abee869f237c61a39745e2e420463d2fffe8c090",
    "MAIN.EXE": "e942b023140d36e0f94826182047fe78175453e0ca90bca71b78a1b7a677598b",
    "SENTOU.EXE": "00cad2d0b11bd5f9bfc32c71386483bc58d8750350ec8b31256c3d70de0c6923",
    "INTER.EXE": "f6d8718fb5f434c25da81a1b583c2c48761840ba7954eec2bbad926c859d9684",
    "ED.EXE": "91c5ac6158f08d0b2db21d4ed0e922aa42b1b193d346a122541afa4fadb175de",
}
MEDIA = {
    "schex.cue": "c3482ad7f038e02c337205aa02fc08c6c84af6d1abd98e7ca7eddcfdc89a759a",
    "schex.iso": "4552efca6facea5aec0037fdcb5af15262d3f4fe79c90ba8d4ac9306ff945432",
}

# The four residents stay below START, whose EXEC children reuse one arena.
BASES = (0x200, 0x310, 0x450, 0x6A0, 0x900) + (0x1000,) * 7
ENTRY = {0: 0x100, 1: 0x100, 2: 0x2D}
VECTORS = {0: (0xC02,), 1: (0xCDA,), 2: (0xEF,), 3: (0x3B4, 0x406)}
# INT 75h, 71h and D8h dispatch on AH.
TABLES = {
    0: (0x200, 0x200, 0xC44, 32),
    1: (0x310, 0x310, 0xD1C, 32),
    2: (0x450, 0x4C2, 0x6ED, 256),
}
STAY = {0: (0xD5D, 0xD8E), 1: (0xED3, 0xF14, 0xF45)}
MATH = {8: 0x4BF7, 9: 0x4221}
# Borland startup/shutdown records in DGROUP and the preceding format vectors.
CRT = {
    4: (0x5A4, 3), 5: (0x42A, 3), 6: (0x818, 2), 7: (0x29A4, 3),
    8: (0xC202, 6), 9: (0x2BE2, 7), 10: (0x1A62, 3), 11: (0x1916, 3),
}
# Console break, stream finalizers, spawn/search, printf and scanf callbacks.
CALLBACKS = {
    4: (0x1716, 0xA0B, 0xA23, 0x2BC1, 0x242E, 0x3CD5, 0x3F55, 0x3F7B),
    5: (0x2FF, 0x3172, 0x31AF),
    6: (0xAF1, 0x323F, 0x3265, 0x29B7, 0x30B7, 0x25B6, 0x2FA0, 0x2F81),
    7: (0x2FF, 0x3EFD, 0x3F3A, 0x3B56, 0x3D02, 0x2F26),
    8: (0x11D9, 0x4DDD, 0x4E1A, 0x49FE, 0x4BE2, 0x3C4A),
    9: (0x11D9, 0x54A0, 0x54DD, 0x4AC6, 0x52A5, 0x3D12),
    10: (0x32D, 0x3B1F, 0x3B47, 0x381B, 0x398C, 0x2E14),
    11: (0x32D, 0x3B1F, 0x3B47, 0x381B, 0x398C, 0x2E14),
}
# Interrupts and mouse callbacks passed by address, grouped by code segment.
HANDLERS = {
    7: (0x1742, (0x733, 0x38)),
    8: (0x267B, (0x85A, 0x785, 0x833, 0x40)),
    9: (0x3DD2, (0x82E, 0x769, 0x807, 0x3F)),
    10: (0x1640, (0x73F, 0x3A)),
    11: (0x16BE, (0x741, 0x3C)),
}

# INT 11h reports no x87 and PUSH SP is 386-style. Neither hardware probe runs.
DEAD_BLOCKS = {
    f"{m} 1000:03{suffix}"
    for m in MATH
    for suffix in "A4 A6 AB AD B2 B5 BA BE C0 CA CD CF DD E7 EA EC F4".split()
}


def images(game):
    cd = dos_file(game, "CD")
    for name in MEDIA:
        checked_file(cd, name, MEDIA)
    for m, name in enumerate(HASHES):
        base = BASES[m]
        raw = checked_file(game, name, HASHES)
        yield m, base, *load_dos(raw, base, entry=(base, ENTRY.get(m, 0)), com=m < 2)


def analyze(m, base, data):
    roots = {(base, ENTRY.get(m, 0))}
    roots.update((base, ip) for ip in VECTORS.get(m, ()))
    roots.update((base, ip) for ip in CALLBACKS.get(m, ()))
    if m in HANDLERS:
        seg, handlers = HANDLERS[m]
        roots.update((seg, ip) for ip in handlers)
    if m in TABLES:
        roots.update(blocks16.near_tables(data, base, [TABLES[m]]))
    if m in CRT:
        ds = (word(data, 1) - base) * 16
        start, count = CRT[m]
        pos = ds + start
        roots.update(blocks16.near_table(data, base, pos + 2, count, 6))
        roots.update(blocks16.near_table(data, base, pos - 8, 4))
        roots.update((base, match.end()) for match in re.finditer(rb"\xe8\0\0\xe9..", data[:0x2900], re.S))
    if m in MATH:
        # Borland INT 34h..3Eh software floating point and dispatch tables.
        fp = MATH[m]
        roots.update((fp, ip) for ip in (0x2152, 0x26E0, 0x2692, 0x2697, 0x269C))
        roots.update(blocks16.near_tables(data, base, [
            (fp, fp, 0x209C, 48), (fp, fp, 0x2435, 16), (fp, fp, 0x2520, 32),
            (fp, fp, 0x257B, 6), (fp, fp, 0x26C6, 13),
        ]))

    def indirect(cs, inst, add):
        for target in blocks16.switch_targets(data, base, cs, inst):
            add(*target)

    def replace(cs, inst):
        if inst.mnemonic == "call far" and (
            (m == 0 and inst.raw == b"\x2e\xff\x1e\x0f\x09")
            or (m == 3 and inst.raw in (b"\x26\xff\x1e\x9f\x03", b"\x2e\xff\x1e\x9f\x03"))
        ):
            return step16.host_far_call(inst, "xms")
        if m in CRT and cs == base and inst.raw == b"\xff\x5e\xfc":
            blocks16.stack_interrupt(inst, -12)
        if m in MATH and cs == base and inst.fpu and not inst.emu87_int:
            if not 0x3A4 <= inst.address < 0x3F6:
                raise ValueError(f"Unexpected hardware FPU instruction at {cs:04x}:{inst.address:04x}")
            return inst.length, "missing(cpu);"
        # AH=31h is set before the paragraph-count calculation. Suppress
        # fallthrough into the adjacent text, then restore the real vector.
        if m in STAY and inst.address in STAY[m]:
            assert inst.raw == b"\xcd\x21"
            inst.op1.disp = 0xFE

    # The three-byte call immediately preceding the cached DGROUP exits on low memory.
    stop = {(base, word(data, 6) - 3)} if m in CRT else set()
    code, heads = blocks16.discover(
        m, base, data, roots, indirect=indirect, replace=replace,
        emu87_ints=m in MATH, noreturn_ints=(0xFE,), noreturn_calls=stop,
    )
    for ip in STAY.get(m, ()):
        code[base, ip].op1.disp = 0x21
    return code, heads


def generate(game, out):
    generate_images(out, images(game), analyze)


def package_assets(game, out):
    # START probes the original EXE names before issuing EXEC.
    programs = " ".join(tuple(HASHES)[5:])
    copy_assets(game, out, f"{programs} *.LST HWAEI*.DAT CD_TRK.CFG SCHWA.CFG SETUP.INI 2.FLI",
                folders="DAT VIS CD")
