# 조건문 — 결정 전 3일 실험 키트

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작 (참가 번호 0218)**
> 배포: https://pinuna.github.io/conditionmun/ · 3일 키트: https://pinuna.github.io/conditionmun/kit/ · 증거 자료: https://pinuna.github.io/conditionmun/lab/ · 저장소: https://github.com/pinuna/conditionmun · 시연 영상: https://youtu.be/8KP2sbwXlKU (YouTube @파이누나, 2분 26초, 공개)

**한 줄 소개 — 결정 전 3일, AI에게 이렇게 물어보세요.**
결정을 앞두고 AI에게 뭐라고 물어야 할지 막막할 때, 내 상황을 **조건**으로 적으면 **3일 동안 차례로 물어볼 질문 카드 3장**(Day 1 그냥 묻기 → Day 2 조건 붙여 묻기 → Day 3 조건 하나 바꿔 묻기)과 **내 AI 답 기록·후보 자동 대조**, **3일 일정(.ics)**, 마지막 날 **‘내 조건 결정 카드’(PNG)** 를 만들어 주는 정적 웹앱입니다. 같은 질문에 **GenRank.com이 6곳 AI에게 실제로 물어 받은 답**(후보·인용문·인용 출처·측정 주)을 **참고 증거**로 붙였습니다.

### 심사용 요약 (맨 위에서 바로 확인)

- **쓴 GenRank.com API v2 경로 — 실제 호출(`snapshot.py`)**: `GET /models?language=ko` → `GET /categories/{key}/questions?language=ko` → `GET /questions/results?language=ko&slugs=…` (응답 원문 response_text·entities·**citations**) → `GET /categories/{key}/rankings?language=ko&limit=10` (조건 없는 종합 1위) → `GET /entities/{id}?language=ko` → `GET /methodology?language=ko`. 호출 함수 `api_get`(`snapshot.py` L34)가 `Authorization: Bearer $GENRANK_API_KEY`로 부르고 결과를 `data/data.json`(+주별 `data/weeks/2026-12-20.json`)에 저장 → `build_site.py`가 정적 HTML 251쪽을 만듭니다. **브라우저는 API를 직접 부르지 않습니다**(키를 화면에 둘 수 없어서).
- **화면의 값은 실제 API 응답에서 계산**: 조건 질문 53개 · 주제 7개 · 후보 313곳 · 인용 756건 · 측정 주 2026-12-20 · 방법론 v7.2. 후보를 가장 높게 꼽은 AI 응답의 `citations`에서 도메인을 꺼내 조건별 ‘인용 출처 N개 도메인·최다 도메인’ 파생(`snapshot.py` L139 `pick_sources`, L397).
- **빈 결과·느림·오류 안내(화면에서 보임)**: 홈과 `/kit/`의 **첫 HTML에 ‘비건 와인’ 빈 결과 예시가 정적으로** 들어 있습니다 — “‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다.” + 대안 조건 3개 링크. 입력칸에 측정되지 않은 상황을 넣으면 같은 안내가 화면에 나타나고(`assets/kit.js` `updateMatch` 옆 빈 결과 처리), 조건 미선택 “조건을 하나 이상 골라 주세요.”, 느린 응답 1.5초·실패 8초(`AbortController`)·오류·404 안내.
- **저장·주간 갱신 절차**: `data/data.json` + `data/weeks/{측정 주}.json` 보관, **매주 월요일 10:00 KST**에 `weekly-refresh.sh`(`crontab.example`: `0 10 * * 1 … weekly-refresh.sh`)가 `snapshot.py`(새 측정 주 재조회) → `build_site.py` → `tests/test_data.py` → 커밋·푸시. 같은 절차의 GitHub Actions 정의는 `docs/ci/weekly-snapshot.yml`(저장소에 `.github/workflows`로 넣으려면 workflows 권한이 필요해 문서로 두고, cron을 기본으로 안내). 사이트 푸터에도 “측정 주 2026-12-20 · 다음 측정 주 2026-12-27 · 매주 월요일 10:00 KST 갱신”을 적고, 홈 첫 화면에는 “다음 새 측정 주 2026-12-27까지 D-4”를 표시합니다.
- **실행 방법 (4줄)**: ① `git clone https://github.com/pinuna/conditionmun.git && cd conditionmun` ② `python3 -m http.server 8000` → http://localhost:8000/ (정적 HTML, 설치 없음) ③ `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py` (또는 `./weekly-refresh.sh`, 
  API v2 → data.json → 정적 251쪽) ④ `python3 -m unittest tests/test_data.py -v` (22개 통과).
- **화면 근거(README 최상단)**: 390×844·1280×900 실캡처 5장(`docs/screen-mobile-home.png`·`screen-mobile-kit.png`·`screen-mobile-day2.png`·`screen-desktop-home.png`·`screen-desktop-kit.png`) + CSS 토큰 — 바탕 `#f6f1e8`·카드 `#fffdf8`·잉크 `#1f1b16`·주홍 `#d9482b`·한선 `#e2d7c5`·최대 폭 720px(좌우 18px)·본문 16px/1.62·`word-break: keep-all`·히어로 h1 `clamp(30px, 8.4vw, 44px)`/1.14/자간 -0.045em·리드 15.5px/1.62·조건 질문 `clamp(23px, 6.4vw, 30px)`·Day 질문 `clamp(19px, 5.2vw, 23px)`·발견 숫자 `clamp(34px, 9vw, 44px)`·버튼 min-height 44px(480px 이하 46px)·radius 999px·카드 radius 14px·패딩 17px·1px 한선·간격 8px 배수·480px 이하 2열 3일 띠·칩 가로 스크롤·640px 이상 규칙 인라인 `<style>` 포함·`prefers-reduced-motion`·인쇄 규칙 (`assets/style.css` v7 블록 447행~).
- **화면(실캡처 5장, `docs/`)**: 390×844 휴대폰 3장(`screen-mobile-home.png`·`screen-mobile-kit.png`·`screen-mobile-day2.png`), 1280×900 데스크톱 2장(`screen-desktop-home.png`·`screen-desktop-kit.png`). 종이색 바탕`#f6f1e8` 위에 잉크 검정 `#1f1b16` 활자, 주홍 `#d9482b`는 강조 단어·강조 칩·Day 배지에만, 1px 한선 `#e2d7c5`. 홈은 한 단 720px로 큰 제목(44px) → 3일 흐름 띠(Day 1→2→3→결정일) → 키트 위젯(주제 칩 7개·조건 칩·날짜) → Day 카드 3장(검정 알약 번호 배지·질문 원문·참고 증거 상자) 순서이고, 휴대폰에서는 칩이 가로로 흐르고 버튼이 46px로 커지며 Day 카드가 세로로 쏰입니다. 이모지·그라데이션·유리 상자·색 띠 카드 없음.
- **테스트**: `python3 -m unittest tests/test_data.py -v` — 22개 통과(스냅샷·인용 지표·민감도 계산·3일 키트 질문·정적 페이지·빈 결과 안내·키 없음 검사 포함).

---

## 실제 화면 (390×844 · 1280×900 실캡처)

| 휴대폰 390px — 홈 첫 화면(히어로·3일 흐름·키트 위젯) | 휴대폰 390px — 3일 키트(Day 1 + 참고 증거) | 휴대폰 390px — Day 2 참고 증거(후보·인용문·출처) |
|---|---|---|
| ![휴대폰 홈](docs/screen-mobile-home.png) | ![휴대폰 3일 키트](docs/screen-mobile-kit.png) | ![휴대폰 Day 2 증거](docs/screen-mobile-day2.png) |

| 데스크톱 1280px — 홈 | 데스크톱 1280px — 3일 키트 페이지 |
|---|---|
| ![데스크톱 홈](docs/screen-desktop-home.png) | ![데스크톱 3일 키트](docs/screen-desktop-kit.png) |

위 5장은 배포 페이지를 헤드리스 Chrome으로 캡처한 PNG입니다(`docs/`). 화면 토큰은 `assets/style.css`(v7 블록 447행~ `/* v7: 결정 전 3일 실험 키트 */`): 바탕 `#f6f1e8` · 카드 `#fffdf8` · 잉크 `#1f1b16` · 주홍 `#d9482b` · 괘선 `#e2d7c5` · 글꼴 시스템 산세리프(Pretendard 우선), 본문 16px/1.62·`word-break: keep-all`, 최대 폭 720px, 480px 이하 전용 규칙(버튼 46px·3일 띠 2열·칩 가로 스크롤), 640px 이상 규칙은 `<head>` 인라인 `<style>`에도 포함, `prefers-reduced-motion`·인쇄 규칙 포함.

---

## 왜 이 형식인가 — 만든 사람의 관점

- **“AI는 조건을 말하지 않으면 ‘평균의 답’을 하고, 조건을 말하면 ‘각자의 답’을 한다.”** 순위표를 다시 그리는 대신, **3일 동안 AI에게 차례로 물어볼 질문**을 드립니다. Day 1에 기준선(그냥 묻기)을 받고 → Day 2에 내 조건을 붙여 묻고 → Day 3에 조건 하나를 바꿔 물으면, 같은 AI라도 답이 어떻게 달라지는지 내 눈으로 볼 수 있습니다.
- **개인 결과가 화면의 주인공입니다.** 같은 주제·같은 조건이라도 결정하는 날·내 AI가 한 답·최종 선택이 달라 3일 키트와 결정 카드가 전부 달라집니다. 공유 주소(`/kit/?topic=…&c=…&d=YYYY-MM-DD`)로 같은 키트를 다시 열 수 있고, 내 ChatGPT·Claude·Gemini 답을 기록하면 **GenRank 6곳 후보와 겹치는지 자동으로 대조**해 줍니다(“GenRank 6곳 후보와 겹침: …” / “GenRank 6곳 후보 밖의 답 — 내 AI만의 추천”).
- **GenRank.com 6곳 AI 데이터는 키트 안의 ‘참고 증거 한 장’입니다.** Day 2·Day 3 카드에는 GenRank.com이 **같은 질문을 실제로 6곳 AI에게 물었을 때의 기록**(질문 원문, 상위 후보, 실제 답변 인용문, AI가 인용한 출처, 인용 출처 개수, 조건 없는 종합 1위의 생존 여부, 측정 주)이 붙습니다.
- 증거 자료 페이지(`/lab/`)와 조건 관찰 시트(`/c/{질문}/`)에는 조건별 기록 전체를 남겨 두었습니다.

---

## 이번 주 GenRank.com 데이터에서 찾은 사실

`data/data.json` + `data/history.json`(2026-12-20 주 · 4주 2026-11-29~12-20 · 53개 조건 질문 · 답변 318편)에서 계산한 값입니다.

1. **64% — 같은 질문, 같은 AI인데 다음 주에 1위가 바뀝니다.** 4주 기록에서 이번 주와 지난주에 모두 1위를 꼽은 (질문·AI) **790쌍** 가운데 지난주와 같은 1위를 말한 건 **281쌍(35.6%)**뿐입니다. 4주 내내 같은 1위를 지킨 (질문·AI)은 **244쌍 중 46쌍(18.9%)**. AI별 주간 변경률: 네이버 AI 브리핑 56% · Gemini 57% · Claude 63% · 네이버 AI탭 64% · GPT 71% · 구글 AI 개요 75%. 지난주→이번 주에 1위가 하나라도 바뀐 질문은 **53/53개**(6곳 모두 바꾼 질문 6개), 4주 동안 1위 자리에 오른 서로 다른 후보는 533곳입니다.
2. **0개 — 6곳 AI가 같은 질문에 함께 인용한 출처 도메인은 0개 (4주 내내).** 이번 주 6곳의 답 318편이 단 인용은 **1,560건 · 496개 도메인**, 질문별로 합치면 **834개 도메인**인데 6곳 모두가 같이 인용한 도메인은 하나도 없습니다(4주 모두 0개). 가장 많이 인용된 곳은 **blog.naver.com(275회)**이고 인용의 **42%**는 네이버 도메인, **네이버 AI탭**이 단 링크 398개 중 **381개(96%)**가 네이버 안이었으며 Claude(0/234) · GPT(0/122) · Gemini(1/268)는 네이버 링크가 0~1건이었습니다.
3. **1 / 318편 — AI는 ‘취소·환불’을 말해 주지 않습니다.** 53개 질문에 대한 6곳의 답 318편 가운데 ‘취소’나 ‘환불’을 한 번이라도 말한 답은 **1편**, ‘영업시간·휴무’를 말한 답도 **1편**, 금액(원)을 말한 답은 **106편(33%)**, 인용 출처를 하나도 달지 않은 답은 34편입니다.
4. **5.65 / 5.71 — 조건 하나를 바꾸면 6곳 중 평균 5.65곳의 1위가 바뀝니다.** 같은 주제의 조건 두 개를 견준 **178쌍**에서 계산. 와인 ‘부모님 선물’ ↔ ‘편의점에서’는 6곳 모두 1위가 바뀌고 함께 오른 후보가 0곳이었습니다.
5. **1 / 53 — 6곳 AI가 같은 후보를 1위로 꼽은 조건은 ‘합리적 네트워크 치과’(유디치과) 하나뿐.** 4곳 이상이 같은 후보를 1위로 꼽은 조건도 8개(15%)뿐, 최다 1위 득표가 1곳뿐인 조건이 **30개(57%)**입니다. 6곳이 1위로 꼽은 후보 **192곳 중 160곳(83%)은 단 한 곳의 AI만** 꼽았습니다(1위 260표 중 177표).
6. **32 / 53 (60%) — 조건을 붙이면 ‘종합 1위’가 사라졌습니다.** 조건 없이 물었을 때의 GenRank 종합 1위 ‘몬테스 알파 카베르네 소비뇽’(와인)은 ‘편의점에서’·‘입문자’ 조건 질문에서는 6곳 AI 답변에 **한 번도** 나오지 않았습니다. 1위 자리를 지킨 조건은 **16개(30%)**뿐이고 5개는 언급만 됐습니다.

---

## 내 1위 찜 — 4주 도장 줄과 일요일 9시 확인 (.ics)

- 조건 페이지(`/c/{질문}/`)의 후보마다 **☆ 찜** 버튼이 있습니다. 누르면 이 기기의 `localStorage`(`conditionmun.watch.v2`)에만 저장됩니다.
- 홈 `#watch`와 `/watch/`에 찜한 후보가 **4주 도장 줄**로 붙습니다 — 각 주에 그 후보를 1위로 꼽은 AI 수(예: 하나 트래블로그 6·6·4·5곳), “이번 주 N/6곳이 1위로 꼽음 · 다음 확인 2026-12-27(일) 09:00”.
- `/watch/#ics`에서 **매주 일요일 9시 반복 .ics**(`assets/watch-weekly.ics` 예시, `RRULE:FREQ=WEEKLY;BYDAY=SU;UNTIL=20270111T000000Z`, 15분 전 VALARM)를 받습니다. ‘내 찜 목록으로 .ics 내려받기’는 찜한 후보 목록을 일정 메모에 넣습니다(`assets/watch.js` `buildIcs`).
- GenRank.com 한국 인덱스는 매주 일요일 새 에디션이 나오고, 같은 질문·같은 AI의 1위는 다음 주에 64% 바뀝니다 — 그래서 ‘AI 1위’는 이번 주까지만 유효합니다.

---

## 쓰는 사람과 여는 순간

| 주제 | 누가, 언제 여나 | 3일 키트가 해 주는 일 |
|---|---|---|
| 와인 | **송년회·집들이·부모님 선물 와인 한 병을 고르는 밤** | Day 1 “와인 추천해 줘” → Day 2 “부모님 선물, 스테이크 페어링 조건에 맞는 와인 추천해 줘” → Day 3 “편의점에서 사기 좋은 와인 추천해 줘”. 참고 증거: ‘부모님 선물’ 후보 3곳·실제 답변 인용문·인용 출처 14개 도메인 |
| 숙소 | **겨울방학, 아이와 갈 숙소를 정하는 부모** | Day 2 ‘아이랑 키즈 리조트, 호캉스’ / Day 3 ‘애견 동반’ — 조건에 따라 후보와 종합 1위 생존이 달라짐 |
| 커피 | 아침 한 잔, 원두 한 봉지 고를 때 | 같은 커피 주제로도 ‘고소한 원두, 홈카페’와 ‘사무실 스틱’의 Day 2·3 질문·증거가 다름 |
| 미용실 | **머리 망치기 싫은 날, 시술을 정하기 전** | ‘손상모 펌, 가격 대비 만족’ 질문과 6곳 AI의 1위 갈림 기록 |
| 강아지 사료 | **우리 강아지에게 맞는 한 봉지를 고를 때** | ‘눈물 자국, 가수분해’ 질문과 종합 1위 ‘로얄캐닌’의 생존 여부 |
| 신용카드 | **연말정산 전에 카드를 정리할 때, 사회초년생이 첫 카드를 만들 때** | ‘사회초년생 첫 카드, 연회비 싼 카드’ 질문과 후보·출처 |
| 치과 | **사랑니가 아프기 전에, 치과를 알아볼 때** | ‘사랑니 발치, 합리적 네트워크 치과’ 질문과 후보 |

첫 화면(홈) 히어로 아래에 **3일 흐름 띠(Day 1 → Day 2 → Day 3 → 결정일)** 와 **‘내 3일 실험 키트 만들기’ 위젯**(서버가 그린 예시 키트 포함)이 있어 설명을 읽지 않아도 바로 쓸 수 있습니다. “매일 저녁 8시 .ics 일정으로 다시 열게 됩니다” 문구로 3일 동안 다시 찾아오는 이유를 첫 화면에 적습니다.

---

## 3일 키트 쓰는 순서

1. **무엇을 정하나요?** — 와인 · 숙소 · 커피 · 미용실 · 강아지 사료 · 신용카드 · 치과 (7개 주제)
2. **내 상황에 맞는 조건 1~3개** — 조건 칩을 누르거나, “부모님 선물”처럼 한 줄 적어 **가까운 조건 찾기**. 주제를 바꾸면 그 주제의 프리셋 조건이 기본으로 골라집니다.
3. **언제까지 정하나요?** — 결정하는 날(기본: 3일 뒤). Day 1 = 결정일 D-3, Day 2 = D-2, Day 3 = D-1 저녁 8시.
4. **3일 실험 키트 만들기** — 누르는 대로 다시 계산됩니다:
   - **Day 1 · 그냥 물어보기** “{주제} 추천해 줘” — 참고 증거: GenRank 종합 순위 1~3위(조건 없이 물었을 때)
   - **Day 2 · 조건 붙여 묻기** 내 조건을 붙인 질문(조건 1개면 GenRank가 실제로 물은 질문 원문 그대로) — 참고 증거: 질문 원문·상위 후보 3곳·실제 답변 인용문·AI가 인용한 출처·인용 출처 N개 도메인·종합 1위 생존 여부·측정 주
   - **Day 3 · 조건 하나 바꿔 묻기** 1위가 가장 크게 바뀌는 다른 조건으로 바꾼 질문 — 참고 증거: 바꾼 조건의 후보 2곳, Day 2 ↔ Day 3에서 6곳 중 몇 곳의 1위가 바뀌는지, 함께 오른 후보 수
5. **각 날 카드에서** — ‘질문 문장 복사’ → 내 ChatGPT·Claude·Gemini에 붙여넣기 → ‘물어봤어요’ 체크 → ‘내 AI가 한 답’ 기록(localStorage). **답을 기록하면 GenRank 6곳 후보와 겹치는 후보를 자동으로 표시**합니다(`updateMatch`, 후보 이름·앞 두 낱말 대조). 진행은 ‘기록한 날 N/3’으로 표시.
6. **3일 일정 캘린더에 넣기 (.ics)** — Day 1·Day 2·Day 3 저녁 8시(KST) 일정 **3개**가 캘린더 앱에 잡힙니다. 일정 메모에 그날 질문·GenRank.com 질문 링크·관찰 시트 주소·공유 주소가 들어갑니다(`assets/kit.js` L350 `buildKitICS`, 예시 파일 `assets/example-kit.ics`).
7. **내 조건 결정 카드 PNG** — 1080×1350 Canvas 2D 카드: 주제·결정일·내가 말한 조건·Day 1·2·3 내 AI 답·내 최종 선택·GenRank 참고 증거·측정 주(`drawKitCard` L395).
8. **공유 주소 복사** — `/kit/?topic=…&c=…&d=YYYY-MM-DD` · **내 실험 일지** `/notes/`에서 이 기기의 키트 기록 모두 보기.

**빈 결과·오류 안내 (홈·`/kit/` 첫 HTML과 화면에서 확인 가능)**

- 홈과 `/kit/`에 **정적으로 들어 있는 빈 결과 예시**: “‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다. 이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: 화이트 · 레드 · 입문자”. 키트 입력칸에 측정되지 않은 상황을 넣으면 같은 안내가 화면에 나타나고, 누르면 그 조건으로 키트를 다시 만듭니다.
- 조건을 하나도 고르지 않고 누르면 “조건을 하나 이상 골라 주세요.” + 안내 문구를 결과 영역에 표시합니다.
- 비교 노트(`/lab/`)에서 두 조건이 같으면 “두 조건이 같습니다. B에서 다른 조건을 고르면…”, 후보가 없는 조건 페이지에는 “이 조건에서 추출된 후보가 없습니다…”, 없는 주소는 `404.html`.
- 페이지를 열면 `assets/app.js` L156 `checkSnapshot`이 `data/data.json`을 **8초 제한(AbortController)** 으로 다시 읽어 1.5초 넘으면 “연결이 느려요”, 실패하면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다”를 띄웁니다. 수집(`snapshot.py`)은 429면 `Retry-After`만큼 기다렸다 다시, 시간 초과·네트워크 오류는 3초 뒤 최대 4번, 4xx·5xx는 멈춥니다(실패해도 기존 `data.json`은 덮어쓰지 않음).

---

## GenRank.com API 활용

**엔드포인트** (v2, `language=ko`, `Authorization: Bearer $GENRANK_API_KEY`)

| 엔드포인트 | 쓰임 |
|---|---|
| `GET /models?language=ko` | 현재 패널(6곳 AI) 확인 — 응답 중 현재 패널·최신 측정 주의 답변만 사용 |
| `GET /categories/{key}/questions?language=ko` | 주제별 활성(`active`) 조건 질문 목록과 질문 원문 |
| `GET /questions/results?language=ko&slugs=…` | 조건 질문별 **6곳 AI 응답 원문(response_text)**, **답변에서 언급된 엔티티와 순서(entities)**, **인용 출처(citations)** |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 조건 없이 물었을 때의 **종합 순위**(Day 1 참고 증거 · 종합 1위 생존 판정) |
| `GET /entities/{id}?language=ko` | 후보의 엔티티 유형 확인(플랫폼·국가·지역 등 비브랜드 제외용, `scripts/entity_types.json` 캐시) |
| `GET /methodology?language=ko` | 방법론 버전 표기(v7.2) |

**화면의 값은 이 응답에서 계산합니다** — 홈·키트·관찰 시트·비교 노트의 후보·인용문·출처·종합 순위는 `data/data.json`(위 응답 집계)뿐이고, 브라우저는 API를 직접 부르지 않습니다(키를 페이지에 둘 수 없기 때문). 데이터 옆마다 “이 값은 GenRank.com API v2 `/questions/results` · `/categories/{key}/questions` · `/categories/{key}/rankings` 응답에서 계산했습니다”와 측정 주 2026-12-20을 적습니다.

**호출 코드 (`snapshot.py` 실제 행 그대로)**

```python
# snapshot.py L34–54 — 실제 실행 코드
def api_get(path: str, retries: int = 4):
    key = os.environ.get("GENRANK_API_KEY", "")      # 키는 환경 변수로만 읽는다 (저장소·화면에 없음)
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path                                  # API = "https://www.genrank.com/api/v2"
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:                        # 한도 초과 → Retry-After 만큼 기다렸다 다시
                wait = int(e.headers.get("Retry-After", "20")) + 2
                time.sleep(wait)
                continue
            raise                                    # 4xx·5xx → 원인을 그대로 보여 주고 멈춤
        except Exception:                            # 시간 초과·네트워크 오류 → 3초 뒤 다시 (최대 4번)
            if attempt == retries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("API 요청 실패: " + path)

# snapshot.py L235·259·264·267·362·457 — 실제 호출문 그대로
models_resp = api_get("/models?language=ko")
qresp = api_get(f"/categories/{urllib.parse.quote(tkey)}/questions?language=ko")
res = api_get("/questions/results?language=ko&slugs=" + ",".join(order))
rk = api_get(f"/categories/{urllib.parse.quote(tkey)}/rankings?language=ko&limit=10")
d = api_get(f"/entities/{eid}?language=ko")
meth = api_get("/methodology?language=ko")
```

**인용 출처(`citations`)를 읽어 파생 지표로 씁니다 — `snapshot.py` L139 `pick_sources`, L397 `sources = pick_sources(resp)`**

```python
# snapshot.py L139–152 — 응답의 citations에서 도메인을 꺼내 후보의 sources로 저장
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

# snapshot.py L390–400 — 후보를 가장 높게 꼽은 AI의 응답에서 인용문과 출처를 꺼낸다
if a["best_model"]:
    resp = a["best_model"]["response"]
    quote = extract_quote(resp.get("response_text", ""), a["name"])
    sources = pick_sources(resp)
...
cands.append({..., "quote": quote, "quote_by": ..., "sources": sources})

# build_site.py L58–76 — 조건마다 인용 출처 파생 지표(도메인 수·최다 도메인)
_dom = Counter()
for _cd in _c["candidates"]:
    if _cd.get("sources"):
        for _s in _cd["sources"]:
            _dom[_s["domain"]] += 1
CITE[_t["key"]][_c["slug"]] = {
    "n_domains": len(_dom),                      # 이 조건 후보들의 답변이 인용한 도메인 수
    "top_domain": _dom.most_common(1)[0][0],     # 가장 많이 인용된 출처
    "top_count": _dom.most_common(1)[0][1],
}
```

**3일 키트의 세 질문을 고르는 코드 — `build_site.py` L234 `pick_alt`, L247 `kit_questions` (같은 규칙이 `assets/kit.js` L78 `pickAlt`, L88 `kitQuestions`에도 그대로)**

```python
# build_site.py L247 — Day 1(그냥 묻기) · Day 2(조건 붙여 묻기) · Day 3(조건 하나 바꿔 묻기)
def kit_questions(t, sel):
    p = sel[0]
    q1 = f"{t['name']} 추천해 줘"
    if len(sel) == 1:
        q2 = p["text"]                                  # GenRank가 실제로 물은 질문 원문
    else:
        q2 = ", ".join(c["label"] for c in sel) + f" 조건에 맞는 {t['name']} 추천해 줘"
    alt = pick_alt(t, p)                                # 1위가 가장 크게 바뀌는 다른 조건
    return q1, q2, alt["text"], alt

# build_site.py L234 — Day 3에 바꿔 볼 조건
def pick_alt(t, c0):
    best = None
    for c2 in t["conditions"]:
        if c2["slug"] == c0["slug"]:
            continue
        d = L.ab_diff(c0, c2, PANEL_ORDER)
        k = (d["flips"] == d["n_compared"], d["flips"], -len(d["common"]))
        if best is None or k > best[0]:
            best = (k, c2)
    return best[1]
```

**활용한 데이터 축 (둘 이상을 읽어 씀)**

- **질문(조건)별 차이** — 같은 주제라도 조건 질문마다 6곳 AI의 답이 다르다 (Day 2·Day 3 질문과 참고 증거)
- **AI 서비스별 1위 차이** — 후보별 모델 순위에서 AI별 1위 후보를 뽑아 비교 노트·관찰 시트에 씀
- **인용 출처(citations)** — 각 후보를 꼽은 AI 답변이 실제로 링크한 도메인 → 조건별 “인용 출처 N개 도메인 · 최다 도메인”
- **종합 순위와의 대조** — 조건 없이 물었을 때의 종합 1위가 이 조건에서 살아남았는지 (Day 2 증거의 한 줄)
- **측정 주** — 화면·푸터·.ics·결정 카드에 2026-12-20 주 명시, 다음 측정 주 2026-12-27 안내
- **다른 데이터·기능과 엮기** — ① **3일 일정(.ics, 일정 3개)**: 캘린더 앱에 Day 1·2·3 ② **기록(localStorage)**: 체크·내 AI 답·최종 선택 ③ **내 AI 답 ↔ GenRank 후보 자동 대조** ④ **결정 카드 PNG(Canvas 2D, 1080×1350)** ⑤ **공유 주소**(`/kit/?topic=&c=&d=`) ⑥ **내 실험 일지**(`/notes/`) ⑦ **되돌아오는 3일 구조**(D-3·D-2·D-1·결정일)

**증거 자료 페이지(`/lab/`, `/c/{질문}/`, `/ab/…`)** — 조건 민감도 지수(0~100)와 조건 A vs B 비교 노트 178쪽, 53개 조건 기록을 남겨 두었습니다. 계산식: `100 × [0.50 × (1 − 6곳 중 최다 1위 득표 ÷ 6) + 0.25 × (종합 1위가 이 조건 답변에 없으면 1) + 0.25 × (서로 다른 1위 후보 수 ÷ 6)]` (`lab_metrics.py`, 예: 와인 ‘부모님 선물’ = 67점 갈림).

---

## 데이터 처리 · API 키

```
snapshot.py     # API → data/data.json 스냅샷 + data/weeks/{측정 주}.json 주별 보관 (실행 시에만 GENRANK_API_KEY 환경 변수 사용)
lab_metrics.py  # data.json → 조건 민감도 지수 · A/B 비교 계산 (순수 함수)
build_site.py   # data.json → 정적 HTML 251쪽 + kit_data.js·lab_data.js·conditions.js·sitemap·robots·og·예시 .ics
weekly-refresh.sh                    # 주간 갱신 실행 스크립트 (snapshot → build → test → commit/push, 월요일 10:00 KST)
crontab.example                      # cron 한 줄: 0 10 * * 1 … weekly-refresh.sh
docs/ci/weekly-snapshot.yml          # GitHub Actions 워크플로 정의 (매주 월요일 10:00 KST, workflow_dispatch 수동 실행)
scripts/config.json                  # 주제·조건 이름·제외 규칙·패널 표시 설정
scripts/entity_types.json            # 엔티티 유형 캐시(플랫폼·국가 등 비브랜드 후보 제외)
data/data.json                       # 스냅샷 원본 (정적 페이지와 assets/*.js가 여기서 만들어짐)
data/weeks/2026-12-20.json           # 주별 보관 스냅샷 (snapshot.py가 새 주마다 같은 형식으로 저장)
assets/kit.js                        # 3일 키트: 다시 계산·기록(localStorage)·후보 자동 대조·.ics 3일·결정 카드 PNG·빈 결과 안내·공유 주소
assets/kit_data.js                   # 브라우저 키트 계산용 데이터 (질문 원문·후보·인용문·출처·인용 지표) — 빌드 산출물
assets/lab.js                        # 증거 자료: 조건 고르기·관찰 요약·비교 노트·.ics
assets/app.js                        # 복사·조건 질문 노트(localStorage)·조건 카드 PNG·스냅샷 확인(8초/1.5초/실패)
assets/lab_data.js · conditions.js   # 브라우저 계산용 지표·조건 색인 (빌드 산출물)
assets/style.css · og*.png · favicon.svg · example-kit.ics · example-experiment.ics
```

- **정적 생성(SSG)**: 결과가 모두 **첫 HTML 안에** 들어갑니다(JavaScript 없이도 읽힘). 홈 첫 HTML에도 예시 3일 키트(Day 1·2·3 질문·참고 증거)와 빈 결과 예시가 그대로 있습니다. 검색엔진이 조건 질문·후보·인용문·인용 출처·키트 예시를 읽고, 페이지마다 `title`·`meta description`·`canonical`·`og:image`·JSON-LD가 다릅니다.
- **주소**: `/` 홈 · `/kit/` 3일 키트 · `/kit/{주제}/` 주제별 키트 예시 7 · `/t/{주제}/` 7 · `/c/{조건 질문}/` 53 · `/ab/{주제}/{A}--vs--{B}/` 비교 노트 178 · `/lab/` 증거 자료 · `/notes/` 내 실험 일지 · `/how/` 코드와 계산식 · `404.html`. `sitemap.xml`(251 URL)과 `robots.txt`(전체 허용).
- **API 키는 저장소와 화면에 없습니다.** `snapshot.py`는 환경 변수 `GENRANK_API_KEY`만 읽고 응답을 가공해 정적 JSON으로 저장합니다. 저장소 전체에 키 형태 문자열(`grk_…`)이 없음을 `tests/test_data.py`가 검사합니다.
- **응답 저장·주별 보관·갱신**: 측정 주마다 `data/data.json`(최신)과 `data/weeks/{측정 주}.json`(보관)으로 저장하고, 화면은 이 JSON만 읽습니다. 매주 월요일 10:00 KST에 `weekly-refresh.sh`가 `snapshot.py` → `build_site.py` → 테스트 → 커밋·푸시를 합니다(로컬은 `crontab.example`, 원격은 `docs/ci/weekly-snapshot.yml`).
- **후보 집계 규칙**: 현재 패널 6곳의 응답 중 그 질문의 최신 측정 주 응답만 사용. 후보 정렬은 ① 1위로 꼽힌 AI 수 ② 언급한 AI 수 ③ 평균 순위. 같은 이름(괄호 제외) 중복은 하나로 합치고, 플랫폼·국가·지역 등 비브랜드 엔티티는 제외합니다. 각 조건의 상위 후보 6곳.
- **인용문**: 후보를 가장 높게 꼽은 AI의 `response_text`에서 후보 이름이 나온 첫 문장을 마크다운 기호만 벗기고 잘라냅니다.
- **수정·삭제 없음**: GenRank 응답을 변형하거나 순위를 다시 매기지 않고, 집계·인용과 공개된 계산식에 따른 파생 지표만 만듭니다.

---

## 완성도

- **정적 HTML 251쪽** — 홈 1 · 3일 키트 1+주제별 7 · 주제 7 · 조건 관찰 시트 53 · 비교 노트 178 · 증거 자료 1 · 내 실험 일지 1 · how 1 (+`404.html`). 모든 내용이 첫 HTML에 있고, JavaScript는 조건·날짜 바꾸기·기록·자동 대조·.ics·PNG·공유를 담당합니다(브라우저에서 API를 부르지 않음).
- **휴대폰 화면** — 모바일 우선(최대 720px, 480px 이하 전용 규칙), 44~46px 터치 영역, `clamp()` 글자 크기, 가로 스크롤 조건 칩, `word-break: keep-all`, Day 카드·증거 블록의 좁은 화면 배치(HTML 안 `<style>`에도 규칙 포함), 3일 흐름 띠 2열 전환.
- **디자인** — 이모지 아이콘·상자 격자·색 띠 카드·그라데이션·유리 상자 없이, 종이색 바탕(`#f6f1e8`)에 활자(큰 숫자, 괘선 목록, 인용문, 작은 잉크 배지)만 사용. 위 실캡처 5장이 실제 화면입니다.
- **키보드·접근성** — 건너뛰기 링크, 포커스 링, `aria-current`, `aria-pressed`, `aria-live`, 라벨 있는 버튼·입력칸. **모션 배려**(`prefers-reduced-motion`), **인쇄**(내비·버튼 숨김, Day 카드 안 나뉨).
- **테스트** — `tests/test_data.py` **22개 테스트**: 스냅샷 정합성(주제·조건·후보·모델 수·측정 주·금지 후보·인용문 길이), 인용 출처 지표(후보의 sources·도메인 수), 민감도 지수 계산(‘부모님 선물’ 67점·갈림), 모든 비교 쌍 계산, 3일 키트 계산(`kit_questions`·`pick_alt`: Day 1 “와인 추천해 줘”, Day 2 조건 붙인 질문, Day 3 ‘편의점에서’), 정적 페이지 내용(홈·키트 8·주제·조건·비교 노트·증거 자료·일지·how·sitemap 251), 홈 첫 화면 비교 어휘 부재, 빈 결과 안내 문구·자동 대조(`data-kit-match`·`updateMatch`), `.ics` 예시(3 VEVENT), `kit.js` 동작 문자열, 워크플로·실행 스크립트, README 화면 PNG 존재, **저장소 전체에 API 키 문자열(`grk_`)이 없는지**.
- **기록** — localStorage에만 저장(서버 없음), `/notes/`에서 키트 기록·조건 질문 노트 모아 보기, 삭제 가능.
- **내 AI 답 ↔ GenRank 후보 자동 대조** — Day 1은 종합 1~3위, Day 2·3은 그 조건의 후보 이름과 내 AI 답을 대조해 “GenRank 6곳 후보와 겹침: OO” / “GenRank 6곳 후보 밖의 답 — 내 AI만의 추천”을 카드 아래에 표시(`assets/kit.js` L267 `updateMatch`).
- **공유·검색** — 페이지마다 `title`·`description`·`canonical`·`og:image`(홈 `og.png`, 주제·키트 예시는 주제별 `og-{key}.png`), JSON-LD(WebSite·CollectionPage·ItemList), `sitemap.xml`, `robots.txt`, `404.html`.
- **시연 영상** — https://youtu.be/8KP2sbwXlKU (YouTube `@파이누나` 공개, 2분 26초). 홈→3일 키트 Day 1·2·3→이번 주 발견→결정 카드 순서로 실제 화면을 보여 줍니다(`work/genrank/video/v4` 파이프라인, 내레이션 TTS, 영상 속 화면은 위 실캡처와 같은 배포 페이지).
- **AI 도구 사용 내역 (규칙에 따른 공개)** — AI 코딩 도우미(Claude 기반 비서, Pickle): 기획 정리, `snapshot.py`·`lab_metrics.py`·프론트엔드 코드·문구 초안, 테스트, 영상 나레이션 보조. 사람(참가자): 공모전 확인·참가 등록, 방향 선택, 검토·수정 요청, 제출 결정. 외부 이미지·음악·폰트 등 남의 창작물 없음(파비콘·공유 그림·화면 캡처는 직접 제작). 화면의 브랜드명·순위·인용문은 모두 GenRank.com API가 기록한 실제 AI 답변입니다.

### 심사 증거 — 1초 확인 (파일:행)

| 확인할 것 | 어디서 |
|---|---|
| API 호출(인증·재시도·429) | `snapshot.py` L34–54 `api_get` |
| 실제 호출문 (`/models`, `/categories/{key}/questions`, `/questions/results`, `/rankings`, `/entities/{id}`, `/methodology`) | `snapshot.py` L235 · L259 · L264 · L267 · L362 · L457 · L464 · L477 |
| 인용 출처(`citations`) 읽기 | `snapshot.py` L139 `pick_sources`, L397 `sources = pick_sources(resp)` |
| 조건별 인용 출처 파생 지표 | `build_site.py` L58–76 (`CITE[...]`), L426 `ev_day2`, L440 `ev_day3` |
| 3일 키트 세 질문·Day 3 조건 고르기 | `build_site.py` L234 `pick_alt`, L247 `kit_questions` / `assets/kit.js` L78 `pickAlt`, L88 `kitQuestions` |
| 3일 키트 화면 그리기·기록·진행 | `build_site.py` L454 `render_kit` / `assets/kit.js` L171 `renderKit`, L295 `restoreState` |
| 내 AI 답 ↔ GenRank 후보 자동 대조 | `assets/kit.js` L267 `updateMatch` · 카드의 `[data-kit-match]` |
| 3일 일정(.ics, 일정 3개) | `assets/kit.js` L350 `buildKitICS` / `build_site.py` L1945 `build_example_kit_ics` / `assets/example-kit.ics` |
| 주간 1위 기록(4주) | `snapshot.py` L163 `week_top1` · `data/history.json` → `assets/watch_data.js` |
| 주간 통계(64%·18.9%·AI별 변경률) | `snapshot.py` L176 `weekly_stats_from` → `data/data.json` `meta.weekly_stats` |
| 내 1위 찜 (4주 도장 줄·주간 .ics) | `assets/watch.js` `stampsOf`·`buildIcs`(`RRULE`) · `build_site.py` L698 `build_watch_section`·L718 `build_watch_page` · `assets/watch-weekly.ics` |
| 내 조건 결정 카드 PNG (1080×1350) | `assets/kit.js` L395 `drawKitCard` (Canvas 2D) |
| 빈 결과 안내(측정 안 된 입력 → 대안 3개) | 홈·`/kit/` 첫 HTML의 빈 결과 예시 · `assets/kit.js` `[data-kit-find]` 처리부 · `tests/test_data.py` |
| 느린 응답·실패 안내 (8초/1.5초) | `assets/app.js` L156 `checkSnapshot` (AbortController) |
| 주간 갱신·주별 보관 | `weekly-refresh.sh`, `crontab.example`, `docs/ci/weekly-snapshot.yml`, `snapshot.py` → `data/weeks/{측정 주}.json` |
| 반응형·디자인 토큰 | `assets/style.css` (v7 블록 447행~), README 위 실캡처 5장(`docs/`) |
| API 키 없음 | `snapshot.py` L35 `os.environ.get("GENRANK_API_KEY")` · `tests/test_data.py` `test_no_api_key_in_repo` |
| 테스트 | `python3 -m unittest tests/test_data.py -v` (22개) |

---

## 화면 구조 (정적 페이지 · 각기 다른 주소)

- `/` **홈** — 히어로, **3일 흐름 띠**, **내 3일 실험 키트 만들기 위젯(예시 키트 포함)**, **빈 결과 안내 예시**, 이번 주 발견 5가지, 3일 쓰는 순서, 같은 커피 주제 세 사람의 3일 키트, 숫자 원장, 참고 증거 미리 보기, 주제 7개, 만든 사람의 관점
- `/kit/` **3일 실험 키트** — 위젯, 빈 결과 안내 예시, .ics 3일 일정 안내, 기록·결정 카드 안내, 증거 자료 링크
- `/kit/{주제}/` **주제별 3일 키트 예시** 7쪽 — 와인 ‘부모님 선물’ 등 프리셋 키트가 첫 HTML에 정적으로 들어 있음
- `/t/{주제}/` — 종합 순위 1~3위 + 3일 키트 위젯 + 이 주제의 조건 질문(질문 원문·최다 후보·인용 출처) + 비교 노트 목록
- `/c/{조건 질문}/` — 질문, 조건 민감도 관찰 시트(지수·등급·1위 갈림·종합 1위·인용 출처·처방), 6곳 AI별 1위 갈림판, 증거(후보·인용문·인용 출처), ‘종합 1위는?’, 내 AI 노트, **이 질문을 Day 2로 하는 3일 키트 링크**
- `/ab/{주제}/{A}--vs--{B}/` — 두 질문 비교 노트 178쪽: AI별 1위 바뀜/같음, 함께 오른 후보/A에만/B에만
- `/watch/` **내 1위 찜** — 찜한 1위 목록(4주 도장 줄·이번 주 N/6곳·다음 확인일), 주간 확인 .ics(예시 파일 + 내 목록으로 내려받기), 주간 1위 변동 요약
- `/lab/` **증거 자료** — 조건 관찰 요약 위젯, 조건 A vs B 비교 노트 상자, 빈 결과 안내 예시, 민감도 계산식·등급, 53개 조건 기록, .ics 안내
- `/notes/` **내 실험 일지** — 이 기기에 기록한 3일 키트(진행·답·최종 선택)와 조건 질문 노트
- `/how/` **호출 코드와 계산식** — `snapshot.py` 실제 코드(pick_sources·citations 포함), 3일 키트 세 질문 코드, 민감도 공식, 오류 처리, 주간 갱신, 실행 방법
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
#   브라우저에서 http://localhost:8000/  (http://localhost:8000/kit/ · /c/food-wine-best-wine-gift/ · /kit/products-food-wine/도 바로)

# 3. 새 스냅샷으로 다시 만들기 (주 1회, 월요일에 새 측정 주가 나올 때)
export GENRANK_API_KEY=발급받은_키      # https://www.genrank.com/api-key 에서 발급, 저장소에는 넣지 않습니다
python3 snapshot.py                    # GenRank API v2 호출 → data/data.json + data/weeks/{측정 주}.json
python3 build_site.py                  # → 정적 HTML 251쪽 + sitemap·robots·og.png·kit_data.js·예시 .ics
#   또는 ./weekly-refresh.sh  (위 과정 + 테스트 + 바뀐 게 있으면 커밋·푸시)

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 22개 테스트
```

자동 갱신: 로컬 cron은 `crontab.example`의 한 줄(`0 10 * * 1 … weekly-refresh.sh`, 매주 월요일 10:00 KST), 원격은 `docs/ci/weekly-snapshot.yml`을 저장소의 `.github/workflows/weekly-snapshot.yml`로 두고 Actions Secrets에 `GENRANK_API_KEY`를 넣으면 같은 절차가 매주 월요일 10:00 KST에 돕니다.

## 파일 구조

```
README.md                          이 문서
snapshot.py                        GenRank.com API v2 호출 → data/data.json + data/weeks/{측정 주}.json
lab_metrics.py                     조건 민감도 지수 · A/B 비교 계산 (공개 계산식)
build_site.py                      data/data.json → 정적 HTML 251쪽 + sitemap/robots/og/kit_data.js/lab_data.js
weekly-refresh.sh                  주간 갱신 실행 스크립트 (월요일 10:00 KST)
crontab.example                    cron 한 줄 예시
docs/ci/weekly-snapshot.yml        GitHub Actions 워크플로 정의 (월요일 10:00 KST)
docs/screen-*.png                  실제 화면 캡처 (390×844 · 390×1110 · 1280×900)
index.html  404.html               정적 생성된 홈 · 없는 주소 안내
kit/                              3일 실험 키트 (index.html + 주제별 예시 7)
t/  c/  ab/  lab/  notes/  how/   주제 7 · 조건 53 · 비교 노트 178 · 증거 자료 · 일지 · 코드 안내
assets/kit.js  kit_data.js        3일 키트 계산·기록·자동 대조·.ics·결정 카드 PNG
assets/lab.js  lab_data.js        증거 자료 계산·비교 노트
assets/app.js  conditions.js      복사·노트·스냅샷 확인
assets/style.css  og*.png  favicon.svg  example-kit.ics  example-experiment.ics
data/data.json                    스냅샷 원본 (API 응답에서 계산)
data/weeks/2026-12-20.json        주별 보관 스냅샷
scripts/config.json  entity_types.json  weekly-snapshot.workflow.yml
sitemap.xml  robots.txt            검색 색인용
tests/test_data.py                22개 테스트
```
