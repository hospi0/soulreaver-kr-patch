# -*- coding: utf-8 -*-
"""VOICES.DAT 음성(2026-12-13) — 목록 = 실행 파일 0x1331E0(0x8C1431E0) 479칸 × {오프셋, 크기} u32.
부호화 후보: AICA(Yamaha) 4비트 ADPCM(아래 낮은 니블 먼저) — 표본율은 받아쓰기로 판정(docs).
  python tools/voicedec.py [번호…] [--rate N]  → work/voice/wav/vNNN.wav"""
import os, sys, struct, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
EXE = os.path.join(ROOT, 'work', 'disc0', '1ST_READ.BIN')
DAT = os.path.join(ROOT, 'work', 'disc0', 'VOICES.DAT')
TBL, N = 0x1331E0, 479
QUANT = [0x0E6, 0x0E6, 0x0E6, 0x0E6, 0x133, 0x199, 0x200, 0x266]
MUL = [1, 3, 5, 7, 9, 11, 13, 15, -1, -3, -5, -7, -9, -11, -13, -15]


def table():
    d = open(EXE, 'rb').read()
    return [struct.unpack_from('<2I', d, TBL + i * 8) for i in range(N)]


def adpcm(b):
    out = np.empty(len(b) * 2, np.int16); s = 0; st = 0x7F; k = 0
    for byte in b:
        for n in (byte & 15, byte >> 4):
            s += st * MUL[n] // 8
            s = max(-32768, min(32767, s))
            st = max(0x7F, min(0x6000, st * QUANT[n & 7] >> 8))
            out[k] = s; k += 1
    return out


def wav(path, pcm, rate):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    a = sys.argv[1:]; rate = 22050
    if '--rate' in a: i = a.index('--rate'); rate = int(a[i + 1]); del a[i:i + 2]
    T = table(); f = open(DAT, 'rb'); od = os.path.join(ROOT, 'work', 'voice', 'wav'); os.makedirs(od, exist_ok=True)
    for x in (a or range(N)):
        i = int(x); o, n = T[i]; f.seek(o); pcm = adpcm(f.read(n))
        wav(os.path.join(od, 'v%03d_%d.wav' % (i, rate)), pcm, rate)
        print(i, n, '%.1fs' % (len(pcm) / rate))
