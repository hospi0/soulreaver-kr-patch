# -*- coding: utf-8 -*-
"""BIGFILE.DAT 경로 해시(2026-12-13) — 길이<<27 | 합<<15 | xor<<3 | 확장자 번호. 문자: 대문자화 뒤 −0x1A, xor 은 문자×위치.
확장자 표(실행 파일 0x137610): pcm crm tim pmp pnd pmf pnf — 표에 있으면 떼고 번호, 없으면 그대로(번호 0). 머리 '\\kain2\\' 는 뗌(검증: locals.pc)."""
import struct
EXTS = ['pcm', 'crm', 'tim', 'pmp', 'pnd', 'pmf', 'pnf']


def h(path):
    """실행 파일 0x8C118860 그대로: '\\kain2\\' 7자 떼고, 표 확장자면 떼고 번호. 끝에서부터 i 를 줄이며
    '\\' 는 건너뜀(셈 안 함), 소문자는 대문자로, c = (c−26) 부호 바이트, 합 += c·i, xor ^= c·k(k = 센 글자 수), k++.
    해시 = k<<27 | 합<<15 | xor<<3 | 확장자 (마스크 없음, 32비트)"""
    s = path[7:]
    ext = 0
    i = len(s) - 1
    if '.' in s:
        e = s[s.index('.') + 1:]
        for n, x in enumerate(EXTS):
            if e.lower() == x: ext = n; i -= 4; break
    sm = x = k = 0
    while i >= 0:
        c = ord(s[i])
        if c != 0x5C:
            if 0 <= (c - 0x61) & 0xFF <= 25: c &= 0xDF
            c = ((c - 26) & 0xFF); c = c - 256 if c >= 128 else c
            sm += c * i; x ^= c * k; k += 1
        i -= 1
    return ((k << 27) | (sm << 15) | (x << 3) | ext) & 0xFFFFFFFF


def entries(d):
    n = struct.unpack_from('<I', d, 0)[0]
    return [struct.unpack_from('<4I', d, 4 + i * 16) for i in range(n)]   # 해시, 크기, 오프셋, 검사합


if __name__ == '__main__':
    import sys
    for p in sys.argv[1:]: print(hex(h(p)), p)
