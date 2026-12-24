"""Translate FSMAIN and the six MZ children it runs through MIMIC."""

import shutil

from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_pointers
from blocks16 import bx_switch_targets, discover, near_table

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Fs5Native"
VERIFY_TARGETS = ()
HASHES = {
    "FSMAIN.EXE": "d87057445431e80cfda46e7dba9acbb13af40dd2afba774fe3fb7be94894a53c",
    "MENU.EXE": "d14e64510f26989eefb039dbf867ed60a24f32c487341fb842a2266a82ee6cc4",
    "GAME1.EXE": "b330a27fccee93fde7972744cffbd80bae0222ad24fafc490b7d17a972ba0ea0",
    "GAME2.EXE": "c7d8a90b94427f9d588fee04d2410d094b247f72530aac89430865a0589d41ba",
    "GAME3.EXE": "1cb2cc801a5e6f9014ccc0785f833d98bae58012f1ea4b2df187912671fad2b6",
    "GAME4.EXE": "6fa26ca13152d3793342e879cc5f0736d2b028b7679c2823897daaa893d174eb",
    "GAME5.EXE": "ea1888673f0266f1e3950bbd8bbd4b26409950cf611ec628bf7de74378f9b8ca",
}

# IRQ0, INT 06h, mouse and Sound Blaster handlers in each linked program.
HANDLERS = {
    1: (0x2353, 0xD1D, 0x5C7, 0x204, 0x7D4, 8),
    2: (0x4D20, 0x36EA, 0x1EC7, 0x20E, 0x20D5, 2),
    3: (0x4C56, 0x3620, 0x2985, 0x205, 0x2B92, 9),
    4: (0x4C56, 0x3620, 0x2F3D, 0x20F, 0x314B, 3),
    5: (0x4C56, 0x3620, 0x2F2A, 0x204, 0x3137, 8),
    6: (0x4D04, 0x36CE, 0x2FB7, 0x20C, 0x31C4, 0x10),
}


def images(inputs):
    for module, raw in enumerate(inputs):
        base = 0xA00 if module else 0x400
        yield module, base, *load_dos(raw, base, entry=(base, 4))


def analyze(module, base, data, raw):
    roots = {(base, 4)}
    if module:
        timer, invalid, mouse_cs, mouse, irq_cs, irq = HANDLERS[module]
        roots.update(((base, timer), (base, invalid), (base + mouse_cs, mouse),
                      (base + irq_cs, irq)))
        ds = word(data, 16)
        sites = list(Analyzer(raw).relocation_sites())
        start = (ds - base) * 16
        end = word(raw, 14) * 16
        roots.update(target for _, target in relocated_far_pointers(data, sites, start, end)
                     if target[0] < ds)
        roots.update(target for at, form, target in relocated_far_immediates(data, sites)
                     if at < start and form == "push" and target[0] < ds)

    def indirect(cs, inst, add):
        if inst.mnemonic != "jmp":
            return
        targets = bx_switch_targets(data, base, cs, inst)
        if not targets:
            # Sparse switches scan CX keys before jumping via the parallel IP table.
            at = inst.offset - base * 16
            for k in (at - 22, at - 21):
                if data[k] == 0xB9 and data[k + 3] == 0xBB:
                    count, table = word(data, k + 1), word(data, k + 4)
                    if inst.op1.disp == 2 * count:
                        offset = (cs - base) * 16 + table + 2 * count
                        targets = near_table(data, cs, offset, count)
                        break
        if not targets:
            raise ValueError(f"Module {module}: unresolved jump {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    return discover(module, base, data, roots, indirect=indirect)


def generate(game, out):
    checked_file(game / "img", "FS5.cue", {
        "FS5.cue": "005eda71151c839ded563716d9b1eff34dee221a53deb502a453e4115f616cd7",
    })
    if (game / "img" / "FS5.bin").stat().st_size != 405884640:
        raise ValueError("Expected the 21-track FS5.bin")
    inputs = [checked_file(game, name, HASHES) for name in HASHES]
    generate_images(out, images(inputs), lambda m, b, d: analyze(m, b, d, inputs[m]))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() in {
            ".CD", ".DAT", ".DSK", ".GEM", ".IDX", ".LST", ".MAP", ".MBP", ".MPZ",
            ".MSG", ".PCM", ".RCP", ".RGB", ".SPZ", ".UNT",
        }:
            shutil.copyfile(path, out / path.name.upper())
    (out / "img").mkdir(exist_ok=True)
    for name in ("FS5.cue", "FS5.bin"):
        shutil.copyfile(game / "img" / name, out / "img" / name)
