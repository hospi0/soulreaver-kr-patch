# -*- coding: utf-8 -*-
r"""1ST_READ.BIN 한글 패치(2026-12-13) — 바꾸는 곳은 locals 적재 함수 0x8C0E0FC0~0x8C0E105F(0xA0 B, 원래 코드+리터럴+NOP 채움) 하나.
같은 일(LOAD_ReadFile 두 경로·오프셋 표 → 포인터·첫 낱말 → 0x8C15A978) + 끝에서 표[개수−1](= locals.pc 에 덧붙인 모듈)이
'SRKM' 이면 모듈+8(init) 호출. 나머지 훅은 init 이 실행 중 리터럴만 바꿈(tools/module.py).
검사: 원래 영역 바이트 대조 · capstone 되읽기 · 크기 ≤ 영역 · 영역 안을 가리키는 바깥 분기·리터럴 0(함수 입구 제외)."""
import os, sys, struct, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import sh4asm

SRC = os.path.join(ROOT, 'work', 'disc0', '1ST_READ.BIN')
SRC_MD5 = None
LOAD = 0x8C010000
FN, FN_END = 0x8C0E0FC0, 0x8C0E1060
ORIG_MD5 = '7474de31ab1ce1d61bd7d0643669ccc7'   # 영역 원래 바이트 md5

ASM = r'''
  mov.l r8,@-r15
  mov.l r9,@-r15
  sts.l pr,@-r15
  mov.l #0x8C1187E0,r9
  mov.l #0x8C146844,r8
  mov.l #0x8C13B540,r4
  mov #6,r5
  jsr @r9
  mov #0,r6
  tst r0,r0
  bf ll_got
  mov.l #0x8C13B554,r4
  mov #6,r5
  jsr @r9
  mov #0,r6
ll_got:
  mov.l r0,@r8
  tst r0,r0
  bt ll_end
  mov r0,r2
  mov r0,r6
  add #16,r6
  mov.l #0x8C146848,r1
  mov.l r6,@r1
  mov.l @(12,r2),r7
  tst r7,r7
  bt ll_first
ll_rel:
  mov.l @r6,r1
  add r2,r1
  mov.l r1,@r6
  dt r7
  bf/s ll_rel
  add #4,r6
  add #-4,r6
  mov.l @r6,r4
  mov.l @r4,r1
  mov.l #0x4D4B5253,r3
  cmp/eq r3,r1
  bf ll_first
  add #8,r4
  jsr @r4
  nop
  mov.l #0x8C146844,r1
  mov.l @r1,r2
ll_first:
  mov.l @r2,r1
  mov.l #0x8C15A978,r3
  mov.l r1,@r3
ll_end:
  lds.l @r15+,pr
  mov.l @r15+,r9
  mov.l @r15+,r8
  rts
  nop
'''


def patch(exe):
    exe = bytearray(exe)
    o0, o1 = FN - LOAD, FN_END - LOAD
    reg = bytes(exe[o0:o1])
    assert hashlib.md5(reg).hexdigest() == ORIG_MD5, '원래 영역 다름'
    code = sh4asm.assemble(ASM, FN)
    sh4asm.verify(code, FN)
    assert len(code) <= o1 - o0, ('자리 넘침', len(code))
    exe[o0:o1] = code + b'\x09\x00' * ((o1 - o0 - len(code)) // 2)
    # 바깥에서 영역 안(입구 제외)을 가리키는 분기·리터럴 0
    for o in range(0, len(exe) - 4, 2):
        pc = o + LOAD
        if o0 <= o < o1: continue
        w = struct.unpack_from('<H', exe, o)[0]
        tgt = None
        if w >> 12 in (0xA, 0xB):
            d = w & 0xFFF; d -= 0x1000 if d & 0x800 else 0; tgt = pc + 4 + d * 2
        elif w >> 8 in (0x89, 0x8B, 0x8D, 0x8F):
            d = w & 0xFF; d -= 0x100 if d & 0x80 else 0; tgt = pc + 4 + d * 2
        if tgt is not None: assert not (FN < tgt < FN_END), ('영역 안으로 분기', hex(pc))
    for o in range(0, len(exe) - 4, 4):
        v = struct.unpack_from('<I', exe, o)[0]
        if FN < v < FN_END and not (o0 <= o < o1): raise AssertionError(('영역 안 리터럴', hex(o + LOAD), hex(v)))
    return bytes(exe), reg


if __name__ == '__main__':
    src = open(SRC, 'rb').read()
    out, reg = patch(src)
    print('원래 영역 md5', hashlib.md5(reg).hexdigest(), '· 바꾼 바이트', sum(a != b for a, b in zip(src, out)))
