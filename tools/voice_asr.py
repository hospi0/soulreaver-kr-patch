# -*- coding: utf-8 -*-
"""음성 479개 받아쓰기(2026-12-13) — tools/voicedec.py(ADPCM 22050Hz) → faster-whisper large-v3, 낱말 시각 포함.
  C:/claude/utils/whisper-venv/Scripts/python.exe tools/voice_asr.py  → work/voice/asr.tsv · work/voice/asr_words.json"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import numpy as np
import voicedec
from faster_whisper import WhisperModel


def main():
    T = voicedec.table(); f = open(voicedec.DAT, 'rb')
    m = WhisperModel('large-v3', device='cuda', compute_type='float16')
    od = os.path.join(ROOT, 'work', 'voice'); os.makedirs(od, exist_ok=True)
    rows, words = [], {}
    for i, (o, n) in enumerate(T):
        f.seek(o); pcm = voicedec.adpcm(f.read(n)).astype(np.float32) / 32768
        dur = len(pcm) / 22050
        x = np.interp(np.arange(int(len(pcm) * 16000 / 22050)) * 22050 / 16000, np.arange(len(pcm)), pcm).astype(np.float32)
        seg, _ = m.transcribe(x, language='en', beam_size=5, word_timestamps=True, vad_filter=False,
                              initial_prompt='Raziel, Kain, Nosgoth, Elder God, Melchiah, Zephon, Rahab, Dumah, Turel, Ariel, Moebius, the Pillars, Sarafan, vampire, wraith blade.')
        seg = list(seg)
        text = ' '.join(s.text.strip() for s in seg).strip()
        words[i] = [(w.start, w.end, w.word) for s in seg for w in (s.words or [])]
        rows.append('%d\t%.2f\t%s' % (i, dur, text))
        print(rows[-1], flush=True)
    open(os.path.join(od, 'asr.tsv'), 'w', encoding='utf-8').write('id\tsec\ten\n' + '\n'.join(rows) + '\n')
    json.dump(words, open(os.path.join(od, 'asr_words.json'), 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
