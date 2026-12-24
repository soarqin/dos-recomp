"""Translate the FSMAIN launcher and its four MIMIC children."""

import shutil

from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_tables
from blocks16 import bx_switch_targets, discover, near_table

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Fs4Native"
VERIFY_TARGETS = ()
HASHES = {
    "FSMAIN.EXE": "30456783a16b0cde0efe35f3ffb915c95e7f26e0f6e68ba6754c8633e9624336",
    "MENU.EXE": "49cd72460c1805fd95342d4ba3739841d875d840d8cc651262f5f1374915c85e",
    "GAME1.EXE": "803664c62a8bfffe55e8db687235ed71cbdc18ebf4af0635ffd7d9274b63bb9e",
    "GAME2.EXE": "a28ccfe5a3e7dbbf397bdc4c5bce4e061fc5bd694d9bfa44fdc02e9de915f9f9",
    "GAME3.EXE": "d48fbb57d670a6c3ac3bce23b9e5eebb39b58841d32210ff5adbba35872a3138",
}


def images(inputs):
    for module, raw in enumerate(inputs):
        base = 0x600 if module else 0x400
        entry = (base, 0) if module else (0x4CE, 0xDC)
        yield module, base, *load_dos(raw, base, entry=entry)


def analyze(module, base, data, raw):
    if not module:
        return discover(module, base, data, {(0x4CE, 0xDC)})
    ds = word(data, 12)
    sites = list(Analyzer(raw).relocation_sites())
    # INT 8, mouse callback, Sound Blaster IRQ and the MENU CPU probe.
    handlers = {
        1: ((base, 0x2065), (0xE87, 0x201), (0x1044, 0x11), (0x1135, 0x54)),
        2: ((base, 0x482C), (0x355F, 0x200), (0x371C, 0x10)),
        3: ((base, 0x482C), (0x365F, 0x20E), (0x381D, 0xE)),
        4: ((base, 0x48F5), (0x3881, 0x203), (0x3A3F, 3)),
    }
    roots = {(base, 0), (base, 0x46), *handlers[module]}
    # Each GAME image has 45 far callbacks in the unit action table.
    for _, targets in relocated_far_tables(data, sites, (ds - base) * 16, len(data), min_count=45):
        roots.update(targets)
    roots.update(target for _, _, target in relocated_far_immediates(data, sites)
                 if target[0] < ds)

    def indirect(cs, inst, add):
        targets = bx_switch_targets(data, base, cs, inst)
        if not targets and inst.mnemonic == "jmp" and inst.op1.seg == "cs":
            # The sparse switch uses a key array followed by an array of IPs.
            at = inst.offset - base * 16
            for start in (at - 21, at - 22):
                if data[start] == 0xB9 and data[start + 3] == 0xBB:
                    count, table = word(data, start + 1), word(data, start + 4)
                    if 2 * count == inst.op1.disp:
                        targets = near_table(data, cs, (cs - base) * 16 + table + 2 * count, count)
                        break
        if not targets and inst.mnemonic.startswith("jmp"):
            raise ValueError(f"{module}: unknown jump at {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    return discover(module, base, data, roots, indirect=indirect)


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]
    generate_images(out, images(inputs), lambda m, b, d: analyze(m, b, d, inputs[m]))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() in {
            ".DAT", ".GEM", ".IDX", ".LST", ".MAP", ".MBP", ".MPZ", ".MSG", ".PCM",
            ".SPZ", ".UNT",
        }:
            shutil.copyfile(path, out / path.name.upper())
    disc = out / "CD"
    disc.mkdir(exist_ok=True)
    for path in (game / "CD").iterdir():
        if path.is_file() and path.suffix.upper() in (".CUE", ".ISO", ".OGG"):
            shutil.copyfile(path, disc / path.name)
