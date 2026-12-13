# -*- coding: utf-8 -*-
r"""한글 글자 장(2026-12-13 개정) — 나눔고딕 굵게(하스피 선택, work/font_samples/글꼴_후보_비교.png 1번), tools/kr_glyph.py 로 그림.
칸 = 텍셀 25×24(표 단위 20×12 — 표→텍셀 가로 ×1.25·세로 ×2), 그림 = 텍셀 20×23(표 16×12), 장 256×256 에 10×10 = 100자.
VQ: 2×2 덩어리(ARGB1555) → 코드북 256칸을 k-평균으로 학습(0번 = 완전 투명 고정). 손실 압축 — 풀어서 오차 보고.
  pages(글자 목록) → [장 바이트(0x4800)…], {글자: (장, 텍셀 u, 텍셀 v)}"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import pvr, kr_glyph
FONT = r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf'
CU, CV, PER = 25, 24, 10


def to1555(rgba):
    r, g, b, a = [rgba[..., i].astype(np.int32) for i in range(4)]
    return ((a > 127) << 15) | ((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)


def encode_vq(img, iters=25, seed=1):
    """img 256×256×4 → 0x4800 바이트(코드북 2 KB + 트위들 색인 16 KB)"""
    n = 128
    xs, ys = pvr._mor(n)
    blk = np.stack([img[ys * 2 + dy, xs * 2 + dx] for dx, dy in ((0, 0), (0, 1), (1, 0), (1, 1))], 1).astype(np.float32)   # (n*n, 4, 4)
    feat = blk.copy(); feat[:, :, 3] *= 2.0; feat = feat.reshape(len(blk), -1)
    clear = blk[:, :, 3].max(1) == 0
    rng = np.random.default_rng(seed)
    pts = feat[~clear]
    uniq, cnt = np.unique(pts, axis=0, return_counts=True)
    k = 255
    C = uniq[np.argsort(-cnt)[:k]] if len(uniq) >= k else np.vstack([uniq, uniq[rng.integers(0, len(uniq), k - len(uniq))]])
    for _ in range(iters):
        d = ((pts[:, None, :] - C[None]) ** 2).sum(2); lab = d.argmin(1)
        for j in range(k):
            m = lab == j
            if m.any(): C[j] = pts[m].mean(0)
    full = np.vstack([np.zeros((1, 16), np.float32), C])
    d = ((feat[:, None, :] - full[None]) ** 2).sum(2); ind = d.argmin(1); ind[clear] = 0
    cbf = full.reshape(256, 4, 4).copy(); cbf[:, :, 3] /= 2.0
    cb = to1555(np.clip(np.round(cbf), 0, 255))
    cb[0] = 0
    return cb.astype('<u2').tobytes() + ind.astype(np.uint8).tobytes()


def pages(chars):
    out, where = [], {}
    for p in range(0, len(chars), PER * PER):
        img = np.zeros((256, 256, 4), np.uint8)
        for k, ch in enumerate(chars[p:p + PER * PER]):
            r, c = divmod(k, PER); u, v = c * CU, r * CV
            img[v:v + kr_glyph.GH, u:u + kr_glyph.GW] = kr_glyph.glyph(FONT, ch)
            where[ch] = (len(out), u, v)
        b = encode_vq(img)
        dec = pvr.vq(b, 0, 256, 256, 0).astype(np.int32)
        err = np.abs(dec[:, :, :3] - img[:, :, :3].astype(np.int32))[img[:, :, 3] > 0].mean()
        amis = ((dec[:, :, 3] > 0) != (img[:, :, 3] > 0)).sum()
        print('  장 %d: 색 오차 평균 %.1f · 알파 어긋남 %d 텍셀' % (len(out), err, amis), flush=True)
        out.append(b)
    return out, where
