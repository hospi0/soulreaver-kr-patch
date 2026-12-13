# -*- coding: utf-8 -*-
"""BIGFILE.DAT 다시 묶기(2026-12-13). 규칙(원본 실측): 머리 = 개수 + {해시, 크기, 오프셋, 검사합}×N(표 순서 = 오프셋 순서),
파일은 0x800 정렬·사이 0 채움, 첫 파일 0x5800, 끝도 0x800 정렬. 검사합 = 그 파일 u32 낱말 합(끝 3 B 미만 버림).
  build(원본, {해시: 새 바이트}) → 새 BIGFILE  (바꾼 게 없으면 원본과 바이트 같음 — 왕복 검사)"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bighash


def checksum(b):
    n = len(b) // 4
    return sum(struct.unpack_from('<%dI' % n, b, 0)) & 0xFFFFFFFF


def build(src, repl):
    E = bighash.entries(src)
    first = E[0][2]
    out = bytearray(first)
    struct.pack_into('<I', out, 0, len(E))
    done = set()
    for i, (h, sz, off, ck) in enumerate(E):
        b = repl[h] if h in repl else src[off:off + sz]
        if h in repl: done.add(h)
        else: assert checksum(b) == ck, ('원본 검사합 다름', hex(h))
        o = len(out)
        struct.pack_into('<4I', out, 4 + 16 * i, h, len(b), o, checksum(b))
        out += b
        out += bytes(-len(out) % 0x800)
    assert done == set(repl), ('없는 해시', [hex(x) for x in set(repl) - done])
    return bytes(out)


if __name__ == '__main__':
    src = open(os.path.join(os.path.dirname(HERE), 'work', 'disc0', 'BIGFILE.DAT'), 'rb').read()
    assert build(src, {}) == src
    print('왕복 OK', len(src))
