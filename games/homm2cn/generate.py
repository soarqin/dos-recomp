"""Heroes of Might and Magic II, Chinese DOS/4G CD edition."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "Homm2cnPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("homm2cn_probe",)
HASHES = {
    "HEROES2.EXE": "d1d3fa391e165905a51f67e498dacff7f8367b8b455e4623651620f5a39d1a7d",
    "TRACK01.ISO": "c617c047def7d1a5f95542dd1fddfc655a410e71ebca32fc3bba128906997bb1",
}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HANDLERS = (0x4027B4, 0x4028E0, 0x48AD6F, 0x48ADA2, 0x4A661C, 0x4A6752, 0x4BF2F6, 0x4BF38B)


class HeroesStep(Step32):
    """Keep the Watcom divide helper's saved x87 frame intact."""

    def lift(self, block):
        self.divide = block[0].address == 0x4AA844
        if self.divide and [(i.address, i.mnemonic) for i in block[2:4]] != [
            (0x4AA848, "fstp"), (0x4AA84C, "fnsave")
        ]:
            raise ValueError("Unexpected Watcom divide wrapper")
        yield from super().lift(block)

    def _fpu_env(self, *, load):
        env = super()._fpu_env(load=load)
        if load or not self.divide:
            return env
        # The preceding FSTP leaves a physical value in the vacated slot.
        # FNSAVE also records that empty tag and the last instruction/operand.
        return env + """
        MEM16(_e + 8) = 3u << (2 * ((-1 - _fp_top) & 7));
        MEM32(_e + 12) = 0x4aa848u;
        MEM16(_e + 16) = _seg_cs;
        MEM32(_e + 20) = _e + 0x6c;
        MEM16(_e + 24) = _seg_ss;
        _st[7] = fp_ld80((uint8_t*)ADDR(_e + 0x6c));"""


def analyze(game):
    le = LEImage.from_dos4g(checked_file(game, "HEROES2.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((entry, base, *HANDLERS))
    roots.update(watcom_stack_checks(image, base, end, 0x48186A))
    roots.update(interrupt_stubs(image, base, 0x4BAD92))
    # Omit compact switch keys and Watcom startup strings. Do not scan the
    # embedded driver templates as flat application callbacks.
    for addr in relocated_callbacks(image, base, relocs, base, end):
        if addr < 0x4A8000 and addr not in (0x416CE0, 0x4353EC, 0x4874E8, 0x48774B):
            roots.add(addr)
    # Leaf functions and disconnected tails, including the diagnostic
    # routines before 41CBC2 and the formatted-output callback.
    roots.update((0x406A41, 0x41C8D8, 0x41C949, 0x41CA2C, 0x41CB92, 0x44FF0E,
                  0x4710DC, 0x4712AD, 0x471311, 0x471845, 0x473404, 0x4AB87D))
    blocks = discover(image, base, end, roots, loop_tails_until=0x48186A)
    # The first four gaps are NOP runs. The last two hold switch keys.
    audit_switch_tables(image, base, 0x48186A, blocks, skip={
        0x400003, 0x4023CA, 0x40245A, 0x4024E4, 0x416CDE, 0x4353EC,
    })
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    cd = dos_file(game, "CD")
    checked_file(cd, "TRACK01.ISO", HASHES)
    if not dos_file(cd, "HEROES2.CUE").is_file():
        raise FileNotFoundError("Missing CD/HEROES2.cue")
    generate_flat(out, "homm2cn", *analyze(game), HANDLERS,
                  HeroesStep(idtr=IDTR, flat_far=True), executable="HEROES2.EXE")


def package_assets(game, out, *, saves=True):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("DATA", "MAPS", "SOUND", "CD"):
        shutil.copytree(dos_file(game, name), out / name, dirs_exist_ok=True)
    if saves:
        shutil.copytree(dos_file(game, "GAMES"), out / "GAMES", dirs_exist_ok=True)
    else:
        (out / "GAMES").mkdir(exist_ok=True)
    shutil.copyfile(dos_file(game, "HEROES2.CFG"), out / "HEROES2.CFG")
