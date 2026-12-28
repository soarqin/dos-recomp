"""Translate the KOEI launcher, resident FM driver and three MZ images."""

from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_pointers
from blocks16 import bx_switch_hook, discover, near_table, stack_interrupt
from step16 import opcode_patch, opcode_variants

from common.assets import copy_assets
from common.dos import checked_file
from common.translate import generate_images

TARGET = "Khan3Native"
VERIFY_TARGETS = ()
HASHES = {
    "KOEI.COM": "a01afd679d20f4c09f40e85a003875293635bda38be12f3fb35bd4e0ba3e016d",
    "FMDRV.COM": "eec697595070ee6aae0fdd520e27e4e5849f5123584e1c3a99171f4b845418fe",
    "OPEN.EXE": "a4ddd434cd3481483dcbce2cfd359330f50e3fd52a06da4031bf4c34ae2e3ec1",
    "MAIN.EXE": "ffb4218becda0f762ad94158f9fc64af4f90a36ae5c8a8d3d5a1c53ee347374c",
    "END.EXE": "eb33b2a3c46654f30f9febd22a2011f9bec7f09e17756888759f86f519630718",
}
ENTRY = (0x100, 0x100, 0x3BC0, 0x43CE, 0x3B44)


def images(inputs):
    for m, raw in enumerate(inputs):
        base = (0x200, 0x300)[m] if m < 2 else 0x900
        yield m, base, *load_dos(raw, base, entry=(base, ENTRY[m]), com=m < 2)


def analyze(m, base, data, raw):
    roots = [(base, ENTRY[m])]
    if m == 0:
        # INT 24h and fallback INT 33h.
        roots.extend([(base, 0x298), (base, 0x2D4)])
    elif m == 1:
        roots.extend((base, ip) for ip in (0x108, 0x10A, 0x10C, 0x10E, 0x1D0))
        for start, count in ((0x245, 14), (0xB44, 21), (0xE8C, 21), (0x100C, 5)):
            roots.extend(near_table(data, base, start, count))
    else:
        # DGROUP callbacks, followed by far addresses passed in registers.
        sites = list(Analyzer(raw).relocation_sites())
        start, end = {2: (0xF3B0, 0xF3B8), 3: (0x3D1E8, 0x47480), 4: (0xD22E, 0xD236)}[m]
        roots.extend(p for _, p in relocated_far_pointers(data, sites, start, end))
        # MAIN also constructs a data pointer to segment 371F. Its code
        # ends before the resource area at image offset 31640.
        for _, _, target in relocated_far_immediates(data, sites, cx_dx=True):
            if m != 3 or target[0] < base + 0x3164:
                roots.append(target)
        if m == 3:
            # MOV CX,67AA / MOV BX,seg and paired absolute stores
            # to the far callback slots at DS:4CCC..4CD7 and DS:B1CA.
            roots.extend((base + seg, ip) for seg, ip in (
                (0, 0x67AA), (0, 0x61D0), (0, 0x8370), (0, 0x9DB0),
                (0xF5C, 0xF13A), (0x1EDC, 0x5884), (0x1EDC, 0x43BE),
                (0x1EDC, 0xD2E6), (0x2E56, 0x2706),
            ))
            # The two decompression modes jump through DS:2252.
            roots.extend([(base, 0x195E), (base, 0x198C)])
        # DOS break, critical error, divide and CRT shutdown.
        handlers = {
            2: (0x3E, 0x9D, 0x3C83, 0x412C, 0x4B36),
            3: (0x4A2A, 0x4A89, 0x4491, 0x490A),
            4: (0x45F0, 0x464F, 0x3C07, 0x40D0),
        }
        roots.extend((base, ip) for ip in handlers[m])
        roots.extend(near_table(data, base, {2: 0xEF2, 3: 0xD17, 4: 0xDDC}[m], 5))

    def unguarded(cs, delta):
        return {43: 5, 44: 5, 15: 6, 9: 3, 17: 7, 11: 4, 73: 6, 86: 6, 98: 8}.get(delta)

    indirect = bx_switch_hook(m, base, data, unguarded=unguarded) if m >= 2 else None
    glyph = (0, 0, 0x9C9, 0x7EE, 0x8B3)[m]
    interrupts = {2: (0x3EEC, 0x3F76), 3: (0x4698, 0x4722), 4: (0x3E5E, 0x3EE8)}

    def replace(cs, inst):
        # Writable OR/AND instructions select the four glyph planes.
        if cs == base and glyph and inst.address in range(glyph, glyph + 60, 15):
            return opcode_patch(inst, (b"\x0a\xc6", b"\x08\xf0", b"\x20\xd0"), invalid="missing")
        # The map colour matcher inverts selected planes before intersecting them.
        if m == 3 and cs == base and inst.address in range(0xCB2, 0xCD1, 10):
            return opcode_variants(inst.address, (b"\x90\x90", b"\xf6\xd0"), invalid="missing")
        if cs == base and inst.address in interrupts.get(m, ()):
            stack_interrupt(inst, 6)

    # The CRT exit call precedes its inline DGROUP segment word.
    noreturn = {(base, ENTRY[m] + 0xF1)} if m >= 2 else set()
    return discover(m, base, data, roots, indirect=indirect, replace=replace, noreturn_calls=noreturn)


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]
    generate_images(out, images(inputs), lambda m, base, data: analyze(m, base, data, inputs[m]))


def package_assets(game, out):
    copy_assets(game, out, "*.DAT *.16P *.GK2")
