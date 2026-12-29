"""Theme Hospital, Chinese DOS/4GW release."""

import shutil

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_frames
from le_parse import LEImage, code_pointers, relocated_callbacks
from step32 import Step32

from common.dos import checked_file, dos_file
from common.translate32 import generate_flat

TARGET = "HospitalPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("hospital_probe",)
HASHES = {"HOSPITAL.EXE": "c0527f03853a565bc8fa5b134dc6e1bfe0f118cdc5c781cae5268d21a95aa60c"}
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
# Keyboard, mouse, AIL timer callback, DOS errors and runtime handlers.
HANDLERS = (
    0x459E58, 0x47C350, 0x49B718, 0x4AA270, 0x4ABE30, 0x4BABE0, 0x4BBCEA, 0x4CA330,
    0x4D2384, 0x4D2419, 0x4D37FC, 0x4D3828, 0x4D3854, 0x4D3880, 0x4D5158,
)
# Disconnected Watcom procedures in the game object before the C startup stub.
# Every gap left between them is checked below against the LE switch targets.
EXTRA = (
    0x4005E8, 0x4007B4, 0x401170, 0x401EBC, 0x402434, 0x40250C, 0x402608, 0x402754,
    0x4050A4, 0x4051D0, 0x4051FC, 0x4052B0, 0x405338, 0x407400, 0x4084D0, 0x40A334,
    0x40A4A0, 0x40A618, 0x410460, 0x4104C4, 0x4104E4, 0x410560, 0x410850, 0x411538,
    0x411FD8, 0x413908, 0x41394C, 0x413D74, 0x4152D8, 0x417DAC, 0x418980, 0x41D9A4,
    0x41FD18, 0x424FAC, 0x42612C, 0x4266EC, 0x426CD0, 0x428F04, 0x428F30, 0x4298D4,
    0x429F6C, 0x42D74C, 0x42DD40, 0x42E38C, 0x42E698, 0x42EB78, 0x42EBA8, 0x42FAE0,
    0x42FB10, 0x42FB80, 0x42FC00, 0x42FD64, 0x430594, 0x430E14, 0x432768, 0x4327AC,
    0x4327F4, 0x433920, 0x433964, 0x433B98, 0x4342A8, 0x435844, 0x435BE0, 0x435E40,
    0x4396A4, 0x4396D0, 0x43EB18, 0x43FA80, 0x444C68, 0x448444, 0x4486AC, 0x4486EC,
    0x448870, 0x4489C0, 0x448B70, 0x448C80, 0x448D48, 0x448EF8, 0x449008, 0x44911C,
    0x449278, 0x44936C, 0x44ADC8, 0x44B4C8, 0x44B5D8, 0x44B630, 0x44DB7C, 0x44DE30,
    0x44F6D8, 0x45048C, 0x452998, 0x453C94, 0x4541BC, 0x45451C, 0x4548E0, 0x455BB0,
    0x457EC4, 0x45A7B8, 0x45A904, 0x45CD40, 0x45CDFC, 0x45F8DC, 0x45FE04, 0x460398,
    0x46AF54, 0x46AFC8, 0x46DC14, 0x46DFBC, 0x470268, 0x4704C8, 0x470538, 0x4705C4,
    0x471D98, 0x473190, 0x475DB8, 0x476210, 0x476310, 0x476CD0, 0x476DBC, 0x477470,
    0x4774D4, 0x479CB4, 0x47A5C4, 0x47AD54, 0x47AF18, 0x47AF64, 0x47B978, 0x47C1F8,
    0x47E7D4, 0x47FCAC, 0x482810, 0x483028, 0x483468, 0x4834B0, 0x48411C, 0x48435C,
    0x484470, 0x486DE8, 0x486E44, 0x487150, 0x4872F4, 0x48C8CC, 0x48EB30, 0x48F2DC,
    0x48FE2C, 0x490430, 0x4906B8, 0x490B14, 0x4922A8, 0x494148, 0x4949F8, 0x494BCC,
    0x494CAC, 0x494F84, 0x4951A0, 0x4951EC, 0x4954BC, 0x4963E0, 0x496450, 0x4964D8,
    0x4975F0, 0x498B48, 0x498BEC, 0x49940C, 0x4994F0, 0x4995D8, 0x4997A4, 0x4997E4,
    0x499998, 0x4999A0, 0x4999A8, 0x4999B0, 0x4999C4, 0x4999D8, 0x4999DC, 0x4999E0,
    0x499AE0, 0x499B1C, 0x499C34, 0x499C5C, 0x499EC0, 0x499EC8, 0x49A034, 0x49A10C,
    0x49A160, 0x49A420, 0x49A674, 0x49A76C, 0x49A8D4, 0x49A920, 0x49A9C0,
)


def analyze(game):
    le = LEImage(checked_file(game, "HOSPITAL.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, base + 16, entry, *HANDLERS, *EXTRA))
    roots.update(interrupt_stubs(image, base, 0x4CA670))
    roots.update(watcom_frames(image, base, entry))
    # Exclude CON, a loader boundary, the Miles USE16 trampoline template
    # and two library lookup tables from address-taken functions.
    data = {0x49AA98, 0x49ACFB, 0x4BC0E4, 0x4D4D7A, 0x4D4D7C}
    roots.update(set(relocated_callbacks(image, base, relocs, base, end)) - data)
    # The floating point helper pops the address of a powers-of-ten table.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x4DA865,), loop_tails_until=entry)
    # Some switch vectors use 16-byte zero alignment. The two exceptions
    # are the initial NOP sled and a LEA NOP followed by four zeroes.
    tables = {a: (a + 15) & ~15 for a in (
        0x40137C, 0x4028B3, 0x41CA8B, 0x42A7D6, 0x42AB64, 0x42AEE8, 0x42BFE7,
        0x43BEE1, 0x440E52, 0x4493E8, 0x44F723, 0x453508, 0x460116, 0x4712BB,
        0x473731, 0x47FCF6, 0x484949, 0x49163C, 0x495B49,
    )}
    skip = {0x400003, 0x42FBF9}
    previous = base
    for address, block in blocks.items():
        if address >= entry:
            break
        if address > previous and image[previous - base:address - base] in (
            b"\x90", b"\x8b\xc0", b"\x8d\x40\0"
        ):
            skip.add(previous)
        previous = block[-1].end_address
    audit_switch_tables(image, base, entry, blocks, table_starts=tables, skip=skip)
    return image, entry, le.stack(objects), blocks


def generate(game, out):
    generate_flat(out, "hospital", *analyze(game), HANDLERS, Step32(idtr=IDTR, flat_far=True))


def package_assets(game, out, *, saves=False):
    out.mkdir(parents=True, exist_ok=True)
    for name in ("HOSPITAL.CFG", "MODEM.INI"):
        shutil.copyfile(dos_file(game, name), out / name)
    for name in ("ANIMS", "DATA", "DATAM", "LEVELS", "QDATA", "QDATAM", "SOUND", "hosp"):
        shutil.copytree(dos_file(game, name), out / name, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.EXE", "*.BAT"))
    save = dos_file(game, "SAVE")
    if saves:
        shutil.copytree(save, out / "SAVE", dirs_exist_ok=True)
    else:
        (out / "SAVE").mkdir(exist_ok=True)
        shutil.copyfile(dos_file(save, "HISCORE.DAT"), out / "SAVE/HISCORE.DAT")
