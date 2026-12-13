# -*- coding: utf-8 -*-
r"""리마스터 캐리어 → 한글 확정(2026-12-13): 칸 순서 = 음절 유니코드 오름차순(쓰인 음절 부분집합) 가정 +
점수 = 나눔고딕 굵게 대조 상관 + 0.6 × [그 줄 윈도우 OCR 결과에 있음] → 단조 증가 DP. 출력 work/remaster/charmap.tsv"""
import os, sys, re
import numpy as np
from PIL import ImageFont
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import remaster_ocr as R
W = os.path.join(os.path.dirname(HERE), 'work', 'remaster')
tab = open(R.TAB, encoding='utf-8').read().rstrip('\n')
A = [R.atlas(n) for n in range(6)]
lines = open(os.path.join(W, 'lines', 'index.txt')).read().split('\n')
ocr = {}
for ln in open(os.path.join(W, 'ocr_lines.txt'), encoding='utf-8').read().splitlines():
    name, _, t = ln.partition('\t'); ocr[int(name[1:])] = set(re.sub(r'@\d+', '', t))
cells, bonus_sets = [], []
for li, l in enumerate(lines):
    for k in map(int, l.split()):
        if 0xAC00 <= 0 or True:
            cells.append(k); bonus_sets.append(ocr.get(li, set()))
hang = [k for k in cells]
X = []
for k in cells:
    a = A[k // 441]; r, q = divmod(k % 441, 21); X.append(R.norm(a[r * 96:(r + 1) * 96, q * 96:(q + 1) * 96]))
empty = {i for i, v in enumerate(X) if v is None}
X = np.stack([v if v is not None else np.zeros(R.Z * R.Z, np.float32) for v in X])
syl = [bytes([h, l]).decode('euc_kr') for h in range(0xB0, 0xC9) for l in range(0xA1, 0xFF)]   # 완성형 2,350(유니코드 순서와 같음)
f = ImageFont.truetype(r'C:\claude\utils\font\nanum-gothic\NanumGothicBold.ttf', 96)
S = np.stack([R.render(f, c) for c in syl])
M = X @ S.T
SI = {c: i for i, c in enumerate(syl)}
# 한글 아닌 칸(、。《》 및 끝 전각 부호)은 DP 밖: OCR·모양과 무관하게 캐리어 글자 자체가 한글 아님 → 첫/끝 몇 칸 판정
nonh = [i for i, k in enumerate(cells) if tab[k] in '、。《》！（），：；？' or i in empty]
hid = [i for i in range(len(cells)) if i not in set(nonh)]
sc = M[hid].copy()
for j, i in enumerate(hid):
    for ch in bonus_sets[i]:
        if ch in SI: sc[j, SI[ch]] += 0.6
n, m = sc.shape
P = 1.2  # 순서 밖 칸(중복·끼어든 글자) 벌점
stray = sc.max(1) - P; sbest = sc.argmax(1)
dp = np.full((n, m), -1e9, np.float32); bk = np.zeros((n, m), np.int32); st = np.zeros((n, m), bool)
dp[0] = sc[0]
idx = np.arange(m)
for j in range(1, n):
    prev = dp[j - 1]
    pm = np.maximum.accumulate(prev); am = np.maximum.accumulate(np.where(prev >= pm, idx, 0))
    adv = np.full(m, -1e9, np.float32); adv[1:] = pm[:-1] + sc[j, 1:]
    stay = prev + stray[j]
    st[j] = stay > adv
    dp[j] = np.where(st[j], stay, adv)
    bk[j, 1:] = am[:-1]
o = np.zeros(n, np.int32); isst = np.zeros(n, bool)
c = int(dp[-1].argmax())
for j in range(n - 1, -1, -1):
    if j > 0 and st[j, c]:
        o[j] = sbest[j]; isst[j] = True          # c 그대로
    else:
        o[j] = c
        if j > 0: c = bk[j, c]
res = {}
for j, i in enumerate(hid):
    k = cells[i]; ch = syl[o[j]]
    res[k] = (ch, float(M[i, o[j]]), ch in bonus_sets[i], syl[int(M[i].argmax())] + ('*순서밖' if isst[j] else ''))
with open(os.path.join(W, 'charmap.tsv'), 'w', encoding='utf-8') as w:
    w.write('carrier\tcell\tko\tshape\tocr\tshape_best\n')
    for i, k in enumerate(cells):
        if k in res:
            ch, s, ob, sb = res[k]; w.write('%s\t%d\t%s\t%.3f\t%d\t%s\n' % (tab[k], k, ch, s, ob, sb))
        else:
            w.write('%s\t%d\t%s\t\t\t\n' % (tab[k], k, tab[k]))
miss = sum(1 for v in res.values() if not v[2])
print('한글 칸 %d · OCR 불일치 %d · 비한글 %d' % (len(res), miss, len(nonh)))
