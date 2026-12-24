"""Translate the real-mode Borland FSMAIN program."""

import shutil

import step16

from analyze import Analyzer, load_dos, relocated_far_immediates, relocated_far_pointers
from blocks16 import bx_switch_targets, discover, near_table

from common.dos import checked_file, word
from common.translate import generate_images

TARGET = "Fs2Native"
VERIFY_TARGETS = ()
HASHES = {
    "FSMAIN.EXE": "251a69f14102f312dfd14ec45f9cf8c3eaf6d118c78571399baa8dd9d68fc779",
    "CTMIDI.DRV": "5c2141fac122770fd14318c6b9ed1e81d75cdc25071b6ebe81902c2b91715a0f",
}


def images(inputs):
    raw, driver = inputs
    yield 0, 0x400, *load_dos(raw, 0x400, entry=(0x400, 0))
    yield 1, 0x5000, driver, 0, 0


def analyze(module, base, data, raw):
    if module == 1:
        # CTMIDI entry, timer, API, MIDI messages, system events and controllers.
        roots = {(base, 0), (base, 0x103)}
        for table, count in ((0x1D34, 40), (0x205E, 8), (0x206E, 16),
                             (0x208E, 2), (0x41E2, 3)):
            roots.update(near_table(data, base, table, count))
        return discover(module, base, data, roots)

    ds = word(data, 1)
    start = (ds - base) * 16
    sites = list(Analyzer(raw).relocation_sites())
    # Near initialization records, divide/Break handlers, mouse and DSP IRQ.
    roots = {(base, 0), (base, 0x3CC), (base, 0x1222), (base, 0x197),
             (0x12BC, 0x30B1), (0x18D6, 0x203), (0x1BAD, 8)}
    # Borland stream cleanup and format callbacks installed at runtime.
    roots.update((base, ip) for ip in (0x681, 0x15F9, 0x236D))
    # Relocated function tables end before BSS and the appended debug symbols.
    roots.update(target for _, target in relocated_far_pointers(data, sites, start, start + 0x4F08)
                 if target[0] < ds)
    roots.update(target for _, _, target in relocated_far_immediates(data, sites)
                 if target[0] < ds)

    def indirect(cs, inst, add):
        if inst.mnemonic != "jmp":
            return
        targets = bx_switch_targets(data, base, cs, inst)
        # Sparse switches search keys, then jump through the parallel IP array.
        if not targets and inst.op1.seg == "cs" and inst.op1.base == "bx":
            at = inst.offset - base * 16
            for start in (at - 22, at - 21):
                if data[start] == 0xB9 and data[start + 3] == 0xBB:
                    count, table = word(data, start + 1), word(data, start + 4)
                    if 2 * count == inst.op1.disp:
                        offset = (cs - base) * 16 + table + 2 * count
                        targets = near_table(data, cs, offset, count)
                        break
        if not targets:
            raise ValueError(f"FSMAIN: unknown jump at {cs:04x}:{inst.address:04x}")
        for target in targets:
            add(*target)

    def replace(cs, inst):
        # Borland tests the high FLAGS nibble, then toggles AC through EAX.
        if cs == base and inst.address == 0x1241:
            return step16.pushf386(inst)
        if cs == base and inst.address in (0x1254, 0x1265):
            if inst.raw != b"\x66\x9c":
                raise ValueError(f"Expected PUSHFD at {cs:04x}:{inst.address:04x}")
            ac = " | (cpu->eax & 0x40000)" if inst.address == 0x1265 else ""
            return 2, f"push32(cpu, (cpu_flags16(cpu) & 0x7fd7){ac}); cpu->ip={inst.address+2};"

    return discover(module, base, data, roots, indirect=indirect, replace=replace)


def generate(game, out):
    inputs = [checked_file(game, name, HASHES) for name in HASHES]
    generate_images(out, images(inputs), lambda m, b, d: analyze(m, b, d, inputs[m]), movable=(1,))


def package_assets(game, out):
    out.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        if path.is_file() and path.suffix.upper() in {
            ".DAT", ".DRV", ".DSK", ".GEM", ".IDX", ".LST", ".MAP", ".MID", ".MPZ",
            ".MSG", ".PCM", ".SPZ", ".UNT", ".FNT", ".MFM", ".MCP", ".OJZ", ".ATR",
        }:
            shutil.copyfile(path, out / path.name.upper())
