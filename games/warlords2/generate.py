"""Link the Chinese font TSR and Borland overlays before lifting the DOS game."""

import re
import struct

import blocks16
import step16
import vroomm
from analyze import load_dos, load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.assets import copy_assets
from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Warlords2Native"
VERIFY_TARGETS = ()
HASHES = {
    "START.EXE": "bcd026fc5635eaeab75fc4174551c68a810e73aa988d7a85b4c69806dce7c047",
    "WARLORD2.EXE": "4a9414aca4705827c223390369334283436625cd9e9ce92f8e546b4011098fff",
    "W2DRV.COM": "7db2b0d825770f98193f0c5256bfb91f3026a42a5367919544d79bad912c01c4",
}
# Equipment word reports no x87. The alternate 8086 and 387 probes cannot run.
DEAD_BLOCKS = {f"0 0600:0F{ip}" for ip in
               "7A 7C 81 83 88 8B 90 94 96 A0 A3 A5 B3 BD C0 C2 CA".split()}
DEAD_BLOCKS.update(f"1 0600:{int(s[-4:], 16)-0x35:04X}" for s in tuple(DEAD_BLOCKS))
FONT = 0x100
GAME = 0x600
MATH = 0x1C81
VECTORS = {0x224: 0x7AE, 0x229: 0x7F8, 0x22E: 0x10F}


def driver(raw):
    # Both packing layers need scratch space below the load paragraph.
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    for r in (x.UC_X86_REG_CS, x.UC_X86_REG_DS, x.UC_X86_REG_ES, x.UC_X86_REG_SS):
        uc.reg_write(r, 0x1000)
    uc.reg_write(x.UC_X86_REG_SP, 0xFFFE)
    uc.mem_write(0x10002, b"\0\xa0")
    uc.mem_write(0x10100, raw)
    uc.emu_start(0x10100, 0x11AA8, count=2000000)
    if uc.reg_read(x.UC_X86_REG_IP) != 0x1AA8:
        raise ValueError("W2DRV did not reach the video initializer")
    font = uc.mem_read(0x10000, 0x1A98)
    # Installer writes C4 5E to complete LES BX,[BP-4] before going resident.
    font[0x7F1:0x7F3] = b"\xc4\x5e"
    return font


def intro(raw):
    # START.EXE unpacks its LZEXE image back to the original load segment.
    data, ss, sp, cs, ip = load_mz(raw, GAME)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(GAME * 16, data)
    for r, v in ((x.UC_X86_REG_CS, cs), (x.UC_X86_REG_SS, ss), (x.UC_X86_REG_SP, sp),
                 (x.UC_X86_REG_ES, GAME - 16), (x.UC_X86_REG_DS, GAME - 16)):
        uc.reg_write(r, v)
    uc.emu_start(cs * 16 + ip, GAME * 16, count=2000000)
    state = tuple(uc.reg_read(r) for r in (x.UC_X86_REG_CS, x.UC_X86_REG_IP,
                                          x.UC_X86_REG_SS, x.UC_X86_REG_SP))
    if state != (GAME, 0, 0x180C, 0x80):
        raise ValueError("Unexpected START entry")
    return uc.mem_read(GAME * 16, 0x120C0), *state[2:]


def resident(raw):
    data, ss, sp = load_dos(raw, GAME, entry=(GAME, 0))
    image = bytearray(data)
    relocs = []
    placed = vroomm.place(image, relocs, raw, 0x39B40, GAME,
                          [(0xB000, 0xF000), (0xF100, 0xFF00)])
    if len(placed) != 70 or sum(n for _, _, _, n in placed) != 957:
        raise ValueError("Unexpected VROOMM directory")
    for ip, seg in relocs:
        pos = seg * 16 + ip
        struct.pack_into("<H", image, pos, word(image, pos) + GAME)
    for pos in (0x3F4A, 0x3F74):
        image[0x30A60 + pos] = 0xFF
    # Explicit requests to cache overlays in EMS or XMS are redundant too.
    for ip in (0x8E9, 0xAB3):
        pos = (0x1B5B - GAME) * 16 + ip
        image[pos:pos + 3] = b"\x31\xc0\xcb"
    return image, ss, sp


def link(image, font):
    # The host supplies the INT 66h DIGPAK and MIDPAK resident services.
    for ip in (0x3F5, 0xD3B):
        image[ip:ip + 4] = b"\xb8\x01\0\xcb"
    for ip in (0x4A5, 0xDEB):
        image[ip] = 0xCB
    # Resolve only the calls to the far jumps W2DRV installs in the IVT.
    sites = ((0x9F2B, 0x9FD1, 0x4F5E) if len(image) == 0x120C0 else
             (0x11C9D, 0x11D43, 0xE37A1, 0xEE7A3))
    for pos in sites:
        op, slot, seg = struct.unpack_from("<BHH", image, pos)
        if op != 0x9A or seg or slot not in VECTORS:
            raise ValueError(f"Unexpected font call at {pos:05X}")
        struct.pack_into("<HH", image, pos + 1, VECTORS[slot], FONT)
    return bytes(font + image)


def images(game):
    font = driver(checked_file(game, "W2DRV.COM", HASHES)).ljust((GAME - FONT) * 16, b"\0")
    for module, name, loader in ((0, "WARLORD2.EXE", resident), (1, "START.EXE", intro)):
        image, ss, sp = loader(checked_file(game, name, HASHES))
        yield module, FONT, link(image, font), ss, sp


def analyze(module, base, data):
    crt = (GAME - base) * 16
    ds = (word(data, crt + 1) - base) * 16
    roots = [(GAME, 0), (GAME, 0x174)]
    for pos in range(ds + word(data, crt + 0x130), ds + word(data, crt + 0x162), 6):
        if data[pos] != 0xFF:
            roots.append((word(data, pos + 4) if data[pos] else GAME, word(data, pos + 2)))
    if module == 0:
        table = crt + 0x2E8B0
        for pos in range(table, table + 137 * 8, 8):
            if word(data, pos + 4) == 3:
                cs = word(data, pos)
                count = word(data, (cs - base) * 16 + 12)
                roots.extend((cs, 0x20 + 5 * k) for k in range(count))
        roots.extend(((0xB50, 2), (0xEAC, 0x1F5), (0x112F, 0x760), (0x112F, 0x770)))
        callbacks = (0x1C6F, 0x5271, 0x1180, 0x131A, 0x162D, 0x1625, 0x4904, 0x4987, 0x49AF, 0x458C)
        fp, manager, backends, bitmap = MATH, 0x12F6, 0x329A, 0x14E47
    else:
        roots.append((0xC32, 0x187))
        callbacks = (0x1BD8, 0x4871, 0x114B, 0x12E5, 0x15F8, 0x15F0, 0x4560, 0x45E3, 0x460B, 0x41E8)
        fp, manager, backends, bitmap = 0x137A, 0x123A, 0xC06, 0xD387

    xms_call = b"\xff\x1e" + struct.pack("<H", backends + 0x62)
    # Borland emulated 8087, formatting, scanf continuations and stream cleanup.
    roots.extend((fp, ip) for ip in (0x2152, 0x26E0, 0x2692, 0x2697, 0x269C))
    roots.extend(blocks16.near_tables(data, base, [
        (fp, fp, 0x209C, 48), (fp, fp, 0x2435, 16), (fp, fp, 0x2520, 32),
        (fp, fp, 0x257B, 6), (fp, fp, 0x26C6, 13),
    ]))
    roots.extend((GAME, ip) for ip in callbacks)
    roots.extend((GAME, m.end()) for m in re.finditer(rb"\xe8\0\0\xe9..", data[crt:crt + 0x2800], re.S))
    # Each backend installs five transfer, allocation and detection routines.
    for record in range(backends, backends + 8, 2):
        roots.extend(blocks16.near_table(data, manager, ds + word(data, ds + record), 5))
    # Consecutive MOV pairs install the segment and offset of each blitter.
    for pos in range(bitmap, bitmap + 96, 12):
        roots.append((word(data, pos + 4), word(data, pos + 10)))

    def indirect(cs, inst, add):
        # The numeric formatter indexes three precision handlers without a guard.
        precision = (cs, inst.address) == (GAME, 0x16A5 if module else 0x16DA)
        targets = blocks16.switch_targets(data, base, cs, inst,
                                          default_count=3 if precision else None)
        if not targets and inst.mnemonic == "jmp" and inst.op1.seg == "cs" and cs != fp:
            raise ValueError(f"Unknown switch at {cs:04X}:{inst.address:04X}")
        for target in targets:
            add(*target)

    def replace(cs, inst):
        if cs == manager and inst.raw == xms_call:
            return step16.host_far_call(inst, "xms")
        if cs == GAME and inst.raw == b"\xff\x5e\xfc":
            blocks16.stack_interrupt(inst, -12)
        if cs == GAME and inst.fpu and not inst.emu87_int:
            if not 0xF45 <= inst.address < 0xFCC:
                raise ValueError(f"Unexpected x87 instruction at {cs:04X}:{inst.address:04X}")
            return inst.length, "missing(cpu);"

    return blocks16.discover(module, base, data, roots, indirect=indirect, replace=replace,
                             emu87_ints=True, noreturn_calls={(GAME, 0x28E)})


def generate(game, out):
    generate_images(out, images(game), analyze)


def package_assets(game, out):
    copy_assets(
        game, out,
        "*.AD *.ADV *.DAT *.FIN *.FNT *.HST *.INI *.ME *.PAL *.PCK *.SGN",
        folders="CARDS DATA DRAGON ERYTHEA HADESHA HELP ISLADIA PICS RANDOM SORCERY SOUND START "
        "TERRAIN0 TUTORIA UDB",
    )
    (out / "SAVE").mkdir(exist_ok=True)
