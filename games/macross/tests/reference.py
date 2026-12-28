"""Compare the static image with the original DOS EXEPACK entry state."""

from analyze import load_mz
from unicorn import UC_ARCH_X86, UC_MODE_16, Uc, x86_const as x

from common.dos import checked_file
from ..generate import BASE, HASHES, images


def check(game):
    for name, (_, base, data, ss, sp) in zip(("MAIN.EXE", "OP.EXE"), images(game)):
        packed, stack, top, cs, ip = load_mz(checked_file(game, name, HASHES), base)
        uc = Uc(UC_ARCH_X86, UC_MODE_16)
        uc.mem_map(0, 0x100000)
        uc.mem_write(base * 16, packed)
        regs = (x.UC_X86_REG_CS, x.UC_X86_REG_SS, x.UC_X86_REG_SP,
                x.UC_X86_REG_DS, x.UC_X86_REG_ES)
        uc.reg_write_batch(zip(regs, (cs, stack, top, base - 16, base - 16)))
        uc.emu_start(cs * 16 + ip, BASE * 16, count=2000000)
        assert uc.reg_read(x.UC_X86_REG_IP) == 0
        assert tuple(uc.reg_read_batch(regs)) == (base, ss, sp, base - 16, base - 16)
        assert uc.mem_read(base * 16, len(data)) == data
        print(f"Verified {name} entry, stack and {len(data)} relocated bytes")
