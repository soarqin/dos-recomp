"""Translate the MPU-401 TSR and the installed DF.EXE load image."""

import blocks16
from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_pointers
from unicorn import Uc, UC_ARCH_X86, UC_HOOK_INSN, UC_HOOK_INTR, UC_MODE_16, x86_const as x

from common.assets import copy_assets
from common.dos import checked_file
from common.translate import generate_images

TARGET = "DfNative"
VERIFY_TARGETS = ()
HASHES = {
    "DF.EXE": "c2629085bccab82b6249adafd7bcd16a175f440deddf80d296f0d0aac153483c",
    "DF.ORI": "f43e52ef568352413e5b0429181a084f5701a926b54731a50326d0e18cb2e90a",
    "MPU401.COM": "1159bd07379cc646d77ba81c2b1e626288779b23fa0a1a404596ca9bafe7b75f",
}


def extract(raw, original):
    image, ss, sp = load_dos(raw, 0x400, entry=(0x24A5, 14))
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x4000, image)
    uc.mem_write(0x3F02, b"\0\xa0")
    for reg, value in (
        (x.UC_X86_REG_CS, 0x24A5), (x.UC_X86_REG_SS, ss), (x.UC_X86_REG_SP, sp),
        (x.UC_X86_REG_DS, 0x3F0), (x.UC_X86_REG_ES, 0x3F0),
    ):
        uc.reg_write(reg, value)

    # Dismiss the outer loader's text banner with Esc on the keyboard port.
    retrace = 0

    def read_port(uc, port, size, user):
        nonlocal retrace
        if port == 0x60:
            return 1
        retrace ^= 9
        return retrace

    def interrupt(uc, n, user):
        if n != 0x10 and not (n == 0x21 and uc.reg_read(x.UC_X86_REG_AH) == 9):
            raise ValueError(f"Unexpected loader interrupt {n:02x}")

    uc.hook_add(UC_HOOK_INTR, interrupt)
    uc.hook_add(UC_HOOK_INSN, read_port, None, 1, 0, x.UC_X86_INS_IN)
    uc.emu_start(0x24A5E, 0x4000, count=12000000)
    if uc.reg_read(x.UC_X86_REG_CS) != 0x400 or uc.reg_read(x.UC_X86_REG_IP):
        raise ValueError("Outer DF loader did not return to 0400:0000")
    if bytes(uc.mem_read(0x4000, 5)) != b"\xe9\x01\x00\x1a\xeb":
        raise ValueError("Missing inner loader")
    uc.emu_start(0x4004, 0x4000, count=8000000)
    reference, ss, sp = load_dos(original, 0x400, entry=(0x400, 0))
    data = bytes(uc.mem_read(0x4000, len(reference)))
    regs = (x.UC_X86_REG_CS, x.UC_X86_REG_IP, x.UC_X86_REG_SS, x.UC_X86_REG_SP)
    if tuple(map(uc.reg_read, regs)) != (0x400, 0, ss, sp):
        raise ValueError("Unexpected DF startup registers")
    # The installed executable differs from the symbol-bearing MZ at one branch.
    if [i for i, (a, b) in enumerate(zip(reference, data)) if a != b] != [0xAEB2, 0xAEB3]:
        raise ValueError("DF.EXE does not match the DF.ORI relocation map")
    return data, ss, sp


def images(game):
    driver = checked_file(game, "MPU401.COM", HASHES)
    data, ss, sp = load_dos(driver, 0x300, entry=(0x300, 0x100), com=True)
    roots = [(0x300, ip) for ip in (0x100, 0x118, 0x184, 0x21F)]
    roots.extend(blocks16.near_table(data, 0x300, 0x20F, 8))
    yield 0, 0x300, data, ss, sp, roots

    original = checked_file(game, "DF.ORI", HASHES)
    data, ss, sp = extract(checked_file(game, "DF.EXE", HASHES), original)
    sites = list(Analyzer(original).relocation_sites())
    # Graphics buffers begin at 3C88h. Earlier segments supply atexit,
    # IRQ and timer callbacks. DGROUP contains the Borland startup tables.
    # Formatter callbacks and the flush/close hooks written to DS:80B6/80BA.
    roots = [(0x400, ip) for ip in (0, 0x81AC, 0x8879, 0x9383, 0x93C0)]
    roots.extend(p for _, _, p in relocated_far_immediates(data, sites) if p[0] < 0x3C88)
    roots.extend(p for _, p in relocated_far_pointers(data, sites, 0x4E200, len(data))
                 if p[0] < 0x3C88)
    # Six startup descriptors, four numeric conversions and the mask
    # operations for two-, three- and four-plane graphics.
    for offset, count, stride in (
        (0x56ACE, 6, 6), (0x56AC4, 4, 2), (0x1C97, 4, 2),
        (0x1DFB, 8, 2), (0x1EEF, 16, 2),
    ):
        roots.extend(blocks16.near_table(data, 0x400, offset, count, stride))
    yield 1, 0x400, data, ss, sp, roots


def analyze(module, base, data, roots):
    def replace(cs, inst):
        if (cs, inst.address) == (0x400, 0x5F27):
            blocks16.stack_interrupt(inst, -12)

    return blocks16.discover(module, base, data, roots, replace=replace,
                             indirect=blocks16.bx_switch_hook(module, base, data))


def generate(game, out):
    programs = list(images(game))
    generate_images(out, [p[:5] for p in programs],
                    lambda m, base, data: analyze(m, base, data, programs[m][5]), movable=(0,))


def package_assets(game, out):
    copy_assets(game, out, "*.APP *.BND *.CGA *.DAT *.FON *.GCX GAME.INI DF.LIB *.MSG *.TON",
                folders="EFC", exclude="GAME??.DAT")
    # Slot zero is DF's initial party, required when there are no user saves.
    copy_assets(game, out, "GAME00.DAT")
