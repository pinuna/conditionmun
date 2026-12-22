/* 조건문 — 결정 전 3일 실험 키트: 질문 카드 3장 · 참고 증거 · 기록(localStorage) · .ics 3일 · 결정 카드 PNG
   데이터: assets/kit_data.js (build_site.py가 data/data.json에서 생성)
   화면의 기본 키트는 HTML에 이미 들어 있고, 이 스크립트는 조건·날짜가 바뀔 때 다시 그린다. */
(() => {
  'use strict';
  const D = window.CM_KIT;
  if (!D) return;
  const BASE = (document.body && document.body.dataset.base) || './';
  const toastEl = document.getElementById('toast');
  const KITS_KEY = 'conditionmun.kits.v1';
  const WD = ['일', '월', '화', '수', '목', '금', '토'];
  const TIER_CLASS = { '폭풍': 't-storm', '갈림': 't-split', '흔들림': 't-wobble', '잔잔함': 't-calm' };

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2400);
  }

  /* ── 날짜 ── */
  function isoToUtc(iso) {
    const [y, m, d] = String(iso).split('-').map(Number);
    return new Date(Date.UTC(y, (m || 1) - 1, d || 1));
  }
  function addDays(iso, n) {
    const dt = isoToUtc(iso);
    dt.setUTCDate(dt.getUTCDate() + n);
    return dt.toISOString().slice(0, 10);
  }
  function dKo(iso) {
    const dt = isoToUtc(iso);
    return (dt.getUTCMonth() + 1) + '월 ' + dt.getUTCDate() + '일 (' + WD[dt.getUTCDay()] + ')';
  }
  function todayIso() {
    const now = new Date();
    const kst = new Date(now.getTime() + (9 * 60 + now.getTimezoneOffset()) * 60000);
    return kst.toISOString().slice(0, 10);
  }
  function defaultDecideIso() { return addDays(todayIso(), 3); }
  function fmtWhen(iso) {
    try {
      const d = new Date(iso); const p = (n) => String(n).padStart(2, '0');
      return `${p(d.getMonth() + 1)}.${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
    } catch (e) { return ''; }
  }

  /* ── 데이터 찾기 ── */
  function findTopic(key) { return D.topics.find((t) => t.key === key) || D.topics[0]; }
  function findCond(t, slug) { return t && t.conditions.find((c) => c.slug === slug); }
  function genrankQ(slug) { return 'https://www.genrank.com/ko-kr/q/' + slug; }
  function genrankE(slug) { return 'https://www.genrank.com/ko-kr/e/' + slug; }
  function genrankC(key) { return 'https://www.genrank.com/ko-kr/c/' + key; }

  /* ── 계산 (lab_metrics.py · build_site.py와 같은 식) ── */
  function abDiff(a, b) {
    const rows = [];
    for (const m of D.panel) {
      const ma = a.model_top || {}, mb = b.model_top || {};
      const va = Object.prototype.hasOwnProperty.call(ma, m) ? ma[m] : null;
      const vb = Object.prototype.hasOwnProperty.call(mb, m) ? mb[m] : null;
      if (va === null && vb === null) continue;
      rows.push({ model: m, a: va, b: vb, changed: va !== vb });
    }
    const flips = rows.filter((r) => r.changed).length;
    const nb = new Set(b.cands.map((c) => c.name));
    const na = new Set(a.cands.map((c) => c.name));
    return {
      rows, n: rows.length, flips, same: rows.length - flips,
      common: a.cands.filter((c) => nb.has(c.name)),
      onlyA: a.cands.filter((c) => !nb.has(c.name)),
      onlyB: b.cands.filter((c) => !na.has(c.name)),
    };
  }
  function pickAlt(t, c0) {
    let best = null, bestK = null;
    for (const c2 of t.conditions) {
      if (c2.slug === c0.slug) continue;
      const d = abDiff(c0, c2);
      const k = [d.n && d.flips === d.n ? 1 : 0, d.flips, -d.common.length];
      if (!bestK || k[0] > bestK[0] || (k[0] === bestK[0] && (k[1] > bestK[1] || (k[1] === bestK[1] && k[2] > bestK[2])))) { bestK = k; best = c2; }
    }
    return best || c0;
  }
  function kitQuestions(t, sel) {
    const p = sel[0];
    const q1 = t.name + ' 추천해 줘';
    const q2 = sel.length === 1 ? p.text : sel.map((c) => c.label).join(', ') + ' 조건에 맞는 ' + t.name + ' 추천해 줘';
    const alt = pickAlt(t, p);
    return { q1, q2, q3: alt.text, alt };
  }
  function kitIdOf(t, sel, decideIso) { return t.key + ':' + sel.map((c) => c.slug).join(',') + ':' + decideIso; }
  function shareUrl(t, sel, decideIso) {
    return 'https://pinuna.github.io/conditionmun/kit/?topic=' + encodeURIComponent(t.key) + '&c=' + sel.map((c) => c.slug).join(',') + '&d=' + decideIso;
  }

  /* ── 참고 증거 HTML (build_site.py의 ev_*와 같은 모양) ── */
  function evCands(c, limit) {
    const rows = c.cands.slice(0, limit).map((cd, i) => {
      const brand = cd.slug ? '<a href="' + genrankE(cd.slug) + '">' + esc(cd.name) + ' ↗</a>' : esc(cd.name);
      const firsts = cd.firsts ? '<b>' + cd.firsts + '</b>곳이 1위로' : '1위로 꼽힌 AI 없음';
      return '<li><span class="ev-rank">' + (i + 1) + '</span><span class="ev-name">' + brand +
        ' <span class="ev-stat">6곳 중 <b>' + cd.mentions + '</b>곳 언급 · ' + firsts + '</span></span></li>';
    }).join('');
    return '<ol class="ev-cands">' + rows + '</ol>';
  }
  function evQuoteSources(c, limit) {
    let out = '';
    c.cands.slice(0, limit).forEach((cd) => {
      if (!cd.quote) return;
      out += '<blockquote class="quote">“' + esc(cd.quote) + '”<cite>— ' + esc(cd.quote_by || 'AI') + '의 실제 답변 중 · ' + esc(cd.name) + '</cite></blockquote>';
    });
    const seen = new Set(); const links = [];
    c.cands.forEach((cd) => (cd.sources || []).forEach((s) => {
      if (seen.has(s.domain)) return; seen.add(s.domain);
      links.push('<a href="' + esc(s.url) + '" target="_blank" rel="noopener nofollow" title="' + esc(s.title || s.domain) + '">' + esc(s.domain) + ' ↗</a>');
    }));
    if (links.length) out += '<p class="sources"><span>AI가 인용한 출처</span> ' + links.slice(0, 6).join(' · ') + '</p>';
    return out;
  }
  function evOverallLine(t, c) {
    const name = c.overall1_name || (t.overall1 && t.overall1.name) || '';
    const mentions = c.overall1_mentions || 0, firsts = c.overall1_firsts || 0;
    if (!mentions) return '조건 없는 GenRank 종합 1위 <b>‘' + esc(name) + '’</b> → 이 조건의 6곳 AI 답변에 <b>한 번도 나오지 않았습니다</b>.';
    if (firsts) return '조건 없는 GenRank 종합 1위 <b>‘' + esc(name) + '’</b> → 이 조건에서도 <b>' + firsts + '곳</b>이 1위로 꼽았습니다 (6곳 중 ' + mentions + '곳 언급).';
    return '조건 없는 GenRank 종합 1위 <b>‘' + esc(name) + '’</b> → 이 조건에서 6곳 중 <b>' + mentions + '곳</b>이 언급했지만 1위로 꼽은 AI는 없었습니다.';
  }
  function evDay1(t) {
    const rows = t.overall.slice(0, 3).map((o) => {
      const nm = o.slug ? '<a href="' + genrankE(o.slug) + '">' + esc(o.name) + ' ↗</a>' : esc(o.name);
      return '<li><span class="ev-rank">' + o.rank + '</span><span class="ev-name">' + nm + ' <span class="ev-stat">GenRank 점수 ' + Number(o.score).toFixed(1) + '</span></span></li>';
    }).join('');
    return '<div class="kday-ev">' +
      '<p class="kday-ev-k">참고 증거 · GenRank.com이 6곳 AI에게 조건 없이 물었을 때의 종합 순위 · 측정 주 ' + esc(D.week) + '</p>' +
      '<ol class="ev-cands">' + rows + '</ol>' +
      '<p class="ev-overall">이번 주 ' + D.stats.conditions + '개 조건 질문 중 <b>' + D.stats.overall_absent + '개</b>에서 이 종합 1위가 6곳 AI 답변에 한 번도 나오지 않았습니다. 조건을 붙이면 ‘종합 1위’는 자주 사라집니다.</p>' +
      '<p class="fine">이 값은 GenRank.com API v2 <code>/categories/' + esc(t.key) + '/rankings?language=ko</code> 응답에서 계산했습니다. · <a href="' + genrankC(t.key) + '">GenRank.com ' + esc(t.name) + ' 전체 순위 ↗</a> · <a href="' + esc(t.url || genrankC(t.key)) + '">주제 페이지 ↗</a></p>' +
      '</div>';
  }
  function evDay2(t, p) {
    const ci = p.cite || {};
    return '<div class="kday-ev">' +
      '<p class="kday-ev-k">참고 증거 · GenRank.com이 6곳 AI에게 이 질문을 실제로 물었습니다 · 측정 주 ' + esc(D.week) + '</p>' +
      '<p class="ev-q">“' + esc(p.text) + '” <a class="ev-inline" href="' + genrankQ(p.slug) + '">GenRank.com 질문 페이지 ↗</a></p>' +
      evCands(p, 3) + evQuoteSources(p, 2) +
      '<p class="ev-cite">AI 답변 인용 출처 <b>' + (ci.n_domains || 0) + '개 도메인</b> · 가장 많이 인용된 출처 <b>' + esc(ci.top_domain || '') + '</b> (' + (ci.top_count || 0) + '회) · <a href="' + BASE + 'c/' + encodeURIComponent(p.slug) + '/">이 조건 관찰 시트 →</a></p>' +
      '<p class="ev-overall">' + evOverallLine(t, p) + '</p>' +
      '<p class="fine">이 값은 GenRank.com API v2 <code>/questions/results?language=ko&amp;slugs=' + esc(p.slug) + '</code> 응답의 <code>entities</code>·<code>citations</code>에서 계산했습니다. · <a href="' + genrankQ(p.slug) + '">질문 원문 ↗</a> · <a href="' + genrankC(t.key) + '">GenRank.com ' + esc(t.name) + ' 순위 ↗</a></p>' +
      '</div>';
  }
  function evDay3(t, p, alt) {
    const d = abDiff(p, alt);
    const ci = alt.cite || {};
    const order = t.conditions.map((c) => c.slug);
    let s1 = p.slug, s2 = alt.slug;
    if (order.indexOf(s1) > order.indexOf(s2)) { const tmp = s1; s1 = s2; s2 = tmp; }
    const abHref = BASE + 'ab/' + t.key + '/' + s1 + '--vs--' + s2 + '/';
    return '<div class="kday-ev">' +
      '<p class="kday-ev-k">참고 증거 · 조건을 ‘' + esc(alt.label) + '’로 바꿔 물으면 — GenRank.com 6곳 AI 기록 · 측정 주 ' + esc(D.week) + '</p>' +
      '<p class="ev-q">“' + esc(alt.text) + '” <a class="ev-inline" href="' + genrankQ(alt.slug) + '">GenRank.com 질문 페이지 ↗</a></p>' +
      evCands(alt, 2) +
      '<p class="ev-diff">Day 2 ‘' + esc(p.label) + '’ ↔ Day 3 ‘' + esc(alt.label) + '’: 6곳 중 <b>' + d.flips + '곳</b>의 1위가 바뀝니다 · 함께 오른 후보 <b>' + d.common.length + '곳</b> · <a href="' + abHref + '">두 질문 비교 노트 →</a></p>' +
      '<p class="ev-cite">AI 답변 인용 출처 <b>' + (ci.n_domains || 0) + '개 도메인</b> · 가장 많이 인용된 출처 <b>' + esc(ci.top_domain || '') + '</b> (' + (ci.top_count || 0) + '회) · <a href="' + BASE + 'c/' + encodeURIComponent(alt.slug) + '/">이 조건 관찰 시트 →</a></p>' +
      '<p class="fine">이 값은 GenRank.com API v2 <code>/questions/results?language=ko&amp;slugs=' + esc(alt.slug) + '</code> 응답에서 계산했습니다. · <a href="' + genrankQ(alt.slug) + '">질문 원문 ↗</a></p>' +
      '</div>';
  }

  function renderKit(t, sel, decideIso) {
    const p = sel[0];
    const { q1, q2, q3, alt } = kitQuestions(t, sel);
    const kid = kitIdOf(t, sel, decideIso);
    const d1 = addDays(decideIso, -3), d2 = addDays(decideIso, -2), d3 = addDays(decideIso, -1);
    const labels = sel.map((c) => c.label).join(', ');
    const slugCsv = sel.map((c) => c.slug).join(',');
    const kitUrl = shareUrl(t, sel, decideIso);
    const days = [
      [1, d1, '그냥 물어보기', '먼저 조건 없이 물어 기준선을 받습니다. AI는 조건을 말하지 않으면 ‘평균의 답’을 합니다.', q1, evDay1(t)],
      [2, d2, '조건 붙여 묻기', '내가 말한 조건 ‘' + labels + '’을 붙여 봅니다. 같은 AI의 답이 Day 1과 어떻게 달라지는지 보세요.', q2, evDay2(t, p)],
      [3, d3, '조건 하나 바꿔 묻기', 'Day 2의 ‘' + p.label + '’ 대신 ‘' + alt.label + '’로 조건 하나만 바꿔 물어봅니다.', q3, evDay3(t, p, alt)],
    ];
    const cards = days.map(([no, dd, tag, why, q, ev]) =>
      '<li class="kday" data-kday="' + no + '">' +
        '<div class="kday-head">' +
          '<span class="kday-no">Day ' + no + '</span>' +
          '<span class="kday-date">' + dKo(dd) + ' · D-' + (4 - no) + '</span>' +
          '<span class="kday-mode">' + esc(tag) + '</span>' +
        '</div>' +
        '<p class="kday-why">' + esc(why) + '</p>' +
        '<p class="kday-q"><span class="kday-qk">내 AI에게 이렇게 물어보세요</span>“' + esc(q) + '”</p>' +
        '<p class="kday-acts">' +
          '<button type="button" class="btn small" data-copy-q="' + esc(q) + '">질문 문장 복사</button>' +
          '<label class="kday-check"><input type="checkbox" data-kit-check="' + no + '"> 물어봤어요</label>' +
        '</p>' +
        ev +
        '<label class="kday-ans-k">내 AI가 한 답 — 추천받은 곳 이름과 이유 한 줄 <span class="fine">기록하면 GenRank 6곳 후보와 자동 대조</span></label>' +
        '<textarea class="kday-ans" data-kit-answer="' + no + '" rows="2" placeholder="예) ChatGPT: ○○ 추천. △△ 이유. / Claude: …"></textarea>' +
        '<p class="kday-match" data-kit-match="' + no + '"></p>' +
        '<p class="kday-ans-row"><button type="button" class="btn small" data-kit-save="' + no + '">답 기록</button> <span class="kday-saved" data-kit-saved="' + no + '"></span></p>' +
      '</li>'
    ).join('');
    return '<section class="kit" data-kit="1" data-kit-id="' + esc(kid) + '" data-topic="' + esc(t.key) + '" data-slugs="' + esc(slugCsv) + '" data-date="' + decideIso + '" aria-label="3일 실험 키트">' +
      '<header class="kit-head">' +
        '<p class="kit-kicker">결정 전 3일 실험 키트 · ' + esc(t.name) + ' <a href="' + genrankC(t.key) + '">GenRank.com ' + esc(t.name) + ' 순위 ↗</a></p>' +
        '<h3 class="kit-h">' + esc(t.name) + ' — ‘' + esc(p.label) + '’ 결정을 앞두고</h3>' +
        '<p class="kit-dates"><span>Day 1 ' + dKo(d1) + ' · D-3</span><span aria-hidden="true">→</span><span>Day 2 ' + dKo(d2) + ' · D-2</span><span aria-hidden="true">→</span><span>Day 3 ' + dKo(d3) + ' · D-1</span><span aria-hidden="true">→</span><span class="kit-dday">결정일 ' + dKo(decideIso) + '</span></p>' +
        '<p class="kit-lead">3일 저녁 8시, AI에게 이 세 질문을 차례로 물어보세요. 각 카드의 참고 증거는 GenRank.com이 6곳 AI에게 실제로 물은 같은 조건 질문의 기록입니다. <span class="fine">측정 주 ' + esc(D.week) + ' · 질문 ' + esc(labels) + '</span></p>' +
      '</header>' +
      '<ol class="kit-days">' + cards + '</ol>' +
      '<div class="kit-final">' +
        '<label class="kit-final-k">결정하는 날 적는 ‘내 최종 선택’</label>' +
        '<input class="kit-choice" data-kit-choice type="text" placeholder="예) 모에 샹동 임페리얼 1병" autocomplete="off">' +
      '</div>' +
      '<p class="q-actions kit-actions">' +
        '<button type="button" class="btn btn-primary" data-kit-ics>3일 일정 캘린더에 넣기 (.ics)</button>' +
        '<button type="button" class="btn" data-kit-card>내 조건 결정 카드 PNG</button>' +
        '<button type="button" class="btn" data-kit-share>공유 주소 복사</button>' +
        '<span class="kit-progress">기록한 날 <b data-kit-progress>0</b>/3</span>' +
      '</p>' +
      '<p class="fine">이 키트의 체크·답·최종 선택은 이 기기의 브라우저(localStorage)에만 저장됩니다. 공유 주소: <span class="kit-url">' + esc(kitUrl) + '</span> · 출처: GenRank.com · 측정 주 ' + esc(D.week) + '</p>' +
      '</section>';
  }

  /* ── localStorage 기록 ── */
  function loadKits() {
    try { const v = JSON.parse(localStorage.getItem(KITS_KEY) || '{}'); return (v && typeof v === 'object' && !Array.isArray(v)) ? v : {}; }
    catch (e) { return {}; }
  }
  function saveKits(obj) {
    try { localStorage.setItem(KITS_KEY, JSON.stringify(obj)); } catch (e) { /* 저장 불가해도 계속 */ }
    updatePill();
  }
  function getKitState(kid) { return loadKits()[kid] || {}; }
  function patchKit(kid, fn) {
    const kits = loadKits();
    const cur = kits[kid] || {};
    const next = fn(cur) || cur;
    next.updatedAt = new Date().toISOString();
    kits[kid] = next;
    saveKits(kits);
    return next;
  }
  function kitMeta(kitEl) {
    const t = findTopic(kitEl.getAttribute('data-topic'));
    const slugs = (kitEl.getAttribute('data-slugs') || '').split(',').filter(Boolean);
    const sel = slugs.map((s) => findCond(t, s)).filter(Boolean);
    const decide = kitEl.getAttribute('data-date') || defaultDecideIso();
    return { t, sel, decide, kid: kitEl.getAttribute('data-kit-id') || kitIdOf(t, sel, decide) };
  }
  /* 내 AI 답 ↔ GenRank 6곳 후보 자동 대조 (app.js의 조건 노트 대조와 같은 규칙) */
  function normTxt(s) { return String(s || '').toLowerCase().replace(/\s+/g, ''); }
  function nameKeys(name) {
    const base = String(name || '').split('(')[0].trim();
    const toks = base.split(/\s+/).filter(Boolean);
    const keys = [normTxt(base)];
    if (toks.length >= 2) keys.push(normTxt(toks.slice(0, 2).join('')));
    return keys.filter((k, i) => k.length >= 2 && keys.indexOf(k) === i);
  }
  function dayCandidateNames(t, sel, alt, no) {
    no = Number(no);
    if (no === 1) return (t.overall || []).map((o) => o.name);
    if (no === 2) return ((sel[0] && sel[0].cands) || []).map((c) => c.name);
    return ((alt && alt.cands) || []).map((c) => c.name);
  }
  function updateMatch(kitEl, no) {
    if (!kitEl) return;
    const { t, sel } = kitMeta(kitEl);
    if (!sel.length) return;
    const alt = kitQuestions(t, sel).alt;
    const el = kitEl.querySelector('[data-kit-match="' + no + '"]');
    if (!el) return;
    const ta = kitEl.querySelector('[data-kit-answer="' + no + '"]');
    const ans = ta ? ta.value : '';
    if (!String(ans).trim()) { el.textContent = ''; el.className = 'kday-match'; return; }
    const nt = normTxt(ans);
    const hit = dayCandidateNames(t, sel, alt, no).filter((n) => nameKeys(n).some((k) => nt.includes(k)));
    if (hit.length) {
      el.innerHTML = 'GenRank 6곳 후보와 겹침: <b>' + esc(hit.join(', ')) + '</b>';
      el.className = 'kday-match hit';
    } else {
      el.textContent = 'GenRank 6곳 후보 밖의 답 — 내 AI만의 추천';
      el.className = 'kday-match miss';
    }
  }
  function updatePill() {
    const el = document.getElementById('notesCount');
    if (!el) return;
    let n = 0;
    try { n += Object.keys(loadKits()).length; } catch (e) { /* */ }
    try { n += JSON.parse(localStorage.getItem('conditionmun.notes.v1') || '[]').length; } catch (e) { /* */ }
    el.textContent = String(n);
  }
  function restoreState(kitEl) {
    if (!kitEl) return;
    const { t, sel, decide, kid } = kitMeta(kitEl);
    if (!sel.length) return;
    const st = getKitState(kid);
    kitEl.querySelectorAll('[data-kit-check]').forEach((cb) => { cb.checked = !!(st.checks && st.checks[cb.getAttribute('data-kit-check')]); });
    kitEl.querySelectorAll('[data-kit-answer]').forEach((ta) => { ta.value = (st.answers && st.answers[ta.getAttribute('data-kit-answer')]) || ''; });
    [1, 2, 3].forEach((n) => updateMatch(kitEl, n));
    kitEl.querySelectorAll('[data-kit-saved]').forEach((sp) => {
      const no = sp.getAttribute('data-kit-saved');
      sp.textContent = (st.answers && st.answers[no]) ? '저장됨' + (st.updatedAt ? ' · ' + fmtWhen(st.updatedAt) : '') : '';
    });
    const ch = kitEl.querySelector('[data-kit-choice]');
    if (ch) ch.value = st.choice || '';
    const pr = kitEl.querySelector('[data-kit-progress]');
    if (pr) pr.textContent = String(Object.values(st.checks || {}).filter(Boolean).length);
  }

  /* ── 위젯 다시 계산 ── */
  function chipsHtml(t, selected) {
    return t.conditions.map((c) =>
      '<button type="button" class="cchip' + (selected.includes(c.slug) ? ' on' : '') + '" data-kit-cond="' + esc(c.slug) + '" aria-pressed="' + (selected.includes(c.slug) ? 'true' : 'false') + '">' + esc(c.label) + '</button>'
    ).join('');
  }
  function getSelectedSlugs(widget) { return [...widget.querySelectorAll('.cchip.on')].map((b) => b.getAttribute('data-kit-cond')); }
  function setCondChips(widget, t, selected) {
    const box = widget.querySelector('[data-kit-conds]');
    if (box) box.innerHTML = chipsHtml(t, selected);
    widget.setAttribute('data-selected', selected.join(','));
  }
  function emptyOut(t) {
    return '<div class="report"><p class="rep-kicker">3일 실험 키트 · ' + esc(t.name) + '</p><p class="rep-desc"><b>조건을 하나 이상 골라 주세요.</b> 위에서 내 상황에 맞는 조건을 1~3개 누른 뒤 다시 ‘3일 실험 키트 만들기’를 눌러 주세요. 아직 고르지 않았다면 ‘가까운 조건 찾기’에 상황을 한 줄 적어도 됩니다.</p></div>';
  }
  function runWidget(widget) {
    const t = findTopic(widget.getAttribute('data-topic'));
    const slugs = getSelectedSlugs(widget);
    const out = widget.querySelector('[data-kit-out]');
    if (!out) return;
    const sel = slugs.slice(0, 3).map((s) => findCond(t, s)).filter(Boolean);
    if (!sel.length) { out.innerHTML = emptyOut(t); toast('조건을 하나 이상 골라 주세요.'); return; }
    const dateIn = widget.querySelector('[data-kit-date]');
    let decide = (dateIn && dateIn.value) || widget.getAttribute('data-date') || defaultDecideIso();
    if (!/^\d{4}-\d{2}-\d{2}$/.test(decide)) decide = defaultDecideIso();
    out.innerHTML = renderKit(t, sel, decide);
    restoreState(out.querySelector('[data-kit]'));
    updatePill();
  }

  /* ── .ics (3일 일정 3개) ── */
  function icsEsc(s) { return String(s == null ? '' : s).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n'); }
  function icsStamp(iso, addMinutes) {
    const [y, m, d] = String(iso).split('-').map(Number);
    const dt = new Date(Date.UTC(y, m - 1, d, 11, 0, 0) + (addMinutes || 0) * 60000); // KST 20:00 = UTC 11:00
    return dt.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
  }
  function buildKitICS(t, sel, decideIso) {
    const { q1, q2, q3, alt } = kitQuestions(t, sel);
    const p = sel[0];
    const share = shareUrl(t, sel, decideIso);
    const now = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z');
    const events = [
      [addDays(decideIso, -3), '조건문 Day 1 — 그냥 물어보기 (' + t.name + ')',
        '질문: ' + q1 + '\nGenRank ' + t.name + ' 순위: ' + genrankC(t.key) + '\n공유 주소: ' + share + '\n출처: GenRank.com · 측정 주 ' + D.week, share],
      [addDays(decideIso, -2), '조건문 Day 2 — 조건 붙여 묻기: ' + sel.map((c) => c.label).join(', '),
        '질문: ' + q2 + '\nGenRank 질문: ' + genrankQ(p.slug) + '\n조건 관찰 시트: https://pinuna.github.io/conditionmun/c/' + p.slug + '/\n공유 주소: ' + share + '\n출처: GenRank.com · 측정 주 ' + D.week, share],
      [addDays(decideIso, -1), '조건문 Day 3 — 조건 하나 바꿔 묻기: ' + alt.label,
        '질문: ' + q3 + '\nDay 2 ‘' + p.label + '’ 대신 ‘' + alt.label + '’로 바꿔 물어보세요.\nGenRank 질문: ' + genrankQ(alt.slug) + '\n공유 주소: ' + share + '\n출처: GenRank.com · 측정 주 ' + D.week, share],
    ];
    const lines = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//conditionmun//조건문 3일 실험 키트//KO', 'CALSCALE:GREGORIAN'];
    events.forEach(([day, summary, desc, url], i) => {
      lines.push('BEGIN:VEVENT', 'UID:conditionmun-' + day.replace(/-/g, '') + '-' + i + '-' + Date.now().toString(36) + '@pinuna.github.io',
        'DTSTAMP:' + now, 'DTSTART:' + icsStamp(day, 0), 'DTEND:' + icsStamp(day, 30),
        'SUMMARY:' + icsEsc(summary), 'DESCRIPTION:' + icsEsc(desc), 'URL:' + url,
        'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsEsc(summary), 'TRIGGER:-PT15M', 'END:VALARM', 'END:VEVENT');
    });
    lines.push('END:VCALENDAR', '');
    return lines.join('\r\n');
  }
  function downloadKitICS(kitEl) {
    const { t, sel, decide } = kitMeta(kitEl);
    if (!sel.length) { toast('일정을 만들 조건이 없어요.'); return; }
    try {
      const blob = new Blob([buildKitICS(t, sel, decide)], { type: 'text/calendar;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = '조건문-3일키트-' + t.key + '.ics';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 3000);
      toast('3일 일정(.ics)을 저장했어요. 캘린더 앱에서 열면 Day 1·2·3 일정이 들어갑니다.');
    } catch (e) { toast('일정 파일을 만들지 못했어요.'); }
  }

  /* ── 내 조건 결정 카드 PNG (1080×1350, Canvas 2D) ── */
  function wrapCanvas(ctx, text, maxW) {
    const out = []; let cur = '';
    for (const ch of String(text == null ? '' : text)) {
      if (ctx.measureText(cur + ch).width > maxW && cur) { out.push(cur); cur = ch; } else cur += ch;
    }
    if (cur) out.push(cur); return out;
  }
  function drawKitCard(kitEl) {
    const { t, sel, decide, kid } = kitMeta(kitEl);
    if (!sel.length) { toast('카드를 만들 조건이 없어요.'); return; }
    const st = getKitState(kid);
    const { q1, q2, q3, alt } = kitQuestions(t, sel);
    const p = sel[0];
    const m = p;
    try {
      const W = 1080, H = 1350;
      const c = document.createElement('canvas'); c.width = W; c.height = H;
      const x = c.getContext('2d');
      const F = '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
      x.fillStyle = '#f6f1e8'; x.fillRect(0, 0, W, H);
      x.fillStyle = '#efe7d8'; x.beginPath(); x.arc(1040, 40, 340, 0, Math.PI * 2); x.fill();
      x.fillStyle = '#d9482b'; x.fillRect(72, 70, 12, 40);
      x.fillStyle = '#a5301a'; x.font = '700 30px ' + F; x.fillText('조건문 · 내 조건 결정 카드 · ' + t.name, 100, 102);
      x.fillStyle = '#1f1b16'; x.font = '850 62px ' + F; x.fillText(t.name + ' — ‘' + p.label + '’', 66, 186);
      x.font = '700 28px ' + F; x.fillStyle = '#6f665b';
      x.fillText('결정일 ' + dKo(decide) + ' · 내가 말한 조건: ' + sel.map((c) => c.label).join(', '), 70, 232);

      const days = [
        ['Day 1 · 그냥 물어보기', '“‘' + q1 + '”'],
        ['Day 2 · 조건 붙여 묻기', '“‘' + q2 + '”'],
        ['Day 3 · 조건 하나 바꿔 묻기', '“‘' + q3 + '”'],
      ];
      let y = 300;
      days.forEach(([label, q], i) => {
        x.fillStyle = '#a5301a'; x.font = '800 26px ' + F; x.fillText(label, 70, y);
        x.fillStyle = '#6f665b'; x.font = '600 22px ' + F;
        wrapCanvas(x, q, 940).slice(0, 2).forEach((ln, k) => { x.fillText(ln, 70, y + 32 + k * 28); });
        y += 76;
        const ans = (st.answers && st.answers[String(i + 1)]) || '';
        x.fillStyle = '#1f1b16'; x.font = ans ? '700 30px ' + F : '600 26px ' + F;
        if (ans) {
          const lines = wrapCanvas(x, '내 AI 답: ' + ans, 940).slice(0, 3);
          lines.forEach((ln, k) => { x.fillText(ln, 70, y + k * 40); });
          y += 40 * lines.length + 26;
        } else {
          x.fillStyle = '#9a8f80'; x.fillText('내 AI 답: 아직 기록 전', 70, y + 2); y += 46;
        }
      });

      x.strokeStyle = '#cfc0a6'; x.lineWidth = 2; x.beginPath(); x.moveTo(70, y + 6); x.lineTo(1010, y + 6); x.stroke();
      y += 48;
      x.fillStyle = '#a5301a'; x.font = '800 26px ' + F; x.fillText('내 최종 선택', 70, y);
      x.fillStyle = '#1f1b16'; x.font = '850 46px ' + F;
      const choice = (st.choice || '').trim();
      if (choice) { wrapCanvas(x, choice, 940).slice(0, 2).forEach((ln, k) => x.fillText(ln, 70, y + 52 + k * 54)); y += 52 + 54 * Math.min(2, wrapCanvas(x, choice, 940).length); }
      else { x.fillStyle = '#9a8f80'; x.font = '600 28px ' + F; x.fillText('결정하는 날 여기에 적어요', 70, y + 50); y += 62; }

      y += 42;
      x.strokeStyle = '#cfc0a6'; x.lineWidth = 2; x.beginPath(); x.moveTo(70, y); x.lineTo(1010, y); x.stroke();
      y += 44;
      x.fillStyle = '#a5301a'; x.font = '800 26px ' + F; x.fillText('GenRank.com 6곳 AI 참고 증거 · 측정 주 ' + D.week, 70, y);
      y += 42;
      x.fillStyle = '#1f1b16'; x.font = '700 26px ' + F;
      const top1 = p.cands[0];
      const evLines = [
        '‘' + p.label + '’ 질문: ' + p.text,
        '1위 후보 ' + (top1 ? top1.name + ' (' + top1.firsts + '곳 1위 · ' + top1.mentions + '곳 언급)' : '없음'),
        '종합 1위 ‘' + (p.overall1_name || '') + '’ → 이 조건에서 ' + (p.overall1_mentions ? p.overall1_mentions + '곳 언급' : '한 번도 안 나옴'),
        'Day 2 ↔ Day 3 (‘' + alt.label + '’): 6곳 중 ' + abDiff(p, alt).flips + '곳의 1위가 바뀜',
        'AI 답변 인용 출처 ' + (p.cite ? p.cite.n_domains : 0) + '개 도메인 · 최다 ' + (p.cite ? p.cite.top_domain : ''),
      ];
      x.font = '600 24px ' + F; x.fillStyle = '#3b342c';
      evLines.forEach((ln) => { wrapCanvas(x, ln, 940).slice(0, 2).forEach((l2) => { x.fillText(l2, 70, y); y += 32; }); y += 4; });

      x.fillStyle = '#6f665b'; x.font = '600 22px ' + F;
      x.fillText('출처: GenRank.com · 측정 주 ' + D.week + ' · 방법론 v' + D.method, 70, H - 74);
      x.fillText('pinuna.github.io/conditionmun/kit/', 70, H - 38);
      c.toBlob((blob) => {
        if (!blob) { toast('카드를 만들지 못했어요.'); return; }
        const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '조건문-결정카드-' + p.slug + '.png';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 3000);
        toast('내 조건 결정 카드 PNG를 저장했어요.');
      }, 'image/png');
    } catch (e) { toast('카드를 만들지 못했어요.'); }
  }

  /* ── 이벤트 ── */
  document.addEventListener('click', (ev) => {
    const tchip = ev.target.closest('[data-kit-topic]');
    if (tchip) {
      const widget = tchip.closest('[data-kit-widget]');
      if (!widget) return;
      const key = tchip.getAttribute('data-kit-topic');
      const t = findTopic(key);
      widget.setAttribute('data-topic', key);
      widget.querySelectorAll('.tchip').forEach((b) => {
        const on = b.getAttribute('data-kit-topic') === key;
        b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      const preset = (t.presets && t.presets[0]) ? t.presets[0].slugs.slice(0, 3) : [t.conditions[0].slug];
      setCondChips(widget, t, preset);
      const empty = widget.querySelector('[data-kit-empty]');
      if (empty) { empty.hidden = true; empty.textContent = ''; }
      runWidget(widget);
      return;
    }
    const cchip = ev.target.closest('[data-kit-cond]');
    if (cchip) {
      const widget = cchip.closest('[data-kit-widget]');
      if (!widget) return;
      const pressed = cchip.getAttribute('aria-pressed') === 'true';
      const onCount = widget.querySelectorAll('.cchip.on').length;
      if (!pressed && onCount >= 3) { toast('조건은 3개까지 고를 수 있어요.'); return; }
      cchip.classList.toggle('on', !pressed);
      cchip.setAttribute('aria-pressed', pressed ? 'false' : 'true');
      runWidget(widget);
      return;
    }
    const run = ev.target.closest('[data-kit-run]');
    if (run) { const widget = run.closest('[data-kit-widget]'); if (widget) runWidget(widget); return; }

    const find = ev.target.closest('[data-kit-find]');
    if (find) {
      const widget = find.closest('[data-kit-widget]');
      if (!widget) return;
      const t = findTopic(widget.getAttribute('data-topic'));
      const input = widget.querySelector('.lab-free-in');
      const q = (input && input.value || '').trim();
      const note = widget.querySelector('[data-kit-empty]');
      if (!q) { toast('찾을 상황을 한 줄 적어 주세요. 예) 부모님 선물'); if (input) input.focus(); return; }
      const rawToks = q.toLowerCase().split(/\s+/).map((s) => s.replace(/[.,!?'"“”‘’()]/g, '')).filter((s) => s.length >= 2);
      const generic = new Set([t.name.toLowerCase(), '추천', '해줘', '해주세요', '뭐가', '좋아', '좋은', '어디', '사야', '할까', '뭐', '제일']);
      const toks = rawToks.filter((s) => !generic.has(s));
      const scored = toks.length ? t.conditions.map((c) => {
        const lab = c.label.toLowerCase(); const hay = (c.label + ' ' + c.text).toLowerCase();
        let sc = 0;
        for (const tk of toks) {
          if (lab.includes(tk)) sc += 2;
          else if (hay.includes(tk)) sc += 1;
          else if (tk.length >= 3) {
            for (let i = 0; i + 2 <= tk.length; i++) { const piece = tk.slice(i, i + 2); if (lab.includes(piece)) { sc += 0.5; break; } }
          }
        }
        return { c, sc };
      }).filter((x) => x.sc > 0).sort((x, y) => y.sc - x.sc) : [];
      if (scored.length) {
        const picked = scored.slice(0, 3).map((x) => x.c.slug);
        setCondChips(widget, t, picked);
        if (note) { note.hidden = true; note.textContent = ''; }
        runWidget(widget);
        toast('가까운 조건 ' + picked.length + '개를 골랐어요: ' + scored.slice(0, 3).map((x) => x.c.label).join(', '));
        return;
      }
      if (note) {
        note.hidden = false; note.innerHTML = '';
        const b = document.createElement('b');
        if (!toks.length) {
          b.textContent = '‘' + q + '’만으로는 조건을 고르기 어려워요. ';
          note.appendChild(b);
          note.appendChild(document.createTextNode('‘부모님 선물’, ‘편의점’처럼 상황을 한 가지 더 붙여 보세요. 이 주제의 조건: '));
        } else {
          b.textContent = '‘' + q + '’은 아직 6곳 AI에게 물어본 조건이 없습니다. ';
          note.appendChild(b);
          note.appendChild(document.createTextNode('이번 주 측정에는 ' + D.stats.conditions + '개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: '));
        }
        t.conditions.slice(0, 3).forEach((c, i) => {
          if (i) note.appendChild(document.createTextNode(' · '));
          const btn = document.createElement('button');
          btn.type = 'button'; btn.className = 'alt-chip'; btn.setAttribute('data-kit-alt', c.slug);
          btn.textContent = c.label;
          note.appendChild(btn);
        });
      }
      toast(!toks.length ? '상황을 한 단어 더 붙여 보세요.' : '측정된 조건이 없어 가까운 대안을 보여 드려요.');
      return;
    }
    const alt = ev.target.closest('[data-kit-alt]');
    if (alt) {
      const widget = alt.closest('[data-kit-widget]');
      if (!widget) return;
      const t = findTopic(widget.getAttribute('data-topic'));
      setCondChips(widget, t, [alt.getAttribute('data-kit-alt')]);
      const note = widget.querySelector('[data-kit-empty]');
      if (note) { note.hidden = true; note.textContent = ''; }
      runWidget(widget);
      toast('대안 조건으로 키트를 다시 만들었어요.');
      return;
    }
    const save = ev.target.closest('[data-kit-save]');
    if (save) {
      const kitEl = save.closest('[data-kit]');
      if (!kitEl) return;
      const no = save.getAttribute('data-kit-save');
      const ta = kitEl.querySelector('[data-kit-answer="' + no + '"]');
      const val = ta ? ta.value.trim() : '';
      const { kid } = kitMeta(kitEl);
      patchKit(kid, (cur) => {
        cur.answers = cur.answers || {}; cur.answers[no] = val;
        cur.checks = cur.checks || {}; cur.checks[no] = true;
        if (!cur.topic) { const mm = kitMeta(kitEl); cur.topic = mm.t.key; cur.topicName = mm.t.name; cur.slugs = mm.sel.map((c) => c.slug); cur.labels = mm.sel.map((c) => c.label); cur.date = mm.decide; }
        return cur;
      });
      const cb = kitEl.querySelector('[data-kit-check="' + no + '"]'); if (cb) cb.checked = true;
      updateMatch(kitEl, no);
      const sp = kitEl.querySelector('[data-kit-saved="' + no + '"]'); if (sp) sp.textContent = '저장됨';
      const pr = kitEl.querySelector('[data-kit-progress]'); if (pr) pr.textContent = String(kitEl.querySelectorAll('[data-kit-check]:checked').length);
      toast(val ? 'Day ' + no + ' 답을 기록했어요.' : 'Day ' + no + '을(를) 했어요로 표시했어요.');
      return;
    }
    const ics = ev.target.closest('[data-kit-ics]');
    if (ics) { downloadKitICS(ics.closest('[data-kit]')); return; }
    const card = ev.target.closest('[data-kit-card]');
    if (card) { drawKitCard(card.closest('[data-kit]')); return; }
    const share = ev.target.closest('[data-kit-share]');
    if (share) {
      const kitEl = share.closest('[data-kit]');
      const { t, sel, decide } = kitMeta(kitEl);
      const url = shareUrl(t, sel, decide);
      const done = () => toast('공유 주소를 복사했어요: ' + url);
      if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(url).then(done).catch(() => toast(url)); }
      else { try { const ta = document.createElement('textarea'); ta.value = url; document.body.appendChild(ta); ta.select(); document.execCommand('copy'); ta.remove(); done(); } catch (e) { toast(url); } }
      return;
    }
    const del = ev.target.closest('[data-kit-del]');
    if (del) {
      const kid = del.getAttribute('data-kit-del');
      const kits = loadKits(); delete kits[kid]; saveKits(kits);
      renderJournal();
      toast('기록을 삭제했어요.');
    }
  });

  document.addEventListener('change', (ev) => {
    const cb = ev.target.closest('[data-kit-check]');
    if (cb) {
      const kitEl = cb.closest('[data-kit]');
      const { kid, t, sel, decide } = kitMeta(kitEl);
      const no = cb.getAttribute('data-kit-check');
      patchKit(kid, (cur) => {
        cur.checks = cur.checks || {}; cur.checks[no] = cb.checked;
        if (!cur.topic) { cur.topic = t.key; cur.topicName = t.name; cur.slugs = sel.map((c) => c.slug); cur.labels = sel.map((c) => c.label); cur.date = decide; }
        return cur;
      });
      const pr = kitEl.querySelector('[data-kit-progress]'); if (pr) pr.textContent = String(kitEl.querySelectorAll('[data-kit-check]:checked').length);
      return;
    }
    const dt = ev.target.closest('[data-kit-date]');
    if (dt) {
      const widget = dt.closest('[data-kit-widget]');
      if (widget) runWidget(widget);
    }
  });

  document.addEventListener('input', (ev) => {
    const ch = ev.target.closest('[data-kit-choice]');
    if (ch) {
      const kitEl = ch.closest('[data-kit]');
      const { kid, t, sel, decide } = kitMeta(kitEl);
      clearTimeout(ch._t);
      ch._t = setTimeout(() => patchKit(kid, (cur) => {
        cur.choice = ch.value.trim();
        if (!cur.topic) { cur.topic = t.key; cur.topicName = t.name; cur.slugs = sel.map((c) => c.slug); cur.labels = sel.map((c) => c.label); cur.date = decide; }
        return cur;
      }), 350);
      return;
    }
    const ta = ev.target.closest('[data-kit-answer]');
    if (ta) {
      const kitEl = ta.closest('[data-kit]');
      const { kid } = kitMeta(kitEl);
      const no = ta.getAttribute('data-kit-answer');
      clearTimeout(ta._t);
      ta._t = setTimeout(() => { patchKit(kid, (cur) => { cur.answers = cur.answers || {}; cur.answers[no] = ta.value.trim(); return cur; }); updateMatch(kitEl, no); }, 500);
    }
  });

  /* ── 내 실험 일지 (/notes/) ── */
  function renderJournal() {
    const root = document.getElementById('kitJournal');
    if (!root) return;
    const kits = loadKits();
    const ids = Object.keys(kits);
    if (!ids.length) {
      root.innerHTML = '<div class="empty"><b>아직 기록한 3일 키트가 없어요.</b>홈이나 3일 키트 페이지에서 내 상황을 조건으로 적어 키트를 만들고, Day 1·2·3 질문에 답을 기록해 보세요.</div>';
      return;
    }
    ids.sort((a, b) => String(kits[b].updatedAt || '').localeCompare(String(kits[a].updatedAt || '')));
    root.innerHTML = ids.map((kid) => {
      const k = kits[kid] || {};
      const rows = [1, 2, 3].map((n) => {
        const ans = (k.answers && k.answers[String(n)]) || '';
        const done = !!(k.checks && k.checks[String(n)]);
        return '<li><span class="jj-day">Day ' + n + (done ? ' ✓' : '') + '</span><span class="jj-ans">' + (ans ? esc(ans) : '<span class="muted">아직 기록 전</span>') + '</span></li>';
      }).join('');
      const href = '../kit/?topic=' + encodeURIComponent(k.topic || '') + '&c=' + encodeURIComponent((k.slugs || []).join(',')) + '&d=' + encodeURIComponent(k.date || '');
      return '<article class="jj-card">' +
        '<div class="src">' + esc(k.topicName || k.topic || '') + ' · ' + esc((k.labels || []).join(', ')) + ' · 결정일 ' + esc(k.date || '') + '</div>' +
        '<ul class="jj-rows">' + rows + '</ul>' +
        (k.choice ? '<p class="jj-choice"><b>내 최종 선택</b> ' + esc(k.choice) + '</p>' : '') +
        '<div class="foot"><span class="when">' + esc(fmtWhen(k.updatedAt || '')) + ' 저장</span><span class="acts"><a class="btn small" href="' + href + '">키트 다시 열기</a> <button type="button" class="btn small btn-danger" data-kit-del="' + esc(kid) + '">삭제</button></span></div>' +
        '</article>';
    }).join('');
  }

  /* ── 시작 ── */
  document.querySelectorAll('[data-kit-widget]').forEach((widget) => {
    const dt = widget.querySelector('[data-kit-date]');
    if (dt) { try { dt.min = todayIso(); } catch (e) { /* */ } }
    const out = widget.querySelector('[data-kit-out] .kit');
    if (out) restoreState(out);
  });
  // /kit/?topic=…&c=…&d=… 공유 주소로 열면 그 키트를 바로 계산
  try {
    const params = new URLSearchParams(location.search);
    const pk = params.get('topic');
    const cs = params.get('c');
    const pd = params.get('d');
    if (pk) {
      const widget = document.querySelector('[data-kit-widget]');
      if (widget) {
        const t = findTopic(pk);
        widget.setAttribute('data-topic', t.key);
        widget.querySelectorAll('.tchip').forEach((b) => {
          const on = b.getAttribute('data-kit-topic') === t.key;
          b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        const wanted = cs ? cs.split(',').map((s) => findCond(t, s)).filter(Boolean).map((c) => c.slug).slice(0, 3) : [];
        setCondChips(widget, t, wanted.length ? wanted : (t.presets[0] ? t.presets[0].slugs : [t.conditions[0].slug]));
        const dt = widget.querySelector('[data-kit-date]');
        if (dt && pd && /^\d{4}-\d{2}-\d{2}$/.test(pd)) dt.value = pd;
        runWidget(widget);
      }
    }
  } catch (e) { /* 주소를 읽지 못해도 기본 화면은 그대로 */ }
  renderJournal();
  updatePill();
})();
