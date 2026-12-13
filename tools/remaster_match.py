# -*- coding: utf-8 -*-
r"""DC 음성 479개 ↔ 리마스터 대사 파일 짝짓기(2026-12-13) — 받아쓰기(work/voice/asr.tsv) vs 리마스터 EN(파일별 줄 합침), 낱말 서열 유사도.
  → work/remaster/voice_match.tsv (id, 점수, 파일, dc_en, rm_en)"""
import os, re, sys, difflib
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
rows = [l.split('\t') for l in open(os.path.join(ROOT, 'work', 'remaster', 'sr1_ko.tsv'), encoding='utf-8').read().splitlines()[1:]]
files = {}
for f, ln, tm, en, ko in rows:
    if f.split('.')[0] in ('STRINGS', 'COMMON', 'BONUS', 'DC_SR1', 'DC_SR2', 'EULA'): continue
    files.setdefault(f, []).append((int(ln), tm, en, ko))
W = lambda s: re.findall(r"[a-z']+", s.lower())
FW = {f: W(' '.join(e for _, _, e, _ in v)) for f, v in files.items()}
out = []
for l in open(os.path.join(ROOT, 'work', 'voice', 'asr.tsv'), encoding='utf-8').read().splitlines()[1:]:
    i, sec, en = l.split('\t'); w = W(en)
    best = (0, '')
    for f, fw in FW.items():
        if not fw or not w: continue
        r = difflib.SequenceMatcher(None, w, fw, autojunk=False).ratio()
        if r > best[0]: best = (r, f)
    out.append('%s\t%.3f\t%s\t%s\t%s' % (i, best[0], best[1], en, ' '.join(e for _, _, e, _ in files.get(best[1], []))))
open(os.path.join(ROOT, 'work', 'remaster', 'voice_match.tsv'), 'w', encoding='utf-8').write('id\tscore\tfile\tdc_en\trm_en\n' + '\n'.join(out) + '\n')
print(len(files), '파일')
