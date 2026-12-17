# -*- coding: utf-8 -*-
r"""한글 모듈(2026-12-13) — locals.pc 끝에 실려 힙에 올라감(위치 독립: 재배치 표). docs §9·§10.
머리: [0] 'SRKM' · [4] 재배치 표 오프셋 · [8] init(부팅 고리가 부름) · [12..] 코드.
init: 기준 주소 = mova 실주소 − 그 라벨 오프셋 → 재배치(한 번만) → 게임 리터럴을 모듈 함수로 돌림:
  폭 0x8C077100 (리터럴 0x8C0774E8·0x8C077810) → kw_width: 앞 바이트(0xE0~0xFF) 12, 뒤 바이트(0x80~0xDF) 0
  칸 그리기 0x8C076C20 (리터럴 0x8C077630) → kw_entry: 앞 바이트면 다음 칸과 합쳐 한글 그림, 뒤 바이트(앞 칸이 앞 바이트)면 건너뜀
  비우기 0x8C0775C0 (리터럴 10곳) → kw_flush: 음성 채널 상태 3 이면 자막 줄 추가 → 원래 비우기
한글 글자 k → 장 1426+k//100, 칸 열 (k%100)%10 × KCELL_U · 행 //10 × KCELL_V (표 단위), 그림 KGLYPH_W×KGLYPH_H(표 단위).
  ★표 단위 → 텍셀 = 가로 ×1.25, 세로 ×2 (정점 변환 0x8C1264E0 을 흉내 실행해 확정 2026-12-13: «A» 표 11×12 → 13.75×23 텍셀).
   화면(640×480) 픽셀도 표 단위 ×1.25·×2 → 텍셀 1개 ≈ 화면 1픽셀. 앞서 «×2·×2» 짐작으로 칸이 어긋나 실기 글자 깨짐(두 번).
  그릴 때 조각 표 리터럴 0x8C076F3C·텍스처 번호 리터럴 0x8C1267F2 를 잠깐 바꿔 조각 그리기 0x8C076D60(0,x,y).
  장이 아직 안 올라와 있으면(상주 목록 0x8C1BEB1C·개수 0x8C1C13BC) 적재 0x8C1278E0(장)만 부르고 이번엔 안 그림(가짜 머리 캐시 방지).
자막 시계 = TMU2(TCNT2 0xFFD80024 내려감, TCR2 0xFFD80028 분주) — 틱/ms 표 12500·3125·781·195·49. ★게임은 TMU2 를 안 켠다 → sub_update 가 꺼져 있으면 켬(12-13 실기 «첫 쪽만 남음»).
자막 자료(파이썬이 만듦): 색인 479 × u32(모듈 기준 오프셋, 0 = 없음) → {u32 쪽 수, 쪽 × {시작 ms, 끝 ms, 줄 수, 줄 오프셋 ×2}}, 줄 = 부호화 문자열 NUL."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import sh4asm

FLUSH_LITS = [0x8C06D4F4, 0x8C06D518, 0x8C06D560, 0x8C07B788, 0x8C08622C, 0x8C08A74C, 0x8C08A97C, 0x8C0BBECC, 0x8C0BC53C, 0x8C1293DC]
WIDTH_LITS = [0x8C0774E8, 0x8C077810]
ENTRY_LITS = [0x8C077630]
ORIG = dict(WIDTH=0x8C077100, ENTRY=0x8C076C20, FLUSH=0x8C0775C0)
NVOICE = 479
PAGE0 = 1426            # TEXTURES.VQ 한글 첫 장
SUB_Y = 219             # 한 줄 자막 y(글꼴 좌표 ×2 = 화면) — 12-17 하스피 «아래 빈 공간으로»: 아래 검은 띠 210~240(화면 420~480) 가운데. 예전 186(마지막 줄)
SUB_UP = 7              # 줄이 늘 때 첫 줄을 올리는 양: 첫 줄 = SUB_Y − (줄수−1)·7 → 두 줄 212·225(글자 높이 12)
LINE_H = 13
KCELL_U, KCELL_V = 20, 12      # 칸 간격(표 단위) = 텍셀 25×24
KGLYPH_W, KGLYPH_H = 16, 12    # 그림(표 단위) = 텍셀 20×23
KADV = 16                      # 한글 글자 폭(표 단위)

ASM = r'''
.long 0x4D4B5253
.long 0
init:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mova V_base,r0           ; &V_base (PC 상대 — 재배치와 무관)
  mov r0,r1
  mov.l #VBASE_OFF,r2       ; 숫자 상수(라벨 아님 → 재배치 안 됨)
  sub r2,r0
  mov r0,r8                 ; r8 = 기준
  mov.l @r1,r2
  cmp/eq r8,r2
  bt init_lits              ; 이미 재배치함
  mov.l r8,@r1
  mov.l @(4,r8),r9          ; 재배치 표 오프셋
  add r8,r9
  mov.l @r9+,r10            ; 개수
init_rel:
  tst r10,r10
  bt init_lits
  mov.l @r9+,r1
  add r8,r1
  mov.l @r1,r2
  add r8,r2
  mov.l r2,@r1
  bra init_rel
  add #-1,r10
init_lits:
  mov.l #kw_width,r2
  mov.l #0x8C0774E8,r1
  mov.l r2,@r1
  mov.l #0x8C077810,r1
  mov.l r2,@r1
  mov.l #kw_entry,r2
  mov.l #0x8C077630,r1
  mov.l r2,@r1
  mov.l #kw_flush,r2
  mov.l #flush_lits,r1
  mov #10,r10
init_fl:
  mov.l @r1+,r3
  mov.l r2,@r3
  dt r10
  bf init_fl
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  nop
.pool

; ---------- 폭: r4 글자, r5 기본 → r0
kw_width:
  extu.b r4,r0
  mov.l #0xE0,r1
  cmp/hs r1,r0
  bt kww_lead
  mov.l #0x80,r1
  cmp/hs r1,r0
  bt kww_trail
  mov.l #0x8C077100,r0
  jmp @r0
  nop
kww_lead:
  rts
  mov #KADV,r0
kww_trail:
  rts
  mov #0,r0
.pool

; ---------- 칸 그리기: r4 = 칸(6 B)
kw_entry:
  mov.b @(4,r4),r0
  extu.b r0,r0
  mov.l #0xE0,r1
  cmp/hs r1,r0
  bt kwe_kr
  mov.l #0x80,r1
  cmp/hs r1,r0
  bf kwe_orig
  mov.l #0x8C1CA894,r1      ; 뒤 바이트: 앞 칸이 앞 바이트면 건너뜀
  cmp/hi r1,r4
  bf kwe_orig
  mov r4,r1
  add #-2,r1
  mov.b @r1,r0
  extu.b r0,r0
  mov.l #0xE0,r1
  cmp/hs r1,r0
  bf kwe_orig
  rts
  nop
kwe_orig:
  mov.l #0x8C076C20,r0
  jmp @r0
  nop
kwe_kr:
  sts.l pr,@-r15
  mov.l #0xE0,r1
  sub r1,r0                 ; r0 = 앞 − 0xE0
  mov #96,r1
  mul.l r1,r0
  sts macl,r2
  mov.b @(10,r4),r0         ; 다음 칸 글자 = 뒤 바이트
  extu.b r0,r0
  add #-128,r0
  add r0,r2                 ; r2 = k
  mov.b @(5,r4),r0          ; 색
  mov.l #0x8C1CD8B1,r1
  mov.b r0,@r1
  mov.w @(0,r4),r0
  mov r0,r5                 ; x
  mov.w @(2,r4),r0
  mov r0,r6                 ; y
  mov r2,r4
  bsr kr_draw
  nop
  lds.l @r15+,pr
  rts
  nop
.pool

; ---------- 한글 한 글자: r4 = k, r5 = x, r6 = y
kr_draw:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  mov r5,r11
  mov r6,r12
  mov.l #100,r1
  mov.l #1426,r8            ; r8 = 장
krd_pg:
  cmp/hs r1,r4
  bf krd_pg_end
  sub r1,r4
  bra krd_pg
  add #1,r8
krd_pg_end:
  mov #10,r1
  mov #0,r9                 ; 줄
krd_row:
  cmp/hs r1,r4
  bf krd_row_end
  sub r1,r4
  bra krd_row
  add #1,r9
krd_row_end:
  mov #KCELL_U,r1
  mul.l r1,r4
  sts macl,r4               ; u(표 단위)
  mov #KCELL_V,r1
  mul.l r1,r9
  sts macl,r9               ; v(표 단위)
  ; 상주 확인
  mov.l #0x8C1C13BC,r1
  mov.l @r1,r2
  mov.l #0x8C1BEB3C,r3      ; 목록 + 32(장 번호 칸)
krd_res:
  tst r2,r2
  bt krd_load
  mov.l @r3,r0
  cmp/eq r8,r0
  bt krd_ok
  add #40,r3
  bra krd_res
  add #-1,r2
krd_load:
  mov.l #0x8C1278E0,r0
  jsr @r0
  mov r8,r4
  bra krd_ret
  nop
krd_ok:
  mov.l #V_tbl,r13
  mov r4,r0
  mov.w r0,@(0,r13)
  mov r9,r0
  mov.w r0,@(2,r13)
  mov #KGLYPH_W,r0
  mov.w r0,@(4,r13)
  mov #KGLYPH_H,r0
  mov.w r0,@(6,r13)
  mov.l #0x8C076F3C,r1
  mov.l @r1,r9              ; 원래 조각 표
  mov.l r13,@r1
  mov.l #0x8C1267F2,r1
  mov.w @r1,r10             ; 원래 텍스처 번호
  mov.l #0x2000,r0
  or r8,r0
  mov.w r0,@r1
  mov #0,r4
  mov r11,r5
  mov.l #0x8C076D60,r0
  jsr @r0
  mov r12,r6
  mov.l #0x8C076F3C,r1
  mov.l r9,@r1
  mov.l #0x8C1267F2,r1
  mov.w r10,@r1
krd_ret:
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  nop
.pool

; ---------- 비우기 앞: 자막
kw_flush:
  sts.l pr,@-r15
  bsr sub_update
  nop
  ; 12-17: 레터박스 검은 띠 = 불투명 사각형 z 100000, 글자 z 리터럴 0x8C126740 = 50000 → 띠 안 자막이 가려짐.
  ;        음성 자막 중에만 z 를 150000 으로 올려 비우고 되돌린다.
  mov.l #V_act,r1
  mov.l @r1,r0
  tst r0,r0
  bf kwf_sub
  lds.l @r15+,pr
  mov.l #0x8C0775C0,r0
  jmp @r0
  nop
kwf_sub:
  mov.l #0x8C126740,r1
  mov.l @r1,r0
  mov.l r0,@-r15
  mov.l #0x48127C00,r0      ; 150000.0
  mov.l r0,@r1
  mov.l #0x8C0775C0,r0
  jsr @r0
  nop
  mov.l @r15+,r0
  mov.l #0x8C126740,r1
  mov.l r0,@r1
  lds.l @r15+,pr
  rts
  nop

sub_update:
  sts.l pr,@-r15
  mov.l r8,@-r15
  mov.l r9,@-r15
  mov.l r10,@-r15
  mov.l r11,@-r15
  mov.l r12,@-r15
  mov.l r13,@-r15
  mov.l r14,@-r15
  mov.l #V_act,r14          ; r14 = 변수 묶음(act, id, t0)
  ; TMU2 가 꺼져 있으면 켠다(게임은 TMU2 를 안 씀 — 실기 스테이트 t0 = 0xFFFFFFFF 로 멈춤 확인 2026-12-13)
  mov.l #0xFFD80004,r1      ; TSTR
  mov.b @r1,r0
  tst #4,r0
  bf su_tmr_ok
  mov #0,r3
  mov.l #0xFFD80028,r2      ; TCR2 = 0 (P/4, 인터럽트 없음)
  mov.w r3,@r2
  mov #-1,r3
  mov.l #0xFFD80020,r2      ; TCOR2 = 0xFFFFFFFF
  mov.l r3,@r2
  mov.l #0xFFD80024,r2      ; TCNT2 = 0xFFFFFFFF
  mov.l r3,@r2
  or #4,r0
  mov.b r0,@r1              ; TSTR |= 4 (시작)
su_tmr_ok:
  mov.l #0x8C159A28,r1      ; 채널 + 0x50 = 상태
  mov.l @r1,r0
  cmp/eq #3,r0
  bt su_play
  mov #0,r0
  bra su_ret
  mov.l r0,@r14
su_play:
  mov.l @(4,r1),r8          ; +0x54 음성 번호
  mov.l #0xFFD80024,r1
  mov.l @r1,r9              ; 지금 TCNT2
  mov.l @r14,r0
  tst r0,r0
  bt su_new
  mov.l @(4,r14),r0
  cmp/eq r8,r0
  bt su_go
su_new:
  mov #1,r0
  mov.l r0,@r14
  mov.l r8,@(4,r14)
  mov.l r9,@(8,r14)
su_go:
  mov.l @(8,r14),r10
  sub r9,r10                ; r10 = 지난 틱
  mov.l #0xFFD80028,r1
  mov.w @r1,r0
  and #7,r0
  shll2 r0
  mov.l #V_tpm,r1
  mov.l @(r0,r1),r11        ; 틱/ms
  mov.l #479,r1
  cmp/hs r1,r8
  bt su_ret
  mov r8,r0
  shll2 r0
  mov.l #T_idx,r1
  mov.l @(r0,r1),r12
  tst r12,r12
  bt su_ret
  mov.l #V_base,r1
  mov.l @r1,r1
  add r1,r12                ; 항목 주소
  mov.l @r12+,r13           ; 쪽 수
su_page:
  tst r13,r13
  bt su_ret
  mov.l @r12,r0             ; 시작 ms
  mul.l r11,r0
  sts macl,r0
  cmp/hs r0,r10
  bf su_next
  mov.l @(4,r12),r0         ; 끝 ms
  mul.l r11,r0
  sts macl,r0
  cmp/hs r0,r10
  bf su_show
su_next:
  add #20,r12
  bra su_page
  add #-1,r13
su_show:
  ; 색 0 으로(저장·복원)
  mov.l #0x8C1CD8B0,r1
  mov.b @r1,r0
  mov.l r0,@-r15
  mov #0,r0
  mov.b r0,@r1
  mov.l @(8,r12),r9         ; 줄 수
  mov.l #SUB_Y_ADJ,r10      ; 첫 줄 y = SUB_Y − (줄수−1)·SUB_UP (띠 가운데)
  mov r9,r0
  add #-1,r0
  mov #SUB_UP_N,r1
  mul.l r1,r0
  sts macl,r0
  sub r0,r10
  add #12,r12               ; 줄 오프셋 칸
su_line:
  tst r9,r9
  bt su_done
  mov.l @r12+,r8
  mov.l #V_base,r1
  mov.l @r1,r1
  add r1,r8                 ; 줄 주소
  mov.l #0x8C0774A0,r0
  jsr @r0
  mov r8,r4
  shar r0
  mov.l #256,r4
  sub r0,r4
  mov r10,r5
  mov.l #0x8C077640,r0
  jsr @r0
  nop
  mov.l #0x8C077700,r0
  jsr @r0
  mov r8,r4
  add #13,r10
  bra su_line
  add #-1,r9
su_done:
  mov.l @r15+,r0
  mov.l #0x8C1CD8B0,r1
  mov.b r0,@r1
su_ret:
  mov.l @r15+,r14
  mov.l @r15+,r13
  mov.l @r15+,r12
  mov.l @r15+,r11
  mov.l @r15+,r10
  mov.l @r15+,r9
  mov.l @r15+,r8
  lds.l @r15+,pr
  rts
  nop
.pool

.align
V_base:
.long 0
V_act:
.long 0
.long 0
.long 0
V_tbl:
.long 0
.long 0
V_tpm:
.long 12500
.long 3125
.long 781
.long 195
.long 49
.long 49
.long 49
.long 49
flush_lits:
FLUSH_LIST
T_idx:
'''


def assemble(base):
    src = ASM.replace('FLUSH_LIST', '\n'.join('.long 0x%08X' % a for a in FLUSH_LITS))
    src = src.replace('#SUB_Y_ADJ', '#%d' % SUB_Y).replace('#SUB_UP_N', '#%d' % SUB_UP)
    for k, v in (('KCELL_U', KCELL_U), ('KCELL_V', KCELL_V), ('KGLYPH_W', KGLYPH_W), ('KGLYPH_H', KGLYPH_H), ('KADV', KADV)):
        src = src.replace('#' + k + ',', '#%d,' % v)
    off = 0
    for _ in range(3):                                  # V_base 오프셋을 숫자로 박아 넣고 다시(길이 불변까지)
        b = sh4asm.assemble(src.replace('#VBASE_OFF', '#0x%X' % off), base)
        n = sh4asm.LABELS['V_base'] - base
        if n == off: break
        off = n
    assert n == off
    return b, dict(sh4asm.LABELS)


def build(subs, encode):
    """subs = {음성 번호: [(시작 ms, 끝 ms, [줄 문자열…]), …]}, encode = 문자열 → bytes. → 모듈 바이트"""
    b0, L0 = assemble(0)
    b1, L1 = assemble(0x10000)
    assert len(b0) == len(b1)
    rel = [o for o in range(0, len(b0), 4) if struct.unpack_from('<I', b0, o)[0] != struct.unpack_from('<I', b1, o)[0]]
    for o in rel:
        assert struct.unpack_from('<I', b1, o)[0] - struct.unpack_from('<I', b0, o)[0] == 0x10000, hex(o)
    assert L0['T_idx'] == len(b0), ('색인 표는 맨 끝', hex(L0['T_idx']), hex(len(b0)))
    sh4asm.verify(b1, 0x10000)                 # 마지막 어셈블(기준 0x10000) 목록으로 capstone 대조
    mod = bytearray(b0)
    assert len(mod) % 4 == 0
    idx_off = len(mod); mod += bytes(4 * NVOICE)
    for vid in sorted(subs):
        pages = subs[vid]
        ent = len(mod); struct.pack_into('<I', mod, idx_off + 4 * vid, ent)
        mod += struct.pack('<I', len(pages))
        slots = []
        for st, en, lines in pages:
            assert 1 <= len(lines) <= 2
            slots.append(len(mod) + 12)
            mod += struct.pack('<5I', st, en, len(lines), 0, 0)
        for s, (st, en, lines) in zip(slots, pages):
            for k, ln in enumerate(lines):
                struct.pack_into('<I', mod, s + 4 * k, len(mod))
                mod += encode(ln) + b'\0'
            mod += bytes(-len(mod) % 4)
    reloff = len(mod)
    mod += struct.pack('<I', len(rel)) + b''.join(struct.pack('<I', o) for o in rel)
    struct.pack_into('<I', mod, 4, reloff)
    return bytes(mod), L0, rel


if __name__ == '__main__':
    m, L, rel = build({}, lambda s: s.encode())
    print('모듈 %d B · 재배치 %d · 코드 끝 0x%X' % (len(m), len(rel), L['T_idx']))
    for k in ('init', 'kw_width', 'kw_entry', 'kr_draw', 'kw_flush', 'sub_update', 'V_base', 'T_idx'): print(' ', k, hex(L[k]))
