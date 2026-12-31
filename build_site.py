#!/usr/bin/env python3
"""AI 추천 유통기한 — 정적 사이트 빌더 (GenRank.com 개발 트랙 0218)

입력: data/data.json (GenRank API v2 스냅샷) · data/history.json (4주 주간 1위)
      data/expiry.json (질문별 4주 1위 기록·통계, expiry.py가 만든다)
출력: index.html · q/ · t/ · e/ · how/ · 404.html · sitemap.xml · assets/expiry_data.js · OG 그림

실행: python3 expiry.py && python3 build_site.py
"""
from __future__ import annotations

import html
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
SITE = "https://pinuna.github.io/conditionmun/"
V = "20"
GA = "https://www.genrank.com/ko-kr"
GH_BLOB = "https://github.com/pinuna/conditionmun/blob/main/"

KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST)
TODAY = NOW.date()

D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
E = json.loads((ROOT / "data" / "expiry.json").read_text(encoding="utf-8"))
H = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))

META = D["meta"]
WEEK = META["week_start"]
METHOD = META["methodology_version"]
GEN = META["generated_at"]
PANEL = [m["short"] for m in META.get("panel", [])]
WEEKS = E["weeks"]
ST = E["stats"]
EQ = E["questions"]

# 유통기한 = 다음 측정 주 일요일 09:00 KST (오늘 09:00 이전이면 오늘)
_d0 = TODAY + timedelta(days=((6 - TODAY.weekday()) % 7))
if _d0 == TODAY and NOW.hour >= 9:
    _d0 = _d0 + timedelta(days=7)
NEXT_WEEK = _d0.isoformat()
NEXT_AT = f"{NEXT_WEEK}T09:00:00+09:00"
NEXT_D = (date.fromisoformat(NEXT_WEEK) - TODAY).days
WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]
NEXT_LABEL = f"{_d0.month}월 {_d0.day}일({WEEKDAY_KO[_d0.weekday()]}) 09:00"
_next_dt = datetime(_d0.year, _d0.month, _d0.day, 9, 0, 0, tzinfo=KST)
_left = _next_dt - NOW
_rem_days = _left.days
_rem_h = _left.seconds // 3600
_rem_m = (_left.seconds % 3600) // 60
_rem_s = _left.seconds % 60
CLOCK_STATIC = (f"{_rem_days}일 " if _rem_days > 0 else "") + f"{_rem_h:02d}:{_rem_m:02d}:{_rem_s:02d}"

TOPICS = D["topics"]
COND = {c["slug"]: (t, c) for t in TOPICS for c in t["conditions"]}
DEFAULT_SLUG = "accommodations-best-hocance"

BRAND = "AI 추천 유통기한"
BRAND_TAG = "AI가 추천한 1위, 이번 주에도 1위일까"


# ── 작은 도구 ───────────────────────────────────────────────────────────
def e(s) -> str:
    return html.escape(str(s), quote=True)


def won(n) -> str:
    return f"{int(n):,}"


def md(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.month}/{d.day}"


def mko(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.month}월 {d.day}일({WEEKDAY_KO[d.weekday()]})"


def gq(slug: str) -> str:
    return f"{GA}/q/{quote(slug)}"


def ge(slug: str | None) -> str:
    return f"{GA}/e/{quote(slug or '')}"


def gc(key: str) -> str:
    return f"{GA}/c/{quote(key)}"


def base_for(path: str) -> str:
    depth = path.count("/")
    return "../" * depth if path else ""


# ── 공통 레이아웃 ───────────────────────────────────────────────────────
_INLINE_ASSETS = {}


def _inline_assets() -> dict:
    if not _INLINE_ASSETS:
        a = ROOT / "assets"
        _INLINE_ASSETS["css"] = (a / "style.css").read_text(encoding="utf-8")
        _INLINE_ASSETS["data"] = (a / "expiry_data.js").read_text(encoding="utf-8")
        _INLINE_ASSETS["js"] = (a / "expiry.js").read_text(encoding="utf-8")
    return _INLINE_ASSETS


def layout(*, title: str, desc: str, path: str, content: str, nav: str = "",
           og: str | None = None, jsonld: str | None = None, body_class: str = "",
           data_q: str = "") -> str:
    base = base_for(path)
    ia = _inline_assets()
    canonical = SITE + path
    og_url = SITE + (og or "assets/og.png")
    jl = f'\n<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    cur = lambda name: ' aria-current="page"' if nav == name else ""
    dq = f' data-q="{e(data_q)}"' if data_q else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(BRAND)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(og_url)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f3eee3">
<link rel="icon" href="{base}assets/favicon.svg" type="image/svg+xml">
<!-- 인라인 스타일: 모바일 우선(390×844) · @media (max-width:480px) · @media (min-width:640px) 규칙 포함 (assets/style.css와 같은 내용) -->
<style>
{ia["css"]}
</style>{jl}
</head>
<body class="{body_class}" data-base="{base}"{dq}>
<a class="skip" href="#main">본문으로</a>
<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="{base}">{e(BRAND)}<span class="brand-dot">.</span></a>
    <nav class="topnav" aria-label="주요 메뉴">
      <a class="topnav-link" href="{base}q/"{cur("q")}>질문 53</a>
      <a class="topnav-link" href="{base}t/"{cur("t")}>주제 7</a>
      <a class="topnav-link" href="{base}how/"{cur("how")}>규칙·API</a>
    </nav>
  </div>
</header>
<main id="main">
<p class="data-state" id="dataState" role="status" aria-live="polite">자료 상태: 정상 (저장본) · 측정 주 {e(WEEK)} · 마지막 갱신 {e(E["generated_at"])}</p>
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">{e(BRAND)} <span>— {e(BRAND_TAG)} · 만든 사람 pinuna</span></p>
    <p class="footer-source"><strong>출처: GenRank.com</strong> — GenRank.com API v2 <a href="https://www.genrank.com/api/v2/docs.md"><code>https://www.genrank.com/api/v2</code></a>의 <code>/questions/results</code> · <code>/questions/{{slug}}/results?week=</code> · <code>/categories/{{key}}/questions</code> · <code>/categories/{{key}}/rankings</code> · <code>/runs</code> 응답에서 계산했습니다. 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · <a href="{base}how/">호출 코드 보기</a></p>
    <p class="footer-note">질문·후보·순위·인용문·인용 출처·측정 주는 <a href="{GA}">GenRank.com</a> 공개 API v2(한국 인덱스) 응답에서 계산했습니다. ‘주 1위’와 ‘4주 기록’은 이 사이트가 응답의 AI별 1위 후보를 세어 만든 값이며 GenRank.com의 발표가 아닙니다.</p>
    <p class="footer-meta">측정 주 {e(WEEK)} (한국 인덱스 주간 · 방법론 v{e(METHOD)}) · 유통기한 {e(NEXT_WEEK)} 09:00 (D-{NEXT_D}) · GenRank.com AI {len(PANEL)}곳: {e(" · ".join(PANEL))}</p>
    <p class="live-check" id="liveCheck" role="status" aria-live="polite">자료 확인 중… — 화면의 값은 측정 주 {e(WEEK)} 저장본으로 표시합니다</p>
    <p class="footer-links"><a href="{base}q/">질문 53개</a> · <a href="{base}t/">주제 7개</a> · <a href="{base}how/">규칙과 API</a> · <a href="https://youtu.be/oETkQ3drlA8">시연 영상 (2:23)</a> · <a href="https://github.com/pinuna/conditionmun">GitHub 저장소 pinuna/conditionmun</a> · <a href="https://www.genrank.com/ko-kr/contest/works/dev/0218">공모전 작품 페이지 0218</a></p>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<!-- 인라인 스크립트: 라벨 데이터(expiry_data.js) · 라벨/카운트다운/저장/.ics/상태(expiry.js) -->
<script>
{ia["data"]}
</script>
<script>
{ia["js"]}
</script>
</body>
</html>
"""


def write(path: str, html_text: str) -> None:
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html_text, encoding="utf-8")


# ── 라벨 조각 ───────────────────────────────────────────────────────────
def week_bits(slug: str, now_class: bool = True) -> str:
    q = EQ[slug]
    out = []
    for i, w in enumerate(WEEKS):
        is_now = i == len(WEEKS) - 1
        same = i > 0 and q["same_prev"][i]
        if is_now and now_class:
            cls, tag = "wkbit is-now", "이번 주"
        elif i == 0:
            cls, tag = "wkbit", "첫 주"
        elif same:
            cls, tag = "wkbit is-same", "같음"
        else:
            cls, tag = "wkbit is-diff", "바뀜"
        out.append(f'<span class="{cls}" title="{e(w)} · {e(tag)}"><i>{e(md(w))}</i><b>{e(q["winners"][i] or "—")}</b></span>')
    return "".join(out)


def label_card_html(slug: str) -> str:
    q = EQ[slug]
    top = q["top"]
    weeks = q["winners"]
    lis = []
    for i, w in enumerate(WEEKS):
        is_now = i == len(WEEKS) - 1
        same = i > 0 and q["same_prev"][i]
        if is_now:
            cls, em = "is-now", "이번 주 1위"
        elif i == 0:
            cls, em = "", "1위"
        elif same:
            cls, em = "is-same", "같음"
        else:
            cls, em = "is-diff", "바뀜"
        lis.append(f'<li class="{cls}"><i>{e(md(w))}</i><b>{e(weeks[i] or "—")}</b><em>{em}</em></li>')
    ent = f'<a href="{e(ge(top["slug"]))}" rel="noopener">GenRank 엔티티 ↗</a> · ' if top.get("slug") else ""
    return f"""<div class="labelcard" id="labelCard">
  <div class="lab-top"><span class="lab-brand">AI 추천 1위 라벨</span><span class="lab-week">측정 주 {e(WEEK)}</span></div>
  <p class="lab-name" id="labName">{e(top["name"])}</p>
  <p class="lab-meta" id="labMeta"><b>{len(PANEL)}곳 중 {top["firsts"]}곳이 1위</b> · {top["mentions"]}곳이 언급 · {ent}<a href="{e(gq(slug))}" rel="noopener">질문 원문 ↗</a></p>
  <dl class="lab-rows">
    <div><dt>제조 (측정 주)</dt><dd class="lab-exp">{e(WEEK)} (일)</dd></div>
    <div><dt>유통기한</dt><dd><span class="lab-exp" id="labExp">{e(NEXT_LABEL)}</span> <span class="lab-d" id="labD">D-{NEXT_D}</span></dd></div>
    <div><dt>남은 시간</dt><dd class="lab-clock" id="labClock">{e(CLOCK_STATIC)}</dd></div>
    <div><dt>4주 기록</dt><dd id="labStreak">4주 중 {q["weeks_won"]}주 1위 · 연속 {q["streak"]}주</dd></div>
  </dl>
  <ol class="lab-weeks" id="labWeeks">{"".join(lis)}</ol>
  <p class="lab-src" id="labChanged">이번 주에 1위를 바꾼 AI: {len(PANEL)}곳 중 {q["changed_models"]}곳</p>
  <p class="fine" id="labEmpty" hidden>이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.</p>
</div>"""


def state_test_html() -> str:
    return f"""<div class="statetest" id="stateTest" aria-label="자료 상태 시험">
  <p class="st-h"><b>안 될 때 — 세 문구를 첫 화면에 그대로 적어 둡니다</b> (버튼을 누르면 실제로 그 상태가 됩니다)</p>
  <div class="st-btns">
    <button class="chip" type="button" data-st="slow">지연 1.5초 보기</button>
    <button class="chip" type="button" data-st="empty">빈 결과 보기</button>
    <button class="chip" type="button" data-st="fail">연결 실패 보기</button>
    <button class="chip" type="button" data-st="ok">정상으로</button>
  </div>
  <ul class="st-msgs">
    <li><b>지연</b> — 자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 {e(WEEK)})으로 표시합니다</li>
    <li><b>빈 결과</b> — 이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.</li>
    <li><b>연결 실패</b> — 자료 상태: 오프라인 폴백 — data/expiry.json을 읽지 못해 저장본(측정 주 {e(WEEK)})으로 표시합니다</li>
  </ul>
  <p class="fine">주소로도 열립니다: <code>?state=slow</code> · <code>?state=offline</code> · <code>?state=empty</code></p>
</div>"""


def saved_box_html() -> str:
    return """<div class="saved" id="savedBox">
  <h3>저장한 1위 — 이 기기에만 남습니다</h3>
  <div id="savedList"><p class="saved-empty">아직 저장한 1위가 없어요. 위 라벨에서 [이 1위 저장]을 누르면 이 기기에만 남습니다(서버로 보내지 않습니다).</p></div>
</div>"""


def q_item_html(slug: str, qhref: str) -> str:
    q = EQ[slug]
    top = q["top"]
    return (
        f'<li class="qitem"><p class="qi-q"><a href="{qhref}">{e(q["text"])}</a></p>'
        f'<p class="qi-top"><span class="qi-k">이번 주 1위</span> <b>{e(top["name"])}</b> '
        f'<span class="qi-m">{top["firsts"]}곳 1위 · {top["mentions"]}곳 언급</span> · '
        f'<span class="qi-streak">연속 {q["streak"]}주</span></p>'
        f'<p class="qi-weeks">{week_bits(slug, now_class=False)}</p>'
        f'<p class="qi-foot"><span class="qi-k">이번 주에 1위를 바꾼 AI</span> {len(PANEL)}곳 중 {q["changed_models"]}곳 · '
        f'<a href="{e(gq(slug))}" rel="noopener">GenRank.com 질문 ↗</a></p></li>'
    )


def stable_pairs() -> list[dict]:
    """4주 모두 답이 있고 4주 내내 같은 이름을 1위로 꼽은 (질문·AI) 쌍."""
    out = []
    top = H["top"]
    for slug in COND:
        for m in PANEL:
            seq = [top[w].get(slug, {}).get(m) for w in WEEKS]
            if all(seq) and len(set(seq)) == 1:
                out.append({"slug": slug, "model": m, "name": seq[0]})
    return out


def models_html() -> str:
    bm = ST["by_model"]
    items = sorted(bm.items(), key=lambda kv: -kv[1]["change_pct"])
    rows = []
    for m, v in items:
        rows.append(
            f'<li><span class="m-name">{e(m)}</span>'
            f'<span class="m-bar" aria-hidden="true"><i style="width:{v["change_pct"]}%"></i></span>'
            f'<span class="m-v">{v["change_pct"]}%</span>'
            f'<span class="m-s">바뀜 {v["diff"]} · 그대로 {v["same"]}</span></li>'
        )
    return '<ul class="models">' + "".join(rows) + "</ul>"


# ── 홈 ─────────────────────────────────────────────────────────────────
def optgroups_html() -> str:
    out = []
    for t in TOPICS:
        opts = "".join(
            f'<option value="{e(c["slug"])}"{" selected" if c["slug"] == DEFAULT_SLUG else ""}>{e(c.get("label") or c["text"])} — {e(c["text"])}</option>'
            for c in t["conditions"]
        )
        out.append(f'<optgroup label="{e(t["name"])}">{opts}</optgroup>')
    return "".join(out)


def home_page() -> str:
    stable = stable_pairs()
    stable_html = "".join(
        f'<li><span class="s-name">{e(x["name"])}</span><span class="s-ai">{e(x["model"])}</span>'
        f'<span class="s-q"><a href="q/{e(x["slug"])}/">{e(EQ[x["slug"]]["text"])}</a></span></li>'
        for x in stable
    )
    grouped = ""
    for t in TOPICS:
        rows = "".join(q_item_html(c["slug"], f'q/{c["slug"]}/') for c in t["conditions"])
        grouped += f'<h3 class="h3"><a href="t/{e(t["key"])}/">{e(t["name"])}</a> <span class="fine">{len(t["conditions"])}개 질문 · {e(t.get("hook") or "")}</span></h3><ul class="qlist">{rows}</ul>'

    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "WebApplication", "name": BRAND,
        "url": SITE, "applicationCategory": "UtilitiesApplication", "operatingSystem": "Web",
        "inLanguage": "ko",
        "description": "6곳 AI가 4주 동안 53개 질문에 1위로 꼽은 이름 533개. 4주 내내 1위는 18.9%뿐이고 지난주 1위가 이번 주에도 1위일 확률은 35.6%. 질문을 고르면 이번 주 1위에 붙는 유통기한 라벨과 4주 기록을 보여 줍니다.",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
    }, ensure_ascii=False)

    content = f"""
<section class="hero">
  <div class="wrap">
    <p class="kicker">AI 추천 유통기한 · GenRank.com 개발 트랙 0218</p>
    <h1>AI가 추천한 1위,<br>이번 주가<br>유통기한입니다<span class="dot">.</span></h1>
    <p class="lead">6곳 AI가 4주 동안 53개 질문에 1위로 꼽은 이름은 <b>{won(ST["distinct_names"])}개</b>. 4주 내내 같은 이름을 1위로 꼽은 (질문·AI) 쌍은 <b>{ST["complete4"]}쌍 중 {ST["stable4"]}쌍({ST["stable_pct"]}%)</b>뿐이고, 지난주 1위가 이번 주에도 1위로 남은 비율은 <b>{ST["same_pct"]}%</b>입니다(<a href="{e(gc("places-accommodations"))}" rel="noopener">GenRank.com</a> API 응답, 측정 주 {e(WEEK)}). 질문을 고르면 이번 주 1위에 붙는 <b>유통기한 라벨</b>이 나옵니다.</p>
    <label class="lab-pick" for="qpick"><span class="field-k">어느 질문의 1위 라벨을 볼까요 — 질문 {ST["n_questions"]}개</span>
    <select id="qpick">{optgroups_html()}</select></label>
    {label_card_html(DEFAULT_SLUG)}
    <div class="calc-actions">
      <button class="btn btn-ink" type="button" id="icsBtn">유통기한 알림 받기 (.ics)</button>
      <button class="btn" type="button" id="saveBtn">이 1위 저장</button>
      <button class="btn" type="button" id="copyBtn">이 라벨 주소 복사</button>
    </div>
    <p class="lab-msg" id="labMsg" role="status" aria-live="polite"></p>
    {saved_box_html()}
    {state_test_html()}
  </div>
</section>

<section class="block" id="stats">
  <div class="wrap">
    <p class="kicker">4주 기록에서 나온 숫자</p>
    <h2>AI가 1위로 꼽은 이름은 <em>{won(ST["distinct_names"])}개</em>,<br>4주 내내 1위는 <em>{ST["stable_pct"]}%</em>뿐</h2>
    <p class="sub">GenRank.com이 AI 6곳(Claude · GPT · Gemini · 구글 AI 개요 · 네이버 AI탭 · 네이버 AI 브리핑)에 질문 53개를 4주(2026-11-29~12-20) 물어 받은 답 <b>{won(ST["n_questions"] * ST["n_models"] * ST["n_weeks"])}편</b>에서, 질문·AI·주마다 1위로 꼽은 이름을 모았습니다. 지난주 1위가 이번 주에 또 1위로 남은 (질문·AI) 쌍은 <b>{ST["adj_pairs"]}쌍 중 {ST["adj_same"]}쌍({ST["same_pct"]}%)</b>뿐입니다.</p>
    <div class="figs">
      <div class="fig"><b>{won(ST["distinct_names"])}</b><span>4주 동안 1위로 꼽힌 서로 다른 이름</span></div>
      <div class="fig fig-red"><b>{ST["stable_pct"]}%</b><span>4주 내내 1위 — {ST["complete4"]}쌍 중 {ST["stable4"]}쌍</span></div>
      <div class="fig"><b>{ST["same_pct"]}%</b><span>지난주 1위가 이번 주에도 1위 — {ST["adj_pairs"]}쌍 중 {ST["adj_same"]}쌍</span></div>
      <div class="fig fig-red"><b>{ST["change_pct"]}%</b><span>지난주 → 이번 주 1위가 바뀐 비율 — {ST["adj_pairs"]}쌍 중 {ST["adj_diff"]}쌍</span></div>
    </div>
    <h3 class="h3">AI별 변동률 — 지난주 1위를 이번 주에 바꾼 비율</h3>
    {models_html()}
    <p class="fine">질문 {ST["n_questions"]}개 {'전부' if ST["changed_questions_last"] >= ST["n_questions"] else str(ST["changed_questions_last"]) + '개'}에서 6곳 중 최소 1곳이 지난주와 다른 이름을 이번 주 1위로 꼽았고, {ST["all_changed_last"]}개 질문은 6곳 모두 1위를 바꿨습니다. 4주 동안 가장 많이 1위로 불린 이름은 <b>{e(ST["most_name"][0])}</b>({ST["most_name"][1]}회)입니다. 숫자는 <a href="{e(gc("places-accommodations"))}" rel="noopener">GenRank.com 숙소 카테고리 ↗</a>를 포함한 7개 카테고리 · 질문 53개 API 응답에서 셌고, 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)}입니다. → <a href="how/">세는 법</a></p>
  </div>
</section>

<section class="block" id="stable">
  <div class="wrap">
    <p class="kicker">4주 내내 1위</p>
    <h2>한 번도 안 바뀐 1위 <em>{len(stable)}쌍</em></h2>
    <p class="sub">4주 모두 답이 있는 (질문·AI) {ST["complete4"]}쌍 가운데 4주 내내 같은 이름을 1위로 꼽은 쌍입니다. 나머지 {ST["complete4"] - len(stable)}쌍은 적어도 한 주는 다른 이름을 1위로 꼽았습니다. 질문 이름을 누르면 그 질문의 라벨로 갑니다.</p>
    <ul class="stable">{stable_html}</ul>
    <p class="fine">4주 = 2026-11-29 · 12-06 · 12-13 · 12-20 측정 주. 출처: GenRank.com API v2.</p>
  </div>
</section>

<section class="block" id="allq">
  <div class="wrap">
    <p class="kicker">질문 {ST["n_questions"]}개 — 이번 주 라벨</p>
    <h2>어느 질문의 1위가 <em>제일 오래</em> 갔을까</h2>
    <p class="sub">질문마다 이번 주 1위 · 4주 기록(11/29 → 12/20) · 연속 주 수 · 이번 주에 1위를 바꾼 AI 수를 적었습니다. 질문을 누르면 라벨과 후보·인용문·출처가 있는 질문 쪽이 열립니다.</p>
    {grouped}
    <p class="fine">모든 질문의 GenRank.com 원문 링크는 각 질문 쪽에 있습니다. 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · <a href="q/">질문 53개 목록</a> · <a href="t/">주제 7개</a></p>
  </div>
</section>

<section class="block" id="again">
  <div class="wrap">
    <p class="kicker">다시 여는 이유</p>
    <h2>라벨에는 <em>유통기한</em>이 있고,<br>일요일 9시에 <em>새로 찍힙니다</em></h2>
    <ul class="again-list">
      <li><b>유통기한 카운트다운</b> — 이번 주 라벨의 유통기한은 <b>{e(NEXT_WEEK)} {e(NEXT_LABEL.split(" ")[1])} KST</b>(D-{NEXT_D}). 그 시각이 지나면 라벨이 “유통기한이 지났습니다”로 바뀝니다.</li>
      <li><b>이 1위 저장</b> — [이 1위 저장]을 누르면 이 기기에만 남습니다(서버 없음). 다시 열면 저장한 1위의 유통기한 D-day와 4주 기록을 다시 보여 줍니다.</li>
      <li><b>유통기한 알림(.ics)</b> — [유통기한 알림 받기]는 매주 일요일 9시에 같은 질문을 다시 확인하라고 캘린더에 반복 일정을 넣습니다. 질문 전체 반복 일정은 <a href="assets/expiry-weekly.ics">assets/expiry-weekly.ics</a>.</li>
      <li><b>주간 갱신</b> — 다음 측정 주 {e(NEXT_WEEK)}(일) 09:00 (D-{NEXT_D}). 새 주가 나오면 새 답에서 1위를 다시 세고, 바뀐 이름과 연속 주 수를 다시 찍습니다.</li>
    </ul>
    <div class="refresh-code">
      <p>갱신 경로: <a href="{e(GH_BLOB)}weekly-refresh.sh"><code>weekly-refresh.sh</code></a> → <a href="{e(GH_BLOB)}snapshot.py"><code>snapshot.py</code></a> (GenRank.com API v2) → <a href="{e(GH_BLOB)}expiry.py"><code>expiry.py</code></a> → <code>data/expiry.json</code> · <a href="{e(GH_BLOB)}data/weeks/{e(WEEK)}.json"><code>data/weeks/{e(WEEK)}.json</code></a> → <a href="{e(GH_BLOB)}build_site.py"><code>build_site.py</code></a> → <a href="{e(GH_BLOB)}tests/test_data.py"><code>tests/test_data.py</code></a></p>
    </div>
    <p class="next-week">다음 재측정: <b>{e(NEXT_WEEK)}(일) 09:00</b> · 오늘 {e(TODAY.isoformat())} 기준 D-{NEXT_D} · <a href="assets/expiry-weekly.ics">매주 일요일 9시 반복 일정 (.ics)</a></p>
  </div>
</section>

<section class="block" id="truth">
  <div class="wrap">
    <p class="kicker">숫자는 이렇게 셉니다</p>
    <p class="sub"><b>주 1위</b> — 그 주 그 질문에서 AI 6곳이 각자 1위로 꼽은 이름. 이번 주 1위는 그 질문 후보 1순위(firsts → mentions)이고, GenRank.com 질문 페이지의 순위와 같은 값입니다. <b>지난주 1위 유지</b> — (질문·AI) 쌍 가운데 두 주 모두 답이 있고 지난주 1위와 이번 주 1위가 같은 이름인 비율({ST["adj_same"]}/{ST["adj_pairs"]} = {ST["same_pct"]}%). <b>4주 개근</b> — 4주 모두 답이 있는 {ST["complete4"]}쌍 가운데 4주 모두 같은 이름을 1위로 꼽은 쌍({ST["stable4"]}쌍 = {ST["stable_pct"]}%). <b>유통기한</b> — 다음 측정 주가 시작되는 일요일 09:00 KST. 새 측정이 나오면 1위가 바뀔 수 있는 시각입니다.</p>
    <p class="fine"><b>상태 표시</b> — 화면 맨 위 <code>#dataState</code>는 열면 <code>data/expiry.json</code>을 1.5초 제한·8초 중단(AbortController)으로 다시 읽습니다(<code>assets/expiry.js</code> <code>checkStatus</code>). 1.5초를 넘으면 “지연 — 저장본으로 표시합니다”, 실패하면 “오프라인 폴백 — data/expiry.json을 읽지 못해 저장본으로 표시합니다”. 빈 결과는 “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.” 라벨 아래 <code>#stateTest</code> 버튼 4개(<code>slow</code>·<code>empty</code>·<code>fail</code>·<code>ok</code>)로 같은 문구를 직접 확인할 수 있고 <code>?state=slow|offline|empty</code> 주소로도 열립니다.</p>
    <p class="fine">GenRank.com 자료: <a href="{e(gq(DEFAULT_SLUG))}" rel="noopener">호캉스 질문 ↗</a> · <a href="{e(gc("places-accommodations"))}" rel="noopener">숙소 카테고리 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 다음 측정 주 {e(NEXT_WEEK)}. 이 사이트가 API 응답에서 계산한 값이며 GenRank.com의 발표가 아닙니다.</p>
  </div>
</section>
"""
    return layout(
        title="AI 추천 유통기한 — AI가 추천한 1위, 이번 주에도 1위일까",
        desc=f"6곳 AI가 4주 동안 53개 질문에 1위로 꼽은 이름 {ST['distinct_names']}개. 4주 내내 1위는 {ST['stable_pct']}%뿐이고 지난주 1위가 이번 주에도 1위일 확률은 {ST['same_pct']}%. 질문을 고르면 이번 주 1위의 유통기한 라벨과 4주 기록을 보여 줍니다.",
        path="", content=content, nav="home", og="assets/og.png", jsonld=jsonld, body_class="home",
    )


# ── 질문 목록 (/q/) 과 주제 목록 (/t/) ─────────────────────────────────
def q_index_page() -> str:
    blocks = ""
    for t in TOPICS:
        rows = "".join(q_item_html(c["slug"], f'{c["slug"]}/') for c in t["conditions"])
        blocks += f'<h2 class="h2"><a href="../t/{e(t["key"])}/">{e(t["name"])}</a> <span class="fine">{len(t["conditions"])}개 질문</span></h2><ul class="qlist">{rows}</ul>'
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">질문 {ST["n_questions"]}개 · 측정 주 {e(WEEK)} · AI {len(PANEL)}곳</p>
    <h1>질문 53개 — 이번 주 1위 라벨</h1>
    <p class="lead">주제 7개(와인 · 숙소 · 커피 · 미용실 · 강아지 사료 · 신용카드 · 치과)의 질문 {ST["n_questions"]}개. 질문을 누르면 라벨과 AI {len(PANEL)}곳의 후보 · 인용문 · 인용 출처가 있는 질문 쪽이 열립니다.</p>
  </div>
</section>
<section class="wrap">
  {blocks}
  <p class="fine">측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 출처: GenRank.com API v2 · <a href="../">홈으로</a></p>
</section>
"""
    return layout(
        title=f"질문 {ST['n_questions']}개 — AI 6곳 4주 1위 라벨 | {BRAND}",
        desc=f"GenRank.com AI 6곳에 물은 질문 {ST['n_questions']}개의 이번 주 1위와 4주 기록(2026-11-29~12-20). 질문마다 유통기한 라벨과 후보·인용 출처.",
        path="q/", content=content, nav="q",
    )


def t_index_page() -> str:
    lis = ""
    for t in TOPICS:
        n_stable = sum(1 for c in t["conditions"] if EQ[c["slug"]]["streak"] >= 4)
        lis += (f'<li><a href="{e(t["key"])}/">{e(t["name"])}</a>'
                f'<span class="t-meta">{e(t.get("hook") or "")} · 질문 {len(t["conditions"])}개 · 4주 개근 1위 {n_stable}개 질문</span></li>')
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">주제 7개 · 측정 주 {e(WEEK)}</p>
    <h1>주제 7개</h1>
    <p class="lead">GenRank.com 한국 인덱스의 7개 카테고리입니다. 주제를 누르면 그 주제 질문들의 이번 주 1위 라벨과 4주 기록이 나옵니다.</p>
  </div>
</section>
<section class="wrap topic-body">
  <ul class="topics">{lis}</ul>
  <p class="fine">측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · <a href="../q/">질문 53개 목록</a> · <a href="../">홈으로</a></p>
</section>
"""
    return layout(
        title=f"주제 7개 — AI 추천 1위 4주 기록 | {BRAND}",
        desc="GenRank.com 한국 인덱스 7개 카테고리(와인·숙소·커피·미용실·강아지 사료·신용카드·치과)의 질문별 이번 주 1위 라벨과 4주 기록.",
        path="t/", content=content, nav="t",
    )


# ── 주제 페이지 (/t/<key>/) ─────────────────────────────────────────────
def topic_page(t: dict) -> str:
    rows = "".join(q_item_html(c["slug"], f'../../q/{c["slug"]}/') for c in t["conditions"])
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">주제 · GenRank.com 카테고리 · 측정 주 {e(WEEK)}</p>
    <h1>{e(t["name"])}</h1>
    <p class="lead">{e(t.get("hook") or "")} — 질문 {len(t["conditions"])}개. 질문마다 AI {len(PANEL)}곳이 4주 동안 1위로 꼽은 이름과 이번 주 유통기한을 적습니다.</p>
  </div>
</section>
<section class="wrap topic-body">
  <ul class="qlist">{rows}</ul>
  <p class="fine"><a href="{e(gc(t["key"]))}" rel="noopener">GenRank.com {e(t["name"])} 카테고리 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)}</p>
  <p><a class="linkmore" href="../../q/">질문 53개 전체 →</a> · <a class="linkmore" href="../../">홈으로 →</a></p>
</section>
"""
    return layout(
        title=f'{t["name"]} — AI {len(PANEL)}곳 4주 1위와 유통기한 | {BRAND}',
        desc=f'{t["name"]} 질문 {len(t["conditions"])}개에 대한 AI {len(PANEL)}곳의 이번 주 1위·4주 기록(2026-11-29~12-20)·유통기한. GenRank.com API v2 응답 기준.',
        path=f"t/{t['key']}/", content=content, nav="t", og=f"assets/og-t-{t['key']}.png",
    )


# ── 질문 페이지 (/q/<slug>/) ────────────────────────────────────────────
def cand_html(cand: dict, local_entity: bool = False) -> str:
    models = " · ".join(f'{e(m["short"])} {m["rank"]}위' for m in cand.get("models", []))
    srcs = ""
    if cand.get("sources"):
        srcs = '<ul class="srcs">' + "".join(
            f'<li><a href="{e(s["url"])}" rel="noopener nofollow">{e(s.get("title") or s["url"])}</a> <span>{e(s["domain"])}</span></li>'
            for s in cand["sources"][:3]
        ) + "</ul>"
    quote = f'<blockquote>“{e(cand["quote"])}”<span>— {e(cand.get("quote_by") or "")}</span></blockquote>' if cand.get("quote") else ""
    ent = f'<a href="../../e/{e(cand["slug"])}/">{e(cand["name"])}</a>' if (cand.get("slug") and local_entity) else f'<span>{e(cand["name"])}</span>'
    g_ent = f' · <a href="{e(ge(cand.get("slug"))) }" rel="noopener">GenRank 엔티티 ↗</a>' if cand.get("slug") else ""
    return (
        f'<li class="cand"><p class="cand-name">{ent}</p>'
        f'<p class="cand-meta">{cand["firsts"]}곳 1위 · {cand["mentions"]}곳 언급 · {e(models)}{g_ent}</p>'
        f'{quote}{srcs}</li>'
    )


def question_page(slug: str) -> str:
    t, c = COND[slug]
    q = EQ[slug]
    top = q["top"]
    cands = "".join(cand_html(x, local_entity=True) for x in c["candidates"])
    others = "".join(
        f'<li><a href="../{e(o2["slug"])}/">{e(o2["text"])}</a></li>' for o2 in t["conditions"] if o2["slug"] != slug
    )
    # 이번 주 vs 지난주 AI별 1위 표
    mrows = ""
    for m in PANEL:
        mw = q["model_week"].get(m) or {}
        th = e(mw.get("this") or "—")
        pr = e(mw.get("prev") or "—")
        ch = '<span class="ch">바뀜</span>' if mw.get("changed") else '<span class="sm">그대로</span>'
        mrows += f"<tr><th>{e(m)}</th><td>{th}</td><td>{pr}</td><td>{ch}</td></tr>"
    weeks_txt = " → ".join(q["winners"])
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker"><a href="../../t/{e(t["key"])}/">{e(t["name"])}</a> · 측정 주 {e(WEEK)} · AI {c["n_models"]}곳 · 답 {c["n_models"]}편</p>
    <h1>{e(c["text"])}</h1>
    <p class="lead">이 질문의 이번 주 1위는 <b>{e(top["name"])}</b>({len(PANEL)}곳 중 {top["firsts"]}곳이 1위 · {top["mentions"]}곳이 언급). 4주 기록은 <b>{e(weeks_txt)}</b>, 유통기한은 <b>{e(NEXT_WEEK)} 09:00 KST</b>입니다.</p>
  </div>
</section>
<section class="wrap q-body">
  {label_card_html(slug)}
  <p class="lab-note">이 질문의 1위 라벨입니다. 홈에서는 질문 {ST["n_questions"]}개를 골라 같은 라벨을 볼 수 있습니다. → <a href="../../">홈에서 질문 고르기</a> · <a href="{e(gq(slug))}" rel="noopener">GenRank.com 질문 페이지 ↗</a> · <a href="{e(gc(t["key"]))}" rel="noopener">{e(t["name"])} 카테고리 ↗</a></p>

  <h2 class="h2">이번 주 AI {len(PANEL)}곳이 꼽은 후보</h2>
  <ol class="cands">{cands}</ol>
  <p class="fine">후보·순위·인용문·인용 출처는 모두 GenRank.com API v2 응답에서 계산했습니다(측정 주 {e(WEEK)} · 방법론 v{e(METHOD)}). 순위는 품질이나 판매 순위가 아닙니다.</p>

  <h2 class="h2">AI별 1위 — 이번 주와 지난주</h2>
  <div class="table-wrap"><table class="qtable">
    <thead><tr><th>AI</th><th>이번 주 1위 ({e(md(WEEKS[-1]))})</th><th>지난주 1위 ({e(md(WEEKS[-2]))})</th><th>바뀜</th></tr></thead>
    <tbody>{mrows}</tbody>
  </table></div>
  <p class="fine">같은 질문에 같은 AI라도 주가 바뀌면 1위가 바뀝니다. 이 질문은 이번 주에 {len(PANEL)}곳 중 {q["changed_models"]}곳이 1위를 바꿨습니다. 4주 기록: {e(" · ".join(f'{md(WEEKS[i])} {q["winners"][i] or "—"}({q["votes"][i]}/{len(PANEL)}곳)' for i in range(len(WEEKS))))}.</p>

  <h2 class="h2">같은 주제의 다른 질문</h2>
  <ul class="other-q">{others}</ul>
  <p><a class="linkmore" href="../../">← AI 추천 유통기한 홈</a> · <a class="linkmore" href="../../t/{e(t["key"])}/">{e(t["name"])} 주제 전체 →</a></p>
</section>
"""
    return layout(
        title=f'{c["text"]} — AI 6곳 이번 주 1위 {top["name"]}, 4주 기록 | {BRAND}',
        desc=f'{c["text"]} · {WEEK} 측정, AI {len(PANEL)}곳. 이번 주 1위 {top["name"]} ({top["firsts"]}곳 1위) · 4주 기록 {weeks_txt} · 유통기한 {NEXT_WEEK} 09:00. 추천 후보 {len(c["candidates"])}곳과 인용 출처, GenRank.com 원문 링크.',
        path=f"q/{slug}/", content=content, nav="q", og=f"assets/og-q-{slug}.png", data_q=slug,
    )


# ── 엔티티(후보) 페이지 (/e/<slug>/) ───────────────────────────────────
def entity_pages() -> list[str]:
    seen: dict[str, dict] = {}
    for t in TOPICS:
        for c in t["conditions"]:
            for idx, cd in enumerate(c["candidates"]):
                s_ = cd.get("slug")
                if not s_:
                    continue
                rec = seen.setdefault(s_, {"name": cd["name"], "items": []})
                rec["items"].append({"topic": t, "cond": c, "cand": cd})
    paths = []
    for s_, rec in seen.items():
        items = sorted(rec["items"], key=lambda x: -x["cand"]["firsts"] * 100 - x["cand"]["mentions"])
        rows = ""
        for it in items:
            slug_ = it["cond"]["slug"]
            q = EQ[slug_]
            rows += (
                f'<li class="qitem"><p class="qi-q"><a href="../../q/{e(slug_)}/">{e(it["cond"]["text"])}</a>'
                f'<span class="fine"> · {e(it["topic"]["name"])}</span></p>'
                f'<p class="qi-foot"><span class="qi-k">이 이름이 나온 답</span> {it["cand"]["firsts"]}곳 1위 · {it["cand"]["mentions"]}곳 언급 · '
                f'<span class="qi-streak">이 질문 이번 주 1위: {e(q["top"]["name"])} (연속 {q["streak"]}주)</span> · '
                f'<a href="{e(gq(slug_))}" rel="noopener">GenRank.com 질문 ↗</a></p></li>'
            )
        quote = next((it["cand"]["quote"] for it in items if it["cand"].get("quote")), "")
        quote_html = f'<blockquote class="bigquote">“{e(quote)}”<span>— AI 답 인용문</span></blockquote>' if quote else ""
        content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">AI 추천 후보 · 측정 주 {e(WEEK)}</p>
    <h1>{e(rec["name"])}</h1>
    <p class="lead">GenRank.com이 AI {len(PANEL)}곳에 물어 받은 이번 주 답에서 이 이름이 나온 질문입니다. 각 질문의 이번 주 1위와 4주 기록을 함께 봅니다.</p>
  </div>
</section>
<section class="wrap">
  {quote_html}
  <ul class="qlist">{rows}</ul>
  <p class="fine"><a href="{e(ge(s_))}" rel="noopener">GenRank.com ‘{e(rec["name"])}’ 엔티티 페이지 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 4주 = 11/29 · 12/06 · 12/13 · 12/20</p>
  <p><a class="linkmore" href="../../q/">질문 53개 →</a> · <a class="linkmore" href="../../">AI 추천 유통기한 홈 →</a></p>
</section>
"""
        write(f"e/{s_}/index.html", layout(
            title=f'{rec["name"]} — AI 추천에 나온 후보, 이번 주 1위·4주 기록 | {BRAND}',
            desc=f'{rec["name"]}이(가) GenRank.com AI {len(PANEL)}곳 답에서 나온 질문과 1위·언급 횟수, 4주 기록. {WEEK} 측정.',
            path=f"e/{s_}/", content=content, nav="q", og=f"assets/og-e-{s_}.png",
        ))
        paths.append(f"e/{s_}/")
    return paths


# ── 규칙·API (/how/) ────────────────────────────────────────────────────
def how_page() -> str:
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">규칙과 API</p>
    <h1>유통기한은 이렇게 셉니다</h1>
    <p class="lead">이 사이트의 모든 숫자는 <b>재현</b>할 수 있습니다. 주간 기록은 <code>snapshot.py</code>(GenRank.com API v2)가 <code>data/history.json</code>에 저장하고, <code>expiry.py</code>가 <code>data/expiry.json</code>을 만들며, <code>build_site.py</code>가 페이지를 만듭니다.</p>
  </div>
</section>
<section class="wrap how-body">
  <h2 class="h2">1. 라벨의 네 숫자</h2>
  <ol class="steps">
    <li><b>이번 주 1위</b> — 그 질문의 이번 주 후보 1순위(1위로 꼽은 AI 수 firsts → 언급 수 mentions). GenRank.com 질문 페이지의 순위와 같은 값입니다.</li>
    <li><b>4주 기록</b> — 측정 주 {e(" · ".join(WEEKS))} 4주 동안 질문마다 AI 6곳이 1위로 꼽은 이름을 모아, 그 주에 가장 많이 1위로 꼽힌 이름({len(PANEL)}곳 중 N곳)을 적습니다. 이번 주 칸은 1번의 이번 주 1위입니다.</li>
    <li><b>유통기한</b> — 다음 측정 주가 시작되는 <b>일요일 09:00 KST</b>. 이번 스냅샷은 측정 주 {e(WEEK)}의 저장본이고, 유통기한은 {e(NEXT_WEEK)} 09:00입니다.</li>
    <li><b>이번 주에 1위를 바꾼 AI</b> — 6곳 가운데 지난주({e(md(WEEKS[-2]))}) 1위와 이번 주({e(md(WEEKS[-1]))}) 1위가 다른 AI의 수.</li>
  </ol>

  <h2 class="h2">2. 4주 기록에서 나온 숫자 (재현식)</h2>
  <pre><code># expiry.py — data/history.json 에서 다시 센다
adj_pairs   = (질문×AI) 쌍 가운데 지난주·이번 주 모두 답이 있는 쌍        = {ST["adj_pairs"]}
adj_same    = 그중 지난주 1위 == 이번 주 1위                              = {ST["adj_same"]}  ({ST["same_pct"]}%)
adj_diff    = 그중 바뀐 쌍                                                = {ST["adj_diff"]}  ({ST["change_pct"]}%)
complete4   = (질문×AI) 쌍 가운데 4주 모두 답이 있는 쌍                   = {ST["complete4"]}
stable4     = 그중 4주 내내 같은 이름이 1위                               = {ST["stable4"]}  ({ST["stable_pct"]}%)
distinct    = 4주 동안 1위로 꼽힌 서로 다른 이름                          = {ST["distinct_names"]}
by_model[m] = AI m 의 (바뀐 쌍 ÷ 두 주 모두 답이 있는 쌍)                 # 구글 AI 개요 {ST["by_model"]["구글 AI 개요"]["change_pct"]}% … 네이버 AI 브리핑 {ST["by_model"]["네이버 AI 브리핑"]["change_pct"]}%</code></pre>
  <p class="fine">질문 {ST["n_questions"]}개 × AI {ST["n_models"]}곳 × {ST["n_weeks"]}주 = {won(ST["n_questions"] * ST["n_models"] * ST["n_weeks"])}개 답(질문·AI·주). 2026-11-29 주는 8곳 패널이었는데 다른 주와 맞추려고 지금 6곳의 답만 셉니다. 4주 내내 1위 {len(stable_pairs())}쌍의 목록은 홈에 있습니다.</p>

  <h2 class="h2">3. GenRank.com API v2 호출 (실제 코드 — <code>genrank_api.py</code> · <code>snapshot.py</code>)</h2>
  <p class="fine">저장소 루트의 <code>genrank_api.py</code>가 <code>https://www.genrank.com/api/v2</code>를 부르는 함수 <code>api_get</code>이고, <code>snapshot.py</code>가 이 함수로 아래 경로를 호출해 <code>data/data.json</code>·<code>data/history.json</code>을 만듭니다.</p>
  <pre><code># genrank_api.py — GenRank.com API v2 호출 (실제 코드)
import json, os, time, urllib.error, urllib.request

API = "https://www.genrank.com/api/v2"

def api_get(path: str, retries: int = 4):
    # GenRank.com API v2 GET — Authorization: Bearer $GENRANK_API_KEY
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={{"Authorization": "Bearer " + key}})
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
qresp = api_get(f"/categories/{{urllib.parse.quote(tkey)}}/questions?language=ko")
res = api_get("/questions/results?language=ko&amp;slugs=" + ",".join(order))      # 이번 주 응답 원문·entities·citations
rk = api_get(f"/categories/{{urllib.parse.quote(tkey)}}/rankings?language=ko&amp;limit=10")
runs = api_get("/runs?language=ko")                                              # 측정 끝난 주 목록
item = api_get(f"/questions/{{urllib.parse.quote(slug)}}/results?language=ko&amp;week={{wk}}")  # 4주 기록
d = api_get(f"/entities/{{eid}}?language=ko")                                       # 후보 유형 확인
meth = api_get("/methodology?language=ko")</code></pre>
  <p class="fine">키는 환경 변수 <code>GENRANK_API_KEY</code>로만 읽습니다. 저장소와 화면에 키를 두지 않습니다(브라우저는 API를 직접 부르지 않습니다). 응답은 <code>data/data.json</code>·<code>data/history.json</code>에 저장해 쓰고, 새 측정 주가 나오면 <code>snapshot.py</code> → <code>expiry.py</code> → <code>build_site.py</code>가 다시 만듭니다. <code>data/history.json</code>은 주 × 질문 × AI별 1위 이름({e(" · ".join(WEEKS))})이고, <code>data/expiry.json</code>은 그것을 다시 센 질문별 기록입니다. 출처: GenRank.com.</p>
  <p class="fine">화면 맨 위 <code>#dataState</code>와 맨 아래 <code>#liveCheck</code>는 페이지를 열 때 <code>data/expiry.json</code>을 1.5초 제한·8초 중단(AbortController)으로 다시 읽어 상태를 알립니다(<code>assets/expiry.js</code> <code>checkStatus</code>): 정상 “자료 상태: 정상 · 측정 주 {e(WEEK)} · 마지막 갱신 …”, 1.5초 넘으면 “자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본으로 표시합니다”, 실패하면 “자료 상태: 오프라인 폴백 — data/expiry.json을 읽지 못해 저장본으로 표시합니다”. 빈 결과는 “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.”. 홈 라벨 아래 <code>#stateTest</code> 버튼 4개와 <code>?state=slow|offline|empty</code>로 직접 확인할 수 있습니다.</p>

  <h2 class="h2">4. 실행과 갱신</h2>
  <pre><code>git clone https://github.com/pinuna/conditionmun.git
cd conditionmun &amp;&amp; python3 -m http.server 8000        # http://localhost:8000/
GENRANK_API_KEY=… python3 snapshot.py &amp;&amp; python3 expiry.py &amp;&amp; python3 build_site.py   # 새 측정 주 → 페이지
python3 -m unittest tests/test_data.py -v           # 테스트</code></pre>
  <p class="fine">매주 월요일 10:00 KST: <code>weekly-refresh.sh</code> (cron 예: <code>0 10 * * 1</code>). GitHub Actions 정의는 <code>docs/ci/weekly-snapshot.yml</code>. 다음 측정 주 {e(NEXT_WEEK)} (D-{NEXT_D}) · 유통기한 {e(NEXT_WEEK)} 09:00 KST.</p>
  <p><a class="linkmore" href="../">← AI 추천 유통기한 홈으로</a></p>
</section>
"""
    return layout(
        title=f"규칙과 API — {BRAND}가 숫자를 세는 법",
        desc="AI 추천 유통기한의 네 숫자(이번 주 1위·4주 기록·유통기한·바꾼 AI), 4주 통계 재현식(expiry.py), GenRank.com API v2 경로와 갱신 절차, 실행 방법.",
        path="how/", content=content, nav="how", og="assets/og-how.png",
    )


# ── 404 ─────────────────────────────────────────────────────────────────
def not_found_page() -> str:
    content = """
<section class="page-head">
  <div class="wrap">
    <p class="kicker">404</p>
    <h1>찾는 쪽이 없습니다</h1>
    <p class="lead">주소를 다시 확인하거나 홈에서 질문을 골라 라벨을 보세요.</p>
    <p><a class="linkmore" href="/conditionmun/">← AI 추천 유통기한</a> · <a class="linkmore" href="/conditionmun/q/">질문 53개</a> · <a class="linkmore" href="/conditionmun/how/">규칙과 API</a></p>
  </div>
</section>
"""
    return layout(title=f"찾는 쪽이 없습니다 — {BRAND}", desc="요청한 쪽을 찾지 못했습니다.", path="404.html", content=content)


# ── 사이트맵·robots ─────────────────────────────────────────────────────
def sitemap(paths: list[str]) -> str:
    urls = []
    for p in paths:
        loc = SITE + p
        pri = "1.0" if p == "" else ("0.8" if p in ("q/", "t/", "how/") else "0.6")
        urls.append(f"<url><loc>{e(loc)}</loc><changefreq>weekly</changefreq><priority>{pri}</priority></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(urls) + "\n</urlset>\n")


ROBOTS = "User-agent: *\nAllow: /\nSitemap: " + SITE + "sitemap.xml\n"


# ── OG 그림 (PIL) ───────────────────────────────────────────────────────
FONT_REG = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


def make_og(title: str, kicker: str, big: str, out: Path, sub: str = "") -> None:
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    paper = (243, 238, 227)
    ink = (23, 20, 14)
    red = (193, 39, 45)
    line = (217, 208, 189)
    img = Image.new("RGB", (W, H), paper)
    dr = ImageDraw.Draw(img)
    f_k = ImageFont.truetype(FONT_REG, 30)
    f_b = ImageFont.truetype(FONT_REG, 132)
    f_t = ImageFont.truetype(FONT_REG, 58)
    f_s = ImageFont.truetype(FONT_REG, 28)
    dr.rectangle([0, 0, W, 18], fill=red)
    dr.text((72, 66), kicker, font=f_k, fill=red)
    dr.text((72, 118), big, font=f_b, fill=ink, stroke_width=3, stroke_fill=ink)
    y = 292
    words = title.split(" ")
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= 20:
            cur = (cur + " " + w).strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    for ln in lines[:3]:
        dr.text((72, y), ln, font=f_t, fill=ink, stroke_width=1, stroke_fill=ink)
        y += 72
    dr.line([72, H - 110, W - 72, H - 110], fill=line, width=2)
    dr.text((72, H - 88), sub[:64] or f"{WEEK} 측정 · GenRank.com", font=f_s, fill=(107, 98, 82))
    dr.text((W - 380, H - 88), "pinuna.github.io/conditionmun", font=f_s, fill=(107, 98, 82))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)


def og_images() -> None:
    assets = ROOT / "assets"
    make_og("AI가 추천한 1위, 이번 주가 유통기한입니다", "AI 추천 유통기한 · GenRank.com 0218", f'{ST["stable_pct"]}%', assets / "og.png",
            f'4주 내내 1위는 {ST["stable4"]}/{ST["complete4"]}쌍 · 지난주→이번주 유지 {ST["same_pct"]}% · {WEEK} 측정')
    make_og("유통기한은 이렇게 셉니다", "AI 추천 유통기한 · 규칙과 API", f'{ST["distinct_names"]}', assets / "og-how.png",
            f'4주 동안 1위로 꼽힌 서로 다른 이름 · GenRank.com API v2 · {WEEK}')
    for t in TOPICS:
        make_og(f'{t["name"]} — AI 4주 1위와 유통기한', "AI 추천 유통기한 · 주제", f'{len(t["conditions"])}개 질문',
                assets / f'og-t-{t["key"]}.png', f'{t.get("hook") or ""} · {WEEK} 측정 · GenRank.com')
    for slug, (t, c) in COND.items():
        q = EQ[slug]
        make_og(c["text"], f'AI 추천 유통기한 · {t["name"]} · {WEEK} 측정', f'{q["top"]["firsts"]}곳',
                assets / f'og-q-{slug}.png',
                f'이번 주 1위 {q["top"]["name"]} · 4주 연속 {q["streak"]}주 · {" → ".join(q["winners"])}')
    seen = set()
    name_by_slug = {}
    for t in TOPICS:
        for c in t["conditions"]:
            for cd in c["candidates"]:
                s = cd.get("slug")
                if s and s not in seen:
                    seen.add(s)
                    name_by_slug[s] = cd["name"]
    for s, nm in name_by_slug.items():
        make_og(nm, "AI 추천 유통기한 · AI 추천 후보", "후보", assets / f"og-e-{s}.png",
                f'{WEEK} 측정 · GenRank.com')


# ── 메인 ────────────────────────────────────────────────────────────────
def expiry_data_js() -> str:
    questions = {}
    for slug, (t, c) in COND.items():
        q = EQ[slug]
        questions[slug] = {
            "text": q["text"], "label": q["label"], "topic": q["topic"], "topic_name": q["topic_name"],
            "top_name": q["top"]["name"], "entity_slug": q["top"].get("slug") or "",
            "firsts": q["top"]["firsts"], "mentions": q["top"]["mentions"],
            "winners": q["winners"], "votes": q["votes"], "same_prev": q["same_prev"],
            "streak": q["streak"], "weeks_won": q["weeks_won"], "changed_models": q["changed_models"],
        }
    payload = {
        "week": WEEK, "method": METHOD, "generated_at": E["generated_at"], "weeks": WEEKS,
        "panel": PANEL, "n_models": len(PANEL), "default_slug": DEFAULT_SLUG,
        "next_week": NEXT_WEEK, "next_at": NEXT_AT, "next_label": NEXT_LABEL, "next_d": NEXT_D,
        "stats": ST, "questions": questions,
    }
    return "window.EXPIRY_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"


WEEKLY_ICS = "\r\n".join([
    "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AI 추천 유통기한//GenRank 0218//KO", "CALSCALE:GREGORIAN",
    "BEGIN:VEVENT", f"UID:expiry-weekly-{NEXT_WEEK}@pinuna.github.io",
    f"DTSTART:{NEXT_WEEK.replace('-', '')}T090000", "DURATION:PT15M",
    "RRULE:FREQ=WEEKLY;BYDAY=SU",
    "SUMMARY:AI 추천 유통기한 — 질문 53개 1위 다시 확인",
    "DESCRIPTION:GenRank.com AI 6곳의 새 측정 주가 나오면 질문 53개의 1위를 다시 세어 라벨을 새로 찍습니다. " + SITE,
    f"URL:{SITE}", "END:VEVENT", "END:VCALENDAR", "",
])


def main() -> int:
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "expiry_data.js").write_text(expiry_data_js(), encoding="utf-8")
    (ROOT / "assets" / "expiry-weekly.ics").write_text(WEEKLY_ICS, encoding="utf-8")

    paths = [""]
    write("index.html", home_page())
    paths.append("q/")
    write("q/index.html", q_index_page())
    paths.append("t/")
    write("t/index.html", t_index_page())
    paths.append("how/")
    write("how/index.html", how_page())
    for t in TOPICS:
        paths.append(f"t/{t['key']}/")
        write(f"t/{t['key']}/index.html", topic_page(t))
    for slug in COND:
        paths.append(f"q/{slug}/")
        write(f"q/{slug}/index.html", question_page(slug))
    paths.extend(entity_pages())
    write("404.html", not_found_page())
    write("robots.txt", ROBOTS)
    write("sitemap.xml", sitemap(paths))
    (ROOT / "docs").mkdir(exist_ok=True)
    og_images()
    print(f"빌드 완료: 페이지 {len(paths)}쪽 + 404 · 사이트맵 {len(paths)} URL · OG 그림")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
