# -*- coding: utf-8 -*-
"""1ST_READ.BIN SH-4 역어셈(capstone, FPU 포함). 적재 0x8C010000. PC 상대 리터럴 값도 보여 줌.
  python tools/sh4cap.py 주소(0x8C… 또는 파일 오프셋 16진) [개수]"""
import os, sys, struct
import capstone
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
EXE = os.path.join(ROOT, 'work', 'disc0', '1ST_READ.BIN')
LOAD = 0x8C010000
_md = None


def md():
    global _md
    if _md is None:
        _md = capstone.Cs(capstone.CS_ARCH_SH, capstone.CS_MODE_SH4 | capstone.CS_MODE_LITTLE_ENDIAN | capstone.CS_MODE_SHFPU)
    return _md


def dis(a, n=60, d=None):
    d = d or open(EXE, 'rb').read()
    if a < LOAD: a += LOAD
    out = []
    o = a - LOAD
    for k in range(n):
        w = d[o + 2 * k:o + 2 * k + 2]
        pc = a + 2 * k
        ins = list(md().disasm(w, pc))
        t = (ins[0].mnemonic + ' ' + ins[0].op_str) if ins else '.word 0x%04x' % struct.unpack('<H', w)[0]
        wv = struct.unpack('<H', w)[0]
        if wv >> 12 == 0xD:            # mov.l @(disp,pc)
            ea = ((pc + 4) & ~3) + (wv & 0xFF) * 4
            if LOAD <= ea < LOAD + len(d) - 4: t += '    ; =0x%08x' % struct.unpack_from('<I', d, ea - LOAD)[0]
        elif wv >> 12 == 0x9:          # mov.w @(disp,pc)
            ea = pc + 4 + (wv & 0xFF) * 2
            if LOAD <= ea < LOAD + len(d) - 2: t += '    ; =0x%04x' % struct.unpack_from('<H', d, ea - LOAD)[0]
        out.append('%08X  %04X  %s' % (pc, wv, t))
    return out


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    a = int(sys.argv[1], 16); n = int(sys.argv[2]) if len(sys.argv) > 2 else 60
    print('\n'.join(dis(a, n)))
