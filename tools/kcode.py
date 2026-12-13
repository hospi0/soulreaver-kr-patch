# -*- coding: utf-8 -*-
"""한글 부호(2026-12-13): 글자 번호 k → [0xE0 + k//96][0x80 + k%96] (k < 3,072). ASCII(0x01~0x7F)는 그대로.
글자 번호 = 쓰인 한글 음절을 빈도순(같으면 코드순)으로 정렬한 순서(빌드마다 같은 입력이면 같은 번호). 표에 없는 글자는 빌드 실패."""


def charset(texts):
    import collections
    s = collections.Counter()
    for t in texts:
        for ch in t:
            if ord(ch) >= 0x80:
                assert 0xAC00 <= ord(ch) <= 0xD7A3, ('한글 음절 아닌 글자', ch, t)
                s[ch] += 1
    cs = sorted(s, key=lambda c: (-s[c], c))      # 자주 쓰는 글자 먼저(앞 장에 몰아 장 적재 줄임, 2026-12-13)
    assert len(cs) <= 3072
    return cs


def encoder(cs):
    pos = {ch: i for i, ch in enumerate(cs)}
    def enc(t):
        out = bytearray()
        for ch in t:
            o = ord(ch)
            if o < 0x80:
                assert o != 0, t
                out.append(o)
            else:
                assert ch in pos, ('글자 표에 없음', ch, t)
                k = pos[ch]; out += bytes([0xE0 + k // 96, 0x80 + k % 96])
        return bytes(out)
    return enc
