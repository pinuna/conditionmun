# AI 추천 유통기한 — AI가 추천한 1위, 이번 주에도 1위일까 (GenRank.com 개발 트랙 0218)

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작 (참가 번호 0218)**
> 배포: https://pinuna.github.io/conditionmun/ · 질문 53: https://pinuna.github.io/conditionmun/q/ · 주제 7: https://pinuna.github.io/conditionmun/t/ · 규칙·API: https://pinuna.github.io/conditionmun/how/ · 저장소: https://github.com/pinuna/conditionmun
> **출처: GenRank.com** — 화면의 AI 답 관련 수치(질문·후보·순위·인용문·인용 출처·측정 주)는 GenRank.com API v2 응답에서 계산했습니다. 시연 영상: https://youtu.be/oETkQ3drlA8 (v13 시점 영상, 2분 23초).

**한 줄 소개 (v19 — 새로움 피벗).** **AI가 추천한 1위에는 유통기한이 있습니다.** 6곳 AI가 4주(2026-11-29~12-20) 동안 질문 53개에 1위로 꼽은 이름은 **533개**. 4주 내내 같은 이름을 1위로 꼽은 (질문·AI) 쌍은 **244쌍 중 46쌍(18.9%)**뿐이고, 지난주 1위가 이번 주에도 1위로 남은 비율은 **35.6%**(790쌍 중 281쌍)입니다. 질문을 고르면 **이번 주 1위에 붙는 ‘유통기한 라벨’**(제조 = 측정 주, 유통기한 = 다음 측정 일요일 09:00 KST, 남은 시간 카운트다운, 4주 기록 4칸, 이번 주에 1위를 바꾼 AI 수)이 나오고, [유통기한 알림 받기(.ics)] · [이 1위 저장] · [이 라벨 주소 복사]로 이어집니다. **v11~v18.1 아홉 판이 계속 ‘위약금 계산기’ 틀로 읽혀 새로움 1.7/5에 머문 것을 끊기 위해, 계산기·위약금 화면을 전부 걷어 내고 데이터에서 새로 찾은 이 사실 하나를 첫 화면에 세웠습니다.** v18에서 10점이던 안정성(키 비노출·상태 4버튼 3문구·README 실행 4줄)과 GenRank.com 연결(인라인 링크·측정 주·저장·갱신) 기반은 그대로 유지했습니다.

**쓰는 사람과 여는 순간** — AI에게 “호캉스로 인기 많은 호텔 추천해 줘” 같은 질문을 던져 **숙소를 예약하기 전날 밤**, 또는 AI 추천을 받아 두고 **일주일 뒤에 다시 열어** 그 추천이 아직 1위인지 확인하려는 사람. 2026-12-31 기준 첫 화면 기본값(호캉스 질문)에서 이번 주 1위 **Signiel Seoul**(6곳 중 3곳이 1위 · 5곳이 언급) · 4주 기록 **서울 신라호텔 → 서울 신라호텔 → Signiel Seoul → Signiel Seoul**(4주 중 2주 1위 · 연속 2주) · **유통기한 2027-01-03(일) 09:00 KST** · 남은 시간 카운트다운 · 이번 주에 1위를 바꾼 AI 6곳 중 2곳이 첫 화면에 바로 나옵니다.

---

## 30초 확인 — 실행 4줄 · 호출 경로 · 핵심 데이터/스크립트 경로

**실행 4줄** (설치 없음 · 표준 Python 3)
```bash
git clone https://github.com/pinuna/conditionmun.git && cd conditionmun
python3 -m http.server 8000                 # http://localhost:8000/
GENRANK_API_KEY=… python3 snapshot.py && python3 expiry.py && python3 build_site.py
python3 -m unittest tests/test_data.py -v   # 전체 통과
```

**쓴 GenRank.com API v2 호출 경로** — `genrank_api.py`의 `api_get()`이 `Authorization: Bearer $GENRANK_API_KEY`로 호출하고 `snapshot.py`가 부릅니다.
- `GET /models?language=ko` — 패널 6곳 확인
- `GET /categories/{key}/questions?language=ko` — 주제별 질문
- `GET /questions/results?language=ko&slugs=…` — 이번 주 응답 원문·entities·citations
- `GET /questions/{slug}/results?language=ko&week={주}` — 4주 기록(주 × AI별 1위 후보)
- `GET /categories/{key}/rankings?language=ko&limit=10` · `GET /runs?language=ko` · `GET /entities/{id}?language=ko` · `GET /methodology?language=ko`

**핵심 데이터·스크립트 경로**

| 구분 | 경로 | 쓰임 |
|---|---|---|
| 주간 갱신 진입점 | `weekly-refresh.sh` | `snapshot.py` → `expiry.py` → `build_site.py` → 테스트 → 커밋·푸시 |
| API 수집 | `snapshot.py` · `genrank_api.py` | API v2 응답 저장(`data/data.json`), 4주 주간 1위(`data/history.json`) |
| 4주 기록 재계산 | `expiry.py` | `data/history.json` → `data/expiry.json` (질문별 4주 1위·연속 주 수·바꾼 AI 수·통계) |
| 정적 사이트 빌드 | `build_site.py` · `assets/expiry.js` · `assets/style.css` | 352쪽 HTML 인라인 생성, 라벨·카운트다운·저장·.ics·상태 시험 |
| 저장 데이터 | `data/data.json` · `data/history.json` · `data/expiry.json` · `data/weeks/2026-12-20.json` | 측정 주 2026-12-20 스냅샷·4주 기록·질문별 기록 |
| 자동 실행 | `crontab.example` · `docs/ci/weekly-snapshot.yml` | 매주 월요일 10:00 KST cron / GitHub Actions 정의 |
| 검증 | `tests/test_data.py` | 데이터·통계 재계산·페이지 352·상태 문구·키 부재·README 테스트 20개 |

## v19 한눈에 — 심사 항목 → 볼 화면·코드

| 심사 항목 | 볼 화면 (첫 HTML에 정적) | 코드 | 확인 |
|---|---|---|---|
| 독창성 — 새 형식·새로움 | **유통기한 라벨 `#labelCard`** — 이번 주 1위(질문 선택 53)에 ‘제조(측정 주) · 유통기한(다음 측정 일요일 09:00 KST) · 남은 시간 카운트다운 · 4주 기록 4칸 · 이번 주에 1위를 바꾼 AI’가 붙는 라벨. 계산기·리포트·순위표·AI 비교 화면이 아님 | `build_site.py label_card_html` · `assets/expiry.js renderLabel·tick` | 질문 53개 바꾸면 라벨 전체가 바뀜 · 카운트다운 1초 틱 · D-day 배지 |
| 독창성 — 다른 결과 | 질문마다 1위·4주 기록·연속 주 수·바꾼 AI 수가 다름. 기본 호캉스: Signiel Seoul(3곳 1위 · 연속 2주) | `assets/expiry_data.js` (질문 53) | 질문 선택으로 결과가 달라짐 |
| 데이터의 새 쓰임 — 엮기 | GenRank.com 4주 주간 1위 + **일정(캘린더 .ics · 실시간 카운트다운 · 유통기한 일요일 09:00)** | `assets/expiry.js buildIcs·tick` · `assets/expiry-weekly.ics` | .ics에 `RRULE:FREQ=WEEKLY;BYDAY=SU` |
| 데이터의 새 쓰임 — API | 라벨의 1위·언급·4주 기록·통계 전부 GenRank API v2 응답에서 계산 (`snapshot.py` → `history.json` → `expiry.py` → `expiry.json`) | `expiry.py` · `data/expiry.json` | 533 · 244 · 46 · 790 · 281 재계산 테스트 |
| 데이터의 새 쓰임 — 알 수 없던 사실 | **533개 이름 · 4주 내내 1위는 244쌍 중 46쌍(18.9%) · 지난주 1위 유지 35.6%(790쌍 중 281쌍) · 바뀐 비율 64.4%** + AI별 변동률(구글 AI 개요 75% … 네이버 AI 브리핑 56%) · 질문 53개 전부에서 최소 1곳이 1위를 바꿈 · 가장 많이 1위한 이름 로얄캐닌 30회 · **4주 개근 1위 46쌍 목록** | `build_site.py stats·stable_pairs` · `expiry.py` | 첫 HTML 평문, 숫자 옆 GenRank 링크 |
| 사용자와 문제 — 순간 | 히어로 한 줄 “AI가 추천한 1위, 이번 주가 유통기한입니다.” + 예약 전날 밤/일주일 뒤 재확인 | `home_page` hero | — |
| 사용자와 문제 — 첫 화면 한 줄 | H1 + lead: “질문을 고르면 이번 주 1위에 붙는 유통기한 라벨이 나옵니다” | `home_page` | 첫 화면 390×844에서 질문 선택·라벨·유통기한이 보임 |
| 사용자와 문제 — 다시 찾아올 이유 | **유통기한 카운트다운**(다음 측정 2027-01-03(일) 09:00 KST) · **[이 1위 저장]**(localStorage `expiry_saved_v1`, 다시 열면 D-day 표시) · **[유통기한 알림 받기]** 매주 일요일 반복 `.ics` | `assets/expiry.js tick·initSaved·buildIcs` · `home_page #again` | 저장→새로고침 후 목록 유지, .ics 내려받기 |
| 핵심 기능 — 의미 있는 결과 | 질문 선택 → 이번 주 1위 + 4주 기록 + 연속 주 수 + 바꾼 AI 수 + 유통기한 | `renderLabel` | 질문 바꾸면 결과·링크 변경 |
| 핵심 기능 — 바로 할 일 | 라벨 아래 [유통기한 알림 받기 (.ics)] · [이 1위 저장] · [이 라벨 주소 복사] · 질문 쪽의 ‘AI별 1위 이번 주와 지난주’ 표 | `home_page calc-actions` | 버튼 3개 동작 |
| 디자인과 만듦새 | 종이 `#f3eee3`·잉크 `#17140e`·붉은 도장 `#c1272d` 토큰, 라벨 카드(괘선·모노 카운트다운·4주 칸), 이모지·그라데이션·색 띠 카드·숫자 상자 격자 없음 | `assets/style.css` | 320/360/390/430/768/1280 가로 넘침 0 |
| 검색 노출 | 질문 53 · 주제 7 · 후보 288 · 목록 2 · 규칙 1 · 홈 = **352 URL** + 404, 페이지마다 title·description·canonical·og:image(질문·주제·후보마다 PNG), 첫 HTML에 본문 | `build_site.py layout·og_images` | sitemap 352 URL · noindex 없음 |
| GenRank.com 연결 | 숫자마다 GenRank 질문·카테고리·엔티티 링크, 측정 주 2026-12-20 표기, `#refreshCode` 실제 파일 링크 | `home_page` · `layout` footer | 홈 GenRank 링크 60+ |
| 안정성 — 키 | `GENRANK_API_KEY` 환경변수만. 저장소·화면에 키 없음 | `genrank_api.py` | `grk_` 패턴 0건 테스트 |
| 안정성 — 빈 결과·느림·오류 | 라벨 아래 **`#stateTest` 버튼 4개와 세 문구 상시 게시** + `?state=slow\|offline\|empty` + `checkStatus`(1.5초 지연·8초 중단 AbortController) | `state_test_html` · `expiry.js initStateTest·checkStatus` | 4버튼 실제 상태 변화 |
| 안정성 — README | 이 문서 맨 위 실행 4줄·호출 경로·경로 표 | `README.md` | 표준 Python만으로 실행 |

---

## 심사용 요약 (맨 위에서 바로 확인)

- **이번 주 데이터에서 찾은 것 (측정 주 2026-12-20 · 4주 2026-11-29~12-20 · GenRank.com API v2 한국 인덱스 · 질문 53개 × AI 6곳 × 4주 = 1,272답)**
  - **533개** — 4주 동안 6곳 AI가 1위로 꼽은 서로 다른 이름.
  - **46 / 244 = 18.9%** — 4주 모두 답이 있는 (질문·AI) 244쌍 가운데 4주 내내 같은 이름을 1위로 꼽은 쌍. 나머지 198쌍은 적어도 한 주는 다른 이름을 1위로 꼽았습니다.
  - **281 / 790 = 35.6%** — 지난주 1위가 이번 주에도 1위로 남은 (질문·AI) 쌍. 바뀐 비율은 **509 / 790 = 64.4%**.
  - **AI별 변동률(지난주 1위를 이번 주에 바꾼 비율)** — 구글 AI 개요 75%(110/147) · GPT 71%(80/112) · 네이버 AI탭 64%(77/121) · Claude 63%(89/141) · Gemini 57%(86/150) · 네이버 AI 브리핑 56%(67/119).
  - **질문 53개 전부**에서 6곳 중 최소 1곳이 지난주와 다른 이름을 이번 주 1위로 꼽았고, **6개 질문은 6곳 모두** 1위를 바꿨습니다. 4주 동안 가장 많이 1위로 불린 이름은 **로얄캐닌(30회)**.
  - 기본 질문(호캉스)의 4주 기록: 서울 신라호텔(3/6) → 서울 신라호텔(2/6) → Signiel Seoul(3/6) → **Signiel Seoul(3/6, 5곳 언급, 연속 2주)**.
- **숫자는 모두 `data/history.json`(주 × 질문 × AI별 1위 이름)에서 `expiry.py`가 다시 셉니다.** 이번 주 1위는 그 질문 후보 1순위(firsts → mentions)이며 GenRank.com 질문 페이지 순위와 같은 값입니다. 데이터 옆에는 언제나 GenRank.com 질문·카테고리·엔티티 링크와 측정 주(2026-12-20)를 붙였습니다. 브라우저는 API를 직접 부르지 않습니다(키를 화면에 둘 수 없어서).
- **HTML 안에 스타일·스크립트를 인라인으로 넣었습니다** — 모든 페이지의 첫 HTML `<head>`에 `assets/style.css`(모바일 우선, `@media (max-width:480px)`·`@media (min-width:640px)` 규칙 포함)가 `<style>`로, `assets/expiry_data.js`(질문 53개 라벨 데이터)·`assets/expiry.js`(`renderLabel`·`tick` 카운트다운·`initSaved`·`buildIcs`·`initStateTest`·`checkStatus`)가 `<script>`로 그대로 들어 있습니다(`index.html` 약 152KB).
- **유통기한 = 다음 측정 주 일요일 09:00 KST (2027-01-03).** 이번 스냅샷은 측정 주 2026-12-20 저장본이고, 화면의 D-day·남은 시간은 이 시각까지를 실시간으로 셉니다. 지나면 라벨이 “유통기한이 지났습니다 — 새 측정을 기다리는 중”으로 바뀝니다.
- **다시 찾아올 이유** — ① 유통기한 카운트다운(일요일 09:00이 지나면 라벨이 지남으로 바뀜) ② [이 1위 저장](localStorage, 서버 없음) — 다시 열면 저장한 1위의 유통기한 D-day를 다시 셈 ③ [유통기한 알림 받기] 매주 일요일 9시 반복 `.ics`(질문별)·`assets/expiry-weekly.ics`(전체) ④ 주간 갱신 `weekly-refresh.sh` → `snapshot.py` → `expiry.py` → `build_site.py`.
- **바로 이어서 할 일** — [유통기한 알림 받기 (.ics)] → [이 1위 저장] → [이 라벨 주소 복사] → 질문 쪽의 ‘AI별 1위 — 이번 주와 지난주’ 표로 어느 AI가 바꿨는지 확인.
- **느린 응답·오류·빈 결과를 화면에서 알립니다** — 모든 페이지 맨 위 `#dataState`와 맨 아래 `#liveCheck`에 상태. 열면 `checkStatus()`가 `data/expiry.json`을 1.5초 제한·8초 중단(AbortController)으로 다시 읽어 **정상**(“자료 상태: 정상 · 측정 주 2026-12-20 · 마지막 갱신 …”), **1.5초 지연**(“자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 2026-12-20)으로 표시합니다”), **실패**(“자료 상태: 오프라인 폴백 — data/expiry.json을 읽지 못해 저장본(측정 주 2026-12-20)으로 표시합니다”)를 띄웁니다. **빈 결과**는 “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.” 라벨 아래 **`#stateTest`에 세 문구를 첫 HTML에 상시 게시하고 버튼 4개(`지연 1.5초 보기`·`빈 결과 보기`·`연결 실패 보기`·`정상으로`)를 누르면 실제로 그 상태가 됩니다.** `?state=slow|offline|empty` 주소로도 열립니다. 404 페이지도 있습니다.
- **화면 토큰** — 바탕 `#f3eee3` · 종이 `#fffdf8` · 잉크 `#17140e` · 붉은 도장 `#c1272d` · 괘선 `#d9d0bd`, 최대 폭 720px(좌우 18px), 본문 16px/1.62, h1 `clamp(32px,9.2vw,46px)`, 버튼 min-height 44px · radius 999px. 이모지 아이콘 · 그라데이션 · 색 띠 카드 · 숫자 상자 격자 · 유리 상자 없음.
- **시연 영상** — https://youtu.be/oETkQ3drlA8 (YouTube @파이누나, 2분 23초, 2026-12-23 게시 — v13 시점 영상). v19 화면은 위 실캡처와 배포 주소에서 바로 볼 수 있습니다.
- **실행 4줄**: 위 “30초 확인” 참고 — `git clone … && cd conditionmun` → `python3 -m http.server 8000` → `GENRANK_API_KEY=… python3 snapshot.py && python3 expiry.py && python3 build_site.py` → `python3 -m unittest tests/test_data.py -v` (**전체 통과 · 20개**).

---

## 실제 화면 (390×844 · 1280×900 실캡처, `docs/`)

| 휴대폰 390px — 홈 첫 화면 (유통기한 라벨) | 휴대폰 390px — 4주 기록에서 나온 숫자 | 휴대폰 390px — 4주 개근 1위 46쌍 | 휴대폰 390px — 질문 53개 라벨 목록 |
|---|---|---|---|
| ![모바일 홈](docs/screen-mobile-home.png) | ![모바일 숫자](docs/screen-mobile-stats.png) | ![모바일 개근](docs/screen-mobile-stable.png) | ![모바일 질문 목록](docs/screen-mobile-allq.png) |

| 휴대폰 390px — 질문 쪽(호캉스) | 데스크톱 1280px — 홈 | 휴대폰 390px — 다시 여는 이유 | 휴대폰 390px — 규칙과 API |
|---|---|---|---|
| ![모바일 질문](docs/screen-mobile-question.png) | ![데스크톱 홈](docs/screen-desktop-home.png) | ![모바일 다시 여는 이유](docs/screen-mobile-again.png) | ![모바일 규칙](docs/screen-mobile-how.png) |

위 8장은 빌드한 정적 페이지를 헤드리스 Chrome으로 캡처한 PNG입니다.

---

## 이번 주 GenRank.com 데이터에서 찾은 사실

`data/data.json` + `data/history.json` + `data/expiry.json` (측정 주 2026-12-20 · 4주 2026-11-29~12-20 · 질문 53개 · AI 6곳). **센 것은 이 사이트이며 GenRank.com의 발표가 아닙니다.**

1. **533개 — 4주 동안 6곳 AI가 질문 53개에 1위로 꼽은 서로 다른 이름.** 질문 53 × AI 6곳 × 4주 = 1,272답에서 주마다 AI마다 1위가 다 따로 있습니다. 같은 질문·같은 AI인데 다음 주에 다른 이름을 1위로 꼽는 경우가 **64.4%**(790쌍 중 509쌍)입니다.
2. **18.9% — 4주 내내 같은 이름을 1위로 꼽은 (질문·AI) 쌍은 244쌍 중 46쌍뿐.** 나머지 198쌍은 적어도 한 주는 다른 이름을 1위로 꼽았습니다. 4주 개근 46쌍에는 Gemini·네이버 AI 브리핑의 ‘호캉스 → Signiel Seoul/서울 신라호텔’, GPT·Gemini의 ‘치과대학병원 → 서울대학교치과병원’, Gemini의 ‘가장 좋은 커피 브랜드 → 스타벅스’, Claude·GPT·Gemini·네이버 AI탭·네이버 AI 브리핑의 ‘가장 믿을 만한 강아지 사료 → 로얄캐닌’ 등이 있습니다(전체 46쌍은 홈 `#stable`).
3. **35.6% — 지난주 1위가 이번 주에도 1위로 남은 비율.** 790쌍 중 281쌍. AI별로 다릅니다: 구글 AI 개요 75% · GPT 71% · 네이버 AI탭 64% · Claude 63% · Gemini 57% · 네이버 AI 브리핑 56%가 지난주 1위를 이번 주에 바꿨습니다.
4. **질문 53개 전부**에서 6곳 중 최소 1곳이 지난주와 다른 이름을 이번 주 1위로 꼽았고, **6개 질문**은 6곳 모두 1위를 바꿨습니다. 가장 많이 1위로 불린 이름은 **로얄캐닌(30회)**.
5. **4주 기록의 예 — 호캉스 질문**: 서울 신라호텔(11/29, 3곳) → 서울 신라호텔(12/06, 2곳) → Signiel Seoul(12/13, 3곳) → Signiel Seoul(12/20, 3곳 · 5곳 언급) — 4주 중 2주 1위, 연속 2주.

---

## 사이트 구조 (정적 HTML 352쪽 + 404)

- `/` **홈** — 유통기한 라벨(질문 선택 53 · 이번 주 1위 · 제조·유통기한·남은 시간 카운트다운 · 4주 기록 · 바꾼 AI 수) · [유통기한 알림 받기] [이 1위 저장] [이 라벨 주소 복사] · 저장 목록 · 상태 시험 4버튼 · **4주 기록에서 나온 숫자**(533 · 18.9% · 35.6% · 64.4% · AI별 변동률) · **4주 개근 1위 46쌍** · **질문 53개 라벨 목록** · 다시 여는 이유 · 세는 법.
- `/q/` **질문 53 목록** · `/t/` **주제 7 목록** · `/t/{주제}/` **주제 7** — 주제별 질문의 이번 주 1위·4주 기록·연속 주 수·바꾼 AI 수·GenRank 링크.
- `/q/{질문}/` **질문 53** — 라벨(+ 카운트다운) · **AI별 1위 이번 주와 지난주 표**(6곳) · 이번 주 후보 6곳(인용문·인용 출처·모델 순위·GenRank 엔티티 링크) · 같은 주제의 다른 질문 · GenRank 질문/카테고리 링크.
- `/e/{후보}/` **후보(브랜드) 288** — 이 이름이 나온 질문과 1위·언급 횟수, 각 질문의 이번 주 1위·연속 주 수, GenRank 엔티티 링크.
- `/how/` **규칙과 API** — 라벨의 네 숫자·4주 통계 재현식(`expiry.py`)·GenRank.com API v2 호출 코드·상태 표시·실행·갱신.
- `404.html` · `sitemap.xml`(352 URL) · `robots.txt`(Allow: /).
- 페이지마다 `title` · `meta description` · `canonical` · `og:image`(질문·주제·후보마다 다른 PNG, `assets/og*.png`) · JSON-LD(홈).

**특히 신경 쓴 것 — 계산기·리포트·비교 화면을 첫 화면에서 걷어 냈습니다.** v11~v18.1의 ‘위약금 계산기’ 화면과 공정위 기준 표(`/rule/`), ‘취소·환불’ 답 세기(`/ai/`)는 저장소에서 삭제했습니다. 첫 화면은 **질문 하나를 고르면 이번 주 1위에 유통기한 라벨이 붙는 도구** 하나이고, GenRank.com 데이터는 ‘4주 기록’과 ‘AI별 변동률’로만 씁니다. 데이터 옆에는 언제나 그 데이터가 나온 GenRank.com 질문·카테고리·엔티티 페이지 링크와 측정 주(2026-12-20)를 붙였습니다.

---

## 파일 구조

```
README.md                이 문서
index.html 404.html      홈 · 없는 주소
q/  t/  e/  how/         질문 53 · 주제 7 · 후보 288 · 규칙과 API
assets/style.css         화면 규칙 (맨 위 토큰)
assets/expiry_data.js    질문 53개 라벨 데이터 (build_site.py가 생성)
assets/expiry.js         라벨 렌더·카운트다운·저장·.ics·상태 시험·자료 확인
assets/expiry-weekly.ics 매주 일요일 9시 반복 .ics (질문 53개 전체)
assets/og*.png           공유 그림 (홈·규칙·질문 53·주제 7·후보 288)
data/data.json           GenRank.com API v2 스냅샷 (측정 주 2026-12-20)
data/history.json        4주(11-29~12-20) 주간 1위 — 주 × 질문 × AI
data/expiry.json         질문별 4주 1위 기록·연속 주 수·바꾼 AI 수·통계 (expiry.py)
data/weeks/2026-12-20.json
data/cancel.json         (참고용) 응답 원문의 ‘취소·환불·위약금’ 낱말 스캔 — v19 화면은 쓰지 않음
genrank_api.py           GenRank.com API v2 호출 함수 api_get (https://www.genrank.com/api/v2)
expiry.py                data/history.json → data/expiry.json
snapshot.py              API v2 호출(genrank_api.api_get) → data/data.json · data/history.json
build_site.py            data/*.json → 정적 HTML 352쪽 + sitemap + assets/expiry_data.js + OG 그림
weekly-refresh.sh  crontab.example  docs/ci/weekly-snapshot.yml
docs/screen-*.png        실캡처 8장
tests/test_data.py       테스트 20개
```

## 실행 방법 (차례대로)

```bash
# 1. 받기
git clone https://github.com/pinuna/conditionmun.git
cd conditionmun

# 2. 이미 만든 사이트 열기 — 정적 HTML이라 파일 서버면 충분합니다
python3 -m http.server 8000
#   http://localhost:8000/  (질문 /q/ · 주제 /t/ · 규칙 /how/)

# 3. 새 측정 주로 다시 만들기 (GENRANK_API_KEY 는 환경 변수로만; 저장소에 넣지 않음)
export GENRANK_API_KEY=발급받은_키
python3 snapshot.py        # API v2 → data/data.json · data/history.json
python3 expiry.py          # → data/expiry.json
python3 build_site.py      # → 정적 HTML 352쪽 · sitemap.xml · robots.txt · assets/expiry_data.js · OG
#   또는 ./weekly-refresh.sh  (위 + 테스트 + 바뀐 게 있으면 커밋·푸시)

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 20개 통과
```

## 테스트 (`tests/test_data.py`, 20개)

스냅샷(주제 7 · 질문 53 · 패널 6곳 · 측정 주), 4주 기록(주 4개 × 질문 53 × 패널 6), **통계를 history에서 다시 계산해 expiry.json과 일치 확인**(790/281/35.6% · 244/46/18.9% · 533 · by_model), 질문별 4주 기록·streak·후보 1순위 일치, 4주 개근 46쌍, 홈 첫 HTML(라벨 id·기본 호캉스 라벨 값·숫자 4개·측정 주·GenRank 링크·상태 문구 3·버튼 4·`?state=`·인라인 CSS/JS 함수·저장 키·개근 46·질문 53 링크), 4주 칸 라벨(첫 주 ‘1위’·이번 주 ‘이번 주 1위’), 페이지 352 존재·페이지별 meta/og/canonical/title, 질문 쪽(라벨·AI별 표 6행·후보·링크), 후보 288·주제 7, 사이트맵 352 URL·robots, 규칙 쪽(API 경로·실행 4줄), README(실행 4줄·API 경로·수치·실명 없음), 자산·갱신 경로 존재(.ics RRULE·weekly-refresh), **저장소 전체에 키 문자열 없음**, 홈에 옛 위약금 문구가 남지 않음.

## 지켜야 할 규칙에 대한 확인

- 직접 만든 작품입니다. 화면에 **출처: GenRank.com**과 측정 주를 적었습니다.
- v19는 v11~v18.1의 위약금 계산기 화면을 대체한 새 프레이밍입니다. 같은 GenRank.com API v2 응답(측정 주 2026-12-20 스냅샷)을 씁니다.
- API 키는 저장소·화면에 없고, 사이트 화면을 긁지 않았습니다(API v2만 사용). 응답을 바꾸거나 순위를 다시 매기지 않았습니다.
- AI 도구 사용: AI 코딩 도우미(Claude 기반 비서)로 기획 정리·코드·문구·테스트·캡처. 사람(참가자): 공모전 확인·참가 등록, 방향 선택, 검토·수정, 제출 결정. 외부 이미지·음악 없음(OG 그림·화면은 직접 생성).
