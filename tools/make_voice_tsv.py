# -*- coding: utf-8 -*-
r"""음성 자막 번역 파일 만들기(2026-12-13). 하스피 «리마스터 번역은 참고만, 그대로 쓰면 안 된다»:
  한국어 = work/voice_ko_raw.txt(DC 음성 받아쓰기 기준 직접 번역 — 용어·화자 말투는 리마스터 참고해 원고에 반영해 둠).
  리마스터(work/remaster/sr1_ko.tsv)에서 쓰는 것 = ① 영어 원문 교정(받아쓰기 오류 대신) ② 줄마다 시각 태그(같은 녹음) → 쪽 시간 맞춤.
  짝: work/remaster/voice_match.tsv 점수 ≥0.85(내용 다른 396·423 제외) + 손 짝.
  → data/voice_ko.tsv (id, src, en, ko) · data/voice_timing.tsv (id, ms, en 조각 — 리마스터 시각 태그)"""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda *p: os.path.join(ROOT, *p)
NOT_SAME = {396, 423}
HAND = {48: 'ALUKA06.TXT', 83: 'ALUKA06.TXT', 107: 'RAZEGL03.TXT', 132: 'ALUKA02.TXT'}
TERMS = [   # 원고에 이미 적용함(조사 고침 포함) — 기록용
        ('흡혈귀', '뱀파이어'), ('영계', '영혼계'), ('저승', '언더월드'), ('멜키아', '멜카이아'), ('두마', '듀마'), ('모비우스', '모비어스'),
         ('시간 조종자', '시간 흐름자'), ('아홉 서클', '아홉의 결사'), ('보라도르', '보라도어'), ('일족의 성소', '일족의 성역'),
         ('망자의 호수', '죽음의 호수'), ('신탁의 동굴', '오라클의 동굴'), ('주인님', '주군'), ('관문', '포탈')]
FIX = {463: [('천 년 전', '수 세기 전')]}       # DC 녹음이 리마스터와 낱말 하나 다른 줄


def tm(s):
    m, s2, ms = map(int, s.split(':')); return (m * 60 + s2) * 1000 + ms


def main():
    files = {}
    for l in open(J('work', 'remaster', 'sr1_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        f, ln, t, en, ko = l.split('\t'); files.setdefault(f, []).append((int(ln), t, en, ko))
    match, asr = {}, {}
    for l in open(J('work', 'remaster', 'voice_match.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, sc, f, en, _ = l.split('\t'); i = int(i); asr[i] = en
        if float(sc) >= 0.85 and i not in NOT_SAME: match[i] = f
    match.update(HAND)
    raw = {int(a): b for a, b in (l.split('\t') for l in open(J('work', 'voice_ko_raw.txt'), encoding='utf-8').read().splitlines() if l)}
    out = ['id\tsrc\ten\tko']; tim = ['id\tms\ten']; n1 = 0
    for i in sorted(raw):
        if i in match:
            rows = sorted(files[match[i]]); n1 += 1
            en = ' '.join(e for _, _, e, _ in rows if e.strip())
            for ln, t, e, _ in rows: tim.append('%d\t%d\t%s' % (i, tm(t) if t else -1, e))   # -1 = 시각 없는 줄(앞 자막의 이어지는 줄)
            out.append('%d\t%s\t%s\t%s' % (i, match[i], en, raw[i]))
        else:
            out.append('%d\tasr\t%s\t%s' % (i, asr[i], raw[i]))
    open(J('data', 'voice_ko.tsv'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    open(J('data', 'voice_timing.tsv'), 'w', encoding='utf-8').write('\n'.join(tim) + '\n')
    print('자막 %d줄(리마스터 시각 %d · 받아쓰기 시각 %d) · 자막 없음 %d' % (len(raw), n1, len(raw) - n1, 479 - len(raw)))


if __name__ == '__main__':
    main()
