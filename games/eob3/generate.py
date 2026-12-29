"""Lift the Chinese AESOP runtime, cinematics, character generator and drivers."""

import re
import struct

import vroomm
from analyze import load_dos, load_mz
from blocks16 import discover, near_table, near_tables, stack_interrupt, switch_targets
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.assets import copy_assets
from common.dos import checked_file, dos_file, word
from common.translate import generate_images

TARGET = "Eob3Native"
VERIFY_TARGETS = ()
BASE = 0x200
HASHES = {
    "DARK.GFF": "02bb6a6bc71853d129ce0dc3c8b7698327abbef23f770e8242d92d869c236abd",
    "FINALE.GFF": "24a716c992652a8cf8cd51047dc942675eb22500233f3885e8d5a0e3d47c9fd5",
    "INTRO.GFF": "de9d85771d4771417958d48034106e1ef9de1b5aed80a6517bacc2e5eb382996",
    "LICH.GFF": "52c3fa7af4d49762f9cb10af9b0e9deaeaaa4cb2f9014c4251e845d951d52ecf",
    "AESOP.EXE": "fb8900a114ad6c468be2e01737b9c3735ff8a9ec69126c9e3126293577670593",
    "EYE.RES": "167f7943a89fb0936363a90ff468fad4a44a7593272f2c6fefe12948ab7718eb",
    "CINE.EXE": "fc120bd198af80be9aeaf8bb3fff67260fa1cb139787287600c4ad67d5c77630",
    "CHGEN.EXE": "5f90d1158de28fb1f6bc69b6de3de65b865a75d08ed558a33542970c26d884eb",
    "XVA.DRV": "349fe884bd573716acf135dacb5d72b2f3494507094f3e67aef389129d11a085",
    "ADLIB.ADV": "54a8144884bdae3003553eb9d7d4cb953ab0f7203fa51b5afe8fb1381cf5a8b7",
    "SBLASTER.COM": "da5568671a4992b05a97b3d269900671fc0c0ab1332e7ba4ec4efe509ad97757",
    "MGA.OVL": "824e2e348404d262f23eb498c3e0051dde6fa2ef1b3d6159bf9927a3c709e60a",
}


def unpack(raw):
    """Stop at the far transfer from the PKLITE stub to Borland startup."""
    data, ss, sp, cs, ip = load_mz(raw, BASE)
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(BASE * 16, data)
    uc.mem_write(BASE * 16 - 254, b"\0\xa0")
    for reg, value in ((x.UC_X86_REG_CS, cs), (x.UC_X86_REG_SS, ss), (x.UC_X86_REG_SP, sp),
                       (x.UC_X86_REG_DS, BASE - 16), (x.UC_X86_REG_ES, BASE - 16)):
        uc.reg_write(reg, value)
    # The initial PSP:0100 and relocated entry alias the same physical byte.
    uc.emu_start(cs * 16 + ip, 0x100000, count=1)
    uc.emu_start(uc.reg_read(x.UC_X86_REG_CS) * 16 + uc.reg_read(x.UC_X86_REG_IP),
                 BASE * 16, count=5000000)
    state = tuple(uc.reg_read(reg) for reg in (x.UC_X86_REG_CS, x.UC_X86_REG_IP,
                                               x.UC_X86_REG_SS, x.UC_X86_REG_SP))
    if state != (BASE, 0, 0x2B86, 0x80):
        raise ValueError("Unexpected AESOP entry")
    return bytes(uc.mem_read(BASE * 16, 0x22CCE)), *state[2:]


def chargen(raw):
    data, ss, sp = load_dos(raw, BASE, entry=(BASE, 0))
    image = bytearray(data)
    relocs = []
    placed = vroomm.place(image, relocs, raw, 0x25700, BASE, [(0xB000, 0xD000)])
    if len(placed) != 3 or sum(n for _, _, _, n in placed) != 51:
        raise ValueError("Unexpected CHGEN overlay layout")
    for off, seg in relocs:
        at = seg * 16 + off
        struct.pack_into("<H", image, at, word(image, at) + BASE)
    # CHGEN requests EMS and XMS overlay caches, redundant after placement.
    for ip in (0x8EC, 0xAB6):
        at = 0x14200 + ip
        image[at:at + 3] = b"\x31\xc0\xcb"
    # All overlays are already resident. Skip the VROOMM startup/exit records.
    for at in (0x1F46E, 0x1F474):
        image[at] = 0xFF
    return bytes(image), ss, sp


def images(game):
    checked_file(game, "EYE.RES", HASHES)
    yield 0, BASE, *unpack(checked_file(game, "AESOP.EXE", HASHES))
    cine = load_dos(checked_file(game, "CINE.EXE", HASHES), BASE, entry=(BASE, 0))
    yield 1, BASE, *cine
    folder = dos_file(game, "CHARGEN")
    yield 2, BASE, *chargen(checked_file(folder, "CHGEN.EXE", HASHES))
    yield 3, 0x8000, checked_file(game, "XVA.DRV", HASHES), 0, 0
    adlib = checked_file(game, "ADLIB.ADV", HASHES)
    yield 4, 0x8000, adlib, 0, 0
    # AIL makes room for a COM PSP by subtracting 10h from the buffer segment.
    yield 5, 0x8000, bytes(256) + checked_file(game, "SBLASTER.COM", HASHES), 0, 0
    raw = checked_file(folder, "MGA.OVL", HASHES)
    yield 6, 0x278D, *load_dos(raw, 0x278D, entry=(0x278D, 0))

    # Each Borland exec loader copies the same 4B03h stub to the last 17h
    # paragraphs of conventional RAM. The preceding launch data varies.
    yield 7, 0x9FE9, cine[0][0x180A:0x196A], 0, 0

    # All movies embed ADV 1 (AdLib) and ADV 6 (digital). The latter
    # differs from the loose SBDIG.ADV supplied with the installer.
    digital = None
    for name in ("INTRO.GFF", "DARK.GFF", "LICH.GFF", "FINALE.GFF"):
        movie = checked_file(game, name, HASHES)
        driver = movie[0x8498:0x8498 + 4667]
        if movie[28:28 + len(adlib)] != adlib or digital not in (None, driver):
            raise ValueError(f"Unexpected ADV drivers in {name}")
        digital = driver
    yield 8, 0x8000, digital, 0, 0


def analyze(module, base, data):
    roots = set()
    noreturn = set()
    tables = []
    if module == 7:
        roots.add((base, 0xFF))
    if module <= 2:
        # The startup error branch exits before the saved DGROUP word.
        noreturn.add((base, 0x2C1 if module == 1 else 0x28E))
        # Indirect exec callback for the large and small memory models.
        roots.add((base, (0x9F11, 0x1971, 0x9E64)[module]))
        roots.update(((base, 0), (base, 0x1A7 if module == 1 else 0x174)))
        # Borland stdio hooks and startup / shutdown records.
        first = (0x22CB6, 0x17D2E, 0x1F456)[module]
        roots.update(near_table(data, base, first - 8, 4))
        for at in range(first, first + (24, 18, 36)[module], 6):
            if data[at] != 0xFF:
                roots.add((word(data, at + 4) if data[at] else base, word(data, at + 2)))
    if module in (0, 1):
        ail, off = (0xE9D, 0xD8A) if not module else (0x142B, 0xD84)
        # IRQ0, the BIOS chain callback and the timer entry passed to AIL.
        roots.update((ail, ip) for ip in ((0x418, 0x525, 0xA1B) if not module
                                          else (0x412, 0x51F, 0xA15)))
        roots.update(near_table(data, ail, (ail - base) * 16 + off + 2, 13, 4))
    if module == 0:
        # Sort comparators, stdio cleanup and formatted output.
        roots.update(((0x129B, 0), (0x129B, 0x25), (0x1C10, 0x567F)))
        roots.update((base, ip) for ip in (0xC968, 0xC9A5, 0xC5DA, 0xBC31))
        # AESOP native library and bytecode dispatcher.
        for at in range(0x21CA4, 0x21EC8, 4):
            roots.add((word(data, at + 2), word(data, at)))
        roots.update(((0x1869, 8), (0x1869, 0xB8), (0x1869, 0x2DB), (base, 0x8A84)))
        tables = [(0x133A, 0x645, 256), (0x1C10, 0x5A68, 10), (0x1C10, 0x5C40, 4)]
        # Switches on pairs of 16-bit keys, followed by the near targets.
        tables.extend([(0x14CE, 0x421, 2), (0x16FE, 0x9A3, 3),
                       (0x19E0, 0x20B, 2), (0x19E0, 0x2A7, 2),
                       (0x19E0, 0x354, 2), (0x19E0, 0x3A7, 4),
                       (0x1BD5, 0x2C6, 2), (0x1BD5, 0x379, 3)])
    elif module == 1:
        # scanf, stdio cleanup, keyboard, mouse and cutscene timers.
        roots.add((0x15BB, 0xBE))  # MEL error reporter
        roots.update(((base, 0x2D3A), (base, 0x3244), (base, 0x3263), (base, 0x345A), (0x597, 0x569)))
        roots.update(((0xF9E, 0xB3), (0xFB8, 0x51), (base, 0x525), (0x5F4, 0x1046), (0x11FB, 0x30),
                      (0x1208, 0x9C8)))
        roots.update((base, m.end()) for m in re.finditer(rb"\xe8\0\0\xe9..", data[:0x1000], re.S))
    elif module == 2:
        # Input and timer vectors, graphics and allocation callbacks.
        roots.update(((0x1C27, 0x868), (0x1C27, 0xA9E), (0x1D62, 0x61), (base, 0xBF9A)))
        roots.update(((0x1AF0, 0x285), (0x1AF0, 0x60), (0x196F, 0xF)))
        roots.update(((base, 0x8DC0), (0x1745, 9), (0x1745, 0x13D),
                      (0x1BFC, 0xA3), (base, 0xA93D), (base, 0xC8F1), (0x1BFC, 0x2A8), (0x1BFC, 0x269)))
        for cs in (0x1F33, 0x1F3F, 0x1F44):
            roots.update((cs, 0x20 + 5 * i) for i in range(word(data, (cs - base) * 16 + 12)))
    elif module == 3:
        roots.update((base, i * 3) for i in range(66))
        tables = [(base, 0x699A, 4)]
    elif module == 5:
        roots.update((base, ip) for ip in (0x200, 0x203, 0x254, 0x514, 0x883))
        roots.update(near_table(data, base, 0x20C, 20))
    elif module == 6:
        roots.update(((base, 0), (base, 0x10EE)))
        roots.update(((base, 0x98E), (base, 0x1729)))
        tables = [(base, 0xAD4, 16)]
        roots.update((base, word(data, i - 2)) for i in range(0x21, 0xDA, 4)
                     if i not in (0x45, 0xA5, 0xD9))
    elif module in (4, 8):
        if module == 8:
            roots.update((base, ip) for ip in (0x568, 0x58F, 0x5F9))
        # Miles AIL function number / near offset directory.
        for pos in range(word(data, 0), len(data), 4):
            if word(data, pos) == 0xFFFF:
                break
            roots.add((base, word(data, pos + 2)))
    roots.update(near_tables(data, base, [(cs, cs, off, n) for cs, off, n in tables]))

    def indirect(cs, inst, add):
        for target in switch_targets(data, base, cs, inst):
            add(*target)

    def replace(cs, inst):
        if module in (0, 2) and cs == base and inst.raw == b"\xff\x5e\xfc":
            stack_interrupt(inst, -12)

    return discover(module, base, data, roots, indirect=indirect, replace=replace,
                    noreturn_calls=noreturn, register_thunks=True)


def generate(game, out):
    generate_images(out, images(game), analyze, movable=(3, 4, 5, 8))


def package_assets(game, out):
    copy_assets(game, out, "EYE.RES *.GFF *.PAT *.FNT XVA.DRV SOUND.CFG ADLIB.ADV "
                "SBLASTER.COM STDPATCH.AD AESOP.EXE CINE.EXE", folders="CHARGEN")
    copy_assets(dos_file(game, "SAVEGAME"), out / "SAVEGAME", "SAVEGAME.DIR *_00.BIN *_01.BIN")
