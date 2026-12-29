"""Translate START, its Borland overlays and the MGA graphics driver."""

import struct

import blocks16
import step16
import vroomm
from analyze import Analyzer, load_dos, relocated_far_pointers

from common.assets import copy_assets
from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Eob2Native"
VERIFY_TARGETS = ()
HASHES = {
    "START.EXE": "4c2adfff99fabfbef675d45134613237ef0dd78b0d4c66b5694dc7ef56a0fb45",
    "MGA.OVL": "824e2e348404d262f23eb498c3e0051dde6fa2ef1b3d6159bf9927a3c709e60a",
}


def images(game):
    raw = checked_file(game, "START.EXE", HASHES)
    base = 0x200
    data, ss, sp = load_dos(raw, base, entry=(base, 0))
    image = bytearray(data)
    relocs = []
    placed = vroomm.place(image, relocs, raw, 0x3DE00, base, [(0xB000, 0xD000)])
    if len(placed) != 15 or sum(n for _, _, _, n in placed) != 190:
        raise ValueError("Unexpected START.EXE overlay directory")
    for off, seg in relocs:
        pos = seg * 16 + off
        struct.pack_into("<H", image, pos, word(image, pos) + base)

    # Leave the disk overlay manager out of the startup and exit walks.
    dg = (word(data, 1) - base) * 16
    image[dg + 0x6872] = image[dg + 0x688A] = 0xFF
    # Borland cleanup, the resource callbacks written in main, IRQ0, IRQ1,
    # Ctrl-Break, the mouse callback and the driver error callback.
    roots = {(base, 0), (base, 0x950E), (base, 0x2D38), (base, 0x71CD),
             (0x1DC7, 0x27C), (0x1DC7, 0x5C), (0x22C8, 7),
             (0x2056, 0xF), (0x2624, 0x860), (0x2624, 0xA96),
             (0x25F8, 0xAB), (0x251D, 9), (0x212A, 0x27), (0x2770, 0x59),
             (base, 0x8BDD), (base, 0x8F4E), (base, 0x9876)}
    for stub, _, _, count in placed:
        roots.update((base + stub // 16, 0x20 + 5 * i) for i in range(count))
    roots.update(blocks16.near_table(data, base, dg + 0x687A, 3, 6))
    # AdLib timer dispatches through BX and per-channel effect callbacks.
    roots.update(blocks16.near_table(data, base, 0x82FB, 74))
    roots.update((base, ip) for ip in (0x81E4, 0x81E5, 0x823E, 0x8267))
    sites = list(Analyzer(raw).relocation_sites())
    roots.update(target for _, target in relocated_far_pointers(data, sites, 0x2A360, 0x2AA20)
                 if target[0] == 0x17BB)
    roots.update(target for _, target in relocated_far_pointers(data, sites, dg, dg + 0x6872)
                 if target[0] < 0x2700)
    # The Sound Blaster overlay installs real-mode IRQ vectors. Put its
    # position-independent code in conventional memory below the environment.
    voice = 0x100
    stub, seg, size, count = next(row for row in placed if base + row[0] // 16 == 0x2DA3)
    if size > 0x800 or any(s == seg for _, s in relocs):
        raise ValueError("Unexpected voice driver relocations or length")
    for i in range(count):
        struct.pack_into("<H", image, stub + 0x23 + 5 * i, voice)
    prefix = bytearray((base - voice) * 16)
    prefix[:size] = image[seg * 16:seg * 16 + size]
    image[seg * 16:seg * 16 + size] = bytes(size)
    roots.update((voice, ip) for ip in (0x1CF, 0x1E2, 0x1F5, 0x208, 0x21B, 0x22E))
    yield 0, voice, bytes(prefix + image), ss, sp, roots

    raw = checked_file(game, "MGA.OVL", HASHES)
    base = 0xD000
    data, ss, sp = load_dos(raw, base, entry=(base, 0))
    # The dispatch table also holds three pointers to data.
    roots = {(base, 0), (base, 0x10EE), (base, 0x98E), (base, 0x1729)}
    roots.update(blocks16.near_table(data, base, 0xAD4, 16))
    roots.update((base, word(data, pos - 2)) for pos in Analyzer(raw).relocation_sites()
                 if pos < 0xDB and pos not in (0x45, 0xA5, 0xD9))
    yield 1, base, data, ss, sp, roots


def analyze(module, base, data, roots):
    def indirect(cs, inst, add):
        if inst.mnemonic != "jmp":
            return
        if (cs, inst.address) in {(0x200, 0x75C4), (0x200, 0xB1DE), (0x200, 0xB305),
                                 (0xD000, 0x987), (0xD000, 0x1724)}:
            return
        targets = blocks16.switch_targets(data, base, cs, inst)
        if not targets:
            raise ValueError(f"{module}: unknown jump at {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    def replace(cs, inst):
        if (cs, inst.address) == (0x200, 0x99AC):
            blocks16.stack_interrupt(inst, -12)
        if (cs, inst.address) == (0xD000, 0x741):
            return 3, "cpu->dx=cpu->cs; cpu->ip=0x744;"
        if (cs, inst.address) == (0x200, 0x1B2):
            return step16.opcode_patch(inst, (b"\xb4\xff", b"\xb4\0"), invalid="missing")
        if (cs, inst.address) == (0x200, 0x1C4):
            return step16.opcode_patch(inst, (b"\x77\x05", b"\x72\x05"), invalid="missing",
                                       short_branches=True)

    return blocks16.discover(module, base, data, roots, indirect=indirect, replace=replace,
                             noreturn_targets={(0x200, 0x127)})


def generate(game, out):
    programs = list(images(game))
    generate_images(out, [p[:5] for p in programs],
                    lambda m, b, d: analyze(m, b, d, programs[m][5]), movable=(1,))


def package_assets(game, out):
    copy_assets(game, out, "START.EXE MGA.OVL *.ADL *.COD *.COL *.CPS *.DAT *.DCR *.DEC *.FNT *.INF *.MAZ "
                "*.PAL *.PAT *.SND *.VCN *.VMP *.VOC EOBDATA0.SAV LEVELS.TMP")
