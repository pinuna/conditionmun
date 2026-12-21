#!/usr/bin/env python3
"""data/data.json → 「조건문 실험실」 정적 HTML 사이트.

만드는 쪽: 홈 · 주제 7 · 조건 53 · 맞대결(A vs B) 178 · 실험실(/lab/) · 노트 · how.
모든 결과가 HTML에 들어가 JavaScript 없이도 읽힌다.
JavaScript(lab.js)는 조건 고르기 · 처방전 계산 · 맞대결 · .ics 일정 저장을 담당한다.

실행: python3 snapshot.py  →  python3 build_site.py
"""
from __future__ import annotations

import html
import json
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

import lab_metrics as L

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
SITE = "https://pinuna.github.io/conditionmun/"
V = "13"  # 자산 버전 쿼리 (CSS/JS 바뀌면 올린다)

META = DATA["meta"]
STATS = META["stats"]
WEEK = META.get("week_start", "")
METHOD = META.get("methodology_version", "")
GEN = META.get("generated_at", "")
PANEL = {m["short"]: m["color"] for m in META.get("panel", [])}
PANEL_ORDER = [m["short"] for m in META.get("panel", [])]
NEXT_WEEK = ""
try:
    y, m, d = map(int, WEEK.split("-"))
    NEXT_WEEK = (date(y, m, d) + timedelta(days=7)).isoformat()
except Exception:
    pass

TOPIC_BY_KEY = {t["key"]: t for t in DATA["topics"]}
COND_BY_SLUG = {c["slug"]: (t, c) for t in DATA["topics"] for c in t["conditions"]}

# 조건 민감도 지표 (한 번만 계산)
LAB: dict[str, dict[str, dict]] = {}
for _t in DATA["topics"]:
    LAB[_t["key"]] = {}
    for _c in _t["conditions"]:
        _m = L.condition_metrics(_c)
        _m.update({"label": _c["label"], "slug": _c["slug"], "text": _c["text"]})
        LAB[_t["key"]][_c["slug"]] = _m

# 상황 프리셋: 주제마다 2개 (첫 번째가 기본)
PRESETS = {
    "products-food-wine": [
        {"name": "부모님 선물 와인", "labels": ["부모님 선물", "스테이크 페어링"], "when": "부모님 선물로 와인 한 병을 고르는 저녁"},
        {"name": "편의점에서 한 병", "labels": ["편의점에서", "가성비"], "when": "퇴근길 편의점에서 와인 한 병을 고를 때"},
    ],
    "places-accommodations": [
        {"name": "아이랑 겨울 여행", "labels": ["아이랑 키즈 리조트", "호캉스"], "when": "겨울방학, 아이를 데리고 갈 숙소를 정할 때"},
        {"name": "부모님 모시고", "labels": ["부모님 모시고", "한옥 스테이"], "when": "부모님을 모시고 조용한 숙소를 찾을 때"},
    ],
    "products-food-coffee": [
        {"name": "아침 홈카페", "labels": ["홈카페", "고소한 원두"], "when": "집에서 아침 커피를 내려 마실 원두를 고를 때"},
        {"name": "사무실 스틱", "labels": ["스틱", "편의점 컵커피"], "when": "사무실 서랍에 넣어 둘 커피를 고를 때"},
    ],
    "services-beauty-hair": [
        {"name": "손상모 살리기", "labels": ["손상모 펌", "가격 대비 만족"], "when": "머리가 망가져 펌 상담을 받기 전"},
        {"name": "남자 펌", "labels": ["남자 펌", "헤드스파"], "when": "남자 펌을 할 미용실을 찾을 때"},
    ],
    "products-pets-dog-food": [
        {"name": "눈물 자국 걱정", "labels": ["눈물 자국", "가수분해"], "when": "강아지 눈물 자국 때문에 사료를 바꿀 때"},
        {"name": "노령견 한 봉지", "labels": ["노령견", "습식"], "when": "나이 든 강아지에게 맞는 한 봉지를 고를 때"},
    ],
    "services-financial-creditcards": [
        {"name": "사회초년생 첫 카드", "labels": ["사회초년생 첫 카드", "연회비 싼 카드"], "when": "첫 직장인, 첫 신용카드를 만들 때"},
        {"name": "해외여행 카드", "labels": ["해외여행 트래블카드", "항공 마일리지"], "when": "겨울 해외여행 전에 쓸 카드를 고를 때"},
    ],
    "services-health-dental": [
        {"name": "사랑니 미리", "labels": ["사랑니 발치", "합리적 네트워크 치과"], "when": "사랑니가 아프기 전에 치과를 알아볼 때"},
        {"name": "어린이 치과", "labels": ["어린이 치과", "치과대학병원"], "when": "아이 치과를 처음 찾을 때"},
    ],
}

# 홈 "같은 주제, 다른 사람" 예시: 커피 주제 하나로 세 사람
HOME_PEOPLE = [
    ("집에서 아침 홈카페", "products-food-coffee", ["홈카페", "고소한 원두"], "집에서 아침 커피를 내려 마시는 사람"),
    ("사무실 서랍엔 스틱", "products-food-coffee", ["스틱", "편의점 컵커피"], "회사에서 간편하게 타 마시는 사람"),
    ("그냥 가장 좋은 브랜드", "products-food-coffee", ["가장 좋은 브랜드", "드립백"], "브랜드 이름만 알고 시작하는 사람"),
]

TIER_CLASS = {"폭풍": "t-storm", "갈림": "t-split", "흔들림": "t-wobble", "잔잔함": "t-calm"}


def e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def won(n) -> str:
    return f"{int(n):,}"


def og_image_url() -> str:
    return SITE + "assets/og.png"


def conds_by_labels(t: dict, labels: list[str]) -> list[dict]:
    by = {c["label"]: c for c in t["conditions"]}
    return [by[lab] for lab in labels if lab in by]


def preset_conditions(t: dict, idx: int = 0) -> list[dict]:
    return conds_by_labels(t, PRESETS[t["key"]][idx]["labels"])


def ab_url(t: dict, a: dict, b: dict, base: str = "") -> str:
    """같은 주제 조건 두 개의 맞대결 주소 (주제 안 순서대로 정규화)."""
    order = [c["slug"] for c in t["conditions"]]
    s1, s2 = a["slug"], b["slug"]
    if order.index(s1) > order.index(s2):
        s1, s2 = s2, s1
    return f"{base}ab/{t['key']}/{s1}--vs--{s2}/"


def pick_ab_pair(t: dict, sel_conds: list[dict]):
    key = t["key"]
    if len(sel_conds) >= 2:
        ranked = sorted(sel_conds, key=lambda c: (-LAB[key][c["slug"]]["score"], [x["slug"] for x in t["conditions"]].index(c["slug"])))
        a = ranked[0]
        b = next(c for c in reversed(ranked) if c["slug"] != a["slug"])
        return a, b
    c0 = sel_conds[0]
    best = None
    for c2 in t["conditions"]:
        if c2["slug"] == c0["slug"]:
            continue
        d = L.ab_diff(c0, c2, PANEL_ORDER)
        k = (d["flips"] == d["n_compared"], d["flips"], -len(d["common"]))
        if best is None or k > best[0]:
            best = (k, c2)
    return c0, (best[1] if best else c0)


def ab_verdict_word(d: dict) -> str:
    n = d["n_compared"] or 1
    if d["flips"] == d["n_compared"] and d["n_compared"]:
        return "모두 바뀜"
    if d["flips"] * 2 > n:
        return "대부분 바뀜"
    if d["flips"] * 2 == n:
        return "절반 바뀜"
    return "거의 그대로"


def ab_verdict_sentence(d: dict) -> str:
    n = d["n_compared"]
    f = d["flips"]
    common = len(d["common"])
    if n == 0:
        return "두 조건 모두 1위 후보를 꼽은 AI가 없어 비교할 수 없습니다."
    if f == n:
        return f"조건 하나를 바꿨을 뿐인데 1위 후보를 꼽은 AI {n}곳의 1위가 모두 바뀌었습니다. 공통 후보는 {common}곳."
    if f * 2 > n:
        return f"1위 후보를 꼽은 AI {n}곳 중 {f}곳의 1위가 바뀌었습니다. 두 조건에 함께 오른 후보는 {common}곳."
    if f == 0:
        return f"1위 후보를 꼽은 AI {n}곳이 두 조건에서 같은 곳을 꼽았습니다. 함께 오른 후보는 {common}곳."
    return f"1위 후보를 꼽은 AI {n}곳 중 {f}곳만 바뀌었습니다. 두 조건에 함께 오른 후보 {common}곳이 더 쓸모 있을 수 있습니다."


def tier_desc_html(tier: str) -> str:
    return e(L.tier_desc(tier))


# ── 공통 레이아웃 ─────────────────────────────────────────────────────
def layout(*, title: str, desc: str, canonical: str, base: str, content: str, nav: str = "", og: str | None = None, jsonld: str | None = None) -> str:
    cur = lambda name: ' aria-current="page"' if nav == name else ""
    og_url = og or og_image_url()
    jsonld_html = f'\n<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="조건문 실험실">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:image" content="{e(og_url)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#f6f1e8">
<link rel="icon" href="{base}assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{base}assets/style.css?v={V}">
<style>{INLINE_MOBILE_CSS}</style>{jsonld_html}
</head>
<body data-base="{base}">
<a class="skip" href="#main">본문으로</a>
<header class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="{base}">조건문<span class="brand-dot">.</span></a>
    <nav class="topnav" aria-label="주요 메뉴">
      <a class="topnav-link" href="{base}lab/"{cur("lab")}>실험실</a>
      <a class="topnav-link" href="{base}"{cur("home")}>주제</a>
      <a class="topnav-link" href="{base}notes/"{cur("notes")}>내 노트 <span class="pill" id="notesCount" aria-label="저장한 노트 수">0</span></a>
    </nav>
  </div>
</header>
<main id="main">
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">조건문 실험실 <span>— 조건을 바꾸면 6곳 AI의 1위가 어떻게 바뀌는지 재는 실험실 · 만든 사람 김서현</span></p>
    <p class="footer-note">순위·후보·인용문·출처는 모두 <a href="https://www.genrank.com/ko-kr">GenRank.com</a> 공개 API v2(한국 인덱스) 응답에서 계산했습니다. 조건 민감도 지수와 맞대결 결과는 그 응답으로 이 사이트가 계산한 값입니다. AI가 추천한 순위는 품질이나 판매 순위가 아닙니다.</p>
    <p class="footer-meta">측정 주 {e(WEEK)} (한국 인덱스 주간) · 방법론 v{e(METHOD)}{(" · 다음 측정 주 " + e(NEXT_WEEK)) if NEXT_WEEK else ""} · 조건 질문 {won(STATS["conditions"])}개 · 주제 {won(STATS["topics"])}개 · 스냅샷 {e(GEN)}</p>
    <p class="live-check" id="liveCheck" role="status" aria-live="polite">스냅샷 확인 중…</p>
    <p class="footer-links"><a href="{base}how/">민감도 지수 계산식과 데이터를 만드는 코드</a> · <a href="{base}lab/">조건 민감도 실험실</a> · <a href="https://github.com/pinuna/conditionmun">GitHub 저장소 pinuna/conditionmun</a></p>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="{base}assets/conditions.js?v={V}" defer></script>
<script src="{base}assets/lab_data.js?v={V}" defer></script>
<script src="{base}assets/app.js?v={V}" defer></script>
<script src="{base}assets/lab.js?v={V}" defer></script>
</body>
</html>
"""


INLINE_MOBILE_CSS = ("@media (min-width:640px){.wrap{max-width:720px}.hero{padding-top:40px}}"
                     "@media (max-width:480px){.wrap{padding:0 16px}.hero{padding-top:22px}.hero .lead{font-size:15px}"
                     ".ledger-row{grid-template-columns:4.6em 1fr;gap:10px}.lnum{font-size:30px}.ltext{font-size:13.2px}"
                     ".topic-row{grid-template-columns:1.8em 1fr}.q-text{font-size:22px}"
                     ".cand-stats,.cand-models,.quote,.sources,.cand-linkrow{padding-left:0;margin-left:0}"
                     ".btn{min-height:46px}.q-actions .btn{flex:1 1 auto}.rep-num{font-size:54px}}")


# ── 처방 리포트 (서버·JS가 같은 모양으로 그린다) ─────────────────────
def render_report(t: dict, sel_conds: list[dict], *, base: str, show_lab_link: bool = True) -> str:
    key = t["key"]
    ms = [LAB[key][c["slug"]] for c in sel_conds]
    agg = L.aggregate(ms)
    most, least = agg["most"], agg["least"]
    a, b = pick_ab_pair(t, sel_conds)
    d = L.ab_diff(a, b, PANEL_ORDER)
    o1name = t["overall"][0]["name"]
    which = "고른 조건 모두에서" if agg["vanish_n"] == 0 else f"고른 {agg['n']}개 조건 중 <b>{agg['vanish_n']}개</b>에서"
    o1_line = (f"종합 1위 ‘{e(o1name)}’가 {which} 6곳 AI 답변에 한 번도 나오지 않았습니다. 검색 1위가 내 조건의 답은 아닙니다."
               if agg["vanish_n"] else f"종합 1위 ‘{e(o1name)}’는 고른 조건 모두에서 6곳 답변에 남아 있었습니다. 그래도 AI가 꼽은 다른 후보도 함께 보세요.")
    o1_fact = (f"<b>‘{e(o1name)}’</b> — {which} 6곳 답변에 나오지 않음" if agg["vanish_n"]
               else f"<b>‘{e(o1name)}’</b> — 고른 조건 모두에서 6곳 답변에 살아남음")
    tier = agg["tier"]
    if tier == "폭풍":
        rx1 = "6곳 AI의 1위가 거의 다 갈립니다. 한 AI의 답을 정답처럼 쓰지 말고, 아래 질문 문장을 AI 두 곳 이상에 똑같이 물어 겹치는 후보를 고르세요."
    elif tier == "갈림":
        rx1 = f"AI마다 1위가 갈립니다. 가장 예민한 ‘{e(most['label'])}’ 조건을 붙인 질문 문장을 두 곳 이상 AI에 물어, 겹치는 후보부터 보세요."
    elif tier == "흔들림":
        rx1 = f"AI가 조금씩 갈립니다. 가장 예민한 ‘{e(most['label'])}’({most['score']}점) 조건을 하나 더 구체적으로 바꿔 다시 물어보세요."
    else:
        rx1 = "6곳 AI가 비슷하게 답하는 조건입니다. 이 조건만으로는 AI 차이를 보기 어려우니, 다른 조건을 하나 더 붙여 보세요."
    rx3 = (f"맞대결 추천: ‘{e(a['label'])}’ ↔ ‘{e(b['label'])}’ — 1위 후보를 꼽은 AI {d['n_compared']}곳 중 {d['flips']}곳의 1위가 바뀝니다. "
           f"함께 오른 후보 {len(d['common'])}곳.")
    question = ", ".join(c["label"] for c in sel_conds) + f" 조건에 맞는 {t['name']} 추천해 줘"
    slugs = ",".join(c["slug"] for c in sel_conds)
    cond_links = " · ".join(f'<a href="{base}c/{c["slug"]}/">{e(c["label"])}</a>' for c in sel_conds)
    lab_href = f"{base}lab/?topic={key}&c={slugs}"
    ab_href = ab_url(t, a, b, base)
    lab_btn = f'<a class="btn btn-primary" href="{e(lab_href)}">실험실에서 이 조합 열기</a> ' if show_lab_link else ""
    return f"""<div class="report" data-report="{e(key)}:{e(slugs)}">
  <p class="rep-kicker">조건 처방전 · {e(t['name'])}</p>
  <p class="rep-score"><span class="rep-num">{agg['score']}</span><span class="rep-of">/100</span><span class="rep-tier {TIER_CLASS.get(tier, '')}">{e(tier)}</span></p>
  <p class="rep-desc">{tier_desc_html(tier)}</p>
  <p class="rep-conds"><span class="rep-k">고른 조건 {agg['n']}개</span> {cond_links} <span class="rep-arrow">→</span> “{e(question)}”</p>
  <ul class="rep-facts">
    <li><span class="fk">가장 예민한 조건</span><span class="fv"><a href="{base}c/{most['slug']}/">‘{e(most['label'])}’</a> <b>{most['score']}점 · {e(most['tier'])}</b> — 6곳 중 <b>{most['consensus_votes']}곳</b>만 같은 후보를 1위로, 서로 다른 1위 후보 <b>{most['distinct_top']}곳</b></span></li>
    <li><span class="fk">종합 1위</span><span class="fv">{o1_fact}</span></li>
    <li><span class="fk">맞대결</span><span class="fv"><a href="{e(ab_href)}">‘{e(a['label'])}’ vs ‘{e(b['label'])}’</a> — {d['n_compared']}곳 중 <b>{d['flips']}곳</b>의 1위가 바뀜 · 공통 후보 <b>{len(d['common'])}곳</b></span></li>
  </ul>
  <div class="rep-rx">
    <p class="rep-rx-k">오늘의 처방</p>
    <ol>
      <li>{rx1}</li>
      <li>{o1_line}</li>
      <li>{rx3}</li>
    </ol>
  </div>
  <p class="q-actions rep-acts">{lab_btn}<button type="button" class="btn" data-copy-q="{e(question)}">질문 문장 복사</button><button type="button" class="btn" data-ics="{e(key)}:{e(slugs)}">실험 일정(.ics)</button><button type="button" class="btn" data-card="{e(most['slug'])}">조건 카드 PNG</button></p>
  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 민감도 지수는 6곳 AI의 1위 갈림·종합 1위 증발·1위 후보 분산으로 계산한 이 사이트의 값입니다.</p>
</div>"""


# ── 실험실 위젯 (홈·주제·실험실 페이지 공용) ─────────────────────────
def build_lab_widget(t: dict, *, base: str, selected: list[dict] | None = None, heading: str = "내 조건으로 처방전 만들기",
                     sub: str = "주제와 조건을 2~4개 고르면 6곳 AI가 얼마나 갈리는지 계산해 처방전을 만들어 드립니다",
                     show_lab_link: bool = True) -> str:
    key = t["key"]
    sel = selected or preset_conditions(t, 0)
    sel_slugs = [c["slug"] for c in sel]
    tchips = "".join(
        f'<button type="button" class="tchip{" on" if x["key"] == key else ""}" data-lab-topic="{e(x["key"])}" aria-pressed="{"true" if x["key"] == key else "false"}">{e(x["name"])}</button>'
        for x in DATA["topics"])
    cchips = "".join(
        f'<button type="button" class="cchip{" on" if c["slug"] in sel_slugs else ""}" data-lab-cond="{e(c["slug"])}" aria-pressed="{"true" if c["slug"] in sel_slugs else "false"}">{e(c["label"])}</button>'
        for c in t["conditions"])
    report = render_report(t, sel, base=base, show_lab_link=False)
    lab_link = f'<a class="btn" href="{base}lab/">실험실 전체 보기 →</a>' if show_lab_link else ""
    return f"""<section class="lab-widget" data-lab-widget data-topic="{e(key)}" data-selected="{e(','.join(sel_slugs))}" data-presets='{e(json.dumps([{"name": p["name"], "slugs": [c["slug"] for c in conds_by_labels(t, p["labels"])]} for p in PRESETS[key]], ensure_ascii=False))}' aria-label="내 조건 처방전">
  <h2 class="sec-title">{e(heading)}
    <span class="sel">{e(sub)}</span>
  </h2>
  <div class="lab-step">
    <p class="lab-k">1. 주제</p>
    <div class="lab-topics" role="group" aria-label="주제 고르기">{tchips}</div>
    <p class="lab-k">2. 내 상황에 맞는 조건 <span class="fine">(1~4개 · 고르는 대로 결과가 달라집니다)</span></p>
    <div class="lab-conds" data-lab-conds role="group" aria-label="조건 고르기">{cchips}</div>
    <div class="lab-free">
      <label class="lab-k" for="labFree">3. 내 상황을 한 줄로 적어 보기 <span class="fine">(선택 · 측정된 조건 53개에서 가까운 것을 찾아 줍니다)</span></label>
      <div class="lab-free-row">
        <input id="labFree" class="lab-free-in" type="search" placeholder="예) 부모님 선물, 편의점, 첫 카드" autocomplete="off">
        <button type="button" class="btn small" data-lab-find>가까운 조건 찾기</button>
      </div>
      <p class="empty-note" data-lab-empty hidden></p>
    </div>
    <p class="q-actions lab-run-row"><button type="button" class="btn btn-primary" data-lab-run>처방전 만들기</button>{lab_link}</p>
  </div>
  <div class="lab-out" data-lab-out aria-live="polite">{report}</div>
</section>"""


# ── 홈 ────────────────────────────────────────────────────────────────
def build_home_preview():
    want = ["food-wine-best-wine-gift", "accommodations-best-family-resort-2", "dental-network-brands-affordable"]
    rows = []
    for t in DATA["topics"]:
        for c in t["conditions"]:
            if c["slug"] in want:
                top = c["candidates"][:2]
                cand_html = "".join(
                    f'<a href="https://www.genrank.com/ko-kr/e/{e(x.get("slug") or "")}">{e(x["name"])}</a>' + (f' <span class="pv-n">{x["firsts"]}곳 1위</span>' if x["firsts"] else "")
                    for x in top)
                m = LAB[t["key"]][c["slug"]]
                rows.append(
                    f'<li><a class="pv-q" href="c/{e(c["slug"])}/">“{e(c["text"])}”</a>'
                    f'<span class="pv-cands">{cand_html}</span>'
                    f'<span class="pv-sens">민감도 <b>{m["score"]}</b> · {e(m["tier"])} · 1위 후보를 꼽은 AI <b>{m["n_voters"]}곳</b> 중 최다 <b>{m["consensus_votes"]}곳</b>이 같은 곳</span>'
                    f'<span class="pv-links"><a href="https://www.genrank.com/ko-kr/q/{e(c["slug"])}">GenRank.com 질문 페이지 ↗</a> · <a href="c/{e(c["slug"])}/">조건 관찰 시트 →</a></span></li>')
    if not rows:
        return ""
    return ('  <section class="preview" aria-label="실험 근거 데이터 미리 보기">\n'
            '    <h2 class="sec-title">실험 근거 데이터 미리 보기 <span class="sel">GenRank.com이 6곳 AI에게 실제로 물은 조건 질문과, 그 조건에서 꼽힌 후보 · 후보 이름은 GenRank.com 브랜드 페이지로 연결됩니다</span></h2>\n'
            '    <ul class="pv-list">\n      ' + "\n      ".join(rows) + '\n    </ul>\n  </section>\n')


def build_home(topics):
    key = "products-food-wine"
    t0 = TOPIC_BY_KEY[key]
    widget = build_lab_widget(t0, base="./", heading="내 조건 처방전 만들기",
                              sub="주제와 조건을 2~4개 고르면 6곳 AI가 얼마나 갈리는지 계산해 처방전을 만들어 드립니다")

    # 같은 커피 주제, 세 사람 — 결과가 어떻게 다른가
    people_rows = []
    people_vals = []
    for name, tk, labels, who in HOME_PEOPLE:
        t = TOPIC_BY_KEY[tk]
        sel = conds_by_labels(t, labels)
        msl = [LAB[tk][c["slug"]] for c in sel]
        agg = L.aggregate(msl)
        people_vals.append((name, agg["score"], agg["tier"]))
        a, b = pick_ab_pair(t, sel)
        d = L.ab_diff(a, b, PANEL_ORDER)
        href = f"lab/?topic={tk}&c=" + ",".join(c["slug"] for c in sel)
        people_rows.append(
            f'<li><a class="person-row" href="{e(href)}">'
            f'<span class="person-name">{e(name)}</span>'
            f'<span class="person-who">{e(who)} · “{e(", ".join(labels))}”</span>'
            f'<span class="person-score"><b>{agg["score"]}</b><small>/100</small><em class="rep-tier {TIER_CLASS.get(agg["tier"], "")}">{e(agg["tier"])}</em></span>'
            f'<span class="person-note">가장 예민한 조건 ‘{e(agg["most"]["label"])}’ {agg["most"]["score"]}점 · 종합 1위 증발 {agg["vanish_n"]}/{agg["n"]} · 맞대결 {d["flips"]}/{d["n_compared"]}곳 1위 바뀜</span>'
            f'</a></li>')
    people_html = ("  <section class=\"section\" aria-label=\"같은 주제, 다른 사람 — 다른 결과\">\n"
                   "    <h2 class=\"sec-title\">같은 커피 주제, 세 사람 — 결과가 이렇게 다릅니다\n"
                   "      <span class=\"sel\">같은 6곳 AI 데이터라도 내가 고른 조건에 따라 민감도 지수·처방·맞대결이 달라집니다 (행을 누르면 그 조합으로 실험실이 열립니다)</span>\n"
                   "    </h2>\n    <ul class=\"people-list\">\n      " + "\n      ".join(people_rows) + "\n    </ul>\n  </section>\n")

    # 맞대결 예시: 와인 ‘부모님 선물’ vs ‘편의점에서’
    wa = next(c for c in t0["conditions"] if c["label"] == "부모님 선물")
    wb = next(c for c in t0["conditions"] if c["label"] == "편의점에서")
    wd = L.ab_diff(wa, wb, PANEL_ORDER)
    ab_rows = []
    for r in wd["rows"]:
        ab_rows.append(
            f'<li class="{"changed" if r["changed"] else "same"}"><span class="abm"><i style="background:{e(PANEL.get(r["model"], "#6f665b"))}"></i>{e(r["model"])}</span>'
            f'<span class="abp">{e(r["a"] or "1위 후보 없음")}</span><span class="abv" aria-hidden="true">→</span>'
            f'<span class="abp">{e(r["b"] or "1위 후보 없음")}</span>'
            f'<span class="abf">{"바뀜" if r["changed"] else "같음"}</span></li>')
    ab_example = f"""  <section class="section" id="ab-example" aria-label="조건 A/B 맞대결 예시">
    <h2 class="sec-title">조건 하나만 바꿔 본 맞대결
      <span class="sel">같은 와인 주제에서 ‘부모님 선물’과 ‘편의점에서’ — 6곳 AI의 1위가 어떻게 바뀌는지</span>
    </h2>
    <div class="ab-mini">
      <p class="ab-mini-q"><span class="ab-tag">A</span> “{e(wa['text'])}”</p>
      <p class="ab-mini-q"><span class="ab-tag">B</span> “{e(wb['text'])}”</p>
      <p class="ab-big"><b>{wd['flips']}</b><span>/ {wd['n_compared']}곳의 1위가 바뀐다</span> <em class="rep-tier t-storm">{ab_verdict_word(wd)}</em></p>
      <p class="ab-sub">함께 오른 후보 <b>{len(wd['common'])}곳</b> · A에만 <b>{len(wd['only_a'])}곳</b> · B에만 <b>{len(wd['only_b'])}곳</b> — 조건 하나로 후보가 완전히 갈렸습니다.</p>
      <ul class="ab-rows">{''.join(ab_rows)}</ul>
      <p class="q-actions"><a class="btn" href="{e(ab_url(t0, wa, wb))}">이 맞대결 전체 보기 →</a> <a class="btn" href="lab/#abBox">실험실에서 다른 조건 맞대결 →</a></p>
    </div>
  </section>
"""

    all_m = [m for tk in LAB for m in LAB[tk].values()]
    storms = sum(1 for m in all_m if m["score"] >= 85)
    split_up = sum(1 for m in all_m if m["score"] >= 65)
    avg_score = round(sum(m["score"] for m in all_m) / len(all_m), 1)
    n_cond = len(all_m)

    rows = []
    for i, t in enumerate(topics, 1):
        conds = " · ".join(c["label"] for c in t["conditions"])
        tms = [LAB[t["key"]][c["slug"]] for c in t["conditions"]]
        tavg = round(sum(x["score"] for x in tms) / len(tms))
        rows.append(f"""      <li><a class="topic-row" href="t/{e(t['key'])}/">
        <span class="topic-idx" aria-hidden="true">{i:02d}</span>
        <span class="topic-main"><span class="topic-name">{e(t['name'])}</span><span class="topic-hook">{e(t.get('hook',''))}</span></span>
        <span class="topic-conds">{e(conds)}</span>
        <span class="topic-more">평균 민감도 {tavg} · 조건 {len(t['conditions'])}개 →</span>
      </a></li>""")

    content = f"""<div class="wrap page">
  <section class="hero">
    <p class="kicker">조건문 실험실 · GenRank.com 개발 트랙 0218</p>
    <h1>AI에게는 조건을 말해야 합니다<span class="accent">.</span></h1>
    <p class="lead">‘와인 추천해 줘’와 ‘부모님 선물용 와인 추천해 줘’는 다른 질문입니다. 내 상황을 <strong>조건 2~4개</strong>로 고르면 6곳 AI가 얼마나 갈리는지 <strong>‘조건 민감도 지수’</strong>로 재서, 오늘 해 볼 실험 처방전과 조건 A/B 맞대결을 만들어 드리는 실험실입니다.</p>
    <p class="q-actions hero-acts"><a class="btn btn-primary" href="#lab">내 조건 처방전 만들기</a> <a class="btn" href="#ab-example">조건 A/B 맞대결 보기</a></p>
    <p class="hero-note fine">이번 주 실험실 기록 · 조건 질문 {won(n_cond)}개 · 평균 민감도 <b>{avg_score}</b>/100 · ‘갈림’ 이상 <b>{split_up}</b>개 · ‘폭풍’ <b>{storms}</b>개</p>
  </section>

  <div id="lab" class="home-widget">{widget}</div>
{people_html}{ab_example}
  <section class="ledger" aria-label="이번 스냅샷 숫자">
    <p class="ledger-row"><span class="lnum">{won(STATS['conditions'])}</span><span class="ltext">GenRank.com이 6곳 AI에게 실제로 물은 <strong>조건 질문</strong> · {won(STATS['topics'])}개 주제</span></p>
    <p class="ledger-row"><span class="lnum">{won(STATS['overall_absent'])}<small>/{won(STATS['conditions'])}</small></span><span class="ltext">조건에서, GenRank 종합 1위 브랜드가 6곳 AI의 답변에 <strong>한 번도</strong> 나오지 않았습니다</span></p>
    <p class="ledger-row"><span class="lnum">{split_up}<small>/{won(n_cond)}</small></span><span class="ltext">조건 민감도가 <strong>‘갈림’ 이상</strong> — 6곳 AI의 1위가 갈리는 조건 (평균 {avg_score}/100)</span></p>
    <p class="ledger-row"><span class="lnum">{won(STATS['distinct_top'])}</span><span class="ltext">조건마다 6곳 AI가 1위로 꼽은 서로 다른 후보</span></p>
  </section>

{build_home_preview()}
  <section class="section">
    <h2 class="sec-title">주제별 실험실</h2>
    <ol class="topic-list">
{''.join(rows)}
    </ol>
  </section>

  <section class="howto" aria-label="만든 사람의 관점">
    <h2>만든 사람의 관점 — 조건문 연구 노트</h2>
    <ol>
      <li>AI는 <strong>조건을 말하지 않으면 ‘평균의 답’</strong>을 하고, 조건을 말하면 <strong>‘각자의 답’</strong>이 갈린다고 봅니다. 그래서 순위표가 아니라 <strong>“조건 하나로 6곳 중 몇 곳의 1위가 바뀌는가”</strong>를 셉니다.</li>
      <li>이번 주 53개 조건 중 <strong>{STATS['overall_absent']}개</strong>에서 조건 없는 종합 1위가 6곳 답변에 한 번도 나오지 않았습니다. ‘종합 1위’는 조건 앞에서 자주 사라집니다.</li>
      <li>같은 커피 주제라도 ‘{e(people_vals[0][0])}’는 {people_vals[0][1]}점 ‘{e(people_vals[0][2])}’, ‘{e(people_vals[2][0])}’는 {people_vals[2][1]}점 ‘{e(people_vals[2][2])}’입니다. <strong>같은 사람에게 같은 결과를 주지 않는 것</strong>이 이 실험실의 목표입니다.</li>
    </ol>
    <p class="fine"><a href="how/">민감도 지수 계산식 · API 호출 코드 · 주간 갱신 방법 보기 →</a></p>
  </section>

  <p class="fine home-fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 이 화면의 숫자는 모두 GenRank.com API v2 응답에서 계산했습니다.</p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "조건문 실험실",
                         "url": SITE,
                         "description": "GenRank.com이 6곳 AI에게 실제로 던진 조건 질문 53개로, 내가 고른 조건에서 6곳 AI가 얼마나 갈리는지 ‘조건 민감도 지수’와 개인 처방전·조건 A/B 맞대결로 보여 주는 실험실",
                         "inLanguage": "ko"}, ensure_ascii=False)
    return layout(
        jsonld=jsonld,
        title="조건문 실험실 — AI에게는 조건을 말해야 합니다",
        desc="GenRank.com이 6곳 AI에게 실제로 던진 조건 질문 53개로 내 조건을 고르면 6곳 AI가 얼마나 갈리는지 ‘조건 민감도 지수’와 개인 처방전, 조건 A/B 맞대결을 만들어 주는 실험실. 출처: GenRank.com",
        canonical=SITE, base="./", content=content, nav="home")


# ── 주제 ──────────────────────────────────────────────────────────────
def build_topic(t):
    key = t["key"]
    overall = "".join(
        f'<li><span class="r">{o["rank"]}</span><a class="n" href="https://www.genrank.com/ko-kr/e/{e(o.get("slug") or "")}">{e(o["name"])}</a><span class="s">{o["score"]:.1f}</span></li>'
        for o in t["overall"][:3])
    conds = []
    for c in t["conditions"]:
        m = LAB[key][c["slug"]]
        top = c["candidates"][0] if c["candidates"] else None
        top_html = (f'AI가 1위로 꼽은 곳 <b>{e(top["name"])}</b>' + (f' <span class="first">{top["firsts"]}곳</span>' if top["firsts"] else "")) if top else "후보 없음"
        vanish = "종합 1위 증발" if m["overall1_vanish"] else f'종합 1위 생존({m["overall1_mentions"]}곳 언급)'
        conds.append(f"""      <li><a class="cond-row" href="../../c/{e(c['slug'])}/">
        <span class="cond-label">{e(c['label'])}</span>
        <span class="cond-sens"><b>{m['score']}</b><em class="rep-tier {TIER_CLASS.get(m['tier'], '')}">{e(m['tier'])}</em></span>
        <span class="cond-text">“{e(c['text'])}”</span>
        <span class="cond-go" aria-hidden="true">→</span>
        <span class="cond-top">{top_html} · {m['n_voters']}곳 중 <b>{m['consensus_votes']}곳</b> 같은 1위 · {e(vanish)}</span>
      </a></li>""")
    # 맞대결 목록 (모든 쌍)
    pairs = []
    for a, b in L.all_pairs(t):
        d = L.ab_diff(a, b, PANEL_ORDER)
        pairs.append((d["flips"], len(d["common"]), a, b, d))
    # 대표 맞대결: 가장 크게 갈리는 것 2개 + 가장 닮은 것 1개
    by_flip = sorted(pairs, key=lambda x: (-(x[4]["flips"] == x[4]["n_compared"] and x[4]["n_compared"] == 6), -x[0], x[1]))
    featured = by_flip[:2]
    least = sorted(pairs, key=lambda x: (x[0] / max(1, x[4]["n_compared"]), x[1]))[0]
    if least not in featured:
        featured.append(least)
    feat_html = "".join(
        f'<li><a class="ab-link" href="{e(ab_url(t, a, b, "../../"))}"><span class="ab-link-q">‘{e(a["label"])}’ <span class="vs">vs</span> ‘{e(b["label"])}’</span>'
        f'<span class="ab-link-r"><b>{d["n_compared"]}곳 중 {d["flips"]}곳</b> 1위 바뀜 · 공통 후보 {len(d["common"])}곳 · {e(ab_verdict_word(d))}</span></a></li>'
        for fl, co, a, b, d in featured)
    all_html = "".join(
        f'<li><a href="{e(ab_url(t, a, b, "../../"))}">‘{e(a["label"])}’ vs ‘{e(b["label"])}’</a> — {d["n_compared"]}곳 중 {d["flips"]}곳 1위 바뀜 · 공통 {len(d["common"])}곳</li>'
        for fl, co, a, b, d in sorted(pairs, key=lambda x: (-x[0], x[1], x[2]["label"])))
    widget = build_lab_widget(t, base="../../", selected=preset_conditions(t, 0),
                              heading=f"{t['name']} 조건으로 처방전 만들기",
                              sub="이 주제의 조건을 1~4개 고르거나, 다른 주제로 바꿔 실험해 보세요")

    og_url = f"https://www.genrank.com/ko-kr/c/{t['key']}"
    content = f"""<div class="wrap page">
  <a class="back" href="../../">← 주제 전체</a>
  <header class="topic-head">
    <h1>{e(t['name'])}</h1>
    <p class="hook">{e(t.get('hook',''))}</p>
  </header>

  <section class="overall-box" aria-label="조건 없이 물었을 때의 종합 순위">
    <p class="overall-label">조건 없이 물으면 — GenRank 종합 순위 (조건을 말하기 전의 ‘평균의 답’)</p>
    <ol class="overall-list">{overall}</ol>
    <p class="fine">이 카테고리의 모든 질문 답변을 모아 GenRank.com이 매긴 주간 순위({e(t.get('overall_week') or WEEK)} 주차). 조건 하나를 말하는 순간 이 순위는 달라집니다. · <a href="{e(og_url)}">GenRank.com {e(t['name'])} 전체 순위</a></p>
  </section>

  <section class="section">
    <h2 class="sec-title">조건 민감도 기록
      <span class="sel">GenRank.com이 6곳 AI에게 실제로 물은 질문 {len(t['conditions'])}개 — 지수·AI 1위 갈림·종합 1위 생존을 한 줄씩</span>
    </h2>
    <ol class="cond-list">
{chr(10).join(conds)}
    </ol>
  </section>

  <section class="block" aria-label="조건 A/B 맞대결">
    <h2 class="sec-title">조건 A vs B 맞대결
      <span class="sel">같은 주제에서 조건 하나만 바꿨을 때 6곳 AI의 1위가 어떻게 바뀌는지 — 이 주제 {len(pairs)}가지</span>
    </h2>
    <ul class="ab-list">{feat_html}</ul>
    <details class="ab-all"><summary>전체 맞대결 {len(pairs)}가지 보기</summary><ul>{all_html}</ul></details>
  </section>

  <div class="topic-widget">{widget}</div>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 민감도 지수는 6곳 AI의 1위 갈림(0.50)·종합 1위 증발(0.25)·1위 후보 분산(0.25)으로 계산합니다. <a href="../../how/">계산식 보기 →</a></p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{t['name']} 조건 민감도 실험실",
                         "url": f"{SITE}t/{t['key']}/",
                         "isPartOf": {"@type": "WebSite", "name": "조건문 실험실", "url": SITE}}, ensure_ascii=False)
    return layout(
        title=f"{t['name']} — 조건 민감도 실험실 | 조건문",
        desc=f"{t['name']}에 대해 GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(t['conditions'])}개. 조건마다 민감도 지수와 6곳 AI의 1위 갈림, 종합 1위 증발 여부, 조건 A/B 맞대결을 보여 줍니다. 출처: GenRank.com",
        canonical=f"{SITE}t/{t['key']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 조건 (관찰 시트) ─────────────────────────────────────────────────
def build_condition(t, c):
    key = t["key"]
    m = LAB[key][c["slug"]]
    chips = "".join(
        f'<a class="chip" href="../{e(o["slug"])}/"{" aria-current=\"true\"" if o["slug"] == c["slug"] else ""}>{e(o["label"])}</a>'
        for o in t["conditions"])

    # AI 6곳의 1위 갈림판
    ai_rows = []
    for model in PANEL_ORDER:
        pick = m["model_top"].get(model)
        ai_rows.append(
            f'<li class="{"pick" if pick else "nopick"}"><span class="ai"><i style="background:{e(PANEL.get(model, "#6f665b"))}"></i>{e(model)}</span>'
            f'<span class="aipick">{e(pick) if pick else "이 조건의 상위 후보 중 1위로 꼽은 곳 없음"}</span></li>')

    # 맞대결 추천 2개 (가장 크게 갈리는 상대, 가장 닮은 상대)
    partners = []
    for c2 in t["conditions"]:
        if c2["slug"] == c["slug"]:
            continue
        d = L.ab_diff(c, c2, PANEL_ORDER)
        partners.append((d, c2))
    p_big = max(partners, key=lambda x: (x[0]["flips"], -len(x[0]["common"])))
    rest = [x for x in partners if x[1]["slug"] != p_big[1]["slug"]]
    p_small = min(rest, key=lambda x: (x[0]["flips"], len(x[0]["common"]))) if rest else p_big
    chosen = [p_big] if p_small[1]["slug"] == p_big[1]["slug"] else [p_big, p_small]
    ab_links = []
    for d, c2 in chosen:
        ab_links.append(
            f'<li><a href="{e(ab_url(t, c, c2, "../../"))}">‘{e(c["label"])}’ vs ‘{e(c2["label"])}’</a> — {d["n_compared"]}곳 중 <b>{d["flips"]}곳</b>의 1위가 바뀜 · 공통 후보 {len(d["common"])}곳 · {e(ab_verdict_word(d))}</li>')
    ab_links_html = "".join(ab_links)

    cands = []
    for i, cd in enumerate(c["candidates"], 1):
        models = sorted(cd["models"], key=lambda x: x["rank"])
        mchips = "".join(
            f'<span class="m{" r1" if mm["rank"] == 1 else ""}"><i style="background:{e(PANEL.get(mm["short"], "#6f665b"))}"></i>{e(mm["short"])} {mm["rank"]}위</span>'
            for mm in models)
        extra = ' · <span class="one">한 곳만 꼽은 후보</span>' if (len(models) == 1 and cd["firsts"] == 1) else ""
        quote = (f'<blockquote class="quote">“{e(cd["quote"])}”<cite>— {e(cd.get("quote_by") or "AI")}의 실제 답변 중</cite></blockquote>' if cd.get("quote") else "")
        srcs = ""
        if cd.get("sources"):
            links = "".join(f'<a href="{e(s["url"])}" target="_blank" rel="noopener nofollow" title="{e(s.get("title") or s["domain"])}">{e(s["domain"])} ↗</a>' for s in cd["sources"])
            srcs = f'<p class="sources"><span>AI가 인용한 출처</span>{links}</p>'
        brand_link = f'<a class="cand-link" href="https://www.genrank.com/ko-kr/e/{e(cd.get("slug") or "")}">GenRank.com의 {e(cd["name"])} 페이지 ↗</a>'
        stats = (f'6곳 중 <b>{cd["mentions"]}</b>곳 언급 · '
                 + (f'<span class="hl"><b>{cd["firsts"]}</b>곳이 1위로</span>' if cd["firsts"] else '1위로 꼽힌 AI 없음')
                 + f' · 평균 <b>{cd["avg_rank"]}</b>위{extra}')
        cands.append(f"""      <li class="cand">
        <div class="cand-head"><span class="cand-rank" aria-label="{i}순위">{i}</span><h3 class="cand-name">{e(cd['name'])}</h3></div>
        <p class="cand-stats">{stats}</p>
        <p class="cand-models" aria-label="꼽은 AI와 순위">{mchips}</p>
        {quote}
        {srcs}
        <p class="cand-linkrow">{brand_link}</p>
      </li>""")

    gone = []
    for o in c["overall_check"]:
        if not o["mentions"]:
            cls, status = "absent", "<b>이 조건의 6곳 답변에 한 번도 나오지 않았습니다.</b>"
        elif o["firsts"] > 0:
            cls, status = "present", f"<b>이 조건에서도 {o['firsts']}곳이 1위로 꼽았습니다.</b> 6곳 중 {o['mentions']}곳 언급 · 평균 {o['avg_rank']}위"
        else:
            cls, status = "mentioned", f"6곳 중 <b>{o['mentions']}곳</b>이 언급했지만 1위로 꼽은 AI는 없었습니다."
        slug = next((x.get("slug") or "" for x in t["overall"] if x["name"] == o["name"]), "")
        pretty = f'<a href="https://www.genrank.com/ko-kr/e/{e(slug)}">{e(o["name"])}</a>' if slug else e(o["name"])
        gone.append(f'<div class="gone"><dt>종합 {o["rank"]}위</dt><dd class="gone-name">{pretty}</dd><dd class="gone-status {cls}">{status}</dd></div>')

    summary = f'[조건문] “{c["text"]}”\n6곳 AI가 이 조건에서 꼽은 후보\n' + "\n".join(
        f'{i}. {cd["name"]} — 6곳 중 {cd["mentions"]}곳 언급, {cd["firsts"]}곳이 1위로' for i, cd in enumerate(c["candidates"][:3], 1)) \
        + f'\n조건 민감도 {m["score"]}/100 ({m["tier"]})\n출처: GenRank.com ({WEEK} 주) · {t["name"]} 조건'

    if m["overall1_vanish"]:
        o1_status = f'종합 1위 <b>{e(m["overall1_name"])}</b> — 이 조건의 6곳 답변에 <b>한 번도 안 나옴</b> (증발)'
    else:
        o1_status = f'종합 1위 <b>{e(m["overall1_name"])}</b> — 이 조건에서 <b>{m["overall1_mentions"]}곳 언급</b> (생존)'
    rx = (f"이 조건은 ‘{m['tier']}’ 등급입니다. " + (
        "6곳 AI의 1위가 거의 다 갈리니, 이 질문을 AI 두 곳 이상에 똑같이 물어 겹치는 후보를 고르세요." if m["tier"] in ("폭풍", "갈림")
        else "AI가 비교적 비슷하게 답합니다. 다른 조건을 하나 붙이면 답이 갈리는지 맞대결로 확인해 보세요."))

    content = f"""<div class="wrap page">
  <a class="back" href="../../t/{e(t['key'])}/">← {e(t['name'])}</a>
  <nav class="chip-row" aria-label="이 주제의 다른 조건">{chips}</nav>

  <article class="q">
    <p class="q-label">이렇게 물었습니다</p>
    <h1 class="q-text">“{e(c['text'])}”</h1>
    <p class="q-meta">GenRank.com · 6곳 AI에 같은 질문 · {e(c.get('week_start') or WEEK)} 주 측정 · <a href="https://www.genrank.com/ko-kr/q/{e(c['slug'])}">GenRank.com의 이 질문 페이지 ↗</a></p>
    <p class="q-actions"><button type="button" class="btn btn-primary" data-copy-q="{e(c['text'])}">질문 문장 복사</button> <button type="button" class="btn" data-copy-summary="{e(summary)}">결과 요약 복사</button> <button type="button" class="btn" data-ics="{e(key)}:{e(c['slug'])}">실험 일정(.ics)</button> <button type="button" class="btn" data-card="{e(c['slug'])}">조건 카드 PNG 저장</button></p>
  </article>

  <section class="sens" aria-label="이 조건의 민감도">
    <p class="rep-kicker">조건 민감도 관찰 시트</p>
    <p class="rep-score"><span class="rep-num">{m['score']}</span><span class="rep-of">/100</span><span class="rep-tier {TIER_CLASS.get(m['tier'], '')}">{e(m['tier'])}</span></p>
    <p class="rep-desc">{tier_desc_html(m['tier'])}</p>
    <dl class="sens-facts">
      <div><dt>AI 1위 갈림</dt><dd>6곳 중 <b>{m['consensus_votes']}곳</b>만 같은 후보를 1위로 · 서로 다른 1위 후보 <b>{m['distinct_top']}곳</b> (1위 후보를 꼽은 AI {m['n_voters']}곳)</dd></div>
      <div><dt>종합 1위</dt><dd>{o1_status}</dd></div>
      <div><dt>처방</dt><dd>{rx}</dd></div>
    </dl>
    <div class="sens-ab">
      <p class="sens-ab-k">조건 하나만 바꿔 본 맞대결</p>
      <ul class="ab-list small">{ab_links_html}</ul>
    </div>
  </section>

  <section class="block" aria-label="AI 6곳이 1위로 꼽은 후보">
    <h2 class="sec-title">6곳 AI는 각각 무엇을 1위로 꼽았나
      <span class="sel">같은 조건 질문에 AI마다 1위가 어떻게 다른지 — 아래 후보를 GenRank.com 응답에서 순서대로 뽑은 것입니다</span>
    </h2>
    <ul class="aigrid">{''.join(ai_rows)}</ul>
    <p class="fine">‘1위로 꼽은 곳 없음’은 그 AI의 1위가 위 후보 목록에 없는 경우입니다(지역·플랫폼 등 브랜드가 아닌 대상이거나 후보 밖).</p>
  </section>

  <section class="block" aria-label="6곳 AI가 꼽은 후보">
    <h2 class="sec-title">증거 — 6곳 AI가 이 조건에서 꼽은 후보
      <span class="sel">‘1위로’는 답변에서 가장 높게 꼽은 AI 수, ‘언급’은 이름을 올린 AI 수</span>
    </h2>
    <ol class="cand-list">
{chr(10).join(cands) if cands else '<li class="cand"><p class="cand-stats">이 조건에서 추출된 후보가 없습니다. GenRank.com의 이 질문 페이지에서 원문을 확인해 주세요.</p></li>'}
    </ol>
    <p class="fine">후보·인용문·출처는 모두 {e(c.get('week_start') or WEEK)} 주 GenRank.com API 응답에서 계산했습니다. 인용문은 AI가 실제로 쓴 문장 가운데 후보 이름이 나온 부분을 그대로 잘라낸 것입니다. · <a href="https://www.genrank.com/ko-kr/c/{e(t['key'])}">GenRank.com {e(t['name'])} 전체 순위 보기</a></p>
  </section>

  <section class="block" aria-label="종합 1위는 어디 갔나">
    <h2 class="sec-title">그런데, 종합 1위는?
      <span class="sel">조건 없이 물었을 때 GenRank 종합 3위 안의 브랜드가 이 조건에서 받은 대접</span>
    </h2>
    <dl class="gone-list">
{chr(10).join(gone)}
    </dl>
  </section>

  <section class="mynote" aria-label="내 AI에게 물어보기">
    <h2>같은 문장을 내 AI에게 물어, 6곳과 대조해 보세요</h2>
    <p>‘질문 문장 복사’로 이 조건을 그대로 복사해 ChatGPT·Claude·Gemini에 붙여넣고, 내 AI가 꼽은 곳을 아래에 적어 두면 이 페이지에 남습니다. 내 AI가 GenRank의 6곳 후보를 꼽았는지 <strong>자동으로 맞춰 표시</strong>합니다.</p>
    <div class="mynote-form">
      <label class="sr-only" for="noteInput">내 AI가 꼽은 곳</label>
      <textarea id="noteInput" placeholder="예) 내 ChatGPT는 ○○을 추천했어요. 근거는 …"></textarea>
      <div class="mynote-actions">
        <button type="button" class="btn btn-primary" data-save-note="{e(c['slug'])}">노트 저장</button>
        <span class="fine">이 기기의 브라우저에만 저장됩니다.</span>
      </div>
    </div>
    <div class="mynote-list" id="noteList" data-slug="{e(c['slug'])}"></div>
  </section>
</div>"""
    top_names = " / ".join(f"{x['name']}" for x in c["candidates"][:2]) or "조건별 추천"
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "ItemList", "name": f"“{c['text']}” — 6곳 AI가 이 조건에서 꼽은 후보",
        "url": f"{SITE}c/{c['slug']}/",
        "itemListElement": [{"@type": "ListItem", "position": i, "name": cd["name"]} for i, cd in enumerate(c["candidates"], 1)],
    }, ensure_ascii=False)
    return layout(
        title=f"“{c['text']}” — {t['name']} 조건 민감도 {m['score']} ({m['tier']}) | 조건문",
        desc=f"{c['text']} — GenRank.com이 6곳 AI에게 물은 조건 질문. 조건 민감도 {m['score']}/100 ({m['tier']}). 6곳 AI가 각각 1위로 꼽은 후보, 실제 답변 문장과 인용 출처, 조건 없이 물었을 때의 종합 1위가 어디로 갔는지. 출처: GenRank.com",
        canonical=f"{SITE}c/{c['slug']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 조건 A/B 맞대결 페이지 ───────────────────────────────────────────
def build_ab_page(t, ca, cb):
    key = t["key"]
    base = "../../../"
    d = L.ab_diff(ca, cb, PANEL_ORDER)
    ma, mb = LAB[key][ca["slug"]], LAB[key][cb["slug"]]
    rows = []
    for r in d["rows"]:
        rows.append(
            f'<li class="{"changed" if r["changed"] else "same"}"><span class="abm"><i style="background:{e(PANEL.get(r["model"], "#6f665b"))}"></i>{e(r["model"])}</span>'
            f'<span class="abp">{e(r["a"] or "1위 후보 없음")}</span><span class="abv" aria-hidden="true">→</span>'
            f'<span class="abp">{e(r["b"] or "1위 후보 없음")}</span><span class="abf">{"바뀜" if r["changed"] else "같음"}</span></li>')

    def cand_list(items, empty):
        if not items:
            return f'<p class="fine">{empty}</p>'
        return '<ul class="ab-cands">' + "".join(
            f'<li><a href="https://www.genrank.com/ko-kr/e/{e(cd.get("slug") or "")}">{e(cd["name"])}</a>'
            f' <span class="ab-cmeta">{cd["firsts"]}곳 1위 · {cd["mentions"]}곳 언급</span></li>' for cd in items) + '</ul>'

    if d["flips"] == d["n_compared"] and d["n_compared"]:
        rx = "조건 하나를 바꿨을 뿐인데 1위 후보를 꼽은 AI의 1위가 모두 바뀌었습니다. AI에게 물을 때 조건을 빠뜨리면 전혀 다른 답을 받는다는 뜻입니다. 두 문장을 직접 물어 비교해 보세요."
    elif d["flips"] * 2 >= (d["n_compared"] or 1):
        rx = f"절반 이상의 AI가 다른 곳을 1위로 꼽았습니다. 두 조건에 함께 오른 공통 후보 {len(d['common'])}곳은 조건이 바뀌어도 살아남은 곳이니 먼저 확인해 보세요."
    else:
        rx = f"두 조건에서 AI의 1위가 많이 겹칩니다. 함께 오른 공통 후보 {len(d['common'])}곳부터 보세요."

    o1 = t["overall"][0]["name"]
    def o1_line(m):
        if m["overall1_vanish"]:
            return f'종합 1위 <b>{e(o1)}</b>가 이 조건의 6곳 답변에 <b>한 번도 안 나옴</b>'
        return f'종합 1위 <b>{e(o1)}</b>가 이 조건에서 <b>{m["overall1_mentions"]}곳 언급</b>'

    content = f"""<div class="wrap page">
  <a class="back" href="{base}t/{e(key)}/">← {e(t['name'])} 조건 전체</a>
  <header class="ab-head">
    <p class="q-label">조건 하나만 바꿔 본 맞대결 · {e(t['name'])}</p>
    <h1 class="ab-title"><span class="ab-a">‘{e(ca['label'])}’</span> <span class="vs">vs</span> <span class="ab-b">‘{e(cb['label'])}’</span></h1>
    <p class="ab-q"><span class="ab-tag">A</span> “{e(ca['text'])}”</p>
    <p class="ab-q"><span class="ab-tag">B</span> “{e(cb['text'])}”</p>
  </header>

  <section class="ab-verdict" aria-label="맞대결 결과">
    <p class="ab-big"><b>{d['flips']}</b><span>/ {d['n_compared']}곳의 1위가 바뀐다</span> <em class="rep-tier {TIER_CLASS.get('폭풍' if d['flips'] == d['n_compared'] else '갈림', '')}">{e(ab_verdict_word(d))}</em></p>
    <p class="ab-sub">{e(ab_verdict_sentence(d))}</p>
    <p class="ab-sub fine">A 조건 민감도 <b>{ma['score']}</b> ({e(ma['tier'])}) · B 조건 민감도 <b>{mb['score']}</b> ({e(mb['tier'])}) · {e(o1_line(ma))} / B: {e(o1_line(mb))}</p>
  </section>

  <section class="block" aria-label="AI별 1위 맞대결">
    <h2 class="sec-title">AI마다 조건을 바꾸면 1위가 어디로 가나 <span class="sel">A ‘{e(ca['label'])}’ → B ‘{e(cb['label'])}’</span></h2>
    <ul class="ab-rows">{''.join(rows) if rows else '<li class="same"><span class="abp">비교할 1위 후보가 없습니다.</span></li>'}</ul>
  </section>

  <section class="block" aria-label="후보 교집합과 차집합">
    <h2 class="sec-title">두 조건의 상위 후보 — 함께 오른 곳 / 한쪽에만 있는 곳</h2>
    <p class="ab-sub"><b>함께 오른 후보 {len(d['common'])}곳</b></p>
    {cand_list(d['common'], '두 조건의 상위 6곳 안에 함께 오른 후보가 없습니다.')}
    <p class="ab-sub"><b>A ‘{e(ca['label'])}’에만 — {len(d['only_a'])}곳</b></p>
    {cand_list(d['only_a'], '없음')}
    <p class="ab-sub"><b>B ‘{e(cb['label'])}’에만 — {len(d['only_b'])}곳</b></p>
    {cand_list(d['only_b'], '없음')}
    <p class="fine">두 조건의 GenRank.com 상위 후보 목록(각 6곳 이내)을 이름으로 비교했습니다. 후보는 GenRank.com 브랜드 페이지로 연결됩니다.</p>
  </section>

  <section class="sens">
    <p class="rep-kicker">이 맞대결의 처방</p>
    <p class="rep-desc">{e(rx)}</p>
    <p class="q-actions"><a class="btn btn-primary" href="{base}c/{e(ca['slug'])}/">{e(ca['label'])} 관찰 시트 →</a> <a class="btn btn-primary" href="{base}c/{e(cb['slug'])}/">{e(cb['label'])} 관찰 시트 →</a> <a class="btn" href="{base}lab/#abBox">다른 조건으로 맞대결 →</a></p>
    <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 질문 <a href="https://www.genrank.com/ko-kr/q/{e(ca['slug'])}">{e(ca['slug'])} ↗</a> · <a href="https://www.genrank.com/ko-kr/q/{e(cb['slug'])}">{e(cb['slug'])} ↗</a></p>
  </section>
</div>"""
    return layout(
        title=f"‘{ca['label']}’ vs ‘{cb['label']}’ — {t['name']} 조건 맞대결 | 조건문",
        desc=f"{t['name']} 주제에서 ‘{ca['text']}’와 ‘{cb['text']}’. 조건 하나만 바꿨을 때 6곳 AI 중 {d['n_compared']}곳 중 {d['flips']}곳의 1위가 바뀝니다. 공통 후보 {len(d['common'])}곳. GenRank.com 데이터로 계산.",
        canonical=f"{SITE}ab/{key}/{ca['slug']}--vs--{cb['slug']}/", base=base, content=content,
        og=f"{SITE}assets/og-{key}.png")


# ── 실험실 (/lab/) ───────────────────────────────────────────────────
def build_lab():
    t0 = TOPIC_BY_KEY["products-food-wine"]
    widget = build_lab_widget(t0, base="../", selected=preset_conditions(t0, 0),
                              heading="내 조건으로 처방전 만들기",
                              sub="주제와 조건을 고르면 6곳 AI가 얼마나 갈리는지 계산해 처방전을 만들어 드립니다",
                              show_lab_link=False)
    # A/B 기본 예시 (와인 부모님 선물 vs 편의점에서)
    wa = next(c for c in t0["conditions"] if c["label"] == "부모님 선물")
    wb = next(c for c in t0["conditions"] if c["label"] == "편의점에서")
    wd = L.ab_diff(wa, wb, PANEL_ORDER)
    ab_rows = "".join(
        f'<li class="{"changed" if r["changed"] else "same"}"><span class="abm"><i style="background:{e(PANEL.get(r["model"], "#6f665b"))}"></i>{e(r["model"])}</span>'
        f'<span class="abp">{e(r["a"] or "1위 후보 없음")}</span><span class="abv" aria-hidden="true">→</span>'
        f'<span class="abp">{e(r["b"] or "1위 후보 없음")}</span><span class="abf">{"바뀜" if r["changed"] else "같음"}</span></li>'
        for r in wd["rows"])
    topic_opts = "".join(f'<option value="{e(t["key"])}"{" selected" if t["key"] == t0["key"] else ""}>{e(t["name"])}</option>' for t in DATA["topics"])
    cond_opts_a = "".join(f'<option value="{e(c["slug"])}"{" selected" if c["slug"] == wa["slug"] else ""}>{e(c["label"])}</option>' for c in t0["conditions"])
    cond_opts_b = "".join(f'<option value="{e(c["slug"])}"{" selected" if c["slug"] == wb["slug"] else ""}>{e(c["label"])}</option>' for c in t0["conditions"])
    ab_example = f"""<div class="ab-mini">
      <p class="ab-mini-q"><span class="ab-tag">A</span> “{e(wa['text'])}”</p>
      <p class="ab-mini-q"><span class="ab-tag">B</span> “{e(wb['text'])}”</p>
      <p class="ab-big"><b>{wd['flips']}</b><span>/ {wd['n_compared']}곳의 1위가 바뀐다</span> <em class="rep-tier t-storm">{ab_verdict_word(wd)}</em></p>
      <p class="ab-sub">함께 오른 후보 <b>{len(wd['common'])}곳</b> · A에만 <b>{len(wd['only_a'])}곳</b> · B에만 <b>{len(wd['only_b'])}곳</b></p>
      <ul class="ab-rows">{ab_rows}</ul>
    </div>"""

    # 전체 조건 민감도 기록
    groups = []
    for t in DATA["topics"]:
        items = []
        for c in t["conditions"]:
            m = LAB[t["key"]][c["slug"]]
            items.append(
                f'<li><a href="../c/{e(c["slug"])}/"><span class="rec-label">{e(c["label"])}</span>'
                f'<span class="rec-score"><b>{m["score"]}</b><em class="rep-tier {TIER_CLASS.get(m["tier"], "")}">{e(m["tier"])}</em></span>'
                f'<span class="rec-note">1위 후보를 꼽은 AI {m["n_voters"]}곳 중 최다 {m["consensus_votes"]}곳 · 서로 다른 1위 {m["distinct_top"]}곳 · 종합 1위 {"증발" if m["overall1_vanish"] else "생존"}</span></a></li>')
        groups.append(f'<details class="rec-group" open><summary>{e(t["name"])} <span class="fine">{len(t["conditions"])}개 조건</span></summary><ul class="rec-list">{"".join(items)}</ul></details>')

    # 빈 결과 안내 예시 (실제로 측정되지 않은 조건)
    ex_topic = t0
    ex_alts = [c for c in ex_topic["conditions"] if c["label"] in ("화이트", "레드", "입문자")]
    ex_alt_links = " · ".join(f'<a href="../c/{e(c["slug"])}/">{e(c["label"])}</a>' for c in ex_alts)

    all_m = [m for tk in LAB for m in LAB[tk].values()]
    tier_counts = {name: sum(1 for m in all_m if m["tier"] == name) for _, name, _ in L.TIERS}

    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <header class="hero">
    <p class="kicker">조건 민감도 실험실</p>
    <h1 class="hero-h">조건을 바꾸면 AI의 답이 얼마나 갈릴까?</h1>
    <p class="lead">GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(all_m)}개로 만든 실험실입니다. 주제와 내 상황에 맞는 조건을 1~4개 고르면 <strong>조건 민감도 지수(0~100)</strong>, 가장 예민한 조건, 오늘 해 볼 처방, 조건 A/B 맞대결, 실험 일정(.ics)을 만들어 줍니다.</p>
  </header>

{widget}

  <section class="block" id="abBox" aria-label="조건 A vs B 맞대결">
    <h2 class="sec-title">조건 A vs 조건 B 맞대결
      <span class="sel">같은 주제에서 조건 하나만 바꿨을 때 6곳 AI의 1위가 어떻게 바뀌는지 — 주제·조건을 골라 눌러 보세요</span>
    </h2>
    <div class="ab-pick">
      <label class="ab-field">주제 <select id="abTopic" data-ab-topic>{topic_opts}</select></label>
      <label class="ab-field">A <select id="abA" data-ab-a>{cond_opts_a}</select></label>
      <label class="ab-field">B <select id="abB" data-ab-b>{cond_opts_b}</select></label>
      <button type="button" class="btn btn-primary" data-ab-run>맞대결 하기</button>
    </div>
    <p class="ab-same" id="abSame" hidden>두 조건이 같습니다. B에서 다른 조건을 고르면 6곳 AI의 1위가 바뀌는지 보여 드립니다.</p>
    <div class="ab-out" id="abOut" aria-live="polite">{ab_example}</div>
    <p class="fine">맞대결은 두 조건의 GenRank.com 상위 후보 목록(각 6곳 이내)에서 AI별 1위 후보와 후보 이름을 비교해 계산합니다. · <a href="../how/">계산 방식 →</a></p>
  </section>

  <section class="block" aria-label="빈 결과 안내">
    <h2 class="sec-title">측정되지 않은 조건을 입력하면 이렇게 안내합니다
      <span class="sel">GenRank.com이 이번 주에 물어본 조건이 아닌 상황을 적었을 때 — 빈 결과를 비워 두지 않고 가까운 대안 조건을 건넵니다</span>
    </h2>
    <div class="empty-note show" role="status">
      <b>‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다.</b>
      이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: {ex_alt_links}
    </div>
    <p class="fine">실험실 3번 입력칸에 ‘비건 와인’처럼 측정되지 않은 상황을 넣으면 같은 안내가 화면에 나타나고, 위 3개 조건 중 누르면 그 조건으로 처방전을 다시 만듭니다. (assets/lab.js의 findConditions·emptyNote, tests/test_data.py에서 확인)</p>
  </section>

  <section class="block" aria-label="민감도 지수 계산식">
    <h2 class="sec-title">조건 민감도 지수는 이렇게 계산합니다
      <span class="sel">GenRank.com 응답에서 나온 세 가지 관찰값을 합쳐 100점으로 환산 — 지어낸 값이 아니라 계산식이 공개되어 있습니다</span>
    </h2>
    <div class="formula">
      <p><b>민감도 지수</b> = 100 × [ 0.50 × (1 − 6곳 중 최다 1위 득표 ÷ 6) + 0.25 × (종합 1위가 이 조건 답변에 없으면 1) + 0.25 × (서로 다른 1위 후보 수 ÷ 6) ]</p>
      <p class="fine">예) ‘부모님 선물’ 와인: 6곳 중 최다 1위 득표 1곳, 서로 다른 1위 후보 6곳, 종합 1위 생존 → 100 × (0.50 × 5/6 + 0.25 × 0 + 0.25 × 6/6) = <b>67점</b>.</p>
    </div>
    <ul class="tier-legend">
      <li><em class="rep-tier t-storm">폭풍</em> 85~100점 · {tier_counts['폭풍']}개 조건 — {e(L.tier_desc('폭풍'))}</li>
      <li><em class="rep-tier t-split">갈림</em> 65~84점 · {tier_counts['갈림']}개 조건 — {e(L.tier_desc('갈림'))}</li>
      <li><em class="rep-tier t-wobble">흔들림</em> 40~64점 · {tier_counts['흔들림']}개 조건 — {e(L.tier_desc('흔들림'))}</li>
      <li><em class="rep-tier t-calm">잔잔함</em> 40점 미만 · {tier_counts['잔잔함']}개 조건 — {e(L.tier_desc('잔잔함'))}</li>
    </ul>
    <p class="fine">A/B 맞대결의 ‘N곳 중 M곳의 1위가 바뀐다’는 두 조건에서 1위 후보를 꼽은 AI들의 1위 후보를 비교해 센 값입니다. 공식 코드는 저장소 <code>lab_metrics.py</code>에 그대로 있습니다. · <a href="../how/">코드 보기 →</a></p>
  </section>

  <section class="block" aria-label="전체 조건 민감도 기록">
    <h2 class="sec-title">이번 주 조건 민감도 기록 53개
      <span class="sel">측정 주 {e(WEEK)} · 평균 {round(sum(x['score'] for x in all_m) / len(all_m), 1)}/100 · 조건을 누르면 관찰 시트로 갑니다</span>
    </h2>
    {''.join(groups)}
  </section>

  <section class="block" aria-label="실험 일정에 넣기">
    <h2 class="sec-title">실험 일정에 넣기 (.ics)
      <span class="sel">처방전의 ‘실험 일정(.ics)’을 누르면 내 캘린더 앱에 ‘조건문 실험’ 일정이 잡힙니다 — 내일 저녁 8시, 30분</span>
    </h2>
    <p class="sub">어떤 조건으로 AI에게 물어볼지 정했으면, 잊지 않도록 캘린더에 넣어 두세요. 일정 메모에 질문 문장과 GenRank.com 질문 링크, 실험 노트 주소가 함께 들어갑니다. 아래는 예시 파일입니다.</p>
    <p class="q-actions"><a class="btn" href="../assets/example-experiment.ics" download="조건문-실험-예시.ics">예시 실험 일정 .ics 내려받기</a></p>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 모든 지표는 API v2 응답에서 계산했습니다.</p>
</div>"""
    return layout(
        title="조건 민감도 실험실 — 조건 처방전 · A/B 맞대결 | 조건문",
        desc="GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 53개로, 내 상황에 맞는 조건을 고르면 조건 민감도 지수(0~100)와 개인 처방전, 조건 A/B 맞대결, 실험 일정(.ics)을 만들어 주는 실험실. 출처: GenRank.com",
        canonical=f"{SITE}lab/", base="../", content=content, nav="lab")


# ── 노트 ──────────────────────────────────────────────────────────────
def build_notes():
    content = """<div class="wrap page">
  <a class="back" href="../">← 주제 전체</a>
  <h1 class="sec-title" style="font-size:26px">내 조건 노트 — 실험 일지</h1>
  <p class="sec-sub">GenRank가 6곳 AI에게 물은 질문을 내 AI에게도 물어 보고 적어 둔 답입니다. 내 AI가 꼽은 곳이 GenRank의 6곳 후보와 겹치는지 자동으로 표시합니다. 이 기기의 브라우저(localStorage)에만 저장됩니다.</p>
  <div class="note-page-list" id="notesRoot"></div>
</div>"""
    return layout(
        title="내 조건 노트 — 실험 일지 | 조건문",
        desc="조건문 실험실에서 내 AI에게 물어본 조건 질문과 내 AI가 꼽은 곳을 모아 보는 실험 일지.",
        canonical=f"{SITE}notes/", base="../", content=content, nav="notes")


API_SNIPPET = """# snapshot.py 34–54행 — 실제 코드를 그대로 옮긴 것
def api_get(path: str, retries: int = 4):
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path                                  # API = "https://www.genrank.com/api/v2"
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "20")) + 2
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("API 요청 실패: " + path)

# snapshot.py 160·172·177·180·243·338행 — 실제 호출문 그대로
models_resp = api_get("/models?language=ko")
qresp = api_get(f"/categories/{urllib.parse.quote(tkey)}/questions?language=ko")
res = api_get("/questions/results?language=ko&slugs=" + ",".join(order))
rk = api_get(f"/categories/{urllib.parse.quote(tkey)}/rankings?language=ko&limit=10")
d = api_get(f"/entities/{eid}?language=ko")
meth = api_get("/methodology?language=ko")"""

METRICS_SNIPPET = """# lab_metrics.py — 조건 민감도 지수 (실제 코드 그대로)
def condition_metrics(c: dict) -> dict:
    top = model_top(c)                     # AI(short)별 1위 후보 이름
    counts = Counter(top.values())
    distinct_top = len(counts)             # 서로 다른 1위 후보 수
    max_votes = max(counts.values()) if counts else 0
    o1 = (c.get("overall_check") or [{}])[0]
    vanish = (o1.get("mentions", 0) or 0) == 0   # 종합 1위가 이 조건 답변에 없는가
    score = round(100 * (
        0.50 * (1 - max_votes / 6)
        + 0.25 * (1 if vanish else 0)
        + 0.25 * (distinct_top / 6)
    ))
    return {"score": score, "tier": tier_of(score), ...}

# lab_metrics.py — 조건 A/B 맞대결
def ab_diff(a: dict, b: dict, panel_order: list[str]) -> dict:
    ta, tb = model_top(a), model_top(b)
    rows = [{"model": m, "a": ta.get(m), "b": tb.get(m),
             "changed": ta.get(m) != tb.get(m)}
            for m in panel_order if ta.get(m) is not None or tb.get(m) is not None]
    ...  # 함께 오른 후보 / A에만 / B에만"""


def build_how():
    code = e(API_SNIPPET)
    mcode = e(METRICS_SNIPPET)
    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <h1 class="hero-h">조건 민감도 지수는 어떻게 만들었나</h1>
  <p class="lead">조건문 실험실의 모든 순위·후보·인용문·출처는 GenRank.com 공개 API v2(한국 인덱스) 응답에서 계산했습니다. 민감도 지수와 맞대결은 그 응답에 이 사이트가 계산식을 얹어 만든 값입니다. 코드는 저장소에 그대로 공개되어 있습니다.</p>

  <section class="how-block">
    <h2>1. 조건 민감도 지수 (lab_metrics.py)</h2>
    <p>조건 하나를 말했을 때 6곳 AI의 답이 얼마나 갈리고, 조건 없이 물었을 때의 종합 1위가 사라지는지를 세 가지 관찰값으로 합칩니다. 최종 점수는 0~100이며, 85 이상 ‘폭풍’ · 65 이상 ‘갈림’ · 40 이상 ‘흔들림’ · 40 미만 ‘잔잔함’ 네 등급으로 나눕니다.</p>
    <pre class="code"><code>{mcode}</code></pre>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/lab_metrics.py">lab_metrics.py</a> · 개인 처방전은 고른 조건 1~4개의 민감도 평균으로 등급을 정하고, 가장 예민한 조건·종합 1위 증발 수·가장 예민한 조건과 가장 잔잔한 조건의 A/B 맞대결을 함께 보여 줍니다.</p>
  </section>

  <section class="how-block">
    <h2>2. <code>snapshot.py</code> — GenRank.com API를 부릅니다</h2>
    <p>매주 새 측정 주가 나오면 <code>snapshot.py</code>가 아래처럼 API를 호출해 <code>data/data.json</code> 스냅샷을 만듭니다. 아래는 <code>snapshot.py</code>의 실제 코드를 그대로 옮긴 것입니다(34–54행, 160·172·177·180·243·338행). API 키는 환경 변수 <code>GENRANK_API_KEY</code>로만 읽고 저장소·화면·출력 파일에 남기지 않습니다.</p>
    <pre class="code"><code>{code}</code></pre>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/snapshot.py">snapshot.py</a> · 응답을 변형하거나 순위를 다시 매기지 않고, 집계(몇 곳이 1위로 꼽았나·몇 곳이 언급했나·평균 순위)와 후보 이름이 나온 문장 인용만 합니다. 비브랜드(플랫폼·국가·지역) 엔티티는 <code>/entities/{{id}}</code>로 유형을 확인해 뺍니다(<code>scripts/entity_types.json</code> 캐시).</p>
  </section>

  <section class="how-block">
    <h2>3. <code>build_site.py</code> — 정적 HTML 페이지를 만듭니다</h2>
    <p><code>data/data.json</code>을 읽어 홈·주제 7·조건 53·맞대결 178·실험실(<code>/lab/</code>)·노트·how를 정적 HTML로 씁니다. 결과가 첫 HTML에 그대로 들어가 검색엔진이 읽고, 페이지마다 제목·설명·canonical·og:image가 다릅니다. <code>sitemap.xml</code>·<code>robots.txt</code>·공유 그림(<code>assets/og.png</code>)도 여기서 만듭니다.</p>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/build_site.py">build_site.py</a></p>
  </section>

  <section class="how-block">
    <h2>4. <code>assets/lab.js</code> — 조건 고르기 · 처방전 · 맞대결 · .ics</h2>
    <p>화면의 기본 결과는 HTML에 이미 있어 JavaScript 없이도 읽힙니다. <code>lab.js</code>는 ① 주제·조건 고르기(1~4개)와 처방전 다시 계산 ② 측정되지 않은 상황을 적었을 때 빈 결과 안내와 가까운 대안 조건 ③ 조건 A/B 맞대결 ④ 실험 일정 <code>.ics</code> 파일 만들기 ⑤ 공유용 주소(<code>/lab/?topic=…&amp;c=…</code>)를 담당합니다. <code>app.js</code>는 질문·요약 복사, 내 AI 노트(localStorage), 조건 카드 PNG, 스냅샷 확인(8초 제한·1.5초 느림·실패 안내)을 맡습니다. 1.5초가 지나도 응답이 없으면 “연결이 느려요” 안내를, 실패·시간 초과면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다” 안내를 화면 아래에 보여 줍니다.</p>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/assets/lab.js">assets/lab.js</a> · <a href="https://github.com/pinuna/conditionmun/blob/main/assets/app.js">assets/app.js</a> · <a href="https://github.com/pinuna/conditionmun/blob/main/assets/style.css">assets/style.css</a></p>
  </section>

  <section class="how-block">
    <h2>5. 빈 결과 · 느린 응답 · 오류 처리</h2>
    <p><b>빈 결과</b>: 실험실 입력칸에 이번 주 53개 조건 질문과 맞지 않는 상황(예: ‘비건 와인’)을 넣으면 화면에 “아직 6곳 AI에게 물어본 조건이 없습니다” 안내와 가까운 대안 조건 3개를 보여 줍니다. A/B 맞대결에서 두 조건이 같으면 “두 조건이 같습니다 — B에서 다른 조건을 고르세요”라고 안내합니다. 조건을 하나도 고르지 않고 처방전을 누르면 “조건을 하나 이상 골라 주세요”라고 안내합니다. 후보가 빈 조건 페이지에는 “이 조건에서 추출된 후보가 없습니다. GenRank.com의 이 질문 페이지에서 원문을 확인해 주세요”가 표시됩니다.</p>
    <p><b>느린 응답 · 실패</b>: 페이지를 열 때 <code>data/data.json</code>을 8초 제한(AbortController)으로 다시 읽어, 1.5초가 넘으면 “연결이 느려요”, 실패하면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다”를 화면 아래에 띄웁니다. 없는 주소는 <code>404.html</code> 안내로 보냅니다.</p>
  </section>

  <section class="how-block">
    <h2>6. 주간 자동 갱신</h2>
    <p>저장소 루트의 <code>weekly-refresh.sh</code>가 <code>snapshot.py</code> → <code>build_site.py</code> → 테스트를 차례로 실행합니다. GitHub Actions에 넣을 워크플로 정의는 <code>docs/ci/weekly-snapshot.yml</code>(매주 월요일 10:00 KST, <code>cron: "0 1 * * 1"</code>)에 있고, 로컬에서는 <code>crontab -e</code>에 <code>0 10 * * 1 /path/conditionmun/weekly-refresh.sh</code> 한 줄로 같은 주기로 돌릴 수 있습니다. <code>GENRANK_API_KEY</code>는 환경 변수(또는 저장소 Secrets)로만 넣습니다.</p>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/weekly-refresh.sh">weekly-refresh.sh</a> · <a href="https://github.com/pinuna/conditionmun/blob/main/docs/ci/weekly-snapshot.yml">docs/ci/weekly-snapshot.yml</a></p>
  </section>

  <section class="how-block">
    <h2>7. 실행 방법</h2>
    <ol class="how-steps">
      <li><code>git clone https://github.com/pinuna/conditionmun.git</code> → 폴더로 이동</li>
      <li><code>python3 -m http.server 8000</code> → 브라우저에서 <code>http://localhost:8000/</code> (정적 HTML이라 서버는 이거면 충분)</li>
      <li>새 스냅샷: <code>GENRANK_API_KEY=… python3 snapshot.py</code> → <code>python3 build_site.py</code></li>
      <li>검사: <code>python3 -m unittest tests/test_data.py -v</code> (스냅샷 정합성·정적 페이지 내용·민감도 계산·빈 결과 안내·맞대결 페이지·API 키 문자열 부재)</li>
    </ol>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · API 문서 <a href="https://www.genrank.com/api/v2/docs.md">genrank.com/api/v2/docs.md</a></p>
</div>"""
    return layout(title="조건 민감도 지수와 데이터를 만드는 코드 — 조건문 실험실", desc="조건문 실험실이 GenRank.com API v2를 호출해 스냅샷을 만들고, 조건 민감도 지수와 A/B 맞대결·개인 처방전·.ics 일정을 계산하는 코드(lab_metrics.py·snapshot.py·build_site.py)와 실행 방법, 오류 처리.", canonical=f"{SITE}how/", base="../", content=content)


def build_404():
    content = """<div class="wrap page">
  <h1 class="hero-h">없는 주소예요</h1>
  <p class="lead">찾으시는 조건 페이지가 없거나 주소가 바뀌었어요. 실험실이나 홈에서 주제를 다시 골라 주세요.</p>
  <p class="q-actions"><a class="btn btn-primary" href="/conditionmun/">주제 전체 보기</a> <a class="btn" href="/conditionmun/lab/">조건 민감도 실험실</a></p>
</div>"""
    return layout(title="없는 주소 — 조건문 실험실", desc="없는 주소입니다. 조건문 실험실 홈에서 주제를 골라 주세요.", canonical=SITE, base="/conditionmun/", content=content)


def build_conditions_js():
    idx = {}
    for t in DATA["topics"]:
        for c in t["conditions"]:
            idx[c["slug"]] = {"text": c["text"], "label": c["label"], "topic": t["name"], "topicKey": t["key"],
                              "cands": [x["name"] for x in c["candidates"][:3]],
                              "all": [x["name"] for x in c["candidates"]],
                              "firsts": [x["firsts"] for x in c["candidates"][:3]],
                              "mentions": [x["mentions"] for x in c["candidates"][:3]],
                              "score": LAB[t["key"]][c["slug"]]["score"],
                              "tier": LAB[t["key"]][c["slug"]]["tier"]}
    out = ROOT / "assets" / "conditions.js"
    out.write_text("window.CM_CONDITIONS = " + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def build_lab_data_js():
    """브라우저(lab.js)가 처방전·맞대결을 다시 계산할 때 쓰는 데이터."""
    topics = []
    for t in DATA["topics"]:
        conds = []
        for c in t["conditions"]:
            m = LAB[t["key"]][c["slug"]]
            conds.append({
                "slug": c["slug"], "label": c["label"], "text": c["text"],
                "score": m["score"], "tier": m["tier"],
                "consensus_votes": m["consensus_votes"], "distinct_top": m["distinct_top"],
                "n_voters": m["n_voters"], "overall1_mentions": m["overall1_mentions"],
                "overall1_vanish": m["overall1_vanish"],
                "cands": [{"name": cd["name"], "slug": cd.get("slug") or "", "firsts": cd["firsts"], "mentions": cd["mentions"]} for cd in c["candidates"]],
                "model_top": m["model_top"],
            })
        presets = [{"name": p["name"], "slugs": [c["slug"] for c in conds_by_labels(t, p["labels"])]} for p in PRESETS[t["key"]]]
        topics.append({
            "key": t["key"], "name": t["name"], "hook": t.get("hook", ""),
            "overall1": {"name": t["overall"][0]["name"], "slug": t["overall"][0].get("slug") or ""},
            "conditions": conds, "presets": presets,
        })
    payload = {"week": WEEK, "method": METHOD, "panel": PANEL_ORDER, "topics": topics,
               "tiers": {name: desc for _, name, desc in L.TIERS}}
    out = ROOT / "assets" / "lab_data.js"
    out.write_text("window.CM_LAB = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def build_example_ics():
    """예시 실험 일정(.ics) — 내일 저녁 8시(KST), 30분."""
    base_day = date.today()
    try:
        y, m, d = map(int, WEEK.split("-"))
        base_day = date(y, m, d)
    except Exception:
        pass
    day = base_day + timedelta(days=2)  # 측정 주 시작(일) + 2일 = 화요일
    # 20:00 KST = 11:00 UTC
    start = f"{day.strftime('%Y%m%d')}T110000Z"
    end = f"{day.strftime('%Y%m%d')}T113000Z"
    dtstamp = f"{base_day.strftime('%Y%m%d')}T000000Z"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//conditionmun//조건문 실험실//KO", "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        "UID:conditionmun-example-2026@pinuna.github.io",
        f"DTSTAMP:{dtstamp}", f"DTSTART:{start}", f"DTEND:{end}",
        "SUMMARY:조건문 실험 — 부모님 선물용 와인 (와인)",
        "DESCRIPTION:GenRank.com이 6곳 AI에게 물은 조건 질문으로 내 AI 답을 비교해 보세요.\\n질문: 부모님 선물, 스테이크 페어링 조건에 맞는 와인 추천해 줘\\n조건 페이지: https://pinuna.github.io/conditionmun/c/food-wine-best-wine-gift/\\nGenRank 질문: https://www.genrank.com/ko-kr/q/food-wine-best-wine-gift\\n민감도 67/100 (갈림) · 출처: GenRank.com",
        "URL:https://pinuna.github.io/conditionmun/lab/?topic=products-food-wine&c=food-wine-best-wine-gift,food-wine-best-wine-pairing-2",
        "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:조건문 실험 — 부모님 선물용 와인", "TRIGGER:-PT15M", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", "",
    ]
    (ROOT / "assets" / "example-experiment.ics").write_text("\r\n".join(lines), encoding="utf-8")


def build_sitemap(topics):
    urls = [SITE, SITE + "lab/", SITE + "notes/", SITE + "how/"]
    urls += [f"{SITE}t/{t['key']}/" for t in topics]
    urls += [f"{SITE}c/{c['slug']}/" for t in topics for c in t["conditions"]]
    for t in topics:
        for a, b in L.all_pairs(t):
            urls.append(f"{SITE}ab/{t['key']}/{a['slug']}--vs--{b['slug']}/")
    body = "\n".join(f"  <url><loc>{e(u)}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: " + SITE + "sitemap.xml\n", encoding="utf-8")


def build_og_and_icon():
    fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           '<rect width="64" height="64" rx="14" fill="#1f1b16"/>'
           '<text x="32" y="45" font-size="36" text-anchor="middle" fill="#f6f1e8" font-family="Georgia,serif">?</text></svg>')
    (ROOT / "assets" / "favicon.svg").write_text(fav, encoding="utf-8")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        print("· PIL 없음: og.png 생략")
        return
    font_path = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    if not Path(font_path).exists():
        print("· 한글 폰트 없음: og.png 생략")
        return
    W, H = 1200, 630
    img = Image.new("RGB", (W, H), (246, 241, 232))
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    dd.ellipse((820, -180, 1400, 400), fill=(239, 231, 216, 255))
    dd.ellipse((-200, 420, 320, 940), fill=(239, 231, 216, 255))
    img.paste(deco, (0, 0), deco)
    d = ImageDraw.Draw(img)
    f = lambda s: ImageFont.truetype(font_path, s)
    d.rounded_rectangle((70, 86, 82, 122), radius=6, fill=(217, 72, 43))
    d.text((100, 82), "GenRank.com 개발·영상 공모전 2027 · 개발 트랙 · 조건 민감도 실험실", font=f(24), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
    d.text((60, 140), "조건문", font=f(140), fill=(31, 27, 22), stroke_width=4, stroke_fill=(31, 27, 22))
    d.text((70, 330), "AI에게는 조건을 말해야 합니다", font=f(48), fill=(31, 27, 22), stroke_width=2, stroke_fill=(31, 27, 22))
    d.text((70, 420), "내 조건을 고르면 6곳 AI가 얼마나 갈리는지 재는 실험실", font=f(30), fill=(59, 52, 44))
    d.text((70, 476), "조건 민감도 지수 0~100 · 개인 처방전 · 조건 A/B 맞대결 · .ics 일정", font=f(26), fill=(59, 52, 44))
    d.text((70, 566), "pinuna.github.io/conditionmun · 출처: GenRank.com · 측정 주 " + WEEK, font=f(24), fill=(111, 102, 91))
    img.save(ROOT / "assets" / "og.png", optimize=True)
    for t in DATA["topics"]:
        ti = Image.new("RGB", (W, H), (246, 241, 232))
        dd2 = ImageDraw.Draw(ti)
        dd2.ellipse((820, -200, 1420, 400), fill=(239, 231, 216))
        dd2.rounded_rectangle((70, 86, 82, 122), radius=6, fill=(217, 72, 43))
        dd2.text((100, 82), "조건문 실험실 · 조건 민감도 지수", font=f(26), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
        dd2.text((62, 140), t["name"], font=f(120), fill=(31, 27, 22), stroke_width=4, stroke_fill=(31, 27, 22))
        dd2.text((70, 300), t.get("hook", ""), font=f(34), fill=(59, 52, 44))
        top = t["overall"][0]
        dd2.text((70, 372), "조건 없이 물으면 종합 1위  " + top["name"], font=f(34), fill=(31, 27, 22), stroke_width=1, stroke_fill=(31, 27, 22))
        labels = " · ".join(c["label"] for c in t["conditions"])
        cur, ly = "", 440
        for lab in labels.split(" · "):
            part = (" · " if cur else "") + lab
            if dd2.textlength(cur + part, font=f(28)) > 1050:
                dd2.text((70, ly), cur, font=f(28), fill=(59, 52, 44)); ly += 40; cur = lab
            else:
                cur += part
        if cur:
            dd2.text((70, ly), cur, font=f(28), fill=(59, 52, 44))
        dd2.text((70, 566), "pinuna.github.io/conditionmun/t/" + t["key"] + "/ · 출처: GenRank.com · 측정 주 " + WEEK, font=f(22), fill=(111, 102, 91))
        ti.save(ROOT / "assets" / f"og-{t['key']}.png", optimize=True)


def main():
    topics = DATA["topics"]
    (ROOT / "index.html").write_text(build_home(topics), encoding="utf-8")
    for t in topics:
        d = ROOT / "t" / t["key"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_topic(t), encoding="utf-8")
    for t in topics:
        for c in t["conditions"]:
            d = ROOT / "c" / c["slug"]
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(build_condition(t, c), encoding="utf-8")
    n_ab = 0
    for t in topics:
        for a, b in L.all_pairs(t):
            d = ROOT / "ab" / t["key"] / f"{a['slug']}--vs--{b['slug']}"
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(build_ab_page(t, a, b), encoding="utf-8")
            n_ab += 1
    (ROOT / "lab").mkdir(exist_ok=True)
    (ROOT / "lab" / "index.html").write_text(build_lab(), encoding="utf-8")
    (ROOT / "notes").mkdir(exist_ok=True)
    (ROOT / "notes" / "index.html").write_text(build_notes(), encoding="utf-8")
    (ROOT / "how").mkdir(exist_ok=True)
    (ROOT / "how" / "index.html").write_text(build_how(), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(), encoding="utf-8")
    build_conditions_js()
    build_lab_data_js()
    build_example_ics()
    build_sitemap(topics)
    build_og_and_icon()
    n = 1 + len(topics) + sum(len(t["conditions"]) for t in topics) + n_ab + 3  # 홈·주제·조건·맞대결·(lab·notes·how)
    print(f"· 정적 페이지 {n}개 생성 (홈 1 · 주제 {len(topics)} · 조건 {sum(len(t['conditions']) for t in topics)} · 맞대결 {n_ab} · 실험실 1 · 노트 1 · how 1)")


if __name__ == "__main__":
    main()
