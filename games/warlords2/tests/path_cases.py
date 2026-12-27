"""Compare the linked real-mode blocks against the DOS instructions."""

import ctypes as ct

from common.tests.paths import (
    BP, BX, DI, DS, DX, ES, FLAGS, SI, SS, XMS, Runner as PathRunner, defined_flags, put,
)
from ..generate import GAME, MATH as FP

COUNTS = {0: 31269, 1: 4612}
MATH = {0: (FP, 0x2152, 0x2152), 1: (0x137A, 0x2152, 0x2152)}
SERVICES = {(0, 0x12F6, ip): XMS for ip in (0xEC2, 0xEED, 0xF0B, 0xF9D, 0x102E)}
SERVICES.update({(1, 0x123A, ip): XMS for ip in (0xEBE, 0xEE9, 0xF07, 0xF99, 0x102A)})


class Runner(PathRunner):
    def start(self, key, block, variant):
        # Keep DS/ES/SS in the conventional-memory gap. Restore the high
        # overlays in both address spaces before the first instruction.
        image = self.data
        split = 0xB0000 - self.base * 16
        if len(image) <= split:
            return super().start(key, block, variant)
        self.data = image[:0x40000]
        super().start(key, block, variant)
        self.data = image
        for ram in (self.dos, self.native):
            ct.memmove(ct.addressof(ram) + 0xB0000, image[split:], len(image) - split)

    def math_operand(self, op, cs, ss, sp):
        self.pushed.append((ss * 16 + ((sp - 2) & 0xFFFF), FLAGS & ~defined_flags(self.ops[:-1])))
        return super().math_operand(op, cs, ss, sp)


def setup(key, block, variant, state, ram):
    _, cs, ip = key
    # BX points into the searched key list, before the destination table.
    tables = {(0xDC0, 0x17C): 0x337, (0xDC0, 0x47B): 0x4A4, (0x190B, 0x28E): 0x3C9,
              (0xE49B, 0x566): 0xB3B, (0xF515, 0xAC): 0x26F}
    if (cs, ip) in tables:
        state[BX] = tables[cs, ip]
    # Nonempty lists for the two progress indicators.
    if cs == 0xC557 and ip in (0x83, 0x285):
        put(ram, 0x3181, 0x80F, 20)
        state[SI] = 1
    if cs == 0xC72A and ip in (0x40F, 0x72D):
        put(ram, 0x3181, 0x157B, 20)
        state[DI] = 1
    if cs == GAME:
        put(ram, cs, 0x291, state[DS])
        if key == (1, GAME, 0x3BEC):
            # Return from Borland's command-line initializer to the startup loop.
            put(ram, cs, 0x3AF4, state[DS])
            put(ram, state[DS], 0x1326, 0x22D)
        if ip in (0x222, 0x263):
            put(ram, state[ES], state[BX] + 2, 0x16A, cs)
    if cs == MATH[key[0]][0]:
        if ip in (0x159, 0x176):
            state[DI] = 1
        if ip == 0x1B05:
            state[DX] = 0x4000
        if ip in (0x500, 0x56A, 0x5CD, 0x636):
            put(ram, state[SS], state[BP] - 14, 0x9000)
            if ip == 0x500:
                state[DI] = 0xFFFF
            if ip == 0x5CD:
                state[SI] = 0xFFFF
        if ip in (0x22EB, 0x230F):
            state[BP] = 0
        if ip == 0x2704:
            state[BX] = 0xFFE6
