/* 조건문 실험실 — 조건 민감도 처방전 · 조건 A/B 맞대결 · 실험 일정(.ics)
   데이터: assets/lab_data.js (build_site.py가 data/data.json에서 생성) */
(() => {
  'use strict';
  const D = window.CM_LAB;
  if (!D) return;
  const BASE = (document.body && document.body.dataset.base) || './';
  const toastEl = document.getElementById('toast');
  const TIER_CLASS = { '폭풍': 't-storm', '갈림': 't-split', '흔들림': 't-wobble', '잔잔함': 't-calm' };
  const TIER_DESC = D.tiers || {};

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  let toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2400);
  }

  function tierOf(score) {
    if (score >= 85) return '폭풍';
    if (score >= 65) return '갈림';
    if (score >= 40) return '흔들림';
    return '잔잔함';
  }
  function findTopic(key) { return D.topics.find((t) => t.key === key) || D.topics[0]; }
  function findCond(t, slug) { return t && t.conditions.find((c) => c.slug === slug); }
  function topicOrder(t) { return t.conditions.map((c) => c.slug); }
  function abHref(t, a, b) {
    const order = topicOrder(t);
    let s1 = a.slug, s2 = b.slug;
    if (order.indexOf(s1) > order.indexOf(s2)) { const tmp = s1; s1 = s2; s2 = tmp; }
    return BASE + 'ab/' + t.key + '/' + s1 + '--vs--' + s2 + '/';
  }

  /* ── 계산 (lab_metrics.py와 같은 식) ── */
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
  function verdictWord(d) {
    if (d.n && d.flips === d.n) return '모두 바뀜';
    if (d.flips * 2 > d.n) return '대부분 바뀜';
    if (d.flips * 2 === d.n) return '절반 바뀜';
    return '거의 그대로';
  }
  function aggregate(ms) {
    const n = ms.length;
    const score = Math.round(ms.reduce((s, m) => s + m.score, 0) / n);
    let most = ms[0], least = ms[0];
    for (const m of ms) {
      if (m.score > most.score) most = m;
      if (m.score < least.score) least = m;
    }
    return { score, tier: tierOf(score), n, vanish_n: ms.filter((m) => m.overall1_vanish).length, most, least };
  }
  function pickAbPair(t, sel) {
    if (sel.length >= 2) {
      const order = topicOrder(t);
      const ranked = [...sel].sort((x, y) => (y.score - x.score) || (order.indexOf(x.slug) - order.indexOf(y.slug)));
      const a = ranked[0];
      let b = null;
      for (let i = ranked.length - 1; i >= 0; i--) { if (ranked[i].slug !== a.slug) { b = ranked[i]; break; } }
      if (b) return [a, b];
    }
    const c0 = sel[0];
    let best = null, bestK = null;
    for (const c2 of t.conditions) {
      if (c2.slug === c0.slug) continue;
      const d = abDiff(c0, c2);
      const k = [d.n && d.flips === d.n ? 1 : 0, d.flips, -d.common.length];
      if (!bestK || k[0] > bestK[0] || (k[0] === bestK[0] && (k[1] > bestK[1] || (k[1] === bestK[1] && k[2] > bestK[2])))) { bestK = k; best = c2; }
    }
    return [c0, best || c0];
  }

  /* ── 처방 리포트 HTML (build_site.py의 render_report와 같은 모양) ── */
  function renderReport(t, sel) {
    const agg = aggregate(sel);
    const most = agg.most;
    const [a, b] = pickAbPair(t, sel);
    const d = abDiff(a, b);
    const o1name = t.overall1.name;
    const which = agg.vanish_n === 0 ? '고른 조건 모두에서' : '고른 ' + agg.n + '개 조건 중 <b>' + agg.vanish_n + '개</b>에서';
    const o1Line = agg.vanish_n
      ? '종합 1위 ‘' + esc(o1name) + '’가 ' + which + ' 6곳 AI 답변에 한 번도 나오지 않았습니다. 검색 1위가 내 조건의 답은 아닙니다.'
      : '종합 1위 ‘' + esc(o1name) + '’는 고른 조건 모두에서 6곳 답변에 남아 있었습니다. 그래도 AI가 꼽은 다른 후보도 함께 보세요.';
    const o1Fact = agg.vanish_n
      ? '<b>‘' + esc(o1name) + '’</b> — ' + which + ' 6곳 답변에 나오지 않음'
      : '<b>‘' + esc(o1name) + '’</b> — 고른 조건 모두에서 6곳 답변에 살아남음';
    let rx1;
    if (agg.tier === '폭풍') rx1 = '6곳 AI의 1위가 거의 다 갈립니다. 한 AI의 답을 정답처럼 쓰지 말고, 아래 질문 문장을 AI 두 곳 이상에 똑같이 물어 겹치는 후보를 고르세요.';
    else if (agg.tier === '갈림') rx1 = 'AI마다 1위가 갈립니다. 가장 예민한 ‘' + esc(most.label) + '’ 조건을 붙인 질문 문장을 두 곳 이상 AI에 물어, 겹치는 후보부터 보세요.';
    else if (agg.tier === '흔들림') rx1 = 'AI가 조금씩 갈립니다. 가장 예민한 ‘' + esc(most.label) + '’(' + most.score + '점) 조건을 하나 더 구체적으로 바꿔 다시 물어보세요.';
    else rx1 = '6곳 AI가 비슷하게 답하는 조건입니다. 이 조건만으로는 AI 차이를 보기 어려우니, 다른 조건을 하나 더 붙여 보세요.';
    const rx3 = '맞대결 추천: ‘' + esc(a.label) + '’ ↔ ‘' + esc(b.label) + '’ — 1위 후보를 꼽은 AI ' + d.n + '곳 중 ' + d.flips + '곳의 1위가 바뀝니다. 함께 오른 후보 ' + d.common.length + '곳.';
    const question = sel.map((c) => c.label).join(', ') + ' 조건에 맞는 ' + t.name + ' 추천해 줘';
    const slugs = sel.map((c) => c.slug).join(',');
    const condLinks = sel.map((c) => '<a href="' + BASE + 'c/' + encodeURIComponent(c.slug) + '/">' + esc(c.label) + '</a>').join(' · ');
    const labHref = BASE + 'lab/?topic=' + encodeURIComponent(t.key) + '&c=' + encodeURIComponent(slugs);
    return '<div class="report" data-report="' + esc(t.key) + ':' + esc(slugs) + '">' +
      '<p class="rep-kicker">조건 처방전 · ' + esc(t.name) + '</p>' +
      '<p class="rep-score"><span class="rep-num">' + agg.score + '</span><span class="rep-of">/100</span><span class="rep-tier ' + (TIER_CLASS[agg.tier] || '') + '">' + esc(agg.tier) + '</span></p>' +
      '<p class="rep-desc">' + esc(TIER_DESC[agg.tier] || '') + '</p>' +
      '<p class="rep-conds"><span class="rep-k">고른 조건 ' + agg.n + '개</span> ' + condLinks + ' <span class="rep-arrow">→</span> “' + esc(question) + '”</p>' +
      '<ul class="rep-facts">' +
        '<li><span class="fk">가장 예민한 조건</span><span class="fv"><a href="' + BASE + 'c/' + encodeURIComponent(most.slug) + '/">‘' + esc(most.label) + '’</a> <b>' + most.score + '점 · ' + esc(most.tier) + '</b> — 6곳 중 <b>' + most.consensus_votes + '곳</b>만 같은 후보를 1위로, 서로 다른 1위 후보 <b>' + most.distinct_top + '곳</b></span></li>' +
        '<li><span class="fk">종합 1위</span><span class="fv">' + o1Fact + '</span></li>' +
        '<li><span class="fk">맞대결</span><span class="fv"><a href="' + abHref(t, a, b) + '">‘' + esc(a.label) + '’ vs ‘' + esc(b.label) + '’</a> — ' + d.n + '곳 중 <b>' + d.flips + '곳</b>의 1위가 바뀜 · 공통 후보 <b>' + d.common.length + '곳</b></span></li>' +
      '</ul>' +
      '<div class="rep-rx"><p class="rep-rx-k">오늘의 처방</p><ol>' +
        '<li>' + rx1 + '</li><li>' + o1Line + '</li><li>' + rx3 + '</li>' +
      '</ol></div>' +
      '<p class="q-actions rep-acts"><a class="btn btn-primary" href="' + labHref + '">실험실에서 이 조합 열기</a>' +
        '<button type="button" class="btn" data-copy-q="' + esc(question) + '">질문 문장 복사</button>' +
        '<button type="button" class="btn" data-ics="' + esc(t.key) + ':' + esc(slugs) + '">실험 일정(.ics)</button>' +
        '<button type="button" class="btn" data-card="' + esc(most.slug) + '">조건 카드 PNG</button></p>' +
      '<p class="fine">출처: GenRank.com · 측정 주 ' + esc(D.week) + ' · 민감도 지수는 6곳 AI의 1위 갈림·종합 1위 증발·1위 후보 분산으로 계산한 이 사이트의 값입니다.</p>' +
    '</div>';
  }

  /* ── 판정 텍스트 (맞대결) ── */
  function verdictSentence(d) {
    const n = d.n, f = d.flips, common = d.common.length;
    if (n === 0) return '두 조건 모두 1위 후보를 꼽은 AI가 없어 비교할 수 없습니다.';
    if (f === n) return '조건 하나를 바꿨을 뿐인데 1위 후보를 꼽은 AI ' + n + '곳의 1위가 모두 바뀌었습니다. 공통 후보는 ' + common + '곳.';
    if (f * 2 > n) return '1위 후보를 꼽은 AI ' + n + '곳 중 ' + f + '곳의 1위가 바뀌었습니다. 두 조건에 함께 오른 후보는 ' + common + '곳.';
    if (f === 0) return '1위 후보를 꼽은 AI ' + n + '곳이 두 조건에서 같은 곳을 꼽았습니다. 함께 오른 후보는 ' + common + '곳.';
    return '1위 후보를 꼽은 AI ' + n + '곳 중 ' + f + '곳만 바뀌었습니다. 두 조건에 함께 오른 후보 ' + common + '곳이 더 쓸모 있을 수 있습니다.';
  }
  function renderAb(t, a, b) {
    const d = abDiff(a, b);
    const rows = d.rows.map((r) => {
      const color = '#6f665b';
      return '<li class="' + (r.changed ? 'changed' : 'same') + '"><span class="abm">' + esc(r.model) + '</span>' +
        '<span class="abp">' + esc(r.a || '1위 후보 없음') + '</span><span class="abv" aria-hidden="true">→</span>' +
        '<span class="abp">' + esc(r.b || '1위 후보 없음') + '</span><span class="abf">' + (r.changed ? '바뀜' : '같음') + '</span></li>';
    }).join('');
    return '<div class="ab-mini">' +
      '<p class="ab-mini-q"><span class="ab-tag">A</span> “' + esc(a.text) + '”</p>' +
      '<p class="ab-mini-q"><span class="ab-tag">B</span> “' + esc(b.text) + '”</p>' +
      '<p class="ab-big"><b>' + d.flips + '</b><span>/ ' + d.n + '곳의 1위가 바뀐다</span> <em class="rep-tier ' + (d.n && d.flips === d.n ? 't-storm' : 't-split') + '">' + verdictWord(d) + '</em></p>' +
      '<p class="ab-sub">' + esc(verdictSentence(d)) + '</p>' +
      '<p class="ab-sub">함께 오른 후보 <b>' + d.common.length + '곳</b> · A에만 <b>' + d.onlyA.length + '곳</b> · B에만 <b>' + d.onlyB.length + '곳</b></p>' +
      '<ul class="ab-rows">' + rows + '</ul>' +
      '<p class="q-actions"><a class="btn" href="' + abHref(t, a, b) + '">이 맞대결 전체 페이지 →</a> <a class="btn" href="' + BASE + 'c/' + encodeURIComponent(a.slug) + '/">' + esc(a.label) + ' 관찰 시트 →</a> <a class="btn" href="' + BASE + 'c/' + encodeURIComponent(b.slug) + '/">' + esc(b.label) + ' 관찰 시트 →</a></p>' +
      '<p class="fine">맞대결은 각 조건의 상위 후보 목록(6곳 이내)에서 AI별 1위와 후보 이름을 비교한 값입니다. 출처: GenRank.com · ' + esc(D.week) + ' 주</p>' +
    '</div>';
  }

  /* ── 위젯 ── */
  function chipsHtml(t, selected) {
    return t.conditions.map((c) =>
      '<button type="button" class="cchip' + (selected.includes(c.slug) ? ' on' : '') + '" data-lab-cond="' + esc(c.slug) + '" aria-pressed="' + (selected.includes(c.slug) ? 'true' : 'false') + '">' + esc(c.label) + '</button>'
    ).join('');
  }
  function topicChipsHtml(curKey) {
    return D.topics.map((t) =>
      '<button type="button" class="tchip' + (t.key === curKey ? ' on' : '') + '" data-lab-topic="' + esc(t.key) + '" aria-pressed="' + (t.key === curKey ? 'true' : 'false') + '">' + esc(t.name) + '</button>'
    ).join('');
  }
  function getSelectedSlugs(widget) {
    return [...widget.querySelectorAll('.cchip.on')].map((b) => b.getAttribute('data-lab-cond'));
  }
  function setCondChips(widget, t, selected) {
    const box = widget.querySelector('[data-lab-conds]');
    if (box) box.innerHTML = chipsHtml(t, selected);
    widget.setAttribute('data-selected', selected.join(','));
  }
  function runWidget(widget) {
    const t = findTopic(widget.getAttribute('data-topic'));
    const slugs = getSelectedSlugs(widget);
    const out = widget.querySelector('[data-lab-out]');
    if (!out) return;
    const sel = slugs.map((s) => findCond(t, s)).filter(Boolean);
    if (!sel.length) {
      out.innerHTML = '<div class="report"><p class="rep-kicker">조건 처방전 · ' + esc(t.name) + '</p><p class="rep-desc"><b>조건을 하나 이상 골라 주세요.</b> 위에서 내 상황에 맞는 조건을 1~4개 누른 뒤 다시 ‘처방전 만들기’를 눌러 주세요. 아직 고르지 않았다면 ‘가까운 조건 찾기’에 상황을 한 줄 적어도 됩니다.</p></div>';
      toast('조건을 하나 이상 골라 주세요.');
      return;
    }
    out.innerHTML = renderReport(t, sel);
  }
  function initWidget(widget) {
    const t = findTopic(widget.getAttribute('data-topic'));
    const box = widget.querySelector('[data-lab-conds]');
    if (box && !box.children.length) box.innerHTML = chipsHtml(t, (widget.getAttribute('data-selected') || '').split(',').filter(Boolean));
  }

  document.addEventListener('click', (ev) => {
    const tchip = ev.target.closest('[data-lab-topic]');
    if (tchip) {
      const widget = tchip.closest('[data-lab-widget]');
      if (!widget) return;
      const key = tchip.getAttribute('data-lab-topic');
      const t = findTopic(key);
      widget.setAttribute('data-topic', key);
      widget.querySelectorAll('.tchip').forEach((b) => {
        const on = b.getAttribute('data-lab-topic') === key;
        b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      const preset = (t.presets && t.presets[0]) ? t.presets[0].slugs.slice() : [t.conditions[0].slug];
      setCondChips(widget, t, preset);
      const empty = widget.querySelector('[data-lab-empty]');
      if (empty) { empty.hidden = true; empty.textContent = ''; }
      runWidget(widget);
      return;
    }
    const cchip = ev.target.closest('[data-lab-cond]');
    if (cchip) {
      const widget = cchip.closest('[data-lab-widget]');
      if (!widget) return;
      const pressed = cchip.getAttribute('aria-pressed') === 'true';
      const onCount = widget.querySelectorAll('.cchip.on').length;
      if (!pressed && onCount >= 4) { toast('조건은 4개까지 고를 수 있어요.'); return; }
      cchip.classList.toggle('on', !pressed);
      cchip.setAttribute('aria-pressed', pressed ? 'false' : 'true');
      runWidget(widget);
      return;
    }
    const run = ev.target.closest('[data-lab-run]');
    if (run) { const widget = run.closest('[data-lab-widget]'); if (widget) runWidget(widget); return; }

    const find = ev.target.closest('[data-lab-find]');
    if (find) {
      const widget = find.closest('[data-lab-widget]');
      if (!widget) return;
      const t = findTopic(widget.getAttribute('data-topic'));
      const input = widget.querySelector('.lab-free-in');
      const q = (input && input.value || '').trim();
      const note = widget.querySelector('[data-lab-empty]');
      if (!q) { toast('찾을 상황을 한 줄 적어 주세요. 예) 부모님 선물'); if (input) input.focus(); return; }
      const rawToks = q.toLowerCase().split(/\s+/).map((s) => s.replace(/[.,!?'"“”‘’()]/g, '')).filter((s) => s.length >= 2);
      // 주제 이름·일반 단어만 입력한 경우는 조건 검색에서 빼고, 더 구체적인 상황을 안내한다
      const generic = new Set([t.name.toLowerCase(), '추천', '해줘', '해주세요', '뭐가', '좋아', '좋은', '어디', '사야', '할까', '뭐', '제일']);
      const toks = rawToks.filter((s) => !generic.has(s));
      const scored = toks.length ? t.conditions.map((c) => {
        const lab = c.label.toLowerCase(); const hay = (c.label + ' ' + c.text).toLowerCase();
        let sc = 0;
        for (const tk of toks) {
          if (lab.includes(tk)) sc += 2;
          else if (hay.includes(tk)) sc += 1;
          else if (tk.length >= 3) {
            // 낱말 일부(2글자 이상)만 겹쳐도 후보로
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
      // 빈 결과 안내 + 가까운 대안 조건 3개
      if (note) {
        note.hidden = false;
        note.innerHTML = '';
        const b = document.createElement('b');
        if (!toks.length) {
          b.textContent = '‘' + q + '’만으로는 조건을 고르기 어려워요. ';
          note.appendChild(b);
          note.appendChild(document.createTextNode('‘부모님 선물’, ‘편의점’처럼 상황을 한 가지 더 붙여 보세요. 이 주제의 조건: '));
        } else {
          b.textContent = '‘' + q + '’은 아직 6곳 AI에게 물어본 조건이 없습니다. ';
          note.appendChild(b);
          note.appendChild(document.createTextNode('이번 주 측정에는 ' + D.topics.reduce((s, t2) => s + t2.conditions.length, 0) + '개 조건 질문만 있습니다. 대신 가까운 조건을 실험해 보세요: '));
        }
        const alts = t.conditions.slice(0, 3);
        alts.forEach((c, i) => {
          if (i) note.appendChild(document.createTextNode(' · '));
          const btn = document.createElement('button');
          btn.type = 'button'; btn.className = 'alt-chip'; btn.setAttribute('data-lab-alt', c.slug);
          btn.textContent = c.label;
          note.appendChild(btn);
        });
      }
      toast(!toks.length ? '상황을 한 단어 더 붙여 보세요.' : '측정된 조건이 없어 가까운 대안을 보여 드려요.');
      return;
    }
    const alt = ev.target.closest('[data-lab-alt]');
    if (alt) {
      const widget = alt.closest('[data-lab-widget]');
      if (!widget) return;
      const t = findTopic(widget.getAttribute('data-topic'));
      setCondChips(widget, t, [alt.getAttribute('data-lab-alt')]);
      const note = widget.querySelector('[data-lab-empty]');
      if (note) { note.hidden = true; note.textContent = ''; }
      runWidget(widget);
      toast('대안 조건으로 처방전을 다시 만들었어요.');
      return;
    }
    const ics = ev.target.closest('[data-ics]');
    if (ics) { downloadICS(ics.getAttribute('data-ics')); return; }
  });

  /* ── 실험 일정(.ics) ── */
  function icsEsc(s) {
    return String(s == null ? '' : s).replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\r?\n/g, '\\n');
  }
  function icsDate(d) { return d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z'); }
  function shareUrl(t, sel) {
    return 'https://pinuna.github.io/conditionmun/lab/?topic=' + encodeURIComponent(t.key) + '&c=' + sel.map((c) => c.slug).join(',');
  }
  function buildICS(t, sel) {
    const now = new Date();
    const start = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 20, 0, 0);
    const end = new Date(start.getTime() + 30 * 60000);
    const labels = sel.map((c) => c.label).join(', ');
    const question = labels + ' 조건에 맞는 ' + t.name + ' 추천해 줘';
    const descLines = ['GenRank.com이 6곳 AI에게 물은 조건 질문으로 내 AI 답을 비교해 보세요.', '질문: ' + question];
    sel.forEach((c) => descLines.push(c.label + ': https://pinuna.github.io/conditionmun/c/' + c.slug + '/'));
    descLines.push('출처: GenRank.com · 측정 주 ' + D.week);
    const lines = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//conditionmun//조건문 실험실//KO', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT', 'UID:conditionmun-' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6) + '@pinuna.github.io',
      'DTSTAMP:' + icsDate(now), 'DTSTART:' + icsDate(start), 'DTEND:' + icsDate(end),
      'SUMMARY:' + icsEsc('조건문 실험 — ' + labels + ' (' + t.name + ')'),
      'DESCRIPTION:' + icsEsc(descLines.join('\n')),
      'URL:' + shareUrl(t, sel),
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + icsEsc('조건문 실험 — ' + labels), 'TRIGGER:-PT15M', 'END:VALARM',
      'END:VEVENT', 'END:VCALENDAR', '',
    ];
    return lines.join('\r\n');
  }
  function downloadICS(spec) {
    const parts = String(spec || '').split(':');
    const t = findTopic(parts[0]);
    const sel = (parts[1] || '').split(',').map((s) => findCond(t, s)).filter(Boolean);
    if (!sel.length) { toast('실험 일정을 만들 조건이 없어요.'); return; }
    try {
      const blob = new Blob([buildICS(t, sel)], { type: 'text/calendar;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = '조건문-실험-' + t.key + '.ics';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 3000);
      toast('실험 일정(.ics)을 저장했어요. 캘린더 앱에서 열면 일정으로 들어갑니다.');
    } catch (e) { toast('일정 파일을 만들지 못했어요.'); }
  }

  /* ── 조건 A/B 맞대결 상자 (/lab/) ── */
  function initAb() {
    const box = document.getElementById('abBox');
    if (!box) return;
    const selT = document.getElementById('abTopic');
    const selA = document.getElementById('abA');
    const selB = document.getElementById('abB');
    const out = document.getElementById('abOut');
    const same = document.getElementById('abSame');
    if (!selT || !selA || !selB || !out) return;
    const fillConds = (t, aSlug, bSlug) => {
      const opts = t.conditions.map((c) => '<option value="' + esc(c.slug) + '">' + esc(c.label) + '</option>').join('');
      selA.innerHTML = opts; selB.innerHTML = opts;
      const preset = (t.presets && t.presets[0]) ? t.presets[0].slugs : [];
      selA.value = aSlug || preset[0] || t.conditions[0].slug;
      selB.value = bSlug || preset[1] || (t.conditions[1] && t.conditions[1].slug) || selA.value;
    };
    const runAb = () => {
      const t = findTopic(selT.value);
      const a = findCond(t, selA.value), b = findCond(t, selB.value);
      if (!a || !b) return;
      if (a.slug === b.slug) {
        if (same) same.hidden = false;
        out.innerHTML = '';
        return;
      }
      if (same) same.hidden = true;
      out.innerHTML = renderAb(t, a, b);
    };
    selT.addEventListener('change', () => {
      const t = findTopic(selT.value);
      fillConds(t);
      runAb();
    });
    const btn = box.querySelector('[data-ab-run]');
    if (btn) btn.addEventListener('click', runAb);
    selA.addEventListener('change', runAb);
    selB.addEventListener('change', runAb);
    const t0 = findTopic(selT.value);
    fillConds(t0, selA.value, selB.value);
    runAb();
  }

  /* ── 시작 ── */
  document.querySelectorAll('[data-lab-widget]').forEach(initWidget);
  // /lab/?topic=…&c=… 공유 주소로 열면 그 조합을 바로 계산
  try {
    const params = new URLSearchParams(location.search);
    const pk = params.get('topic');
    const cs = params.get('c');
    if (pk) {
      const widget = document.querySelector('[data-lab-widget]');
      if (widget) {
        const t = findTopic(pk);
        widget.setAttribute('data-topic', t.key);
        widget.querySelectorAll('.tchip').forEach((b) => {
          const on = b.getAttribute('data-lab-topic') === t.key;
          b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
        const wanted = cs ? cs.split(',').map((s) => findCond(t, s)).filter(Boolean).map((c) => c.slug) : [];
        setCondChips(widget, t, wanted.length ? wanted : (t.presets[0] ? t.presets[0].slugs : [t.conditions[0].slug]));
        runWidget(widget);
      }
    }
  } catch (e) { /* 주소를 읽지 못해도 기본 화면은 그대로 */ }
  initAb();
})();
