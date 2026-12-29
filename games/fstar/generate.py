"""Recompile the four Borland programs selected by PLAY.COM."""

import re

import blocks16
import step16
from analyze import load_dos

from common.assets import copy_files, copy_folders
from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "FStarNative"
HASHES = {
    "GENIUSBZ.EXE": "35df9140f76de8b9f8f1b7253bd992b61b344e337ef8f407571abcb7c2939fce",
    "FSTITLE.EXE": "7cc23e3f4c3666240d50de40b6ad2caad6c70cc367a2933a0f31877b95393373",
    "FSMAIN.EXE": "5b4c5c7bc0784781e0733eccaecd50852ce77f49844dfc31168dd45a0c939bcb",
    "FSOVER.EXE": "3f846a07c7fd258265e76778c3096b4cc13aec4a8c4cabae1f60d4d2b4eef3c2",
    "GAMEDRV/CTMIDI20.DRV": "d338964ceb77ab20612dbc50056549e3887dd1e0fe6c7a1dfdb73eef9392a8c7",
    "GAMEDRV/AUXDRV10.DRV": "925de3449f465d24326ed5ace08fb1000b835dcebb73f021933c93ae7f686bb2",
    "GAMEDRV/AUXDRVP1.DRV": "66980287262ee1a0b31177073b3777b60bf9044fed5f2f6a2e466f16e4942271",
}


# No 8087 is installed. INT 11h selects the linked software library. The
# alternate 8086 and 387 detection sequences use hardware instructions.
DEAD_BLOCKS = {
    f"{m} 0200:{0x397 + delta:04X}"
    for m in (1, 2, 3) for delta in (0, 2, 7, 9, 14, 26, 28, 57)
}


def images(game):
    for module, name in enumerate(HASHES):
        data = checked_file(game, name, HASHES)
        if module < 4:
            yield module, 0x200, *load_dos(data, 0x200, entry=(0x200, 0))
        else:
            yield module, 0x6000, data, 0, 0


def analyze(module, base, data):
    roots = [(base, 0)]
    if module < 4:
        ds = (word(data, 1) - base) * 16
        for pos in range(ds + word(data, 0x11E), ds + word(data, 0x150), 6):
            roots.append((word(data, pos + 4) if data[pos] else base, word(data, pos + 2)))

        roots.append((base, (0x2D5, 0xB99, 0x11E0, 0xB99)[module]))
        offset = (0x544, 0x5D6, 0x65A, 0x53A)[module]
        roots.extend(blocks16.near_table(data, base, ds + offset, 4))
        # Exit handlers and near callbacks passed to printf and scanf.
        callbacks = (
            (0x2EC3, 0x21A1),
            (0x473C, 0x4784, 0x3828, 0x3DDD, 0x3DAF),
            (0x56FB, 0x5743, 0x4558, 0x498B, 0x54C4, 0x3E22, 0x4A52, 0x4A23, 0x4D27, 0x4CF9),
            (0x3ACC, 0x3B14, 0x3715),
        )
        roots.extend((base, ip) for ip in callbacks[module])
        # INT 1Ch and the clock and audio handlers installed by each program.
        roots.extend((
            [(0x6FF, 0x2A4)],
            [(0x683, 0xD1), (0xF19, 7), (0x12C6, 0x211)],
            [(0x3BFE, 7), (0x3EE8, 0x1AD)],
            [(0x5BC, 0x105), (0x9A9, 9), (0xCD2, 0x20C)],
        )[module])
        if not module:
            roots.extend([(0x522, 0x135), (0x536, 0x5E4)])
        if module:
            roots.extend(blocks16.near_table(data, base, 0xB62 if module == 2 else 0x6E8, 3))
            fp = word(data, 0x424)
            roots.extend((fp, ip) for ip in (0x2152, 0x26E0, 0x2692, 0x2697, 0x269C))
            roots.extend(blocks16.near_tables(data, base, [
                (fp, fp, 0x209C, 48), (fp, fp, 0x2435, 16), (fp, fp, 0x2520, 32),
                (fp, fp, 0x257B, 6), (fp, fp, 0x26C6, 13),
            ]))
        # Far pointers passed to the dialog and hotkey registration functions.
        if module == 1:
            roots.extend((0xADC, ip) for ip in (0xB, 0x129, 0x247, 0x400, 0x597, 0x613, 0x6AC, 0x745))
        if module == 2:
            for cs, entries in (
                (0x3EE8, (0x1143,)),
                (0x39E9, (0x887, 0x952, 0x8FC, 0x9FE, 0x9A8, 0x850, 0x819, 0x4EA)),
                (0x2033, (0x2C5D, 0x2BC1)),
                (0x971, (0x1FE8,)),
                (0xC63, (0x522, 0x42D, 0x3F9, 0x4A6, 0x462)),
                (0x384D, (0xC, 0x3D4, 0x55C, 0x4D1, 0x446, 0x228, 0x11A)),
            ):
                roots.extend((cs, ip) for ip in entries)
            # Two sets of fifteen location handlers selected through DS:[BX+1Fh/5Bh].
            roots.extend((word(data, at + 2), word(data, at)) for at in range(0x4136F, 0x413E7, 4))
            roots.extend((base, m.end()) for m in re.finditer(rb"\xe8\0\0\xe9..", data[:0x2100], re.S))
            roots.extend(blocks16.near_tables(data, base, [
                (0x2B86, 0x2B86, pos + 12, 3) for pos in (0x2FC, 0x2EA, 0x2D8)
            ] + [(0x2033, 0x2033, 0xBD1, 5), (0x17C9, 0x17C9, 0x376D, 14),
                  (0x2874, 0x2874, 0x1473, 8), (0x30AA, 0x30AA, 0xE3D, 8)]))
    elif module == 4:
        roots.extend(blocks16.near_table(data, base, 0x2092, 26))
        roots.extend(blocks16.near_table(data, base, 0x3B4D, 3))
        roots.append((base, 0x104))
        roots.extend(blocks16.near_table(data, base, 0x1D64, 40))
    else:
        roots.extend(blocks16.near_table(data, base, 0x4A8, 33))
        if module == 6:
            roots.append((base, 0xC98))  # SB Pro timer chain

    def indirect(cs, inst, add):
        if inst.mnemonic == "jmp" and inst.op1.seg == "cs":
            targets = blocks16.switch_targets(data, base, cs, inst)
            if targets:
                for target in targets:
                    add(*target)
                return
            if cs not in (base, word(data, 0x424)) and (cs, inst.address) not in {
                (0x2B86, 0xF1), (0x2B86, 0x1C8), (0x2B86, 0x266), (0x2033, 0xB4F),
                (0x17C9, 0x32B6), (0x2874, 0x12CD), (0x30AA, 0xC55),
            }:
                raise ValueError(f"{module}: unresolved jump {cs:04x}:{inst.address:04x}")

    def replace(cs, inst):
        if module < 4 and cs == (0x5C3, 0xDAC, 0x3ABA, 0x83D)[module] and inst.raw in (
                b"\xff\x5e\xfa", b"\xff\x5e\xf4", b"\xff\x5e\xf6"):
            return step16.host_far_call(inst, "xms")
        if cs == base and inst.raw == bytes.fromhex("ff5efc") and module < 4:
            blocks16.stack_interrupt(inst, -12)
        # Borland INT 3Eh, unlike WAIT, consumes the next byte through its own
        # guest vector. Enter it directly with the operand IP on the stack.
        if (module, cs, inst.address) == (2, base, 0xF95):
            return 3, "cpu_interrupt16(cpu, 0x3e, 0xf97);"
        if cs == base and inst.fpu and not inst.emu87_int:
            return inst.length, "missing(cpu);"

    # The startup error path calls exit(3) immediately before the DGROUP word.
    return blocks16.discover(
        module, base, data, roots, noreturn_calls={(base, 0x281)} if module < 4 else (),
        replace=replace, emu87_ints=module in (1, 2, 3), indirect=indirect,
    )


def generate(game, out):
    generate_images(out, images(game), analyze, movable=(4, 5, 6))


def package_assets(game, out, *, exclude_saves=""):
    copy_folders(game, out, "GAMEBMP GAMECITY GAMEDATA GAMEDRV GAMEFACE GAMEHELP "
                 "GAMEMIDI GAMEQUES GAMERES GAMEWIDE")
    copy_folders(game, out, "GAMESAVE", exclude=exclude_saves)
    copy_files(game, out, ("FSTAR.INI",))
