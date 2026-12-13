# -*- coding: utf-8 -*-
"""PowerVR 텍스처 풀기(2026-12-13): VQ(코드북 256×2×2 텍셀 + 트위들 색인)·트위들 16비트. ARGB1555/565/4444."""
import numpy as np


def _mor(n):
    """n×n 트위들 순서: 위치 → (x, y) — 낮은 비트 y, 다음 x"""
    xs = np.zeros(n * n, np.int64); ys = np.zeros(n * n, np.int64)
    for i in range(n * n):
        x = y = 0
        for b in range(12):
            y |= ((i >> (2 * b)) & 1) << b
            x |= ((i >> (2 * b + 1)) & 1) << b
        xs[i] = x; ys[i] = y
    return xs, ys


def rgb(c, fmt):
    c = c.astype(np.uint32)
    if fmt == 0:   # 1555
        a = ((c >> 15) & 1) * 255; r = ((c >> 10) & 31) << 3; g = ((c >> 5) & 31) << 3; b = (c & 31) << 3
    elif fmt == 1:  # 565
        a = np.full_like(c, 255); r = ((c >> 11) & 31) << 3; g = ((c >> 5) & 63) << 2; b = (c & 31) << 3
    else:          # 4444
        a = ((c >> 12) & 15) * 17; r = ((c >> 8) & 15) * 17; g = ((c >> 4) & 15) * 17; b = (c & 15) * 17
    return np.stack([r, g, b, a], -1).astype(np.uint8)


def vq(buf, off, w, h, fmt):
    """VQ 정사각 w=h 가정(아니면 짧은 변 단위 반복은 생략)"""
    cb = np.frombuffer(buf[off:off + 2048], '<u2').reshape(256, 4)       # 텍셀 순서 = 트위들 2×2
    n = w // 2
    idx = np.frombuffer(buf[off + 2048:off + 2048 + n * n], np.uint8)
    xs, ys = _mor(n)
    out = np.zeros((h, w), np.uint16)
    tex = cb[idx]                                                       # (n*n,4)
    for k, (dx, dy) in enumerate(((0, 0), (0, 1), (1, 0), (1, 1))):   # 트위들 2×2: 0=(0,0) 1=(0,1) 2=(1,0) 3=(1,1)
        out[ys * 2 + dy, xs * 2 + dx] = tex[:, k]
    return rgb(out, fmt)
