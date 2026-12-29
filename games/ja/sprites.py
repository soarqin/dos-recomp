"""Compile JA's resource-resident drawing procedures into scanline copies."""

from struct import unpack_from

from common.dos import checked_file, dos_file

TILES = 0x5063A8
INVENTORY = 0x5043A8
HASHES = {
    "SINV.DAT": "a2ce6c5c8590d95b00d38b4d67bd52b8885703cac7cd6615892c8e5cbe60b48f",
    "TILES0.DAT": "3b3b9b47d0fcaf0a31b79fd90c5ac97139c26887f52c19346b9c86e3dd81e037",
    "TILES1.DAT": "23ba3d38e15c1dc81d3b215e701eb2d7748e96ecd53ff8af1f89d1b854ba5500",
    "TILES2.DAT": "4e759595ba6ec3613e9e42a489c870cdbedd39dbca3aea6ee828c2a21e7d9155",
    "TILES3.DAT": "cb21ef82608616668ae8d3167d945a82befebdbb6368655c203fe08843a02131",
    "TILES4.DAT": "14fb41e421c0b015a6053b4094109214282839ed8e12d3cb2fc62a5a824468d3",
    "TILES5.DAT": "c7a4f8fa5a4611bb68645b75f21de1c8c5aeaa7076ecc1925666d22bc79f259d",
    "TILES6.DAT": "f7ccd4439bc57ba6ba6880c5e428a6a3d70690b873a1306b155ae0ce3897da00",
    "TILES7.DAT": "205e997d079500326d73b1849a20f32f32c811fa100ce590b86fd6fda0f9d59a",
    "TILES8.DAT": "7054de9133afde6a2caaff73445c9a047d640927f400ff036040cb51d6753f93",
    "TILES9.DAT": "65c9524eecfa0ec1a34768e27a6f93180c1256589cdc91989e93e761199bd388",
}


def modules(game):
    for name in HASHES:
        data = checked_file(dos_file(game, "DAT"), name, HASHES)
        count, = unpack_from("<I", data)
        base = INVENTORY if name == "SINV.DAT" else TILES
        # 450CE6 removes the count and relocates each pointer in place.
        offsets = unpack_from(f"<{count}I", data, 4)
        start = count * 4
        # The last 34 tile records contain raw pixels, not procedures.
        entries = 118 if base == INVENTORY else 1293
        records = {}
        for i in range(entries):
            a = start + offsets[i]
            z = start + offsets[i + 1] if i + 1 < count else len(data) - 4
            if not start <= a < z <= len(data) - 4:
                raise ValueError(f"{name} invalid sprite {i}")
            records[base + a] = data[a + 4:z + 4]
        yield name[:-4].lower(), base, records


def layout(data):
    """Group procedures with identical geometry, retaining live palette bytes."""
    spans = []
    pos = row = 0
    while data[pos] != 0xC3:
        if data.startswith(b"\x03\xfb", pos):  # ADD EDI,EBX
            pos += 2
            row += 1
            continue
        for op, size in ((b"\xc7G", 4), (b"\xc6G", 1), (b"\x66\xc7G", 2)):
            if data.startswith(op, pos):  # MOV [EDI + disp8], immediate
                pos += len(op)
                x = data[pos]
                pos += 1
                spans.append((pos, row, x, size))
                pos += size
                break
        else:
            raise ValueError(f"Unknown sprite instruction at +{pos:#x}")
    w, h = unpack_from("<HH", data, len(data) - 4)
    if (row + 1 != h or any(x + size > w for _, _, x, size in spans)
            or any(c != 0x90 for c in data[pos+1:-4])):
        raise ValueError("Invalid sprite bounds")
    return tuple(spans), row


def generate(game, out):
    entries = []
    groups = []
    shapes = {}
    spans = []
    with (out / "blocks.txt").open("a", encoding="ascii") as blocks:
        for name, base, records in modules(game):
            pcs = list(records)
            # Pointer 183 distinguishes all ten tilesets, even where they
            # occupy the same program counter. SINV has its own load area.
            tag = pcs[183] if base == TILES else 0
            groups.append((tag, len(entries), len(pcs)))
            for pc, data in records.items():
                shape, rows = layout(data)
                if shape not in shapes:
                    shapes[shape] = len(spans)
                    spans.extend(shape)
                entries.append((pc, shapes[shape], len(shape), rows))
                print(f"{name} {pc:08x}", file=blocks)
    if len({g[0] for g in groups}) != len(groups):
        raise ValueError("Ambiguous tileset")
    with (out / "sprites.h").open("w", encoding="ascii") as f:
        for kind, values in (("Span", spans), ("Sprite", entries), ("Group", groups)):
            print(f"static const struct {kind} {kind.lower()}s[] = {{", file=f)
            for value in values:
                print("{" + ",".join(map(str, value)) + "},", file=f)
            print("};", file=f)
    with (out / "machine.h").open("a", encoding="ascii") as f:
        print(f"#define HIT_COUNT (BLOCK_COUNT + {len(entries)})", file=f)
    print(f"DAT files: {len(entries)} sprite blocks, {len(shapes)} layouts", flush=True)
