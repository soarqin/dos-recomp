"""Static translation of the DOS/4GW program launched by DART.BAT."""

import shutil
from struct import unpack_from

from blocks32 import audit_switch_tables, discover, interrupt_stubs, watcom_stack_checks
from le_parse import LEImage, code_pointers, relocated_immediates
from step32 import Step32

from common.dos import checked_file
from common.translate32 import generate_flat

TARGET = "DartPort"
VERIFY_TARGETS = ()
COVERAGE_TARGETS = ("dart_probe",)
BASE = 0x400000
IDTR = (0x9F000, 0x7FF)
HASHES = {"T-TIME.EXE": "dd3d4865f62bbf237facd5768d3d20544e45ef592ec5cc817639a32a95a56dac",
          "T-TIME.GSV": "11c3f91e5db4e2f0755f5165f455352ee045f30408957bb3a7bba49d9e66353c",
          "T-TIME.ISV": "1cfeb74ac1590e52a6cc10780546996685efafb472a195b7a5cdb34325cd1c7f",
          "TEST.HED": "33f3c84826f90894ba0188e291d252c213bf1644e5b3da7b7d654ec689680dd6",
          "TEST.JMC": "ab84d7be7c6860f6492e3f707d05917347ed6e3c337ac20cb79284e8d1934375",
          "VOC.DAT": "00daf3f02a777365b9d36ee09bed082f1a1c3f6591a75a7d87404555dd940d65",
          "VOC.HED": "19e8c3d825d3fabf401e9f811703d6f7f4510267ac40d2c4b80f8fe5ea91f382",
          "DART0.EXE": "dde43e052821e40151127afb09ba14df4a3f3870b1dd0bd0413bd0294687fecb"}
# Mouse event callback, IRQ1, IRQ0 and Watcom's floating-point handler.
HANDLERS = (0x4009A6, 0x41289A, 0x412A7D, 0x418C64)
# Standalone assembly routines, isolated tails, FLI decoder and FP context helpers.
EXTRA = (
    0x400D9B, 0x400F04, 0x401783, 0x4019C4, 0x4026FB, 0x4028AD, 0x40437E, 0x405818,
    0x405821, 0x40B04F, 0x40B290, 0x40C9A1, 0x40F282, 0x40F5DE, 0x40FBEB, 0x4108FD,
    0x410C54, 0x410D94, 0x411105, 0x4114F0, 0x411598, 0x416D67, 0x416D6C,
)


def analyze(game):
    le = LEImage(checked_file(game, "DART0.EXE", HASHES))
    image, base, objects, relocs = le.build(BASE)
    entry = le.entry(objects)
    end = base + objects[0]["vsize"]
    roots = set(code_pointers(objects, relocs, image, base))
    roots.update((base, entry, *HANDLERS, *EXTRA))
    roots.update(watcom_stack_checks(image, base, entry, 0x411912))
    roots.update(interrupt_stubs(image, base, 0x4167F0))
    # Include blitters and Watcom stream callbacks. The startup message is
    # inline data, as are the FP tables referenced after the stream setup.
    roots.update(t for _, t in relocated_immediates(image, base, relocs, base, 0x416AFC)
                 if base <= t < end and t != 0x411AAC)
    # Split the Watcom FPATAN fallback at FNSAVE. This lets the probe
    # supply a full x87 register file independently of the preceding FSTP.
    roots.add(0x41630C)
    # The POP EDI / RET at 41D962h consumes a pointer to inline powers of ten.
    blocks = discover(image, base, end, roots, noreturn_calls=(0x41D8AD,),
                      loop_tails_until=0x411912)
    # Alignment after the INT3 loop and the unused bytes between the jump
    # at 40D2F3h and its destination, after the publisher screen.
    audit_switch_tables(image, base, 0x411912, blocks, skip={0x400003, 0x40D2F5})
    return image, entry, le.stack(objects), blocks


def publisher(game, out):
    # T-TIME uses a blank 640x480 PCX and a directory of 32 sprites.
    # Each ISV record points past its scanline descriptors to 8-bit pixels.
    checked_file(game, "T-TIME.EXE", HASHES)
    background = checked_file(game, "T-TIME.GSV", HASHES)
    sprites = checked_file(game, "T-TIME.ISV", HASHES)
    with (out / "publisher.h").open("w", encoding="ascii") as f:
        def emit(name, data):
            print(f"static const uint8_t {name}[] = {{", file=f)
            for i in range(0, len(data), 32):
                print(",".join(map(str, data[i:i+32])) + ",", file=f)
            print("};", file=f)

        emit("publisher_palette", background[-768:])
        for i in range(32):
            start, skip, size, w, h = unpack_from("<I4H", sprites, i * 12)
            if (w, h) != ((78, 73) if i < 30 else (197, 29 if i == 30 else 16)):
                raise ValueError("Unexpected publisher sprite")
            if w * h != size or start + skip + size > len(sprites):
                raise ValueError("Invalid ISV sprite size")
            emit(f"sprite_{i}", sprites[start + skip:start + skip + size])
        print("static const uint8_t *const sprites[] = {", file=f)
        print(", ".join(f"sprite_{i}" for i in range(32)) + "};", file=f)


def generate(game, out):
    for name in ("TEST.HED", "TEST.JMC", "VOC.DAT", "VOC.HED"):
        checked_file(game, name, HASHES)
    publisher(game, out)
    generate_flat(out, "dart", *analyze(game), HANDLERS,
                  Step32(idtr=IDTR, flat_far=True), executable="DART0.EXE")


def package_assets(game, run):
    run.mkdir(parents=True, exist_ok=True)
    for path in game.iterdir():
        name = path.name.upper()
        if name.startswith(("LEVEL_", "SAVE_")) or path.suffix.upper() in {
            ".15", ".SCN", ".FNT", ".DIC", ".PAK", ".BUH", ".JMC", ".HED", ".DAT", ".INI"
        } or name == "TEMP":
            shutil.copyfile(path, run / name)
