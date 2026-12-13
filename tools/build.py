# -*- coding: utf-8 -*-
r"""Soul Reaver (DC USA) 한글 빌드(2026-12-13) — 디스크 쓰기 없음, work/build/ 에 바뀐 파일 3개만:
  1ST_READ.BIN(locals 적재 함수 = 모듈 init 호출) · BIGFILE.DAT(locals.pc = 한글 문구 + 모듈·자막) · TEXTURES.VQ(끝에 한글 글자 장)
입력: data/ui_ko.tsv(locals 번호·원문·번역) · data/voice_ko.tsv(음성 번호·원문·번역) · work/voice/asr.tsv(길이)
자막 쪽: 문장 단위로 두 줄(줄 폭 LINE_W 글꼴 단위)에 들어가는 만큼, 쪽 시간 = 글자 수 비례(음성 길이).
  python tools/build.py   → 그다음 python tools/discbuild.py --write <출력 폴더>(허락 뒤)"""
import os, sys, json, struct, hashlib, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import bighash, bigfile, krfont, kcode, module, locals_build, build_exe

LINE_W = 400                      # 자막 줄 폭(표 단위, 화면 512) — 한글 16단위로 넓힘 2026-12-13
KW = module.KADV                 # 한글 폭(표 단위) — 모듈과 같은 값
W = json.load(open(os.path.join(ROOT, 'data', 'ascii_width.json'), encoding='utf-8'))
LOCALS = 0x4b0d8558
PAGE0 = module.PAGE0


PUNCT = ',.!?:;~)'
SQ = re.compile('([' + re.escape(PUNCT) + '])[ 　](?![ 　])(?=[가-힣])')   # 부호 뒤 공백 1칸 삭제(전프로젝트 규칙) — 버튼 기호 앞은 그대로


def squeeze(s):
    return SQ.sub(r'\1', s)


def ui_tsv():
    rows = {}
    for ln in open(os.path.join(ROOT, 'data', 'ui_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        if not ln.strip(): continue
        i, en, ko = ln.split('\t')
        rows[int(i)] = squeeze(re.sub(r'\\x([0-9a-f]{2})', lambda m: chr(int(m.group(1), 16)), ko))
    return rows


def voice_tsv():
    rows = {}
    for ln in open(os.path.join(ROOT, 'data', 'voice_ko.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, src, en, ko = ln.split('\t'); rows[int(i)] = (src, en, ko.replace('–', '-'))
    tim = {}
    for ln in open(os.path.join(ROOT, 'data', 'voice_timing.tsv'), encoding='utf-8').read().splitlines()[1:]:
        i, ms, en = ln.split('\t'); s = tim.setdefault(int(i), [])
        if int(ms) < 0 and s: s[-1] = (s[-1][0], (s[-1][1] + ' ' + en).strip())     # 시각 없는 줄 = 앞 자막에 이어짐
        else: s.append((max(0, int(ms)), en))
    return rows, tim


def width(s):
    return sum(KW if ord(c) >= 0x80 else W[c] for c in s)


def wrap_n(words, n):
    """낱말들을 n 줄로 — 가장 긴 줄이 가장 짧게(균형)"""
    m = len(words); ws = [width(w) for w in words]; sp = W[' ']
    def lw(i, j): return sum(ws[i:j]) + sp * (j - i - 1)
    INF = 10 ** 9
    best = {(0, 0): (0, None)}
    dp = [[INF] * (m + 1) for _ in range(n + 1)]; bk = [[0] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for k in range(1, n + 1):
        for j in range(1, m + 1):
            for i in range(k - 1, j):
                v = max(dp[k - 1][i], lw(i, j))
                if v < dp[k][j]: dp[k][j] = v; bk[k][j] = i
    if dp[n][m] > LINE_W: return None
    out, j = [], m
    for k in range(n, 0, -1):
        i = bk[k][j]; out.append(' '.join(words[i:j])); j = i
    return out[::-1]


def wrap(text):
    words = text.split(' ')
    for w in words: assert width(w) <= LINE_W, ('낱말이 줄보다 김', w)
    n = max(1, -(-width(text) // LINE_W))
    while True:
        if n > 1 and n % 2: n += 1          # 쪽 = 2줄 → 홀수 줄이면 한 줄 늘려 마지막 쪽이 한 줄로 남지 않게
        r = wrap_n(words, n) if n <= len(words) else None
        if r: return r
        n += 1


SENT = re.compile(r'(?<=[.?!])(?<!\.\.\.)\s+')


def sents(text):
    return [s for s in SENT.split(text.strip()) if s]


def knots_remaster(segs, dur):
    """시각 태그 조각 → (영어 글자 비율, ms) 매듭"""
    tot = sum(len(e) for _, e in segs if e.strip()) or 1
    ks, c = [], 0
    for k, (ms, e) in enumerate(segs):
        if not e.strip(): continue
        end = segs[k + 1][0] if k + 1 < len(segs) else dur
        ks.append((c / tot, ms)); c += len(e); ks.append((c / tot, end))
    return ks, ' '.join(e for _, e in segs if e.strip())


def knots_words(words, dur):
    if not words: return [(0, 0), (1, dur)], ''
    txt = ''.join(w for _, _, w in words); tot = len(txt) or 1
    ks, c = [], 0
    for st, en, w in words:
        ks.append((c / tot, int(st * 1000))); c += len(w); ks.append((c / tot, int(en * 1000)))
    return ks, txt


def interp(ks, x):
    for (x0, t0), (x1, t1) in zip(ks, ks[1:]):
        if x0 <= x <= x1:
            return t0 if x1 == x0 else int(t0 + (x - x0) / (x1 - x0) * (t1 - t0))
    return ks[-1][1] if x > ks[-1][0] else ks[0][1]


def pages_of(ko, ks, en, dur_ms):
    """한국어 → 쪽들(시작·끝 ms, 줄들). 문장 수가 영어와 같으면 문장끼리 맞춰 영어 비율로, 아니면 전체 비율로."""
    ksn = sents(ko); esn = sents(en)
    # 문장 → 줄(균형) → 쪽(2줄)
    pages = []                                  # (한국어 글자 시작 위치, 줄들, 문장 번호)
    kpos = 0; starts = []
    for si, s in enumerate(ksn):
        starts.append(kpos)
        ls = wrap(squeeze(s))
        off = 0
        for k in range(0, len(ls), 2):
            pages.append([kpos + off, ls[k:k + 2], si]); off += sum(len(x) for x in ls[k:k + 2])
        kpos += len(s) + 1
    # 짧은 한 줄 문장 쪽 둘 → 한 쪽(한 줄에 들어가면 한 줄로)
    merged = []
    for p in pages:
        if merged and len(merged[-1][1]) == 1 and len(p[1]) == 1:
            one = merged[-1][1][0] + p[1][0]
            merged[-1][1] = [one] if width(one) <= LINE_W else merged[-1][1] + p[1]
        else: merged.append(p)
    ktot = max(1, len(ko))
    if len(ksn) == len(esn) and len(esn) > 1:
        etot = max(1, len(en)); epos = []; c = 0
        for s in esn:
            i = en.find(s, c); epos.append(i if i >= 0 else c); c = (i if i >= 0 else c) + len(s)
        def kfrac(k):
            si = max(i for i, st in enumerate(starts) if st <= k)
            sl = len(ksn[si]) or 1; el = len(esn[si])
            return (epos[si] + (k - starts[si]) / sl * el) / etot
    else:
        def kfrac(k): return k / ktot
    out = []
    for n, p in enumerate(merged):
        st = interp(ks, kfrac(p[0])) if n else 0
        out.append([st, 0, p[1]])
    for n in range(len(out)):
        out[n][1] = out[n + 1][0] if n + 1 < len(out) else dur_ms + 300
    for o in out:
        assert o[1] > o[0], ('쪽 시간 0 이하', ko, out)
    return [tuple(o) for o in out]


def main():
    ui = ui_tsv(); vo, tim = voice_tsv()
    words = {int(k): v for k, v in json.load(open(os.path.join(ROOT, 'work', 'voice', 'asr_words.json'), encoding='utf-8')).items()}
    dur = {}
    for ln in open(os.path.join(ROOT, 'work', 'voice', 'asr.tsv'), encoding='utf-8').read().splitlines()[1:]:
        a = ln.split('\t'); dur[int(a[0])] = int(float(a[1]) * 1000)
    cs = kcode.charset(list(ui.values()) + [k for _, _, k in vo.values()])
    enc = kcode.encoder(cs)
    subs = {}
    for v, (src, en, ko) in vo.items():
        ks, etxt = knots_remaster(tim[v], dur[v]) if v in tim else knots_words(words.get(v, []), dur[v])
        subs[v] = pages_of(ko, ks, etxt, dur[v])
    mod, L, rel = module.build(subs, enc)
    disc = os.path.join(ROOT, 'work', 'disc0')
    big = open(os.path.join(disc, 'BIGFILE.DAT'), 'rb').read()
    E = {e[0]: e for e in bighash.entries(big)}
    h, sz, off, ck = E[LOCALS]
    loc = locals_build.build(big[off:off + sz], ui, enc, mod)
    big2 = bigfile.build(big, {LOCALS: loc})
    tex = open(os.path.join(disc, 'TEXTURES.VQ'), 'rb').read()
    assert len(tex) == PAGE0 * 0x4800
    pages, where = krfont.pages(cs)
    tex2 = tex + b''.join(pages)
    exe2, _ = build_exe.patch(open(os.path.join(disc, '1ST_READ.BIN'), 'rb').read())
    od = os.path.join(ROOT, 'work', 'build'); os.makedirs(od, exist_ok=True)
    for nm, b in (('1ST_READ.BIN', exe2), ('BIGFILE.DAT', big2), ('TEXTURES.VQ', tex2)):
        open(os.path.join(od, nm), 'wb').write(b)
        print('%-13s %10d B  md5 %s' % (nm, len(b), hashlib.md5(b).hexdigest()))
    print('한글 %d자 · 글자 장 %d · locals %d → %d B · 모듈 %d B · 자막 %d개' % (len(cs), len(pages), sz, len(loc), len(mod), len(subs)))
    with open(os.path.join(od, 'subs_preview.tsv'), 'w', encoding='utf-8') as f:
        for v in sorted(subs):
            for st, en, p in subs[v]: f.write('%d\t%d\t%d\t%s\n' % (v, st, en, ' / '.join(p)))


if __name__ == '__main__':
    main()
