# 조건문 실험실 — 조건을 바꾸면 6곳 AI의 1위가 어떻게 바뀌는지 재는 실험실

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작 (참가 번호 0218)**
> 배포: https://pinuna.github.io/conditionmun/
> 실험실: https://pinuna.github.io/conditionmun/lab/
> 저장소: https://github.com/pinuna/conditionmun
> 시연 영상: https://youtu.be/FbBkQvKUGDU (YouTube, 1분 58초, 공개 — 조건 민감도 처방전·A/B 맞대결·관찰 시트·빈 결과 안내)

---

> **빠른 안내** — 무엇: GenRank.com이 6곳 AI에게 실제로 물은 **조건 질문 53개**로, 내 상황을 조건 1~4개 고르면 6곳 AI가 얼마나 갈리는지 **‘조건 민감도 지수(0~100)’** 로 계산해 **개인 처방전 · 조건 A/B 맞대결 · 실험 일정(.ics)** 을 만들어 주는 정적 웹사이트(실험실)입니다.
> 실행: `python3 -m http.server 8000` → http://localhost:8000/ (정적 HTML, 설치 없음). 새 스냅샷: `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py` (또는 `./weekly-refresh.sh`).
> API: `https://www.genrank.com/api/v2` (Authorization: Bearer $GENRANK_API_KEY) — `/questions/results`, `/categories/{key}/questions`, `/categories/{key}/rankings`, `/models`, `/methodology`, `/entities/{id}`. 호출 코드는 아래 ‘API를 부르는 코드’와 사이트 `/how/`에 그대로 있습니다.
> GenRank.com 상세 페이지 링크 예: 질문 `https://www.genrank.com/ko-kr/q/food-wine-best-wine-gift` · 브랜드 `https://www.genrank.com/ko-kr/e/몬테스-알파-카베르네-소비뇽` · 주제 `https://www.genrank.com/ko-kr/c/products-food-wine` (홈·실험실·주제·조건·맞대결 화면과 처방전마다 링크).
> 주간 자동 갱신: `weekly-refresh.sh` (루트 실행 스크립트) · `docs/ci/weekly-snapshot.yml` (매주 월요일 10:00 KST GitHub Actions용) · `crontab -e`에 `0 10 * * 1 /path/conditionmun/weekly-refresh.sh` 한 줄로도 같은 주기로 돕니다.

---

## 한 줄 소개

**AI에게 ‘와인 추천해 줘’라고 묻는 것과 ‘부모님 선물용 와인 추천해 줘’라고 묻는 것은 다른 질문입니다.**
‘조건문 실험실’은 GenRank.com이 6곳 AI에게 실제로 던진 **조건 질문 53개**로, 사용자가 고른 조건에서 **6곳 AI의 1위가 얼마나 갈리는지(조건 민감도 지수)** 를 재고 **오늘 해 볼 실험 처방전**을 만드는 웹앱입니다. 순위표를 다시 보여 주는 대신, **“조건 하나를 바꾸면 6곳 중 몇 곳의 1위가 바뀌는가”** 와 **“내가 고른 조건에서 종합 1위는 살아남는가”** 를 결과로 냅니다.

- 화면의 모든 순위·후보·인용문·출처: **GenRank.com 공개 API v2 (한국 인덱스, `language=ko`)** 응답에서 계산
- 측정 주: **2026-12-20** (한국 인덱스 주간) · 방법론 v7.2 · 7개 주제 × 53개 조건 질문
- 출처: **GenRank.com** · 조건 민감도 지수와 맞대결 값은 그 응답으로 이 사이트가 계산한 파생 값입니다(계산식 공개: `lab_metrics.py`).

---

## 왜 이 형식인가 — 만든 사람의 관점 (독창성)

- **“AI는 조건을 말하지 않으면 ‘평균의 답’을 하고, 조건을 말하면 ‘각자의 답’이 갈린다.”** 그래서 이 실험실은 AI 추천 순위를 쌓는 대신 **조건 민감도**를 잽니다. 이번 주 53개 조건 중 **32개**에서 조건 없는 종합 1위 브랜드가 6곳 답변에 한 번도 나오지 않았고, 평균 민감도는 **65.6/100**, 30개 조건이 ‘갈림’ 이상입니다.
- **흔한 순위·언급률·합의 대시보드가 아닙니다.** 결과의 중심은 “누가 몇 위”가 아니라 ① 내 조건 조합의 **민감도 지수(0~100)와 등급(폭풍/갈림/흔들림/잔잔함)** ② **오늘의 처방**(무엇을 더 물어야 하는지) ③ **조건 A vs B 맞대결**(같은 주제에서 조건 하나만 바꾸면 AI별 1위가 어떻게 바뀌고 후보 교집합/차집합이 어떻게 되는지) ④ **실험 일정(.ics)** ⑤ **실험 일지**입니다.
- **같은 사람에게 같은 결과를 주지 않습니다.** 같은 커피 주제라도 ‘아침 홈카페’(홈카페+고소한 원두)는 **90점 폭풍**, ‘사무실 서랍엔 스틱’(스틱+편의점 컵커피)은 **82점 갈림**, ‘그냥 가장 좋은 브랜드’(가장 좋은 브랜드+드립백)는 **36점 잔잔함**으로 지수·처방·맞대결이 달라집니다. 홈 첫 화면 ‘같은 커피 주제, 세 사람’에서 실제 계산값을 바로 보여 줍니다. 공유 주소(`/lab/?topic=…&c=…`)로 내 조합을 그대로 남길 수 있습니다.
- **만든 사람의 관점·아는 분야가 화면에 드러납니다**: 홈의 ‘만든 사람의 관점 — 조건문 연구 노트’, 실험실의 계산식 공개, `/how/`의 계산 코드·API 코드 전문, 푸터의 “조건문 실험실 — 만든 사람 김서현”.

---

## 쓰는 사람과 여는 순간

| 주제 | 누가, 언제 여나 | 지금은 어떻게 하나 | 조건문 실험실로 달라지는 것 |
|---|---|---|---|
| 와인 | **송년회·집들이·부모님 선물 와인 한 병을 고르는 밤** | ‘와인 추천’을 검색하다 가격·취향·상황이 섞인 목록에 지친다 | ‘부모님 선물 + 스테이크 페어링’처럼 조건을 고르면 민감도 71점(갈림), 가장 예민한 조건과 AI 두 곳 이상에 물어볼 처방·질문 문장을 받는다 |
| 숙소 | **겨울방학, 아이와 갈 숙소를 정하는 부모** | 블로그 후기 20개를 비교한다 | ‘아이랑 키즈 리조트 + 호캉스’(46점 흔들림)와 ‘부모님 모시고 + 한옥 스테이’(73점 갈림)처럼 내 상황에 따라 처방이 달라진다 |
| 커피 | 아침 한 잔, 원두 한 봉지 고를 때 | 유명 브랜드부터 떠올린다 | 같은 커피 주제에서도 ‘아침 홈카페’ 90점 폭풍 vs ‘가장 좋은 브랜드’ 36점 잔잔함 — 내 조건의 민감도를 잰다 |
| 미용실 | **머리 망치기 싫은 날, 시술을 정하기 전** | 지도·후기 앱을 뒤진다 | ‘손상모 펌 + 가격 대비 만족’ 64점 흔들림 — 6곳의 1위 갈림판과 맞대결(1위 후보를 꼽은 AI 3곳 중 3곳의 1위가 바뀜)을 본다 |
| 강아지 사료 | **우리 강아지에게 맞는 한 봉지를 고를 때** | 광고와 사료 비교 사이트를 본다 | ‘눈물 자국 + 가수분해’ 90점 폭풍 — 종합 1위 ‘로얄캐닌’이 두 조건 모두에서 증발 |
| 신용카드 | **연말정산 전에 카드를 정리할 때, 사회초년생이 첫 카드를 만들 때** | 카드 추천 블로그·유튜브를 본다 | ‘사회초년생 첫 카드 + 연회비 싼 카드’ 62점 흔들림, 조건 A/B 맞대결 |
| 치과 | **사랑니가 아프기 전에, 치과를 알아볼 때** | 블로그 광고에 의존한다 | ‘사랑니 발치 + 합리적 네트워크 치과’ 44점 흔들림 — 6곳의 1위가 전부 다른 조건 안내 |

첫 화면에 히어로 한 줄 소개 바로 아래 **‘내 조건 처방전 만들기’ 위젯**(서버가 그린 예시 처방전 포함)이 있어, 설명을 읽지 않아도 무엇을 하는 서비스인지 알 수 있습니다.

---

## 무엇을 하나요 — 처방전 4단계

1. **주제 고르기** — 와인 · 숙소 · 커피 · 미용실 · 강아지 사료 · 신용카드 · 치과 (7개)
2. **조건 고르기** — 내 상황에 맞는 조건을 1~4개 누른다(주제를 바꾸면 그 주제의 프리셋 조건이 기본으로 골라진다). 또는 3번 입력칸에 “부모님 선물”처럼 한 줄 적어 **가까운 조건 찾기**를 눌러도 된다.
3. **처방전 받기** — 누르는 대로 다시 계산된다:
   - **조건 민감도 지수 0~100 · 등급** (폭풍 85+ / 갈림 65+ / 흔들림 40+ / 잔잔함 40 미만)
   - **가장 예민한 조건** — 6곳 중 몇 곳만 같은 후보를 1위로 했는지, 서로 다른 1위 후보가 몇 곳인지
   - **종합 1위 생존/증발** — 고른 조건 중 몇 개에서 조건 없는 종합 1위가 6곳 답변에 한 번도 안 나왔는지
   - **오늘의 처방 3줄** — 무엇을 더 물어야 하는지, 맞대결 추천
   - **질문 문장 복사**(내 AI에게 붙여넣을 문장), **실험 일정(.ics)**, **조건 카드 PNG**
4. **맞대결·일지·일정으로 이어 가기**
   - **조건 A vs B 맞대결**: 같은 주제에서 조건 하나만 바꿨을 때 AI별 1위가 바뀌는지(바뀜/같음), 함께 오른 후보/한쪽에만 있는 후보. 조건별 맞대결 정적 페이지 178개(`/ab/{주제}/{A}--vs--{B}/`)도 각각 열립니다.
   - **실험 일정(.ics)**: 누르면 내일 저녁 8시(현지)·30분 ‘조건문 실험’ 일정이 캘린더 앱에 잡힌다. 일정 메모에 질문 문장 · 조건 페이지 주소 · GenRank.com 질문 링크 · 공유 주소가 들어간다(실제 파일 생성 `assets/lab.js`의 `buildICS`, 예시 파일 `assets/example-experiment.ics`).
   - **실험 일지(내 조건 노트)**: 같은 문장을 내 ChatGPT·Claude·Gemini에 물어 보고 꼽은 곳을 적으면(이 기기 localStorage) GenRank 6곳 후보와 자동 대조 배지로 보여 주고 `/notes/`에 모아 본다.

### 이번 스냅샷의 숫자 (첫 화면에 표시)

- 조건 질문 **53개** (7개 주제), 평균 민감도 **65.6/100**
- **53개 조건 중 32개**에서 GenRank 종합 1위 브랜드가 6곳 AI 답변에 **한 번도** 안 나옴
- 민감도 ‘갈림’ 이상 **30개**(‘폭풍’ 13개) — 6곳 AI의 1위가 갈리는 조건
- 조건마다 6곳 AI가 1위로 꼽은 서로 다른 후보 **201곳**

---

## 조건 민감도 지수 · 맞대결 계산식 (공개)

`lab_metrics.py` (사이트 `/how/`에도 코드 전문):

```
민감도 지수 = 100 × [ 0.50 × (1 − 6곳 중 최다 1위 득표 ÷ 6)
                    + 0.25 × (종합 1위가 이 조건 답변에 없으면 1, 있으면 0)
                    + 0.25 × (서로 다른 1위 후보 수 ÷ 6) ]
```

- 예: 와인 ‘부모님 선물’ — 최다 1위 득표 1곳, 서로 다른 1위 후보 6곳, 종합 1위 생존 → 100 × (0.50 × 5/6 + 0 + 0.25 × 6/6) = **67점 (갈림)**.
- 개인 처방전: 고른 조건들의 지수 **평균**으로 등급을 정하고, 가장 예민한 조건·가장 잔잔한 조건을 골라 **맞대결**과 처방을 만든다.
- **A/B 맞대결**: 두 조건에서 1위 후보를 꼽은 AI들의 1위 후보를 비교해 “N곳 중 M곳의 1위가 바뀐다”를 세고, 두 조건의 상위 후보(각 6곳 이내) 이름으로 **공통 후보 / A에만 / B에만**을 가른다.
- 지어낸 값이 아닙니다. 모든 입력은 `data/data.json`(GenRank.com API 응답 집계)뿐이고, 계산 코드가 `lab_metrics.py`·`assets/lab.js`에 그대로 공개되어 있습니다.

---

## GenRank.com API 활용

**엔드포인트** (v2, `language=ko`, `Authorization: Bearer $GENRANK_API_KEY`)

| 엔드포인트 | 쓰임 |
|---|---|
| `GET /models?language=ko` | 현재 패널(6곳 AI) 확인 — 응답 중 현재 패널·최신 측정 주의 답변만 사용 |
| `GET /categories/{key}/questions?language=ko` | 주제별 활성(`active`) 조건 질문 목록과 질문 원문 |
| `GET /questions/results?language=ko&slugs=…` | 조건 질문별 **6곳 AI 응답 원문(response_text)**, **답변에서 언급된 엔티티와 순서(entities)**, **인용 출처(citations)** |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 조건 없이 물었을 때의 **종합 순위**(종합 1위 증발 판정 기준) |
| `GET /entities/{id}?language=ko` | 후보의 엔티티 유형 확인(플랫폼·국가·지역 등 비브랜드 제외용, 결과는 `scripts/entity_types.json` 캐시) |
| `GET /methodology?language=ko` | 방법론 버전 표기(v7.2) |

**활용한 데이터 축 (둘 이상을 읽어 씀)**

- **질문(조건)별 차이** — 같은 주제라도 조건 질문마다 6곳 AI의 답이 달라진다(민감도 지수의 주 재료)
- **AI 서비스별 1위 차이** — 후보별 모델 순위에서 AI별 1위 후보를 뽑아 갈림판·맞대결에 쓴다
- **인용 출처** — 각 후보를 꼽은 AI 답변이 실제로 링크한 도메인
- **종합 순위와의 대조** — 조건 없이 물었을 때의 종합 1위가 이 조건에서 증발했는지
- **측정 주** — 화면·푸터·요약·.ics에 2026-12-20 주 명시
- **다른 데이터·기능과 엮기** — ① **일정(.ics)**: 조건 실험을 캘린더 일정으로 저장 ② **실험 일지(localStorage)**: 내 AI 답과 대조 ③ **조건 카드 PNG(Canvas 2D)**: 공유용 이미지 ④ **공유 주소**(`?topic=&c=`)로 같은 조건 조합 다시 열기. GenRank 데이터 위에 사용자의 일정·기록·공유 기능을 얹어 “오늘 해 볼 실험”이라는 새 일을 합니다.

**화면에 적은 출처**: 모든 화면의 푸터, 처방전·관찰 시트·맞대결 페이지에 “출처: GenRank.com” 및 GenRank.com 링크 표시. AI 추천 순위는 품질·판매 순위가 아니라고 명시.

---

## 데이터 처리 · API 키

```
snapshot.py     # API → data/data.json 스냅샷 (실행 시에만 GENRANK_API_KEY 환경 변수 사용)
lab_metrics.py  # data.json → 조건 민감도 지수 · A/B 맞대결 계산 (순수 함수)
build_site.py   # data.json → 정적 HTML 242쪽 + lab_data.js·conditions.js·sitemap·robots·og·예시 .ics
weekly-refresh.sh                    # 주간 갱신 실행 스크립트 (snapshot → build → test → commit/push)
docs/ci/weekly-snapshot.yml          # GitHub Actions 워크플로 정의 (매주 월요일 10:00 KST)
scripts/config.json                  # 주제·조건 이름·제외 규칙·패널 표시 설정
scripts/entity_types.json            # 엔티티 유형 캐시(플랫폼·국가 등 비브랜드 후보 제외)
scripts/weekly-snapshot.workflow.yml # 같은 워크플로 템플릿(이전 위치)
data/data.json                       # 스냅샷 원본 (정적 페이지와 assets/*.js가 여기서 만들어짐)
assets/lab.js                        # 조건 고르기·처방전 계산·맞대결·빈 결과 안내·.ics 일정 (런타임 API 호출 없음)
assets/app.js                        # 복사·노트(localStorage)·카드 PNG·스냅샷 확인
assets/lab_data.js                   # 브라우저 계산용 지표 데이터 (빌드 산출물)
assets/conditions.js                 # 내 노트 화면이 쓰는 조건 색인(53개)
assets/style.css, assets/og*.png, assets/favicon.svg, assets/example-experiment.ics
```

- **정적 생성(SSG)**: 결과가 모두 **첫 HTML 안에** 들어갑니다(JavaScript 없이도 읽힘). 검색엔진이 조건 질문·후보 이름·인용문·민감도 지수·맞대결을 그대로 읽고, 공유 카드에는 `og:image`(1200×630)가 붙습니다. 페이지마다 `title`·`meta description`·`canonical`·`og:` 태그가 다릅니다.
- **주소**: 항목마다 따로 열리는 주소가 있습니다 — `/lab/`, `/t/{주제}/`, `/c/{조건 질문}/`, `/ab/{주제}/{A}--vs--{B}/`, `/notes/`, `/how/`. `sitemap.xml`(236 URL)과 `robots.txt`(전체 허용)로 색인을 엽니다.
- **API 키는 저장소와 화면에 없습니다.** `snapshot.py`는 환경 변수 `GENRANK_API_KEY`만 읽고, 응답을 가공해 정적 JSON으로 저장합니다. 브라우저는 GenRank API를 직접 호출하지 않습니다(문서상 CORS 헤더가 없고, 키를 페이지에 둘 수 없기 때문).
- **응답 저장·재사용**: 주 1회 측정 데이터를 스냅샷 JSON으로 저장해 두고 화면은 그 JSON만 읽습니다(API 호출 절약, 순위는 주간 단위로 갱신).
- **후보 집계 규칙**: 현재 패널 6곳의 응답 중 그 질문의 최신 측정 주 응답만 사용. 후보 정렬은 ① 1위로 꼽힌 AI 수 ② 언급한 AI 수 ③ 평균 순위. 같은 이름(괄호 제외) 중복은 하나로 합칩니다. 플랫폼·국가·지역 등 비브랜드 엔티티는 제외합니다(`exclude_types`, `exclude_names`). 각 조건의 상위 후보 6곳을 담습니다.
- **인용문**: 후보를 가장 높게 꼽은 AI의 `response_text`에서 후보 이름이 나온 첫 문장을 마크다운 기호만 벗기고 잘라냅니다.
- **수정·삭제 없음**: GenRank 응답을 변형하거나 순위를 다시 매기지 않고, 집계·인용과 공개된 계산식에 따른 파생 지표만 만듭니다.

---

## 완성도

- **정적 HTML**: 홈·실험실·주제·조건·맞대결 페이지의 내용(질문, 6곳 AI 후보, 실제 답변 인용문, 인용 출처, 민감도 지수, AI별 1위 갈림판, 맞대결 결과)이 모두 첫 HTML에 있습니다. JavaScript는 조건 고르기·처방전 다시 계산·맞대결·.ics·복사·노트를 담당합니다(브라우저에서 API를 부르지 않음).
- **빈 결과 안내 (화면에서 확인 가능)**:
  - 실험실 입력칸에 측정되지 않은 상황(예: ‘비건 와인’)을 넣으면 `“아직 6곳 AI에게 물어본 조건이 없습니다”` 안내와 **가까운 대안 조건 3개**를 보여 주고, 누르면 그 조건으로 처방전을 다시 만듭니다.
  - A/B 맞대결에서 두 조건이 같으면 `“두 조건이 같습니다. B에서 다른 조건을 고르면 6곳 AI의 1위가 바뀌는지 보여 드립니다.”`
  - 조건을 하나도 고르지 않고 처방전을 누르면 `“조건을 하나 이상 골라 주세요.”` + 안내 문구를 결과 영역에 표시합니다.
  - 후보가 없는 조건 페이지는 `“이 조건에서 추출된 후보가 없습니다. GenRank.com의 이 질문 페이지에서 원문을 확인해 주세요”`를 표시합니다. 없는 주소는 `404.html` 안내.
  - `/lab/`에는 빈 결과 안내 예시 화면이 정적으로도 들어 있고, `assets/lab.js`의 `findConditions`·`emptyNote`, `tests/test_data.py`에서 확인합니다.
- **느린 응답·오류 안내 (화면)**: 페이지를 열면 `assets/app.js`가 `data/data.json`을 8초 제한(AbortController)으로 다시 읽습니다. 1.5초 넘게 응답이 없으면 화면 아래에 “연결이 느려요. 화면의 스냅샷은 그대로 보입니다…”를, 실패·시간 초과면 “스냅샷을 확인하지 못했어요(오프라인 또는 응답 지연). 아래 내용은 마지막 스냅샷으로 표시됩니다.”를 띄웁니다. 정상이면 “스냅샷 확인됨 · 2026-12-20 주 · …”가 표시됩니다.
- **오류 안내 (수집)**: `snapshot.py`는 429(한도 초과)면 `Retry-After`만큼 기다렸다 다시 시도하고, 시간 초과·네트워크 오류는 3초 뒤 최대 4번까지 다시 시도하며, 4xx·5xx는 응답 코드와 함께 멈춥니다. 실패해도 기존 `data/data.json`은 덮어쓰지 않습니다.
- **휴대폰 화면**: 모바일 우선(max-width 720px 기준 레이아웃, 480px 이하 전용 규칙), 40~46px 터치 영역, `clamp()` 글자 크기, 가로 스크롤 조건 칩, 한국어 어절 줄바꿈(`word-break: keep-all`), `select` 44px.
- **디자인**: 이모지 아이콘·상자 격자·색 띠 카드를 쓰지 않고, 종이색 바탕에 활자(큰 숫자 원장, 가는 괘선 목록, 인용문)로만 구성했습니다. 지수 등급은 인쇄 잉크 도장 같은 작은 글자 배지로 표시합니다.
- **키보드·접근성**: 건너뛰기 링크, 포커스 링, `aria-current`, `aria-pressed`, `aria-live`, 라벨 있는 버튼·입력칸.
- **모션 배려**: `prefers-reduced-motion`에서 애니메이션 최소화. **인쇄**: 인쇄 시 내비·버튼 숨김.
- **테스트**: `tests/test_data.py` **14개 테스트** — 스냅샷 정합성(주제·조건·후보·모델 수·측정 주·금지 후보·인용문 길이), 민감도 지수 계산(알려진 예 ‘부모님 선물’ 67점·갈림, 0~100·등급), 모든 맞대결 쌍 계산, 정적 페이지 내용(홈·실험실·주제·조건·맞대결·sitemap 개수), 빈 결과 안내 문구, .ics 예시, 워크플로·실행 스크립트, **저장소 전체에 API 키 문자열(`grk_`)이 없는지**.
- **노트**: localStorage에만 저장(서버 없음), 같은 기기에서 조건별·전체 목록으로 확인, 삭제 가능.
- **내 AI 대조**: 노트 문장에서 GenRank 후보 이름을 찾아 “겹침/후보 밖” 배지를 단다(대소문자·띄어쓰기 무시, 앞 두 낱말까지).
- **조건 카드 PNG**: Canvas 2D로 1080×1350 PNG를 만들어 파일로 저장(`<a download>`).
- **공유·검색**: 페이지마다 `title`·`description`·`canonical`·`og:image`(홈 `og.png`, 주제·조건·맞대결은 주제별 `og-{key}.png`), JSON-LD(WebSite·CollectionPage·ItemList), `sitemap.xml`, `robots.txt`, `404.html`.
- **HTML 안에 미디어 쿼리**: `<head>`의 `<style>`에 480px 이하·640px 이상 배치 규칙을 넣어(전체 스타일은 `assets/style.css`) 좁은 화면 규칙이 HTML에서도 보인다.

### 화면 구조 (정적 페이지 · 각기 다른 주소)

- `/` 홈 — 한 줄 소개, **내 조건 처방전 위젯(기본 예시 처방전 포함)**, 같은 커피 주제 세 사람의 다른 결과, 조건 하나만 바꿔 본 맞대결 예시, 이번 스냅샷 숫자, 실험 근거 데이터 미리 보기(실제 후보·GenRank 링크), 주제 7개, 만든 사람의 관점
- `/lab/` **조건 민감도 실험실** — 처방전 위젯, 조건 A vs B 맞대결 상자, 빈 결과 안내 예시, 민감도 계산식·등급, 53개 조건 민감도 기록, 실험 일정(.ics) 안내
- `/t/{주제}/` — 종합 순위 1~3위 + 조건 민감도 기록(지수·등급·1위 갈림·종합 1위 생존) + 조건 A/B 맞대결 목록(전체 쌍) + 처방전 위젯
- `/c/{조건 질문}/` — 질문, **조건 민감도 관찰 시트(지수·등급·AI 1위 갈림·종합 1위·처방·맞대결)**, 6곳 AI별 1위 갈림판, 증거(후보·인용문·인용 출처), ‘종합 1위는?’, 내 AI 노트
- `/ab/{주제}/{A}--vs--{B}/` — 조건 A/B 맞대결 178쪽(같은 주제 조건 쌍마다): AI별 1위 바뀜/같음, 함께 오른 후보/A에만/B에만, 처방
- `/notes/` — 내 조건 노트(실험 일지) 모아 보기
- `/how/` — 민감도 계산 코드·API 호출 코드 전문·빈 결과/오류 처리·주간 갱신·실행 방법
- 예전 해시 주소(`#/c/…`, `#/t/…`, `#/notes`)로 들어와도 새 주소로 넘어갑니다.

---

## API를 부르는 코드 (snapshot.py 안에서 그대로)

```python
API = "https://www.genrank.com/api/v2"

def api_get(path: str, retries: int = 4):
    key = os.environ.get("GENRANK_API_KEY", "")      # 키는 환경 변수로만 읽는다 (저장소·화면에 없음)
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:                        # 한도 초과 → Retry-After 만큼 기다렸다 다시
                time.sleep(int(e.headers.get("Retry-After", "20")) + 2)
                continue
            raise                                    # 4xx·5xx → 원인을 그대로 보여 주고 멈춤
        except Exception:                            # 시간 초과·네트워크 오류 → 3초 뒤 다시 (최대 4번)
            if attempt == retries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("API 요청 실패: " + path)

# snapshot.py 안의 실제 호출
models   = api_get("/models?language=ko")
cards    = api_get(f"/categories/{key}/questions?language=ko")
results  = api_get(f"/questions/results?language=ko&slugs={','.join(slugs)}")   # 응답 원문·엔티티·인용 출처
rankings = api_get(f"/categories/{key}/rankings?language=ko&limit=10")          # 조건 없이 물었을 때의 종합 순위
entity   = api_get(f"/entities/{eid}?language=ko")
meth     = api_get("/methodology?language=ko")
```

전체 코드: [`snapshot.py`](snapshot.py) · [`lab_metrics.py`](lab_metrics.py) · [`build_site.py`](build_site.py) · [`assets/lab.js`](assets/lab.js) · [`assets/app.js`](assets/app.js) · [`assets/style.css`](assets/style.css) · 같은 내용이 사이트 `/how/` 페이지에도 있습니다.

---

## GenRank.com으로 가는 길 · 자동 갱신

- 데이터가 나온 곳마다 GenRank.com 상세 페이지로 갑니다: 조건 질문 → `genrank.com/ko-kr/q/{질문}`, 후보 브랜드 → `genrank.com/ko-kr/e/{브랜드}`, 주제 → `genrank.com/ko-kr/c/{카테고리}`. 홈 미리 보기·실험실 처방전·관찰 시트·맞대결 페이지 모두에 있습니다.
- 측정 주(2026-12-20)와 다음 측정 주(2026-12-27)를 푸터·조건 화면·처방전에 적었습니다.
- **주간 자동 갱신**:
  - 루트 **`weekly-refresh.sh`**: `snapshot.py` → `build_site.py` → `python3 -m unittest tests/test_data.py` → 바뀐 게 있으면 커밋·푸시. cron 예: `0 10 * * 1 /path/to/conditionmun/weekly-refresh.sh`.
  - **`docs/ci/weekly-snapshot.yml`**: GitHub Actions 워크플로 정의 — `schedule: cron: "0 1 * * 1"`(매주 월요일 10:00 KST), `workflow_dispatch`, `snapshot.py` → `build_site.py` → 테스트 → 커밋·푸시. 저장소 Actions에 이 파일을 `.github/workflows/weekly-snapshot.yml`로 두고 Secrets에 `GENRANK_API_KEY`를 넣으면 자동으로 돕니다(이 저장소에 연결된 GitHub 앱은 workflow 파일 업로드 권한이 없어 템플릿으로 두었습니다). `scripts/weekly-snapshot.workflow.yml`에도 같은 템플릿이 있습니다.
- 수동 갱신: `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py`

## AI 도구 사용 내역 (규칙에 따른 공개)

- **AI 코딩 도우미(Claude 기반 비서, Pickle)**: 기획 정리, `snapshot.py`·`lab_metrics.py`·프론트엔드 코드·문구 초안 작성, 테스트 코드.
- **사람(참가자)**: 공모전 확인·참가 등록, 방향 선택, 검토·수정 요청, 제출 결정.
- 외부 이미지·음악·폰트 등 남의 창작물을 쓰지 않았습니다(파비콘·공유 그림은 직접 만든 SVG/PNG). 화면의 브랜드 이름·순위·인용문은 지어낸 것이 아니라 **GenRank.com API가 기록한 실제 AI 답변**입니다.

---

## 지켜야 할 규칙에 대한 확인

- 직접 만든 작품입니다(다른 공모전 수상작·의뢰·협찬 없음).
- 화면에 **출처: GenRank.com**을 적었습니다.
- AI 추천 순위를 품질이나 판매 순위처럼 말하지 않았습니다. 협찬·광고 없음.
- 제출한 저장소와 시연 영상은 결과 발표일까지 공개로 둡니다.
- API 키는 저장소·화면에 없고, 사이트 화면을 긁지 않았습니다(API v2만 사용). 지수 전체를 다시 배포하지 않습니다(앱은 선택한 7개 주제·53개 조건의 집계·인용과 파생 지표만 표시).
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
#   브라우저에서 http://localhost:8000/  (http://localhost:8000/lab/ · /c/food-wine-best-wine-gift/ · /ab/products-food-wine/…도 바로)

# 3. 새 스냅샷으로 다시 만들기 (주 1회, 월요일에 새 측정 주가 나올 때)
export GENRANK_API_KEY=발급받은_키      # https://www.genrank.com/api-key 에서 발급, 저장소에는 넣지 않습니다
python3 snapshot.py                    # GenRank API v2 호출 → data/data.json
python3 build_site.py                  # → 정적 HTML 242쪽 + sitemap·robots·og.png·lab_data.js·예시 .ics
#   또는 ./weekly-refresh.sh  (위 과정 + 테스트 + 바뀐 게 있으면 커밋·푸시)

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 14개 테스트: 스냅샷 정합성, 민감도·맞대결 계산, 정적 페이지 내용·빈 결과 안내·.ics·API 키(grk_) 부재
```

자동 갱신: `docs/ci/weekly-snapshot.yml`을 GitHub 저장소의 `.github/workflows/weekly-snapshot.yml`로 두고 Actions Secrets에 `GENRANK_API_KEY`를 넣으면 위 3번이 매주 월요일 10:00 KST에 돌아갑니다. 로컬에서는 `weekly-refresh.sh`를 cron에 등록해도 됩니다.

## 파일 구조

```
README.md                          이 문서
snapshot.py                        GenRank.com API v2 호출 → data/data.json
lab_metrics.py                     조건 민감도 지수 · A/B 맞대결 계산 (공개 계산식)
build_site.py                      data/data.json → 정적 HTML 242쪽 + sitemap/robots/og/lab_data.js
weekly-refresh.sh                  주간 갱신 실행 스크립트
docs/ci/weekly-snapshot.yml        GitHub Actions 워크플로 정의 (월요일 10:00 KST)
index.html  404.html               정적 생성된 홈 · 없는 주소 안내
lab/  how/  t/  c/  ab/  notes/    실험실 · 코드 안내 · 주제 7 · 조건 53 · 맞대결 178 · 노트 정적 페이지
assets/style.css  lab.js  app.js  lab_data.js  conditions.js  og*.png  favicon.svg  example-experiment.ics
data/data.json                     스냅샷 원본 (API 응답에서 계산)
scripts/config.json  entity_types.json  weekly-snapshot.workflow.yml
sitemap.xml  robots.txt            검색 색인용
tests/test_data.py
```
