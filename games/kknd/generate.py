"""K.K.N.D., Chinese DOS/4G CD edition."""

import re
import shutil

from blocks32 import discover, interrupt_stubs
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file, dos_file
from common.iso9660 import iso_file
from common.translate32 import generate_flat

TARGET = "KkndPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("kknd_probe",)
HASHES = {
    "KKND.EXE": "27e4d1196a379bd389a15e1807345da561b9a932ef8c4c0b2242b849bd30cb0b",
    "kknd.iso": "f41b07ef59dcef4485e0a1e799548cea1db44fbb14965a42aecc7b30bba2e731",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HANDLERS = (0x400F60, 0x4054FF, 0x40562F, 0x419878, 0x444AC1,
            0x4453E6, 0x44FA5C, 0x45C0A0, 0x466683)


class KkndStep(Step32):
    def condition(self, i):
        # The menu list walk consumes the undefined ZF after IMUL. The
        # intervening MOV and LEA preserve the reference CPU's zero test.
        if i.address == 0x422DA2:
            return "ebx == 0"
        return super().condition(i)

    def lift_instruction(self, insn):
        lines = super().lift_instruction(insn)
        # The banked graphics loops chain carries between byte and word
        # indices. Keep the generated writes and use the narrow CPU helpers.
        if insn.mnemonic != "adc" or insn.operands[0].size == 4:
            return lines
        width = insn.operands[0].size * 8
        return [line.replace("recomp_flags_adc(", f"kknd_adc{width}(") for line in lines]


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "KKND.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update(relocated_callbacks(image, base, relocs, base, end))
    # Addresses of constants, path strings and the Watcom startup console name.
    roots.difference_update((0x40DE80, 0x420EB0, 0x422A10, 0x422A88, 0x428D3A,
                             0x43E0DE, 0x4464E0))
    roots.update((base, base + 16, entry, *HANDLERS))
    roots.update(interrupt_stubs(image, base, 0x45D72C))
    roots.update(interrupt_stubs(image, base, 0x482E78, stride=4))
    # The game aligns its frame-based procedures on 16-byte boundaries.
    roots.update(base + m.start() for m in re.finditer(b"\x55\x89\xe5", image[:0x5C000])
                 if m.start() % 16 == 0)
    # The decimal formatter consumes the return address as a powers-of-ten table.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x48EB1D,))
    # The linked HMI SOS library loads external .386 drivers. Handle its
    # digital audio and timer calls at the game's Watcom register interface.
    blocks = {a: v for a, v in blocks.items()
              if not (0x462DD9 <= a < 0x464830 or 0x479300 <= a < 0x47AE40)}
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    disc = checked_file(dos_file(game, "CD"), "kknd.iso", HASHES)
    if iso_file(disc, "KKND/KKND.EXE") != checked_file(game, "KKND.EXE", HASHES):
        raise ValueError("KKND.EXE differs from CD/kknd.iso")
    generate_flat(out, "kknd", *analyze(game), HANDLERS, KkndStep(idtr=IDTR, flat_far=True))


def package_assets(game, out):
    (out / "CD").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(dos_file(dos_file(game, "CD"), "kknd.iso"), out / "CD/kknd.iso")
    shutil.copytree(dos_file(game, "LEVELS"), out / "LEVELS", dirs_exist_ok=True)
    for name in ("KKND.CFG", "UNITS.CFG", "SERIAL.CFG", "KKND.SVE"):
        shutil.copyfile(dos_file(game, name), out / name)
