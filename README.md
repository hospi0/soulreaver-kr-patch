# 레거시 오브 케인: 소울 리버 (드림캐스트 북미판) 한글 패치

Legacy of Kain: Soul Reaver (USA) 드림캐스트판의 시험 단계(v0.9) 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

- 적용 대상: Legacy of Kain - Soul Reaver (USA) 의 트랙 3·트랙 5 (트랙 1·2·4·cue 는 원본 그대로)

## 바뀌는 것

- 메뉴·일시 정지·옵션·메모리 카드 안내·튜토리얼 안내판 (`locals.pc` 문구 + 한글 2바이트 부호)
- 한글 글자 장 (TEXTURES.VQ 끝에 VQ 256×256 장 추가, 글자 그리기 함수에 훅)
- 음성 대사 자막 (음성 채널 상태를 보고 글자 비우기 함수 입구에서 자막 줄 추가)
- 동영상 대사 자막 (Sofdec 동영상 재인코딩)

## 폴더

- `tools/` — 디스크·BIGFILE 분해, 한글 글꼴 장(`krfont.py`), 훅 모듈(`module.py`), 문구 파일(`locals_build.py`),
  빌드(`build.py`), 디스크 빌드(`discbuild.py`), 동영상 자막(`moviesub.py`), 흉내 검산(`sremu.py`), 배포 묶음(`make_dist.py`)
- `docs/` — 조사·작업 기록

원본 게임 데이터(ROM·그림·음성·영상)는 들어 있지 않습니다.
