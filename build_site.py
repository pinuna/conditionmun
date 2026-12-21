#!/usr/bin/env python3
"""data/data.json → 정적 HTML 사이트 (홈 · 주제 7 · 조건 53 · 노트) + sitemap/robots/og.

검색엔진과 첫 화면이 JavaScript 없이도 내용을 읽을 수 있도록, 모든 결과가 HTML에 들어간다.
JavaScript(app.js)는 복사·노트(localStorage)·토스트만 담당한다.

실행: python3 snapshot.py  →  python3 build_site.py
"""
from __future__ import annotations

import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
SITE = "https://pinuna.github.io/conditionmun/"
V = "10"  # 자산 버전 쿼리 (CSS/JS 바뀌면 올린다)

META = DATA["meta"]
STATS = META["stats"]
WEEK = META.get("week_start", "")
METHOD = META.get("methodology_version", "")
GEN = META.get("generated_at", "")
PANEL = {m["short"]: m["color"] for m in META.get("panel", [])}
NEXT_WEEK = ""
try:
    from datetime import date, timedelta
    y, m, d = map(int, WEEK.split("-"))
    NEXT_WEEK = (date(y, m, d) + timedelta(days=7)).isoformat()
except Exception:
    pass


def e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def won(n) -> str:
    return f"{int(n):,}"


def og_image_url() -> str:
    return SITE + "assets/og.png"


INLINE_MOBILE_CSS = "@media (min-width:640px){.wrap{max-width:720px}.hero{padding-top:46px}}@media (max-width:480px){.wrap{padding:0 16px}.hero{padding-top:24px}.hero .lead{font-size:15px}.ledger-row{grid-template-columns:4.6em 1fr;gap:10px}.lnum{font-size:30px}.ltext{font-size:13.2px}.topic-row{grid-template-columns:1.8em 1fr}.q-text{font-size:22px}.cand-stats,.cand-models,.quote,.sources,.cand-linkrow{padding-left:0;margin-left:0}.btn{min-height:46px}.q-actions .btn{flex:1 1 auto}}"


def layout(*, title: str, desc: str, canonical: str, base: str, content: str, nav: str = "", og: str | None = None, jsonld: str | None = None) -> str:
    cur_home = ' aria-current="page"' if nav == "home" else ""
    cur_notes = ' aria-current="page"' if nav == "notes" else ""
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
<meta property="og:site_name" content="조건문">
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
      <a class="topnav-link" href="{base}"{cur_home}>주제</a>
      <a class="topnav-link" href="{base}notes/"{cur_notes}>내 노트 <span class="pill" id="notesCount" aria-label="저장한 노트 수">0</span></a>
    </nav>
  </div>
</header>
<main id="main">
{content}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p class="footer-brand">조건문 <span>— AI에게는 조건을 말해야 합니다</span></p>
    <p class="footer-note">순위·후보·인용문·출처는 모두 <a href="https://www.genrank.com/ko-kr">GenRank.com</a> 공개 API v2(한국 인덱스) 응답에서 계산했습니다. AI가 추천한 순위는 품질이나 판매 순위가 아닙니다.</p>
    <p class="footer-meta">측정 주 {e(WEEK)} (한국 인덱스 주간) · 방법론 v{e(METHOD)}{(" · 다음 측정 주 " + e(NEXT_WEEK)) if NEXT_WEEK else ""} · 조건 질문 {won(STATS["conditions"])}개 · 주제 {won(STATS["topics"])}개 · 스냅샷 {e(GEN)}</p>
    <p class="live-check" id="liveCheck" role="status" aria-live="polite">스냅샷 확인 중…</p>
    <p class="footer-links"><a href="{base}how/">데이터를 만드는 코드와 실행 방법</a> · <a href="https://github.com/pinuna/conditionmun">GitHub 저장소 pinuna/conditionmun</a></p>
  </div>
</footer>
<div id="toast" class="toast" role="status" aria-live="polite"></div>
<script src="{base}assets/conditions.js?v={V}" defer></script>
<script src="{base}assets/app.js?v={V}" defer></script>
</body>
</html>
"""


# ── 홈 ────────────────────────────────────────────────────────────────

def build_home_preview():
    """홈 첫 화면에서도 실제 결과와 GenRank.com 상세 링크를 보여 준다."""
    want = ["food-wine-best-wine-gift", "accommodations-best-family-resort-2", "dental-network-brands-affordable"]
    rows = []
    for t in DATA["topics"]:
        for c in t["conditions"]:
            if c["slug"] in want:
                top = c["candidates"][:2]
                cand_html = "".join(
                    f'<a href="https://www.genrank.com/ko-kr/e/{e(x.get("slug") or "")}">{e(x["name"])}</a>' + (f' <span class="pv-n">{x["firsts"]}곳 1위</span>' if x["firsts"] else "")
                    for x in top)
                rows.append(
                    f'<li><a class="pv-q" href="c/{e(c["slug"])}/">“{e(c["text"])}”</a>'
                    f'<span class="pv-cands">{cand_html}</span>'
                    f'<span class="pv-links"><a href="https://www.genrank.com/ko-kr/q/{e(c["slug"])}">GenRank.com 질문 페이지 ↗</a> · <a href="c/{e(c["slug"])}/">조건 페이지 →</a></span></li>')
    if not rows:
        return ""
    return ('  <section class="preview" aria-label="미리 보기">\n'
            '    <h2 class="sec-title">미리 보기 <span class="sel">조건 질문마다 6곳 AI가 꼽은 후보가 다릅니다 · 후보 이름은 GenRank.com 브랜드 페이지로 연결됩니다</span></h2>\n'
            '    <ul class="pv-list">\n      ' + "\n      ".join(rows) + '\n    </ul>\n  </section>\n')


def build_home(topics):
    rows = []
    for i, t in enumerate(topics, 1):
        conds = " · ".join(c["label"] for c in t["conditions"])
        rows.append(f"""      <li><a class="topic-row" href="t/{e(t['key'])}/">
        <span class="topic-idx" aria-hidden="true">{i:02d}</span>
        <span class="topic-main"><span class="topic-name">{e(t['name'])}</span><span class="topic-hook">{e(t.get('hook',''))}</span></span>
        <span class="topic-conds">{e(conds)}</span>
        <span class="topic-more">조건 {len(t['conditions'])}개 →</span>
      </a></li>""")
    content = f"""<div class="wrap page">
  <section class="hero">
    <h1>AI에게는 조건을 말해야 합니다<span class="accent">.</span></h1>
    <p class="lead">‘와인 추천해 줘’와 ‘부모님 선물용 와인 추천해 줘’는 다른 질문입니다. GenRank.com이 6곳 AI에게 실제로 던진 조건 질문으로, 조건을 말했을 때만 보이는 후보를 꺼냅니다.</p>
  </section>

  <section class="ledger" aria-label="이번 스냅샷 숫자">
    <p class="ledger-row"><span class="lnum">{won(STATS['conditions'])}</span><span class="ltext">GenRank.com이 6곳 AI에게 실제로 물은 <strong>조건 질문</strong> · {won(STATS['topics'])}개 주제</span></p>
    <p class="ledger-row"><span class="lnum">{won(STATS['overall_absent'])}<small>/{won(STATS['conditions'])}</small></span><span class="ltext">조건에서, GenRank 종합 1위 브랜드가 6곳 AI의 답변에 <strong>한 번도</strong> 나오지 않았습니다</span></p>
    <p class="ledger-row"><span class="lnum">{won(STATS['distinct_top'])}</span><span class="ltext">조건마다 6곳 AI가 1위로 꼽은 서로 다른 후보</span></p>
  </section>

  <section class="howto" aria-label="조건 실험">
    <h2>조건문은 ‘조건 실험’ 도구입니다</h2>
    <ol>
      <li>주제 페이지에서 내 상황에 맞는 <strong>조건</strong>을 고르고, 조건을 2~4개 겹쳐 <strong>내 AI에게 물어볼 질문 문장</strong>을 만듭니다.</li>
      <li>그 조건 그대로 GenRank.com이 6곳 AI에게 물었을 때 <strong>누가 꼽혔는지</strong>(언급한 AI 수·1위로 꼽은 AI 수·평균 순위)와 AI가 실제로 한 말·인용한 출처를 봅니다.</li>
      <li>맨 아래 <strong>‘종합 1위는?’</strong>에서 조건 없이 물으면 1위인 브랜드가 이 조건에서 어디로 갔는지 확인합니다.</li>
      <li>같은 문장을 내 ChatGPT·Claude·Gemini에 물어, <strong>내 AI가 꼽은 곳이 6곳 후보와 겹치는지 자동 대조</strong>해 노트로 남기고, 조건 카드를 PNG로 저장합니다.</li>
    </ol>
  </section>

{build_home_preview()}
  <section class="section">
    <h2 class="sec-title">어떤 조건을 말할까요?</h2>
    <ol class="topic-list">
{''.join(rows)}
    </ol>
  </section>

  <p class="fine home-fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 방법론 v{e(METHOD)} · 이 화면의 숫자는 모두 GenRank.com API v2 응답에서 계산했습니다.</p>
</div>"""
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": "조건문", "url": SITE, "description": "GenRank.com이 6곳 AI에게 실제로 던진 조건 질문 53개로, 조건을 말했을 때만 보이는 후보를 보여 주는 앱", "inLanguage": "ko"}, ensure_ascii=False)
    return layout(
        jsonld=jsonld,
        title="조건문 — AI에게는 조건을 말해야 합니다",
        desc="GenRank.com이 6곳 AI에게 실제로 던진 조건 질문 53개로, 조건을 말했을 때만 보이는 후보와 ‘종합 1위는 어디 갔나’를 보여 주는 앱. 출처: GenRank.com",
        canonical=SITE, base="./", content=content, nav="home")


# ── 주제 ──────────────────────────────────────────────────────────────
def build_topic(t):
    overall = "".join(
        f'<li><span class="r">{o["rank"]}</span><a class="n" href="https://www.genrank.com/ko-kr/e/{e(o.get("slug") or "")}">{e(o["name"])}</a><span class="s">{o["score"]:.1f}</span></li>'
        for o in t["overall"][:3])
    conds = []
    for c in t["conditions"]:
        top = c["candidates"][0] if c["candidates"] else None
        top_html = (f'AI가 1위로 꼽은 곳 <b>{e(top["name"])}</b>' + (f' <span class="first">{top["firsts"]}곳</span>' if top["firsts"] else "")) if top else "후보 없음"
        conds.append(f"""      <li><a class="cond-row" href="../../c/{e(c['slug'])}/">
        <span class="cond-label">{e(c['label'])}</span>
        <span class="cond-text">“{e(c['text'])}”</span>
        <span class="cond-go" aria-hidden="true">→</span>
        <span class="cond-top">{top_html}</span>
      </a></li>""")
    og_url = f"https://www.genrank.com/ko-kr/c/{t['key']}"
    content = f"""<div class="wrap page">
  <a class="back" href="../../">← 주제 전체</a>
  <header class="topic-head">
    <h1>{e(t['name'])}</h1>
    <p class="hook">{e(t.get('hook',''))}</p>
  </header>

  <section class="overall-box" aria-label="조건 없이 물었을 때의 종합 순위">
    <p class="overall-label">조건 없이 물으면 — GenRank 종합 순위</p>
    <ol class="overall-list">{overall}</ol>
    <p class="fine">이 카테고리의 모든 질문 답변을 모아 GenRank.com이 매긴 주간 순위({e(t.get('overall_week') or WEEK)} 주차). 조건 하나를 말하는 순간 이 순위는 달라집니다. · <a href="{e(og_url)}">GenRank.com {e(t['name'])} 전체 순위</a></p>
  </section>

  <section class="section">
    <h2 class="sec-title">조건을 말해 보세요
      <span class="sel">GenRank.com이 6곳 AI에게 실제로 물은 질문 {len(t['conditions'])}개</span>
    </h2>
    <ol class="cond-list">
{chr(10).join(conds)}
    </ol>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · 각 조건의 ‘AI가 1위로 꼽은 곳’은 그 조건 질문에 6곳 AI가 답한 내용에서 가장 많이 1위로 불린 후보입니다.</p>
</div>"""
    bchips = "".join(
        f'<button type="button" class="bchip" data-label="{e(c["label"])}" data-slug="{e(c["slug"])}" aria-pressed="false">{e(c["label"])}</button>'
        for c in t["conditions"])
    builder = f"""
  <section class="builder" data-topic="{e(t['name'])}" aria-label="조건 조합기">
    <h2 class="sec-title">조건 여러 개를 겹쳐 물어보기
      <span class="sel">내 상황에 맞는 조건을 2~4개 고르면, 내 AI에게 물어볼 질문 문장과 GenRank.com이 실제로 물은 가까운 질문을 만들어 줍니다</span>
    </h2>
    <div class="bchips" role="group" aria-label="조건 고르기">{bchips}</div>
    <div class="bout" id="builderOut" aria-live="polite"></div>
  </section>"""
    content = content.replace('  <p class="fine">출처: GenRank.com · 측정 주', builder + '\n\n  <p class="fine">출처: GenRank.com · 측정 주', 1)
    jsonld = json.dumps({"@context": "https://schema.org", "@type": "CollectionPage", "name": f"{t['name']} 조건 질문", "url": f"{SITE}t/{t['key']}/", "isPartOf": {"@type": "WebSite", "name": "조건문", "url": SITE}}, ensure_ascii=False)
    return layout(
        title=f"{t['name']} — 조건문 | GenRank.com 조건 질문",
        desc=f"{t['name']}에 대해 GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 {len(t['conditions'])}개. 조건 없이 물었을 때의 종합 1위는 {t['overall'][0]['name']}. 조건을 말하면 답이 달라집니다. 출처: GenRank.com",
        canonical=f"{SITE}t/{t['key']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 조건 ──────────────────────────────────────────────────────────────
def build_condition(t, c):
    chips = "".join(
        f'<a class="chip" href="../{e(o["slug"])}/"{" aria-current=\"true\"" if o["slug"] == c["slug"] else ""}>{e(o["label"])}</a>'
        for o in t["conditions"])

    cands = []
    for i, cd in enumerate(c["candidates"], 1):
        models = sorted(cd["models"], key=lambda m: m["rank"])
        mchips = "".join(
            f'<span class="m{" r1" if m["rank"] == 1 else ""}"><i style="background:{e(PANEL.get(m["short"], "#6f665b"))}"></i>{e(m["short"])} {m["rank"]}위</span>'
            for m in models)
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
        # 종합 순위 브랜드의 slug 찾기
        slug = ""
        for t2 in DATA["topics"]:
            if t2["key"] == t["key"]:
                slug = next((x.get("slug") or "" for x in t2["overall"] if x["name"] == o["name"]), "")
        pretty = f'<a href="https://www.genrank.com/ko-kr/e/{e(slug)}">{e(o["name"])}</a>' if slug else e(o["name"])
        gone.append(f'<div class="gone"><dt>종합 {o["rank"]}위</dt><dd class="gone-name">{pretty}</dd><dd class="gone-status {cls}">{status}</dd></div>')

    summary = f'[조건문] “{c["text"]}”\n6곳 AI가 이 조건에서 꼽은 후보\n' + "\n".join(
        f'{i}. {cd["name"]} — 6곳 중 {cd["mentions"]}곳 언급, {cd["firsts"]}곳이 1위로' for i, cd in enumerate(c["candidates"][:3], 1)) + f'\n출처: GenRank.com ({WEEK} 주) · {t["name"]} 조건'

    content = f"""<div class="wrap page">
  <a class="back" href="../../t/{e(t['key'])}/">← {e(t['name'])}</a>
  <nav class="chip-row" aria-label="이 주제의 다른 조건">{chips}</nav>

  <article class="q">
    <p class="q-label">이렇게 물었습니다</p>
    <h1 class="q-text">“{e(c['text'])}”</h1>
    <p class="q-meta">GenRank.com · 6곳 AI에 같은 질문 · {e(c.get('week_start') or WEEK)} 주 측정 · <a href="https://www.genrank.com/ko-kr/q/{e(c['slug'])}">GenRank.com의 이 질문 페이지 ↗</a></p>
    <p class="q-actions"><button type="button" class="btn btn-primary" data-copy-q="{e(c['text'])}">질문 문장 복사</button> <button type="button" class="btn" data-copy-summary="{e(summary)}">결과 요약 복사</button> <button type="button" class="btn" data-card="{e(c['slug'])}">조건 카드 PNG 저장</button></p>
  </article>

  <section class="block" aria-label="6곳 AI가 꼽은 후보">
    <h2 class="sec-title">6곳 AI가 이 조건에서 꼽은 후보
      <span class="sel">‘1위로’는 답변에서 가장 높게 꼽은 AI 수, ‘언급’은 이름을 올린 AI 수</span>
    </h2>
    <ol class="cand-list">
{chr(10).join(cands) if cands else '<li class="cand"><p class="cand-stats">이 조건에서 추출된 후보가 없습니다.</p></li>'}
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
        title=f"“{c['text']}” — {t['name']} 조건 | 조건문",
        desc=f"{c['text']} — GenRank.com이 6곳 AI에게 물은 조건 질문. 이 조건에서 꼽힌 후보: {top_names}. 6곳 AI가 실제로 쓴 문장과 인용 출처, 그리고 조건 없이 물었을 때의 종합 1위가 어디로 갔는지. 출처: GenRank.com",
        canonical=f"{SITE}c/{c['slug']}/", base="../../", content=content,
        og=f"{SITE}assets/og-{t['key']}.png", jsonld=jsonld)


# ── 노트 ──────────────────────────────────────────────────────────────
def build_notes():
    content = """<div class="wrap page">
  <a class="back" href="../">← 주제 전체</a>
  <h1 class="sec-title" style="font-size:26px">내 조건 실험 노트</h1>
  <p class="sec-sub">GenRank가 6곳 AI에게 물은 질문을 내 AI에게도 물어 보고 적어 둔 답입니다. 내 AI가 꼽은 곳이 GenRank의 6곳 후보와 겹치는지 자동으로 표시합니다. 이 기기의 브라우저(localStorage)에만 저장됩니다.</p>
  <div class="note-page-list" id="notesRoot"></div>
</div>"""
    return layout(
        title="내 조건 노트 — 조건문",
        desc="조건문에서 내 AI에게 물어본 조건 질문과 내 AI가 꼽은 곳을 모아 보는 노트.",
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


def build_how():
    code = e(API_SNIPPET)
    content = f"""<div class="wrap page">
  <a class="back" href="../">← 홈</a>
  <h1 class="hero-h">데이터를 만드는 코드</h1>
  <p class="lead">조건문의 모든 순위·후보·인용문·출처는 GenRank.com 공개 API v2(한국 인덱스) 응답에서 계산했습니다. 코드는 저장소에 그대로 공개되어 있습니다.</p>

  <section class="how-block">
    <h2>1. <code>snapshot.py</code> — GenRank.com API를 부릅니다</h2>
    <p>매주 새 측정 주가 나오면 <code>snapshot.py</code>가 아래처럼 API를 호출해 <code>data/data.json</code> 스냅샷을 만듭니다. 아래는 <code>snapshot.py</code>의 실제 코드를 그대로 옮긴 것입니다(34–54행, 160·172·177·180·243·338행). API 키는 환경 변수 <code>GENRANK_API_KEY</code>로만 읽고 저장소·화면·출력 파일에 남기지 않습니다.</p>
    <pre class="code"><code>{code}</code></pre>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/snapshot.py">snapshot.py</a> · 응답을 변형하거나 순위를 다시 매기지 않고, 집계(몇 곳이 1위로 꼽았나·몇 곳이 언급했나·평균 순위)와 후보 이름이 나온 문장 인용만 합니다. 비브랜드(플랫폼·국가·지역) 엔티티는 <code>/entities/{{id}}</code>로 유형을 확인해 뺍니다(<code>scripts/entity_types.json</code> 캐시).</p>
  </section>

  <section class="how-block">
    <h2>2. <code>build_site.py</code> — 정적 HTML 62쪽을 만듭니다</h2>
    <p><code>data/data.json</code>을 읽어 홈·주제 7·조건 53·노트 페이지를 정적 HTML로 씁니다. 결과가 첫 HTML에 그대로 들어가 검색엔진이 읽고, 페이지마다 제목·설명·canonical·og:image가 다릅니다. <code>sitemap.xml</code>·<code>robots.txt</code>·공유 그림(<code>assets/og.png</code>)도 여기서 만듭니다.</p>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/build_site.py">build_site.py</a></p>
  </section>

  <section class="how-block">
    <h2>3. <code>assets/app.js</code> — 복사·노트·스냅샷 확인</h2>
    <p>화면의 내용은 HTML에 이미 있어 JavaScript가 없어도 읽힙니다. 스크립트는 ① 질문 문장·결과 요약 복사 ② 내 AI가 꼽은 곳을 이 기기(localStorage)에 노트로 저장 ③ 페이지를 열 때 <code>data/data.json</code>을 8초 제한으로 다시 읽어 스냅샷이 열리는지 확인합니다. 1.5초가 지나도 응답이 없으면 “연결이 느려요” 안내를, 실패·시간 초과면 “스냅샷을 확인하지 못했어요 — 마지막 스냅샷으로 표시됩니다” 안내를 화면 아래에 보여 줍니다.</p>
    <p class="fine">파일: <a href="https://github.com/pinuna/conditionmun/blob/main/assets/app.js">assets/app.js</a> · <a href="https://github.com/pinuna/conditionmun/blob/main/assets/style.css">assets/style.css</a></p>
  </section>

  <section class="how-block">
    <h2>4. 실행 방법</h2>
    <ol class="how-steps">
      <li><code>git clone https://github.com/pinuna/conditionmun.git</code> → 폴더로 이동</li>
      <li><code>python3 -m http.server 8000</code> → 브라우저에서 <code>http://localhost:8000/</code> (정적 HTML이라 서버는 이거면 충분)</li>
      <li>새 스냅샷: <code>GENRANK_API_KEY=… python3 snapshot.py</code> → <code>python3 build_site.py</code></li>
      <li>검사: <code>python3 -m unittest tests/test_data.py -v</code> (스냅샷 정합성·정적 페이지 내용·API 키 문자열 부재)</li>
    </ol>
  </section>

  <p class="fine">출처: GenRank.com · 측정 주 {e(WEEK)} · API 문서 <a href="https://www.genrank.com/api/v2/docs.md">genrank.com/api/v2/docs.md</a></p>
</div>"""
    return layout(title="데이터를 만드는 코드 — 조건문", desc="조건문이 GenRank.com API v2를 호출해 스냅샷과 정적 HTML을 만드는 코드(snapshot.py·build_site.py)와 실행 방법, 화면의 오류 처리.", canonical=f"{SITE}how/", base="../", content=content)


def build_404():
    content = """<div class="wrap page">
  <h1 class="hero-h">없는 주소예요</h1>
  <p class="lead">찾으시는 조건 페이지가 없거나 주소가 바뀌었어요. 홈에서 주제를 다시 골라 주세요.</p>
  <p class="q-actions"><a class="btn btn-primary" href="/conditionmun/">주제 전체 보기</a></p>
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
                              "mentions": [x["mentions"] for x in c["candidates"][:3]]}
    out = ROOT / "assets" / "conditions.js"
    out.write_text("window.CM_CONDITIONS = " + json.dumps(idx, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")


def build_sitemap(topics):
    urls = [SITE, SITE + "notes/", SITE + "how/"]
    urls += [f"{SITE}t/{t['key']}/" for t in topics]
    urls += [f"{SITE}c/{c['slug']}/" for t in topics for c in t["conditions"]]
    body = "\n".join(f"  <url><loc>{e(u)}</loc></url>" for u in urls)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: " + SITE + "sitemap.xml\n", encoding="utf-8")


def build_og_and_icon():
    # 파비콘 (SVG, 인라인)
    fav = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
           '<rect width="64" height="64" rx="14" fill="#1f1b16"/>'
           '<text x="32" y="45" font-size="36" text-anchor="middle" fill="#f6f1e8" font-family="Georgia,serif">?</text></svg>')
    (ROOT / "assets" / "favicon.svg").write_text(fav, encoding="utf-8")
    # 공유 그림 (PIL이 있을 때만 생성)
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
    d = ImageDraw.Draw(img)
    deco = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(deco)
    dd.ellipse((820, -180, 1400, 400), fill=(239, 231, 216, 255))
    dd.ellipse((-200, 420, 320, 940), fill=(239, 231, 216, 255))
    img.paste(deco, (0, 0), deco)
    d = ImageDraw.Draw(img)
    f = lambda s: ImageFont.truetype(font_path, s)
    d.rounded_rectangle((70, 86, 82, 122), radius=6, fill=(217, 72, 43))
    d.text((100, 82), "GenRank.com 개발·영상 공모전 2027 · 개발 트랙", font=f(26), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
    d.text((60, 150), "조건문", font=f(150), fill=(31, 27, 22), stroke_width=4, stroke_fill=(31, 27, 22))
    d.text((70, 356), "AI에게는 조건을 말해야 합니다", font=f(52), fill=(31, 27, 22), stroke_width=2, stroke_fill=(31, 27, 22))
    d.text((70, 446), "GenRank.com이 6곳 AI에게 실제로 물은 조건 질문 53개", font=f(28), fill=(59, 52, 44))
    d.text((70, 490), "조건마다 달라지는 AI 추천 후보 · 종합 1위는 어디 갔나", font=f(28), fill=(59, 52, 44))
    d.text((70, 566), "pinuna.github.io/conditionmun · 출처: GenRank.com · 측정 주 " + WEEK, font=f(24), fill=(111, 102, 91))
    img.save(ROOT / "assets" / "og.png", optimize=True)
    # 주제별 공유 그림 (홈과 다른 그림)
    for t in DATA["topics"]:
        ti = Image.new("RGB", (W, H), (246, 241, 232))
        dd2 = ImageDraw.Draw(ti)
        dd2.ellipse((820, -200, 1420, 400), fill=(239, 231, 216))
        dd2.rounded_rectangle((70, 86, 82, 122), radius=6, fill=(217, 72, 43))
        dd2.text((100, 82), "조건문 · GenRank.com 조건 질문", font=f(26), fill=(217, 72, 43), stroke_width=1, stroke_fill=(217, 72, 43))
        dd2.text((62, 140), t["name"], font=f(120), fill=(31, 27, 22), stroke_width=4, stroke_fill=(31, 27, 22))
        dd2.text((70, 300), t.get("hook", ""), font=f(34), fill=(59, 52, 44))
        top = t["overall"][0]
        dd2.text((70, 372), "조건 없이 물으면 종합 1위  " + top["name"], font=f(34), fill=(31, 27, 22), stroke_width=1, stroke_fill=(31, 27, 22))
        labels = " · ".join(c["label"] for c in t["conditions"])
        # 두 줄로 접기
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
    (ROOT / "notes").mkdir(exist_ok=True)
    (ROOT / "notes" / "index.html").write_text(build_notes(), encoding="utf-8")
    (ROOT / "how").mkdir(exist_ok=True)
    (ROOT / "how" / "index.html").write_text(build_how(), encoding="utf-8")
    (ROOT / "404.html").write_text(build_404(), encoding="utf-8")
    build_conditions_js()
    build_sitemap(topics)
    build_og_and_icon()
    n = 1 + len(topics) + sum(len(t["conditions"]) for t in topics) + 1
    print(f"· 정적 페이지 {n}개 생성 (홈 1 · 주제 {len(topics)} · 조건 {sum(len(t['conditions']) for t in topics)} · 노트 1)")


if __name__ == "__main__":
    main()
