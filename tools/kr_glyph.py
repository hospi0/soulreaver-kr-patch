# -*- coding: utf-8 -*-
r"""한글 글자 그림(게임 글꼴 꼴) — 2026-12-13. 한 글자 = 텍셀 20×23(화면 640×480 에서 약 20×23 픽셀).
벡터 글꼴을 8배로 그려 줄인 덮음 비율 → 짙은 남색 테두리(1555 알파 1비트라 바깥은 테두리로 끊고) + 위→아래 흰색~파랑 몸통, 사이는 섞음.
  glyph(글꼴, 글자) → (23, 20, 4) uint8 RGBA"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
GW, GH, SS = 20, 23, 8
TOP, BOT, EDGE = np.array([250, 250, 255.]), np.array([120, 140, 235.]), np.array([8, 8, 40.])
_cache = {}


def font(spec):
    path, var = spec if isinstance(spec, tuple) else (spec, None)
    key = (path, var)
    if key not in _cache:
        f = ImageFont.truetype(path, 100)
        if var: f.set_variation_by_name(var)
        x0, y0, x1, y1 = f.getbbox('흙')
        s = min(18.5 / (y1 - y0), 18.5 / (x1 - x0))       # 잉크 높이·폭 18.5 픽셀
        f = ImageFont.truetype(path, max(8, round(100 * s * SS)))
        if var: f.set_variation_by_name(var)
        _cache[key] = f
    return _cache[key]


def coverage(spec, ch):
    f = font(spec)
    im = Image.new('L', (GW * SS, GH * SS), 0)
    ImageDraw.Draw(im).text((GW * SS / 2, GH * SS / 2 + SS * 0.3), ch, font=f, fill=255, anchor='mm')
    a = np.asarray(im, np.float32).reshape(GH, SS, GW, SS).mean((1, 3)) / 255
    return a


def glyph(spec, ch):
    c = coverage(spec, ch)
    o = c.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            sh = np.zeros_like(c)
            sh[max(0, dy):GH + min(0, dy), max(0, dx):GW + min(0, dx)] = c[max(0, -dy):GH - max(0, dy), max(0, -dx):GW - max(0, dx)]
            o = np.maximum(o, sh * (1.0 if dx == 0 or dy == 0 else 0.7))
    alpha = o > 0.3
    t = (np.arange(GH) / (GH - 1))[:, None, None]
    body = TOP * (1 - t) + BOT * t
    col = EDGE * (1 - c[:, :, None]) + body * c[:, :, None]
    col = (np.round(col / 8) * 8).clip(0, 255)                 # 1555 로 줄였을 때 꼴
    out = np.zeros((GH, GW, 4), np.uint8); out[:, :, :3] = col; out[:, :, 3] = alpha * 255
    return out
