"""Translate the three LOV.BAT programs and RUN's replaceable sound drivers."""

from analyze import load_mz
from blocks16 import discover, near_table, near_tables, writable_rel16
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc
from unicorn.x86_const import (
    UC_X86_REG_CS, UC_X86_REG_DI, UC_X86_REG_DS, UC_X86_REG_ES, UC_X86_REG_IP,
    UC_X86_REG_SP, UC_X86_REG_SS,
)

from common.assets import copy_assets
from common.dos import checked_file
from common.translate import generate_images

TARGET = "LovNative"
VERIFY_TARGETS = ()
HASHES = {
    "TITLE.EXE": "5185846c1bd3e59d47e8cf7c39ea703e2375aac10f5b45a94fad496946677cd3",
    "RUN.EXE": "3bda704a438b7cd168a2c8dc35a6e2eb2947391a391635c9edb355a3bb5e822e",
    "CHARDES.EXE": "2f4610df24f9e4a1a472851bbec95b8e818c9d43595bc6b86439e574e779f1a5",
    "ADLIB.EFF": "4309335f57ce17029d73c277937ef56c84c2f48d6f980d56a6e4c1b368b733af",
    "ADLIB.MUS": "7be34f7c32fd873c9240558b25291700b23a21a9bbba43dca7ded7ee9adcb748",
    "ROLAND.EFF": "20860533967e9d86f8594d431e9a0b7228b008518faf71d6d03e39a4c4dadde6",
    "ROLAND.MUS": "995967fcf4970335e0c28837237a671ca99f9df8c36a09eb1dc5ae30ff10ddac",
    "SPEAKER.EFF": "8e52484b3f484dcb819002252a044f51ee83e3d3989db16dfc55a58aaec39001",
    "SPEAKER.MUS": "75ab47941c19e60fde104d2df8a991e378e7ac64e5aa567aa98417dd4898fb8a",
}
BASE = 0x200
# PKLITE relocation loop (linear address) and final SS.
PROGRAMS = ((0x5314, 0x425), (0x2955B, 0x2133), (0x6C34, 0x5B6))
DRIVER = 0x8130


def unpack(raw, relocate, stack):
    """Stop at PKLITE's far transfer back to the initial linear address."""
    data, ss, sp, cs, ip = load_mz(raw, BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, data)
    uc.mem_write(BASE * 16 - 254, b"\0\xa0")
    for reg, value in (
        (UC_X86_REG_CS, cs), (UC_X86_REG_SS, ss), (UC_X86_REG_SP, sp),
        (UC_X86_REG_DS, BASE - 16), (UC_X86_REG_ES, BASE - 16),
    ):
        uc.reg_write(reg, value)
    # ES:DI still points past the last decompressed byte here. RUN has
    # a second data segment at SS+10h containing the Chinese strings.
    uc.emu_start(cs * 16 + ip, relocate, count=8000000)
    if uc.reg_read(UC_X86_REG_CS) * 16 + uc.reg_read(UC_X86_REG_IP) != relocate:
        raise ValueError("LOV unpacker did not reach its relocation loop")
    end = uc.reg_read(UC_X86_REG_ES) * 16 + uc.reg_read(UC_X86_REG_DI)
    uc.emu_start(relocate, BASE * 16, count=100000)
    regs = UC_X86_REG_CS, UC_X86_REG_IP, UC_X86_REG_SS, UC_X86_REG_SP
    if tuple(uc.reg_read(r) for r in regs) != (BASE, 0, stack, 0x100):
        raise ValueError("Unexpected LOV startup after PKLITE")
    return bytes(uc.mem_read(BASE * 16, end - BASE * 16))


def images(game):
    for module, name in enumerate(HASHES):
        raw = checked_file(game, name, HASHES)
        if module < 3:
            relocate, ss = PROGRAMS[module]
            yield module, BASE, unpack(raw, relocate, ss), ss, 0x100
        else:
            yield module, DRIVER, raw, 0, 0


def runtime_code(module, base, data):
    if module != 1:
        return data
    # The font routine at 10B6:03D7 sets DS=CS, builds CD 21 in DX
    # and stores it at these five sites before its first file operation.
    # Decode the executed form only. Keep all stores, TITLE.EXE reads,
    # checksum and restoration of the slots in the guest program.
    image = bytearray(data)
    for ip in (0x418, 0x424, 0x42A, 0x449, 0x453):
        pos = (0x10B6 - base) * 16 + ip
        image[pos:pos + 2] = b"\xcd\x21"
    return bytes(image)


def analyze(module, base, data):
    if module < 3:
        # The keyboard vector uses INT 21h/25h. IRQ0 is set directly at 0000:0020.
        irq0, irq1 = ((0x4B0, 0x4F3), (0x3F4, 0x322), (0x1588, 0x14BC))[module]
        roots = [(base, ip) for ip in (0, irq0, irq1)]
        if module == 1:
            # Mouse actions, encounter dispatch, location events and the
            # per-object drawing functions stored at record offset 15h.
            roots.extend(near_tables(data, base, [
                (base, 0x13BE, 0x6A8A, 5),
                (base, 0x13BE, 0xAA8A, 28),
                (base, 0x13BE, 0xCB3E, 39, 8),
                (base, 0x13BE, 0x3BFE, 8),
            ]))
            roots.extend([(base, 0x3694), (base, 0x38FE)])
        return discover(module, base, runtime_code(module, base, data), roots)

    # RUN copies eight far pointers at 0800h. It uses only play, init
    # and tick. Each driver has a separate command table and callbacks.
    table, count, effects = (
        (0xD5C, 40, (0xC6E, 0xC6F, 0xCC8)),
        (0xB52, 40, (0xA98, 0xA99)),
        (0x581, 28, ()),
    )[(module - 3) // 2]
    roots = list(near_table(data, base, 8))
    roots.extend(near_table(data, base, 24, 2, 4))
    roots.extend(near_table(data, base, table, count))
    roots.extend((base, ip) for ip in effects)

    def replace(cs, inst):
        # The speaker driver's out-of-range command goes into data at
        # 0086h. Keep the original branch and let the dispatcher reject it.
        if module >= 7 and inst.address == 0x3EA:
            writable_rel16(inst)

    return discover(module, base, data, roots, replace=replace)


def generate(game, out):
    generate_images(out, images(game), analyze)


def package_assets(game, out):
    copy_assets(game, out, "*.FAB *.FCB *.FLI *.DAT TEXTPAT.PAT TITLE.EXE "
                "*.EFF *.MUS SNDDVR AUTOLOAD LOV1_?.SAV")
