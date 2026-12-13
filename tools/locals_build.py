# -*- coding: utf-8 -*-
r"""locals.pc 새로 만들기(2026-12-13). 원래 꼴: [0] u32 0(첫 낱말 → 0x8C15A978) · [4] 0 · [8] 파일 크기 · [12] 개수 · [16] u32 오프셋 × 개수 · 문자열(NUL).
새 꼴: 개수 = 원래 115 + 1(모듈) — 마지막 오프셋 = 모듈(4 정렬). 적재 함수(tools/build_exe.py)가 표[개수−1] 의 'SRKM' 을 보고 init 을 부름.
  build(원본, {번호: 번역문}, encode, 모듈) → bytes · 번역 없는 번호는 원문 바이트 그대로."""
import struct


def parse(b):
    n = struct.unpack_from('<I', b, 12)[0]
    offs = struct.unpack_from('<%dI' % n, b, 16)
    return [b[o:b.index(b'\0', o)] for o in offs], b[:8]


def build(src, ko, encode, module):
    strs, head = parse(src)
    assert len(strs) == 115
    n = len(strs) + 1
    body = bytearray()
    offs = []
    base = 16 + 4 * n
    for i, s in enumerate(strs):
        offs.append(base + len(body))
        body += (encode(ko[i]) if i in ko else s) + b'\0'
    while (base + len(body)) % 4: body += b'\0'
    offs.append(base + len(body))
    body += module
    out = bytearray(head) + struct.pack('<II', base + len(body), n) + b''.join(struct.pack('<I', o) for o in offs) + body
    assert len(out) == base + len(body)
    return bytes(out)
