"""Translate the bound DOS/4G executable from the Chinese CD release."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_immediates, relocated_stores
from step32 import Step32

from common.dos import checked_file
from common.iso9660 import iso_file
from common.translate32 import generate_flat

TARGET = "HommCN"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("hommcn_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HASHES = {
    "HEROES.EXE": "f9340223a04ba99209d5431edab022fa5f76fc0e26f2c536668f6d003f47e4d7",
    "HEROES.iso": "38893a188cb6824ff087b8b5d2c86ce8f28ff6fd9b2331cb436ad124f669ce6a",
}
# Keyboard vectors, Miles timers, mouse and Watcom exception handlers.
HANDLERS = (0x401B30, 0x401C7E, 0x45B0EC, 0x467410, 0x46A890, 0x46A9A4,
            0x46F0C4, 0x46F0F0, 0x4820E4, 0x48BC48)


class HeroesStep(Step32):
    def lift_instruction(self, insn):
        # The clock mixer at 46D939h chains word carries. Smacker and the
        # Watcom math library also branch on byte signs. Route these sites
        # to the pinned CPU's width-aware helpers, keeping Step32's writes.
        lines = super().lift_instruction(insn)
        if insn.mnemonic not in ("adc", "sbb") or insn.operands[0].size == 4:
            return lines
        width = insn.operands[0].size * 8
        helper = f"heroes_{insn.mnemonic}{width}"
        return [line.replace(f"recomp_flags_{insn.mnemonic}(", f"{helper}(") for line in lines]


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "HEROES.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    end = base + objects[0]["vsize"]
    entry = le.entry(objects)
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, entry, *HANDLERS))
    roots.update(watcom_stack_checks(image, base, end, 0x464D74))
    roots.update(interrupt_stubs(image, base, 0x48B244))
    # Inline key bytes, CON, the Miles USE16 stack-switch template,
    # format strings and a floating-point jump table.
    data = {0x412DCC, 0x4656E4, 0x483238, 0x48B86A, 0x48B86C, 0x48F8E4}
    for search in (relocated_immediates, relocated_stores):
        roots.update(t for _, t in search(image, base, relocs, base, end)
                     if base <= t < end and t not in data)
    # Smacker jumps to one of 16 colour expansions per row of a 4x4 block.
    for first in (0x479FA0, 0x47AEF0):
        for row in range(4):
            start = first + 0x120 * row
            roots.update(range(start, start + 0x100, 16))
    # Assembly library between two Watcom compilation units.
    roots.update((0x41D975, 0x41D985, 0x41DC73, 0x41E0FB, 0x41E1EA, 0x41E24F))
    # POP EDI / RET consumes the return address of the powers-of-ten table.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x49325D,),
                      loop_tails_until=0x464D74)
    # Switch key array, INT3 padding, three alignment runs and two spaces
    # used by the library as default fill characters.
    audit_switch_tables(image, base, 0x45AB01, blocks, table_starts={0x412DCC: 0x412DE8},
                        skip={0x400003, 0x40324E, 0x4032DE, 0x403368, 0x41D926})
    audit_switch_tables(image[0x45B16C - base:], 0x45B16C, 0x464D74, blocks)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    disc = checked_file(game / "CD", "HEROES.iso", HASHES)
    iso_file(disc, "HEROES/SOUND/HEROES01.62S")
    del disc
    generate_flat(out, "hommcn", *analyze(game), HANDLERS,
                  HeroesStep(idtr=IDTR, flat_far=True), executable="HEROES.EXE")


def package_assets(game, run):
    run.mkdir(parents=True, exist_ok=True)
    for name in ("DATA", "MAPS"):
        shutil.copytree(game / name, run / name)
    (run / "GAMES").mkdir()
    (run / "CD").mkdir()
    shutil.copyfile(game / "CD/HEROES.iso", run / "CD/HEROES.iso")
    # Restore defaults even if the player has changed local options and scores.
    image = (run / "CD/HEROES.iso").read_bytes()
    for name in ("HEROES.CFG", "DATA/CAMPAIGN.HS", "DATA/STANDARD.HS"):
        (run / name).write_bytes(iso_file(image, f"HEROES/{name}"))
