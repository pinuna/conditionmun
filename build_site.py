#!/usr/bin/env python3
"""data/data.json → 「조건문 — 결정 전 3일 실험 키트」 정적 HTML 사이트 (v7).

만드는 쪽: 홈 · 3일 키트(/kit/) · 주제별 키트 예시(/kit/{주제}/ 7) · 주제 7 ·
조건 53 · 두 질문 비교 노트 178 · 증거 자료(/lab/) · 내 실험 일지(/notes/) · 코드(/how/).

모든 결과가 HTML에 들어가 JavaScript 없이도 읽힌다.
JavaScript(assets/kit.js)는 3일 키트 계산·기록(localStorage)·.ics 일정·결정 카드 PNG·
빈 결과 안내를 맡고, assets/lab.js는 증거 자료 페이지의 조건 선택·비교 노트를 맡는다.

실행: python3 snapshot.py  →  python3 build_site.py
"""
from __future__ import annotations

import html
import itertools
import json
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import lab_metrics as L

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
SITE = "https://pinuna.github.io/conditionmun/"
V = "15"  # 자산 버전 쿼리 (CSS/JS 바뀌면 올린다)

META = DATA["meta"]
STATS = META["stats"]
WEEK = META.get("week_start", "")
METHOD = META.get("methodology_version", "")
GEN = META.get("generated_at", "")
PANEL = {m["short"]: m["color"] for m in META.get("panel", [])}
PANEL_ORDER = [m["short"] for m in META.get("panel", [])]
NEXT_WEEK = ""
try:
    _y, _m, _d = map(int, WEEK.split("-"))
    NEXT_WEEK = (date(_y, _m, _d) + timedelta(days=7)).isoformat()
except Exception:
    pass

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).date()
DEFAULT_DECIDE = TODAY + timedelta(days=3)   # Day 1 = 오늘, Day 2 = 내일, Day 3 = 모레, 결정일 = 3일 뒤
WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]

TOPIC_BY_KEY = {t["key"]: t for t in DATA["topics"]}
COND_BY_SLUG = {c["slug"]: (t, c) for t in DATA["topics"] for c in t["conditions"]}
ALL_CONDS = [(t, c) for t in DATA["topics"] for c in t["conditions"]]
N_COND = len(ALL_CONDS)

# 조건 민감도 지표 · 인용 출처 지표 (한 번만 계산)
LAB: dict[str, dict[str, dict]] = {}
CITE: dict[str, dict[str, dict]] = {}
for _t in DATA["topics"]:
    LAB[_t["key"]] = {}
    CITE[_t["key"]] = {}
    for _c in _t["conditions"]:
        _m = L.condition_metrics(_c)
        _m.update({"label": _c["label"], "slug": _c["slug"], "text": _c["text"]})
        LAB[_t["key"]][_c["slug"]] = _m
        _dom = Counter()
        _dom_url: dict[str, str] = {}
        _with = 0
        for _cd in _c["candidates"]:
            if _cd.get("sources"):
                _with += 1
                for _s in _cd["sources"]:
                    _dom[_s["domain"]] += 1
                    _dom_url.setdefault(_s["domain"], _s.get("url") or "")
        _top = _dom.most_common(1)
        CITE[_t["key"]][_c["slug"]] = {
            "n_domains": len(_dom),
            "n_with": _with,
            "top_domain": _top[0][0] if _top else "",
            "top_count": _top[0][1] if _top else 0,
            "domains": [{"domain": d, "count": n, "url": _dom_url.get(d, "")} for d, n in _dom.most_common(6)],
        }

# 전체 인용 출처 집계 + 주제 쌍별 1위 변화 집계
GLOBAL_DOM: Counter = Counter()
N_CANDS = 0
N_CANDS_WITH_SRC = 0
for _t in DATA["topics"]:
    for _c in _t["conditions"]:
        for _cd in _c["candidates"]:
            N_CANDS += 1
            if _cd.get("sources"):
                N_CANDS_WITH_SRC += 1
                for _s in _cd["sources"]:
                    GLOBAL_DOM[_s["domain"]] += 1
TOTAL_SRC = sum(GLOBAL_DOM.values())
N_DOMAINS = len(GLOBAL_DOM)
TOP_DOMAINS = GLOBAL_DOM.most_common(5)
TOP5_SHARE = round(sum(v for _, v in TOP_DOMAINS) / TOTAL_SRC * 100) if TOTAL_SRC else 0

PAIR_FLIPS, PAIR_N = [], []
for _t in DATA["topics"]:
    for _a, _b in L.all_pairs(_t):
        _d = L.ab_diff(_a, _b, PANEL_ORDER)
        PAIR_FLIPS.append(_d["flips"])
        PAIR_N.append(_d["n_compared"])
N_PAIRS = len(PAIR_FLIPS)
AVG_FLIPS = round(sum(PAIR_FLIPS) / len(PAIR_FLIPS), 2) if PAIR_FLIPS else 0
AVG_PAIR_N = round(sum(PAIR_N) / len(PAIR_N), 2) if PAIR_N else 0

ALL_METRICS = [LAB[t["key"]][c["slug"]] for t, c in ALL_CONDS]
CONSENSUS6 = [(t, c) for t, c in ALL_CONDS if LAB[t["key"]][c["slug"]]["consensus_votes"] == 6]
CONSENSUS4 = sum(1 for m in ALL_METRICS if m["consensus_votes"] >= 4)
_top_first_counts: Counter = Counter()
for _t2, _c2 in ALL_CONDS:
    for _m2, _name2 in LAB[_t2["key"]][_c2["slug"]]["model_top"].items():
        _top_first_counts[_name2] += 1
N_TOP_CANDS = len(_top_first_counts)
N_TOP_ONCE = sum(1 for v in _top_first_counts.values() if v == 1)
# 모델 간 1위 일치 — 같은 질문에도 AI마다 1위가 얼마나 다른가
_MT_ALL = [LAB[_t3["key"]][_c3["slug"]]["model_top"] for _t3, _c3 in ALL_CONDS]
N_TOP_VOTES = sum(len(m) for m in _MT_ALL)
N_TOP_VOTES_UNIQUE = sum(1 for m in _MT_ALL for nm in m.values() if list(m.values()).count(nm) == 1)
_PAIR_STATS = []
for _a3, _b3 in itertools.combinations(PANEL_ORDER, 2):
    _both = [m for m in _MT_ALL if _a3 in m and _b3 in m]
    _same = sum(1 for m in _both if m[_a3] == m[_b3])
    _PAIR_STATS.append((_a3, _b3, _same, len(_both)))
PAIR_BEST = max(_PAIR_STATS, key=lambda x: (x[2] / x[3] if x[3] else 0, x[2]))
PAIR_WORST = min(_PAIR_STATS, key=lambda x: (x[2] / x[3] if x[3] else 0, x[2]))
NEXT_WEEK_D = (date.fromisoformat(NEXT_WEEK) - TODAY).days if NEXT_WEEK else None
AVG_SENS = round(sum(m["score"] for m in ALL_METRICS) / len(ALL_METRICS), 1)

# ── v8: 4주 주간 1위 기록 · 응답 원문 통계 ────────────────────────────
HIST_PATH = ROOT / "data" / "history.json"
HIST = json.loads(HIST_PATH.read_text(encoding="utf-8")) if HIST_PATH.exists() else {"weeks": [WEEK], "panel": PANEL_ORDER, "top": {}}
HIST_WEEKS = HIST.get("weeks") or [WEEK]
HIST_TOP = HIST.get("top") or {}
RS = META.get("response_stats") or {}
WS = META.get("weekly_stats") or {}
# 조건 스위치 기본 쌍 (주제별 왼쪽 ↔ 오른쪽 조건 슬러그) — 6곳 중 6곳의 1위가 바뀌는 쌍
SWITCH_PAIRS = {
    "products-food-wine": ["food-wine-best-general", "food-wine-best-wine-gift"],
    "places-accommodations": ["accommodations-best-hocance", "accommodations-best-family-resort-2"],
    "products-food-coffee": ["coffee-brands-ko", "food-coffee-best-drip-bag"],
    "services-beauty-hair": ["beauty-hair-best-general", "beauty-hair-best-barber-shop"],
    "products-pets-dog-food": ["pets-dog-food-best-hypoallergenic-food", "budget-friendly-dog-food-brands-ko"],
    "services-financial-creditcards": ["credit-cards-offer-rewards-ko", "financial-creditcards-best-general-2"],
    "services-health-dental": ["health-dental-best-general", "dental-network-brands-affordable"],
}


def switch_pair_for(t: dict) -> tuple[dict, dict]:
    pair = SWITCH_PAIRS.get(t["key"])
    if pair:
        a = next((c for c in t["conditions"] if c["slug"] == pair[0]), None)
        b = next((c for c in t["conditions"] if c["slug"] == pair[1]), None)
        if a and b:
            return a, b
    cs = t["conditions"]
    return cs[0], cs[1]


def switch_counts(t: dict, a: dict, b: dict) -> tuple[int, int]:
    """두 조건 사이에서 1위가 바뀐 AI 수 / 1위를 꼽은 AI 수."""
    ta = LAB[t["key"]][a["slug"]]["model_top"]
    tb = LAB[t["key"]][b["slug"]]["model_top"]
    compared = [m for m in PANEL_ORDER if ta.get(m) is not None or tb.get(m) is not None]
    flips = sum(1 for m in compared if ta.get(m) != tb.get(m))
    return flips, len(compared)


def sw_rows_html(t: dict, a: dict, b: dict, side: str = "a") -> str:
    ta = LAB[t["key"]][a["slug"]]["model_top"]
    tb = LAB[t["key"]][b["slug"]]["model_top"]
    rows = []
    for m in PANEL_ORDER:
        cur = (ta if side == "a" else tb).get(m)
        oth = (tb if side == "a" else ta).get(m)
        changed = ta.get(m) != tb.get(m)
        badge = '<span class="sw-badge">바뀜</span>' if changed else '<span class="sw-badge same">그대로</span>'
        other_html = f'<span class="sw-other">다른 쪽: {e(oth) if oth else "1위 없음"}</span>' if (cur or oth) else ""
        rows.append(
            f'<li class="sw-row"><span class="sw-m"><i style="background:{e(PANEL.get(m, "#6f665b"))}"></i>{e(m)}</span>'
            f'<span class="sw-v">{e(cur) if cur else "1위 후보 없음"}{badge}{other_html}</span></li>')
    return "".join(rows)


def build_switch_widget(t: dict, *, base: str, heading: str = "조건 스위치") -> str:
    """조건 스위치: 왼쪽 조건 ↔ 오른쪽 조건을 넘기면 6곳 AI의 1위가 바뀐다."""
    a, b = switch_pair_for(t)
    flips, compared = switch_counts(t, a, b)
    chips = "".join(
        f'<button type="button" class="sw-topic{" on" if x["key"] == t["key"] else ""}" data-sw-topic="{e(x["key"])}" aria-pressed="{"true" if x["key"] == t["key"] else "false"}">{e(x["name"])}</button>'
        for x in DATA["topics"])
    def opts(topic):
        return "".join(f'<option value="{e(c["slug"])}"{" selected" if c["slug"] == a["slug"] else ""}>{e(c["label"])}</option>' for c in topic["conditions"])
    def opts_b(topic):
        return "".join(f'<option value="{e(c["slug"])}"{" selected" if c["slug"] == b["slug"] else ""}>{e(c["label"])}</option>' for c in topic["conditions"])
    dday = f' · 다음 새 측정 주까지 <b>D-{NEXT_WEEK_D}</b>' if NEXT_WEEK_D is not None else ""
    return f"""<section class="sw" data-sw data-topic="{e(t['key'])}" data-a="{e(a['slug'])}" data-b="{e(b['slug'])}" aria-label="조건 스위치">
  <div class="sw-head"><h2 class="sw-title">{e(heading)}</h2><p class="sw-sub">조건을 하나 넘기면 6곳 AI의 1위가 바뀝니다 · 누르면 왼쪽↔오른쪽</p></div>
  <div class="sw-topics" role="group" aria-label="주제 고르기">{chips}</div>
  <div class="sw-pickers">
    <label class="sw-pick"><span>왼쪽 조건</span><select data-sw-a aria-label="왼쪽 조건">{opts(t)}</select></label>
    <label class="sw-pick"><span>오른쪽 조건</span><select data-sw-b aria-label="오른쪽 조건">{opts_b(t)}</select></label>
  </div>
  <div class="sw-stage">
    <div class="sw-side on" data-sw-side="a"><span class="sw-side-k">왼쪽</span><strong class="sw-side-name" data-sw-a-name>{e(a['label'])}</strong></div>
    <button type="button" class="sw-toggle" role="switch" aria-checked="false" aria-label="왼쪽 조건과 오른쪽 조건 넘기기" data-sw-toggle><span class="sw-knob"></span></button>
    <div class="sw-side" data-sw-side="b"><span class="sw-side-k">오른쪽</span><strong class="sw-side-name" data-sw-b-name>{e(b['label'])}</strong></div>
  </div>
  <p class="sw-count" data-sw-count><b>{compared}곳 중 {flips}곳</b>의 1위가 바뀝니다</p>
  <ul class="sw-rows" data-sw-rows>{sw_rows_html(t, a, b, 'a')}</ul>
  <p class="sw-q" data-sw-q>“{e(a['text'])}” ↔ “{e(b['text'])}”</p>
  <p class="sw-acts">
    <button type="button" class="btn btn-primary small" data-sw-copy="a">왼쪽 질문 복사</button>
    <button type="button" class="btn small" data-sw-copy="b">오른쪽 질문 복사</button>
    <a class="btn small" data-sw-link="a" href="{base}c/{e(a['slug'])}/">왼쪽 관찰 시트 →</a>
    <a class="btn small" data-sw-link="b" href="{base}c/{e(b['slug'])}/">오른쪽 관찰 시트 →</a>
  </p>
  <p class="sw-note">측정 주 <b>{e(WEEK)}</b>{dday} · <a href="{base}watch/">찜한 1위가 다음 주에도 1위인지 보기 →</a> · <a href="{base}watch/#ics">일요일 9시 알림(.ics)</a></p>
</section>"""


def build_switch_data_js():
    topics = []
    for t in DATA["topics"]:
        conds = []
        for c in t["conditions"]:
            m = LAB[t["key"]][c["slug"]]
            conds.append({"slug": c["slug"], "label": c["label"], "text": c["text"], "model_top": m["model_top"]})
        a, b = switch_pair_for(t)
        topics.append({"key": t["key"], "name": t["name"], "conditions": conds, "pair": [a["slug"], b["slug"]]})
    payload = {"week": WEEK, "nextWeek": NEXT_WEEK, "today": TODAY.isoformat(),
               "panel": PANEL_ORDER, "colors": PANEL, "topics": topics,
               "history": {"weeks": HIST_WEEKS, "top": HIST_TOP}}
    out = ROOT / "assets" / "switch_data.js"
    out.write_text("window.CM_SWITCH = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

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

# 홈 "같은 주제, 세 사람의 3일 키트" 예시: 커피 주제 하나로 세 사람
KIT_PEOPLE = [
    ("집에서 아침 홈카페", "products-food-coffee", ["홈카페", "고소한 원두"], "집에서 아침 커피를 내려 마시는 사람"),
    ("사무실 서랍엔 스틱", "products-food-coffee", ["스틱", "편의점 컵커피"], "회사에서 간편하게 타 마시는 사람"),
    ("그냥 가장 좋은 브랜드", "products-food-coffee", ["가장 좋은 브랜드", "드립백"], "브랜드 이름만 알고 시작하는 사람"),
]

TIER_CLASS = {"폭풍": "t-storm", "갈림": "t-split", "흔들림": "t-wobble", "잔잔함": "t-calm"}


def e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def won(n) -> str:
    return f"{int(n):,}"


def d_ko(d: date) -> str:
    return f"{d.month}월 {d.day}일 ({WEEKDAY_KO[d.weekday()]})"


def parse_date(s: str | None) -> date:
    try:
        y, m, d = map(int, str(s).split("-"))
        return date(y, m, d)
    except Exception:
        return DEFAULT_DECIDE


def og_image_url() -> str:
    return SITE + "assets/og.png"


def conds_by_labels(t: dict, labels: list[str]) -> list[dict]:
    by = {c["label"]: c for c in t["conditions"]}
    return [by[lab] for lab in labels if lab in by]


def preset_conditions(t: dict, idx: int = 0) -> list[dict]:
    return conds_by_labels(t, PRESETS[t["key"]][idx]["labels"])


def ab_url(t: dict, a: dict, b: dict, base: str = "") -> str:
    """같은 주제 조건 두 개의 비교 노트 주소 (주제 안 순서대로 정규화)."""
    order = [c["slug"] for c in t["conditions"]]
    s1, s2 = a["slug"], b["slug"]
    if order.index(s1) > order.index(s2):
        s1, s2 = s2, s1
    return f"{base}ab/{t['key']}/{s1}--vs--{s2}/"


def pick_alt(t: dict, c0: dict) -> dict:
    """Day 3에서 ‘조건 하나 바꿔 묻기’에 쓸 다른 조건: 1위가 가장 크게 바뀌는 조건."""
    best = None
    for c2 in t["conditions"]:
        if c2["slug"] == c0["slug"]:
            continue
        d = L.ab_diff(c0, c2, PANEL_ORDER)
        k = (d["flips"] == d["n_compared"] and d["n_compared"] > 0, d["flips"], -len(d["common"]))
        if best is None or k > best[0]:
            best = (k, c2)
    return best[1] if best else c0


def kit_questions(t: dict, sel: list[dict]) -> tuple[str, str, str, dict]:
    p = sel[0]
    q1 = f"{t['name']} 추천해 줘"
    if len(sel) == 1:
        q2 = p["text"]
    else:
        q2 = ", ".join(c["label"] for c in sel) + f" 조건에 맞는 {t['name']} 추천해 줘"
    alt = pick_alt(t, p)
    q3 = alt["text"]
    return q1, q2, q3, alt


def kit_id(t: dict, sel: list[dict], decide: date) -> str:
    return f"{t['key']}:{','.join(c['slug'] for c in sel)}:{decide.isoformat()}"


def ab_verdict_word(d: dict) -> str:
    n = d["n_compared"] or 1
    if d["flips"] == d["n_compared"] and d["n_compared"]:
        return "모두 바뀜"
    if d["flips"] * 2 > n:
        return "대부분 바뀜"
    if d["flips"] * 2 == n:
        return "절반 바뀜"
    return "거의 그대로"


def tier_desc_html(tier: str) -> str:
    return e(L.tier_desc(tier))


def genrank_q(slug: str) -> str:
    return f"https://www.genrank.com/ko-kr/q/{slug}"


def genrank_e(slug: str) -> str:
    return f"https://www.genrank.com/ko-kr/e/{slug}"


def genrank_c(key: str) -> str:
    return f"https://www.genrank.com/ko-kr/c/{key}"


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
<meta property="og:site_name" content="조건문 — 조건 스위치">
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
      <a class="topnav-link" href="{base}" {cur("home")}>주제</a>
      <a class="topnav-link" href="{base}watch/"{cur("watch")}>내 1위 찜</a>
      <a class="topnav-link" href="{base}notes/"{cur("notes")}>내 일지 <span class="pill" id="notesCount" aria-label="저장한 기록 수">0</span></a>
      <a class="topnav-link" href="{base}lab/"{cur("lab")}>증거 자료</a>
    </nav>
  </div>
</header>
<main id="main">
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">조건문 <span>— 조건 스위치 · 1위는 조건이 바꾸고, 일주일이면 바뀝니다 · 만든 사람 김서현</span></p>
    <p class="footer-note">질문·후보·인용문·출처는 모두 <a href="https://www.genrank.com/ko-kr">GenRank.com</a> 공개 API v2(한국 인덱스) 응답에서 계산했습니다. 화면의 숫자는 이 응답으로 이 사이트가 계산한 값입니다. AI가 추천한 순위는 품질이나 판매 순위가 아닙니다.</p>
    <p class="footer-api fine">이 화면의 값은 GenRank.com API v2 <code>/questions/results</code> · <code>/questions/{{slug}}/results?week=</code> · <code>/categories/{'{key}'}/questions</code> · <code>/categories/{'{key}'}/rankings</code> 응답에서 계산했습니다 (<a href="{base}how/">호출 코드와 계산식 보기 →</a>)</p>
    <p class="footer-meta">측정 주 {e(WEEK)} (한국 인덱스 주간) · 방법론 v{e(METHOD)}{(" · 다음 측정 주 " + e(NEXT_WEEK)) if NEXT_WEEK else ""} · 매주 월요일 10:00 KST 갱신 · 조건 질문 {won(STATS["conditions"])}개 · 주제 {won(STATS["topics"])}개 · 스냅샷 {e(GEN)}</p>
    <p class="live-check" id="liveCheck" role="status" aria-live="polite">스냅샷 확인 중…</p>
    <p class="footer-links"><a href="{base}how/">호출 코드와 계산식</a> · <a href="{base}lab/">증거 자료</a> · <a href="{base}watch/">내 1위 찜</a> · <a href="{base}kit/">3일 실험 키트</a> · <a href="https://github.com/pinuna/conditionmun">GitHub 저장소 pinuna/conditionmun</a></p>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="{base}assets/conditions.js?v={V}" defer></script>
<script src="{base}assets/lab_data.js?v={V}" defer></script>
<script src="{base}assets/kit_data.js?v={V}" defer></script>
<script src="{base}assets/switch_data.js?v={V}" defer></script>
<script src="{base}assets/app.js?v={V}" defer></script>
<script src="{base}assets/lab.js?v={V}" defer></script>
<script src="{base}assets/kit.js?v={V}" defer></script>
<script src="{base}assets/switch.js?v={V}" defer></script>
<script src="{base}assets/watch.js?v={V}" defer></script>
</body>
</html>
"""


INLINE_MOBILE_CSS = ("@media (min-width:640px){.wrap{max-width:720px}.hero{padding-top:40px}}"
                     "@media (max-width:480px){.wrap{padding:0 16px}.hero{padding-top:22px}.hero .lead{font-size:15px}"
                     ".ledger-row{grid-template-columns:4.6em 1fr;gap:10px}.lnum{font-size:30px}.ltext{font-size:13.2px}"
                     ".topic-row{grid-template-columns:1.8em 1fr}.q-text{font-size:22px}"
                     ".cand-stats,.cand-models,.quote,.sources,.cand-linkrow{padding-left:0;margin-left:0}"
                     ".btn{min-height:46px}.q-actions .btn{flex:1 1 auto}.rep-num{font-size:54px}"
                     ".kday-head{flex-wrap:wrap}.kday-q{font-size:20px}.ev-cands .ev-stat{display:block}")


# ── 3일 실험 키트 (서버·JS가 같은 모양으로 그린다) ─────────────────────
def ev_cands_html(c: dict, limit: int = 3) -> str:
    rows = []
    for i, cd in enumerate(c["candidates"][:limit], 1):
        slug = cd.get("slug") or ""
        brand = f'<a href="{e(genrank_e(slug))}">{e(cd["name"])} ↗</a>' if slug else e(cd["name"])
        firsts = f'<b>{cd["firsts"]}</b>곳이 1위로' if cd["firsts"] else "1위로 꼽힌 AI 없음"
        rows.append(
            f'<li><span class="ev-rank">{i}</span><span class="ev-name">{brand}'
            f' <span class="ev-stat">6곳 중 <b>{cd["mentions"]}</b>곳 언급 · {firsts}</span></span></li>')
    return '<ol class="ev-cands">' + "".join(rows) + '</ol>'


def ev_quote_sources(c: dict, limit: int = 2) -> str:
    out = []
    for cd in c["candidates"][:limit]:
        if not cd.get("quote"):
            continue
        out.append(f'<blockquote class="quote">“{e(cd["quote"])}”<cite>— {e(cd.get("quote_by") or "AI")}의 실제 답변 중 · {e(cd["name"])}</cite></blockquote>')
    # 인용 출처: 이 조건 후보들이 쓴 출처 도메인 (중복 제거)
    seen, links = set(), []
    for cd in c["candidates"]:
        for s in cd.get("sources") or []:
            if s["domain"] in seen:
                continue
            seen.add(s["domain"])
            links.append(f'<a href="{e(s["url"])}" target="_blank" rel="noopener nofollow" title="{e(s.get("title") or s["domain"])}">{e(s["domain"])} ↗</a>')
    if links:
        out.append('<p class="sources"><span>AI가 인용한 출처</span> ' + " · ".join(links[:6]) + '</p>')
    return "".join(out)


def ev_overall_line(t: dict, c: dict) -> str:
    o1 = (c.get("overall_check") or [{}])[0]
    name = o1.get("name", "")
    mentions = o1.get("mentions", 0) or 0
    firsts = o1.get("firsts", 0) or 0
    if mentions == 0:
        return (f'조건 없는 GenRank 종합 1위 <b>‘{e(name)}’</b> → 이 조건의 6곳 AI 답변에 <b>한 번도 나오지 않았습니다</b>.')
    if firsts:
        return (f'조건 없는 GenRank 종합 1위 <b>‘{e(name)}’</b> → 이 조건에서도 <b>{firsts}곳</b>이 1위로 꼽았습니다 '
                f'(6곳 중 {mentions}곳 언급).')
    return f'조건 없는 GenRank 종합 1위 <b>‘{e(name)}’</b> → 이 조건에서 6곳 중 <b>{mentions}곳</b>이 언급했지만 1위로 꼽은 AI는 없었습니다.'


def ev_day1(t: dict) -> str:
    rows = []
    for o in t["overall"][:3]:
        slug = o.get("slug") or ""
        nm = f'<a href="{e(genrank_e(slug))}">{e(o["name"])} ↗</a>' if slug else e(o["name"])
        rows.append(f'<li><span class="ev-rank">{o["rank"]}</span><span class="ev-name">{nm} <span class="ev-stat">GenRank 점수 {o["score"]:.1f}</span></span></li>')
    return f"""<div class="kday-ev">
  <p class="kday-ev-k">참고 증거 · GenRank.com이 6곳 AI에게 조건 없이 물었을 때의 종합 순위 · 측정 주 {e(WEEK)}</p>
  <ol class="ev-cands">{''.join(rows)}</ol>
  <p class="ev-overall">이번 주 53개 조건 질문 중 <b>{STATS['overall_absent']}개</b>에서 이 종합 1위가 6곳 AI 답변에 한 번도 나오지 않았습니다. 조건을 붙이면 ‘종합 1위’는 자주 사라집니다.</p>
  <p class="fine">이 값은 GenRank.com API v2 <code>/categories/{e(t['key'])}/rankings?language=ko</code> 응답에서 계산했습니다. · <a href="{e(genrank_c(t['key']))}">GenRank.com {e(t['name'])} 전체 순위 ↗</a> · <a href="{e(t['url'])}">주제 페이지 ↗</a></p>
</div>"""


def ev_day2(t: dict, p: dict, base: str = "") -> str:
    key = t["key"]
    ci = CITE[key][p["slug"]]
    return f"""<div class="kday-ev">
  <p class="kday-ev-k">참고 증거 · GenRank.com이 6곳 AI에게 이 질문을 실제로 물었습니다 · 측정 주 {e(WEEK)}</p>
  <p class="ev-q">“{e(p['text'])}” <a class="ev-inline" href="{e(genrank_q(p['slug']))}">GenRank.com 질문 페이지 ↗</a></p>
  {ev_cands_html(p, 3)}
  {ev_quote_sources(p)}
  <p class="ev-cite">AI 답변 인용 출처 <b>{ci['n_domains']}개 도메인</b> · 가장 많이 인용된 출처 <b>{e(ci['top_domain'])}</b> ({ci['top_count']}회) · <a href="{base}c/{e(p['slug'])}/">이 조건 관찰 시트 →</a></p>
  <p class="ev-overall">{ev_overall_line(t, p)}</p>
  <p class="fine">이 값은 GenRank.com API v2 <code>/questions/results?language=ko&amp;slugs={e(p['slug'])}</code> 응답의 <code>entities</code>·<code>citations</code>에서 계산했습니다. · <a href="{e(genrank_q(p['slug']))}">질문 원문 ↗</a> · <a href="{e(genrank_c(key))}">GenRank.com {e(t['name'])} 순위 ↗</a></p>
</div>"""


def ev_day3(t: dict, p: dict, alt: dict, base: str = "") -> str:
    key = t["key"]
    d = L.ab_diff(p, alt, PANEL_ORDER)
    ci = CITE[key][alt["slug"]]
    return f"""<div class="kday-ev">
  <p class="kday-ev-k">참고 증거 · 조건을 ‘{e(alt['label'])}’로 바꿔 물으면 — GenRank.com 6곳 AI 기록 · 측정 주 {e(WEEK)}</p>
  <p class="ev-q">“{e(alt['text'])}” <a class="ev-inline" href="{e(genrank_q(alt['slug']))}">GenRank.com 질문 페이지 ↗</a></p>
  {ev_cands_html(alt, 2)}
  <p class="ev-diff">Day 2 ‘{e(p['label'])}’ ↔ Day 3 ‘{e(alt['label'])}’: 6곳 중 <b>{d['flips']}곳</b>의 1위가 바뀝니다 · 함께 오른 후보 <b>{len(d['common'])}곳</b> · <a href="{ab_url(t, p, alt, base)}">두 질문 비교 노트 →</a></p>
  <p class="ev-cite">AI 답변 인용 출처 <b>{ci['n_domains']}개 도메인</b> · 가장 많이 인용된 출처 <b>{e(ci['top_domain'])}</b> ({ci['top_count']}회) · <a href="{base}c/{e(alt['slug'])}/">이 조건 관찰 시트 →</a></p>
  <p class="fine">이 값은 GenRank.com API v2 <code>/questions/results?language=ko&amp;slugs={e(alt['slug'])}</code> 응답에서 계산했습니다. · <a href="{e(genrank_q(alt['slug']))}">질문 원문 ↗</a></p>
</div>"""


def render_kit(t: dict, sel: list[dict], decide: date, base: str) -> str:
    """3일 실험 키트 (Day 1·2·3 질문 카드 + 참고 증거 + 기록칸 + 버튼)."""
    key = t["key"]
    if not sel:
        sel = preset_conditions(t, 0)
    p = sel[0]
    q1, q2, q3, alt = kit_questions(t, sel)
    kid = kit_id(t, sel, decide)
    d1, d2, d3 = decide - timedelta(days=3), decide - timedelta(days=2), decide - timedelta(days=1)
    labels = ", ".join(c["label"] for c in sel)
    kit_url = f"{SITE}kit/?topic={key}&c={','.join(c['slug'] for c in sel)}&d={decide.isoformat()}"
    days = [
        (1, d1, "그냥 물어보기",
         "먼저 조건 없이 물어 기준선을 받습니다. AI는 조건을 말하지 않으면 ‘평균의 답’을 합니다.",
         q1, ev_day1(t)),
        (2, d2, "조건 붙여 묻기",
         f"내가 말한 조건 ‘{labels}’을 붙여 봅니다. 같은 AI의 답이 Day 1과 어떻게 달라지는지 보세요.",
         q2, ev_day2(t, p, base)),
        (3, d3, "조건 하나 바꿔 묻기",
         f"Day 2의 ‘{p['label']}’ 대신 ‘{alt['label']}’로 조건 하나만 바꿔 물어봅니다.",
         q3, ev_day3(t, p, alt, base)),
    ]
    cards = []
    for no, dd, tag, why, q, ev in days:
        cards.append(f"""    <li class="kday" data-kday="{no}">
      <div class="kday-head">
        <span class="kday-no">Day {no}</span>
        <span class="kday-date">{d_ko(dd)} · D-{4 - no}</span>
        <span class="kday-mode">{e(tag)}</span>
      </div>
      <p class="kday-why">{e(why)}</p>
      <p class="kday-q"><span class="kday-qk">내 AI에게 이렇게 물어보세요</span>“{e(q)}”</p>
      <p class="kday-acts">
        <button type="button" class="btn small" data-copy-q="{e(q)}">질문 문장 복사</button>
        <label class="kday-check"><input type="checkbox" data-kit-check="{no}"> 물어봤어요</label>
      </p>
      {ev}
      <label class="kday-ans-k">내 AI가 한 답 — 추천받은 곳 이름과 이유 한 줄 <span class="fine">기록하면 GenRank 6곳 후보와 자동 대조</span></label>
      <textarea class="kday-ans" data-kit-answer="{no}" rows="2" placeholder="예) ChatGPT: ○○ 추천. △△ 이유. / Claude: …"></textarea>
      <p class="kday-match" data-kit-match="{no}"></p>
      <p class="kday-ans-row"><button type="button" class="btn small" data-kit-save="{no}">답 기록</button> <span class="kday-saved" data-kit-saved="{no}"></span></p>
    </li>""")
    return f"""<section class="kit" data-kit="1" data-kit-id="{e(kid)}" data-topic="{e(key)}" data-slugs="{e(','.join(c['slug'] for c in sel))}" data-date="{decide.isoformat()}" aria-label="3일 실험 키트">
  <header class="kit-head">
    <p class="kit-kicker">결정 전 3일 실험 키트 · {e(t['name'])} <a href="{e(genrank_c(key))}">GenRank.com {e(t['name'])} 순위 ↗</a></p>
    <h3 class="kit-h">{e(t['name'])} — ‘{e(p['label'])}’ 결정을 앞두고</h3>
    <p class="kit-dates"><span>Day 1 {d_ko(d1)} · D-3</span><span aria-hidden="true">→</span><span>Day 2 {d_ko(d2)} · D-2</span><span aria-hidden="true">→</span><span>Day 3 {d_ko(d3)} · D-1</span><span aria-hidden="true">→</span><span class="kit-dday">결정일 {d_ko(decide)}</span></p>
    <p class="kit-lead">3일 저녁 8시, AI에게 이 세 질문을 차례로 물어보세요. 각 카드의 참고 증거는 GenRank.com이 6곳 AI에게 실제로 물은 같은 조건 질문의 기록입니다. <span class="fine">측정 주 {e(WEEK)} · 질문 {e(labels)}</span></p>
  </header>
  <ol class="kit-days">
{chr(10).join(cards)}
  </ol>
  <div class="kit-final">
    <label class="kit-final-k">결정하는 날 적는 ‘내 최종 선택’</label>
    <input class="kit-choice" data-kit-choice type="text" placeholder="예) 모에 샹동 임페리얼 1병" autocomplete="off">
  </div>
  <p class="q-actions kit-actions">
    <button type="button" class="btn btn-primary" data-kit-ics>3일 일정 캘린더에 넣기 (.ics)</button>
    <button type="button" class="btn" data-kit-card>내 조건 결정 카드 PNG</button>
    <button type="button" class="btn" data-kit-share>공유 주소 복사</button>
    <span class="kit-progress">기록한 날 <b data-kit-progress>0</b>/3</span>
  </p>
  <p class="fine">이 키트의 체크·답·최종 선택은 이 기기의 브라우저(localStorage)에만 저장됩니다. 공유 주소: <span class="kit-url">{e(kit_url)}</span> · 출처: GenRank.com · 측정 주 {e(WEEK)}</p>
</section>"""


def build_kit_widget(t: dict, *, base: str, sel_slugs: list[str] | None = None, decide: date | None = None,
                     heading: str = "내 3일 실험 키트 만들기",
                     sub: str = "① 결정할 주제 ② 내 상황 조건 1~3개 ③ 결정하는 날을 고르면 Day 1·2·3 질문 카드와 참고 증거, 3일 일정(.ics), 결정 카드가 만들어집니다",
                     show_kit_link: bool = True) -> str:
    key = t["key"]
    if sel_slugs:
        sel = [c for c in t["conditions"] if c["slug"] in sel_slugs][:3]
    else:
        sel = preset_conditions(t, 0)
    if not sel:
        sel = preset_conditions(t, 0)
    sel_slugs = [c["slug"] for c in sel]
    decide = decide or DEFAULT_DECIDE
    tchips = "".join(
        f'<button type="button" class="tchip{" on" if x["key"] == key else ""}" data-kit-topic="{e(x["key"])}" aria-pressed="{"true" if x["key"] == key else "false"}">{e(x["name"])}</button>'
        for x in DATA["topics"])
    cchips = "".join(
        f'<button type="button" class="cchip{" on" if c["slug"] in sel_slugs else ""}" data-kit-cond="{e(c["slug"])}" aria-pressed="{"true" if c["slug"] in sel_slugs else "false"}">{e(c["label"])}</button>'
        for c in t["conditions"])
    kit_html = render_kit(t, sel, decide, base)
    kit_link = f'<a class="btn" href="{base}kit/">3일 키트 페이지 전체 보기 →</a>' if show_kit_link else ""
    return f"""<section class="kit-widget" data-kit-widget data-topic="{e(key)}" data-selected="{e(','.join(sel_slugs))}" data-date="{decide.isoformat()}" data-presets='{e(json.dumps([{"name": p["name"], "slugs": [c["slug"] for c in conds_by_labels(t, p["labels"])]} for p in PRESETS[key]], ensure_ascii=False))}' aria-label="3일 실험 키트 만들기">
  <h2 class="sec-title">{e(heading)}
    <span class="sel">{e(sub)}</span>
  </h2>
  <div class="kit-step">
    <p class="lab-k">1. 무엇을 정하나요? <span class="fine">(주제 · 옆의 ↗는 GenRank.com 주제 순위)</span></p>
    <div class="lab-topics" role="group" aria-label="주제 고르기">{tchips}</div>
    <p class="lab-k">2. 내 상황에 맞는 조건 <span class="fine">(1~3개 · Day 2 질문에 붙습니다)</span></p>
    <div class="lab-conds" data-kit-conds role="group" aria-label="조건 고르기">{cchips}</div>
    <div class="lab-free">
      <label class="lab-k" for="kitFree-{e(key)}">내 상황을 한 줄로 적어 보기 <span class="fine">(선택 · 측정된 조건 53개에서 가까운 것을 찾아 줍니다)</span></label>
      <div class="lab-free-row">
        <input id="kitFree-{e(key)}" class="lab-free-in" type="search" placeholder="예) 부모님 선물, 편의점, 첫 카드" autocomplete="off">
        <button type="button" class="btn small" data-kit-find>가까운 조건 찾기</button>
      </div>
      <p class="empty-note" data-kit-empty hidden></p>
    </div>
    <p class="lab-k">3. 언제까지 정하나요? <span class="fine">(이 날의 3일 전부터 Day 1·Day 2·Day 3 실험)</span></p>
    <div class="kit-date-row">
      <label class="kit-date-label" for="kitDate-{e(key)}">결정하는 날</label>
      <input id="kitDate-{e(key)}" class="kit-date-in" type="date" data-kit-date value="{decide.isoformat()}" min="{TODAY.isoformat()}">
    </div>
    <p class="q-actions lab-run-row"><button type="button" class="btn btn-primary" data-kit-run>3일 실험 키트 만들기</button>{kit_link}</p>
  </div>
  <div class="kit-out" data-kit-out aria-live="polite">{kit_html}</div>
</section>"""


# ── 홈 ────────────────────────────────────────────────────────────────
def build_findings() -> str:
    n_cond = STATS["conditions"]
    absent = STATS["overall_absent"]
    pct = round(absent / n_cond * 100)
    wine = TOPIC_BY_KEY["products-food-wine"]
    gift = next(c for c in wine["conditions"] if c["label"] == "부모님 선물")
    conv = next(c for c in wine["conditions"] if c["label"] == "편의점에서")
    intro = next(c for c in wine["conditions"] if c["label"] == "입문자")
    o1 = wine["overall"][0]["name"]
    cons6 = CONSENSUS6[0] if CONSENSUS6 else None
    ws = WS
    rs = RS
    same_pct = ws.get("same_pct", 0)
    change_pct = round(100 - same_pct)
    adj_same = ws.get("adjacent_same", 0)
    adj_diff = ws.get("adjacent_diff", 0)
    adj_n = adj_same + adj_diff
    stable = ws.get("stable4", 0)
    complete = ws.get("complete4", 0)
    bym = ws.get("by_model", {})
    bym_txt = " · ".join(f"{e(k)} {v['change_pct']}%" for k, v in sorted(bym.items(), key=lambda kv: kv[1]["change_pct"]))
    n_ans = rs.get("n_answers", 0)
    n_cit = rs.get("n_citations", 0)
    n_dom = rs.get("n_domains", 0)
    union_sum = rs.get("union_domains_sum", 0)
    common_q = rs.get("common_domain_questions", 0)
    naver_share = rs.get("naver_share", 0)
    nbm = rs.get("naver_by_model", {})
    nm = nbm.get("네이버 AI탭", {})
    nv0 = [k for k, v in nbm.items() if v.get("naver", 0) <= 1]
    nv0_txt = " · ".join(nv0[:3]) if nv0 else ""
    cancel = rs.get("cancel_refund_answers", 0)
    hours = rs.get("hours_answers", 0)
    price = rs.get("price_answers", 0)
    return f"""  <section class="section findings" id="findings" aria-label="이번 주 GenRank.com 데이터에서 찾은 사실">
    <h2 class="sec-title">이번 주 GenRank.com 데이터에서 찾은 사실
      <span class="sel">6곳 AI(Claude · GPT · Gemini · 구글 AI 개요 · 네이버 AI탭 · 네이버 AI 브리핑)에게 실제로 물은 조건 질문 {n_cond}개의 답 {n_ans}편을 세어 보면 이런 사실이 나옵니다 · 측정 주 {e(WEEK)}</span>
    </h2>
    <ol class="findings-list">
      <li>
        <p class="f-head"><span class="f-num">{change_pct}<small>%</small></span><span class="f-title">같은 질문, 같은 AI인데 그 다음 주에 1위가 바뀝니다</span></p>
        <p class="f-body">4주 기록({e(HIST_WEEKS[0])}~{e(WEEK)})에서 이번 주와 지난주에 모두 1위를 꼽은 <b>{adj_n}쌍</b> 가운데, 지난주와 같은 1위를 말한 건 <b>{adj_same}쌍({same_pct}%)</b>뿐입니다. 4주 내내 같은 1위를 지킨 (질문·AI)은 <b>{complete}쌍 중 {stable}쌍({ws.get('stable_pct', 0)}%)</b>. AI별 주간 변경률: {bym_txt}. 지난주→이번 주에 1위가 하나라도 바뀐 질문은 <b>{ws.get('questions_changed_last', 0)}개/{n_cond}개</b>입니다 — 그래서 ‘AI 1위’는 이번 주까지만 유효합니다. <a href="watch/">찜한 1위가 다음 주에도 1위인지 보기 →</a></p>
      </li>
      <li>
        <p class="f-head"><span class="f-num">{AVG_FLIPS}<small>/{AVG_PAIR_N}</small></span><span class="f-title">조건 하나를 바꾸면 6곳 중 평균 {AVG_FLIPS}곳의 1위가 바뀝니다</span></p>
        <p class="f-body">같은 주제 안의 조건 두 개를 견준 <b>{N_PAIRS}쌍</b>에서, 1위 후보를 꼽은 AI 6곳 중 평균 <b>{AVG_FLIPS}곳</b>의 1위가 다른 곳으로 바뀌었습니다. 와인 <a href="{e(ab_url(wine, gift, conv))}">‘부모님 선물’ ↔ ‘편의점에서’</a>는 6곳 모두 1위가 바뀌고 함께 오른 후보는 0곳이었습니다. 첫 화면 <a href="#sw">조건 스위치</a>에서 직접 넘겨 보세요.</p>
      </li>
      <li>
        <p class="f-head"><span class="f-num">{common_q}<small>개</small></span><span class="f-title">6곳 AI가 같은 질문에 함께 인용한 출처 도메인은 0개 (4주 내내)</span></p>
        <p class="f-body">이번 주 6곳의 답 {n_ans}편이 단 인용은 <b>{n_cit}건</b>·<b>{n_dom}개 도메인</b>이고 질문별로 합치면 <b>{union_sum}개 도메인</b>인데, 6곳 모두가 같이 인용한 도메인은 단 하나도 없습니다(4주 모두 0개). 가장 많이 인용된 곳은 <b>{e((rs.get('top_domains') or [['blog.naver.com', 0]])[0][0])}</b>({(rs.get('top_domains') or [['blog.naver.com', 0]])[0][1]}회)이고 인용의 <b>{naver_share}%</b>는 네이버 도메인입니다. 네이버 AI탭이 단 링크 {nm.get('citations', 0)}개 중 <b>{nm.get('naver', 0)}개({nm.get('share', 0)}%)</b>가 네이버 안이었으며 {e(nv0_txt)}는 네이버 링크가 0~1건이었습니다. <a href="how/">인용 출처를 세는 코드 보기 →</a></p>
      </li>
      <li>
        <p class="f-head"><span class="f-num">{cancel}<small>/{n_ans}편</small></span><span class="f-title">AI는 ‘취소·환불’을 말해 주지 않습니다</span></p>
        <p class="f-body">이번 주 {n_cond}개 질문에 대한 6곳의 답 <b>{n_ans}편</b> 가운데 ‘취소’나 ‘환불’을 한 번이라도 말한 답은 <b>{cancel}편</b>, ‘영업시간·휴무’를 말한 답도 <b>{hours}편</b>입니다. 금액(원)을 말한 답은 <b>{price}편({round(price / max(1, n_ans) * 100)}%)</b>뿐이고, 인용 출처를 하나도 달지 않은 답이 <b>{rs.get('no_citation_answers', 0)}편</b>입니다.</p>
      </li>
      <li>
        <p class="f-head"><span class="f-num">{len(CONSENSUS6)}<small>/{n_cond}</small></span><span class="f-title">6곳 AI가 같은 후보를 1위로 꼽은 조건은 딱 {len(CONSENSUS6)}개</span></p>
        <p class="f-body">{cons6[0]['name']} <a href="c/{e(cons6[1]['slug'])}/">‘{e(cons6[1]['label'])}’</a>를 빼면, 6곳 중 4곳 이상이 같은 후보를 1위로 꼽은 조건도 <b>{CONSENSUS4}개({round(CONSENSUS4 / n_cond * 100)}%)</b>뿐이고, 최다 1위 득표가 1곳뿐인 조건이 30개(57%)입니다. 6곳이 1위로 꼽은 후보 <b>{N_TOP_CANDS}곳</b> 중 <b>{N_TOP_ONCE}곳({round(N_TOP_ONCE / N_TOP_CANDS * 100)}%)</b>은 단 한 곳의 AI만 꼽았습니다(1위 {N_TOP_VOTES}표 중 {N_TOP_VOTES_UNIQUE}표).</p>
      </li>
      <li>
        <p class="f-head"><span class="f-num">{absent}<small>/{n_cond}</small></span><span class="f-title">조건을 붙이면 ‘종합 1위’가 사라졌습니다 ({pct}%)</span></p>
        <p class="f-body">조건 없이 물었을 때의 GenRank 종합 1위 ‘{e(o1)}’(와인)은 <a href="c/{e(conv['slug'])}/">‘편의점에서’</a>·<a href="c/{e(intro['slug'])}/">‘입문자’</a> 조건 질문에서는 6곳 AI 답변에 <b>한 번도</b> 나오지 않았습니다. {n_cond}개 조건 질문 중 <b>{absent}개</b>에서 종합 1위가 사라졌고, 1위 자리를 지킨 조건은 <b>{STATS['overall_first']}개({round(STATS['overall_first'] / n_cond * 100)}%)</b>뿐입니다(나머지 {n_cond - absent - STATS['overall_first']}개는 언급만).</p>
      </li>
    </ol>
  </section>"""



def build_kit_people() -> str:
    rows = []
    for name, tk, labels, who in KIT_PEOPLE:
        t = TOPIC_BY_KEY[tk]
        sel = conds_by_labels(t, labels)
        q1, q2, q3, alt = kit_questions(t, sel)
        p = sel[0]
        m = LAB[tk][p["slug"]]
        href = f"kit/?topic={tk}&c=" + ",".join(c["slug"] for c in sel)
        rows.append(
            f'<li><a class="person-row" href="{e(href)}">'
            f'<span class="person-name">{e(name)}</span>'
            f'<span class="person-who">{e(who)} · “{e(", ".join(labels))}”</span>'
            f'<span class="person-kit">Day 1 “{e(q1)}” → Day 2 “{e(q2)}” → Day 3 “{e(q3)}”</span>'
            f'<span class="person-note">GenRank 참고 증거 · ‘{e(p["label"])}’ 6곳 답변에서 최다 <b>{m["consensus_votes"]}곳</b>이 같은 1위 · ’{e(alt["label"])}’로 바꾸면 6곳 중 <b>{L.ab_diff(p, alt, PANEL_ORDER)["flips"]}곳</b>의 1위가 바뀜</span>'
            f'</a></li>')
    return ("  <section class=\"section\" aria-label=\"같은 주제, 세 사람의 3일 키트\">\n"
            "    <h2 class=\"sec-title\">같은 커피 주제, 세 사람의 3일 키트\n"
            "      <span class=\"sel\">같은 6곳 AI 기록이라도 내가 고른 조건에 따라 Day 2·Day 3 질문과 참고 증거가 이렇게 달라집니다 (행을 누르면 그 조합으로 키트가 열립니다)</span>\n"
            "    </h2>\n    <ul class=\"people-list\">\n      " + "\n      ".join(rows) + "\n    </ul>\n  </section>\n")


def build_home_preview() -> str:
    want = ["food-wine-best-wine-gift", "accommodations-best-family-resort-2", "dental-network-brands-affordable"]
    rows = []
    for t in DATA["topics"]:
        for c in t["conditions"]:
            if c["slug"] in want:
                top = c["candidates"][:2]
                cand_html = "".join(
                    (f'<a href="{e(genrank_e(x.get("slug") or ""))}">{e(x["name"])} ↗</a>' if x.get("slug") else e(x["name"]))
                    + (f' <span class="pv-n">{x["firsts"]}곳 1위 · {x["mentions"]}곳 언급</span>' if x["firsts"] else f' <span class="pv-n">{x["mentions"]}곳 언급</span>')
                    for x in top)
                m = LAB[t["key"]][c["slug"]]
                ci = CITE[t["key"]][c["slug"]]
                rows.append(
                    f'<li><span class="pv-q">“{e(c["text"])}” <a class="ev-inline" href="{e(genrank_q(c["slug"]))}">GenRank.com 질문 ↗</a></span>'
                    f'<span class="pv-cands">{cand_html}</span>'
                    f'<span class="pv-sens">측정 주 {e(WEEK)} · AI 답변 인용 출처 <b>{ci["n_domains"]}</b>개 도메인 · 6곳 중 최다 <b>{m["consensus_votes"]}</b>곳이 같은 후보를 1위로</span>'
                    f'<span class="pv-links"><a href="c/{e(c["slug"])}/">조건 관찰 시트 →</a> · <a href="kit/?topic={e(t["key"])}&c={e(c["slug"])}">이 질문을 Day 2로 하는 3일 키트 →</a></span></li>')
    if not rows:
        return ""
    return ('  <section class="preview" aria-label="참고 증거 데이터 미리 보기">\n'
            '    <h2 class="sec-title">참고 증거 데이터 미리 보기 <span class="sel">GenRank.com이 6곳 AI에게 실제로 물은 조건 질문과, 그 조건에서 꼽힌 후보 — 질문·후보 이름은 GenRank.com 페이지로 연결됩니다</span></h2>\n'
            '    <ul class="pv-list">\n      ' + "\n      ".join(rows) + '\n    </ul>\n  </section>\n')


# ── v8: 내 찜한 1위 (생존 도장) ────────────────────────────────────
WATCH_EXAMPLE = ("financial-creditcards-best-general-2", "하나 트래블로그")


def hist_first_counts(slug: str, name: str) -> list[int]:
    """4주 각 주에 그 후보를 1위로 꼽은 AI 수."""
    out = []
    for wk in HIST_WEEKS:
        wmap = (HIST_TOP.get(wk) or {}).get(slug) or {}
        out.append(sum(1 for v in wmap.values() if v == name))
    return out


def build_watch_section() -> str:
    ex_slug, ex_name = WATCH_EXAMPLE
    ex_seq = hist_first_counts(ex_slug, ex_name)
    ex_cond = COND_BY_SLUG[ex_slug][1]
    ex_topic = COND_BY_SLUG[ex_slug][0]
    seq_txt = " · ".join(str(x) for x in ex_seq)
    return f"""  <section class="section watch-home" id="watch" aria-label="내 1위 찜 — 생존 확인">
    <h2 class="sec-title">내 1위 찜 — 다음 주에도 1위인가?
      <span class="sel">조건 페이지에서 후보를 ‘찜’하면 4주 도장 줄이 붙고, 매주 일요일 9시 새 측정이 나올 때 다시 확인할 수 있습니다</span>
    </h2>
    <div class="watch-static" aria-label="찜 예시">
      <p class="w-ex-k">예 · {e(ex_topic['name'])} <a href="c/{e(ex_slug)}/">‘{e(ex_cond['label'])}’</a>의 이번 주 1위 후보</p>
      <p class="w-ex-n">{e(ex_name)}</p>
      <p class="w-ex-s">4주 1위 AI 수: <b>{e(seq_txt)}곳</b> (최신 {e(WEEK)}: {ex_seq[-1]}/6곳) — 4주 중 {sum(1 for x in ex_seq if x > 0)}주 1위 · 4주 내내 1위를 지킨 (질문·AI)은 {WS.get('stable4', 0)}/{WS.get('complete4', 0)}쌍뿐</p>
    </div>
    <div id="watchBox" data-watch-box></div>
    <p class="q-actions"><a class="btn" href="watch/">내 찜한 1위 전체 보기 →</a> <a class="btn" href="watch/#ics">일요일 9시 알림(.ics) →</a></p>
  </section>"""


def build_watch_page() -> str:
    t0 = TOPIC_BY_KEY["products-food-wine"]
    ex_slug, ex_name = WATCH_EXAMPLE
    ex_seq = hist_first_counts(ex_slug, ex_name)
    ex_cond = COND_BY_SLUG[ex_slug][1]
    ex_topic = COND_BY_SLUG[ex_slug][0]
    seq_txt = " · ".join(str(x) for x in ex_seq)
    ws = WS
    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <header class="hero">
    <p class="kicker">내 1위 찜 — 생존 확인</p>
    <h1 class="hero-h">찜한 1위, 다음 주에도 1위일까?</h1>
    <p class="lead">같은 질문, 같은 AI인데도 다음 주에 1위의 <b>{round(100 - ws.get('same_pct', 0))}%</b>가 바뀝니다(4주 기록). 조건 페이지에서 후보를 찜하면 이 기기에만 저장되고, 4주 도장 줄과 다음 확인일·주간 알림(.ics)이 붙습니다.</p>
  </header>

  <section class="block" aria-label="내 찜한 1위 목록">
    <h2 class="sec-title">내 찜한 1위 <span class="sel">이 기기의 localStorage에만 저장됩니다 — 서버로 보내지 않습니다</span></h2>
    <div id="watchList" data-watch-box></div>
    <div class="watch-static" aria-label="찜 예시">
      <p class="w-ex-k">예 · {e(ex_topic['name'])} <a href="../c/{e(ex_slug)}/">‘{e(ex_cond['label'])}’</a>의 1위 후보</p>
      <p class="w-ex-n">{e(ex_name)}</p>
      <p class="w-ex-s">4주 1위 AI 수: <b>{e(seq_txt)}곳</b> (최신 {e(WEEK)}: {ex_seq[-1]}/6곳)</p>
    </div>
  </section>

  <section class="block" id="ics" aria-label="주간 확인 알림 .ics">
    <h2 class="sec-title">매주 일요일 9시, 새 측정 확인 알림 (.ics)
      <span class="sel">GenRank.com 한국 인덱스는 매주 일요일 새 에디션이 나옵니다 — 일요일 9시(KST) 반복 일정을 캘린더에 넣습니다</span>
    </h2>
    <p class="sub">아래 예시 파일은 2026-12-27(일) 09:00 KST부터 2027-01-11까지 매주 반복되는 일정입니다. 내 찜 목록이 있으면 ‘내 알림 .ics 내려받기’를 누르세요 — 일정 메모에 찜한 후보와 확인 주소가 들어갑니다.</p>
    <p class="q-actions">
      <a class="btn" href="../assets/watch-weekly.ics" download="조건문-주간확인-예시.ics">예시 주간 알림 .ics 내려받기</a>
      <button type="button" class="btn btn-primary" data-watch-ics>내 찜 목록으로 .ics 내려받기</button>
    </p>
    <p class="fine">반복 규칙: <code>RRULE:FREQ=WEEKLY;BYDAY=SU;UNTIL=20270111T000000Z</code> · 15분 전 알림(VALARM) 포함 · 출처: GenRank.com 주간 에디션</p>
  </section>

  <section class="block" aria-label="주간 1위 변동">
    <h2 class="sec-title">이번 주 발견 — 1위는 일주일이면 바뀝니다
      <span class="sel">6곳 AI · 조건 질문 {ws.get('n_questions', 0)}개 · 4주({e(HIST_WEEKS[0])}~{e(WEEK)}) 기록에서</span>
    </h2>
    <ul class="howto-list">
      <li><b>주간 유지율 {(ws.get('same_pct', 0))}%</b> — 이번 주와 지난주에 모두 1위를 꼽은 {ws.get('adjacent_same', 0) + ws.get('adjacent_diff', 0)}쌍 중 같은 1위는 {ws.get('adjacent_same', 0)}쌍. 즉 {round(100 - ws.get('same_pct', 0))}%가 바뀝니다.</li>
      <li><b>4주 내내 1위 {ws.get('stable_pct', 0)}%</b> — 4주 모두 1위를 꼽은 (질문·AI) {ws.get('complete4', 0)}쌍 중 {ws.get('stable4', 0)}쌍만 같은 1위를 유지했습니다.</li>
      <li><b>지난주→이번 주에 1위가 바뀐 질문 {ws.get('questions_changed_last', 0)}/{ws.get('n_questions', 0)}개</b> · 6곳 모두 1위를 바꾼 질문도 {ws.get('questions_all_changed_last', 0)}개.</li>
      <li><b>AI별 주간 변경률</b> — {' · '.join(f"{e(k)} {v['change_pct']}%" for k, v in sorted(ws.get('by_model', {}).items(), key=lambda kv: kv[1]['change_pct']))}.</li>
    </ul>
    <p class="fine">4주 동안 1위 자리에 오른 서로 다른 후보는 <b>{ws.get('distinct_first_names', 0)}곳</b>. 모든 숫자는 GenRank.com API v2 <code>/questions/{{slug}}/results?week=</code>의 4주 응답에서 계산했습니다. <a href="../how/">호출 코드 보기 →</a></p>
  </section>

  <section class="block" aria-label="찜하는 방법">
    <h2 class="sec-title">찜하는 방법
      <span class="sel">조건 페이지의 후보 목록에서 ‘☆ 찜’을 누르면 이 목록에 쌓입니다</span>
    </h2>
    <ol class="howto-list">
      <li>홈의 <a href="../#sw">조건 스위치</a>에서 조건을 고르고 ‘관찰 시트’로 갑니다.</li>
      <li>후보 옆의 <b>☆ 찜</b>을 누릅니다 — 이 기기에만 저장됩니다.</li>
      <li>매주 일요일 9시 새 측정이 나오면 이 페이지에서 ‘아직 1위인지’를 확인하고, 필요하면 <b>내 찜 목록으로 .ics 내려받기</b>로 알림을 받습니다.</li>
    </ol>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 주간 기록 {e(HIST_WEEKS[0])}~{e(WEEK)}</p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebPage", "name": "내 1위 찜 — 생존 확인",
                         "url": f"{SITE}watch/", "inLanguage": "ko",
                         "description": "GenRank.com 4주 주간 기록으로 1위 유지율을 보여 주고, 찜한 1위 후보의 주간 생존을 확인하는 페이지."}, ensure_ascii=False)
    return layout(title="내 1위 찜 — 다음 주에도 1위일까? | 조건문", desc="같은 질문, 같은 AI인데 다음 주에 1위의 64%가 바뀝니다. 조건 페이지에서 후보를 찜하면 4주 도장 줄과 주간 알림(.ics)이 붙습니다. GenRank.com 4주 기록 기반.", canonical=f"{SITE}watch/", base="../", content=content, nav="watch", jsonld=jsonld)


def build_home(topics) -> str:
    t0 = TOPIC_BY_KEY["products-food-wine"]
    widget = build_switch_widget(t0, base="./", heading="조건 스위치")
    rows = []
    for i, t in enumerate(topics, 1):
        conds = " · ".join(c["label"] for c in t["conditions"])
        a, b = switch_pair_for(t)
        fl, nc = switch_counts(t, a, b)
        rows.append(f"""      <li class="topic-li">
        <a class="topic-row" href="t/{e(t['key'])}/">
          <span class="topic-idx" aria-hidden="true">{i:02d}</span>
          <span class="topic-main"><span class="topic-name">{e(t['name'])}</span><span class="topic-hook">{e(t.get('hook',''))}</span></span>
          <span class="topic-conds">{e(conds)}</span>
          <span class="topic-more">조건 질문 {len(t['conditions'])}개 · 스위치 {fl}/{nc}곳 1위 바뀜 →</span>
        </a>
        <p class="topic-links"><a href="c/{e(a['slug'])}/">‘{e(a['label'])}’ 관찰 시트 →</a> · <a href="{e(t['url'])}">GenRank.com {e(t['name'])} 순위 ↗</a></p>
      </li>""")

    ex_alts0 = [c for c in t0["conditions"] if c["label"] in ("화이트", "레드", "입문자")]
    ex_alt_links0 = " · ".join(f'<a href="c/{e(c["slug"])}/">{e(c["label"])}</a>' for c in ex_alts0)
    content = f"""<div class="wrap page">
  <section class="hero">
    <p class="kicker">조건문 — 조건 스위치 · GenRank.com 개발 트랙 0218</p>
    <h1>조건 한 칸 넘기면,<br>AI 1위가 바뀝니다<span class="accent">.</span></h1>
    <p class="lead">6곳 AI가 53개 조건 질문에 답한 <strong>4주 기록</strong>. 조건을 바꾸면 6곳 중 평균 <strong>5.65곳</strong>의 1위가 바뀌고, 같은 AI도 다음 주에 1위의 <strong>{round(100 - WS.get('same_pct', 0))}%</strong>를 바꿉니다.</p>
    <p class="q-actions hero-acts"><a class="btn btn-primary" href="#sw">조건 스위치 넘겨 보기</a> <a class="btn" href="#watch">내 1위 찜하기</a></p>
  </section>

  <div id="sw" class="home-widget">{widget}</div>

{build_findings()}

{build_watch_section()}

  <section class="block" aria-label="측정되지 않은 조건 입력 안내">
    <h2 class="sec-title">측정되지 않은 조건을 입력하면 이렇게 안내합니다
      <span class="sel">GenRank.com이 이번 주에 물어본 조건이 아닌 상황을 적으면 — 빈 화면을 두지 않고 가까운 대안 조건을 건넵니다</span>
    </h2>
    <div class="empty-note show" role="status">
      <b>‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다.</b>
      이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 스위치로 넘겨 보세요: {ex_alt_links0}
    </div>
    <p class="fine">조건 스위치의 조건 고르기에서 측정되지 않은 조건을 찾으면 같은 안내가 나타나고, 가까운 조건으로 바꿉니다. 조건이 같은 쪽을 고르면 “왼쪽과 오른쪽 조건이 같습니다 — 다른 조건을 고르세요.”라고 안내합니다. (<code>assets/switch.js</code> 빈 결과 안내, <code>tests/test_data.py</code> 확인)</p>
  </section>

  <section class="section" aria-label="3일 실험 키트로 이어 가기">
    <h2 class="sec-title">조건을 넘겨 본 다음 — 3일 실험 키트
      <span class="sel">스위치로 ‘이 조건이면 1위가 바뀐다’를 확인했으면, 3일 동안 내 AI에게 차례로 물어 기록합니다</span>
    </h2>
    <p class="sub"><a class="btn" href="kit/">3일 실험 키트 만들기 →</a> <span class="fine">Day 1 그냥 묻기 → Day 2 조건 붙여 묻기 → Day 3 조건 하나 바꿔 묻기 · .ics 일정 · 결정 카드 PNG · 공유 주소</span></p>
  </section>

{build_home_preview()}
  <section class="section">
    <h2 class="sec-title">주제별 조건 스위치</h2>
    <ol class="topic-list">
{''.join(rows)}
    </ol>
  </section>

  <section class="howto" aria-label="만든 사람의 관점">
    <h2>만든 사람의 관점 — 조건문 연구 노트</h2>
    <ol>
      <li>AI는 <strong>조건을 말하지 않으면 ‘평균의 답’</strong>을 하고, 조건을 말하면 <strong>‘각자의 답’</strong>을 합니다. 그래서 질문 카드보다 먼저, 조건을 한 칸 넘기면 6곳의 1위가 실제로 바뀌는 <strong>조건 스위치</strong>를 첫 화면에 두었습니다.</li>
      <li>같은 질문을 같은 AI에게 <strong>다음 주에 다시</strong> 하면 1위의 {round(100 - WS.get('same_pct', 0))}%가 바뀝니다(4주 기록). 그래서 ‘AI 1위’는 이번 주까지만 유효하고, <strong>찜한 1위</strong>는 매주 일요일 9시에 다시 확인해야 합니다.</li>
      <li>53개 조건 질문 318개 답변 중 <strong>‘취소·환불’을 말한 답은 {RS.get('cancel_refund_answers', 0)}편</strong>, 6곳이 <strong>같이 인용한 출처 도메인은 0개</strong>였습니다. ‘검색 1위’와 ‘AI의 답’은 다르고, 조건을 붙이면 더 달라집니다.</li>
    </ol>
    <p class="fine"><a href="how/">호출 코드와 계산식 · API 응답으로 이 화면을 만드는 방법 보기 →</a></p>
  </section>

  <p class="fine home-fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 이 화면의 숫자는 모두 GenRank.com API v2 응답에서 계산했습니다.</p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "조건문 — 조건 스위치",
                         "url": SITE,
                         "description": "조건 한 칸을 넘기면 6곳 AI의 1위가 바뀐다는 것을 보여 주는 조건 스위치와, 4주 주간 1위 기록·찜한 1위 생존 확인·3일 실험 키트. GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 53개의 답으로 계산합니다.",
                         "inLanguage": "ko"}, ensure_ascii=False)
    return layout(
        jsonld=jsonld,
        title="조건문 — 조건 스위치 | 조건 한 칸 넘기면 AI 1위가 바뀝니다",
        desc="조건 하나를 바꾸면 6곳 AI 중 평균 5.65곳의 1위가 바뀌고, 같은 AI도 다음 주에 1위의 64%를 바꿉니다. 첫 화면 조건 스위치로 6곳 AI의 1위 변화를 넘겨 보고, 찜한 1위의 4주 생존 도장과 일요일 9시 알림(.ics)을 받으세요. GenRank.com API v2 응답 기반.",
        canonical=SITE, base="./", content=content, nav="home")



# ── 3일 키트 페이지 (/kit/) ────────────────────────────────────────────
def build_kit_page() -> str:
    t0 = TOPIC_BY_KEY["products-food-wine"]
    widget = build_kit_widget(t0, base="../", heading="내 3일 실험 키트 만들기",
                              sub="① 결정할 주제 ② 내 상황 조건 1~3개 ③ 결정하는 날을 고르면 Day 1·2·3 질문 카드와 참고 증거, 3일 일정(.ics), 결정 카드가 만들어집니다",
                              show_kit_link=False)
    ex_alts = [c for c in t0["conditions"] if c["label"] in ("화이트", "레드", "입문자")]
    ex_alt_links = " · ".join(f'<a href="../c/{e(c["slug"])}/">{e(c["label"])}</a>' for c in ex_alts)
    topic_links = " · ".join(f'<a href="{e(t["key"])}/">{e(t["name"])}</a>' for t in DATA["topics"])
    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <header class="hero">
    <p class="kicker">3일 실험 키트</p>
    <h1 class="hero-h">결정 전 3일, AI에게 이렇게 물어보세요.</h1>
    <p class="lead">결정할 주제와 내 상황 조건 1~3개, 결정하는 날을 고르면 <strong>Day 1 · Day 2 · Day 3 질문 카드</strong>가 만들어집니다. 카드마다 질문 복사 버튼, 체크박스, 내 AI 답 기록칸이 있고, GenRank.com이 6곳 AI에게 실제로 물은 같은 질문의 후보 · 인용문 · 인용 출처가 참고 증거로 붙습니다. 3일 일정(.ics)과 마지막 날 ‘내 조건 결정 카드’(PNG)도 함께 뽑습니다.</p>
    <p class="hero-note fine">측정 주 {e(WEEK)} · 조건 질문 {won(STATS['conditions'])}개 · 주제 {won(STATS['topics'])}개 · 주제별 예시 키트: {topic_links}</p>
  </header>

{widget}

  <section class="block" aria-label="측정되지 않은 조건 입력 안내">
    <h2 class="sec-title">측정되지 않은 조건을 입력하면 이렇게 안내합니다
      <span class="sel">GenRank.com이 이번 주에 물어본 조건이 아닌 상황을 적었을 때 — 빈 화면을 두지 않고 가까운 대안 조건을 건넵니다</span>
    </h2>
    <div class="empty-note show" role="status">
      <b>‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다.</b>
      이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: {ex_alt_links}
    </div>
    <p class="fine">키트 입력칸에 ‘비건 와인’처럼 측정되지 않은 상황을 넣으면 같은 안내가 화면에 나타나고, 위 3개 조건 중 누르면 그 조건으로 키트를 다시 만듭니다. 조건을 하나도 고르지 않고 누르면 “조건을 하나 이상 골라 주세요.”라고 안내합니다. (<code>tests/test_data.py</code>와 <code>assets/kit.js</code>의 ‘가까운 조건 찾기’·빈 결과 안내 처리에서 확인)</p>
  </section>

  <section class="block" aria-label="3일 일정 .ics">
    <h2 class="sec-title">3일 일정에 넣기 (.ics)
      <span class="sel">‘3일 일정 캘린더에 넣기(.ics)’를 누르면 Day 1·Day 2·Day 3 저녁 8시(KST) 일정 3개가 내 캘린더 앱에 잡힙니다</span>
    </h2>
    <p class="sub">일정 메모에 그날의 질문 문장, GenRank.com 질문 링크, 조건 관찰 시트 주소, 이 키트의 공유 주소가 함께 들어갑니다. 아래는 와인 ‘부모님 선물’ 키트의 예시 파일입니다.</p>
    <p class="q-actions"><a class="btn" href="../assets/example-kit.ics" download="조건문-3일키트-예시.ics">예시 3일 일정 .ics 내려받기</a></p>
  </section>

  <section class="block" aria-label="기록과 결정 카드">
    <h2 class="sec-title">기록은 이 기기에만, 결정 카드는 PNG로
      <span class="sel">체크·내 AI 답·최종 선택은 브라우저 localStorage에만 저장되고, 마지막 날 ‘내 조건 결정 카드’(1080×1350 PNG)로 저장합니다</span>
    </h2>
    <ul class="howto-list">
      <li><b>기록</b> — 각 날 카드의 ‘물어봤어요’ 체크와 ‘내 AI가 한 답’ 기록칸. 진행은 ‘기록한 날 N/3’으로 표시됩니다.</li>
      <li><b>결정 카드 PNG</b> — 주제·결정일·내가 말한 조건·Day 1·2·3 내 AI 답·최종 선택·GenRank 참고 증거·측정 주를 1080×1350 카드로 저장합니다.</li>
      <li><b>공유 주소</b> — <code>/kit/?topic=…&amp;c=…&amp;d=YYYY-MM-DD</code>를 복사해 다른 기기에서도 같은 키트를 열 수 있습니다(기록은 기기에 저장).</li>
      <li><b>모아 보기</b> — <a href="../notes/">내 실험 일지</a>에서 이 기기에 기록한 키트를 모두 볼 수 있습니다.</li>
    </ul>
  </section>

  <section class="block" aria-label="증거 자료">
    <h2 class="sec-title">참고 증거 더 보기</h2>
    <p class="sub">GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {STATS['conditions']}개의 기록을 조건별로 모두 열어 두었습니다.</p>
    <p class="q-actions"><a class="btn" href="../lab/">증거 자료(조건 실험 기록) 전체 →</a> <a class="btn" href="../how/">호출 코드와 계산식 →</a> <a class="btn" href="../notes/">내 실험 일지 →</a></p>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 모든 지표는 API v2 응답에서 계산했습니다.</p>
</div>"""
    return layout(
        title="3일 실험 키트 — 결정 전 3일, AI에게 이렇게 물어보세요 | 조건문",
        desc="결정할 주제·내 상황 조건 1~3개·결정하는 날을 고르면 Day 1(그냥 묻기)·Day 2(조건 붙여 묻기)·Day 3(조건 하나 바꿔 묻기) 질문 카드와 GenRank.com 참고 증거, 3일 일정(.ics), 내 조건 결정 카드(PNG)를 만들어 주는 3일 실험 키트. 출처: GenRank.com",
        canonical=f"{SITE}kit/", base="../", content=content, nav="kit")


def build_kit_topic(t: dict) -> str:
    """주제별 3일 키트 예시 페이지 (/kit/{주제}/)."""
    widget = build_kit_widget(t, base="../../", sel_slugs=[c["slug"] for c in preset_conditions(t, 0)],
                              heading=f"{t['name']} — 3일 실험 키트",
                              sub="이 주제의 조건을 1~3개 고르거나 다른 주제로 바꿔 나만의 키트를 만들어 보세요",
                              show_kit_link=False)
    backup = TOPIC_BY_KEY["products-food-wine"]
    other = " · ".join(f'<a href="../{e(x["key"])}/">{e(x["name"])}</a>' for x in DATA["topics"] if x["key"] != t["key"])
    kit_html = render_kit(t, preset_conditions(t, 0), DEFAULT_DECIDE, "../../")
    content = f"""<div class="wrap page">
  <a class="back" href="../../kit/">← 3일 키트</a>
  <header class="hero">
    <p class="kicker">3일 실험 키트 예시 · {e(t['name'])}</p>
    <h1 class="hero-h">{e(t['name'])} — 결정 전 3일</h1>
    <p class="lead">{e(t.get('hook', ''))}. 아래는 ‘{e(PRESETS[t['key']][0]['name'])}’ 상황의 3일 키트 예시입니다. 조건을 바꾸면 Day 2·Day 3 질문과 참고 증거가 바로 바뀝니다.</p>
    <p class="hero-note fine">GenRank.com {e(t['name'])} 순위 ↗: <a href="{e(t['url'])}">{e(t['url'])}</a></p>
  </header>

{widget}

  <section class="block" aria-label="다른 주제">
    <h2 class="sec-title">다른 주제의 3일 키트</h2>
    <p class="sub">{other} · <a href="../../">주제 전체 →</a></p>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 이 페이지의 예시 키트는 정적 HTML에 그대로 들어 있습니다(JavaScript 없이도 읽힘).</p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{t['name']} — 결정 전 3일 실험 키트",
                         "url": f"{SITE}kit/{t['key']}/",
                         "isPartOf": {"@type": "WebSite", "name": "조건문 — 결정 전 3일 실험 키트", "url": SITE}}, ensure_ascii=False)
    return layout(
        title=f"{t['name']} — 결정 전 3일 실험 키트 예시 | 조건문",
        desc=f"{t['name']} 결정을 앞두고 AI에게 차례로 물어볼 3일 질문 카드 예시. Day 1 그냥 묻기, Day 2 조건 붙여 묻기, Day 3 조건 하나 바꿔 묻기와 GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(t['conditions'])}개의 참고 증거. 출처: GenRank.com",
        canonical=f"{SITE}kit/{t['key']}/", base="../../", content=content, nav="kit",
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 주제 페이지 (/t/{주제}/) ────────────────────────────────────────────
def build_topic(t: dict) -> str:
    key = t["key"]
    overall = "".join(
        f'<li><span class="r">{o["rank"]}</span><a class="n" href="{e(genrank_e(o.get("slug") or ""))}">{e(o["name"])} ↗</a><span class="s">{o["score"]:.1f}</span></li>'
        for o in t["overall"][:3])
    conds = []
    for c in t["conditions"]:
        m = LAB[key][c["slug"]]
        ci = CITE[key][c["slug"]]
        top = c["candidates"][0] if c["candidates"] else None
        top_html = (f'GenRank 6곳 AI 최다 후보 <a href="{e(genrank_e(top.get("slug") or ""))}"><b>{e(top["name"])} ↗</b></a>'
                    + (f' <span class="first">{top["firsts"]}곳 1위</span>' if top["firsts"] else "")) if top else "후보 없음"
        vanish = "종합 1위 증발" if m["overall1_vanish"] else f'종합 1위 생존({m["overall1_mentions"]}곳 언급)'
        conds.append(f"""      <li><a class="cond-row" href="../../c/{e(c['slug'])}/">
        <span class="cond-label">{e(c['label'])}</span>
        <span class="cond-sens"><b>{m['score']}</b><em class="rep-tier {TIER_CLASS.get(m['tier'], '')}">{e(m['tier'])}</em></span>
        <span class="cond-text">“{e(c['text'])}” <span class="ev-inline"><a href="{e(genrank_q(c['slug']))}">GenRank.com 질문 ↗</a></span></span>
        <span class="cond-go" aria-hidden="true">→</span>
        <span class="cond-top">{top_html} · 인용 출처 {ci['n_domains']}개 도메인 · {e(vanish)}</span>
      </a></li>""")
    pairs = []
    for a, b in L.all_pairs(t):
        d = L.ab_diff(a, b, PANEL_ORDER)
        pairs.append((d["flips"], len(d["common"]), a, b, d))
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
    widget = build_switch_widget(t, base="../../", heading=f"{t['name']} — 조건 스위치")

    content = f"""<div class="wrap page">
  <a class="back" href="../../">← 주제 전체</a>
  <header class="topic-head">
    <h1>{e(t['name'])} <a class="h-link" href="{e(t['url'])}">GenRank.com 순위 ↗</a></h1>
    <p class="hook">{e(t.get('hook',''))}</p>
  </header>

  <section class="overall-box" aria-label="조건 없이 물었을 때의 종합 순위">
    <p class="overall-label">Day 1 ‘그냥 물어보기’의 참고 증거 — 조건 없이 물으면 GenRank 종합 순위</p>
    <ol class="overall-list">{overall}</ol>
    <p class="fine">이 카테고리의 모든 질문 답변을 모아 GenRank.com이 매긴 주간 순위({e(t.get('overall_week') or WEEK)} 주차). 조건 하나를 말하는 순간 이 순위는 달라집니다. · <a href="{e(t['url'])}">GenRank.com {e(t['name'])} 전체 순위 ↗</a></p>
  </section>

  <div class="topic-widget">{widget}</div>

  <section class="section">
    <h2 class="sec-title">이 주제의 조건 질문 {len(t['conditions'])}개 — Day 2·Day 3 카드에 쓰이는 질문
      <span class="sel">GenRank.com이 6곳 AI에게 실제로 물은 질문 원문과 그 답의 요약 — 조건을 누르면 관찰 시트로 갑니다</span>
    </h2>
    <ol class="cond-list">
{chr(10).join(conds)}
    </ol>
  </section>

  <section class="block" aria-label="조건 하나를 바꿔 물은 기록">
    <h2 class="sec-title">조건 하나를 바꿔 물은 기록 — 두 질문 비교 노트
      <span class="sel">Day 3 ‘조건 하나 바꿔 묻기’에서 어떤 조건을 고를지 참고하세요 — 같은 주제에서 조건 하나만 바꿨을 때 6곳 AI의 1위가 어떻게 바뀌는지 · 이 주제 {len(pairs)}가지</span>
    </h2>
    <ul class="ab-list">{feat_html}</ul>
    <details class="ab-all"><summary>전체 비교 노트 {len(pairs)}가지 보기</summary><ul>{all_html}</ul></details>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 이 화면의 숫자는 API v2 응답에서 계산했습니다. <a href="../../how/">호출 코드와 계산식 보기 →</a> · <a href="../../kit/{e(key)}/">‘{e(t['name'])}’ 3일 키트 예시</a></p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{t['name']} — 결정 전 3일 실험 키트",
                         "url": f"{SITE}t/{t['key']}/",
                         "isPartOf": {"@type": "WebSite", "name": "조건문 — 결정 전 3일 실험 키트", "url": SITE}}, ensure_ascii=False)
    return layout(
        title=f"{t['name']} — 3일 실험 키트와 조건 질문 {len(t['conditions'])}개 | 조건문",
        desc=f"{t['name']} 결정을 앞두고 AI에게 물어볼 3일 키트와, GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(t['conditions'])}개. 조건마다 질문 원문·최다 후보·인용 출처·조건 없는 종합 1위의 생존 여부. 출처: GenRank.com",
        canonical=f"{SITE}t/{t['key']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 조건 (관찰 시트) ─────────────────────────────────────────────────
def build_condition(t, c):
    key = t["key"]
    m = LAB[key][c["slug"]]
    ci = CITE[key][c["slug"]]
    chips = "".join(
        f'<a class="chip" href="../{e(o["slug"])}/"{" aria-current=\"true\"" if o["slug"] == c["slug"] else ""}>{e(o["label"])}</a>'
        for o in t["conditions"])

    ai_rows = []
    for model in PANEL_ORDER:
        pick = m["model_top"].get(model)
        ai_rows.append(
            f'<li class="{"pick" if pick else "nopick"}"><span class="ai"><i style="background:{e(PANEL.get(model, "#6f665b"))}"></i>{e(model)}</span>'
            f'<span class="aipick">{e(pick) if pick else "이 조건의 상위 후보 중 1위로 꼽은 곳 없음"}</span></li>')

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
        brand_link = f'<a class="cand-link" href="{e(genrank_e(cd.get("slug") or ""))}">GenRank.com의 {e(cd["name"])} 페이지 ↗</a>'
        watch_btn = f'<button type="button" class="btn small watch-btn" data-watch="{e(c["slug"])}" data-watch-name="{e(cd["name"])}" aria-pressed="false">☆ 찜</button>'
        stats = (f'6곳 중 <b>{cd["mentions"]}</b>곳 언급 · '
                 + (f'<span class="hl"><b>{cd["firsts"]}</b>곳이 1위로</span>' if cd["firsts"] else '1위로 꼽힌 AI 없음')
                 + f' · 평균 <b>{cd["avg_rank"]}</b>위{extra}')
        cands.append(f"""      <li class="cand">
        <div class="cand-head"><span class="cand-rank" aria-label="{i}순위">{i}</span><h3 class="cand-name">{e(cd['name'])}</h3></div>
        <p class="cand-stats">{stats}</p>
        <p class="cand-models" aria-label="꼽은 AI와 순위">{mchips}</p>
        {quote}
        {srcs}
        <p class="cand-linkrow">{brand_link} {watch_btn}</p>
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
        pretty = f'<a href="{e(genrank_e(slug))}">{e(o["name"])} ↗</a>' if slug else e(o["name"])
        gone.append(f'<div class="gone"><dt>종합 {o["rank"]}위</dt><dd class="gone-name">{pretty}</dd><dd class="gone-status {cls}">{status}</dd></div>')

    top3 = c["candidates"][:3]
    summary = f'[조건문] “{c["text"]}”\n6곳 AI가 이 조건에서 꼽은 후보\n' + "\n".join(
        f'{i}. {cd["name"]} — 6곳 중 {cd["mentions"]}곳 언급, {cd["firsts"]}곳이 1위로' for i, cd in enumerate(top3, 1)) \
        + f'\n조건 민감도 {m["score"]}/100 ({m["tier"]})\n출처: GenRank.com ({WEEK} 주) · {t["name"]} 조건'

    if m["overall1_vanish"]:
        o1_status = f'종합 1위 <b>{e(m["overall1_name"])}</b> — 이 조건의 6곳 답변에 <b>한 번도 안 나옴</b> (증발)'
    else:
        o1_status = f'종합 1위 <b>{e(m["overall1_name"])}</b> — 이 조건에서 <b>{m["overall1_mentions"]}곳 언급</b> (생존)'
    rx = (f"이 조건은 ‘{m['tier']}’ 등급입니다. " + (
        "6곳 AI의 1위가 거의 다 갈리니, 이 질문을 AI 두 곳 이상에 똑같이 물어 겹치는 후보를 고르세요." if m["tier"] in ("폭풍", "갈림")
        else "AI가 비교적 비슷하게 답합니다. 다른 조건을 하나 붙이면 답이 갈리는지 비교 노트로 확인해 보세요."))
    dom_list = " · ".join(f'<a href="{e(x["url"])}" target="_blank" rel="noopener nofollow">{e(x["domain"])}</a> {x["count"]}회' for x in ci["domains"]) if ci["domains"] else "없음"

    content = f"""<div class="wrap page">
  <a class="back" href="../../t/{e(t['key'])}/">← {e(t['name'])}</a>
  <nav class="chip-row" aria-label="이 주제의 다른 조건">{chips}</nav>

  <article class="q">
    <p class="q-label">이렇게 물었습니다 · GenRank.com 조건 질문</p>
    <h1 class="q-text">“{e(c['text'])}”</h1>
    <p class="q-meta">GenRank.com · 6곳 AI에 같은 질문 · {e(c.get('week_start') or WEEK)} 주 측정 · <a href="{e(genrank_q(c['slug']))}">GenRank.com의 이 질문 페이지 ↗</a> · <a href="{e(genrank_c(key))}">GenRank.com {e(t['name'])} 순위 ↗</a></p>
    <p class="q-actions"><button type="button" class="btn btn-primary" data-copy-q="{e(c['text'])}">질문 문장 복사</button> <button type="button" class="btn" data-copy-summary="{e(summary)}">결과 요약 복사</button> <button type="button" class="btn" data-ics="{e(key)}:{e(c['slug'])}">실험 일정(.ics)</button> <button type="button" class="btn" data-card="{e(c['slug'])}">조건 카드 PNG 저장</button></p>
    <p class="q-actions"><a class="btn" href="../../kit/?topic={e(key)}&c={e(c['slug'])}">이 질문을 Day 2로 하는 ‘3일 실험 키트’ 만들기 →</a> <a class="btn" href="../../watch/">내 1위 찜 확인 →</a></p>
  </article>

  <section class="sens" aria-label="이 조건의 민감도">
    <p class="rep-kicker">조건 민감도 관찰 시트</p>
    <p class="rep-score"><span class="rep-num">{m['score']}</span><span class="rep-of">/100</span><span class="rep-tier {TIER_CLASS.get(m['tier'], '')}">{e(m['tier'])}</span></p>
    <p class="rep-desc">{tier_desc_html(m['tier'])}</p>
    <dl class="sens-facts">
      <div><dt>AI 1위 갈림</dt><dd>6곳 중 <b>{m['consensus_votes']}곳</b>만 같은 후보를 1위로 · 서로 다른 1위 후보 <b>{m['distinct_top']}곳</b> (1위 후보를 꼽은 AI {m['n_voters']}곳)</dd></div>
      <div><dt>종합 1위</dt><dd>{o1_status}</dd></div>
      <div><dt>인용 출처</dt><dd>AI 답변 인용 출처 <b>{ci['n_domains']}개 도메인</b> (후보 {ci['n_with']}곳이 출처를 달았습니다) · 가장 많이 인용된 출처 <b>{e(ci['top_domain'])}</b> ({ci['top_count']}회)</dd></div>
      <div><dt>처방</dt><dd>{rx}</dd></div>
    </dl>
    <p class="fine">인용 출처 상위: {dom_list} — GenRank.com API v2 <code>/questions/results</code> 응답의 <code>citations</code>에서 셌습니다.</p>
    <div class="sens-ab">
      <p class="sens-ab-k">조건 하나만 바꿔 본 비교 노트</p>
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
      <span class="sel">‘1위로’는 답변에서 가장 높게 꼽은 AI 수, ‘언급’은 이름을 올린 AI 수 · 후보 이름은 GenRank.com 브랜드 페이지로 연결됩니다</span>
    </h2>
    <ol class="cand-list">
{chr(10).join(cands) if cands else '<li class="cand"><p class="cand-stats">이 조건에서 추출된 후보가 없습니다. GenRank.com의 이 질문 페이지에서 원문을 확인해 주세요.</p></li>'}
    </ol>
    <p class="fine">후보·인용문·출처는 모두 {e(c.get('week_start') or WEEK)} 주 GenRank.com API 응답에서 계산했습니다. 인용문은 AI가 실제로 쓴 문장 가운데 후보 이름이 나온 부분을 그대로 잘라낸 것입니다. · <a href="{e(genrank_c(key))}">GenRank.com {e(t['name'])} 전체 순위 보기 ↗</a></p>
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
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "ItemList", "name": f"“{c['text']}” — 6곳 AI가 이 조건에서 꼽은 후보",
        "url": f"{SITE}c/{c['slug']}/",
        "itemListElement": [{"@type": "ListItem", "position": i, "name": cd["name"]} for i, cd in enumerate(c["candidates"], 1)],
    }, ensure_ascii=False)
    return layout(
        title=f"“{c['text']}” — {t['name']} 조건 민감도 {m['score']} ({m['tier']}) | 조건문",
        desc=f"{c['text']} — GenRank.com이 6곳 AI에게 물은 조건 질문. 조건 민감도 {m['score']}/100 ({m['tier']}). 6곳 AI가 각각 1위로 꼽은 후보, 실제 답변 문장과 인용 출처 {ci['n_domains']}개 도메인, 조건 없이 물었을 때의 종합 1위가 어디로 갔는지. 출처: GenRank.com",
        canonical=f"{SITE}c/{c['slug']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 두 질문 비교 노트 페이지 (/ab/{주제}/{A}--vs--{B}/) ─────────────────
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
            f'<li><a href="{e(genrank_e(cd.get("slug") or ""))}">{e(cd["name"])} ↗</a>'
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
    <p class="q-label">조건 하나를 바꿔 물은 기록 · {e(t['name'])}</p>
    <h1 class="ab-title"><span class="ab-a">‘{e(ca['label'])}’</span> <span class="vs">vs</span> <span class="ab-b">‘{e(cb['label'])}’</span></h1>
    <p class="ab-q"><span class="ab-tag">A</span> “{e(ca['text'])}” <a class="ev-inline" href="{e(genrank_q(ca['slug']))}">GenRank.com 질문 ↗</a></p>
    <p class="ab-q"><span class="ab-tag">B</span> “{e(cb['text'])}” <a class="ev-inline" href="{e(genrank_q(cb['slug']))}">GenRank.com 질문 ↗</a></p>
  </header>

  <section class="ab-verdict" aria-label="비교 결과">
    <p class="ab-big"><b>{d['flips']}</b><span>/ {d['n_compared']}곳의 1위가 바뀐다</span> <em class="rep-tier {TIER_CLASS.get('폭풍' if d['flips'] == d['n_compared'] else '갈림', '')}">{e(ab_verdict_word(d))}</em></p>
    <p class="ab-sub">{e(ab_verdict_sentence(d))}</p>
    <p class="ab-sub fine">A 조건 민감도 <b>{ma['score']}</b> ({e(ma['tier'])}) · B 조건 민감도 <b>{mb['score']}</b> ({e(mb['tier'])}) · {e(o1_line(ma))} / B: {e(o1_line(mb))}</p>
  </section>

  <section class="block" aria-label="AI별 1위 비교">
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
    <p class="rep-kicker">이 비교의 처방</p>
    <p class="rep-desc">{e(rx)}</p>
    <p class="q-actions"><a class="btn btn-primary" href="{base}c/{e(ca['slug'])}/">{e(ca['label'])} 관찰 시트 →</a> <a class="btn btn-primary" href="{base}c/{e(cb['slug'])}/">{e(cb['label'])} 관찰 시트 →</a> <a class="btn" href="{base}kit/?topic={e(key)}&c={e(ca['slug'])}">이 조건을 Day 2로 하는 3일 키트 →</a></p>
    <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 질문 <a href="{e(genrank_q(ca['slug']))}">{e(ca['slug'])} ↗</a> · <a href="{e(genrank_q(cb['slug']))}">{e(cb['slug'])} ↗</a></p>
  </section>
</div>"""
    return layout(
        title=f"‘{ca['label']}’ vs ‘{cb['label']}’ — {t['name']} 조건 비교 노트 | 조건문",
        desc=f"{t['name']} 주제에서 ‘{ca['text']}’와 ‘{cb['text']}’. 조건 하나만 바꿨을 때 6곳 AI 중 {d['n_compared']}곳 중 {d['flips']}곳의 1위가 바뀝니다. 공통 후보 {len(d['common'])}곳. GenRank.com 데이터로 계산.",
        canonical=f"{SITE}ab/{key}/{ca['slug']}--vs--{cb['slug']}/", base=base, content=content,
        og=f"{SITE}assets/og-{key}.png")


# ── 증거 자료 (/lab/) ────────────────────────────────────────────────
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
    rx3 = (f"비교 추천: ‘{e(a['label'])}’ ↔ ‘{e(b['label'])}’ — 1위 후보를 꼽은 AI {d['n_compared']}곳 중 {d['flips']}곳의 1위가 바뀝니다. "
           f"함께 오른 후보 {len(d['common'])}곳.")
    question = ", ".join(c["label"] for c in sel_conds) + f" 조건에 맞는 {t['name']} 추천해 줘"
    slugs = ",".join(c["slug"] for c in sel_conds)
    cond_links = " · ".join(f'<a href="{base}c/{c["slug"]}/">{e(c["label"])}</a>' for c in sel_conds)
    lab_href = f"{base}kit/?topic={key}&c={slugs}"
    ab_href = ab_url(t, a, b, base)
    lab_btn = f'<a class="btn btn-primary" href="{e(lab_href)}">이 조합으로 3일 키트 만들기</a> ' if show_lab_link else ""
    return f"""<div class="report" data-report="{e(key)}:{e(slugs)}">
  <p class="rep-kicker">조건 관찰 요약 · {e(t['name'])}</p>
  <p class="rep-score"><span class="rep-num">{agg['score']}</span><span class="rep-of">/100</span><span class="rep-tier {TIER_CLASS.get(tier, '')}">{e(tier)}</span></p>
  <p class="rep-desc">{tier_desc_html(tier)}</p>
  <p class="rep-conds"><span class="rep-k">고른 조건 {agg['n']}개</span> {cond_links} <span class="rep-arrow">→</span> “{e(question)}”</p>
  <ul class="rep-facts">
    <li><span class="fk">가장 예민한 조건</span><span class="fv"><a href="{base}c/{most['slug']}/">‘{e(most['label'])}’</a> <b>{most['score']}점 · {e(most['tier'])}</b> — 6곳 중 <b>{most['consensus_votes']}곳</b>만 같은 후보를 1위로, 서로 다른 1위 후보 <b>{most['distinct_top']}곳</b></span></li>
    <li><span class="fk">종합 1위</span><span class="fv">{o1_fact}</span></li>
    <li><span class="fk">비교 노트</span><span class="fv"><a href="{e(ab_href)}">‘{e(a['label'])}’ vs ‘{e(b['label'])}’</a> — {d['n_compared']}곳 중 <b>{d['flips']}곳</b>의 1위가 바뀜 · 공통 후보 <b>{len(d['common'])}곳</b></span></li>
  </ul>
  <div class="rep-rx">
    <p class="rep-rx-k">참고 처방</p>
    <ol>
      <li>{rx1}</li>
      <li>{o1_line}</li>
      <li>{rx3}</li>
    </ol>
  </div>
  <p class="q-actions rep-acts">{lab_btn}<button type="button" class="btn" data-copy-q="{e(question)}">질문 문장 복사</button><button type="button" class="btn" data-ics="{e(key)}:{e(slugs)}">실험 일정(.ics)</button><button type="button" class="btn" data-card="{e(most['slug'])}">조건 카드 PNG</button></p>
  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 민감도 지수는 6곳 AI의 1위 갈림·종합 1위 증발·1위 후보 분산으로 계산한 이 사이트의 값입니다.</p>
</div>"""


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


def build_lab_widget(t: dict, *, base: str, selected: list[dict] | None = None, heading: str = "조건 두 개를 골라 관찰 요약 보기",
                     sub: str = "주제와 조건을 1~4개 고르면 6곳 AI가 얼마나 갈리는지 계산해 관찰 요약을 만들어 드립니다",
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
    lab_link = f'<a class="btn" href="{base}kit/">3일 실험 키트 만들기 →</a>' if show_lab_link else ""
    return f"""<section class="lab-widget" data-lab-widget data-topic="{e(key)}" data-selected="{e(','.join(sel_slugs))}" data-presets='{e(json.dumps([{"name": p["name"], "slugs": [c["slug"] for c in conds_by_labels(t, p["labels"])]} for p in PRESETS[key]], ensure_ascii=False))}' aria-label="조건 관찰 요약">
  <h2 class="sec-title">{e(heading)}
    <span class="sel">{e(sub)}</span>
  </h2>
  <div class="lab-step">
    <p class="lab-k">1. 주제</p>
    <div class="lab-topics" role="group" aria-label="주제 고르기">{tchips}</div>
    <p class="lab-k">2. 조건 <span class="fine">(1~4개 · 고르는 대로 결과가 달라집니다)</span></p>
    <div class="lab-conds" data-lab-conds role="group" aria-label="조건 고르기">{cchips}</div>
    <div class="lab-free">
      <label class="lab-k" for="labFree">3. 내 상황을 한 줄로 적어 보기 <span class="fine">(선택 · 측정된 조건 53개에서 가까운 것을 찾아 줍니다)</span></label>
      <div class="lab-free-row">
        <input id="labFree" class="lab-free-in" type="search" placeholder="예) 부모님 선물, 편의점, 첫 카드" autocomplete="off">
        <button type="button" class="btn small" data-lab-find>가까운 조건 찾기</button>
      </div>
      <p class="empty-note" data-lab-empty hidden></p>
    </div>
    <p class="q-actions lab-run-row"><button type="button" class="btn btn-primary" data-lab-run>관찰 요약 보기</button>{lab_link}</p>
  </div>
  <div class="lab-out" data-lab-out aria-live="polite">{report}</div>
</section>"""


def build_lab():
    t0 = TOPIC_BY_KEY["products-food-wine"]
    widget = build_lab_widget(t0, base="../", selected=preset_conditions(t0, 0),
                              heading="조건 관찰 요약 보기",
                              sub="주제와 조건을 고르면 6곳 AI가 얼마나 갈리는지 계산해 요약을 만들어 드립니다",
                              show_lab_link=False)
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
      <p class="ab-mini-q"><span class="ab-tag">A</span> “{e(wa['text'])}” <a class="ev-inline" href="{e(genrank_q(wa['slug']))}">GenRank.com 질문 ↗</a></p>
      <p class="ab-mini-q"><span class="ab-tag">B</span> “{e(wb['text'])}” <a class="ev-inline" href="{e(genrank_q(wb['slug']))}">GenRank.com 질문 ↗</a></p>
      <p class="ab-big"><b>{wd['flips']}</b><span>/ {wd['n_compared']}곳의 1위가 바뀐다</span> <em class="rep-tier t-storm">{ab_verdict_word(wd)}</em></p>
      <p class="ab-sub">함께 오른 후보 <b>{len(wd['common'])}곳</b> · A에만 <b>{len(wd['only_a'])}곳</b> · B에만 <b>{len(wd['only_b'])}곳</b></p>
      <ul class="ab-rows">{ab_rows}</ul>
    </div>"""

    groups = []
    for t in DATA["topics"]:
        items = []
        for c in t["conditions"]:
            m = LAB[t["key"]][c["slug"]]
            ci = CITE[t["key"]][c["slug"]]
            items.append(
                f'<li><a href="../c/{e(c["slug"])}/"><span class="rec-label">{e(c["label"])}</span>'
                f'<span class="rec-score"><b>{m["score"]}</b><em class="rep-tier {TIER_CLASS.get(m["tier"], "")}">{e(m["tier"])}</em></span>'
                f'<span class="rec-note">1위 후보를 꼽은 AI {m["n_voters"]}곳 중 최다 {m["consensus_votes"]}곳 · 서로 다른 1위 {m["distinct_top"]}곳 · 인용 출처 {ci["n_domains"]}개 도메인 · 종합 1위 {"증발" if m["overall1_vanish"] else "생존"}</span></a></li>')
        groups.append(f'<details class="rec-group" open><summary>{e(t["name"])} <span class="fine">{len(t["conditions"])}개 조건</span></summary><ul class="rec-list">{"".join(items)}</ul></details>')

    ex_topic = t0
    ex_alts = [c for c in ex_topic["conditions"] if c["label"] in ("화이트", "레드", "입문자")]
    ex_alt_links = " · ".join(f'<a href="../c/{e(c["slug"])}/">{e(c["label"])}</a>' for c in ex_alts)
    tier_counts = {name: sum(1 for m in ALL_METRICS if m["tier"] == name) for _, name, _ in L.TIERS}

    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <header class="hero">
    <p class="kicker">증거 자료 · 조건 민감도 실험실</p>
    <h1 class="hero-h">증거 자료 — 조건을 바꾸면 AI의 답이 얼마나 달라지나</h1>
    <p class="lead">3일 실험 키트의 참고 증거를 모아 둔 기록장입니다. GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(ALL_METRICS)}개로, 조건마다 6곳 AI의 1위가 얼마나 갈리고 조건 없는 종합 1위가 사라지는지(<strong>조건 민감도 지수 0~100</strong>), 인용 출처가 몇 개 도메인인지 정리했습니다.</p>
    <p class="q-actions hero-acts"><a class="btn btn-primary" href="../kit/">3일 실험 키트 만들기 →</a> <a class="btn" href="../how/">호출 코드와 계산식 →</a></p>
  </header>

{widget}

  <section class="block" id="abBox" aria-label="조건 A vs B 맞대결">
    <h2 class="sec-title">조건 A vs 조건 B 비교 노트
      <span class="sel">같은 주제에서 조건 하나만 바꿨을 때 6곳 AI의 1위가 어떻게 바뀌는지 — 주제·조건을 골라 눌러 보세요</span>
    </h2>
    <div class="ab-pick">
      <label class="ab-field">주제 <select id="abTopic" data-ab-topic>{topic_opts}</select></label>
      <label class="ab-field">A <select id="abA" data-ab-a>{cond_opts_a}</select></label>
      <label class="ab-field">B <select id="abB" data-ab-b>{cond_opts_b}</select></label>
      <button type="button" class="btn btn-primary" data-ab-run>비교 노트 보기</button>
    </div>
    <p class="ab-same" id="abSame" hidden>두 조건이 같습니다. B에서 다른 조건을 고르면 6곳 AI의 1위가 바뀌는지 보여 드립니다.</p>
    <div class="ab-out" id="abOut" aria-live="polite">{ab_example}</div>
    <p class="fine">비교는 두 조건의 GenRank.com 상위 후보 목록(각 6곳 이내)에서 AI별 1위 후보와 후보 이름을 비교해 계산합니다. · <a href="../how/">계산 방식 →</a></p>
  </section>

  <section class="block" aria-label="빈 결과 안내">
    <h2 class="sec-title">측정되지 않은 조건을 입력하면 이렇게 안내합니다
      <span class="sel">GenRank.com이 이번 주에 물어본 조건이 아닌 상황을 적었을 때 — 빈 결과를 비워 두지 않고 가까운 대안 조건을 건넵니다</span>
    </h2>
    <div class="empty-note show" role="status">
      <b>‘비건 와인’은 아직 6곳 AI에게 물어본 조건이 없습니다.</b>
      이번 주 측정에는 53개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: {ex_alt_links}
    </div>
    <p class="fine">입력칸에 ‘비건 와인’처럼 측정되지 않은 상황을 넣으면 같은 안내가 화면에 나타나고, 위 3개 조건 중 누르면 그 조건으로 요약을 다시 만듭니다. (assets/lab.js의 ‘가까운 조건 찾기’·빈 결과 안내 처리, tests/test_data.py에서 확인)</p>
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
    <p class="fine">A/B 비교 노트의 ‘N곳 중 M곳의 1위가 바뀐다’는 두 조건에서 1위 후보를 꼽은 AI들의 1위 후보를 비교해 센 값입니다. 공식 코드는 저장소 <code>lab_metrics.py</code>에 그대로 있습니다. · <a href="../how/">코드 보기 →</a></p>
  </section>

  <section class="block" aria-label="전체 조건 민감도 기록">
    <h2 class="sec-title">이번 주 조건 민감도 기록 {len(ALL_METRICS)}개
      <span class="sel">측정 주 {e(WEEK)} · 평균 {AVG_SENS}/100 · 조건을 누르면 관찰 시트로 갑니다</span>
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
        title="증거 자료 — 조건 민감도 실험실 | 조건문",
        desc="GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 53개로, 조건 민감도 지수(0~100)와 인용 출처 지표, 조건 A/B 비교 노트, 실험 일정(.ics)을 정리한 증거 자료. 출처: GenRank.com",
        canonical=f"{SITE}lab/", base="../", content=content, nav="lab")


# ── 내 실험 일지 (/notes/) ────────────────────────────────────────────
def build_notes():
    content = """<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <h1 class="sec-title" style="font-size:26px">내 실험 일지 — 3일 키트 기록</h1>
  <p class="sec-sub">3일 실험 키트에서 체크한 날, 내 AI가 한 답, 최종 선택을 모아 봅니다. 이 기기의 브라우저(localStorage)에만 저장됩니다.</p>
  <div class="kit-journal" id="kitJournal"></div>
  <h2 class="sec-title" style="font-size:20px;margin-top:34px">조건 질문 노트</h2>
  <p class="sec-sub">조건 관찰 시트에서 내 AI에게 물어 본 답을 적어 둔 노트입니다. 내 AI가 꼽은 곳이 GenRank의 6곳 후보와 겹치는지 자동으로 표시합니다.</p>
  <div class="note-page-list" id="notesRoot"></div>
</div>"""
    return layout(
        title="내 실험 일지 — 3일 키트 기록 | 조건문",
        desc="3일 실험 키트에서 기록한 내 AI 답과 최종 선택을 모아 보는 실험 일지.",
        canonical=f"{SITE}notes/", base="../", content=content, nav="notes")


# ── 코드 (/how/) ─────────────────────────────────────────────────────
API_SNIPPET = """# snapshot.py 34–54행 — 실제 코드를 그대로 옮긴 것
def api_get(path: str, retries: int = 4):
    key = os.environ.get("GENRANK_API_KEY", "")      # 키는 환경 변수로만 읽는다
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

CITE_SNIPPET = """# snapshot.py 139–152행 pick_sources · 276–288행 — 인용 출처(citations)를 읽어 후보의 sources로 저장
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

# snapshot.py 274–288행 (후보를 가장 높게 꼽은 AI의 응답에서 인용문과 출처를 꺼낸다)
if a["best_model"]:
    resp = a["best_model"]["response"]
    quote = extract_quote(resp.get("response_text", ""), a["name"])
    sources = pick_sources(resp)
...
cands.append({..., "quote": quote, "quote_by": ..., "sources": sources})

# build_site.py 60–76행 — 인용 출처 파생 지표 (조건마다)
_dom = Counter()
for _cd in _c["candidates"]:
    if _cd.get("sources"):
        for _s in _cd["sources"]:
            _dom[_s["domain"]] += 1
CITE[_t["key"]][_c["slug"]] = {
    "n_domains": len(_dom),              # 이 조건 후보들의 답변이 인용한 도메인 수
    "top_domain": _dom.most_common(1)[0][0],
    "top_count": _dom.most_common(1)[0][1],
}"""

KIT_SNIPPET = """# build_site.py — 3일 실험 키트의 세 질문 (kit_questions)
def kit_questions(t, sel):
    p = sel[0]
    q1 = f"{t['name']} 추천해 줘"                                  # Day 1: 그냥 물어보기
    if len(sel) == 1:
        q2 = p["text"]                                            # Day 2: GenRank가 실제로 물은 질문 원문
    else:
        q2 = ", ".join(c["label"] for c in sel) + f" 조건에 맞는 {t['name']} 추천해 줘"
    alt = pick_alt(t, p)                                          # Day 3: 1위가 가장 크게 바뀌는 다른 조건
    return q1, q2, alt["text"], alt

# build_site.py — Day 3에 바꿔 볼 조건 (pick_alt): 조건 하나만 바꿨을 때 1위가 가장 많이 바뀌는 조건
def pick_alt(t, c0):
    best = None
    for c2 in t["conditions"]:
        if c2["slug"] == c0["slug"]:
            continue
        d = ab_diff(c0, c2, panel_order)
        k = (d["flips"] == d["n_compared"], d["flips"], -len(d["common"]))
        if best is None or k > best[0]:
            best = (k, c2)
    return best[1]"""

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

# lab_metrics.py — 조건 A/B 비교 노트
def ab_diff(a: dict, b: dict, panel_order: list[str]) -> dict:
    ta, tb = model_top(a), model_top(b)
    rows = [{"model": m, "a": ta.get(m), "b": tb.get(m),
             "changed": ta.get(m) != tb.get(m)}
            for m in panel_order if ta.get(m) is not None or tb.get(m) is not None]
    ...  # 함께 오른 후보 / A에만 / B에만"""


HIST_SNIPPET = """# snapshot.py — 4주 주간 1위 기록: /questions/{slug}/results?week=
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

# main(): 완료된 주(최근 4주)마다 질문별로 불러 1위 후보를 기록한다
runs = api_get("/runs?language=ko")
weeks = sorted(r["week_start"] for r in runs["runs"] if r["status"] == "completed")[-4:]
for wk in weeks:
    for slug in all_slugs:
        if wk == week_start and slug in latest_items:
            item = latest_items[slug]
        else:
            item = api_get(f"/questions/{urllib.parse.quote(slug)}/results?language=ko&week={wk}")
        hist_top[wk][slug] = week_top1(item, panel_id_set, short_by_id)

# 다음 주에도 같은 1위인 비율·4주 내내 1위·AI별 변경률
same = diff = 0
for slug in slugs:
    for m in panel_shorts:
        for a, b in zip(weeks, weeks[1:]):
            x, y = hist_top[a][slug].get(m), hist_top[b][slug].get(m)
            if x and y:
                same += (x == y); diff += (x != y)
"""


def build_how():
    code = e(API_SNIPPET)
    ccode = e(CITE_SNIPPET)
    kcode = e(KIT_SNIPPET)
    mcode = e(METRICS_SNIPPET)
    hcode = e(HIST_SNIPPET)
    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <h1 class="hero-h">호출 코드와 계산식 — 이 화면의 숫자는 이렇게 만듭니다</h1>
  <p class="lead">조건문의 모든 질문·후보·인용문·인용 출처는 GenRank.com 공개 API v2(한국 인덱스) 응답에서 계산했습니다. 이 페이지에는 <code>snapshot.py</code>의 실제 호출 코드, 인용 출처(citations)를 읽는 코드, 3일 키트의 세 질문을 고르는 코드, 민감도 지수 계산식이 그대로 있습니다.</p>

  <section class="how-block">
    <h2>0. v8 조건 스위치 · 4주 주간 1위 기록 — <code>snapshot.py</code></h2>
    <p>조건 스위치의 “6곳 중 5곳의 1위가 바뀝니다”는 <code>lab_metrics.py</code>의 <code>ab_diff</code>가 두 조건의 <code>model_top</code>(AI별 1위 후보)을 견줘 계산합니다. “같은 질문·같은 AI인데 다음 주에 1위의 64%가 바뀝니다”는 GenRank.com API v2 <code>/runs</code>로 완료된 최근 4주를 확인하고, <code>/questions/{{slug}}/results?week=</code>로 53개 질문의 4주 응답을 받아 응답의 <code>entities</code> rank 1(그 AI가 꼽은 1위)을 주별로 비교한 값입니다. 같은 응답의 <code>citations</code>에서 “6곳이 함께 인용한 출처 도메인 0개 · 인용의 42%가 네이버”를, <code>response_text</code>에서 “취소·환불을 말한 답 1편”을 셉니다. 결과는 <code>data/history.json</code>과 <code>data/data.json</code>의 <code>meta.weekly_stats</code>·<code>meta.response_stats</code>에 저장됩니다.</p>
    <pre class="code"><code>{e(HIST_SNIPPET)}</code></pre>
    <p class="fine">파일: <a href="../snapshot.py">snapshot.py</a> · <a href="../data/history.json">data/history.json</a> · <a href="../assets/switch.js">assets/switch.js</a> · <a href="../assets/watch.js">assets/watch.js</a></p>
  </section>

  <section class="how-block">
    <h2>1. <code>snapshot.py</code> — GenRank.com API를 부릅니다</h2>
    <p>매주 새 측정 주가 나오면 <code>snapshot.py</code>가 아래처럼 API를 호출해 <code>data/data.json</code> 스냅샷을 만듭니다. 아래는 <code>snapshot.py</code>의 실제 코드를 그대로 옮긴 것입니다(34–54행, 160·172·177·180·243·338행). API 키는 환경 변수 <code>GENRANK_API_KEY</code>로만 읽고 저장소·화면·출력 파일에 남기지 않습니다.</p>
    <pre class="code"><code>{code}</code></pre>
    <p class="fine">파일: <a href="../snapshot.py">snapshot.py</a> · 응답을 변형하거나 순위를 다시 매기지 않고, 집계(몇 곳이 1위로 꼽았나·몇 곳이 언급했나·평균 순위)와 후보 이름이 나온 문장 인용만 합니다. 비브랜드(플랫폼·국가·지역) 엔티티는 <code>/entities/{{id}}</code>로 유형을 확인해 뺍니다(<code>scripts/entity_types.json</code> 캐시).</p>
  </section>

  <section class="how-block">
    <h2>2. 인용 출처(<code>citations</code>)를 읽어 파생 지표를 만듭니다</h2>
    <p>후보를 가장 높게 꼽은 AI의 응답에서 <code>response.get("citations")</code>를 읽어 도메인을 뽑고(<code>pick_sources</code>), 조건마다 “인용 출처 N개 도메인 · 가장 많이 인용된 출처 ○○(K회)”를 계산합니다. 조건 관찰 시트와 3일 키트의 Day 2·Day 3 참고 증거에 이 값이 붙습니다.</p>
    <pre class="code"><code>{ccode}</code></pre>
    <p class="fine">전체 {N_CANDS}개 후보 중 {N_CANDS_WITH_SRC}곳이 인용 출처를 달았고, 총 {TOTAL_SRC}건 인용이 {N_DOMAINS}개 도메인에 흩어져 있습니다. 최다 인용 도메인은 blog.naver.com({GLOBAL_DOM.get('blog.naver.com', 0)}회)입니다.</p>
  </section>

  <section class="how-block">
    <h2>3. 3일 실험 키트 — 세 질문은 이렇게 정해집니다</h2>
    <p>Day 1은 조건 없는 질문(“{e(TOPIC_BY_KEY['products-food-wine']['name'])} 추천해 줘”), Day 2는 고른 조건을 붙인 질문(조건 1개면 GenRank가 실제로 물은 질문 원문 그대로), Day 3은 조건 하나만 바꿔 묻는 질문(1위가 가장 크게 바뀌는 다른 조건)입니다. 같은 규칙이 <code>assets/kit.js</code>에도 그대로 있어, 화면에서 조건을 바꾸면 브라우저에서 다시 계산합니다.</p>
    <pre class="code"><code>{kcode}</code></pre>
    <p class="fine">파일: <a href="../build_site.py">build_site.py</a> · <a href="../assets/kit.js">assets/kit.js</a></p>
  </section>

  <section class="how-block">
    <h2>4. 조건 민감도 지수 · 비교 노트 (증거 자료, <code>lab_metrics.py</code>)</h2>
    <p>증거 자료 페이지에서는 조건 하나를 말했을 때 6곳 AI의 답이 얼마나 갈리고, 조건 없이 물었을 때의 종합 1위가 사라지는지를 세 가지 관찰값으로 합칩니다. 최종 점수는 0~100이며, 85 이상 ‘폭풍’ · 65 이상 ‘갈림’ · 40 이상 ‘흔들림’ · 40 미만 ‘잔잔함’ 네 등급으로 나눕니다.</p>
    <pre class="code"><code>{mcode}</code></pre>
    <p class="fine">파일: <a href="../lab_metrics.py">lab_metrics.py</a></p>
  </section>

  <section class="how-block">
    <h2>5. <code>build_site.py</code> — 정적 HTML 페이지를 만듭니다</h2>
    <p><code>data/data.json</code>을 읽어 홈 · 3일 키트(<code>/kit/</code>) · 주제별 키트 예시 7 · 주제 7 · 조건 53 · 비교 노트 178 · 증거 자료(<code>/lab/</code>) · 내 실험 일지 · 코드 안내를 정적 HTML로 씁니다. 결과가 첫 HTML에 그대로 들어가 검색엔진이 읽고, 페이지마다 제목·설명·canonical·og:image가 다릅니다. <code>sitemap.xml</code>·<code>robots.txt</code>·공유 그림(<code>assets/og.png</code>)도 여기서 만듭니다.</p>
    <p class="fine">파일: <a href="../build_site.py">build_site.py</a></p>
  </section>

  <section class="how-block">
    <h2>6. <code>assets/kit.js</code> · <code>assets/lab.js</code> · <code>assets/app.js</code></h2>
    <p><code>kit.js</code>는 ① 주제·조건·날짜 고르기와 3일 키트 다시 계산 ② 측정되지 않은 상황을 적었을 때 빈 결과 안내와 가까운 대안 조건 ③ 체크·내 AI 답 기록(localStorage) ④ 3일 일정 <code>.ics</code> ⑤ ‘내 조건 결정 카드’ PNG(Canvas 2D, 1080×1350) ⑥ 공유 주소(<code>/kit/?topic=…&amp;c=…&amp;d=…</code>)를 담당합니다. <code>lab.js</code>는 증거 자료의 조건 고르기·비교 노트·.ics, <code>app.js</code>는 복사·조건 질문 노트·스냅샷 확인(8초 제한·1.5초 느림·실패 안내)을 맡습니다. 브라우저에서 GenRank API를 직접 부르지 않습니다(키를 페이지에 둘 수 없기 때문).</p>
    <p class="fine">파일: <a href="../assets/kit.js">assets/kit.js</a> · <a href="../assets/lab.js">assets/lab.js</a> · <a href="../assets/app.js">assets/app.js</a> · <a href="../assets/style.css">assets/style.css</a></p>
  </section>

  <section class="how-block">
    <h2>7. 빈 결과 · 느린 응답 · 오류 처리</h2>
    <p><b>빈 결과</b>: 키트 입력칸에 이번 주 53개 조건 질문과 맞지 않는 상황(예: ‘비건 와인’)을 넣으면 화면에 “아직 6곳 AI에게 물어본 조건이 없습니다” 안내와 가까운 대안 조건 3개를 보여 줍니다. 조건을 하나도 고르지 않고 키트를 만들려 하면 “조건을 하나 이상 골라 주세요”라고 안내합니다. 비교 노트에서 두 조건이 같으면 “두 조건이 같습니다 — B에서 다른 조건을 고르세요”라고 안내합니다. 후보가 빈 조건 페이지에는 “이 조건에서 추출된 후보가 없습니다. GenRank.com의 이 질문 페이지에서 원문을 확인해 주세요”가 표시됩니다.</p>
    <p><b>느린 응답 · 실패</b>: 페이지를 열 때 <code>data/data.json</code>을 8초 제한(AbortController)으로 다시 읽어, 1.5초가 넘으면 “연결이 느려요”, 실패하면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다”를 화면 아래에 띄웁니다. 없는 주소는 <code>404.html</code> 안내로 보냅니다.</p>
  </section>

  <section class="how-block">
    <h2>8. 주간 자동 갱신</h2>
    <p>저장소 루트의 <code>weekly-refresh.sh</code>가 <code>snapshot.py</code> → <code>build_site.py</code> → 테스트를 차례로 실행합니다. GitHub Actions에 넣을 워크플로 정의는 <code>docs/ci/weekly-snapshot.yml</code>(매주 월요일 10:00 KST, <code>cron: "0 1 * * 1"</code>)에 있고, 로컬에서는 <code>crontab -e</code>에 <code>0 10 * * 1 /path/conditionmun/weekly-refresh.sh</code> 한 줄로 같은 주기로 돌릴 수 있습니다. <code>GENRANK_API_KEY</code>는 환경 변수(또는 저장소 Secrets)로만 넣습니다. 스냅샷은 <code>data/weeks/{{측정 주}}.json</code>에도 주별로 보관합니다.</p>
    <p class="fine">파일: <a href="../weekly-refresh.sh">weekly-refresh.sh</a> · <a href="../docs/ci/weekly-snapshot.yml">docs/ci/weekly-snapshot.yml</a></p>
  </section>

  <section class="how-block">
    <h2>9. 실행 방법</h2>
    <ol class="how-steps">
      <li><code>git clone https://github.com/pinuna/conditionmun.git</code> → 폴더로 이동</li>
      <li><code>python3 -m http.server 8000</code> → 브라우저에서 <code>http://localhost:8000/</code> (정적 HTML이라 서버는 이거면 충분)</li>
      <li>새 스냅샷: <code>GENRANK_API_KEY=… python3 snapshot.py</code> → <code>python3 build_site.py</code></li>
      <li>검사: <code>python3 -m unittest tests/test_data.py -v</code></li>
    </ol>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · API 문서 <a href="https://www.genrank.com/api/v2/docs.md">genrank.com/api/v2/docs.md</a></p>
</div>"""
    return layout(title="호출 코드와 계산식 — 조건문 | 결정 전 3일 실험 키트", desc="조건문이 GenRank.com API v2를 호출해 스냅샷을 만들고, 인용 출처 지표·3일 실험 키트의 세 질문·조건 민감도 지수·.ics 일정·결정 카드를 계산하는 코드(snapshot.py·lab_metrics.py·build_site.py·assets/kit.js)와 실행 방법, 오류 처리.", canonical=f"{SITE}how/", base="../", content=content)


def build_404():
    content = """<div class="wrap page">
  <h1 class="hero-h">없는 주소예요</h1>
  <p class="lead">찾으시는 페이지가 없거나 주소가 바뀌었어요. 3일 실험 키트나 홈에서 주제를 다시 골라 주세요.</p>
  <p class="q-actions"><a class="btn btn-primary" href="/conditionmun/">주제 전체 보기</a> <a class="btn" href="/conditionmun/kit/">3일 실험 키트</a></p>
</div>"""
    return layout(title="없는 주소 — 조건문", desc="없는 주소입니다. 조건문 홈에서 주제를 골라 주세요.", canonical=SITE, base="/conditionmun/", content=content)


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
    """증거 자료(lab.js)가 관찰 요약·비교 노트를 다시 계산할 때 쓰는 데이터."""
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


def build_kit_data_js():
    """3일 실험 키트(kit.js)가 키트를 다시 계산할 때 쓰는 데이터 (질문 원문·후보·인용문·출처·인용 지표 포함)."""
    topics = []
    for t in DATA["topics"]:
        conds = []
        for c in t["conditions"]:
            m = LAB[t["key"]][c["slug"]]
            ci = CITE[t["key"]][c["slug"]]
            conds.append({
                "slug": c["slug"], "label": c["label"], "text": c["text"],
                "score": m["score"], "tier": m["tier"],
                "consensus_votes": m["consensus_votes"], "distinct_top": m["distinct_top"],
                "n_voters": m["n_voters"], "overall1_mentions": m["overall1_mentions"],
                "overall1_vanish": m["overall1_vanish"],
                "overall1_name": m["overall1_name"],
                "overall1_firsts": (c.get("overall_check") or [{}])[0].get("firsts", 0),
                "cite": {"n_domains": ci["n_domains"], "top_domain": ci["top_domain"], "top_count": ci["top_count"], "domains": ci["domains"]},
                "cands": [{"name": cd["name"], "slug": cd.get("slug") or "", "firsts": cd["firsts"], "mentions": cd["mentions"],
                           "quote": cd.get("quote") or "", "quote_by": cd.get("quote_by") or "",
                           "sources": [{"domain": s["domain"], "url": s["url"], "title": s.get("title") or s["domain"]} for s in (cd.get("sources") or [])]}
                          for cd in c["candidates"]],
                "model_top": m["model_top"],
            })
        presets = [{"name": p["name"], "slugs": [c["slug"] for c in conds_by_labels(t, p["labels"])]} for p in PRESETS[t["key"]]]
        topics.append({
            "key": t["key"], "name": t["name"], "hook": t.get("hook", ""), "url": t["url"],
            "overall": [{"rank": o["rank"], "name": o["name"], "slug": o.get("slug") or "", "score": o["score"]} for o in t["overall"][:3]],
            "overall1": {"name": t["overall"][0]["name"], "slug": t["overall"][0].get("slug") or ""},
            "conditions": conds, "presets": presets,
        })
    payload = {"week": WEEK, "method": METHOD, "panel": PANEL_ORDER, "topics": topics,
               "stats": {"conditions": STATS["conditions"], "overall_absent": STATS["overall_absent"],
                         "topics": STATS["topics"], "distinct_top": STATS["distinct_top"],
                         "n_domains": N_DOMAINS, "total_src": TOTAL_SRC, "top_domain": TOP_DOMAINS[0][0] if TOP_DOMAINS else ""},
               "tiers": {name: desc for _, name, desc in L.TIERS}}
    out = ROOT / "assets" / "kit_data.js"
    out.write_text("window.CM_KIT = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def _ics_date(day: date) -> str:
    # KST 20:00 = UTC 11:00
    return (datetime(day.year, day.month, day.day, 11, 0) .strftime("%Y%m%dT%H%M%SZ"))


def _ics_esc(s: str) -> str:
    return str(s or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def _vevent(day: date, summary: str, desc: str, url: str) -> list[str]:
    start = datetime(day.year, day.month, day.day, 11, 0)          # UTC 11:00 = KST 20:00
    end = datetime(day.year, day.month, day.day, 11, 30)
    stamp = datetime(day.year, day.month, day.day, 0, 0)
    return [
        "BEGIN:VEVENT",
        f"UID:conditionmun-{day.strftime('%Y%m%d')}-{abs(hash(summary)) % 100000}@pinuna.github.io",
        f"DTSTAMP:{stamp.strftime('%Y%m%dT%H%M%SZ')}",
        f"DTSTART:{start.strftime('%Y%m%dT%H%M%SZ')}",
        f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}",
        f"SUMMARY:{_ics_esc(summary)}",
        f"DESCRIPTION:{_ics_esc(desc)}",
        f"URL:{url}",
        "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_esc(summary)}", "TRIGGER:-PT15M", "END:VALARM",
        "END:VEVENT",
    ]


def build_example_kit_ics():
    """예시 3일 키트 일정(.ics) — 와인 ‘부모님 선물’ 기본 프리셋, 3개 VEVENT."""
    t = TOPIC_BY_KEY["products-food-wine"]
    sel = preset_conditions(t, 0)
    decide = DEFAULT_DECIDE
    q1, q2, q3, alt = kit_questions(t, sel)
    p = sel[0]
    d1, d2, d3 = decide - timedelta(days=3), decide - timedelta(days=2), decide - timedelta(days=1)
    share = f"{SITE}kit/?topic={t['key']}&c={','.join(c['slug'] for c in sel)}&d={decide.isoformat()}"
    events = []
    events += _vevent(d1, f"조건문 Day 1 — 그냥 물어보기 ({t['name']})",
                      f"질문: {q1}\nGenRank {t['name']} 순위: {genrank_c(t['key'])}\n공유 주소: {share}\n출처: GenRank.com · 측정 주 {WEEK}", share)
    events += _vevent(d2, f"조건문 Day 2 — 조건 붙여 묻기: {', '.join(c['label'] for c in sel)}",
                      f"질문: {q2}\nGenRank 질문: {genrank_q(p['slug'])}\n조건 관찰 시트: {SITE}c/{p['slug']}/\n공유 주소: {share}\n출처: GenRank.com · 측정 주 {WEEK}", share)
    events += _vevent(d3, f"조건문 Day 3 — 조건 하나 바꿔 묻기: {alt['label']}",
                      f"질문: {q3}\nDay 2 ‘{p['label']}’ 대신 ‘{alt['label']}’로 바꿔 물어보세요.\nGenRank 질문: {genrank_q(alt['slug'])}\n공유 주소: {share}\n출처: GenRank.com · 측정 주 {WEEK}", share)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//conditionmun//조건문 3일 실험 키트//KO", "CALSCALE:GREGORIAN"] + events + ["END:VCALENDAR", ""]
    (ROOT / "assets" / "example-kit.ics").write_text("\r\n".join(lines), encoding="utf-8")


def build_example_ics():
    """증거 자료 페이지용 예시 실험 일정(.ics) — 내일 저녁 8시(KST), 30분."""
    base_day = TODAY
    try:
        y, m, d = map(int, WEEK.split("-"))
        base_day = date(y, m, d)
    except Exception:
        pass
    day = base_day + timedelta(days=2)
    start = f"{day.strftime('%Y%m%d')}T110000Z"
    end = f"{day.strftime('%Y%m%d')}T113000Z"
    dtstamp = f"{base_day.strftime('%Y%m%d')}T000000Z"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//conditionmun//조건문 실험실//KO", "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        "UID:conditionmun-example-2026@pinuna.github.io",
        f"DTSTAMP:{dtstamp}", f"DTSTART:{start}", f"DTEND:{end}",
        "SUMMARY:조건문 실험 — 부모님 선물용 와인 (와인)",
        f"DESCRIPTION:GenRank.com이 6곳 AI에게 물은 조건 질문으로 내 AI 답을 비교해 보세요.\\n질문: 부모님 선물, 스테이크 페어링 조건에 맞는 와인 추천해 줘\\n조건 페이지: {SITE}c/food-wine-best-wine-gift/\\nGenRank 질문: {genrank_q('food-wine-best-wine-gift')}\\n민감도 67/100 (갈림) · 출처: GenRank.com",
        f"URL:{SITE}kit/?topic=products-food-wine&c=food-wine-best-wine-gift,food-wine-best-wine-pairing-2",
        "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:조건문 실험 — 부모님 선물용 와인", "TRIGGER:-PT15M", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", "",
    ]
    (ROOT / "assets" / "example-experiment.ics").write_text("\r\n".join(lines), encoding="utf-8")


def build_example_watch_ics():
    """내 1위 찜 주간 확인 알림(.ics) 예시 — 새 측정 주 일요일 09:00 KST, 매주 반복."""
    try:
        y, m, d = map(int, NEXT_WEEK.split("-"))
        first = date(y, m, d)
    except Exception:
        first = TODAY + timedelta(days=4)
    # KST 09:00 = UTC 00:00
    start = f"{first.strftime('%Y%m%d')}T000000Z"
    end = f"{first.strftime('%Y%m%d')}T003000Z"
    until = f"{(first + timedelta(days=14)).strftime('%Y%m%d')}T000000Z"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//conditionmun//AI 1위 생존 확인//KO", "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        "UID:conditionmun-watch-example-2026@pinuna.github.io",
        f"DTSTAMP:{first.strftime('%Y%m%d')}T000000Z",
        f"DTSTART:{start}", f"DTEND:{end}",
        "RRULE:FREQ=WEEKLY;BYDAY=SU;UNTIL=" + until,
        "SUMMARY:조건문 — 찜한 1위가 아직 1위인가 확인",
        f"DESCRIPTION:GenRank.com 새 측정 주가 나왔어요. 같은 질문·같은 AI의 1위는 매주 절반 이상 바뀝니다.\\n찜한 1위 확인: {SITE}watch/\\n출처: GenRank.com 주간 에디션",
        f"URL:{SITE}watch/",
        "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:조건문 — 내 1위 찜 확인", "TRIGGER:-PT15M", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR", "",
    ]
    (ROOT / "assets" / "watch-weekly.ics").write_text("\r\n".join(lines), encoding="utf-8")


def build_sitemap(topics):
    urls = [SITE, SITE + "kit/"]
    urls += [f"{SITE}kit/{t['key']}/" for t in topics]
    urls += [SITE + "lab/", SITE + "notes/", SITE + "how/", SITE + "watch/"]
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
    d.text((100, 82), "GenRank.com 개발·영상 공모전 2027 · 개발 트랙 · 결정 전 3일 실험 키트", font=f(24), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
    d.text((60, 140), "조건문", font=f(140), fill=(31, 27, 22), stroke_width=4, stroke_fill=(31, 27, 22))
    d.text((70, 330), "결정 전 3일, AI에게 이렇게 물어보세요", font=f(48), fill=(31, 27, 22), stroke_width=2, stroke_fill=(31, 27, 22))
    d.text((70, 420), "질문 카드 3장 · 참고 증거 · 3일 일정(.ics) · 내 조건 결정 카드", font=f(30), fill=(59, 52, 44))
    d.text((70, 476), "그냥 묻기 → 조건 붙여 묻기 → 조건 하나 바꿔 묻기", font=f(26), fill=(59, 52, 44))
    d.text((70, 566), "pinuna.github.io/conditionmun · 출처: GenRank.com · 측정 주 " + WEEK, font=f(24), fill=(111, 102, 91))
    img.save(ROOT / "assets" / "og.png", optimize=True)
    for t in DATA["topics"]:
        ti = Image.new("RGB", (W, H), (246, 241, 232))
        dd2 = ImageDraw.Draw(ti)
        dd2.ellipse((820, -200, 1420, 400), fill=(239, 231, 216))
        dd2.rounded_rectangle((70, 86, 82, 122), radius=6, fill=(217, 72, 43))
        dd2.text((100, 82), "조건문 — 결정 전 3일 실험 키트", font=f(26), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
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
        dd2.text((70, 566), "pinuna.github.io/conditionmun/kit/" + t["key"] + "/ · 출처: GenRank.com · 측정 주 " + WEEK, font=f(22), fill=(111, 102, 91))
        ti.save(ROOT / "assets" / f"og-{t['key']}.png", optimize=True)


def main():
    topics = DATA["topics"]
    (ROOT / "index.html").write_text(build_home(topics), encoding="utf-8")
    (ROOT / "kit").mkdir(exist_ok=True)
    (ROOT / "kit" / "index.html").write_text(build_kit_page(), encoding="utf-8")
    for t in topics:
        d = ROOT / "kit" / t["key"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_kit_topic(t), encoding="utf-8")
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
    (ROOT / "watch").mkdir(exist_ok=True)
    (ROOT / "watch" / "index.html").write_text(build_watch_page(), encoding="utf-8")
    (ROOT / "how").mkdir(exist_ok=True)
    (ROOT / "how" / "index.html").write_text(build_how(), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(), encoding="utf-8")
    build_conditions_js()
    build_lab_data_js()
    build_kit_data_js()
    build_switch_data_js()
    build_example_ics()
    build_example_kit_ics()
    build_example_watch_ics()
    build_sitemap(topics)
    build_og_and_icon()
    n = 2 + 1 + len(topics) + 4 + len(topics) + sum(len(t["conditions"]) for t in topics) + n_ab
    print(f"· 정적 페이지 {n}개 생성 (홈 1 · 3일 키트 1+주제별 {len(topics)} · 주제 {len(topics)} · 조건 {sum(len(t['conditions']) for t in topics)} · 비교 노트 {n_ab} · 증거 자료 1 · 일지 1 · 찜 1 · how 1)")


if __name__ == "__main__":
    main()
