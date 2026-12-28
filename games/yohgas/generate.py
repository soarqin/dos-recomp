"""Extract the installed Gun'sHip program and translate it and its SB220 TSR."""

import blocks16
from analyze import load_dos, relocated_far_pointers
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_CODE, x86_const as x

from common.dos import checked_file
from common.translate import generate_images

TARGET = "YohgasNative"
VERIFY_TARGETS = ()
HASHES = {
    "SB220.COM": "c4da0fe6cd67715a4bb21c112a7359d87c9655587905c7f5cf164442fda1e2e7",
    "GUN'SHIP.EXE": "3faf0b65caba3e2d4eec1333d53eae2269093686e16020117cfd46ae7a238819",
    "GUNNAME.GZX": "93c05d1447d5e5951a6351e2f8aa9ac3500796408307b00c49fb9d211bedd413",
    "GAME.INI": "287b669511eedd7c4318510c109c874b099eab2969cafbb0e3297a96dfc478ca",
}


def extract(raw):
    image, ss, sp = load_dos(raw, 0x1000, entry=(0x1F29, 0xE))
    uc = Uc(UC_ARCH_X86, UC_MODE_16)
    uc.mem_map(0, 0x100000)
    uc.mem_write(0x10000, image)
    uc.mem_write(0xFF02, b"\x00\xa0")
    for reg, value in (
        (x.UC_X86_REG_CS, 0x1F29), (x.UC_X86_REG_SS, ss), (x.UC_X86_REG_SP, sp),
        (x.UC_X86_REG_DS, 0xFF0), (x.UC_X86_REG_ES, 0xFF0),
    ):
        uc.reg_write(reg, value)

    def run(start, end):
        uc.emu_start(start, end, count=3000000)
        if uc.reg_read(x.UC_X86_REG_CS) * 16 + uc.reg_read(x.UC_X86_REG_IP) != end:
            raise ValueError(f"Unpacking stopped before {end:05x}")

    # The outer loader overwrites itself at 0100h. Skip the third-party
    # trainer UI and use its original handoff, including the 16-byte prefix.
    run(0x1F29E, 0x1F3A1)
    run(0x1F3A1, 0x1F396)
    run(0x1F3C3, 0x1F3E2)
    run(0x1F3E4, 0x10054)  # skip BIOS set text mode
    # The final loader threads each segment's fixups through the old words.
    # At the XCHG the next relocation is ES:[DI-1].
    sites = []

    def relocation(uc, address, size, user):
        sites.append(uc.reg_read(x.UC_X86_REG_ES) * 16 + uc.reg_read(x.UC_X86_REG_DI) - 1 - 0x10000)

    uc.hook_add(UC_HOOK_CODE, relocation, begin=0x3E396, end=0x3E396)
    run(0x10054, 0x3E352)
    end = uc.reg_read(x.UC_X86_REG_ES) * 16 + uc.reg_read(x.UC_X86_REG_DI)
    run(0x3E352, 0x10000)
    ss, sp = uc.reg_read(x.UC_X86_REG_SS), uc.reg_read(x.UC_X86_REG_SP)
    if (end, ss, sp, uc.reg_read(x.UC_X86_REG_CS)) != (0x3E18E, 0x2B8A, 0x2800, 0x1000):
        raise ValueError("Unexpected Gun'sHip load image")
    return bytes(uc.mem_read(0x10000, end - 0x10000)), ss, sp, sites


def images(game):
    checked_file(game, "GAME.INI", HASHES)
    driver = checked_file(game, "SB220.COM", HASHES)
    data, ss, sp = load_dos(driver, 0x300, entry=(0x300, 0x100), com=True)
    roots = [(0x300, ip) for ip in (0x100, 0x118, 0x184, 0x21F)]
    roots.extend(blocks16.near_table(data, 0x300, 0x20F, 8))
    yield 0, 0x300, data, ss, sp, roots
    data, ss, sp, sites = extract(checked_file(game, "GUN'SHIP.EXE", HASHES))
    # The data area starts at segment 2167h. Relocations back into code
    # identify menu, window and event callbacks, including FAh's 112 handlers.
    roots = ROOTS + [(cs, ip) for cs, ip in blocks16.near_tables(data, 0x1000, TABLES) if ip]
    roots.extend(target for _, target in relocated_far_pointers(data, sites, 0x11670, len(data))
                 if target[0] < 0x2167)
    yield 1, 0x1000, data, ss, sp, roots

    # SC00 runs this small MZ child for the name editor. DS:00FC receives
    # one of these handlers from the mouse and keyboard selection routines.
    raw = checked_file(game, "GUNNAME.GZX", HASHES)
    data, ss, sp = load_dos(raw, 0x9000, entry=(0x9000, 0))
    actions = (0, 0xD9, 0x30A, 0x363, 0x3B2, 0x3DA, 0x474, 0x47E, 0x746, 0x84C)
    yield 2, 0x9000, data, ss, sp, [(0x9000, ip) for ip in actions]


# Service interrupt handlers, callback entry points and their near tables.
ROOTS = [
    (0x1000, 0), (0x1038, 0x14F), (0x1038, 0x1FF), (0x1038, 0x2B6),
    (0x1038, 0x2B7), (0x1038, 0x2C7), (0x111A, 0x78), (0x1214, 0x5C),
    (0x130E, 0x5C), (0x19BA, 0xF6), (0x1ABC, 0xE4), (0x1F6C, 0x54),
    (0x1B61, 0x38), (0x1EC6, 0x2C), (0x1412, 0x85),
    # SB220 tick, IRQ1 (written directly to the IVT), mouse, DSP IRQ7.
    (0x1038, 0x194), (0x1038, 0xB8B), (0x19BA, 0xA03), (0x1AF1, 0x2BC),
    # Item picker and save/load cancellation callbacks installed in DS.
    (0x1412, 0xEAF), (0x1412, 0xE88), (0x1412, 0x11B8),
    # Battle overlay registered with FBh/55h and the handlers selected
    # by 1726h for empty ground, party members, enemies and magic.
    *((0x1412, ip) for ip in (0x1713, 0x175E, 0x175F, 0x19E5, 0x1E40,
                              0x204B, 0x20BC, 0x25C0, 0x25CE)),
    (0x1F6C, 0x44F), (0x1F6C, 0x47C), (0x1F6C, 0x18D6),
    *((0x1EC6, ip) for ip in (0x34F, 0x3D9, 0x554, 0x581, 0x5A3, 0x5C5, 0x5E7)),
    (0x1214, 0x86F), (0x1214, 0x8F7), (0x1EC6, 0xA5C),
    *((0x130E, ip) for ip in (0xE49, 0xE4A, 0xE5C, 0xE6A, 0xE7E, 0xE8E, 0xE98)),
    *((0x1B61, ip) for ip in (0x22E7, 0x22F4, 0x2301, 0x230E, 0x2DFA, 0x2DFB, 0x2E04)),
    *((0x1412, ip) for ip in (0xD2, 0xA1, 0x13F, 0x6A5, 0x681, 0xD32, 0xD35,
                              0x1E6E, 0x1ECD, 0x1FB1, 0x1F00)),
]
TABLES = [
    (0x1038, 0x21A7, 0x25, 49), (0x111A, 0x22C4, 0xA, 49),
    (0x1214, 0x230B, 6, 65), (0x130E, 0x23F4, 6, 49),
    (0x19BA, 0x19BA, 0x120, 34), (0x1ABC, 0x1ABC, 0x12E, 16),
    (0x1F6C, 0x3662, 0x2319, 33), (0x1B61, 0x2E0A, 0x553F, 113),
    (0x1EC6, 0x3656, 0x76, 33),
    (0x1F6C, 0x3662, 0x1FDF, 8), (0x1F6C, 0x3662, 0x2047, 128),
    # Battle command bar, actions, magic and item effects.
    (0x1412, 0x24F2, 0x2D1E, 4), (0x1412, 0x24F2, 0x2E33, 7),
    (0x1412, 0x24F2, 0x2F73, 8), (0x1412, 0x24F2, 0x3021, 4),
    # Only indices 0..5 are functions. The next words name .FGP files.
    (0x1412, 0x24F2, 0x3C75, 6), (0x1412, 0x24F2, 0x55A8, 3),
    (0x1412, 0x24F2, 0x5026, 2), (0x1412, 0x24F2, 0x61E5, 9),
    (0x1B61, 0x2E0A, 0x5621, 96), (0x1B61, 0x2E0A, 0x56E1, 12),
]


def analyze(module, base, data, roots):
    return blocks16.discover(module, base, data, roots)


def generate(game, out):
    programs = list(images(game))
    generate_images(out, [row[:5] for row in programs],
                    lambda m, base, data: analyze(m, base, data, programs[m][5]), movable=(0,))


def package_assets(game, out):
    from shutil import copyfile

    from common.assets import copy_assets

    copy_assets(game, out, "GAME.INI CHFONT.BIN JAN8.FON MARK.IMG PW.IMG",
                folders="BFM CHARA EFC EVT FRM GPC MAP OBJE PRM USO")
    saves = out / "SAVE"
    saves.mkdir(exist_ok=True)
    # The DOS installation supplies a blank record matching the empty slots.
    for slot in range(1, 6):
        dest = saves / f"YOHGAS.SV{slot}"
        if not dest.exists():
            copyfile(out / "PRM/YOHGAS.PRM", dest)
