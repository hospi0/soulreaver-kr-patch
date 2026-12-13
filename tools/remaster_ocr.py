# -*- coding: utf-8 -*-
r"""PC 리마스터 한글 패치(중국어 칸 캐리어) 판독(2026-12-13) — 칸 k 그림 → 한글 음절.
캐리어 글자 → 칸 번호 = switch_port/lok_glyphs_cn_table.txt 순서. 아틀라스 FONT_CN0~5(2048², BC7, 96px 칸 21×21).
판독 = 음절 11,172자를 후보 글꼴로 그려 잉크 상자 정규화 후 상관계수 최대. → work/remaster/charmap.tsv(캐리어, 칸, 한글, 점수, 차점)"""
import os, sys
import numpy as np, texture2ddecoder as T
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8')
R = r'C:\claude\utils\한글화 이식\lok-sr-1-2-remastered-korean-2026-09-06'
TAB = r'C:\claude\utils\한글화 이식\switch_port\lok_glyphs_cn_table.txt'
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'remaster')
Z = 40


def atlas(n):
    b = open(os.path.join(R, '1', 'TEX', 'FONT_CN%d.DDS' % n), 'rb').read()
    return np.array(Image.frombytes('RGBA', (2048, 2048), T.decode_bc7(b[148:148 + 2048 * 2048], 2048, 2048), 'raw', 'BGRA'))[:, :, 3]


def norm(a):
    ys, xs = np.nonzero(a > 40)
    if len(ys) == 0: return None
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1].astype(np.float32)
    h, w = a.shape; s = Z / max(h, w)
    im = Image.fromarray(a).resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)
    o = np.zeros((Z, Z), np.float32); y0 = (Z - im.height) // 2; x0 = (Z - im.width) // 2
    o[y0:y0 + im.height, x0:x0 + im.width] = np.array(im)
    v = o.ravel() - o.mean(); return v / (np.linalg.norm(v) + 1e-6)


def render(font, ch):
    im = Image.new('L', (160, 160)); ImageDraw.Draw(im).text((20, 10), ch, font=font, fill=255)
    return norm(np.array(im))


def main():
    tab = open(TAB, encoding='utf-8').read().rstrip('\n')
    A = [atlas(n) for n in range(6)]
    cells = []
    for k, c in enumerate(tab):
        a = A[k // 441]; r, q = divmod(k % 441, 21)
        cells.append(norm(a[r * 96:(r + 1) * 96, q * 96:(q + 1) * 96]))
    idx = [k for k, v in enumerate(cells) if v is not None and ord(tab[k]) >= 0x2E80]
    X = np.stack([cells[k] for k in idx])
    syl = [chr(0xAC00 + i) for i in range(11172)]
    best = None
    for fn in sys.argv[1:] or ['malgun.ttf', 'NotoSansKR-VF.ttf', 'HANDotum.ttf', 'gulim.ttc']:
        f = ImageFont.truetype(fn if os.path.isabs(fn) else os.path.join(r'C:\Windows\Fonts', fn), 96)
        S = np.stack([render(f, ch) for ch in syl])
        M = X @ S.T
        top = np.argsort(-M, 1)[:, :2]
        sc = M[np.arange(len(idx)), top[:, 0]]; sc2 = M[np.arange(len(idx)), top[:, 1]]
        print(fn, '평균 %.4f 최저 %.4f 차이<0.02 %d' % (sc.mean(), sc.min(), (sc - sc2 < 0.02).sum()), flush=True)
        if best is None or sc.mean() > best[0]: best = (sc.mean(), fn, top, sc, sc2)
    _, fn, top, sc, sc2 = best
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'charmap.tsv'), 'w', encoding='utf-8') as w:
        w.write('carrier\tcell\tko\tscore\tsecond\t2nd_ko\n')
        for j, k in enumerate(idx):
            w.write('%s\t%d\t%s\t%.4f\t%.4f\t%s\n' % (tab[k], k, syl[top[j, 0]], sc[j], sc2[j], syl[top[j, 1]]))
    print('글꼴', fn, '칸', len(idx))


if __name__ == '__main__':
    main()
