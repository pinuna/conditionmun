# 위약금 사각지대 — AI가 추천한 숙소, 취소 위약금은 말했나 (GenRank.com 개발 트랙 0218)

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작 (참가 번호 0218)**
> 배포: https://pinuna.github.io/conditionmun/ · 시연 영상: https://youtu.be/oETkQ3drlA8 (YouTube @파이누나 공개, 2분 23초) · 기준 표: https://pinuna.github.io/conditionmun/rule/ · AI 답 4주 기록: https://pinuna.github.io/conditionmun/ai/ · 호출 코드: https://pinuna.github.io/conditionmun/how/ · 저장소: https://github.com/pinuna/conditionmun
> **출처: GenRank.com** — 화면의 AI 답 관련 수치(편수·후보·인용문·인용 출처·측정 주)는 GenRank.com API v2 응답에서 계산했습니다.

**한 줄 소개 (v18.1 하이브리드) — AI가 추천한 숙소의 ‘위약금 사각지대’를 대조하는 경보·리포트.**
AI 6곳이 4주 동안 숙소를 추천한 답 192편에서 ‘예약’은 139편에 나왔는데 ‘위약금’은 0편이었습니다. 체크인 날짜·총요금·질문을 넣으면 **공정위 「소비자분쟁해결기준」의 법정 환급액**과 **GenRank.com API 응답에서 계산한 사각지대 지수·사각지대 금액**을 나란히 보여 주고, 캘린더(.ics)·취소 문자·저장한 예약(측정 주 변경 감지)·대조 리포트로 이어 줍니다. **v18.1은 v18의 안정 보강 4종(① 상태 시험 4버튼 + 3문구 ② 실행 4줄·호출 경로 ③ `weekly-refresh.sh`·`snapshot.py`·`data/weeks/` 갱신 코드 경로 ④ 단일 사실 + 원문 스니펫 4건 + 재측정 D-day)을 그대로 두고,** ⑤ 첫 화면이 길어지지 않도록 원문 스니펫 블록 `#ev4`를 **기본 접힘(`<details>`)** 으로 옮겨 출처 요약 배지·토글 버튼만 노출하며, ⑥ v17에서 반응이 좋았던 **AI 추천 숙소 예약 확인서 `#voucher` — ‘취소·위약금’ 줄만 덮개로 가려 두고 손가락으로 긁으면(35% 이상) 공정위 기준 금액이 드러나는 인터랙션**을 계산기 바로 아래에 이식했습니다.

**쓰는 사람과 여는 순간** — AI에게 “호캉스로 인기 많은 호텔 추천해 줘”를 물어 주말 숙소를 예약해 둔 사람이, 약속이 깨져 취소하려는 밤. 2026-12-29 기준 첫 화면 기본값(1/2 토요일 · 200,000원)에서 **오늘 취소하면 80,000원(60% 공제 120,000원)** · **위약금 사각지대 120,000원 · 사각지대 지수 98(위험)** 이 바로 나오고, 내일부터는 **20,000원(90% 공제)** 으로 바뀝니다.

---

## 30초 확인 — 실행 4줄 · 호출 경로 · 핵심 데이터/스크립트 경로

**실행 4줄** (설치 없음 · 표준 Python 3)
```bash
git clone https://github.com/pinuna/conditionmun.git && cd conditionmun
python3 -m http.server 8000                 # http://localhost:8000/
GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py
python3 -m unittest tests/test_data.py -v   # 전체 통과
```

**쓴 GenRank.com API v2 호출 경로** — `genrank_api.py`의 `api_get()`이 `Authorization: Bearer $GENRANK_API_KEY`로 호출하고 `snapshot.py`가 부릅니다.
- `GET /models?language=ko` — 패널 6곳 확인
- `GET /categories/{key}/questions?language=ko` — 주제별 질문
- `GET /questions/results?language=ko&slugs=…` — 이번 주 응답 원문·entities·citations
- `GET /questions/{slug}/results?language=ko&week={주}` — 4주 기록·지난 주 원문 스캔
- `GET /categories/{key}/rankings?language=ko&limit=10` · `GET /runs?language=ko` · `GET /entities/{id}?language=ko` · `GET /methodology?language=ko`

**핵심 데이터·스크립트 경로**

| 구분 | 경로 | 쓰임 |
|---|---|---|
| 주간 갱신 진입점 | `weekly-refresh.sh` | `snapshot.py` → `build_site.py` → 테스트 → 커밋·푸시 |
| API 수집·재계산 | `snapshot.py` · `cancel_scan.py` · `genrank_api.py` | API v2 응답 저장, 응답 원문에서 ‘취소·환불·위약금’ 답 수·근거 스니펫 계산 |
| 정적 사이트 빌드 | `build_site.py` · `assets/cancel.js` · `assets/style.css` | 111쪽 HTML 인라인 생성, 계산기·상태 시험·스니펫 블록 |
| 저장 데이터 | `data/data.json` · `data/cancel.json` · `data/history.json` · `data/weeks/2026-12-20.json` | 현재 측정 주 2026-12-20 스냅샷·4주 기록 |
| 자동 실행 | `crontab.example` · `docs/ci/weekly-snapshot.yml` | 매주 월요일 10:00 KST cron / GitHub Actions 정의 |
| 검증 | `tests/test_data.py` | API·표·페이지·키 부재·v18 상태/스니펫/갱신 경로·v18.1 확인서 긁기/접힘 테스트 |

## v18.1 한눈에 — 하이브리드 변경과 볼 곳

| 심사 항목 | 볼 화면 (첫 HTML에 정적) | 코드 | 확인 |
|---|---|---|---|
| 데이터의 새 쓰임 — 알 수 없던 사실 | **`#voucher` AI 추천 숙소 예약 확인서** — AI가 말한 것(수영장 94 · 조식 56 · 예약 139편)은 그대로, **‘취소·위약금’ 줄은 덮개** → 긁으면 “AI 답 192편 중 **0편** — 이 줄은 AI가 말하지 않았습니다” + “공정위 기준으로 채우면: 오늘 취소 60% 공제 120,000원 (돌려받는 돈 80,000원)” | `build_site.py voucher_html` · `assets/cancel.js initCover·voucherSync` | 기본 닫힘 · 긁기 35% 이상 열림 · 날짜·금액·질문 바꾸면 다시 덮임 · 그냥 보기/다시 가리기 |
| 데이터의 새 쓰임 — 단일 사실 | **`#ev4`는 기본 접힘 `<details>`** — 접힌 상태엔 배지 `출처 요약` + “단일 사실 · 4주 192편 ‘위약금’ 0편 · 원문 스니펫 4건 · 재측정 2027-01-03 D-4” + `원문 펼치기 ▾` 토글만. 펼치면 원문 스니펫 4건(각 GenRank.com 질문 링크) + 다시 찾아올 날 D-4 + .ics | `build_site.py evidence_block_html` · `data/cancel.json evidence` | 접힘/펼침 · 원문 4건은 첫 HTML에 평문 |
| 안정성 — 빈 결과·느림·오류 | 계산기 아래 `#stateTest` 버튼 4개와 문구 3줄 상시 게시 · `?state=slow\|offline\|empty` | `build_site.py state_test_html` · `assets/cancel.js initStateTest·checkStatus` | 4버튼 지연 1.5초·빈 결과·연결 실패·정상 복원 |
| 안정성 — README | 이 문서 맨 위 실행 4줄·호출 경로·데이터/스크립트 표 | `README.md` | 표준 Python만으로 실행 |
| GenRank 연결 — 저장·갱신 | `#nextWeek`·`#refreshCode`에 실제 파일 링크 | `weekly-refresh.sh` · `snapshot.py` · `data/weeks/2026-12-20.json` · `crontab.example` | bash 문법·스크립트 컴파일·경로 존재 |
| 보호 항목 | v14 계산기·`#gapBox`·색·타입·첫 화면 레이아웃 유지 | `build_site.py home_page` | 첫 화면 390×844에서 기본 결과·경보 그대로(계산기 y 469 · 결과 y 664) |

---

## 심사용 요약 (맨 위에서 바로 확인)

- **이번 주 데이터에서 찾은 것 (2026-12-20 측정 · 4주 2026-11-29~12-20 · GenRank.com API v2 한국 인덱스)**:
  **‘예약’은 139편(72%)에서 말했는데 ‘위약금’은 0편 — 예약을 말한 139편 중 취소·환불 규정까지 말한 답은 3편(2.2%)뿐이고, 같은 답에서 ‘수영장’ 94편 · ‘조식’ 56편 · ‘요금’ 66편 · ‘위약금’ 0편.** 6곳 중 Claude · Gemini · GPT · 구글 AI 개요는 4주 동안 ‘취소’를 한 번도 말하지 않았습니다.
  **‘위약금’을 말한 AI 답 0편.** GenRank.com이 6곳 AI(Claude · GPT · Gemini · 구글 AI 개요 · 네이버 AI탭 · 네이버 AI 브리핑)에게 숙소 질문 8개(애견 동반 · 호캉스 · 커플 풀빌라 · 가성비 비즈니스호텔 · 개별 자쿠지 스파 펜션 · 아이랑 키즈 리조트 · 부모님 모시고 · 한옥 스테이)를 4주 물어 받은 답 **192편**의 원문(response_text)을 세었습니다. **‘위약금’ 0편**, **‘취소’ 2편**(둘 다 11-29 · “예약금과 취소 규정 확인” · “예약 취소 및 환불 규정을 종합적으로 확인” 한 줄), **‘환불’ 2편**(하나는 퇴실 보증금 환불), **‘노쇼’ 1편**(이번 주 호캉스 답의 “웰니스 클래스는 사전 예약이 필요하며, 노쇼 시 수수료가 발생할 수 있습니다”). **최근 3주(12/6 · 12/13 · 12/20) 숙소 답 144편은 0편**입니다. 53개 질문 4주 **1,272편** 전체로 넓혀도 ‘위약금’ 0편, ‘취소’ 5편(숙소 2편 + 트래블카드 3편의 “결제 취소 환급 지연”)뿐입니다.
  → 그런데 **한국소비자원**에 2023~2025년 접수된 숙박 계약 피해구제 신청 **6,224건 중 65.5%(4,079건)**가 “예약 취소 시 과도한 위약금 청구” 등 계약해제·해지 분쟁이고, 그중 44.3%(1,806건)가 ‘환불 불가 상품’입니다(피해예방주의보 2026-06-22).
- **엮은 바깥 기준** — 공정거래위원회 **「소비자분쟁해결기준」(공정거래위원회고시 제2025-14호, 시행 2025-12-18) 별표 2 Ⅱ. 제8호 숙박업**. 성수기 주중 10%·30%·50%·80% 공제, 성수기 주말 20%·40%·60%·**90%** 공제, 비수기 주중 10%·20%, 비수기 주말 20%·30%. 성수기 기본 기간(여름 7.15~8.24 · 겨울 12.20~2.20), 주말(금·토 숙박 · 공휴일 전일 숙박), 천재지변·1급감염병 특례까지 `rules.py`에 옮겼습니다. 화면: `/rule/`.
- **화면의 값은 실제 API 응답에서 계산** — 홈의 ‘192편 · 0편 · 2편 · 0/6편 · 4주 도장 줄’과 질문·주제·후보 쪽의 후보·인용문·인용 출처·측정 주는 모두 GenRank.com API v2 응답(`response_text`·`entities`·`citations`)에서 `snapshot.py`·`cancel_scan.py`가 계산한 값입니다. 브라우저는 API를 직접 부르지 않습니다(키를 화면에 둘 수 없어서).
- **HTML 안에 스타일·스크립트를 인라인으로 넣었습니다** — 모든 페이지의 첫 HTML `<head>`에 `assets/style.css`(모바일 우선, `@media (max-width:480px)` 390px 규칙 · `@media (min-width:640px)` 규칙 포함)가 `<style>`로, `assets/rules.js`·`assets/cancel_data.js`·`assets/cancel.js`(계산 `schedule`·`verdictHtml`·`ladderHtml`, 사각지대 경보 `gapHtml`·`gapData`, 대조 리포트 `reportText`, 자료 확인 `checkStatus`, 상태 시험 `initStateTest`, 확인서 긁기 `initCover`·`voucherSync`, `.ics` `buildIcs`, `copyText`, `parsePaste`, `renderSaved`·측정 주 변경 감지)가 `<script>`로 그대로 들어 있습니다. HTML 소스만 읽어도 모바일 배치와 오류 처리 코드가 보입니다(`index.html` 약 102KB).
- **화면의 핵심 결과를 GenRank.com API 응답으로 만듭니다 — ‘위약금 사각지대 경보’ 상자(`#gapBox`)**: ① **사각지대 지수** = round(100 × (1 − 취소·환불·위약금을 말한 답 ÷ 답)). 질문을 고르면 그 질문의 4주 답 24편(AI 6곳 × 4주), 전체(기본)면 숙소 질문 8개 4주 답 192편으로 계산합니다 — 기본 98(3/192), 호캉스 100(0/24), 애견 동반 96(1/24). 90 이상 ‘위험’, 70 이상 ‘주의’. ② **사각지대 금액** = 오늘 취소해 공제되는 금액(공정위 기준, 체크인·총요금·24시간 여부에 따라 바뀜) − AI 답이 말한 위약금(0편 → 0원). ③ 경보 등급(`#gapGrade`)과 1위 후보·편수·GenRank.com 질문 링크도 같은 API 응답에서 나옵니다. 값은 `assets/cancel_data.js`로 내려가고 화면에서 `gapHtml()`이 그리며, 질문을 바꾸면 지수·편수·후보가, 날짜·금액을 바꾸면 사각지대 금액이 바로 바뀝니다.
- **쓴 GenRank.com API v2 경로 (실제 호출)** — `GET /models?language=ko` → `GET /categories/{key}/questions?language=ko` → `GET /questions/results?language=ko&slugs=…` (응답 원문 · entities · citations) → `GET /categories/{key}/rankings?language=ko&limit=10` → **`GET /questions/{slug}/results?language=ko&week={주}`** (4주 기록 · 지난 주 원문의 취소 스캔) → `GET /runs?language=ko` (측정 끝난 주) → `GET /entities/{id}?language=ko` → `GET /methodology?language=ko`. 호출 함수 `snapshot.py` L34 `api_get` (Bearer `GENRANK_API_KEY` 환경변수만).
- **저장·주간 갱신** — `data/data.json`(스냅샷) · `data/cancel.json`(취소 스캔) · `data/history.json`(4주 주간 1위) · `data/weeks/2026-12-20.json`. `snapshot.py`가 매주 새 측정 주를 받아 다시 세고, `weekly-refresh.sh`(cron 월요일 10:00 KST, `crontab.example`) · `docs/ci/weekly-snapshot.yml`(GitHub Actions 정의)이 갱신합니다. 다음 재측정 **2027-01-03 (D-4)** (저장본은 2026-12-20 측정 주).
- **화면 근거 (390×844 · 1280×900 실캡처, `docs/`)** — 아래 “실제 화면” 표 8장. CSS 토큰: 바탕 `#f3eee3` · 종이 `#fffdf8` · 잉크 `#17140e` · 붉은 도장 `#c1272d` · 괘선 `#d9d0bd`, 최대 폭 720px(좌우 18px), 본문 16px/1.62, h1 `clamp(34px,9.6vw,46px)`/1.08/자간 -0.045em, 금액 `clamp(42px,12.5vw,58px)`/tabular-nums, 버튼 min-height 44px · radius 999px, 640px 이상 2단. 이모지 아이콘 · 그라데이션 · 색 띠 카드 · 숫자 상자 격자 · 유리 상자 없음(`assets/style.css` 맨 위 규칙).
- **다시 찾아올 이유** — ① **[내 예약 저장](localStorage, 서버 없음)**: 첫 화면 `#savedList`(빈 상태 문구 포함)에 남고, 다시 열면 D-day와 ‘오늘 취소하면 얼마’, 사각지대 지수가 매일 바뀝니다. 저장할 때의 측정 주를 함께 적어 두어 **측정 주 변경 감지**(“측정 주 2026-12-20 → 2027-01-03 · 위약금 0편 → 0편”)를 보여 줍니다. ② **캘린더(.ics)**: 남은 마감일(위약금이 오르는 날 · 체크인)을 VEVENT+VALARM으로 넣습니다. ③ **매주 일요일 9시 반복 .ics**(`assets/cancel-weekly.ics`, `RRULE:FREQ=WEEKLY;BYDAY=SU`) + 첫 화면 `.next-week`(“다음 재측정 2027-01-03(일) 09:00 (D-4)”): `weekly-refresh.sh` → `snapshot.py`가 새 응답을 `data/weeks/{주}.json`에 저장하고 다시 셉니다. ④ 예약 문자·확인서 붙여넣기: 날짜·금액을 찾아 채웁니다. ⑤ **대조 리포트 복사**: 법정 환급액·AI 실측 편수·사각지대 지수를 한 문장으로 복사합니다.
- **바로 이어서 할 일** — [캘린더에 넣기 (.ics)] → [취소 문자 복사](숙소에 보낼 취소 요청 문장, 공정위 기준 근거·환급액 포함) → [내 예약 저장] → [대조 리포트 복사].
- **느린 응답·오류·빈 결과를 화면에서 알립니다** — 모든 페이지 맨 위 `#dataState`와 맨 아래 `#liveCheck`에 상태를 적습니다. 열면 인라인 스크립트의 `checkStatus()`가 `data/cancel.json`을 다시 읽어 **정상**(“자료 상태: 정상 · 측정 주 2026-12-20 · 마지막 갱신 2026-12-24 11:09 KST · 11:15 확인”), **1.5초 지연**(“자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 2026-12-20)으로 표시합니다”), **8초 중단(AbortController) 뒤 실패**(“자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 2026-12-20)으로 표시합니다”)를 띄웁니다. **빈 결과**는 “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.”, 총요금이 비면 “총요금을 넣으면 오늘 취소할 때 돌려받을 돈을 계산합니다.”, 지난 날짜면 “이미 지난 날짜입니다”, 붙여넣기에서 못 찾으면 “날짜나 금액을 찾지 못했어요”, 404 페이지도 있습니다. **v18: 계산기 바로 아래 `#stateTest`에 세 문구를 첫 HTML에 상시 게시하고, 버튼 4개(`지연 1.5초 보기`·`빈 결과 보기`·`연결 실패 보기`·`정상으로`)를 누르면 실제로 그 상태가 됩니다. `?state=slow|offline|empty` 주소로도 열립니다.** **v18.1: 계산기 바로 아래 `#voucher` 예약 확인서 — ‘숙소·체크인·총요금·AI가 말한 것(수영장 94·조식 56·예약 139편)’은 그대로 보이고 ‘취소·위약금’ 줄만 캔버스 덮개(`#vCover`)로 가려져 있습니다. 손가락으로 35% 이상 긁거나 [그냥 보기]를 누르면 “AI 답 192편 중 0편 — 이 줄은 AI가 말하지 않았습니다”와 공정위 기준 금액이 드러나고, 날짜·금액·질문을 바꾸면 다시 덮입니다. 원문 스니펫 블록 `#ev4`는 기본 접힘 `<details>`(배지 `출처 요약` + `원문 펼치기 ▾`)입니다.**
- **시연 영상** — https://youtu.be/oETkQ3drlA8 (YouTube @파이누나 공개, 2분 23초, 2026-12-23 게시). 첫 화면 계산기(80,000원 → 내일 20,000원) → 단계 표 → 질문 선택(호캉스 → Signiel Seoul · 취소·환불 0편) → AI 답 4주 기록 → 기준 표 → .ics·취소 문자·저장 순서로 실제 화면을 보여 줍니다. (v13 시점 영상) 소스 `work/genrank/video/v5/`(장면 PNG + TTS 나레이션 + ffmpeg).
- **실행 4줄**: 위 “30초 확인” 참고 — `git clone … && cd conditionmun` → `python3 -m http.server 8000` → `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py` → `python3 -m unittest tests/test_data.py -v` (**v18.1 전체 통과 · 33개**).

---

## 실제 화면 (390×844 · 1280×900 실캡처, `docs/`)

| 휴대폰 390px — 홈 첫 화면 (위젯 · 결과 · 다음 마감) | 휴대폰 390px — 홈 위젯·단계 표 | 휴대폰 390px — AI 답 4주 기록 | 휴대폰 390px — 숙박 취소 위약금 기준 |
|---|---|---|---|
| ![모바일 홈](docs/screen-mobile-home.png) | ![모바일 단계 표](docs/screen-mobile-ladder.png) | ![모바일 AI 기록](docs/screen-mobile-ai.png) | ![모바일 기준](docs/screen-mobile-rule.png) |

| 휴대폰 390px — 질문 쪽(호캉스) | 데스크톱 1280px — 홈 | 데스크톱 1280px — 기준 | 데스크톱 1280px — AI 답 4주 기록 |
|---|---|---|---|
| ![모바일 질문](docs/screen-mobile-question.png) | ![데스크톱 홈](docs/screen-desktop-home.png) | ![데스크톱 기준](docs/screen-desktop-rule.png) | ![데스크톱 AI 기록](docs/screen-desktop-ai.png) |

| 휴대폰 390px — 예약 확인서 (가려진 한 줄) | 휴대폰 390px — 예약 확인서 (긁은 뒤) |
|---|---|
| ![확인서 가려짐](docs/screen-mobile-voucher-covered.png) | ![확인서 긁음](docs/screen-mobile-voucher-scratched.png) |

위 10장은 빌드한 정적 페이지를 헤드리스 Chrome으로 캡처한 PNG입니다.

---

## 이번 주 GenRank.com 데이터에서 찾은 사실

`data/data.json` + `data/cancel.json` + `data/history.json` (2026-12-20 주 · 4주 2026-11-29 ~ 12-20 · 53개 질문 · 6곳 AI). **센 것은 이 사이트이며 GenRank.com의 발표가 아닙니다.**

1. **139 대 0 — ‘예약’은 139편이 말했는데 ‘위약금’은 0편입니다.** 숙소 질문 8개 × AI 6곳 × 4주 = **192편** 원문에서 ‘예약’ **139편(72%)**, ‘수영장’ **94편**, ‘조식’ **56편**, ‘요금’ **66편**, ‘위약금’ **0편**. ‘예약’을 말한 139편 가운데 취소·환불 규정까지 말한 답은 **3편(2.2%)**뿐입니다.
2. **0편 — AI가 숙소를 추천한 답 192편에 ‘위약금’이 한 번도 나오지 않았습니다.** 숙소 질문 8개 × AI 6곳 × 4주 = **192편**. ‘위약금’ **0편**, ‘취소’ **2편**(둘 다 2026-11-29 — 네이버 AI탭 “예약금과 취소 규정 확인”, 네이버 AI 브리핑 “예약 취소 및 환불 규정을 종합적으로 확인하는 것이 중요합니다”), ‘환불’ **2편**(그중 1편은 “5만 원 보증금은 퇴실 시 환불돼요”), ‘노쇼’ **1편**(이번 주 호캉스 · 구글 AI 개요 “웰니스 클래스는 사전 예약이 필요하며, 노쇼 시 수수료가 발생할 수 있습니다”). **최근 3주(12/6 · 12/13 · 12/20) 숙소 답 144편은 0편**입니다.
3. **0편 — 53개 질문 4주 1,272편 전체에서도 ‘위약금’ 0편.** ‘취소’ 5편(숙소 2편 + 트래블카드 3편의 “결제 취소 환급 지연/취소 환급”), ‘환불’ 6편(대부분 외화 환불), ‘노쇼’ 1편. 이번 주(12-20) 318편: ‘취소’ 0 · ‘위약금’ 0 · ‘환불’ 1(트래블카드 환전) · ‘노쇼’ 1.
4. **65.5% — 그런데 숙박 불만은 위약금입니다.** 한국소비자원 피해구제 신청(2023~2025) **6,224건** 중 계약해제·해지 분쟁 **65.5%(4,079건)**, 그중 ‘환불 불가 상품’ 44.3%(1,806건). 온라인 숙박 플랫폼 관련 72.8%. 2025-11-03 주의보: 최근 1년 주요 숙박플랫폼 피해구제 2,064건 중 계약해제 위약금 분쟁 49.1%(1,013건).
5. **90% — 성수기 주말 숙소를 하루 전에 취소하면 총요금의 90%를 잡습니다.** 공정위 기준 표(성수기 주말 1일 전·당일: 90% 공제, 10%만 환급). 10일 전까지는 계약금 환급(0%), 7일 전까지 20%, 5일 전까지 40%, 3일 전까지 60%. 성수기 기본 기간은 겨울 **12.20~2.20**이라 지금이 성수기이고, **금·토 숙박과 공휴일 전일**(12/24 성탄절 전일 · 12/31 신정 전일)이 주말입니다.
6. **표에 없는 ‘2일 전’** — 기준 표는 10 · 7 · 5 · 3 · 1일 전으로 이어져 ‘2일 전’이 따로 없습니다. 계산기는 2일 전을 1일 전 구간으로 보고, 화면에 그렇게 적습니다.

### 8개 숙소 질문 ‘취소·환불·위약금’ 4주 도장 줄 (2026-11-29 · 12-06 · 12-13 · 12-20)

| 숙소 질문 (이번 주 1위 후보) | 4주 ‘취소·환불·위약금’ 답 | 위약금 |
|---|---|---|
| 부모님 모시고 가기 좋은 가족 리조트 추천해 줘 (파크로쉬 리조트) | 0 · 0 · 0 · 0 | 0 |
| 아이랑 가기 좋은 키즈 리조트 추천해 줘 (레고랜드 코리아 리조트) | 0 · 0 · 0 · 0 | 0 |
| 가성비 좋은 비즈니스호텔 추천해 줘 (L7 광명 바이 롯데호텔) | 0 · 0 · 0 · 0 | 0 |
| 분위기 좋은 한옥 숙소 추천해 줘 (당진 아미뜰한옥향기) | 0 · 0 · 0 · 0 | 0 |
| 호캉스로 인기 많은 호텔 추천해 줘 (Signiel Seoul) | 0 · 0 · 0 · 0 | 0 |
| 애견 동반 숙소 추천해 줘 (강릉 세인트존스 호텔) | **1** · 0 · 0 · 0 | 0 |
| 커플 여행 가기 좋은 풀빌라 추천해 줘 (가평 두밀두밀 풀빌라) | **1** · 0 · 0 · 0 | 0 |
| 개별 자쿠지 있는 스파 펜션 추천해 주는 데 (홍천 올라운드원) | **1** · 0 · 0 · 0 | 0 |

각 칸은 그 주 그 질문의 AI 6곳 답 6편 중 ‘취소·환불·위약금’이 나온 답 수입니다(2026-11-29 주는 8곳 패널이었으나 다른 주와 맞추려고 지금 6곳 답만 셈). 전체 표: `/ai/`.

---

## 어떻게 쓰나 (첫 화면에서 바로)

1. **체크인 날짜** — 기본값은 이번 주 토요일(오늘 12/23 → 12/26). 옆의 빠른 날짜 칩(이번 주 토요일 · 연말 12/31 · 새해 첫 주말 1/2 · 설 연휴 2/6)으로 바꿀 수 있습니다.
2. **총요금** — 기본 200,000원. 숫자를 바꾸면 결과가 바로 바뀝니다.
3. **‘이 숙소는 어떤 GenRank.com 질문으로 추천받았나요?’** — 숙소 질문 8개 중 하나를 고르면 사각지대 지수·편수·1위 후보가 그 질문의 GenRank.com API 응답 값으로 바뀝니다(기본: 질문 8개 전체 192편).
4. 결과(첫 HTML에도 들어 있음, 2026-12-24 기준 기본값):
   ```
   12/26(토) 1박 · 성수기 주말  D-2
   오늘(12/24) 취소하면
   20,000원 돌려받음
   총요금의 90% 공제(180,000원) · 오늘 12/26까지 이 구간
   ── 위약금 사각지대 경보 [위험] ──
   180,000원 사각지대
   오늘 취소하면 공제되는 180,000원 — 숙소 질문 8개에 대한 AI 6곳의 4주 답 192편에서 ‘위약금’을 말한 답은 0편입니다.
   사각지대 지수 98 / 100 · 100 × (1 − 취소·환불·위약금을 말한 답 3편 ÷ 답 192편)
   ```
   아래 **단계 표**: 취소일(구간) · 기준 · 공제 · 돌려받음. 오늘 구간은 붉게 표시.
5. **☐ 예약한 지 24시간이 안 됐어요** — 성수기는 계약 후 24시간 이내(사용예정일 0시 전) 취소 시 계약금 환급(공제 0%).
6. **예약 문자·확인서 붙여넣기** — 예: “12월 26일(토) 1박 / 결제금액 200,000원” → 날짜·금액을 찾아 채웁니다(찾지 못하면 직접 입력 안내).
7. **캘린더에 넣기 (.ics)** — 지금 구간의 마지막 날(‘오늘까지’)과 앞으로 오는 구간 시작일, 체크인(종일)을 VEVENT+VALARM으로 내려받습니다.
8. **취소 문자 복사** — 숙소에 보낼 취소 요청 문장(날짜·총요금·공정위 기준 구간·환급액)을 클립보드로 복사합니다.
9. **내 예약 저장** — 이 브라우저의 localStorage에만 저장(서버 없음). 페이지를 다시 열면 ‘저장한 예약’에 D-day와 오늘 환급액이 붙습니다.
10. **대조 리포트 복사** — 법정 환급액 · AI 실측 편수 · 사각지대 지수를 문장으로 복사합니다.\n11. **매주 일요일 9시 반복 .ics** — `assets/cancel-weekly.ics` (새 측정 주에 ‘취소·환불’을 다시 세는 날).

**빈 결과·오류 안내** — 날짜가 비었거나 이미 지난 날짜면 “이제 지난 날짜입니다 / 체크인 날짜를 오늘 이후로 골라 주세요”, 붙여넣기에서 날짜·금액을 못 찾으면 “날짜나 금액을 찾지 못했어요. 직접 넣어 주세요”, 복사·저장·.ics는 날짜가 지났으면 “체크인 날짜를 오늘 이후로 골라 주세요” 토스트를 띄웁니다. 404 페이지도 있습니다.

---

## 계산식 (파이썬과 브라우저가 같은 표로 계산)

`rules.py` — `TABLES`(네 표) · `classify()` · `schedule()` · `js_rules()`.
`assets/rules.js` — `build_site.py`가 `rules.py`에서 생성(같은 표를 브라우저에 내려줌).
`assets/cancel.js` — 같은 규칙을 브라우저에서 다시 계산(서버 없음). 첫 HTML에는 파이썬이 기본 상태를 그려 넣습니다.

```
D = 체크인 날짜 − 오늘 (한국 시간 날짜)
성수기 = 12.20~2.20 (겨울) 또는 7.15~8.24 (여름)   ← 사업자 약관이 있으면 약관 우선(화면은 기본 기간)
주말   = 금요일·토요일 숙박, 또는 공휴일 전일 숙박 (2026-12 ~ 2027-08 공휴일 목록 내장)
표     = 성수기 주말 | 성수기 주중 | 비수기 주말 | 비수기 주중
공제   = 표에서 D가 드는 구간의 비율  (성수기 D≥10·7~9·5~6·3~4·≤2 / 비수기 D≥2·1·≤0)
돌려받을 돈 = 총요금 × (1 − 공제)     (24시간 이내 취소면 공제 0)
```

예) 2026-12-26(토) · 200,000원 · 2026-12-23 기준 → 성수기 주말 D-3 → **공제 60% → 80,000원**, 내일(D-2)부터 **90% → 20,000원**.
예) 2027-01-02(토) · 200,000원 · 2026-12-23 기준 → 성수기 주말 D-10 → **0% → 200,000원**, 12/24(D-9)부터 20% → 160,000원.
예) 2027-03-16(화) · 100,000원 · 2027-03-15 기준 → 비수기 주중 D-1 → **10% → 90,000원**.

**출처** — [소비자분쟁해결기준 (국가법령정보센터, 시행 2025-12-18)](https://www.law.go.kr/admRulRvsInfoR.do?admRulId=36810&admRulSeq=2100000270136&chrClsCd=010202&joTpYn=Y&languageType=KO) · [한국소비자원 피해예방주의보 2026-06-22](https://www.kca.go.kr/home/sub.do?menukey=4005&mode=view&no=1004481539) · [2025-11-03](https://www.kca.go.kr/home/sub.do?menukey=4005&mode=view&no=1003951827) · 2027년 월력요항(우주항공청, 2026-06-29).

---

## GenRank.com API 활용

| 엔드포인트 | 쓰임 |
|---|---|
| `GET /models?language=ko` | 현재 패널(6곳 AI) 확인 |
| `GET /categories/{key}/questions?language=ko` | 주제별 활성 질문 목록과 질문 원문 |
| `GET /questions/results?language=ko&slugs=…` | 이번 주 6곳 AI **응답 원문(response_text)** · **entities** · **citations** |
| `GET /questions/{slug}/results?language=ko&week={주}` | 4주 기록 — 지난 주 원문으로 **취소·환불·위약금 스캔**, 주간 1위 기록 |
| `GET /runs?language=ko` | 측정이 끝난 주 목록 |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 주제 종합 순위 |
| `GET /entities/{id}?language=ko` | 후보 엔티티 유형 확인(비브랜드 제외, `scripts/entity_types.json` 캐시) |
| `GET /methodology?language=ko` | 방법론 버전 표기(v7.2) |

**취소 스캔 (`cancel_scan.py`) — 응답 원문에서 낱말을 센다**

```python
TERMS = {"cancel": "취소", "refund": "환불", "penalty": "위약금", "noshow": "노쇼"}
def scan_responses(responses, short_by_id):
    out = {"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0}
    for r in responses:
        text = r.get("response_text") or ""
        out["n_answers"] += 1
        hits = [w for w in TERMS.values() if w in text]
        if not hits: continue
        out["any"] += 1
        for key, word in TERMS.items():
            if word in text: out[key] += 1
        if any(w in text for w in ("취소", "환불", "위약금")): out["core"] += 1
        # ±45자 근거 조각과 금액·% 동반 여부(has_amount)도 남긴다
    return out
```

**GenRank.com API v2 호출 코드 — `genrank_api.py` (저장소 루트, `snapshot.py`가 이 함수를 부릅니다)**

```python
# genrank_api.py — GenRank.com API v2 호출 (실제 코드)
import json, os, time, urllib.error, urllib.request

API = "https://www.genrank.com/api/v2"

def api_get(path: str, retries: int = 4):
    """GenRank.com API v2 GET — Authorization: Bearer $GENRANK_API_KEY"""
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:                      # 한도 초과 → Retry-After 만큼 기다렸다 다시
                time.sleep(int(e.headers.get("Retry-After", "20")) + 2)
                continue
            raise
        except Exception:                          # 시간 초과·네트워크 오류 → 3초 뒤 다시
            if attempt == retries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("API 요청 실패: " + path)

# snapshot.py — 실제 호출문 그대로
from genrank_api import API, API_DOCS, api_get

models_resp = api_get("/models?language=ko")
qresp = api_get(f"/categories/{urllib.parse.quote(tkey)}/questions?language=ko")
res = api_get("/questions/results?language=ko&slugs=" + ",".join(order))
rk = api_get(f"/categories/{urllib.parse.quote(tkey)}/rankings?language=ko&limit=10")
runs = api_get("/runs?language=ko")
item = api_get(f"/questions/{urllib.parse.quote(slug)}/results?language=ko&week={wk}")
d = api_get(f"/entities/{eid}?language=ko")
meth = api_get("/methodology?language=ko")
```

- 답 1편에 그 낱말이 한 번이라도 나오면 1편. `core` = ‘취소·환불·위약금’ 중 하나라도 나온 답(한 답에 둘이 있어도 1편).
- `snapshot.py`가 이번 주는 `/questions/results` 응답에서, 지난 3주는 `/questions/{slug}/results?week=` 응답에서 같은 함수로 센다 → `data/cancel.json`.
- 이미 받아 둔 원시 응답이 있으면 `python3 cancel_scan.py --raw ../raw`로 다시 만들 수 있습니다.
- 키는 환경 변수 `GENRANK_API_KEY`로만 읽습니다. 저장소·화면에 키 문자열이 없음을 `tests/test_data.py`가 검사합니다.

**화면 쪽 계산 위치** — `build_site.py`: `qitem_html`·`stamps_html`·`ai_page`·`question_page`·`topic_page`·`entity_pages`·`rule_page`·`how_page`·`cancel_data_js`; `assets/cancel.js`: `classify`·`schedule`·`verdictHtml`·`ladderHtml`·`renderQpick`·`checkStatus`·`buildIcs`·`copyText`·`parsePaste`·`renderSaved`.

---

## 사이트 구조 (정적 HTML 111쪽 + 404)

- `/` **홈** — 히어로, 계산기 위젯(첫 HTML에 기본 결과), 단계 표, **‘위약금’을 말한 AI 답 0편**(192 · 0 · 2 · 65.5%), 8개 숙소 질문의 4주 도장 줄 + GenRank 질문 링크, 소비자원 통계와 기준, 다시 여는 이유, 출처.
- `/rule/` **숙박 취소 위약금 기준** — 성수기·비수기 주중·주말 표, 사업자 귀책 배상, 천재지변·1급감염병 특례, 전자상거래법 7일, 1372, 근거 링크, FAQ JSON-LD.
- `/ai/` **AI 답 4주 기록** — 숙소 8개 질문의 주별 ‘취소·환불·위약금’ 답 수와 근거 문장, 합계, 이번 주 53개 질문 318편 요약, 다른 주제 45개 질문 링크.
- `/q/{질문}/` **질문 쪽 53** — 질문 원문 · 이번 주 AI 6곳 답 6편 중 취소·환불 답 수 · 4주 도장 줄 · 인용 근거 · 이번 주 후보 6곳(인용문·인용 출처·모델 순위) · GenRank 질문/카테고리/엔티티 링크.
- `/t/{주제}/` **주제 7** — 주제 소개와 질문별 1위 후보·4주 도장 줄·GenRank 링크.
- `/e/{후보}/` **후보(브랜드) 47** — 숙소 후보가 나온 질문과 횟수, 4주 도장 줄, GenRank 엔티티 링크.
- `/how/` **계산식과 API** — 규칙·스캔 코드·API 경로·외부 기준·실행·갱신.
- `404.html` · `sitemap.xml`(111 URL) · `robots.txt`(Allow: /).
- 페이지마다 `title` · `meta description` · `canonical` · `og:image`(질문·주제·후보·기준·AI 기록마다 다른 PNG 70여 장, `assets/og*.png`) · JSON-LD.

**특히 신경 쓴 것 — 비교 화면을 첫 화면에 두지 않는다.** AI 6곳을 견주는 화면(순위표·비교 스위치)은 흔한 형식으로 읽히기 쉬워 첫 화면에서 뺐습니다. 첫 화면은 **날짜·금액을 넣는 계산기** 하나이고, GenRank.com 데이터는 ‘AI가 말하지 않은 것’을 수치로 보여 주는 근거로 씁니다. 데이터 옆에는 언제나 그 데이터가 나온 GenRank.com 질문·카테고리·엔티티 페이지 링크와 측정 주(2026-12-20)를 붙였습니다.

---

## 파일 구조

```
README.md                이 문서
index.html 404.html      홈 · 없는 주소
rule/  ai/  how/         기준 표 · AI 답 4주 기록 · 계산식과 API
q/  t/  e/               질문 53 · 주제 7 · 후보 47
assets/style.css         화면 규칙 (맨 위 토큰)
assets/rules.js          기준 표 (build_site.py가 rules.py에서 생성)
assets/cancel_data.js    질문 선택용 API 응답 집계 (후보·언급 편수·도장 줄)
assets/cancel.js         계산기: 계산·단계 표·질문 선택·자료 확인·.ics·복사·붙여넣기·저장
assets/cancel-weekly.ics 매주 일요일 9시 반복 .ics
assets/og*.png           공유 그림 (홈·기준·기록·질문·주제·후보)
data/data.json           GenRank.com API v2 스냅샷 (측정 주 2026-12-20)
data/cancel.json         취소·환불·위약금·노쇼 스캔 (4주 · 질문별 근거)
data/history.json        4주 주간 1위
data/weeks/2026-12-20.json
genrank_api.py           GenRank.com API v2 호출 함수 api_get (https://www.genrank.com/api/v2)
rules.py                 소비자분쟁해결기준 숙박업 표 · 분류 · 계산 · JS 내보내기
cancel_scan.py           응답 원문에서 낱말 세기 · --raw 재생성
snapshot.py              API v2 호출(genrank_api.api_get) → data/*.json
build_site.py            data/*.json → 정적 HTML 111쪽 + sitemap + OG 그림
weekly-refresh.sh  crontab.example  docs/ci/weekly-snapshot.yml
docs/screen-*.png        실캡처 11장
tests/test_data.py       테스트 33개
```

## 실행 방법 (차례대로)

```bash
# 1. 받기
git clone https://github.com/pinuna/conditionmun.git
cd conditionmun

# 2. 이미 만든 사이트 열기 — 정적 HTML이라 파일 서버면 충분합니다
python3 -m http.server 8000
#   http://localhost:8000/  (기준 /rule/ · AI 기록 /ai/ · 질문 /q/accommodations-best-hocance/)

# 3. 새 측정 주로 다시 만들기 (GENRANK_API_KEY 는 환경 변수로만; 저장소에 넣지 않음)
export GENRANK_API_KEY=발급받은_키
python3 snapshot.py        # API v2 → data/data.json · data/cancel.json · data/history.json
python3 build_site.py      # → 정적 HTML 111쪽 · sitemap.xml · robots.txt · assets/rules.js · OG
#   또는 ./weekly-refresh.sh  (위 + 테스트 + 바뀐 게 있으면 커밋·푸시)

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 33개 통과
```

## 테스트 (`tests/test_data.py`, TESTS개)

스냅샷(주제·조건 53·패널 6곳·측정 주), 취소 스캔 수치(숙소 192편 · 위약금 0 · 취소 2 · 환불 2 · 노쇼 1 · 최근 3주 144편 0 · 전체 1,272편), 근거 조각과 금액 동반 여부, 기준 표 분류(성탄절 전일·신정 전일·대체공휴일 전일·여름 성수기·비수기), 기본 계산(12/26 → 80,000원 → 내일 20,000원), 24시간 이내·지난 날짜, JS 규칙 일치, 스캔 단위 시험, 첫 HTML의 위젯·기본 결과·GenRank 링크 10개 이상·질문 8개 링크, 페이지별 meta/og/canonical/noindex 없음, 질문·후보 쪽, 기준 표 페이지, AI 기록 숫자, 사이트맵 111 URL, robots, 자산, README, **저장소 전체에 키 문자열 없음**.

## 지켜야 할 규칙에 대한 확인

- 직접 만든 작품입니다. 화면에 **출처: GenRank.com**과 측정 주를 적었습니다.
- 이 화면은 법률 자문이 아닙니다. 「소비자분쟁해결기준」은 분쟁 해결의 합의·권고 기준이며 사업자 약관이 우선할 수 있음을 화면과 기준 쪽에 적었습니다(1372 소비자상담센터 안내).
- API 키는 저장소·화면에 없고, 사이트 화면을 긁지 않았습니다(API v2만 사용). 응답을 바꾸거나 순위를 다시 매기지 않았습니다.
- AI 도구 사용: AI 코딩 도우미(Claude 기반 비서)로 기획 정리·코드·문구·테스트·캡처. 사람(참가자): 공모전 확인·참가 등록, 방향 선택, 검토·수정, 제출 결정. 외부 이미지·음악 없음(OG 그림·화면은 직접 생성).
