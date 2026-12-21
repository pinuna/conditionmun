# 조건문 — AI에게는 조건을 말해야 합니다

> **GenRank.com 개발·영상 공모전 2027 · 개발 트랙 출품작**
> 배포: https://pinuna.github.io/conditionmun/
> 저장소: https://github.com/pinuna/conditionmun
> 시연 영상: https://youtu.be/lRD4LOzo1vg (YouTube, 1분 41초, 공개)

---

> **빠른 안내** — 무엇: GenRank.com이 6곳 AI에게 실제로 물은 **조건 질문 53개**로, 조건을 말했을 때만 보이는 후보·실제 답변 문장·인용 출처를 보고, 내 AI 답변과 대조해 노트·카드로 남기는 정적 웹사이트.
> 실행: `python3 -m http.server 8000` → http://localhost:8000/ (정적 HTML, 설치 없음). 새 스냅샷: `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py`.
> API: `https://www.genrank.com/api/v2` (Authorization: Bearer $GENRANK_API_KEY) — `/questions/results`, `/categories/{key}/questions`, `/categories/{key}/rankings`, `/models`, `/methodology`, `/entities/{id}`. 호출 코드는 아래 ‘API를 부르는 코드’와 사이트 `/how/`에 그대로 있습니다.
> GenRank.com 상세 페이지 링크 예: 질문 `https://www.genrank.com/ko-kr/q/food-wine-best-wine-gift` · 브랜드 `https://www.genrank.com/ko-kr/e/몬테스-알파-카베르네-소비뇽` · 주제 `https://www.genrank.com/ko-kr/c/products-food-wine` (조건 화면의 후보·질문마다, 주제 화면·홈 미리 보기에도 링크).
> 주간 자동 갱신: `scripts/weekly-snapshot.workflow.yml`(매주 월요일 10:00 KST에 `snapshot.py` → `build_site.py`) — GitHub Actions에 올리면 동작.

---

## 한 줄 소개

**AI에게 ‘와인 추천해 줘’라고 묻는 것과 ‘부모님 선물용 와인 추천해 줘’라고 묻는 것은 다른 질문입니다.**
‘조건문’은 GenRank.com이 6곳 AI에게 실제로 던진 **조건 질문**을 골라, 그 조건에서 AI들이 실제로 꼽은 후보·답변 문장·인용 출처를 보여 주고, **조건 없이 물었을 때의 종합 1위가 이 조건에서 어떻게 되는지** 나란히 보여 주는 앱입니다.

- 화면의 모든 순위·후보·인용문·출처: **GenRank.com 공개 API v2 (한국 인덱스, `language=ko`)** 응답에서 계산
- 측정 주: **2026-12-20** (한국 인덱스 주간) · 방법론 v7.2 · 7개 주제 × 53개 조건 질문
- 출처: **GenRank.com**

---

## 쓰는 사람과 여는 순간

| 주제 | 누가, 언제 여나 | 지금은 어떻게 하나 | 조건문으로 달라지는 것 |
|---|---|---|---|
| 와인 | **송년회·집들이·부모님 선물 와인 한 병을 고르는 밤** | ‘와인 추천’으로 검색하다 가격·취향·상황이 다 섞인 목록에 지친다 | “부모님 선물용”, “편의점에서”, “스테이크에 어울리는”처럼 내 조건을 말한 질문에 6곳 AI가 실제로 뭐라고 답했는지 본다 |
| 숙소 | **겨울방학, 아이(또는 부모님)와 갈 숙소를 정하는 부모** | 블로그 후기 20개를 비교한다 | “아이랑 가기 좋은 키즈 리조트”, “부모님 모시고 가기 좋은 가족 리조트” 조건의 답을 갈라 본다 |
| 커피 | 아침 한 잔, 원두 한 봉지 고를 때 | 유명 브랜드부터 떠올린다 | “산미 적고 고소한 원두”, “디카페인”처럼 조건별로 달라지는 6곳 AI의 답 |
| 미용실 | **머리 망치기 싫은 날, 시술을 정하기 전** | 지도·후기 앱을 뒤진다 | “손상모 펌”, “가격 대비 만족”, “헤드스파” 조건에서 AI들이 꼽은 곳 |
| 강아지 사료 | **우리 강아지에게 맞는 한 봉지를 고를 때** | 광고와 사료 비교 사이트를 본다 | “눈물 자국”, “가수분해”, “노령견”, “새끼 강아지” 조건별 답 |
| 신용카드 | **연말정산 전에 카드를 정리할 때, 사회초년생이 첫 카드를 만들 때** | 카드 추천 블로그·유튜브를 본다 | “사회초년생 첫 카드”, “전월 실적 없는”, “항공 마일리지” 조건별 답 |
| 치과 | **사랑니가 아프기 전에, 치과를 알아볼 때** | 블로그 광고에 의존한다 | “사랑니 발치”, “치과대학병원”, “라미네이트” 조건별 답 |

첫 화면에 주제와 각 주제의 ‘여는 순간’ 한 줄이 바로 보이므로, 설명을 읽지 않아도 무엇을 하는 서비스인지 알 수 있습니다.

---

## 무엇을 하나요 — ‘조건 실험’ 4단계

> 관점: AI에게 조건을 말하지 않으면 6곳 모두 비슷한 ‘종합 1위’를 답한다. 조건을 말하면 답이 갈린다. 조건문은 **‘조건’을 AI에게 말하는 연습장**이다.

1. **주제 고르기** — 와인 · 숙소 · 커피 · 미용실 · 강아지 사료 · 신용카드 · 치과 (7개)
2. **조건 말하기** — GenRank.com이 6곳 AI에게 실제로 물은 이 주제의 조건 질문 8개(치과는 5개) 중 내 상황과 맞는 것을 고른다. 주제 페이지의 **조건 조합기**에서 조건을 2~4개 겹쳐 고르면 내 AI에게 물어볼 **질문 문장**과 가까운 GenRank 질문 페이지를 만들어 준다.
3. **읽기**
   - **6곳 AI가 이 조건에서 꼽은 후보**: 답변에 이름을 올린 AI 수(언급), 1위로 꼽힌 AI 수, 평균 순위, AI별 순위
   - **AI가 실제로 쓴 문장**에서 후보 이름이 나온 부분을 그대로 잘라낸 인용문 + **그 답변이 인용한 출처 링크**
   - **‘그런데, 종합 1위는?’**: 조건 없이 물었을 때의 GenRank 종합 3위 안 브랜드가 이 조건에서 받은 대접(한 번도 안 나옴 / 언급은 됐지만 1위는 없음 / 여전히 1위)
   - **질문·브랜드·주제마다 GenRank.com 상세 페이지로 가는 링크**(`/ko-kr/q/…`, `/ko-kr/e/…`, `/ko-kr/c/…`)
4. **내 AI와 대조하기 (7번째 AI 실험)**
   - **질문 문장 복사** → 내 ChatGPT·Claude·Gemini에 붙여넣고, 내 AI가 꼽은 곳을 **노트**로 저장(localStorage)하면 **GenRank 6곳 후보와 겹치는지 자동으로 맞춰 표시**(겹친 후보 이름 / ‘GenRank 후보에 없는 곳 — 내 AI만의 답’). ‘내 조건 실험 노트’(`/notes/`)에서 전체 노트와 대조 요약(후보와 겹친 노트 수)을 본다.
   - **조건 카드 PNG 저장**: 캔버스(1080×1350)로 질문·상위 3곳·출처를 그려 파일로 내려받는다(공유용).
   - **결과 요약 복사**: 카톡방에 붙여넣을 3줄 요약
   - **새 측정 주 배너**: 다음 주에 새 스냅샷을 열면 지난번에 본 측정 주와 비교해 “새 측정 주 스냅샷이에요” 안내를 띄운다.

### 이번 스냅샷의 숫자 (첫 화면에 표시)

- 조건 질문 **53개** (7개 주제)
- **53개 조건 중 32개**에서 GenRank 종합 1위 브랜드가 6곳 AI의 답변에 **한 번도 나오지 않았습니다**
- 조건마다 6곳 AI가 1위로 꼽은 서로 다른 후보 **201곳**

즉 “종합 1위”는 조건 앞에서 자주 사라집니다. 조건을 말해야 내 후보가 보입니다.

---

## GenRank.com API 활용

**엔드포인트** (v2, `language=ko`, `Authorization: Bearer $GENRANK_API_KEY`)

| 엔드포인트 | 쓰임 |
|---|---|
| `GET /models?language=ko` | 현재 패널(6곳 AI) 확인 — 응답 중 현재 패널·최신 측정 주의 답변만 사용 |
| `GET /categories/{key}/questions?language=ko` | 주제별 활성(`active`) 조건 질문 목록과 질문 원문 |
| `GET /questions/results?language=ko&slugs=…` | 조건 질문별 **6곳 AI 응답 원문(response_text)**, **답변에서 언급된 엔티티와 순서(entities)**, **인용 출처(citations)** |
| `GET /categories/{key}/rankings?language=ko&limit=10` | 조건 없이 물었을 때의 **종합 순위**(‘종합 1위는 어디 갔나’ 비교 기준) |
| `GET /entities/{id}?language=ko` | 후보의 엔티티 유형 확인(플랫폼·국가·지역 등 비브랜드 제외용, 결과는 `scripts/entity_types.json` 캐시) |
| `GET /methodology?language=ko` | 방법론 버전 표기(v7.2) |

**활용한 데이터 축 (둘 이상)**

- **질문(조건)별 차이** — 같은 주제라도 조건 질문마다 6곳 AI의 답이 달라진다
- **AI 서비스별 1위·언급 차이** — 후보별 “몇 곳이 1위로 / 몇 곳이 언급”
- **인용 출처** — 각 후보를 꼽은 AI 답변이 실제로 링크한 도메인
- **종합 순위와의 대조** — 카테고리 종합 순위와 조건별 답의 괴리
- **측정 주** — 화면·푸터·요약에 2026-12-20 주 명시

**화면에 적은 출처**: 모든 화면의 푸터와 각 조건 화면에 “출처: GenRank.com” 및 GenRank.com 링크 표시. AI 추천 순위는 품질·판매 순위가 아니라고 명시.

---

## 데이터 처리 · API 키

```
snapshot.py     # API → data/data.json 스냅샷 (실행 시에만 GENRANK_API_KEY 환경 변수 사용)
build_site.py   # data/data.json → 정적 HTML 62쪽(홈·주제 7·조건 53·노트) + sitemap.xml·robots.txt·og.png
scripts/config.json     # 주제·조건 이름·제외 규칙·패널 표시 설정
scripts/entity_types.json  # 엔티티 유형 캐시(플랫폼·국가 등 비브랜드 후보 제외)
data/data.json          # 스냅샷 원본 (정적 페이지와 assets/conditions.js가 여기서 만들어짐)
assets/app.js           # 복사·노트(localStorage)·토스트 (데이터를 불러오지 않음)
assets/conditions.js    # 내 노트 화면이 쓰는 조건 색인(53개)
assets/style.css, assets/og.png, assets/favicon.svg
```

- **정적 생성(SSG)**: 결과가 모두 **첫 HTML 안에** 들어갑니다(JavaScript 없이도 읽힘). 검색엔진이 조건 질문·후보 이름·인용문을 그대로 읽고, 공유 카드에는 `og:image`(1200×630)가 붙습니다. 페이지마다 `title`·`meta description`·`canonical`·`og:` 태그가 다릅니다.
- **주소**: 항목마다 따로 열리는 주소가 있습니다 — `/t/{주제}/`, `/c/{조건 질문}/`, `/notes/`. `sitemap.xml`과 `robots.txt`(전체 허용)로 색인을 엽니다.

- **API 키는 저장소와 화면에 없습니다.** `snapshot.py`는 환경 변수 `GENRANK_API_KEY`만 읽고, 응답을 가공해 정적 JSON으로 저장합니다. 브라우저는 GenRank API를 직접 호출하지 않습니다(문서상 CORS 헤더가 없고, 키를 페이지에 둘 수 없기 때문).
- **응답 저장·재사용**: 주 1회 측정 데이터를 스냅샷 JSON으로 저장해 두고 화면은 그 JSON만 읽습니다(API 호출 절약, 순위는 주간 단위로 갱신).
- **후보 집계 규칙**: 현재 패널 6곳의 응답 중 그 질문의 최신 측정 주 응답만 사용. 후보 정렬은 ① 1위로 꼽힌 AI 수 ② 언급한 AI 수 ③ 평균 순위. 같은 이름(괄호 제외) 중복은 하나로 합칩니다. 플랫폼·국가·지역 등 비브랜드 엔티티는 제외합니다(`exclude_types`, `exclude_names`).
- **인용문**: 후보를 가장 높게 꼽은 AI의 `response_text`에서 후보 이름이 나온 첫 문장을 마크다운 기호만 벗기고 잘라냅니다.
- **수정·삭제 없음**: GenRank 응답을 변형하거나 순위를 다시 매기지 않고, 집계와 인용만 합니다.

---

## 완성도

- **정적 HTML**: 홈·주제·조건 페이지의 내용(질문, 6곳 AI 후보, 실제 답변 인용문, 인용 출처, ‘종합 1위는?’)이 모두 첫 HTML에 있습니다. JavaScript는 복사·노트·토스트만 담당합니다(브라우저에서 API를 부르지 않음).
- **빈 결과 안내**: 후보가 없는 조건은 “이 조건에서 추출된 후보가 없습니다” 문구를 보여 주고, 없는 주소는 `404.html`(“없는 주소예요 — 주제 전체 보기” 버튼)로 안내합니다.
- **느린 응답·오류 안내 (화면)**: 페이지를 열면 `assets/app.js`가 `data/data.json`을 8초 제한(AbortController)으로 다시 읽습니다. 1.5초 넘게 응답이 없으면 화면 아래에 “연결이 느려요. 화면의 스냅샷은 그대로 보입니다…”를, 실패·시간 초과면 “스냅샷을 확인하지 못했어요(오프라인 또는 응답 지연). 아래 내용은 마지막 스냅샷으로 표시됩니다.”를 띄웁니다. 정상이면 “스냅샷 확인됨 · 2026-12-20 주 · …”가 표시됩니다.
- **오류 안내 (수집)**: `snapshot.py`는 429(한도 초과)면 `Retry-After`만큼 기다렸다 다시 시도하고, 시간 초과·네트워크 오류는 3초 뒤 최대 4번까지 다시 시도하며, 4xx·5xx는 응답 코드와 함께 멈춥니다. 실패해도 기존 `data/data.json`은 덮어쓰지 않습니다.
- **휴대폰 화면**: 모바일 우선(max-width 720px 기준 레이아웃, 480px 이하 전용 규칙: 한 줄 원장 숫자·세로 주제 목록·버튼 46px), 최소 40~46px 터치 영역, `clamp()` 글자 크기, 가로 스크롤 조건 칩, 줄바꿈은 한국어 어절 단위(`word-break: keep-all`).
- **디자인**: 이모지 아이콘·상자 격자·색 띠 카드를 쓰지 않고, 종이색 바탕에 활자(큰 숫자 원장, 가는 괘선 목록, 인용문)로만 구성했습니다.
- **키보드·접근성**: 건너뛰기 링크, 포커스 링, `aria-current`, `aria-live`, 라벨 있는 버튼.
- **모션 배려**: `prefers-reduced-motion`에서 애니메이션 최소화.
- **인쇄**: 인쇄 시 내비·버튼 숨김.
- **테스트**: `tests/test_data.py` — 스냅샷 정합성(주제·조건·후보·모델 수·측정 주·금지 후보·인용문 길이)과 **저장소 전체에 API 키 문자열(`grk_`)이 없는지** 검사.
- **노트**: localStorage에만 저장(서버 없음), 같은 기기에서 조건별·전체 목록으로 확인, 삭제 가능.
- **내 AI 대조**: 노트 문장에서 GenRank 후보 이름을 찾아 “겹침/후보 밖” 배지를 단다(대소문자·띄어쓰기 무시).
- **조건 카드 PNG**: Canvas 2D로 1080×1350 PNG를 만들어 파일로 저장(`<a download>`).
- **조건 조합기**: 주제의 조건 칩을 2~4개 고르면 “○○, △△ 조건에 맞는 와인 추천해 줘” 문장을 만들고 복사·해당 질문 페이지 링크를 준다.
- **검색·공유**: 페이지마다 `title`·`description`·`canonical`·`og:image`(홈 `og.png`, 주제·조건은 주제별 `og-{key}.png`), JSON-LD(WebSite·CollectionPage·ItemList), `sitemap.xml`, `robots.txt`, `404.html`.
- **HTML 안에 미디어 쿼리**: `<head>`의 `<style>`에 480px 이하·640px 이상 배치 규칙을 넣어(전체 스타일은 `assets/style.css`) 좁은 화면 규칙이 HTML에서도 보인다.

### 화면 구조 (정적 페이지 · 각기 다른 주소)

- `/` 홈 — 서비스 한 줄 소개, 이번 스냅샷 숫자(활자 원장), 주제 7개 목록, 읽는 법
- `/t/{주제}/` — 조건 없이 물었을 때의 종합 순위 1~3위 + 조건 8개(치과 5개) 목록
- `/c/{조건 질문}/` — 질문, 6곳 AI가 꼽은 후보(인용문·인용 출처), ‘종합 1위는?’, 내 AI 노트
- `/notes/` — 내 조건 노트 모아 보기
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

전체 코드: [`snapshot.py`](snapshot.py) (371줄) · [`build_site.py`](build_site.py) · [`assets/app.js`](assets/app.js) · [`assets/style.css`](assets/style.css) · 같은 내용이 사이트 `/how/` 페이지에도 있습니다.

---

## GenRank.com으로 가는 길 · 자동 갱신

- 데이터가 나온 곳마다 GenRank.com 상세 페이지로 갑니다: 조건 질문 → `genrank.com/ko-kr/q/{질문}`, 후보 브랜드 → `genrank.com/ko-kr/e/{브랜드}`, 주제 → `genrank.com/ko-kr/c/{카테고리}`.
- 측정 주(2026-12-20)와 다음 측정 주(2026-12-27)를 푸터·조건 화면에 적었습니다.
- **주간 자동 갱신**: `scripts/weekly-snapshot.workflow.yml`에 워크플로 정의를 두었습니다(매주 월요일 10:00 KST에 `snapshot.py` → `build_site.py` 실행 후 바뀐 게 있으면 커밋). GitHub 저장소 Actions 탭에서 이 파일을 `.github/workflows/weekly-snapshot.yml`로 두고 Secrets에 `GENRANK_API_KEY`를 넣으면 자동으로 돌기 시작합니다(이 저장소에 연결된 GitHub 앱은 workflow 파일 업로드 권한이 없어 템플릿으로 두었습니다).
- 수동 갱신: `GENRANK_API_KEY=… python3 snapshot.py && python3 build_site.py`

## AI 도구 사용 내역 (규칙에 따른 공개)

- **AI 코딩 도우미(Claude 기반 비서, Pickle)**: 기획 정리, `snapshot.py`·프론트엔드 코드·문구 초안 작성, 테스트 코드.
- **사람(참가자)**: 공모전 확인·참가 등록, 방향 선택, 검토·수정 요청, 제출 결정.
- 외부 이미지·음악·폰트 등 남의 창작물을 쓰지 않았습니다(파비콘·공유 그림은 직접 만든 SVG/PNG). 화면의 브랜드 이름·순위·인용문은 지어낸 것이 아니라 **GenRank.com API가 기록한 실제 AI 답변**입니다.

---

## 지켜야 할 규칙에 대한 확인

- 직접 만든 작품입니다(다른 공모전 수상작·의뢰·협찬 없음).
- 화면에 **출처: GenRank.com**을 적었습니다.
- AI 추천 순위를 품질이나 판매 순위처럼 말하지 않았습니다. 협찬·광고 없음.
- 제출한 저장소와 시연 영상은 결과 발표일까지 공개로 둡니다.
- API 키는 저장소·화면에 없고, 사이트 화면을 긁지 않았습니다(API v2만 사용). 지수 전체를 다시 배포하지 않습니다(앱은 선택한 7개 주제·53개 조건의 집계와 짧은 인용만 표시).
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
#   브라우저에서 http://localhost:8000/  (http://localhost:8000/c/food-wine-best-wine-gift/ 같은 조건 페이지도 바로)

# 3. 새 스냅샷으로 다시 만들기 (주 1회, 월요일에 새 측정 주가 나올 때)
export GENRANK_API_KEY=발급받은_키      # https://www.genrank.com/api-key 에서 발급, 저장소에는 넣지 않습니다
python3 snapshot.py                    # GenRank API v2 호출 → data/data.json (약 280KB)
python3 build_site.py                  # → 홈·주제 7·조건 53·노트·how 정적 HTML + sitemap·robots·og.png

# 4. 검사
python3 -m unittest tests/test_data.py -v   # 9개 테스트: 스냅샷 정합성, 정적 페이지 내용, 저장소에 API 키(grk_) 없음
```

자동 갱신: `scripts/weekly-snapshot.workflow.yml`을 GitHub 저장소의 `.github/workflows/weekly-snapshot.yml`로 두고 Actions Secrets에 `GENRANK_API_KEY`를 넣으면 위 3번이 매주 월요일 10:00 KST에 돌아갑니다.

## 파일 구조

```
README.md                          이 문서
snapshot.py                        GenRank.com API v2 호출 → data/data.json
build_site.py                      data/data.json → 정적 HTML + sitemap/robots/og.png
index.html  404.html               정적 생성된 홈 · 없는 주소 안내
how/  t/  c/  notes/               코드 안내 · 주제 7 · 조건 53 · 노트 정적 페이지
assets/style.css  app.js  conditions.js  og.png  favicon.svg
data/data.json                     스냅샷 원본 (API 응답에서 계산)
scripts/config.json  entity_types.json  weekly-snapshot.workflow.yml
sitemap.xml  robots.txt            검색 색인용
tests/test_data.py
```
