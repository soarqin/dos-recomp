"""Compare paths in resident DOS programs and overlaid near-call targets."""

from common.tests.paths import (
    AX, BX, CS, CX, DS, EFLAGS, ES, IP, REGS, SP, SS, Runner as PathRunner, defined_flags,
    put, stack_slot,
)

from ..generate import MONSTER, SCENE, SHELL

# Module counts follow the generator's sorted SCENA and MON filenames.
COUNTS = dict(enumerate((
    58, 196, 428, 508, 1517, 5404, 976, 291, 1405, 47, 36, 93, 120, 48, 17, 34,
    44, 118, 99, 15, 32, 56, 116, 15, 32, 48, 116, 39, 35, 33, 38, 30,
    26, 30, 26, 51, 38, 51, 88, 59, 21, 35, 21, 35, 21, 35, 15, 37,
    107, 114, 89, 123, 87, 243, 20, 50, 177, 47, 112, 134, 215, 148, 215, 202,
    181, 223, 128, 42, 20, 19, 156, 41, 152, 24, 76, 135, 198, 155, 217, 133,
    128, 230, 33, 167, 139, 150, 223, 135, 129, 153, 30, 144, 169, 164, 150, 71,
    206, 135, 144, 134, 150, 183, 216, 258, 108, 12, 13, 11, 11, 17, 17, 105,
    33, 89, 33, 123, 135, 88, 78, 25, 28, 10, 10, 33, 65, 39, 60, 31,
    58, 31, 48, 37, 45, 33, 33, 109, 65, 65, 68, 44, 45, 199, 122, 122,
    66, 172, 73, 52, 125, 74, 52, 125, 74, 114, 36, 111, 41, 338, 294, 42,
    99, 273, 29, 65, 64, 29, 56, 64, 34, 48, 10, 125, 91, 91, 94, 84,
    84, 122, 95, 92, 72, 69, 82, 83, 78, 76, 108, 104, 75, 73, 90, 90,
    45, 14, 12, 164, 44, 41, 39, 39, 43, 48, 50, 44, 44, 79, 47, 42,
    40, 40, 68, 65, 68, 68, 67, 135, 66, 64, 62, 62, 28, 54, 53, 62,
    51, 51, 101, 99, 109, 105, 51, 88, 42, 49, 40, 40, 85, 41, 54, 49,
    77, 30, 46, 66, 24, 50, 82, 24, 50, 126, 60, 74, 26, 125, 19, 28,
    45, 56, 56, 44, 54, 54, 72, 49, 44, 105, 38, 38, 36, 36, 30, 31,
    53, 57, 53, 53, 104, 30, 14, 49, 20, 48, 12, 42, 12, 42, 12, 95,
    67, 65, 65, 41, 43, 41, 42, 38, 40, 38, 38, 47, 51, 47, 47, 51,
    53, 51, 51, 83, 38, 36, 36, 84, 30, 28, 28, 34, 36, 34, 34, 115,
    69, 70, 52, 22, 52, 9, 49, 9, 84, 68, 71, 62, 52, 190, 61, 48,
    25, 46, 25, 34, 172, 184, 22, 51, 16, 76, 73, 31, 49, 122, 95, 89,
    60, 52, 18, 11, 180, 113, 169, 22, 159, 174, 227, 189, 174, 10, 24, 71,
    33, 35, 66, 55, 49, 25, 67, 50, 18, 19, 31, 24, 80, 21, 55, 65,
    34, 75, 41, 22, 41, 56, 32, 127, 39, 69, 69, 32, 52, 58, 47, 41,
    38, 47, 54, 29, 48, 54, 53, 35, 38, 80, 28, 40, 16, 65, 24, 46,
    59, 107, 58, 61, 25, 23, 28, 61, 58, 68, 239, 102, 41, 53, 28, 26,
    16, 110, 53, 41, 30, 81, 83, 31, 38, 70, 58, 46, 79, 95, 110, 195,
    119, 40, 62, 27, 41, 57, 27, 60, 60, 30, 73, 47, 36, 46, 25, 68,
)))


def images(port, game):
    # Test PROG first so a one-block overlay tail can continue into the
    # original game routines in the same CS. Do not execute discovery padding.
    entries = list(port.translations(game))
    prog = next(data for m, _, data, *_ in entries if m == 5)
    for m, base, data, _, _, code, heads, name in sorted(entries, key=lambda item: (item[0] != 7, item[0])):
        if m == 7:
            Runner.omake = data
        if name:
            at = MONSTER if name.startswith("M_") else SCENE
            data = prog[:at] + data[at:]
        yield m, base, data, code, heads


class Runner(PathRunner):
    def reference(self, key, block):
        if key[0] == 5 and block.ops[-1].mnemonic == "patch":
            # Commit the preceding MUL flags before Unicorn raises #DE.
            block.single_step = True
        if not super().reference(key, block):
            return False
        end = block.ops[-1]
        if key[0] == 5 and end.mnemonic == "patch":
            # DOS executes the original DIV. Unicorn reports a divide fault
            # before building the real-mode interrupt frame.
            if self.log and self.log[-1] == 0x10000:
                self.log.pop()
                state = self.uc.reg_read_batch(REGS)
                assert state[IP] == end.address
                sp = (state[SP] - 6) & 0xFFFF
                put(self.dos, state[SS], sp, state[IP], state[CS], state[EFLAGS])
                self.pushed.append((state[SS] * 16 + sp + 4, 0xED5 & ~defined_flags(block.ops[:-1])))
                self.uc.reg_write_batch(((REGS[SP], sp), (REGS[CS], SHELL),
                                         (REGS[IP], 0x29CE), (REGS[EFLAGS], state[EFLAGS] & ~0x300)))
                block.mask = defined_flags(block.ops[:-1])
            else:
                block.mask = 0x600  # DIV leaves the arithmetic flags undefined.
        return True

    def path(self, blocks, first, variant):
        if first[0] == 7:
            self.helper = blocks
        if first[0] == 5:
            self.prog = blocks
        path = super().path(blocks, first, variant)
        if len(path) == 1 and (first[0] >= 9 or first[0] == 5 and self.state[CS] == SHELL + 0x7000):
            # A near transfer to PROG or a far call to OMAKE spans modules.
            m = 7 if first[0] == 5 else 5
            key = m, self.state[CS], self.state[IP]
            block = (self.helper if m == 7 else self.prog).get(key)
            if block:
                at = key[1] * 16 + key[2]
                if self.dos[at:at + len(block.raw)] == block.raw and self.execute(key, block):
                    path.append(key)
        return path


def setup(key, block, variant, state, ram):
    module, cs, ip = key
    if module == 0 and ip == 0x13D:
        ram[cs * 16 + 0x110] = 1  # Chain the next timer tick.
    if module == 0 and ip == 0x177:
        put(ram, state[SS], state[SP], 0x132, cs, 0x202)
    if module == 4 and ip == 0x25AB:
        ram[cs * 16 + 0x2641] = 0xFF  # Animation complete.
    if module == 5:
        put(ram, 0, 0, 0x29CE, SHELL)
    if module == 5 and ip in (0x125, 0x3A53):
        seg = SHELL + 0x7000
        state[DS] = SHELL
        put(ram, SHELL, 0xA740, 0, seg)
        ram[seg * 16:seg * 16 + len(Runner.omake)] = Runner.omake
    if module == 5 and ip == 0x1D76:
        state[CX] = 0x101
    if module == 5 and ip == 0x67AC:
        state[AX] = 0x100
    if module == 7 and ip == 0x832:
        put(ram, cs, 0x926, 1)  # Forward to the previous INT 60h.
    if module == 2 and 0x8EA <= ip <= 0x9CB:
        state[BX] = SHELL  # Target segment for the 56 KiB overlay copy.
    if module in (4, 6):
        # The movie buffers follow the overlay and are relocated at entry.
        at = 0x448A if module == 4 else 0x7090
        for seg in (cs, state[DS]):
            put(ram, seg, at, 0x3000)
    if module == 8 and ip in (0x222, 0x263):
        put(ram, state[ES], state[BX] + 2, 0x2FF, cs)
    if module >= 9 and variant == "frame" and block.ops[-1].mnemonic == "ret":
        # Resume after PROG's call through the scene or monster table.
        resume = 0x79F9 if ip >= MONSTER else 0x2E18
        put(ram, state[SS], stack_slot(block.ops, state), resume)
