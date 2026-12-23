# 조건문 — 조건 스위치 · 내 1위 찜

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작 (참가 번호 0218)**
> 배포: https://pinuna.github.io/conditionmun/ · 내 1위 찜: https://pinuna.github.io/conditionmun/watch/ · 3일 키트: https://pinuna.github.io/conditionmun/kit/ · 증거 자료: https://pinuna.github.io/conditionmun/lab/ · 저장소: https://github.com/pinuna/conditionmun · 시연 영상: https://youtu.be/8KP2sbwXlKU (YouTube @파이누나, 2분 26초, 공개)

**한 줄 소개 — 조건 한 칸 넘기면, AI 1위가 바뀝니다.**
첫 화면의 **조건 스위치**를 넘기면 6곳 AI(Claude · GPT · Gemini · 구글 AI 개요 · 네이버 AI탭 · 네이버 AI 브리핑)의 1위가 바뀝니다 — 같은 주제의 조건 두 개를 견준 178쌍에서 6곳 중 평균 **5.65곳**의 1위가 바뀌었습니다. 그리고 **같은 질문을 같은 AI에게 다음 주에 다시 하면 1위의 64%가 바뀝니다**(4주 기록, 2026-11-29~12-20). 그래서 ‘AI 1위’는 이번 주까지만 유효합니다. 후보를 **찜**하면 4주 생존 도장 줄과 매주 일요일 9시 확인 알림(.ics)이 붙습니다.

### 심사용 요약 (맨 위에서 바로 확인)

- **쓴 GenRank.com API v2 경로 — 실제 호출(`snapshot.py`)**: `GET /models?language=ko` → `GET /categories/{key}/questions?language=ko` → `GET /questions/results?language=ko&slugs=…` (응답 원문 response_text·entities·**citations**) → `GET /categories/{key}/rankings?language=ko&limit=10` → `GET /entities/{id}?language=ko` → `GET /methodology?language=ko` → `GET /runs?language=ko` (완료된 측정 주 확인) → **`GET /questions/{slug}/results?language=ko&week={주}` × 53질문 × 4주** (주간 1위 기록). `snapshot.py` L34 `api_get`가 `Authorization: Bearer $GENRANK_API_KEY`로 부르고 `data/data.json`(+ `data/weeks/2026-12-20.json`, **`data/history.json`**)에 저장 → `build_site.py`가 정적 HTML **252쪽**을 만듭니다. **브라우저는 API를 직접 부르지 않습니다.**
- **이 서비스 아니면 알 수 없던 사실 (이번 주 데이터에서 계산)**: ① **같은 질문·같은 AI의 1위가 다음 주에 64% 바뀝니다** — 4주간 이번 주·지난주에 모두 1위를 꼽은 790쌍 중 유지 281쌍(35.6%), 4주 내내 1위를 지킨 (질문·AI)은 244쌍 중 46쌍(18.9%) ② **조건 하나를 바꾸면 6곳 중 평균 5.65곳의 1위가 바뀝니다**(178쌍) ③ **6곳 AI가 같은 질문에 함께 인용한 출처 도메인은 0개**(4주 내내 0개 · 인용 1,560건 · 도메인 496개 · 질문별 합 834개; 인용의 42%가 네이버, 네이버 AI탭이 단 링크 398개 중 381개(96%)가 네이버 안, Claude·GPT·Gemini는 네이버 링크 0~1건) ④ **318개 답변 중 ‘취소·환불’을 말한 답은 1편**, ‘영업시간·휴무’ 1편, 금액(원)을 말한 답 106편(33%).
- **다시 찾아올 이유 (첫 화면·위젯에 있음)**: 조건 스위치 아래 “다음 새 측정 주까지 D-4” · 후보 옆 **☆ 찜** → `/watch/`에서 **4주 도장 줄**(예: 하나 트래블로그 6·6·4·5곳)과 “다음 확인 2026-12-27(일) 09:00” · **매주 일요일 9시 반복 .ics**(`RRULE:FREQ=WEEKLY;BYDAY=SU`) · 새 측정 주가 되면 앱이 `conditionmun.week.v1`을 비교해 “새 측정 주 스냅샷이에요” 배너를 띄웁니다.
- **기기 기능을 엮음**: 스위치 넘기기(진동 `navigator.vibrate(8)`) · `localStorage`(찜 `conditionmun.watch.v2`·노트 `conditionmun.notes.v1`·키트 `conditionmun.kits.v1`) · **.ics 일정**(3일 키트 3 VEVENT · 찜 주간 확인 RRULE) · 클립보드 복사 · Canvas 2D PNG(1080×1350 조건 카드).
- **화면의 값은 실제 API 응답에서 계산**: 조건 질문 53개 · 주제 7개 · 후보 313곳 · 인용 1,560건(원 응답 기준) · 측정 주 2026-12-20 · 방법론 v7.2 · 주간 기록 4주(2026-11-29~12-20). 후보를 가장 높게 꼽은 AI 응답의 `citations`에서 도메인을 꺼내 조건별 ‘인용 출처 N개 도메인·최다 도메인’ 파생(`snapshot.py` L139 `pick_sources`), 응답 `entities` rank 1로 주간 1위 기록(`snapshot.py` L163 `week_top1`), `response_text` 정규식으로 ‘취소·환불·영업시간·금액’ 답변 수.
- **빈 결과·느림·오류 안내(화면에서 보임)**: 홈 첫 HTML에 ‘비건 와인’ 빈 결과 예시가 정적으로 들어 있고, 조건 스위치에서 왼쪽·오른쪽 조건이 같으면 “왼쪽과 오른쪽 조건이 같습니다 — 다른 조건을 고르세요.”를 카운트 자리에 표시합니다(`assets/switch.js`). 3일 키트 입력칸에 측정되지 않은 상황을 넣으면 “아직 6곳 AI에게 물어본 조건이 없습니다” + 대안 3개, 조건 미선택 “조건을 하나 이상 골라 주세요.”, 느린 응답 1.5초·실패 8초(`AbortController`)·404 안내.
- **저장·주간 갱신 절차**: `data/data.json` + `data/weeks/{측정 주}.json` + `data/history.json` 보관, **매주 월요일 10:00 KST**에 `weekly-refresh.sh`(`crontab.example`: `0 10 * * 1 … weekly-refresh.sh`)가 `snapshot.py` → `build_site.py` → `tests/test_data.py` → 커밋·푸시. GitHub Actions 정의는 `docs/ci/weekly-snapshot.yml`(저장소에 `.github/workflows`로 넣으려면 workflows 권한이 필요해 문서로 두고, cron을 기본으로 안내).
- **실행 방법 (4줄)**: ① `git clone https://github.com/pinuna/conditionmun.git && cd conditionmun` ② `python3 -m http.server 8000` → http://localhost:8000/ ③ `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py` ④ `python3 -m unittest tests/test_data.py -v` (22개 통과).
- **화면 근거**: 390×844·1280×900 실캡처 5장(`docs/screen-mobile-home.png`·`screen-mobile-switch.png`·`screen-mobile-watch.png`·`screen-desktop-home.png`·`screen-mobile-cond.png`) + CSS 토큰 — 바탕 `#f6f1e8`·카드 `#fffdf8`·잉크 `#1f1b16`·주홍 `#d9482b`·괘선 `#e2d7c5`·최대 폭 720px(좌우 18px)·본문 16px/1.62·`word-break: keep-all`·히어로 h1 `clamp(30px, 8.4vw, 44px)`/1.14·리드 15.5px·버튼 min-height 44px(480px 이하 46px)·radius 999px·카드 radius 14px·480px 이하 규칙(스위치 행 74px 열·상단 내비 12.5px)·`prefers-reduced-motion`·인쇄 규칙(`assets/style.css` v8 블록 605행~).

---

## 실제 화면 (390×844 · 1280×900 실캡처)

| 휴대폰 390px — 홈 첫 화면(조건 스위치) | 휴대폰 390px — 스위치를 넘긴 뒤(오른쪽 조건) | 휴대폰 390px — 내 1위 찜(4주 도장 줄) |
|---|---|---|
| ![휴대폰 홈](docs/screen-mobile-home.png) | ![휴대폰 스위치](docs/screen-mobile-switch.png) | ![휴대폰 찜](docs/screen-mobile-watch.png) |

| 데스크톱 1280px — 홈 | 휴대폰 390px — 조건 관찰 시트(후보 ☆ 찜) |
|---|---|
| ![데스크톱 홈](docs/screen-desktop-home.png) | ![휴대폰 조건](docs/screen-mobile-cond.png) |

위 5장은 배포 페이지를 헤드리스 Chrome으로 캡처한 PNG입니다(`docs/`). 화면 토큰은 `assets/style.css`(v8 블록 605행~ `/* ── v8: 조건 스위치 · 내 1위 찜 ── */`): 바탕 `#f6f1e8` · 카드 `#fffdf8` · 잉크 `#1f1b16` · 주홍 `#d9482b` · 괘선 `#e2d7c5` · 글꼴 시스템 산세리프(Pretendard 우선), 본문 16px/1.62·`word-break: keep-all`, 최대 폭 720px, 480px 이하 전용 규칙, `prefers-reduced-motion`·인쇄 규칙 포함.

---

## 왜 이 형식인가 — 만든 사람의 관점

- **“AI는 조건을 말하지 않으면 ‘평균의 답’을 하고, 조건을 말하면 ‘각자의 답’을 한다.”** 이 문장을 설명문이 아니라 **손가락으로** 보여 주려고 첫 화면에 **조건 스위치**를 두었습니다. 왼쪽 조건(‘편의점에서’)과 오른쪽 조건(‘부모님 선물’)을 딸깍 넘기면 6곳의 1위가 6곳 모두 바뀝니다(‘바뀜’ 배지 · 다른 쪽 후보 이름).
- **“AI 1위에는 유통기한이 있다.”** 같은 질문을 같은 AI에게 다음 주에 다시 하면 1위의 **64%**가 바뀝니다(4주 · 790쌍). 4주 내내 1위를 지킨 (질문·AI)은 244쌍 중 46쌍(18.9%)뿐. 그래서 순위를 다시 그려 보여 주는 대신 **찜한 1위의 4주 도장 줄**(각 주에 1위로 꼽은 AI 수)과 **다음 확인일·주간 알림(.ics)**을 붙였습니다.
- **개인 결과가 화면의 주인공입니다.** 고른 주제·왼쪽/오른쪽 조건·스위치 위치·찜한 후보·찜한 시각이 사람마다 달라, 스위치 결과와 4주 도장 줄이 사람마다 다릅니다. 찜과 노트는 **이 기기의 localStorage에만** 저장되고 서버로 보내지 않습니다.
- **GenRank.com 6곳 AI 데이터가 스위치의 계산식입니다.** “6곳 중 N곳”은 두 조건의 AI별 1위 후보(`model_top`)를 비교해 브라우저에서 다시 계산하고(`assets/switch.js` `counts`), 서버가 그린 첫 HTML에도 같은 값이 정적으로 들어 있습니다(`build_site.py` `sw_rows_html`).
- 3일 동안 차례로 묻는 **3일 실험 키트**(`/kit/`)와 조건 관찰 시트(`/c/{질문}/`), 비교 노트(`/ab/…`), 증거 자료(`/lab/`)는 그대로 남아 있습니다.

---

## 이번 주 GenRank.com 데이터에서 찾은 사실

`data/data.json` + `data/history.json`(2026-12-20 주 · 4주 2026-11-29~12-20 · 53개 조건 질문 · 답변 318편)에서 계산한 값입니다.

1. **64% — 같은 질문, 같은 AI인데 다음 주에 1위가 바뀝니다.** 4주 기록에서 이번 주와 지난주에 모두 1위를 꼽은 (질문·AI) **790쌍** 가운데 지난주와 같은 1위를 말한 건 **281쌍(35.6%)**뿐입니다. 4주 내내 같은 1위를 지킨 (질문·AI)은 **244쌍 중 46쌍(18.9%)**. AI별 주간 변경률: 네이버 AI 브리핑 56% · Gemini 57% · Claude 63% · 네이버 AI탭 64% · GPT 71% · 구글 AI 개요 75%. 지난주→이번 주에 1위가 하나라도 바뀐 질문은 **53/53개**(6곳 모두 바꾼 질문 6개), 4주 동안 1위 자리에 오른 서로 다른 후보는 533곳입니다.
2. **5.65 / 5.71 — 조건 하나를 바꾸면 6곳 중 평균 5.65곳의 1위가 바뀝니다.** 같은 주제의 조건 두 개를 견준 **178쌍**에서 계산. 와인 ‘부모님 선물’ ↔ ‘편의점에서’는 6곳 모두 1위가 바뀌고 함께 오른 후보가 0곳이었습니다.
3. **0개 — 6곳 AI가 같은 질문에 함께 인용한 출처 도메인은 0개 (4주 내내).** 이번 주 6곳의 답 318편이 단 인용은 **1,560건 · 496개 도메인**, 질문별로 합치면 **834개 도메인**인데 6곳 모두가 같이 인용한 도메인은 하나도 없습니다(4주 모두 0개). 가장 많이 인용된 곳은 **blog.naver.com(275회)**이고 인용의 **42%**는 네이버 도메인, **네이버 AI탭**이 단 링크 398개 중 **381개(96%)**가 네이버 안이었으며 Claude(0/234) · GPT(0/122) · Gemini(1/268)는 네이버 링크가 0~1건이었습니다.
4. **1 / 318편 — AI는 ‘취소·환불’을 말해 주지 않습니다.** 53개 질문에 대한 6곳의 답 318편 가운데 ‘취소’나 ‘환불’을 한 번이라도 말한 답은 **1편**, ‘영업시간·휴무’를 말한 답도 **1편**, 금액(원)을 말한 답은 **106편(33%)**, 인용 출처를 하나도 달지 않은 답은 34편입니다.
5. **1 / 53 — 6곳 AI가 같은 후보를 1위로 꼽은 조건은 ‘합리적 네트워크 치과’(유디치과) 하나뿐.** 4곳 이상이 같은 후보를 1위로 꼽은 조건도 8개(15%)뿐, 최다 1위 득표가 1곳뿐인 조건이 **30개(57%)**입니다. 6곳이 1위로 꼽은 후보 **192곳 중 160곳(83%)은 단 한 곳의 AI만** 꼽았습니다(1위 260표 중 177표).
6. **32 / 53 (60%) — 조건을 붙이면 ‘종합 1위’가 사라졌습니다.** 조건 없이 물었을 때의 GenRank 종합 1위 ‘몬테스 알파 카베르네 소비뇽’(와인)은 ‘편의점에서’·‘입문자’ 조건 질문에서는 6곳 AI 답변에 **한 번도** 나오지 않았습니다. 1위 자리를 지킨 조건은 **16개(30%)**뿐이고 5개는 언급만 됐습니다.

---

## 조건 스위치 · 내 1위 찜 — 쓰는 순서

1. **첫 화면에서 주제를 고릅니다** — 와인 · 숙소 · 커피 · 미용실 · 강아지 사료 · 신용카드 · 치과 (7개 주제 · 기본 쌍은 6곳 중 6곳의 1위가 바뀌는 쌍).
2. **왼쪽 조건 ↔ 오른쪽 조건** — 두 드롭다운에서 같은 주제의 조건을 각각 고릅니다(53개 조건 질문). 기본 쌍: 편의점에서↔부모님 선물 · 호캉스↔아이랑 키즈 리조트 · 가장 좋은 브랜드↔드립백 · 프랜차이즈↔남자 펌 · 눈물 자국↔가성비 · 혜택 최고↔해외여행 트래블카드 · 치과대학병원↔합리적 네트워크 치과.
3. **스위치를 넘깁니다** — 가운데 스위치(`role="switch"`)나 좌우 조건 상자를 누르면(진동 8ms) 보이는 쪽이 바뀝니다. 카운트는 “**6곳 중 6곳**의 1위가 바뀝니다”, rows는 AI별 1위 후보 + ‘바뀜/그대로’ 배지 + “다른 쪽: ○○”.
4. **바로 이어서** — ‘왼쪽/오른쪽 질문 복사’(클립보드) · ‘관찰 시트 →’(`/c/{질문}/`) · 조건이 같으면 “왼쪽과 오른쪽 조건이 같습니다 — 다른 조건을 고르세요.”
5. **내 1위 찜** — 조건 페이지의 후보 목록에서 **☆ 찜** → `localStorage`(`conditionmun.watch.v2`)에 저장 → 홈 `#watch`와 `/watch/`에 **4주 도장 줄**(각 주에 그 후보를 1위로 꼽은 AI 수: 예 하나 트래블로그 6·6·4·5곳)과 “이번 주 N/6곳이 1위로 꼽음 · 다음 확인 2026-12-27(일) 09:00”이 붙습니다.
6. **매주 일요일 9시 알림 (.ics)** — `/watch/#ics`의 ‘예시 주간 알림 .ics’(`assets/watch-weekly.ics`) 또는 ‘내 찜 목록으로 .ics 내려받기’(`assets/watch.js` `buildIcs`) — `RRULE:FREQ=WEEKLY;BYDAY=SU;UNTIL=20270111T000000Z` · 15분 전 알림(VALARM) · 일정 메모에 찜한 후보 목록과 주소. GenRank.com 한국 인덱스는 매주 일요일 새 에디션이 나옵니다.
7. **3일 실험 키트로 이어 가기** — 조건을 넘겨 본 다음, 3일 동안 내 AI에게 차례로 묻는 키트(`/kit/`): Day 1 그냥 묻기 → Day 2 조건 붙여 묻기 → Day 3 조건 하나 바꿔 묻기 → .ics 3일 일정 · 내 AI 답 기록 · 후보 자동 대조 · 결정 카드 PNG.

**빈 결과·오류 안내 (홈·`/kit/` 첫 HTML과 화면에서 확인 가능)**

- 홈 첫 HTML에 **정적으로 들어 있는 빈 결과 예시**: “‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다. 이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 스위치로 넘겨 보세요: 레드 · 화이트 · 입문자”.
- 조건 스위치에서 왼쪽·오른쪽 조건이 같으면 “왼쪽과 오른쪽 조건이 같습니다 — 다른 조건을 고르세요.” (`assets/switch.js`).
- 조건을 하나도 고르지 않고 키트를 만들면 “조건을 하나 이상 골라 주세요.”, 비교 노트에서 두 조건이 같으면 “두 조건이 같습니다…”, 없는 주소는 `404.html`.
- 페이지를 열면 `assets/app.js` L156 `checkSnapshot`이 `data/data.json`을 **8초 제한(AbortController)** 으로 다시 읽어 1.5초 넘으면 “연결이 느려요”, 실패하면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다”를 띄웁니다. 수집(`snapshot.py`)은 429면 `Retry-After`만큼 기다렸다 다시, 시간 초과·네트워크 오류는 3초 뒤 최대 4번, 4xx·5xx는 멈춥니다.

---

## GenRank.com API 활용

**엔드포인트** (v2, `language=ko`, `Authorization: Bearer $GENRANK_API_KEY`)

| 엔드포인트 | 쓰임 |
|---|---|
| `GET /models?language=ko` | 현재 패널(6곳 AI) 확인 — 응답 중 현재 패널·최신 측정 주의 답변만 사용 |
| `GET /categories/{key}/questions?language=ko` | 주제별 활성(`active`) 조건 질문 목록과 질문 원문 |
| `GET /questions/results?language=ko&slugs=…` | 조건 질문별 **6곳 AI 응답 원문(response_text)**, **엔티티와 순서(entities)**, **인용 출처(citations)** |
| `GET /runs?language=ko` | **완료(`completed`)된 측정 주 목록 — 최근 4주 확인** |
| `GET /questions/{slug}/results?language=ko&week=YYYY-MM-DD` | **질문별 주간 응답 (4주) — AI별 1위 후보(`entities` rank 1)를 주별로 비교** |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 조건 없이 물었을 때의 **종합 순위**(종합 1위 생존 판정) |
| `GET /entities/{id}?language=ko` | 후보의 엔티티 유형 확인(플랫폼·국가·지역 등 비브랜드 제외용, `scripts/entity_types.json` 캐시) |
| `GET /methodology?language=ko` | 방법론 버전 표기(v7.2) |

**화면의 값은 이 응답에서 계산합니다** — 홈·스위치·관찰 시트·찜·비교 노트의 후보·인용문·출처·종합 순위·주간 1위는 `data/data.json`·`data/history.json`(위 응답 집계)뿐이고, 브라우저는 API를 직접 부르지 않습니다(키를 페이지에 둘 수 없기 때문). 데이터 옆마다 “이 값은 GenRank.com API v2 `/questions/results` · `/questions/{slug}/results?week=` · `/categories/{key}/questions` · `/categories/{key}/rankings` 응답에서 계산했습니다”와 측정 주 2026-12-20을 적습니다.

**호출 코드 (`snapshot.py` 실제 행 그대로)**

```python
# snapshot.py L163 — 주마다 AI별 1위 후보(응답 entities rank 1)
def week_top1(item: dict, panel_id_set: set, short_by_id: dict) -> dict:
    out = {}
    for r in item.get("responses", []):
        mid = r.get("model_id")
        if mid not in panel_id_set:
            continue
        ents = [e for e in (r.get("entities") or []) if e.get("rank") == 1] or (r.get("entities") or [])
        if ents:
            out[short_by_id[mid]] = ents[0]["name"]
    return out

# snapshot.py L464·L477 — 완료된 주 확인 → /questions/{slug}/results?week= 로 4주 기록
runs = api_get("/runs?language=ko")
kept = [r["week_start"] for r in runs.get("runs", []) if r.get("status") == "completed"]
weeks = sorted(k for k in kept if k)[-4:]
for wk in weeks:
    for slug in all_slugs:
        if wk == week_start and slug in latest_items:
            item = latest_items[slug]
        else:
            item = api_get(f"/questions/{urllib.parse.quote(slug)}/results?language=ko&week={wk}")
        hist_top[wk][slug] = week_top1(item, panel_id_set, short_by_id)
```

```python
# snapshot.py L139 — 응답의 citations에서 도메인을 꺼내 후보의 sources로 저장
def pick_sources(response: dict, limit: int = 3):
    out = []
    seen = set()
    for c in response.get("citations") or []:
        dom = c.get("domain") or ""
        url = c.get("url") or ""
        if not dom or dom in seen:
            continue
        seen.add(dom)
        out.append({"domain": dom, "url": url, "title": (c.get("title") or "")[:80]})
        if len(out) >= limit:
            break
    return out
```

**주간 통계 계산 (`snapshot.py` L176 `weekly_stats_from`)**: 이번 주와 지난주에 모두 1위를 꼽은 (질문·AI) 쌍에서 같은 1위인 비율(`same_pct` 35.6), 4주 모두 1위인 (질문·AI)의 유지 수(`stable4` 46/244), AI별 주간 변경률(`by_model`), 지난주→이번 주에 1위가 바뀐 질문 수(`questions_changed_last` 53)를 계산해 `data/data.json` `meta.weekly_stats`와 `data/history.json`에 저장합니다. 응답 원문 정규식(`TEXT_PATTERNS`: 취소·환불 / 영업시간·휴무 / 금액(원))으로 센 값은 `meta.response_stats`에 저장합니다.

**조건 스위치 계산 (`assets/switch.js` L18 `counts` · `build_site.py` L171 `sw_rows_html`)**: 두 조건의 `model_top`(AI별 1위 후보)을 견줘 `compared`(1위를 꼽은 AI 수)와 `flips`(다른 곳으로 바뀐 AI 수)를 셉니다. 서버가 그린 기본 상태가 첫 HTML에 들어 있고, 스위치를 넘기거나 조건을 바꾸면 같은 계산을 브라우저에서 다시 합니다. Python 쪽 계산은 `lab_metrics.py` `ab_diff`와 같은 규칙입니다.

---

## 데이터 처리 · API 키

```
snapshot.py     # API → data/data.json + data/weeks/{측정 주}.json + data/history.json (실행 시에만 GENRANK_API_KEY 환경 변수 사용)
lab_metrics.py  # data.json → 조건 민감도 지수 · A/B 비교 계산 (순수 함수)
build_site.py   # data.json·history.json → 정적 HTML 252쪽 + switch_data.js·kit_data.js·lab_data.js·conditions.js·sitemap·robots·og·예시 .ics
weekly-refresh.sh                    # 주간 갱신 실행 스크립트 (snapshot → build → test → commit/push, 월요일 10:00 KST)
crontab.example                      # cron 한 줄: 0 10 * * 1 … weekly-refresh.sh
docs/ci/weekly-snapshot.yml          # GitHub Actions 워크플로 정의 (매주 월요일 10:00 KST, workflow_dispatch 수동 실행)
scripts/config.json                  # 주제·조건 이름·제외 규칙·패널 표시 설정
scripts/entity_types.json            # 엔티티 유형 캐시(플랫폼·국가 등 비브랜드 후보 제외)
data/data.json                       # 스냅샷 원본 (정적 페이지와 assets/*.js가 여기서 만들어짐 · meta.response_stats · meta.weekly_stats)
data/history.json                    # 4주 주간 1위 기록 (weeks · panel · top{주}{질문}{AI: 1위 후보})
data/weeks/2026-12-20.json           # 주별 보관 스냅샷
assets/switch.js · switch_data.js    # 조건 스위치: 넘기기(진동)·다시 계산·복사·관찰 시트 링크 + 4주 기록 데이터 (빌드 산출물)
assets/watch.js                      # 내 1위 찜: localStorage · 4주 도장 줄 · 주간 확인 .ics (RRULE)
assets/kit.js · kit_data.js          # 3일 키트: 다시 계산·기록·후보 자동 대조·.ics 3일·결정 카드 PNG·빈 결과 안내·공유 주소
assets/lab.js · lab_data.js          # 증거 자료: 조건 고르기·관찰 요약·비교 노트·.ics
assets/app.js · conditions.js        # 복사·조건 질문 노트(localStorage)·스냅샷 확인(8초/1.5초/실패)
assets/style.css · og*.png · favicon.svg · example-kit.ics · example-experiment.ics · watch-weekly.ics
```

- **정적 생성(SSG)**: 결과가 모두 **첫 HTML 안에** 들어갑니다(JavaScript 없이도 읽힘). 홈 첫 HTML에도 조건 스위치 기본 상태(6곳의 1위·바뀜 배지)와 빈 결과 예시, 찜 예시가 그대로 있습니다. 검색엔진이 조건 질문·후보·인용문·인용 출처·주간 기록을 읽고, 페이지마다 `title`·`meta description`·`canonical`·`og:image`·JSON-LD가 다릅니다.
- **주소**: `/` 홈 · `/watch/` 내 1위 찜 · `/kit/` 3일 키트 · `/kit/{주제}/` 주제별 키트 예시 7 · `/t/{주제}/` 7 · `/c/{조건 질문}/` 53 · `/ab/{주제}/{A}--vs--{B}/` 비교 노트 178 · `/lab/` 증거 자료 · `/notes/` 내 실험 일지 · `/how/` 코드와 계산식 · `404.html`. `sitemap.xml`(252 URL)과 `robots.txt`(전체 허용).
- **API 키는 저장소와 화면에 없습니다.** `snapshot.py`는 환경 변수 `GENRANK_API_KEY`만 읽고 응답을 가공해 정적 JSON으로 저장합니다. 저장소 전체에 키 형태 문자열(`grk_…`)이 없음을 `tests/test_data.py`가 검사합니다.
- **응답 저장·주별 보관·갱신**: 측정 주마다 `data/data.json`(최신)과 `data/weeks/{측정 주}.json`(보관), 4주 주간 1위는 `data/history.json`으로 저장하고 화면은 이 JSON만 읽습니다.
- **후보 집계 규칙**: 현재 패널 6곳의 응답 중 그 질문의 최신 측정 주 응답만 사용. 후보 정렬은 ① 1위로 꼽힌 AI 수 ② 언급한 AI 수 ③ 평균 순위. 같은 이름(괄호 제외) 중복은 하나로 합치고, 플랫폼·국가·지역 등 비브랜드 엔티티는 제외합니다. 각 조건의 상위 후보 6곳. 주간 1위는 응답의 `entities` rank 1(그 AI가 꼽은 1위)을 그대로 씁니다 — 화면의 조건별 1위(`model_top`)와 같은 값입니다(2026-12-20 주 260/260 일치).
- **수정·삭제 없음**: GenRank 응답을 변형하거나 순위를 다시 매기지 않고, 집계·인용과 공개된 계산식에 따른 파생 지표만 만듭니다.

---

## 3일 키트 쓰는 순서 (함께 남겨 둔 도구)

1. **무엇을 정하나요?** — 주제 7개 중 하나
2. **내 상황에 맞는 조건 1~3개** — 조건 칩 또는 “부모님 선물”처럼 한 줄 적어 **가까운 조건 찾기**
3. **언제까지 정하나요?** — 결정하는 날(기본 3일 뒤). Day 1 = D-3, Day 2 = D-2, Day 3 = D-1 저녁 8시
4. **3일 실험 키트 만들기** — Day 1 그냥 묻기 → Day 2 조건 붙여 묻기 → Day 3 조건 하나 바꿔 묻기(1위가 가장 크게 바뀌는 다른 조건)
5. 각 날 카드: 질문 복사 → 내 AI에 붙여넣기 → ‘물어봤어요’ 체크 → 내 AI 답 기록(localStorage) → **GenRank 6곳 후보와 자동 대조**(`updateMatch`)
6. **3일 일정(.ics)** 3 VEVENT · **결정 카드 PNG**(1080×1350) · 공유 주소 `/kit/?topic=…&c=…&d=…` · 내 실험 일지 `/notes/`

---

## 완성도

- **정적 HTML 252쪽** — 홈 1 · 내 1위 찜 1 · 3일 키트 1+주제별 7 · 주제 7 · 조건 관찰 시트 53 · 비교 노트 178 · 증거 자료 1 · 내 실험 일지 1 · how 1 (+`404.html`). 모든 내용이 첫 HTML에 있고, JavaScript는 스위치·조건 바꾸기·찜·기록·자동 대조·.ics·PNG·공유를 담당합니다(브라우저에서 API를 부르지 않음).
- **휴대폰 화면** — 모바일 우선(최대 720px, 480px 이하 전용 규칙), 44~46px 터치 영역, `clamp()` 글자 크기, 가로 스크롤 주제 칩, `word-break: keep-all`, 480px 이하 상단 내비 12.5px·스위치 행 74px 열, HTML 안 `<style>`에도 규칙 포함.
- **디자인** — 이모지 아이콘·상자 격자·색 띠 카드·그라데이션·유리 상자 없이, 종이색 바탕(`#f6f1e8`)에 활자(큰 숫자, 괘선 목록, 인용문, 작은 잉크 배지)만 사용. 위 실캡처 5장이 실제 화면입니다. 스위치는 종이 위의 ‘딸깍’ 손잡이(주홍 노브)입니다.
- **키보드·접근성** — 건너뛰기 링크, 포커스 링, `aria-current`, `aria-pressed`, `role="switch"`/`aria-checked`, `aria-live`, 라벨 있는 버튼·선택칸. **모션 배려**(`prefers-reduced-motion`), **인쇄**.
- **테스트** — `tests/test_data.py` **22개 테스트**: 스냅샷 정합성, 인용 출처 지표, 민감도 지수 계산, 모든 비교 쌍 계산, 3일 키트 계산, 정적 페이지 내용(홈 v8·`/watch/`·키트·주제·조건·비교 노트·증거 자료·일지·how·sitemap 252), 홈 첫 화면 비교 어휘 부재, 조건 스위치·찜 스크립트(`switch.js`·`watch.js`·`switch_data.js`·`data/history.json`), `.ics` 예시(3일 키트 3 VEVENT · 주간 확인 RRULE), 키트·lab 문자열, 워크플로·실행 스크립트, README 화면 PNG 존재, **저장소 전체에 API 키 문자열(`grk_`)이 없는지**.
- **기록** — localStorage에만 저장(서버 없음), `/notes/`에서 키트 기록·조건 질문 노트, `/watch/`에서 찜한 1위, 삭제 가능.
- **공유·검색** — 페이지마다 `title`·`description`·`canonical`·`og:image`(홈 `og.png`, 주제·키트 예시는 주제별 `og-{key}.png`), JSON-LD(WebSite·CollectionPage·ItemList·WebPage), `sitemap.xml`, `robots.txt`, `404.html`.
- **시연 영상** — https://youtu.be/8KP2sbwXlKU (YouTube `@파이누나` 공개, 2분 26초 — 3일 실험 키트 시점에 촬영한 영상입니다. v8 조건 스위치·찜은 위 실캡처와 첫 화면으로 확인해 주세요).
- **AI 도구 사용 내역 (규칙에 따른 공개)** — AI 코딩 도우미(Claude 기반 비서, Pickle): 기획 정리, `snapshot.py`·`lab_metrics.py`·프론트엔드 코드·문구 초안, 테스트, 영상 나레이션 보조. 사람(참가자): 공모전 확인·참가 등록, 방향 선택, 검토·수정 요청, 제출 결정. 외부 이미지·음악·폰트 등 남의 창작물 없음. 화면의 브랜드명·순위·인용문은 모두 GenRank.com API가 기록한 실제 AI 답변입니다.

### 심사 증거 — 1초 확인 (파일:행)

| 확인할 것 | 어디서 |
|---|---|
| API 호출(인증·재시도·429) | `snapshot.py` L34–54 `api_get` |
| 실제 호출문 (`/models`, `/categories/{key}/questions`, `/questions/results`, `/rankings`, `/entities/{id}`, `/methodology`, `/runs`) | `snapshot.py` L264 · L464 · L477 · (그 밖의 호출) |
| 주간 1위 기록(4주) | `snapshot.py` L163 `week_top1`, L464–481 `hist_top` → `data/history.json` |
| 주간 통계(64%·18.9%·AI별 변경률) | `snapshot.py` L176 `weekly_stats_from` → `data/data.json` `meta.weekly_stats` |
| 응답 원문 정규식 통계(취소·환불 1편 등) | `snapshot.py` `TEXT_PATTERNS`(L155~) · `meta.response_stats` |
| 인용 출처(`citations`) 읽기 | `snapshot.py` L139 `pick_sources`, L397 `sources = pick_sources(resp)` |
| 조건 스위치 (계산·그리기·진동) | `build_site.py` L162 `switch_counts`, L171 `sw_rows_html`, L187 `build_switch_widget` / `assets/switch.js` L18 `counts`, L45 `init`, L115–118 `data-sw-toggle`+`navigator.vibrate` |
| 스위치 데이터(브라우저 재계산용) | `build_site.py` L224 `build_switch_data_js` → `assets/switch_data.js` |
| 내 1위 찜 (4주 도장 줄·주간 .ics) | `assets/watch.js` L28 `stampsOf`, L61 `renderBoxes`, L93 `buildIcs`(L111 `RRULE`) · `build_site.py` L788 `build_watch_section`, L808 `build_watch_page`, L2049 `build_example_watch_ics` |
| 이번 주 발견 6가지 | `build_site.py` L660 `build_findings` (홈 첫 HTML) |
| 3일 키트 세 질문·Day 3 조건 고르기 | `build_site.py` `pick_alt`·`kit_questions` / `assets/kit.js` `pickAlt`, `kitQuestions` |
| 내 AI 답 ↔ GenRank 후보 자동 대조 | `assets/kit.js` L267 `updateMatch` · 카드의 `[data-kit-match]` |
| 3일 일정(.ics, 일정 3개) · 결정 카드 PNG | `assets/kit.js` `buildKitICS`·`drawKitCard` / `assets/example-kit.ics` |
| 빈 결과 안내(측정 안 된 입력 → 대안 3개) | 홈·`/kit/` 첫 HTML의 빈 결과 예시 · `assets/kit.js` `[data-kit-find]` 처리부 |
| 느린 응답·실패 안내 (8초/1.5초) | `assets/app.js` L156 `checkSnapshot` (AbortController) |
| 주간 갱신·주별 보관 | `weekly-refresh.sh`, `crontab.example`, `docs/ci/weekly-snapshot.yml`, `snapshot.py` → `data/weeks/{측정 주}.json` |
| 반응형·디자인 토큰 | `assets/style.css` (v8 블록 605행~), README 위 실캡처 5장(`docs/`) |
| API 키 없음 | `snapshot.py` L35 `os.environ.get("GENRANK_API_KEY")` · `tests/test_data.py` `test_no_api_key_in_repo` |
| 테스트 | `python3 -m unittest tests/test_data.py -v` (22개) |

---

## 화면 구조 (정적 페이지 · 각기 다른 주소)

- `/` **홈** — 히어로, **조건 스위치 위젯(7개 주제·두 조건 선택·스위치·6곳 1위 rows·바뀜 배지)**, 이번 주 발견 6가지, **내 1위 찜(4주 도장 줄)**, 빈 결과 안내 예시, 3일 실험 키트 안내, 참고 증거 미리 보기, 주제 7개, 만든 사람의 관점
- `/watch/` **내 1위 찜** — 찜한 1위 목록(4주 도장 줄·이번 주 N/6곳·다음 확인일), 주간 확인 .ics(예시 파일 + 내 목록으로 내려받기), 이번 주 발견(1위는 일주일이면 바뀝니다), 찜하는 방법
- `/kit/` **3일 실험 키트** — 위젯, 빈 결과 안내 예시, .ics 3일 일정 안내, 기록·결정 카드 안내, 증거 자료 링크
- `/kit/{주제}/` **주제별 3일 키트 예시** 7쪽
- `/t/{주제}/` — 종합 순위 1~3위 + **조건 스위치** + 이 주제의 조건 질문 + 비교 노트 목록
- `/c/{조건 질문}/` — 질문, 조건 민감도 관찰 시트, 6곳 AI별 1위 갈림판, 증거(후보·인용문·인용 출처), **후보 ☆ 찜**, 내 AI 노트, 3일 키트 링크
- `/ab/{주제}/{A}--vs--{B}/` — 두 질문 비교 노트 178쪽
- `/lab/` **증거 자료** · `/notes/` **내 실험 일지** · `/how/` **호출 코드와 계산식**(v8 주간 기록·스위치 코드 포함)
- 예전 해시 주소(`#/c/…`, `#/t/…`, `#/notes`)로 들어와도 새 주소로 넘어갑니다.

---

## 지켜야 할 규칙에 대한 확인

- 직접 만든 작품입니다(다른 공모전 수상작·의뢰·협찬 없음).
- 화면에 **출처: GenRank.com**을 적었습니다.
- AI 추천 순위를 품질이나 판매 순위처럼 말하지 않았습니다. 협찬·광고 없음.
- 제출한 저장소와 시연 영상은 결과 발표일까지 공개로 둡니다.
- API 키는 저장소·화면에 없고, 사이트 화면을 긁지 않았습니다(API v2만 사용). 지수 전체를 다시 배포하지 않습니다(선택한 7개 주제·53개 조건의 집계·인용과 파생 지표만 표시).
- 스타·조회수·좋아요를 조작하지 않습니다.

---

## 실행 방법 (차례대로)

필요한 것: Python 3.10 이상(표준 라이브러리만 사용, 추가 설치 없음), 인터넷 연결은 새 스냅샷을 만들 때만.

```bash
# 1. 받기
git clone https://github.com/pinuna/conditionmun.git
cd conditionmun

# 2. 이미 만들어 둔 사이트 열기 — 정적 HTML이라 파일 서버면 충분합니다
python3 -m http.server 8000
#   브라우저에서 http://localhost:8000/  (/watch/ · /kit/ · /c/food-wine-best-wine-gift/ 도 바로)

# 3. 새 스냅샷으로 다시 만들기 (주 1회, 월요일에 새 측정 주가 나올 때)
export GENRANK_API_KEY=발급받은_키      # https://www.genrank.com/api-key 에서 발급, 저장소에는 넣지 않습니다
python3 snapshot.py                    # GenRank API v2 호출 → data/data.json + data/weeks/{측정 주}.json + data/history.json
python3 build_site.py                  # → 정적 HTML 252쪽 + sitemap·robots·og.png·switch_data.js·예시 .ics
#   또는 ./weekly-refresh.sh  (위 과정 + 테스트 + 바뀐 게 있으면 커밋·푸시)

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 22개 테스트
```

자동 갱신: 로컬 cron은 `crontab.example`의 한 줄(`0 10 * * 1 … weekly-refresh.sh`, 매주 월요일 10:00 KST), 원격은 `docs/ci/weekly-snapshot.yml`을 저장소의 `.github/workflows/weekly-snapshot.yml`로 두고 Actions Secrets에 `GENRANK_API_KEY`를 넣으면 같은 절차가 매주 월요일 10:00 KST에 돕니다.

## 파일 구조

```
README.md                          이 문서
snapshot.py                        GenRank.com API v2 호출 → data/data.json + data/weeks/{측정 주}.json + data/history.json
lab_metrics.py                     조건 민감도 지수 · A/B 비교 계산 (공개 계산식)
build_site.py                      data → 정적 HTML 252쪽 + sitemap/robots/og/switch_data.js/kit_data.js/lab_data.js
weekly-refresh.sh                  주간 갱신 실행 스크립트 (월요일 10:00 KST)
crontab.example                    cron 한 줄 예시
docs/ci/weekly-snapshot.yml        GitHub Actions 워크플로 정의 (월요일 10:00 KST)
docs/screen-*.png                  실제 화면 캡처 (390×844 · 1280×900)
index.html  404.html               정적 생성된 홈 · 없는 주소 안내
watch/  kit/  t/  c/  ab/  lab/  notes/  how/   찜 1 · 3일 키트 8 · 주제 7 · 조건 53 · 비교 노트 178 · 증거 자료 · 일지 · 코드 안내
assets/switch.js  switch_data.js   조건 스위치 계산·진동·복사 + 4주 기록 데이터
assets/watch.js                    내 1위 찜: localStorage·4주 도장 줄·주간 확인 .ics
assets/kit.js  kit_data.js         3일 키트 계산·기록·자동 대조·.ics·결정 카드 PNG
assets/lab.js  lab_data.js         증거 자료 계산·비교 노트
assets/app.js  conditions.js       복사·노트·스냅샷 확인
assets/style.css  og*.png  favicon.svg  example-kit.ics  example-experiment.ics  watch-weekly.ics
data/data.json                     스냅샷 원본 (API 응답에서 계산 · meta.weekly_stats · meta.response_stats)
data/history.json                  4주 주간 1위 기록 (2026-11-29~12-20)
data/weeks/2026-12-20.json         주별 보관 스냅샷
scripts/config.json  entity_types.json  weekly-snapshot.workflow.yml
sitemap.xml  robots.txt            검색 색인용
tests/test_data.py                 22개 테스트
```
