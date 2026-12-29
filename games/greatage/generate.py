"""Translate the PLAY.BAT programs and the dynamically loaded EGA/VGA driver."""

from analyze import load_mz
from blocks16 import discover, near_table, stack_interrupt, writable_far
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_IP,
    UC_X86_REG_SP, UC_X86_REG_SS,
)

from common.assets import copy_assets
from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "GreatAgeNative"
HASHES = {
    "SDFA.EXE": "79eb0570ba13ad972f1f62952e0aedb0e8441df555561529ad106a8d0e904b13",
    "GRT.EXE": "dfbd230a968de4613a79f74041faa2f022c11e929f70e32c131e9bfa0435cd49",
    "WAR.EXE": "11dbfcf24686ab7765f788b38514cefd2039d0f60b6bd517d89fb5a84c068015",
    "SR.EXE": "991d67544539eda7e946eed3e301cca853d0fdfa39a5660f5a57fe0edb1fdb29",
    "GRTE.EXE": "df344af67f20bca4e4241c2551f35d94521fe1cc8e91527161f9d2cd1229a7c2",
    "EGAVGA.BGI": "7ae39c91fc70ca387209ee3c7b407df4d0a8354ab3e6cbf2db1af0c7fc463c97",
}
ENTRY = (0, 0, 0xB9C, 0x50, 0)

# Only the hardware x87 branch of the SR probe is unavailable on this host.
DEAD_BLOCKS = {f"3 0C65:{ip}" for ip in
               "088F 0897 089A 089D 08A0 08A3 08A6 08A9 08AC 08AF 08B7".split()}


def unpack(data, ss, sp, cs, ip):
    """Follow PKLITE to the relocated Borland startup, also at linear 2000h."""
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x2000, data)
    uc.mem_write(0x1F02, b"\x00\xa0")
    for reg, value in (
        (UC_X86_REG_CS, cs), (UC_X86_REG_SS, ss), (UC_X86_REG_SP, sp),
        (UC_X86_REG_DS, 0x1F0), (UC_X86_REG_ES, 0x1F0),
    ):
        uc.reg_write(reg, value)
    uc.emu_start(cs * 16 + ip, 0x100000, count=1)
    uc.emu_start(uc.reg_read(UC_X86_REG_CS) * 16 + uc.reg_read(UC_X86_REG_IP),
                 0x2000, count=1000000)
    regs = UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP
    if tuple(uc.reg_read(r) for r in regs) != (0x200, 0, 0x60A, 0x80):
        raise ValueError("Unexpected SDFA startup")
    return bytes(uc.mem_read(0x2000, 0x40A0)), 0x60A, 0x80


def images(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        if module == 5:
            yield module, 0x9000, raw[0xA0:], 0, 0
        elif module == 0:
            yield module, 0x200, *unpack(*load_mz(raw, 0x200))
        else:
            data, ss, sp, cs, ip = load_mz(raw, 0x800)
            if (cs, ip) != (0x800, ENTRY[module]):
                raise ValueError(f"Unexpected entry in {name}")
            yield module, cs, data, ss, sp


def prepare(module, base, data):
    roots = [(base, 0)]
    stop = set()
    if module == 5:
        # The Graph filter installs CALL FAR filter:callback over RET at
        # EGAVGA:0010. Keep the file image unchanged until the guest writes it.
        data = data[:0x10] + b"\x9a\xc8\x03\x77\x58" + data[0x15:]
        roots.extend(near_table(data, base, 0x16, 46))
        roots.extend(near_table(data, base, 0x82, 8))
        roots.extend(near_table(data, base, 0x30F, 4))
    elif module in (0, 1, 4):
        # Borland startup table, formatted output and cleanup callbacks.
        first = (word(data, 1) - base) * 16 + word(data, 0x12D)
        roots.extend(near_table(data, base, first - 8, 4))
        roots.extend(near_table(data, base, first + 2, 2 if module else 1, 6))
        roots.extend(near_table(data, base, 0xD53 if module else 0xB8E, 24))
        roots.append((base, 0x2CE if module else 0x291))
        if module == 0:
            roots.append((base, 0x1641))
            roots.extend(near_table(data, 0x3B4, 0x1B40 + 0x11BB, 7))
            roots.extend([(0x3B4, 0x1298), (0x3B4, 0x1319)])  # IRQ0 and INT 66h
        else:
            roots.extend((base, ip) for ip in ((0x3678, 0x363B) if module == 1 else (0x3624, 0x35E7)))
            # PKWARE reader and writer callbacks, explode trampoline, stdio.
            roots.extend([(0xB6B, 0x338), (0xB6B, 0x383), (0xD2C, 0xCA8), (base, 0x2C9A)]
                         if module == 1 else
                         [(0xB65, 0x35D), (0xB65, 0x3A8), (0xDC8, 0xCB2), (base, 0x2C46)])
            roots.extend(near_table(data, base, 0x318C if module == 1 else 0x3138, 4))
            roots.extend(near_table(data, base, 0x337C if module == 1 else 0x3328, 7))
    else:
        war = module == 2
        rt, graph, crt = (0x5A77, 0x56C6, 0x5A15) if war else (0xC65, 0x8C4, 0xC03)
        roots = [(base, ENTRY[module]), (0x5555 if war else 0x8A7, 0x45)]
        # System exception vectors, ExitProc continuation and TextRec methods.
        roots.extend((rt, ip) for ip in (
            (0xA9, 0xAE, 0xD7, 0xDF, 0xE6, 0x123, 0x60C, 0x6E8, 0x718, 0x73D, 0x75D)
            if war else
            (0x9D, 0xC6, 0xCE, 0xD5, 0x112, 0xC21, 0xCFD, 0xD2D, 0xD52, 0xD72)
        ))
        roots.append((crt, 0x12D if war else 0x12F))
        roots.extend((crt, ip - (not war)) for ip in (0x35A, 0x392, 0x43F, 0x470))
        roots.extend((graph, ip) for ip in (
            (0x55, 0xA3, 0xB7, 0xD0) if war else (0x55, 0xA5, 0xB9, 0xD4)
        ))
        stop.add((rt, 0xE9 if war else 0xD8))
        # Graph moves its filter down to a paragraph boundary before dispatch.
        pos = data.index(b"\x2e\xff\x2e\x70\x00") - 10
        start = pos & ~15
        size = (crt - base) * 16 - pos
        aligned = bytearray(data)
        aligned[start:start + size] = data[pos:pos + size]
        data = bytes(aligned)
        filt = base + start // 16
        roots.append((filt, 0))
        shift = 0x80 if war else 0
        roots.append((filt, 0x348 + shift))
        roots.extend(near_table(data, filt, start + 0x320 + shift, 10, 4))
        for off, count in ((0x13, 46), (0x4CD + shift, 8),
                           (0x172E + shift, 4), (0x17AF + shift, 4)):
            roots.extend(near_table(data, filt, start + off, count))
        if not war:
            # Turbo Pascal's software floating point vectors and dispatch tables.
            roots.extend([(rt, 0x3283), (rt, 0x2F53)])
            for off, count in ((0x31E3, 48), (0x3565, 16), (0x3649, 32), (0x36A1, 6)):
                roots.extend(near_table(data, rt, (rt - base) * 16 + off, count))

    def replace(cs, inst):
        if module == 5 and inst.address == 0x10:
            writable_far(inst)
        if module in (1, 4) and cs == base and inst.address == 0x18BF:
            stack_interrupt(inst, -12)
        if module == 3 and cs == 0xC65 and inst.fpu and not inst.emu87_int:
            if inst.address in (0x875, 0x879):
                return inst.length, f"cpu->ip={inst.address + inst.length};"
            return inst.length, "missing(cpu);"

    return data, *discover(module, base, data, roots, replace=replace,
                           noreturn_targets=stop, emu87_ints=module == 3)


def analyze(module, base, data):
    return prepare(module, base, data)[1:]


def generate(game, out):
    generate_images(out, images(game), analyze, movable={5})


def package_assets(game, out):
    # The DOS programs share a flat resource directory, including paired save files.
    copy_assets(game, out, "*", exclude="*.EXE *.DLL *.BAT *.INI *.SO *.DYLIB DOSPORTS.LST")
