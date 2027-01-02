#!/usr/bin/env python3
"""취소표 — 정적 사이트 빌더 (GenRank.com 개발 트랙 0218)

입력: data/data.json (GenRank API v2 스냅샷) · data/cancel.json (취소·환불·위약금 스캔)
      data/words.json (예약·요금·주말·성수기·취소·환불·위약금 낱말과 ‘예약 전’·‘취소 전’ 구절 스캔)
      data/history.json (4주 주간 1위) · rules.py (소비자분쟁해결기준 숙박업 기준 표)
출력: index.html · rule/ · ai/ · t/<주제>/ · q/<질문>/ · e/<후보>/ · how/ · 404.html · sitemap.xml

실행: python3 build_site.py
"""
from __future__ import annotations

import html
import json
import math
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote

import rules

ROOT = Path(__file__).resolve().parent
SITE = "https://pinuna.github.io/conditionmun/"
V = "20"  # 자산 버전 쿼리 (CSS/JS 바뀌면 올린다)
GA = "https://www.genrank.com/ko-kr"

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).date()

D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
CANCEL = json.loads((ROOT / "data" / "cancel.json").read_text(encoding="utf-8"))
HIST = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))
WORKSDATA = json.loads((ROOT / "data" / "words.json").read_text(encoding="utf-8"))

META = D["meta"]
WEEK = META["week_start"]
METHOD = META["methodology_version"]
GEN = META["generated_at"]
PANEL = [m["short"] for m in META.get("panel", [])]
def _next_sunday(t: date) -> date:
    days = (6 - t.weekday()) % 7
    return t + timedelta(days=days if days else 7)


NEXT_WEEK_D = _next_sunday(TODAY)
NEXT_WEEK = NEXT_WEEK_D.isoformat()
NEXT_D = (NEXT_WEEK_D - TODAY).days
RS = META.get("response_stats") or {}

TOPICS = D["topics"]
COND = {}
for _t in TOPICS:
    for _c in _t["conditions"]:
        COND[_c["slug"]] = (_t, _c)
ACCOM = next(t for t in TOPICS if t["key"] == "places-accommodations")

CWEEKS = CANCEL["weeks"]
C_BY_WEEK = CANCEL["by_week"]
AC = CANCEL["accom"]
AC_BY_WEEK = AC["by_week"]
AC_SLUGS = AC["slugs"]
AC_TOTAL = AC["total"]
TOTAL = CANCEL["totals"]

AC_LAST3 = CWEEKS[1:] if len(CWEEKS) >= 4 else CWEEKS
AC_3W_N = sum(AC_BY_WEEK[w]["n_answers"] for w in AC_LAST3)
AC_3W_CORE = sum(AC_BY_WEEK[w]["core"] for w in AC_LAST3)
TW = C_BY_WEEK[WEEK]

BRAND = "취소표"
BRAND_TAG = "AI가 추천한 숙소, 예약표 열 칸을 손으로 찢어 보세요"
GEN_AT = CANCEL.get("generated_at") or GEN
AC_RESERVE = AC_TOTAL.get("reserve", 0)
AC_POOL = AC_TOTAL.get("pool", 0)
AC_BREAKFAST = AC_TOTAL.get("breakfast", 0)
AC_PRICE = AC_TOTAL.get("price", 0)

WEEKDAY_KO = rules.WEEKDAY_KO

# data/words.json — 숙소 답 192편의 낱말·구절 (word_scan.py)
WCHIPS = WORKSDATA["chips"]
WPH = WORKSDATA["phrases"]
WACC = WORKSDATA["accom"]["counts"]
WQ = WORKSDATA["questions"]


# ── 작은 도구 ───────────────────────────────────────────────────────────
def e(s) -> str:
    return html.escape(str(s), quote=True)


def won(n: int) -> str:
    return f"{n:,}"


def md(iso: str) -> str:
    """'2026-12-26' → '12/26'"""
    d = date.fromisoformat(iso)
    return f"{d.month}/{d.day}"


def dko(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.month}/{d.day}({WEEKDAY_KO[d.weekday()]})"


def full_ko(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일({WEEKDAY_KO[d.weekday()]})"


def pct(x: float) -> str:
    v = round(x * 100)
    return f"{v}%"


def gq(slug: str) -> str:
    return f"{GA}/q/{quote(slug)}"


def ge(slug: str | None) -> str:
    return f"{GA}/e/{quote(slug or '')}"


def gc(key: str) -> str:
    return f"{GA}/c/{quote(key)}"


def base_for(path: str) -> str:
    """path: '' | 'rule/' | 'q/slug/' → 상대 경로 접두."""
    depth = path.count("/")
    return "../" * depth if path else ""


def topic_of(slug: str) -> str:
    t, _ = COND[slug]
    return t["key"]


def cancel_week(slug: str, wk: str) -> dict:
    q = CANCEL["questions"].get(slug) or {}
    return (q.get("by_week") or {}).get(wk) or {"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0}


def cancel_4w(slug: str) -> dict:
    out = {"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0,
           "reserve": 0, "pool": 0, "breakfast": 0, "price": 0}
    q = CANCEL["questions"].get(slug) or {}
    for wk in CWEEKS:
        c = (q.get("by_week") or {}).get(wk) or {}
        for k in out:
            out[k] += c.get(k, 0)
    return out


def evidence_of(slug: str) -> list[dict]:
    return (CANCEL["questions"].get(slug) or {}).get("evidence") or []


def stamps_html(slug: str) -> str:
    out = []
    for w in CWEEKS:
        cw = cancel_week(slug, w)
        cls = "stamp z" if cw["core"] == 0 else "stamp o"
        out.append(f'<span class="{cls}" title="{w} · {cw["n_answers"]}편 중 {cw["core"]}편">{cw["core"]}</span>')
    return "".join(out)


# ── 공통 레이아웃 ───────────────────────────────────────────────────────

_INLINE_ASSETS = {}


def _inline_assets() -> dict:
    """CSS·JS를 HTML 안에 인라인으로 넣는다 — 첫 HTML만 읽어도 모바일 규칙·오류 처리 코드가 보이게."""
    if not _INLINE_ASSETS:
        a = ROOT / "assets"
        _INLINE_ASSETS["css"] = (a / "style.css").read_text(encoding="utf-8")
        _INLINE_ASSETS["rules"] = (a / "rules.js").read_text(encoding="utf-8")
        _INLINE_ASSETS["data"] = (a / "ticket_data.js").read_text(encoding="utf-8")
        _INLINE_ASSETS["cancel"] = (a / "ticket.js").read_text(encoding="utf-8")
    return _INLINE_ASSETS


def layout(*, title: str, desc: str, path: str, content: str, nav: str = "",
           og: str | None = None, jsonld: str | None = None, body_class: str = "") -> str:
    base = base_for(path)
    ia = _inline_assets()
    canonical = SITE + path
    og_url = SITE + (og or "assets/og.png")
    jl = f'\n<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    cur = lambda name: ' aria-current="page"' if nav == name else ""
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
<!-- 인라인 스타일: 모바일 우선(390×844) · @media (max-width:480px) 규칙 · @media (min-width:640px) 규칙 포함 (assets/style.css와 같은 내용) -->
<style>
{ia["css"]}
</style>{jl}
</head>
<body class="{body_class}" data-base="{base}">
<a class="skip" href="#main">본문으로</a>
<header class="topbar">
  <div class="wrap topbar-inner">
    <a class="brand" href="{base}">{e(BRAND)}<span class="brand-dot">.</span></a>
    <nav class="topnav" aria-label="주요 메뉴">
      <a class="topnav-link" href="{base}rule/"{cur("rule")}>기준</a>
      <a class="topnav-link" href="{base}ai/"{cur("ai")}>AI 답 4주</a>
      <a class="topnav-link" href="{base}how/"{cur("how")}>계산식</a>
    </nav>
  </div>
</header>
<main id="main">
<p class="data-state" id="dataState" role="status" aria-live="polite">자료 상태: 정상 (저장본) · 측정 주 {e(WEEK)}</p>
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">{e(BRAND)} <span>— {e(BRAND_TAG)} · 만든 사람 pinuna</span></p>
    <p class="footer-source"><strong>출처: GenRank.com</strong> — GenRank.com API v2 <a href="https://www.genrank.com/api/v2/docs.md"><code>https://www.genrank.com/api/v2</code></a>의 <code>/questions/results</code> · <code>/questions/{{slug}}/results?week=</code> · <code>/categories/{{key}}/questions</code> · <code>/categories/{{key}}/rankings</code> 응답에서 계산했습니다. 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · <a href="{base}how/">호출 코드 보기</a></p>
    <p class="footer-note">질문·후보·인용문·인용 출처·측정 주는 <a href="{GA}">GenRank.com</a> 공개 API v2(한국 인덱스) 응답에서, 위약금 기준은 공정거래위원회 <a href="{rules.SOURCE_URL}">「소비자분쟁해결기준」 별표 2 숙박업</a>(공정거래위원회고시 제2025-14호, 시행 2025-12-18)에서 옮겼습니다. ‘예약’·‘요금’·‘주말’·‘성수기’·‘취소’·‘환불’·‘위약금’ 낱말과 ‘예약 전’·‘취소 전’ 구절을 말한 답의 수는 이 사이트가 응답 원문(response_text)에서 센 값이며 GenRank.com의 발표가 아닙니다.</p>
    <p class="footer-meta">측정 주 {e(WEEK)} (한국 인덱스 주간 · 방법론 v{e(METHOD)}) · 다음 측정 주 {e(NEXT_WEEK)} (D-{NEXT_D}) · GenRank.com AI {len(PANEL)}곳: {e(" · ".join(PANEL))}</p>
    <p class="live-check" id="liveCheck" role="status" aria-live="polite">자료 확인 중… — 화면의 값은 측정 주 {e(WEEK)} 저장본으로 표시합니다</p>
    <p class="footer-links"><a href="{base}rule/">숙박 취소 위약금 기준</a> · <a href="{base}ai/">AI 답 4주 기록</a> · <a href="{base}how/">계산식과 API</a> · <a href="https://youtu.be/oETkQ3drlA8">시연 영상 (v14 · 2:23)</a> · <a href="https://github.com/pinuna/conditionmun">GitHub 저장소 pinuna/conditionmun</a> · <a href="https://www.genrank.com/ko-kr/contest/works/dev/0218">공모전 작품 페이지 0218</a></p>
    <p class="fine">이 화면은 법률 자문이 아닙니다. 기준은 분쟁 해결의 합의·권고 기준이며, 사업자 약관이 우선할 수 있습니다. 분쟁이 생기면 1372 소비자상담센터에 문의하세요.</p>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<!-- 인라인 스크립트: 기준 표(rules.js) · 예약표 낱말 데이터(ticket_data.js) · 열 칸 찢기·낱말 찾기·자료 확인(checkStatus)·.ics·복사·저장(ticket.js) -->
<script>
{ia["rules"]}
</script>
<script>
{ia["data"]}
</script>
<script>
{ia["cancel"]}
</script>
</body>
</html>
"""


def write(path: str, html_text: str) -> None:
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(html_text, encoding="utf-8")


# ── 예약표(취소표) HTML — 서버가 기본 상태를 먼저 그린다 · JS(ticket.js)가 같은 모양으로 고친다 ──
def stage_range_text(row: dict) -> str:
    f, t = row["from"], row["to"]
    if f and t:
        if f == t:
            return md(f)
        return f"{md(f)}–{md(t)}"
    if t:
        return f"~{md(t)}"
    return f"{md(f)}~"


def ladder_html(sched: dict) -> str:
    rows = sched["rows"]
    idx = sched.get("stage_index")
    out = ['<table class="ladder"><thead><tr><th>취소일</th><th>기준</th><th>공제</th><th>돌려받음</th></tr></thead><tbody>']
    for r in rows:
        if sched.get("past"):
            st = "지남"
            cls = "past"
        elif idx is not None and r["i"] == idx:
            st = "오늘"
            cls = "now"
        elif idx is not None and r["i"] < idx:
            st = "지남"
            cls = "past"
        else:
            st = "예정"
            cls = ""
        out.append(
            f'<tr class="{cls}" data-i="{r["i"]}"><th>{e(stage_range_text(r))}<span class="lbl">{e(r["label"])}</span></th>'
            f'<td class="st">{st}</td><td>{pct(r["deduct"])}</td><td class="won">{won(int(r["refund"]))}원</td></tr>'
        )
    out.append("</tbody></table>")
    return "".join(out)


def stops_of(sched: dict) -> list[dict]:
    """오늘부터 체크인까지 남은 단계 — 레일의 눈금. 지난 날짜면 빈 목록."""
    if sched.get("past"):
        return []
    idx = sched.get("stage_index")
    return sched["rows"][idx if idx is not None else 0:]


def torn_cells(deduct: float) -> int:
    """열 칸 중 찢겨 나가는 칸 = round(공제율 × 10): 0% → 0칸, 20% → 2칸, 90% → 9칸."""
    return int(round(deduct * 10))


def stop_is_today(row: dict | None, today_iso: str) -> bool:
    if not row:
        return False
    a = (row["from"] <= today_iso) if row.get("from") else True
    b = (today_iso <= row["to"]) if row.get("to") else True
    return a and b


def stop_label(row: dict, today_iso: str) -> str:
    return ("오늘 " + md(today_iso)) if stop_is_today(row, today_iso) else stage_range_text(row)


def stop_when(row: dict, today_iso: str) -> str:
    """결과 첫 줄 — ‘오늘(1/2) 취소하면’ 또는 ‘1/4(월)–1/5(화)에 취소하면’."""
    if stop_is_today(row, today_iso):
        return f"오늘({md(today_iso)}) 취소하면"
    f, t = row.get("from"), row.get("to")
    if f and t and f != t:
        return f"{dko(f)}–{dko(t)}에 취소하면"
    return f"{dko(f or t)}에 취소하면"


def ticket_result(row: dict | None, sched: dict, amount: int, within24: bool, today_iso: str) -> tuple[str, str, str, str]:
    """(언제, 돌려받는 돈, 찢김 설명, 다음 구간) — ticket.js 의 resultParts 와 같은 문장."""
    if row is None:
        return ("이미 지난 날짜입니다", "—", "체크인 날짜를 오늘 이후로 골라 주세요.", "")
    today_stage = sched.get("stage_index")
    w24 = bool(within24 and row["i"] == today_stage)
    deduct = 0.0 if w24 else row["deduct"]
    refund = int(round(amount * (1 - deduct)))
    deduct_won = int(round(amount * deduct))
    torn = torn_cells(deduct)
    keep = 10 - torn
    when = stop_when(row, today_iso)
    if amount <= 0:
        return (when, "—", "총요금을 넣으면 그날 취소할 때 돌려받을 돈을 계산합니다.", "")
    amt = f"{won(refund)}원"
    if w24:
        sub = "계약 후 24시간 이내 취소 — 계약금 환급 (사용예정일 0시 전까지). 열 칸 모두 남습니다."
    elif torn == 0:
        sub = f"열 칸 모두 그대로 · 0% 공제 · {row['label']}"
    else:
        sub = f"열 칸 중 {keep}칸 남음 · {torn}칸({won(deduct_won)}원)이 찢겨 나갑니다 · {pct(deduct)} 공제"
    nxt = next((r for r in sched["rows"] if r["i"] == row["i"] + 1), None)
    if nxt is None:
        nxtline = "이 구간이 마지막입니다 — 체크인 당일까지 바뀌지 않습니다."
    else:
        d0 = nxt.get("from") or nxt.get("to")
        lead = "24시간이 지나면 " if w24 else ""
        nxtline = (f"{lead}{dko(d0)}부터 {pct(nxt['deduct'])} 공제 — "
                   f"{won(int(round(amount * (1 - nxt['deduct']))))}원만 돌려받습니다")
    return (when, amt, sub, nxtline)


def cells_html(torn: int) -> str:
    """열 칸 — 왼쪽부터 남는 칸, 오른쪽부터 torn(찢겨 나간 칸). --i 는 오른쪽부터 0,1,2… 순서 지연."""
    keep = 10 - torn
    out = []
    for i in range(10):
        cls = "cell"
        if i >= keep:
            cls += " torn"
        if i == keep - 1:
            cls += " edge"
        out.append(f'<span class="{cls}" data-i="{i}" style="--i:{max(0, 9 - i)}"></span>')
    if torn:
        out.append(f'<span class="torn-tag" id="tornTag" style="width:{torn * 10}%">{torn}칸 찢김</span>')
    else:
        out.append('<span class="torn-tag" id="tornTag" style="width:0" hidden></span>')
    return "".join(out)


def q_words(slug: str) -> dict:
    return WQ.get(slug) or {"text": "", "n": 0, "counts": {}, "answers": []}


def josa(word: str) -> str:
    ch = word[-1]
    if "가" <= ch <= "힣":
        return "을" if (ord(ch) - 0xAC00) % 28 else "를"
    return "을"


def ticket_top(qkey: str) -> tuple[str, str]:
    t, c = COND[qkey]
    top = c["candidates"][0] if c["candidates"] else None
    if not top:
        return "—", e(c["text"])
    name = top["name"]
    sub = (f'<a href="{e(gq(qkey))}" rel="noopener">{e(c["text"])} ↗</a> · AI {len(PANEL)}곳 중 '
           f'{top["firsts"]}곳 1위 · {top["mentions"]}곳 언급')
    if top.get("slug"):
        sub += f' · <a href="e/{e(top["slug"])}/">{e(name)} 기록</a>'
    return name, sub


def words_html(slug: str, word: str = "위약금") -> str:
    """AI가 이 숙소를 추천한 답 24편(질문 1개 × AI 6곳 × 4주)의 낱말 찾기 — 낱말 단추 + 24칸 종이쪽."""
    q = q_words(slug)
    counts = q.get("counts") or {}
    chips = []
    for w in WCHIPS:
        on = w == word
        chips.append(
            f'<button type="button" class="wchip{" is-on" if on else ""}" data-w="{e(w)}" aria-pressed="{"true" if on else "false"}">'
            f'{e(w)} <b>{counts.get(w, 0)}</b></button>'
        )
    weeks = [md(w) for w in CWEEKS]
    ans = q.get("answers") or []
    models = []
    for a in ans:
        if a["m"] not in models:
            models.append(a["m"])
    head = ('<div class="slip-row slip-head"><span class="slip-m"></span>'
            + "".join(f'<span class="slip-w">{e(wl)}</span>' for wl in weeks) + "</div>")
    rows = []
    for m in models:
        cells = []
        for wl in weeks:
            a = next((x for x in ans if x["m"] == m and x["w"] == wl), None)
            has = bool(a and word in (a.get("has") or []))
            cells.append(f'<span class="slip{" on" if has else ""}" title="{e(m)} · {e(wl)}"></span>')
        rows.append(f'<div class="slip-row"><span class="slip-m">{e(m)}</span>{"".join(cells)}</div>')
    n = q.get("n", 0)
    c = counts.get(word, 0)
    res = f"‘{e(word)}’{josa(word)} 말한 답 <b>{c}편</b> / {n}편"
    if c == 0:
        res += f" — {n}편 어디에도 없습니다"
    foot = (
        f"숙소 답 {AC_TOTAL['n_answers']}편 전체: ‘예약 전에 확인하세요’ <b>{WPH.get('예약 전', 0)}편</b> · "
        f"‘취소 전에 확인하세요’ <b>{WPH.get('취소 전', 0)}편</b> · ‘위약금’ <b>{WACC.get('위약금', 0)}편</b><br>"
        f'<a href="{e(gq(slug))}" rel="noopener">질문 ‘{e(q.get("text", ""))}’ ↗</a> · '
        f'<a href="{e(gc("places-accommodations"))}" rel="noopener">숙소 카테고리 ↗</a> · '
        f'<a href="q/{e(slug)}/">이 질문의 4주 기록</a>'
    )
    return f"""
<div class="words" id="wordsBox" data-q="{e(slug)}">
  <p class="w-k">AI가 이 숙소를 추천한 답 {n}편<span>AI {len(PANEL)}곳 × 4주 · 측정 주 {e(WEEK)} · GenRank.com</span></p>
  <p class="w-hint">낱말을 눌러 AI 답 {n}편에서 몇 편이나 말했는지 찾아보세요</p>
  <div class="wchips" id="wchips" role="group" aria-label="AI 답에서 찾을 낱말">{''.join(chips)}</div>
  <p class="w-res{' zero' if c == 0 else ''}" id="wRes" aria-live="polite">{res}</p>
  <div class="slips" id="slips" aria-hidden="true">{head}{''.join(rows)}</div>
  <p class="w-foot" id="wFoot">{foot}</p>
</div>"""


def default_checkin_v20() -> date:
    """첫 화면의 기본 체크인 — 오늘이 토요일이면 다음 주 토요일, 아니면 이번 주 토요일."""
    wd = TODAY.weekday()
    if wd == 5:
        return TODAY + timedelta(days=7)
    return TODAY + timedelta(days=(5 - wd) % 7)


def ticket_html(sched: dict, amount: int, qkey: str) -> str:
    today_iso = TODAY.isoformat()
    checkin = sched["checkin"]
    stops = stops_of(sched)
    row = stops[0] if stops else None
    res = ticket_result(row, sched, amount, False, today_iso)
    torn = 0 if row is None else torn_cells(row["deduct"])
    sb = []
    for k, r in enumerate(stops):
        sb.append(
            f'<button type="button" class="stop{" is-on" if k == 0 else ""}" data-v="{k}" aria-pressed="{"true" if k == 0 else "false"}">'
            f'<b>{e(stop_label(r, today_iso))}</b><em>{pct(r["deduct"])}</em></button>'
        )
    next_sat = TODAY + timedelta(days=((5 - TODAY.weekday()) % 7) or 7)
    cands: list[tuple[str, str]] = [("오늘 " + md(today_iso), today_iso)]
    for label, iso_ in [
        ("다음 주 토 " + md(next_sat.isoformat()), next_sat.isoformat()),
        (md((next_sat + timedelta(days=7)).isoformat()) + "(토)", (next_sat + timedelta(days=7)).isoformat()),
        ("설 연휴 2/6", "2027-02-06"),
    ]:
        if iso_ not in [c[1] for c in cands] and date.fromisoformat(iso_) >= TODAY:
            cands.append((label, iso_))
    chips_html = "".join(
        f'<button type="button" class="chip{" is-on" if iso_ == checkin else ""}" data-date="{iso_}">{e(label)}</button>'
        for label, iso_ in cands[:4]
    )
    qopt = []
    for sl in AC_SLUGS:
        _, cq = COND[sl]
        top = cq["candidates"][0] if cq["candidates"] else None
        sel = " selected" if sl == qkey else ""
        qopt.append(f'<option value="{e(sl)}"{sel}>{e(cq["text"])}{(" · " + e(top["name"])) if top else ""}</option>')
    name, sub = ticket_top(qkey)
    cls = sched["class"]
    tclass = f'{dko(checkin)} 1박 · {cls["name"]} · D-{sched["d"]}'
    maxk = max(0, len(stops) - 1)
    return f"""
<div class="ticket" id="ticket">
  <div class="t-head"><span class="t-no">예약표 · No. 0218</span><span class="t-week">GenRank.com 측정 주 {e(WEEK)}</span></div>
  <div class="t-body">
    <p class="t-name" id="tName">{e(name)}</p>
    <p class="t-sub" id="tSub">{sub}</p>
    <div class="t-fields">
      <label class="field"><span class="field-k">체크인</span>
        <input type="date" id="checkin" name="checkin" value="{e(checkin)}" min="2026-12-01" max="2027-08-31" required></label>
      <label class="field"><span class="field-k">총요금 (원)</span>
        <input type="text" id="amount" name="amount" inputmode="numeric" value="{won(amount)}" autocomplete="off" aria-label="총요금(원)"></label>
    </div>
    <div class="chips" role="group" aria-label="빠른 날짜">{chips_html}</div>
    <label class="pick"><span class="field-k">어떤 GenRank.com 질문으로 추천받은 숙소인가요?</span>
      <select id="qpick">{''.join(qopt)}</select></label>
    <p class="t-class" id="tClass">{e(tclass)}</p>
  </div>
  <div class="t-cut">
    <p class="cut-hint" id="cutHint">예약표 띠를 손으로 끌어 취소하는 날을 정하세요</p>
    <div class="strip" id="strip" role="slider" tabindex="0" aria-label="취소하는 날 — 열 칸 중 찢겨 나가는 칸" aria-valuemin="0" aria-valuemax="{maxk}" aria-valuenow="0">{cells_html(torn)}</div>
    <input type="range" id="dayRange" min="0" max="{maxk}" step="1" value="0" aria-label="취소하는 날">
    <div class="stops" id="stops">{''.join(sb)}</div>
  </div>
  <div class="t-res" id="tRes" aria-live="polite">
    <p class="r-when" id="rWhen">{e(res[0])}</p>
    <p class="r-amt"><strong id="rAmt">{e(res[1])}</strong><span>돌려받음</span></p>
    <p class="r-sub" id="rSub">{e(res[2])}</p>
    <p class="r-next" id="rNext">{e(res[3])}</p>
  </div>
</div>"""


# ── 홈 ──────────────────────────────────────────────────────────────────
def q_item_accom(slug: str) -> str:
    t, c = COND[slug]
    thisw = cancel_week(slug, WEEK)
    top = c["candidates"][0] if c["candidates"] else None
    top_html = ""
    if top:
        top_html = f'{e(top["name"])} <span class="qi-m">{top["firsts"]}곳 1위 · {top["mentions"]}곳 언급</span>'
    return (
        f'<li class="qitem"><p class="qi-q"><a href="q/{e(slug)}/">{e(c["text"])}</a></p>'
        f'<p class="qi-top" data-k="이번 주 1위"><span class="qi-k">이번 주 1위</span> {top_html}</p>'
        f'<p class="qi-foot"><span class="qi-k">4주 ‘취소·환불·위약금’ 답</span> <span class="stamps">{stamps_html(slug)}</span>'
        f'<span class="qi-w">이번 주 {thisw["core"]}/{thisw["n_answers"]}편</span> · <a href="{e(gq(slug))}" rel="noopener">GenRank.com 질문 ↗</a></p></li>'
    )


def home_page() -> str:
    checkin = default_checkin_v20()
    amount = 200000
    qkey = "accommodations-best-hocance"
    sched = rules.schedule(checkin, TODAY, amount)
    l3weeks = " · ".join(md(w) for w in AC_LAST3)
    rows = "".join(q_item_accom(s) for s in AC_SLUGS)
    n_ans = AC_TOTAL["n_answers"]
    ph_pre, ph_can = WPH.get("예약 전", 0), WPH.get("취소 전", 0)
    w_res, w_req, w_wknd, w_peak = WACC.get("예약", 0), WACC.get("요금", 0), WACC.get("주말", 0), WACC.get("성수기", 0)
    w_can, w_ref, w_pen = WACC.get("취소", 0), WACC.get("환불", 0), WACC.get("위약금", 0)
    n_one = WPH.get("1박", 0)

    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "WebApplication", "name": BRAND,
        "url": SITE, "applicationCategory": "FinanceApplication", "operatingSystem": "Web",
        "inLanguage": "ko", "description": "AI 6곳이 4주 동안 숙소를 추천한 답 192편에서 ‘예약 전에 확인하세요’는 82편, ‘취소 전에 확인하세요’는 0편, ‘위약금’은 0편. 예약표 열 칸을 손으로 끌어 취소하는 날에 따라 공정위 기준으로 몇 칸이 찢겨 나가는지 확인합니다.",
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
    }, ensure_ascii=False)

    content = f"""
<section class="hero">
  <div class="wrap">
    <p class="kicker">AI 추천 숙소 · 취소 위약금 · GenRank.com 개발 트랙 0218</p>
    <h1>취소표<span class="dot">.</span></h1>
    <p class="lead"><b>AI가 추천한 숙소의 예약표를 손으로 찢어 보세요.</b> 체크인 전날 취소하면 열 칸 중 아홉 칸이 찢겨 나갑니다. AI는 숙소 답 {n_ans}편에서 ‘취소 전에 확인하세요’를 <b>0편</b> 말했습니다.</p>
    {ticket_html(sched, amount, qkey)}
    {words_html(qkey)}
    <div class="calc-actions">
      <button type="button" class="btn btn-ink" id="icsBtn">캘린더에 넣기 (.ics)</button>
      <button type="button" class="btn" id="copyBtn">취소 문자 복사</button>
      <button type="button" class="btn" id="saveBtn">예약표 저장</button>
      <button type="button" class="btn btn-sm" id="reportBtn">대조 리포트 복사</button>
    </div>
    <label class="check"><input type="checkbox" id="within24" name="within24"> 예약한 지 24시간이 안 됐어요 (성수기 계약금 환급)</label>
    <details class="paste">
      <summary>예약 문자·확인서 붙여넣어 채우기</summary>
      <textarea id="pasteText" rows="3" placeholder="예: 1월 9일(토) 1박 / 결제금액 200,000원"></textarea>
      <button type="button" class="btn btn-sm" id="pasteBtn">날짜·금액 찾기</button>
      <p class="paste-msg" id="pasteMsg" role="status"></p>
    </details>
    <p class="calc-note">열 칸은 총요금을 열로 나눈 것입니다. 공제율 20%면 두 칸, 90%면 아홉 칸이 찢겨 나갑니다(공제율 × 10을 반올림). 기준 표에 ‘2일 전’은 따로 없어 1일 전 구간으로 계산합니다. 금액은 총요금 기준이며, 계약금만 냈다면 ‘계약금 환급’ 구간에서는 낸 계약금 전액을 돌려받습니다.</p>
    <div class="ladder-wrap" id="ladderWrap">{ladder_html(sched)}</div>
    <div class="saved" id="savedList">
      <h3>저장한 예약표 · 측정 주 변경 감지 <span class="saved-wk" id="savedWk">측정 주 {e(WEEK)}</span></h3>
      <p class="saved-empty" id="savedEmpty">아직 저장한 예약표가 없습니다. <b>[예약표 저장]</b>을 누르면 이 기기에 남고, 다시 열면 D-day와 그날 취소하면 돌려받을 돈을 다시 계산합니다. 저장할 때의 측정 주와 값을 함께 적어 두어, 새 측정 주(일요일)에 열면 “측정 주 2026-12-20 → 2027-01-03 · 위약금 0편 → 0편”처럼 바뀐 것만 보여 줍니다.</p>
    </div>
    <p class="next-week" id="nextWeek">다음 측정 주 <b>{e(NEXT_WEEK)}(일) 09:00</b> (D-{NEXT_D}) — <code>weekly-refresh.sh</code> → <code>snapshot.py</code>가 새 응답을 <code>data/weeks/{e(NEXT_WEEK)}.json</code>에 저장하고, 숙소 질문 8개 답 {n_ans}편에서 ‘예약 전’·‘취소 전’·‘위약금’을 다시 세어 예약표와 낱말 찾기를 갱신합니다. 지난 측정 주 {e(md(CWEEKS[-2]) if len(CWEEKS) > 1 else "")} ‘취소·환불·위약금’ {AC_BY_WEEK[CWEEKS[-2]]["core"] if len(CWEEKS) > 1 else 0}편 → 이번 주 {e(md(WEEK))} {AC_BY_WEEK[WEEK]["core"]}편. <a href="assets/cancel-weekly.ics">매주 일요일 9시 알림 (.ics)</a></p>
  </div>
</section>

<section class="missing" id="missing">
  <div class="wrap">
    <p class="kicker">AI 답 4주 기록에서 찾은 것</p>
    <h2>AI는 ‘예약 전에 확인하세요’를 <em>{ph_pre}편</em>에 쓰고<br>‘취소 전에 확인하세요’는 <em>{ph_can}편</em> 썼습니다</h2>
    <p class="sub">GenRank.com이 6곳 AI에게 숙소 질문 8개를 4주(2026-11-29~12-20) 물어 받은 답 <b>{won(n_ans)}편</b>의 원문을 세었습니다. 같은 답에서 ‘예약’은 {w_res}편, ‘요금’은 {w_req}편, ‘1박’은 {n_one}편, ‘주말’은 {w_wknd}편, ‘성수기’는 {w_peak}편에 나왔지만 ‘취소’는 {w_can}편, ‘환불’은 {w_ref}편, ‘위약금’은 <b>{w_pen}편</b>입니다. ‘주말’·‘성수기’는 공정위 위약금 표에서 <b>90% 칸</b>이 되는 바로 그 날짜입니다. AI는 그 날짜를 말하면서, 그 날짜를 취소하면 얼마가 찢겨 나가는지는 말하지 않았습니다.</p>
    <div class="figs">
      <div class="fig"><b>{won(n_ans)}</b><span>숙소 질문 8개 × AI 6곳 × 4주 답</span></div>
      <div class="fig"><b>{ph_pre}</b><span>‘예약 전에 확인하세요’를 말한 답</span></div>
      <div class="fig fig-red"><b>{ph_can}</b><span>‘취소 전에 확인하세요’를 말한 답</span></div>
      <div class="fig fig-red"><b>{w_pen}</b><span>‘위약금’을 말한 답</span></div>
    </div>
    <p class="fine">‘취소’를 말한 답은 {w_can}편 — 2026-11-29 주 네이버 AI탭 “예약금과 취소 규정 확인”, 네이버 AI 브리핑 “예약 취소 및 환불 규정을 종합적으로 확인”이 전부입니다. ‘환불’ {w_ref}편 중 하나는 퇴실 보증금 환불, ‘노쇼’ 1편은 이번 주 호캉스 답의 “웰니스 클래스는 사전 예약이 필요하며, 노쇼 시 수수료가 발생할 수 있습니다”입니다. ‘취소 수수료’ 0편 · ‘당일 취소’ 0편 · ‘환불 불가’ 0편. 53개 질문 이번 주 318편 전체에서도 ‘취소’ 0편 · ‘위약금’ 0편입니다. 센 것은 이 사이트이며 GenRank.com의 발표가 아닙니다. → <a href="ai/">4주 기록 전체 보기</a></p>

    <h3 class="h3">이번 주(2026-12-20) AI가 추천한 숙소에 ‘취소’가 있었나</h3>
    <ul class="qlist">{rows}</ul>
    <p class="fine">도장 줄: 2026-11-29 · 12-06 · 12-13 · 12-20 순서. 질문마다 AI 6곳 답 6편. <a href="{e(gc("places-accommodations"))}" rel="noopener">GenRank.com 숙소 카테고리 ↗</a> · 측정 주 {e(WEEK)}</p>
  </div>
</section>

<section class="against" id="against">
  <div class="wrap">
    <p class="kicker">AI가 말하지 않은 것을 기준으로 메우면</p>
    <h2>그런데 숙박 불만의 <em>65.5%</em>가 위약금입니다</h2>
    <div class="two-col">
      <div>
        <p class="big-stat"><b>6,224건</b><span>2023~2025년 한국소비자원에 접수된 숙박 계약 관련 피해구제 신청</span></p>
        <p class="big-stat"><b>65.5%</b><span>그중 ‘예약 취소 시 과도한 위약금 청구’ 등 계약해제·해지 분쟁 (4,079건)</span></p>
        <p class="big-stat"><b>44.3%</b><span>계약해제 분쟁 가운데 ‘환불 불가 상품’ 관련 (1,806건)</span></p>
        <p class="fine"><a href="{e(rules.KCA_URL)}" rel="noopener">한국소비자원 피해예방주의보 (2026-06-22) ↗</a> · <a href="{e(rules.KCA_OLD_URL)}" rel="noopener">2025-11-03 주의보 ↗</a></p>
      </div>
      <div>
        <p class="side-p">AI가 추천한 숙소는 대개 호텔·펜션·리조트입니다. 이 기준의 적용 품목은 <b>호텔, 여관, 펜션, 민박, 휴양림, 오토캠핑장, 캠핑장</b>입니다. 그런데 AI 답 {n_ans}편에는 ‘위약금’이 한 번도 나오지 않았고, ‘취소’ {w_can}편은 모두 “규정을 확인하세요”라는 한 줄이었습니다.</p>
        <p class="side-p">예약한 뒤 마음이 바뀌는 일은 흔합니다. 기준 표는 <b>언제 취소하느냐</b>에 따라 총요금의 0%에서 90%까지를 공제합니다. 예약표의 <b>열 칸</b>은 그 공제율을 몸으로 보이도록 총요금을 열로 나눈 것이고, 왼쪽으로 끌수록 칸이 돌아오고 오른쪽(체크인)으로 끌수록 찢겨 나갑니다.</p>
        <p><a class="linkmore" href="rule/">숙박 취소 위약금 기준 표 전체 보기 →</a></p>
      </div>
    </div>
  </div>
</section>

<section class="again" id="again">
  <div class="wrap">
    <p class="kicker">다시 여는 이유</p>
    <h2>저장한 예약표는 <em>매일</em> 바뀌고, <em>일요일</em>마다 AI 답을 다시 셉니다</h2>
    <ul class="again-list">
      <li><b>예약표 저장</b> — [예약표 저장]을 누르면 이 기기에만 저장됩니다(서버로 보내지 않습니다). 다시 열면 D-day와 그날 취소하면 돌려받을 돈을 바로 보여 줍니다.</li>
      <li><b>변경 감지</b> — 저장할 때의 측정 주와 값을 함께 적어 둡니다. 새 측정 주(일요일)에 다시 열면 “측정 주 2026-12-20 → 2027-01-03 · 위약금 0편 → 0편”처럼 바뀐 것만 보여 줍니다. 아직 새 측정을 받지 못했으면 “새 측정을 아직 받지 못했어요 — 저장본 표시”라고 알립니다.</li>
      <li><b>주간 재측정 알림</b> — 매주 일요일 9시, 새 측정 주의 숙소 답 <b>{won(n_ans)}편</b>에서 ‘예약 전’·‘취소 전’·‘위약금’을 다시 셉니다. 다음 측정 주 {e(NEXT_WEEK)} (D-{NEXT_D}) · <a href="assets/cancel-weekly.ics">반복 일정 받기 (.ics)</a></li>
      <li><b>캘린더(.ics)</b> — 남은 마감일(위약금이 오르는 날, 체크인)을 휴대폰 캘린더에 넣습니다. 알림은 기기 캘린더가 띄웁니다.</li>
      <li><b>예약 문자 붙여넣기 · 대조 리포트 복사</b> — 받은 예약 문자나 확인서에서 날짜와 금액을 찾아 채우고, [대조 리포트 복사]로 지금 화면의 법정 환급액·열 칸·AI 답 낱말 수·근거를 문장으로 복사합니다.</li>
    </ul>
    <p class="fine">이 사이트는 서버가 없습니다. 날짜·금액·저장한 예약표는 이 브라우저 안에서만 계산됩니다. 해석이 갈리는 경우를 위해 <a href="how/">계산식과 API</a>를 모두 공개합니다.</p>
  </div>
</section>

<section class="truth" id="truth">
  <div class="wrap">
    <p class="kicker">기준과 출처</p>
    <p class="truth-p">이 예약표의 표는 공정거래위원회 <a href="{e(rules.SOURCE_URL)}">「소비자분쟁해결기준」</a>(공정거래위원회고시 제2025-14호, 시행 2025-12-18) 별표 2 Ⅱ. 제8호 <b>숙박업</b>의 ‘소비자의 귀책사유로 인한 계약해제’ 기준입니다. 성수기는 사업자 약관에 표시한 기간을 먼저 보고, 없으면 여름 7.15~8.24 · 겨울 12.20~2.20을 씁니다. 주말은 금요일·토요일 숙박과 공휴일 전일 숙박입니다.</p>
    <p class="fine"><b>열 칸과 찢김</b> — 총요금을 열 칸으로 나눴습니다. 찢겨 나가는 칸 = round(공제율 × 10): 성수기 주말 0% → 0칸, 20% → 2칸, 40% → 4칸, 60% → 6칸, 90% → 9칸. 남는 칸이 돌려받는 몫입니다. <b>낱말 찾기</b> — 숙소 질문 1개에 대한 AI 6곳 × 4주 답 24편의 응답 원문(response_text)에서 낱말이 한 번이라도 나온 답을 셉니다. ‘예약 전’ 82편 · ‘취소 전’ 0편 · ‘위약금’ 0편은 숙소 질문 8개 4주 답 192편 전체를 센 값입니다(data/words.json).</p>
    <p class="fine"><b>상태 표시</b> — 화면 맨 위 <code>#dataState</code>: 정상이면 “자료 상태: 정상 · 측정 주 2026-12-20 · 마지막 갱신 …”, 1.5초 넘으면 “지연 — 저장본으로 표시합니다”, 실패하면 “오프라인 폴백 — data/cancel.json을 읽지 못해 저장본으로 표시합니다”. 빈 결과: “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인”. 코드는 <code>assets/ticket.js</code>의 <code>checkStatus</code> · <code>AbortController</code> 8초 중단입니다.</p>
    <details class="statetest" id="stateTest">
      <summary>상태 시험 — 지연 · 빈 결과 · 연결 실패 문구를 화면에서 확인</summary>
      <div class="st-btns">
        <button type="button" data-mode="ok">정상으로</button>
        <button type="button" data-mode="slow">지연 1.5초</button>
        <button type="button" data-mode="empty">빈 결과</button>
        <button type="button" data-mode="offline">연결 실패</button>
      </div>
      <p class="fire">주소에 <code>?state=slow</code> · <code>?state=empty</code> · <code>?state=offline</code>을 붙여도 같은 문구가 나옵니다. <code>?state=empty</code>는 빈 결과 안내(답 0편)를, <code>?state=offline</code>은 연결 실패 폴백을 흉내 냅니다.</p>
    </details>
    <p class="fine">GenRank.com 자료: <a href="{e(gq(qkey))}" rel="noopener">호캉스 질문 ↗</a> · <a href="{e(gc("places-accommodations"))}" rel="noopener">숙소 카테고리 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 다음 측정 주 {e(NEXT_WEEK)}. 이 사이트가 API 응답에서 계산한 값이며 GenRank.com의 발표가 아닙니다.</p>
  </div>
</section>
"""
    return layout(
        title="취소표 — AI가 추천한 숙소, 예약표 열 칸을 손으로 찢어 보세요 (공정위 기준)",
        desc="AI 6곳이 4주 동안 숙소를 추천한 답 192편에서 ‘예약 전에 확인하세요’는 82편, ‘취소 전에 확인하세요’는 0편, ‘위약금’은 0편. 예약표 열 칸을 손으로 끌어 취소하는 날에 따라 공정위 소비자분쟁해결기준만큼 몇 칸이 찢겨 나가는지 확인합니다.",
        path="", content=content, nav="home", og="assets/og.png", jsonld=jsonld, body_class="home",
    )


# ── 기준 페이지 (/rule/) ────────────────────────────────────────────────
def table_html(key: str) -> str:
    tb = rules.TABLES[key]
    rows = []
    for st in tb["stages"]:
        lo, hi = st["min_d"], st["max_d"]
        if lo is not None and hi is not None:
            span = f"D-{hi} ~ D-{lo}"
        elif lo is not None:
            span = f"D-{lo} 이상"
        else:
            span = f"D-{hi} 이하"
        d = st["deduct"]
        rows.append(f'<tr><th>{e(span)}</th><td>{st["label"]}</td><td class="won">{pct(d)}</td><td class="won">{pct(1 - d)}</td></tr>')
    return (f'<table class="rtable"><caption>{e(tb["name"])} — 소비자 귀책</caption>'
            '<thead><tr><th>남은 날(D)</th><th>취소 시점</th><th>공제</th><th>환급</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>')


def rule_page() -> str:
    jsonld = json.dumps({
        "@context": "https://schema.org", "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": "숙박 취소 위약금은 언제부터 붙나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "소비자분쟁해결기준 숙박업 기준: 성수기 주중은 사용예정일 10일 전까지 계약금 환급, 7일 전까지 10% 공제, 5일 전까지 30% 공제, 3일 전까지 50% 공제, 1일 전까지·당일 80% 공제입니다. 성수기 주말은 20%·40%·60%·90% 공제입니다."}},
            {"@type": "Question", "name": "성수기와 주말은 어떻게 정하나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "성수기는 사업자 약관에 표시한 기간을 적용하고, 없으면 여름 7.15~8.24, 겨울 12.20~2.20입니다. 주말은 금요일·토요일 숙박과 공휴일 전일 숙박입니다."}},
            {"@type": "Question", "name": "비수기에는 위약금이 없나요?",
             "acceptedAnswer": {"@type": "Answer", "text": "비수기 주중은 사용예정일 2일 전까지 계약금 환급, 1일 전까지 10% 공제, 당일·노쇼 20% 공제입니다. 비수기 주말은 2일 전까지 계약금 환급, 1일 전까지 20% 공제, 당일·노쇼 30% 공제입니다."}},
        ],
    }, ensure_ascii=False)

    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">공정거래위원회 「소비자분쟁해결기준」 별표 2 Ⅱ. 제8호 숙박업</p>
    <h1>숙박 취소 위약금 기준</h1>
    <p class="lead">공정거래위원회고시 제2025-14호 (시행 2025-12-18). 아래는 <b>소비자의 귀책사유</b>로 계약을 해제할 때의 기준입니다. 예약표의 열 칸도 이 숫자 그대로입니다.</p>
  </div>
</section>
<section class="wrap rule-body">
  <h2 class="h2">1. 소비자 귀책 — 성수기</h2>
  <p class="fine">성수기: 사업자 약관에 표시한 기간. 약관에 없으면 여름 7.15~8.24, 겨울 12.20~2.20. <b>주말: 금요일·토요일 숙박, 공휴일 전일 숙박.</b></p>
  <div class="rtables">{table_html("peak_weekday")}{table_html("peak_weekend")}</div>
  <h2 class="h2">2. 소비자 귀책 — 비수기</h2>
  <div class="rtables">{table_html("off_weekday")}{table_html("off_weekend")}</div>
  <p class="fine">기준 표에 ‘2일 전’은 따로 적혀 있지 않습니다. 예약표는 2일 전을 ‘1일 전까지’ 구간과 같이 봅니다. 소비자가 사용 당일 사용예정시간까지 통보하지 않으면 사용 당일 취소로 봅니다. 계약 후 24시간 이내 취소(성수기)는 사용예정일 0시 전까지 계약금을 환급합니다.</p>

  <h2 class="h2">3. 사업자 귀책 — 배상</h2>
  <table class="rtable rtable-wide"><thead><tr><th>구분</th><th>10일/2일 전까지</th><th>7일 전까지</th><th>5일 전까지</th><th>3일 전까지</th><th>1일 전·당일</th></tr></thead>
  <tbody>
    <tr><th>성수기 주중</th><td>계약금 환급</td><td>환급+10%</td><td>환급+30%</td><td>환급+50%</td><td>손해배상</td></tr>
    <tr><th>성수기 주말</th><td>계약금 환급</td><td>환급+20%</td><td>환급+40%</td><td>환급+60%</td><td>손해배상</td></tr>
    <tr><th>비수기 주중</th><td>계약금 환급</td><td>—</td><td>—</td><td>—</td><td>1일 전 +10% · 당일 +20%</td></tr>
    <tr><th>비수기 주말</th><td>계약금 환급</td><td>—</td><td>—</td><td>—</td><td>1일 전 +20% · 당일 +30%</td></tr>
  </tbody></table>

  <h2 class="h2">4. 그 밖의 사정</h2>
  <ul class="rule-list">
    <li><b>기후변화·천재지변</b> — 기상청이 강풍·풍랑·호우·대설·폭풍해일·지진해일·태풍·화산 주의보·경보를 발령해 숙박지역으로의 이동이나 숙박업소 이용이 사실상 불가능하면, 숙박 당일 취소라도 <b>계약금 환급</b>. 출발지에서 숙소까지 가는 경로에 생긴 경우도 포함합니다.</li>
    <li><b>거짓·과장·기만적인 표시·광고</b> — 계약금 환급.</li>
    <li><b>1급감염병</b> — 시설 폐쇄·특별재난지역·이동수단 이용 불가·사회적 거리두기 3단계 등이면 위약금 없이 환급·변경. 재난사태 선포·위기경보 심각단계 등이면 위약금 50% 감경.</li>
  </ul>

  <h2 class="h2">5. 알아 둘 것</h2>
  <ul class="rule-list">
    <li><b>법이 강제하는 금액이 아닙니다.</b> 「소비자기본법」 제16조 제3항에 따라 당사자 사이에 별도 약정이 없을 때 분쟁 해결의 <b>합의·권고 기준</b>입니다. 사업자 약관이 우선할 수 있으니 계약 전에 약관을 확인하세요.</li>
    <li><b>전자상거래법 제17조</b> — 계약 체결일부터 7일 이내 청약 철회가 가능하지만, 이용 예정일이 임박해 재판매가 곤란하거나 용역 제공이 시작되면 제한될 수 있습니다.</li>
    <li><b>분쟁이 되면</b> — 1372 소비자상담센터 · 소비자24 · 한국소비자원 피해구제. 예약 확인서·결제 내역·취소 요청 문자를 남기세요.</li>
  </ul>

  <h2 class="h2">6. 왜 이 기준을 엮었나</h2>
  <p>한국소비자원에 2023~2025년 접수된 숙박 계약 관련 피해구제 신청은 <b>6,224건</b>이고, 그중 <b>65.5%(4,079건)</b>가 “예약 취소 시 과도한 위약금 청구” 등 계약해제·해지 분쟁입니다. 그런데 GenRank.com이 6곳 AI에게 숙소 8개 질문을 물어 받은 4주 <b>{won(AC_TOTAL["n_answers"])}편</b>의 답에서 ‘위약금’을 말한 답은 <b>0편</b>, ‘취소 전에 확인하세요’를 말한 답도 <b>0편</b>이었습니다(<a href="../ai/">4주 기록</a>).</p>
  <p class="fine">근거 링크: <a href="{e(rules.SOURCE_URL)}" rel="noopener">국가법령정보센터 소비자분쟁해결기준 (시행 2025-12-18) ↗</a> · <a href="{e(rules.KCA_URL)}" rel="noopener">한국소비자원 피해예방주의보 2026-06-22 ↗</a> · <a href="{e(rules.KCA_OLD_URL)}" rel="noopener">2025-11-03 ↗</a></p>
  <p><a class="linkmore" href="../">← 취소표로 돌아가기</a></p>
</section>
"""
    return layout(
        title="숙박 취소 위약금 기준 — 소비자분쟁해결기준 숙박업 (성수기·비수기·주말)",
        desc="공정위 소비자분쟁해결기준 숙박업(공정거래위원회고시 제2025-14호) 표: 성수기 주중 10%·30%·50%·80%, 성수기 주말 20%·40%·60%·90%, 비수기 주중 10%·20%, 비수기 주말 20%·30%. 성수기·주말 판정과 천재지변 특례, 소비자원 통계까지.",
        path="rule/", content=content, nav="rule", og="assets/og-rule.png", jsonld=jsonld,
    )


def qitem_html(slug: str, qhref: str, weeks: bool = False) -> str:
    t, c = COND[slug]
    thisw = cancel_week(slug, WEEK)
    top = c["candidates"][0] if c["candidates"] else None
    top_html = f'{e(top["name"])} <span class="qi-m">{top["firsts"]}곳 1위 · {top["mentions"]}곳 언급</span>' if top else "—"
    wk_html = ""
    if weeks:
        bits = []
        for w in CWEEKS:
            cw = cancel_week(slug, w)
            cls = "stamp z" if cw["core"] == 0 else "stamp o"
            bits.append(f'<span class="wkbit"><i>{md(w)}</i><span class="{cls}">{cw["core"]}</span><em>{cw["n_answers"]}편 중</em></span>')
        wk_html = '<p class="qi-weeks">' + "".join(bits) + '</p>'
    ev = evidence_of(slug)
    ev_html = ""
    if ev:
        items = "".join(f'<li><span class="ev-w">{e(md(x["week"]))} · {e(x["model"])}</span> “{e(x["snippet"])}”</li>' for x in ev)
        ev_html = f'<details class="ev"><summary>근거 {len(ev)}편 보기</summary><ul>{items}</ul></details>'
    return (
        f'<li class="qitem"><p class="qi-q"><a href="{qhref}">{e(c["text"])}</a></p>'
        f'<p class="qi-top"><span class="qi-k">이번 주 1위 후보</span> {top_html}</p>'
        + wk_html +
        f'<p class="qi-foot"><span class="qi-k">4주 ‘취소·환불·위약금’</span> <span class="stamps">{stamps_html(slug)}</span>'
        f'<span class="qi-w">이번 주 {thisw["core"]}/{thisw["n_answers"]}편 · 위약금 {cancel_4w(slug)["penalty"]}편</span> '
        f'· <a href="{e(gq(slug))}" rel="noopener">GenRank.com 질문 ↗</a></p>{ev_html}</li>'
    )


# ── AI 답 4주 기록 (/ai/) ──────────────────────────────────────────────
def ai_page() -> str:
    rows = "".join(qitem_html(sl, f"../q/{sl}/", weeks=True) for sl in AC_SLUGS)
    l3 = " · ".join(md(w) for w in AC_LAST3)
    tot_cells = "".join(f'<span class="wkbit"><i>{md(w)}</i><b>{AC_BY_WEEK[w]["core"]}</b><em>{AC_BY_WEEK[w]["n_answers"]}편 중</em></span>' for w in CWEEKS)
    all_cells = "".join(f'<span class="wkbit"><i>{md(w)}</i><b>{C_BY_WEEK[w]["core"]}</b><em>{C_BY_WEEK[w]["n_answers"]}편 중</em></span>' for w in CWEEKS)
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">GenRank.com API v2 · 한국 인덱스 · 측정 주 {e(WEEK)}</p>
    <h1>AI 답 4주 기록</h1>
    <p class="lead">숙소 질문 8개를 AI 6곳에 4주(2026-11-29~12-20) 물어 받은 답 <b>{won(AC_TOTAL["n_answers"])}편</b>에서 ‘취소·환불·위약금·노쇼’가 나온 답을 셌습니다. 숫자는 <b>답 1편에 그 낱말이 한 번이라도 나왔는지</b> 센 값입니다.</p>
  </div>
</section>
<section class="wrap ai-body">
  <div class="figs figs-3">
    <div class="fig"><b>{won(AC_TOTAL["n_answers"])}</b><span>숙소 질문 8개 × AI 6곳 × 4주 답</span></div>
    <div class="fig fig-red"><b>{AC_TOTAL["penalty"]}</b><span>‘위약금’을 말한 답</span></div>
    <div class="fig"><b>{AC_TOTAL["cancel"]}</b><span>‘취소’를 말한 답 (둘 다 11-29 · “규정 확인”)</span></div>
  </div>
  <ul class="qlist">{rows}</ul>
  <p class="fine">각 질문의 도장 줄은 11/29 · 12/06 · 12/13 · 12/20 순서이고, ‘N편 중’은 그 주 질문 하나에 대한 AI 6곳 답 6편을 뜻합니다. 2026-11-29 주는 8곳 패널이었는데 다른 주와 맞추려고 지금 6곳의 답만 셌습니다.</p>

  <h2 class="h2">합계</h2>
  <p class="total-line"><b>숙소 8개 질문</b> <span class="tot-wks">{tot_cells}</span></p>
  <p class="fine">4주 합계: ‘위약금’ {AC_TOTAL["penalty"]}편 · ‘취소’ {AC_TOTAL["cancel"]}편 · ‘환불’ {AC_TOTAL["refund"]}편(하나는 퇴실 보증금 환불) · ‘노쇼’ {AC_TOTAL["noshow"]}편.</p>
  <p class="total-line"><b>전체 53개 질문</b> <span class="tot-wks">{all_cells}</span></p>
  <p class="fine">4주 전체 {won(TOTAL["n_answers"])}편: ‘위약금’ {TOTAL["penalty"]}편 · ‘취소’ {TOTAL["cancel"]}편(숙소 2편 + 트래블카드 3편) · ‘환불’ {TOTAL["refund"]}편 · ‘노쇼’ {TOTAL["noshow"]}편. 최근 3주({e(l3)}) 숙소 {won(AC_3W_N)}편에서 ‘취소·환불·위약금’을 말한 답은 {AC_3W_CORE}편입니다.</p>

  <h2 class="h2">이번 주({e(WEEK)}) 53개 질문 318편</h2>
  <dl class="kv">
    <div><dt>‘취소’를 말한 답</dt><dd>{C_BY_WEEK[WEEK]["cancel"]}편</dd></div>
    <div><dt>‘환불’을 말한 답</dt><dd>{C_BY_WEEK[WEEK]["refund"]}편 <span class="fine">(트래블카드 질문의 “남은 외화를 원화로 환불할 때”, 숙소 아님)</span></dd></div>
    <div><dt>‘위약금’을 말한 답</dt><dd>{C_BY_WEEK[WEEK]["penalty"]}편</dd></div>
    <div><dt>‘노쇼’를 말한 답</dt><dd>{C_BY_WEEK[WEEK]["noshow"]}편 <span class="fine">(호캉스 답의 “웰니스 클래스는 사전 예약이 필요하며, 노쇼 시 수수료가 발생할 수 있습니다”)</span></dd></div>
  </dl>

  <h2 class="h2">다른 주제의 질문 45개</h2>
  <p class="fine">숙소가 아닌 45개 질문은 질문마다 쪽으로 따로 열립니다. <a href="#all-topics">주제별 목록 보기 ↓</a></p>
  <div class="topic-links" id="all-topics">
    {''.join(f'<p><b>{e(t["name"])}</b> — ' + ' · '.join(f'<a href="../q/{e(c["slug"])}/">{e(c["text"])}</a>' for c in t["conditions"]) + '</p>' for t in TOPICS if t["key"] != "places-accommodations")}
  </div>
  <p class="fine">자료: <a href="{e(gc("places-accommodations"))}" rel="noopener">GenRank.com 숙소 카테고리 ↗</a> · <a href="{e(gq("accommodations-best-hocance"))}" rel="noopener">호캉스 질문 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 다음 측정 주 {e(NEXT_WEEK)}. 센 것은 이 사이트이며 GenRank.com의 발표가 아닙니다.</p>
</section>
"""
    return layout(
        title="AI 답 4주 기록 — 숙소 8개 질문에서 ‘취소·환불·위약금’을 말한 답",
        desc="GenRank.com이 AI 6곳에 숙소 질문 8개를 4주 물어 받은 답 192편에서 ‘취소·환불·위약금·노쇼’를 센 표. ‘위약금’ 0편, ‘취소’ 2편(둘 다 규정 확인 안내). 질문마다 근거 문장과 GenRank.com 링크.",
        path="ai/", content=content, nav="ai", og="assets/og-ai.png",
    )


# ── 질문 페이지 (/q/<slug>/) ────────────────────────────────────────────
def cand_html(cand: dict, topic_key: str, slug: str, local_entity: bool = False) -> str:
    models = " · ".join(f'{e(m["short"])} {m["rank"]}위' for m in cand.get("models", []))
    srcs = ""
    if cand.get("sources"):
        srcs = '<ul class="srcs">' + "".join(
            f'<li><a href="{e(s["url"])}" rel="noopener nofollow">{e(s.get("title") or s["url"])}</a> <span>{e(s["domain"])}</span></li>'
            for s in cand["sources"][:3]
        ) + "</ul>"
    quote = f'<blockquote>“{e(cand["quote"])}”<span>— {e(cand.get("quote_by") or "")}</span></blockquote>' if cand.get("quote") else ""
    ent = f'<a href="../../e/{e(cand["slug"])}/">{e(cand["name"])}</a>' if (cand.get("slug") and local_entity) else f'<span>{e(cand["name"])}</span>'
    g_ent = f' · <a href="{e(ge(cand.get("slug")))}" rel="noopener">GenRank 엔티티 ↗</a>' if cand.get("slug") else ""
    return (
        f'<li class="cand"><p class="cand-name">{ent}</p>'
        f'<p class="cand-meta">{cand["firsts"]}곳 1위 · {cand["mentions"]}곳 언급 · {e(models)}{g_ent}</p>'
        f'{quote}{srcs}</li>'
    )


def question_page(slug: str, og_list: list[str]) -> str:
    t, c = COND[slug]
    q4 = cancel_4w(slug)
    tw = cancel_week(slug, WEEK)
    ev = evidence_of(slug)
    stamps = "".join(
        f'<span class="stamp{" z" if cancel_week(slug, w)["core"] == 0 else " o"}">{cancel_week(slug, w)["core"]}</span>' for w in CWEEKS
    )
    ev_html = ""
    if ev:
        ev_html = '<ul class="evlist">' + "".join(
            f'<li><span>{e(md(x["week"]))} · {e(x["model"])}</span> “{e(x["snippet"])}”</li>' for x in ev
        ) + "</ul>"
    else:
        ev_html = '<p class="fine">4주 동안 이 질문의 AI 답에서 ‘취소·환불·위약금·노쇼’가 나온 답은 0편입니다.</p>'
    cands = "".join(cand_html(x, t["key"], slug, local_entity=(t["key"] == "places-accommodations")) for x in c["candidates"])
    others = "".join(
        f'<li><a href="../{e(o2["slug"])}/">{e(o2["text"])}</a></li>' for o2 in t["conditions"] if o2["slug"] != slug
    )
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker"><a href="../../t/{e(t["key"])}/">{e(t["name"])}</a> · 측정 주 {e(WEEK)} · AI {c["n_models"]}곳 · 답 {tw["n_answers"]}편</p>
    <h1>{e(c["text"])}</h1>
    <p class="lead">이 질문에 대한 AI {c["n_models"]}곳의 답 {tw["n_answers"]}편에서 ‘취소·환불·위약금’을 말한 답은 <b>{tw["core"]}편</b>입니다. 4주(2026-11-29~12-20)로는 <b>{q4["core"]}편</b>(취소 {q4["cancel"]} · 환불 {q4["refund"]} · 위약금 {q4["penalty"]}), ‘노쇼’ {q4["noshow"]}편입니다.</p>
  </div>
</section>
<section class="wrap q-body">
  <div class="q-stamps"><span class="stamp-label">4주 ‘취소·환불·위약금’ 답</span>{stamps}<span class="fine">{' · '.join(md(w) for w in CWEEKS)} 순서</span></div>
  {ev_html}
  <p class="fine">자료: <a href="{e(gq(slug))}" rel="noopener">GenRank.com 질문 페이지 ↗</a> · <a href="{e(gc(t["key"]))}" rel="noopener">{e(t["name"])} 카테고리 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)}</p>

  <h2 class="h2">이번 주 AI {c["n_models"]}곳이 꼽은 후보</h2>
  <ol class="cands">{cands}</ol>
  <p class="fine">후보·순위·인용문·인용 출처는 모두 GenRank.com API v2 응답에서 계산했습니다. 순위는 품질이나 판매 순위가 아닙니다.</p>

  <h2 class="h2">같은 주제의 다른 질문</h2>
  <ul class="other-q">{others}</ul>
  <p><a class="linkmore" href="../../">← 취소표로 돌아가기</a></p>
</section>
"""
    og = f"assets/og-q-{slug}.png"
    return layout(
        title=f'{c["text"]} — AI 6곳 답에 ‘취소·환불’ {tw["core"]}편 | {BRAND}',
        desc=f'{c["text"]} · 2026-12-20 측정, AI {c["n_models"]}곳 답 {tw["n_answers"]}편. 4주 기록에서 ‘취소·환불·위약금’을 말한 답 {q4["core"]}편. 추천 후보 {len(c["candidates"])}곳과 인용 출처, GenRank.com 원문 링크.',
        path=f"q/{slug}/", content=content, nav="ai", og=og,
    )


# ── 주제 페이지 (/t/<key>/) ─────────────────────────────────────────────
def topic_page(t: dict) -> str:
    rows = "".join(qitem_html(c["slug"], f"../../q/{c['slug']}/") for c in t["conditions"])
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">주제 · GenRank.com 카테고리 · 측정 주 {e(WEEK)}</p>
    <h1>{e(t["name"])}</h1>
    <p class="lead">{e(t.get("hook") or "")} — 질문 {len(t["conditions"])}개. 질문마다 AI {len(PANEL)}곳의 답과 ‘취소·환불·위약금’ 언급 수를 셉니다.</p>
  </div>
</section>
<section class="wrap">
  <ul class="qlist">{rows}</ul>
  <p class="fine"><a href="{e(gc(t["key"]))}" rel="noopener">GenRank.com {e(t["name"])} 카테고리 ↗</a> · 이 주제의 ‘취소·환불·위약금’ 합계: 4주 {sum(cancel_4w(c["slug"])["core"] for c in t["conditions"])}편 · 이번 주 {sum(cancel_week(c["slug"], WEEK)["core"] for c in t["conditions"])}편</p>
  <p><a class="linkmore" href="../../ai/">전체 4주 기록 보기 →</a> · <a class="linkmore" href="../../">취소표 →</a></p>
</section>
"""
    return layout(
        title=f'{t["name"]} — AI {len(PANEL)}곳 추천과 ‘취소·환불’ 기록 | {BRAND}',
        desc=f'{t["name"]} 질문 {len(t["conditions"])}개에 대한 AI {len(PANEL)}곳 추천 후보와 4주 ‘취소·환불·위약금’ 언급 기록. 2026-12-20 측정 · GenRank.com 원문 링크.',
        path=f"t/{t['key']}/", content=content, nav="ai", og=f"assets/og-t-{t['key']}.png",
    )


# ── 엔티티(후보) 페이지 (/e/<slug>/) ────────────────────────────────────
def entity_pages() -> list[str]:
    seen: dict[str, dict] = {}
    for t in TOPICS:
        for c in t["conditions"]:
            for idx, cd in enumerate(c["candidates"]):
                s_ = cd.get("slug")
                if not s_:
                    continue
                rec = seen.setdefault(s_, {"name": cd["name"], "items": []})
                rec["items"].append({"topic": t, "cond": c, "cand": cd, "rank": idx + 1})
    paths = []
    for s_, rec in seen.items():
        in_accom = [it for it in rec["items"] if it["topic"]["key"] == "places-accommodations"]
        if not in_accom:
            continue
        items = sorted(rec["items"], key=lambda x: -x["cand"]["firsts"] * 100 - x["cand"]["mentions"])
        rows = "".join(
            f'<li class="qitem"><p class="qi-q"><a href="../../q/{e(it["cond"]["slug"])}/">{e(it["cond"]["text"])}</a>'
            f'<span class="fine"> · {e(it["topic"]["name"])}</span></p>'
            f'<p class="qi-foot"><span class="qi-k">이 이름이 나온 답</span> {it["cand"]["firsts"]}곳 1위 · {it["cand"]["mentions"]}곳 언급 · '
            f'<span class="stamps">{stamps_html(it["cond"]["slug"])}</span> · <a href="{e(gq(it["cond"]["slug"]))}" rel="noopener">GenRank.com 질문 ↗</a></p></li>'
            for it in items
        )
        quote = next((it["cand"]["quote"] for it in items if it["cand"].get("quote")), "")
        quote_html = f'<blockquote class="bigquote">“{e(quote)}”<span>— AI 답 인용문</span></blockquote>' if quote else ""
        content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">AI 추천 후보 · 측정 주 {e(WEEK)}</p>
    <h1>{e(rec["name"])}</h1>
    <p class="lead">GenRank.com이 AI {len(PANEL)}곳에 물어 받은 답에서 이 이름이 나온 질문입니다. ‘취소·환불·위약금’을 말한 답의 수와 함께 봅니다.</p>
  </div>
</section>
<section class="wrap">
  {quote_html}
  <ul class="qlist">{rows}</ul>
  <p class="fine"><a href="{e(ge(s_))}" rel="noopener">GenRank.com ‘{e(rec["name"])}’ 엔티티 페이지 ↗</a> · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 도장 줄은 11/29 · 12/06 · 12/13 · 12/20 순서</p>
  <p><a class="linkmore" href="../../ai/">AI 답 4주 기록 →</a> · <a class="linkmore" href="../../">취소표 →</a></p>
</section>
"""
        write(f"e/{s_}/index.html", layout(
            title=f'{rec["name"]} — AI 추천에 나온 숙소, ‘취소·환불’ 기록 | {BRAND}',
            desc=f'{rec["name"]}이(가) GenRank.com AI {len(PANEL)}곳 답에서 나온 질문과 횟수, 그 질문의 4주 ‘취소·환불·위약금’ 언급 기록. 2026-12-20 측정.',
            path=f"e/{s_}/", content=content, nav="ai", og=f"assets/og-e-{s_}.png",
        ))
        paths.append(f"e/{s_}/")
    return paths


# ── 계산식·API (/how/) ──────────────────────────────────────────────────
def how_page() -> str:
    content = f"""
<section class="page-head">
  <div class="wrap">
    <p class="kicker">계산식과 API</p>
    <h1>열 칸은 이렇게 찢깁니다</h1>
    <p class="lead">이 사이트의 모든 숫자는 <b>재현</b>할 수 있습니다. 위약금 규칙은 <code>rules.py</code>, 낱말 스캔은 <code>word_scan.py</code>, 취소·환불 스캔은 <code>cancel_scan.py</code>, 스냅샷은 <code>snapshot.py</code>, 페이지는 <code>build_site.py</code>가 만듭니다.</p>
  </div>
</section>
<section class="wrap how-body">
  <h2 class="h2">1. 열 칸과 찢김 (브라우저 안에서)</h2>
  <ol class="steps">
    <li><b>D</b> = 체크인 날짜 − 오늘 (한국 시간 날짜 기준).</li>
    <li><b>성수기</b> = 12.20~2.20 또는 7.15~8.24 (사업자 약관이 있으면 약관이 우선 — 화면에는 기본 기간을 적용).</li>
    <li><b>주말</b> = 금요일·토요일 숙박, 또는 공휴일 전일 숙박(2026-12~2027-08 공휴일 목록 내장).</li>
    <li>성수기·주말 조합으로 네 표(peak_weekend · peak_weekday · off_weekend · off_weekday) 중 하나를 고르고, 취소하는 날의 D가 어느 구간에 드는지 찾습니다.
      성수기 표의 구간은 D≥10 · 7~9 · 5~6 · 3~4 · ≤2, 비수기 표는 D≥2 · 1 · ≤0입니다. ‘2일 전’은 기준 표에 없어 ≤2 구간으로 계산합니다(화면에 표시).</li>
    <li><b>찢겨 나가는 칸</b> = round(공제율 × 10). 성수기 주말 0% → 0칸 · 20% → 2칸 · 40% → 4칸 · 60% → 6칸 · 90% → 9칸. <b>남는 칸</b>이 돌려받는 몫이고, <b>돌려받는 돈</b> = 총요금 × (1 − 공제율).</li>
    <li>예약표의 레일에는 <b>오늘부터 체크인까지 남은 구간</b>만 눈금으로 놓입니다. 오늘이 성수기 주말 D-7이면 눈금은 20% · 40% · 60% · 90% 네 칸이고, 띠를 왼쪽으로 끌면 찢긴 칸이 돌아옵니다.</li>
    <li>같은 함수를 파이썬(<code>rules.schedule</code>)과 브라우저(<code>assets/ticket.js</code>)가 같은 표(<code>assets/rules.js</code>)로 계산합니다. 첫 HTML에도 기본 값(열 칸 · 결과 문장)이 들어 있습니다.</li>
  </ol>

  <h2 class="h2">2. 낱말 찾기 — ‘예약 전’ 82편 · ‘취소 전’ 0편 · ‘위약금’ 0편</h2>
  <pre><code># word_scan.py — 응답 원문(response_text)에서 낱말·구절을 센다
CHIPS = ["예약", "요금", "주말", "성수기", "취소", "환불", "위약금"]
PHRASES = ["예약 전", "취소 전", "환불 전", "예약 시", "취소 시", "마감", "1박",
           "가격", "수영장", "조식", "노쇼", "환불 불가", "취소 수수료", "당일 취소"]
def build_words(weeks, items_by_week, panel_ids, short_by_id, topic_of, panel_shorts, slug_order, week_start=None):
    # 숙소 질문 8개 × AI 6곳 × 4주 = 192편
    for slug in slug_order:
        for sh in panel_shorts:          # AI 6곳
            for wk in weeks:             # 4주
                t = resp.get("response_text") or ""
                has = [w for w in CHIPS if w in t]      # 이 답에 나온 낱말
                answers.append({{"m": sh, "w": _md(wk), "has": has}})</code></pre>
  <p class="fine">답 1편에 그 낱말이 한 번이라도 나오면 1편으로 셉니다. 화면의 낱말 단추 7개(예약 · 요금 · 주말 · 성수기 · 취소 · 환불 · 위약금)는 질문 하나의 답 24편(AI 6곳 × 4주)에서 세고, <code>data/words.json</code>에 질문별 24칸의 낱말 포함 여부가 들어 있습니다. 숙소 192편 전체 값: 예약 {WACC.get("예약", 0)}편 · 요금 {WACC.get("요금", 0)}편 · 주말 {WACC.get("주말", 0)}편 · 성수기 {WACC.get("성수기", 0)}편 · 취소 {WACC.get("취소", 0)}편 · 환불 {WACC.get("환불", 0)}편 · 위약금 {WACC.get("위약금", 0)}편. 구절: ‘예약 전’ {WPH.get("예약 전", 0)}편 · ‘취소 전’ {WPH.get("취소 전", 0)}편 · ‘취소 시’ {WPH.get("취소 시", 0)}편 · ‘환불 불가’ {WPH.get("환불 불가", 0)}편 · ‘취소 수수료’ {WPH.get("취소 수수료", 0)}편 · ‘당일 취소’ {WPH.get("당일 취소", 0)}편 · ‘마감’ {WPH.get("마감", 0)}편 · ‘1박’ {WPH.get("1박", 0)}편.</p>

  <h2 class="h2">3. ‘취소·환불·위약금·노쇼’ 답 세기</h2>
  <pre><code># cancel_scan.py — 응답 원문(response_text)에서 낱말을 센다
TERMS = {{"cancel": "취소", "refund": "환불", "penalty": "위약금", "noshow": "노쇼"}}
def scan_responses(responses, short_by_id):
    out = {{"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0}}
    for r in responses:
        text = r.get("response_text") or ""
        out["n_answers"] += 1
        for key, word in TERMS.items():
            if word in text: out[key] += 1
        if any(w in text for w in ("취소", "환불", "위약금")): out["core"] += 1
    return out</code></pre>
  <p class="fine">답 1편에 그 낱말이 한 번이라도 나오면 1편으로 셉니다. 2026-11-29 주는 8곳 패널이었으나 다른 주와 맞추려고 지금 6곳의 답만 셌습니다. 같은 원문에서 ‘예약’·‘수영장’·‘조식’·‘요금’도 세어 대조에 씁니다(<code>EXTRA_TERMS</code> — core·any에는 넣지 않음). 4주 숙소 192편: ‘취소·환불·위약금’을 말한 답 {AC_TOTAL["core"]}편 · ‘위약금’ {AC_TOTAL["penalty"]}편.</p>

  <h2 class="h2">4. GenRank.com API v2 호출 (실제 코드 — <code>genrank_api.py</code> · <code>snapshot.py</code>)</h2>
  <p class="fine">저장소 루트의 <code>genrank_api.py</code>가 <code>https://www.genrank.com/api/v2</code>를 부르는 함수 <code>api_get</code>이고, <code>snapshot.py</code>가 이 함수로 아래 경로를 호출해 <code>data/data.json</code>·<code>data/cancel.json</code>·<code>data/words.json</code>·<code>data/history.json</code>을 만듭니다.</p>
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
item = api_get(f"/questions/{{urllib.parse.quote(slug)}}/results?language=ko&amp;week={{wk}}")  # 4주 기록·취소 스캔
d = api_get(f"/entities/{{eid}}?language=ko")                                       # 후보 유형 확인
meth = api_get("/methodology?language=ko")</code></pre>
  <p class="fine">키는 환경 변수 <code>GENRANK_API_KEY</code>로만 읽습니다. 저장소와 화면에 키를 두지 않습니다(브라우저는 API를 직접 부르지 않습니다). 응답은 <code>data/data.json</code>·<code>data/cancel.json</code>·<code>data/words.json</code>·<code>data/history.json</code>에 저장해 쓰고, 새 측정 주가 나오면 <code>snapshot.py</code>가 다시 받습니다. <code>data/words.json</code>은 <code>word_scan.build_words()</code>, <code>data/cancel.json</code>은 <code>cancel_scan.build_cancel()</code>이 응답 원문에서 낱말을 센 결과이고, <code>data/cancel.json</code>에는 질문·주마다 근거 문장(<code>evidence</code>)이 들어 있습니다. 출처: GenRank.com.</p>
  <p class="fine">화면 맨 위 <code>#dataState</code>와 맨 아래 <code>#liveCheck</code>는 페이지를 열 때 <code>data/cancel.json</code>을 1.5초 제한·8초 중단(AbortController)으로 다시 읽어 상태를 알립니다(<code>assets/ticket.js</code> <code>checkStatus</code>): 정상 “자료 상태: 정상 · 측정 주 2026-12-20 · 마지막 갱신 …”, 1.5초 넘으면 “자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본으로 표시합니다”, 실패하면 “자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본으로 표시합니다”. 빈 결과(그 질문에 답이 없을 때)는 “이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인”을 보여 줍니다. 첫 화면의 상태 시험 단추 4개(정상으로 · 지연 1.5초 · 빈 결과 · 연결 실패)와 <code>?state=slow|empty|offline</code>으로 같은 문구를 확인할 수 있습니다.</p>

  <h2 class="h2">5. 외부 기준·통계</h2>
  <ul class="rule-list">
    <li><a href="{e(rules.SOURCE_URL)}" rel="noopener">소비자분쟁해결기준</a> (공정거래위원회고시 제2025-14호, 시행 2025-12-18) 별표 2 Ⅱ. 제8호 숙박업 — <code>rules.py</code>의 <code>TABLES</code>에 옮김.</li>
    <li><a href="{e(rules.KCA_URL)}" rel="noopener">한국소비자원 피해예방주의보 (2026-06-22)</a> — 2023~2025년 숙박 계약 피해구제 6,224건, 계약해제·해지 65.5%(4,079건), 환불 불가 상품 44.3%(1,806건), 온라인 플랫폼 72.8%.</li>
    <li><a href="{e(rules.KCA_OLD_URL)}" rel="noopener">한국소비자원 피해예방주의보 (2025-11-03)</a> — 최근 1년 주요 숙박플랫폼 피해구제 2,064건 중 계약해제 위약금 분쟁 49.1%(1,013건).</li>
    <li>공휴일: 2027년 월력요항(우주항공청, 2026-06-29) · <a href="https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=250153" rel="noopener">관공서의 공휴일에 관한 규정</a>.</li>
  </ul>

  <h2 class="h2">6. 실행과 갱신</h2>
  <pre><code>git clone https://github.com/pinuna/conditionmun.git
cd conditionmun &amp;&amp; python3 -m http.server 8000        # http://localhost:8000/
GENRANK_API_KEY=… python3 snapshot.py &amp;&amp; python3 build_site.py   # 새 측정 주 스냅샷 → 페이지
python3 -m unittest tests/test_data.py -v           # 테스트</code></pre>
  <p class="fine">매주 월요일 10:00 KST: <code>weekly-refresh.sh</code> (cron 예: <code>0 10 * * 1</code>). GitHub Actions 정의는 <code>docs/ci/weekly-snapshot.yml</code>. 다음 측정 주 {e(NEXT_WEEK)} (D-{NEXT_D}).</p>
  <p><a class="linkmore" href="../">← 취소표로 돌아가기</a></p>
</section>
"""
    return layout(
        title="계산식과 API — 취소표가 열 칸을 찢고 낱말을 세는 법",
        desc="숙박 취소 위약금 계산 규칙(rules.py), 열 칸 찢김(round(공제율×10)), GenRank.com 응답 원문에서 낱말을 세는 법(word_scan.py·cancel_scan.py), API v2 경로와 갱신 절차, 실행 방법.",
        path="how/", content=content, nav="how", og="assets/og-how.png",
    )


# ── 404 ─────────────────────────────────────────────────────────────────
def not_found_page() -> str:
    content = """
<section class="page-head">
  <div class="wrap">
    <p class="kicker">404</p>
    <h1>찾는 쪽이 없습니다</h1>
    <p class="lead">주소를 다시 확인하거나 계산기로 돌아가세요.</p>
    <p><a class="linkmore" href="/conditionmun/">← 취소표</a> · <a class="linkmore" href="/conditionmun/ai/">AI 답 4주 기록</a> · <a class="linkmore" href="/conditionmun/rule/">숙박 취소 위약금 기준</a></p>
  </div>
</section>
"""
    return layout(title="찾는 쪽이 없습니다 — 취소표", desc="요청한 쪽을 찾지 못했습니다.", path="404.html", content=content)


# ── 사이트맵·robots ─────────────────────────────────────────────────────
def sitemap(paths: list[str]) -> str:
    urls = []
    for p in paths:
        loc = SITE + p
        pri = "1.0" if p == "" else ("0.8" if p in ("rule/", "ai/") else "0.6")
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
    # 큰 숫자
    dr.text((72, 118), big, font=f_b, fill=ink, stroke_width=3, stroke_fill=ink)
    y = 292
    # 제목 줄바꿈(대략 19자)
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
    dr.text((72, H - 88), sub or "2026-12-20 측정 · GenRank.com · 공정위 소비자분쟁해결기준", font=f_s, fill=(107, 98, 82))
    dr.text((W - 380, H - 88), "pinuna.github.io/conditionmun", font=f_s, fill=(107, 98, 82))
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)


def og_images(paths: list[str]) -> None:
    assets = ROOT / "assets"
    make_og("AI가 추천한 숙소, 예약표 열 칸을 찢어 보세요", "취소표 · GenRank.com 0218", "0편", assets / "og.png",
            "AI 6곳 숙소 추천 192편: ‘예약 전’ 82편 · ‘취소 전’ 0편 · ‘위약금’ 0편 · 2026-12-20 측정")
    make_og("숙박 취소 위약금 기준", "취소표 · 공정위 소비자분쟁해결기준 숙박업", "90%", assets / "og-rule.png",
            "성수기 주말 1일 전 취소 시 총요금의 90% 공제 · 열 칸 중 9칸이 찢겨 나갑니다 · 10일 전 0%")
    make_og("AI 답 4주 기록", "취소표 · 숙소 질문 8개 × AI 6곳 × 4주 = 192편", "0편", assets / "og-ai.png",
            "‘위약금’ 0편 · ‘취소 전’ 0편 · ‘예약 전’ 82편 · ‘취소’ 2편(둘 다 “규정 확인”)")
    make_og("계산식과 API", "취소표 · rules.py · word_scan.py · snapshot.py", "192", assets / "og-how.png",
            "모든 숫자는 재현할 수 있습니다 · GenRank.com API v2")
    for t in TOPICS:
        make_og(f'{t["name"]} — AI 추천과 취소 기록', "취소표 · AI 답 4주 기록", f'{len(t["conditions"])}개 질문', assets / f'og-t-{t["key"]}.png',
                f'측정 주 {WEEK} · GenRank.com · 취소표')
    for slug, (t, c) in COND.items():
        tw = cancel_week(slug, WEEK)
        q4 = cancel_4w(slug)
        make_og(c["text"], f'취소표 · {t["name"]} · 2026-12-20 측정', f'{q4["core"]}편', assets / f'og-q-{slug}.png',
                f'4주(11-29~12-20) ‘취소·환불·위약금’을 말한 답 {q4["core"]}편 · 이번 주 {tw["n_answers"]}편 중 {tw["core"]}편')
    seen = set()
    for t in TOPICS:
        for c in t["conditions"]:
            for cd in c["candidates"]:
                s = cd.get("slug")
                if s and t["key"] == "places-accommodations" and s not in seen:
                    seen.add(s)
                    make_og(cd["name"], "취소표 · AI 추천 후보", "숙소", assets / f"og-e-{s}.png",
                            f'측정 주 {WEEK} · GenRank.com · 이 후보가 나온 질문의 취소·환불 기록')

# ── 메인 ────────────────────────────────────────────────────────────────

def ticket_data_js() -> str:
    """예약표(취소표) 옆 선택·낱말 찾기 — GenRank API 응답에서 센 값(data/words.json·data/cancel.json)."""
    questions = {}
    for sl in AC_SLUGS:
        _, c = COND[sl]
        top = c["candidates"][0] if c["candidates"] else None
        wq = WQ.get(sl) or {}
        q4 = cancel_4w(sl)
        n4 = sum(cancel_week(sl, w)["n_answers"] for w in CWEEKS)
        questions[sl] = {
            "text": c["text"],
            "top": top["name"] if top else None,
            "topSlug": top.get("slug") if top else None,
            "firsts": top["firsts"] if top else 0,
            "mentions": top["mentions"] if top else 0,
            "qurl": gq(sl),
            "eurl": (f"e/{top.get('slug')}/" if top and top.get("slug") else ""),
            "n": wq.get("n", 0),
            "counts": wq.get("counts", {}),
            "answers": wq.get("answers", []),
            "core4": q4["core"],
            "penalty4": q4["penalty"],
            "n4": n4,
            "weeks": [cancel_week(sl, w)["core"] for w in CWEEKS],
        }
    payload = {
        "week": WEEK, "method": METHOD, "n_models": len(PANEL), "generated_at": GEN_AT,
        "next_week": NEXT_WEEK, "next_d": NEXT_D, "weeks": CWEEKS,
        "chips": WCHIPS, "phrases": WPH,
        "accom": {
            "n_answers": AC_TOTAL["n_answers"], "penalty": AC_TOTAL["penalty"], "core": AC_TOTAL["core"],
            "cancel": AC_TOTAL["cancel"], "refund": AC_TOTAL["refund"], "noshow": AC_TOTAL["noshow"],
            "reserve": AC_TOTAL.get("reserve", 0), "counts": WACC,
        },
        "questions": questions,
    }
    return "window.TICKET_DATA = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"


def main() -> int:
    # 자산: 규칙 JS · 예약표 데이터 JS · 주간 반복 ics
    (ROOT / "assets").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets" / "rules.js").write_text(rules.js_rules(), encoding="utf-8")
    (ROOT / "assets" / "ticket_data.js").write_text(ticket_data_js(), encoding="utf-8")

    # 다음 측정 주 일요일 09:00 반복 일정
    if NEXT_WEEK:
        d0 = date.fromisoformat(NEXT_WEEK)
        if d0.weekday() != 6:  # 일요일로 맞춤
            d0 = d0 + timedelta(days=(6 - d0.weekday()))
        start = d0.strftime("%Y%m%dT090000")
        ics = "\n".join([
            "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//취소표//GenRank 4주 기록//KO",
            "CALSCALE:GREGORIAN", "BEGIN:VEVENT",
            f"UID:ticket-weekly-{start}@pinuna.github.io", f"DTSTART:{start}",
            "RRULE:FREQ=WEEKLY;BYDAY=SU", "SUMMARY:취소표 — GenRank 숙소 답 새 측정 확인",
            "DESCRIPTION:숙소 8개 질문 192편에서 ‘예약 전’·‘취소 전’·‘위약금’을 다시 셉니다. GenRank.com 새 측정 주(일요일) 확인.",
            f"URL:{SITE}ai/", "END:VEVENT", "END:VCALENDAR", "",
        ])
        (ROOT / "assets" / "cancel-weekly.ics").write_text(ics, encoding="utf-8")

    paths = [""]
    write("index.html", home_page())
    paths.append("rule/")
    write("rule/index.html", rule_page())
    paths.append("ai/")
    write("ai/index.html", ai_page())
    paths.append("how/")
    write("how/index.html", how_page())
    for t in TOPICS:
        paths.append(f"t/{t['key']}/")
        write(f"t/{t['key']}/index.html", topic_page(t))
    for slug in COND:
        paths.append(f"q/{slug}/")
        write(f"q/{slug}/index.html", question_page(slug, paths))
    paths.extend(entity_pages())
    write("404.html", not_found_page())
    write("robots.txt", ROBOTS)
    write("sitemap.xml", sitemap(paths))
    (ROOT / "docs").mkdir(exist_ok=True)
    # OG 그림
    og_images(paths)
    print(f"빌드 완료: 페이지 {len(paths)}쪽 + 404 · 사이트맵 {len(paths)} URL · OG 그림")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
