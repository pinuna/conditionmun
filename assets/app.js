/* 조건문 — AI에게는 조건을 말해야 합니다
 * 데이터: data/data.json (GenRank.com API v2 스냅샷). 브라우저에서 API를 직접 부르지 않는다.
 */
(() => {
  'use strict';

  const app = document.getElementById('app');
  const toastEl = document.getElementById('toast');
  const NOTES_KEY = 'conditionmun.notes.v1';
  const FETCH_TIMEOUT_MS = 12000;
  const SLOW_HINT_MS = 700;

  const state = { data: null, error: null, loading: true };
  const topicByKey = new Map();
  const condBySlug = new Map();
  const panelColor = new Map();

  /* ── 유틸 ─────────────────────────────── */
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
  ));
  const num = (n) => (n == null ? '–' : Number(n).toLocaleString('ko-KR'));
  const enc = encodeURIComponent;

  let toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  }

  function parseRoute() {
    const raw = location.hash.replace(/^#\/?/, '');
    const parts = raw.split('/').filter(Boolean);
    if (parts[0] === 't' && parts[1]) return { name: 'topic', key: decodeURIComponent(parts[1]) };
    if (parts[0] === 'c' && parts[1]) return { name: 'condition', slug: decodeURIComponent(parts[1]) };
    if (parts[0] === 'notes') return { name: 'notes' };
    return { name: 'home' };
  }

  /* ── 노트 (localStorage) ─────────────── */
  function getNotes() {
    try {
      const v = JSON.parse(localStorage.getItem(NOTES_KEY) || '[]');
      return Array.isArray(v) ? v : [];
    } catch (e) {
      return [];
    }
  }
  function setNotes(notes) {
    try {
      localStorage.setItem(NOTES_KEY, JSON.stringify(notes.slice(0, 100)));
    } catch (e) { /* 저장 공간이 없어도 앱은 계속 동작 */ }
    updateNotesBadge();
  }
  function updateNotesBadge() {
    const el = document.getElementById('notesCount');
    if (el) el.textContent = String(getNotes().length);
  }
  function fmtWhen(iso) {
    try {
      const d = new Date(iso);
      const p = (n) => String(n).padStart(2, '0');
      return `${d.getFullYear()}.${p(d.getMonth() + 1)}.${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
    } catch (e) { return ''; }
  }

  /* ── 복사 ─────────────────────────────── */
  async function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        return true;
      }
    } catch (e) { /* 아래 대체 경로 */ }
    try {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.position = 'fixed';
      ta.style.top = '-1000px';
      document.body.appendChild(ta);
      ta.select();
      const ok = document.execCommand('copy');
      ta.remove();
      return ok;
    } catch (e) { return false; }
  }

  /* ── 데이터 불러오기 ──────────────────── */
  async function loadData() {
    state.loading = true;
    state.error = null;
    const bootMsg = document.getElementById('bootMsg');
    const ctrl = new AbortController();
    const timeout = setTimeout(() => ctrl.abort(), FETCH_TIMEOUT_MS);
    const slow = setTimeout(() => { if (bootMsg) bootMsg.textContent = '조금 늦어지고 있어요. 잠시만 기다려 주세요…'; }, SLOW_HINT_MS);
    try {
      const res = await fetch('data/data.json', { signal: ctrl.signal, cache: 'no-cache' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const json = await res.json();
      if (!json || !Array.isArray(json.topics) || json.topics.length === 0) throw new Error('empty');
      state.data = json;
      state.loading = false;
      indexData(json);
      updateFooter(json);
      render();
    } catch (err) {
      state.loading = false;
      state.error = (err && err.name === 'AbortError') ? 'timeout' : ((err && err.message) || 'error');
      renderError(state.error);
    } finally {
      clearTimeout(timeout);
      clearTimeout(slow);
    }
  }

  function indexData(data) {
    topicByKey.clear();
    condBySlug.clear();
    panelColor.clear();
    for (const m of (data.meta && data.meta.panel) || []) panelColor.set(m.short, m.color);
    for (const t of data.topics) {
      topicByKey.set(t.key, t);
      for (const c of t.conditions || []) condBySlug.set(c.slug, { topic: t, cond: c });
    }
    updateNotesBadge();
  }

  function updateFooter(data) {
    const m = data.meta || {};
    const s = m.stats || {};
    const meta = document.getElementById('footerMeta');
    if (meta) {
      meta.textContent = `측정 주 ${m.week_start || '–'} (한국 인덱스 주간) · 방법론 v${m.methodology_version || '–'} · 조건 질문 ${num(s.conditions)}개 · 주제 ${num(s.topics)}개 · 스냅샷 ${m.generated_at || '–'}`;
    }
  }

  /* ── 오류 화면 ────────────────────────── */
  function renderError(code) {
    const text = code === 'timeout'
      ? '응답이 12초 안에 오지 않았어요. 연결을 확인하고 다시 시도해 주세요.'
      : code === 'empty'
        ? '데이터 파일에 표시할 조건이 없어요. 스냅샷을 다시 만들어 주세요.'
        : '데이터를 불러오지 못했어요. 잠시 뒤 다시 시도해 주세요.';
    app.innerHTML = `
      <div class="wrap">
        <div class="error-box" role="alert">
          <h2>화면을 열지 못했어요</h2>
          <p>${esc(text)}</p>
          <p class="fine">오프라인이거나 data/data.json 파일을 찾을 수 없을 때 나옵니다.</p>
          <button type="button" class="btn btn-primary" data-retry>다시 시도</button>
        </div>
      </div>`;
  }

  /* ── 공용 조각 ────────────────────────── */
  function modelChip(short, rank) {
    const color = panelColor.get(short) || 'var(--muted)';
    return `<span class="mchip${rank === 1 ? ' rank-1' : ''}" style="--c:${esc(color)}"><i></i>${esc(short)}${rank ? ' ' + rank + '위' : ''}</span>`;
  }

  function sourceLinks(sources) {
    if (!sources || !sources.length) return '';
    const links = sources.map((s) => (
      `<a href="${esc(s.url)}" target="_blank" rel="noopener nofollow" title="${esc(s.title || s.domain)}">${esc(s.domain)} ↗</a>`
    )).join('');
    return `<div class="sources"><span>AI가 인용한 출처</span>${links}</div>`;
  }

  /* ── 홈 ──────────────────────────────── */
  function viewHome() {
    const d = state.data;
    const m = d.meta || {};
    const s = m.stats || {};
    const topics = d.topics.slice().sort((a, b) => (b.conditions || []).length - (a.conditions || []).length);

    const cards = topics.map((t) => {
      const conds = t.conditions || [];
      const chips = conds.slice(0, 4).map((c) => `<span class="mini-chip">${esc(c.label)}</span>`).join('');
      const more = conds.length > 4 ? `<span class="mini-chip">+${conds.length - 4}</span>` : '';
      return `
        <a class="topic-card" href="#/t/${enc(t.key)}" aria-label="${esc(t.name)} — 조건 ${conds.length}개">
          <span class="topic-emoji" aria-hidden="true">${esc(t.emoji || '·')}</span>
          <span class="topic-name">${esc(t.name)}</span>
          <span class="topic-hook">${esc(t.hook || '')}</span>
          <span class="topic-chiprow">${chips}${more}</span>
          <span class="topic-go">조건 ${conds.length}개 말해 보기 →</span>
        </a>`;
    }).join('');

    return `
      <div class="wrap page">
        <section class="hero">
          <p class="eyebrow">GenRank.com 공개 API v2 로 만든 앱</p>
          <h1>AI에게는<br>조건을 말해야 합니다<span class="accent">.</span></h1>
          <p class="lead">‘와인 추천해 줘’와 ‘<b>부모님 선물용 와인 추천해 줘</b>’는 다른 질문입니다. GenRank가 6곳 AI에게 실제로 던진 <b>조건 질문</b>으로, 조건을 말했을 때만 보이는 후보를 꺼냅니다.</p>
        </section>

        <section class="stats" aria-label="이번 스냅샷 숫자">
          <div class="stat">
            <div class="stat-num">${num(s.conditions)}</div>
            <div class="stat-label">조건 질문<br>${num(s.topics)}개 주제</div>
          </div>
          <div class="stat">
            <div class="stat-num">${num(s.overall_absent)}<em>/${num(s.conditions)}</em></div>
            <div class="stat-label">조건에서, 종합 1위 브랜드가 6곳 AI 답변에 한 번도 안 나옴</div>
          </div>
          <div class="stat">
            <div class="stat-num">${num(s.distinct_top)}</div>
            <div class="stat-label">조건마다 6곳 AI가 1위로 꼽은 서로 다른 후보</div>
          </div>
        </section>

        <section class="section">
          <div class="section-head">
            <h2 class="sec-title">어떤 조건을 말할까요?</h2>
          </div>
          <div class="topic-grid">${cards}</div>
        </section>

        <section class="howto" aria-label="읽는 방법">
          <h2>조건문 읽는 법</h2>
          <ol>
            <li>주제를 고르고, 지금 내 상황과 맞는 <b>조건</b>을 고릅니다.</li>
            <li>그 조건 그대로 GenRank가 6곳 AI에게 물었을 때 <b>누가 꼽혔는지</b> 봅니다. AI가 실제로 한 말과 인용한 출처도 함께 나옵니다.</li>
            <li>맨 아래에서 <b>‘조건 없이 물으면 1위’</b>가 이 조건에서 어디로 갔는지 확인하고, 같은 문장을 내 AI에게 복사해 물어봅니다.</li>
          </ol>
        </section>
      </div>`;
  }

  /* ── 주제 화면 ───────────────────────── */
  function viewTopic(topic) {
    const overall = topic.overall || [];
    const overallRows = overall.slice(0, 3).map((o) => `
      <li>
        <span class="r">${esc(o.rank)}</span>
        <span class="n">${esc(o.name)}</span>
        <span class="s">${o.score != null ? esc(Number(o.score).toFixed(1)) : ''}</span>
      </li>`).join('');

    const conds = (topic.conditions || []).map((c) => {
      const top = (c.candidates || [])[0];
      const topLine = top
        ? `AI가 1위로 꼽은 곳 <b>${esc(top.name)}</b>${top.firsts ? ` <span class="first">${top.firsts}곳</span>` : ''}`
        : '후보 없음';
      return `
        <a class="cond-card" href="#/c/${enc(c.slug)}">
          <span class="cond-label">${esc(c.label)}</span>
          <span class="cond-text">${esc(c.text)}</span>
          <span class="cond-go" aria-hidden="true">›</span>
          <span class="cond-top">${topLine}</span>
        </a>`;
    }).join('');

    return `
      <div class="wrap page">
        <a class="back" href="#/">← 주제 전체</a>
        <header class="topic-head">
          <span class="topic-emoji" aria-hidden="true">${esc(topic.emoji || '·')}</span>
          <h1>${esc(topic.name)}</h1>
          <p class="hook">${esc(topic.hook || '')}</p>
        </header>

        <section class="overall-box" aria-label="조건 없이 물었을 때의 종합 순위">
          <div class="overall-label">조건 없이 물으면 — GenRank 종합 순위</div>
          <ol class="overall-list">${overallRows}</ol>
          <p class="fine">이 카테고리의 모든 질문 답변을 모아 GenRank가 매긴 주간 순위${topic.overall_week ? ` (${esc(topic.overall_week)} 주차)` : ''}. 조건 하나를 말하는 순간 이 순위는 달라집니다.</p>
        </section>

        <section class="section">
          <h2 class="sec-title">조건을 말해 보세요
            <span class="sel">GenRank가 6곳 AI에게 실제로 물은 질문 ${(topic.conditions || []).length}개</span>
          </h2>
          <div class="cond-list">${conds}</div>
          <p class="fine" style="margin-top:12px">출처: GenRank.com · 각 카드의 ‘AI가 1위로 꼽은 곳’은 그 조건 질문에 6곳 AI가 답한 내용에서 가장 많이 1위로 불린 후보입니다.</p>
        </section>
      </div>`;
  }

  /* ── 조건 화면 ───────────────────────── */
  function viewCondition(slug) {
    const found = condBySlug.get(slug);
    if (!found) {
      return `
        <div class="wrap page">
          <a class="back" href="#/">← 주제 전체</a>
          <div class="error-box">
            <h2>그 조건 질문을 찾지 못했어요</h2>
            <p>링크가 바뀌었거나 이번 스냅샷에 없는 조건입니다.</p>
            <a class="btn btn-primary" href="#/">주제 보기</a>
          </div>
        </div>`;
    }
    const { topic, cond } = found;
    const cands = cond.candidates || [];
    const chips = (topic.conditions || []).map((c) => (
      `<a class="chip" href="#/c/${enc(c.slug)}" ${c.slug === cond.slug ? 'aria-current="true"' : ''}>${esc(c.label)}</a>`
    )).join('');

    const candCards = cands.map((c, i) => {
      const models = (c.models || []).slice().sort((a, b) => a.rank - b.rank);
      const mchips = models.map((m) => modelChip(m.short, m.rank)).join('');
      const quote = c.quote
        ? `<blockquote class="quote">“${esc(c.quote)}”<cite>— ${esc(c.quote_by || 'AI')}의 실제 답변 중</cite></blockquote>`
        : '';
      const single = models.length === 1 && c.firsts === 1;
      return `
        <li class="cand-card${i === 0 ? ' is-first' : ''}">
          <div class="cand-head">
            <span class="cand-rank" aria-label="${i + 1}순위">${i + 1}</span>
            <h3 class="cand-name">${esc(c.name)}</h3>
          </div>
          <div class="cand-stats">
            <span>6곳 중 <b>${c.mentions}</b>곳 언급</span>
            ${c.firsts ? `<span class="hl"><b>${c.firsts}</b>곳이 1위로</span>` : `<span>1위는 없음</span>`}
            <span>평균 <b>${c.avg_rank}</b>위</span>
            ${single ? '<span>한 곳만 꼽은 후보</span>' : ''}
          </div>
          <div class="model-chips" aria-label="꼽은 AI와 순위">${mchips}</div>
          ${quote}
          ${sourceLinks(c.sources)}
        </li>`;
    }).join('');

    const check = (cond.overall_check || []).map((o) => {
      let cls, status;
      if (!o.mentions) {
        cls = 'absent';
        status = '<b>이 조건의 6곳 답변에 한 번도 나오지 않았습니다.</b>';
      } else if (o.firsts > 0) {
        cls = 'present';
        status = `<b>이 조건에서도 ${o.firsts}곳이 1위로 꼽았습니다.</b> 6곳 중 ${o.mentions}곳 언급 · 평균 ${o.avg_rank}위`;
      } else {
        cls = '';
        status = `6곳 중 <b>${o.mentions}곳</b>이 언급했지만 1위로 꼽은 AI는 없었습니다.`;
      }
      return `
        <div class="gone-row">
          <span class="gone-rank">종합 ${esc(o.rank)}위</span>
          <span class="gone-name">${esc(o.name)}</span>
          <span class="gone-status ${cls}">${status}</span>
        </div>`;
    }).join('');

    const notes = getNotes().filter((n) => n.slug === cond.slug);
    const noteItems = notes.map((n) => `
      <div class="mynote-item">
        <div class="txt">${esc(n.answer)}</div>
        <div class="when">${esc(fmtWhen(n.savedAt))} 저장</div>
        <button type="button" class="btn small btn-danger" data-del-note="${esc(n.id)}">삭제</button>
      </div>`).join('');

    return `
      <div class="wrap page">
        <a class="back" href="#/t/${enc(topic.key)}">← ${esc(topic.name)}</a>
        <nav class="chip-row" aria-label="이 주제의 다른 조건">${chips}</nav>

        <article class="q-card">
          <div class="q-label">이렇게 물었습니다</div>
          <h1 class="q-text">“${esc(cond.text)}”</h1>
          <div class="q-meta">GenRank.com · 6곳 AI에 같은 질문 · ${esc(cond.week_start || '')} 주 측정</div>
          <div class="q-actions">
            <button type="button" class="btn btn-primary" data-copy-q="${esc(cond.slug)}">질문 문장 복사</button>
            <button type="button" class="btn" data-copy-summary="${esc(cond.slug)}">결과 요약 복사</button>
            <a class="btn" href="${esc(topic.url)}" target="_blank" rel="noopener">GenRank에서 보기 ↗</a>
          </div>
        </article>

        <section class="block" aria-label="6곳 AI가 꼽은 후보">
          <h2 class="sec-title">6곳 AI가 이 조건에서 꼽은 후보
            <span class="sel">‘1위로’는 답변에서 가장 높게 꼽은 AI 수, ‘언급’은 이름을 올린 AI 수</span>
          </h2>
          <ol class="cand-list">${candCards || '<li class="empty">이 조건에서 추출된 후보가 없습니다.</li>'}</ol>
          <p class="fine" style="margin-top:10px">후보·인용문·출처는 모두 ${esc(cond.week_start || '')} 주 GenRank.com API 응답에서 계산했습니다. 인용문은 AI가 실제로 쓴 문장에서 후보 이름이 나온 부분을 그대로 잘라낸 것입니다.</p>
        </section>

        <section class="block" aria-label="종합 1위는 어디 갔나">
          <h2 class="sec-title">그런데, 종합 1위는?
            <span class="sel">조건 없이 물었을 때 GenRank 종합 3위 안의 브랜드가 이 조건에서 받은 대접</span>
          </h2>
          <div class="gone-box">${check || '<div class="gone-row"><span class="gone-status">종합 순위 정보가 없습니다.</span></div>'}</div>
        </section>

        <section class="mynote-box" aria-label="내 AI에게 물어보기">
          <h2>같은 문장을 내 AI에게 물어보세요</h2>
          <p>‘질문 문장 복사’로 이 조건을 그대로 복사해 ChatGPT·Claude·Gemini에 붙여넣고, 내 AI가 꼽은 곳을 아래에 적어 두면 이 페이지에 남습니다.</p>
          <div class="mynote-form">
            <label class="sr-only" for="noteInput">내 AI가 꼽은 곳</label>
            <textarea id="noteInput" placeholder="예) 내 ChatGPT는 ○○을 추천했어요. 근거는 …"></textarea>
            <div class="mynote-actions">
              <button type="button" class="btn btn-primary" data-save-note="${esc(cond.slug)}">노트 저장</button>
              <span class="fine">이 기기의 브라우저에만 저장됩니다.</span>
            </div>
          </div>
          ${noteItems ? `<div class="mynote-list">${noteItems}</div>` : ''}
        </section>
      </div>`;
  }

  /* ── 내 노트 화면 ────────────────────── */
  function viewNotes() {
    const notes = getNotes();
    const list = notes.map((n) => {
      const item = condBySlug.get(n.slug);
      const q = item ? item.cond.text : n.question;
      const topic = item ? item.topic.name : '';
      return `
        <article class="note-card">
          <div class="src">${esc(topic)}${n.label ? ' · ' + esc(n.label) : ''}</div>
          <h3 class="q">“${esc(q)}”</h3>
          <div class="a">${esc(n.answer)}</div>
          <div class="foot">
            <span class="when">${esc(fmtWhen(n.savedAt))} 저장</span>
            <span class="acts">
              <a class="btn small" href="#/c/${enc(n.slug)}">조건 보기</a>
              <button type="button" class="btn small btn-danger" data-del-note="${esc(n.id)}">삭제</button>
            </span>
          </div>
        </article>`;
    }).join('');

    return `
      <div class="wrap page">
        <a class="back" href="#/">← 주제 전체</a>
        <h1 class="sec-title" style="font-size:26px">내 조건 노트</h1>
        <p class="sec-sub">내 AI에게 같은 조건 질문을 물어보고 적어 둔 답입니다. 이 기기에만 저장됩니다.</p>
        ${notes.length ? `<div class="note-page-list">${list}</div>` : `<div class="empty"><b>아직 적어 둔 답이 없어요.</b>조건 화면 맨 아래 ‘같은 문장을 내 AI에게 물어보세요’에서 첫 노트를 남겨 보세요.</div>`}
      </div>`;
  }

  /* ── 렌더 ────────────────────────────── */
  function render() {
    if (state.loading) return;
    if (state.error) { renderError(state.error); return; }
    const route = parseRoute();
    let html = '';
    if (route.name === 'topic') {
      const t = topicByKey.get(route.key);
      html = t ? viewTopic(t) : `<div class="wrap page"><a class="back" href="#/">← 주제 전체</a><div class="error-box"><h2>주제를 찾지 못했어요</h2><p>링크가 바뀌었거나 없는 주제입니다.</p><a class="btn btn-primary" href="#/">주제 보기</a></div></div>`;
    } else if (route.name === 'condition') {
      html = viewCondition(route.slug);
    } else if (route.name === 'notes') {
      html = viewNotes();
    } else {
      html = viewHome();
    }
    app.innerHTML = html;

    // 상단 내비 현재 표시
    document.querySelectorAll('.topnav-link').forEach((a) => {
      const isNotes = a.getAttribute('href') === '#/notes';
      if ((route.name === 'notes') === isNotes) a.setAttribute('aria-current', 'page');
      else a.removeAttribute('aria-current');
    });
    window.scrollTo(0, 0);
  }

  /* ── 이벤트 ──────────────────────────── */
  app.addEventListener('click', async (ev) => {
    const retry = ev.target.closest('[data-retry]');
    if (retry) { loadData(); return; }

    const copyQ = ev.target.closest('[data-copy-q]');
    if (copyQ) {
      const item = condBySlug.get(copyQ.getAttribute('data-copy-q'));
      if (!item) return;
      const ok = await copyText(item.cond.text);
      toast(ok ? '질문 문장을 복사했어요. 내 AI에게 붙여넣어 보세요.' : '복사가 막혔어요. 질문을 길게 눌러 직접 복사해 주세요.');
      return;
    }

    const copySum = ev.target.closest('[data-copy-summary]');
    if (copySum) {
      const item = condBySlug.get(copySum.getAttribute('data-copy-summary'));
      if (!item) return;
      const { topic, cond } = item;
      const lines = cond.candidates.slice(0, 3).map((c, i) => `${i + 1}. ${c.name} — 6곳 중 ${c.mentions}곳 언급, ${c.firsts}곳이 1위로`);
      const text = `[조건문] “${cond.text}”\n6곳 AI가 이 조건에서 꼽은 후보\n${lines.join('\n')}\n출처: GenRank.com (${cond.week_start} 주) · ${topic.name} 조건`;
      const ok = await copyText(text);
      toast(ok ? '결과 요약을 복사했어요.' : '복사가 막혔어요.');
      return;
    }

    const save = ev.target.closest('[data-save-note]');
    if (save) {
      const slug = save.getAttribute('data-save-note');
      const item = condBySlug.get(slug);
      const input = document.getElementById('noteInput');
      const answer = input ? input.value.trim() : '';
      if (!answer) { toast('내 AI가 꼽은 곳을 먼저 적어 주세요.'); if (input) input.focus(); return; }
      const notes = getNotes();
      notes.unshift({
        id: 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
        slug, question: item ? item.cond.text : '',
        label: item ? item.cond.label : '',
        topicName: item ? item.topic.name : '',
        answer, savedAt: new Date().toISOString(),
      });
      setNotes(notes);
      render();
      toast('노트에 저장했어요.');
      return;
    }

    const del = ev.target.closest('[data-del-note]');
    if (del) {
      const id = del.getAttribute('data-del-note');
      const notes = getNotes().filter((n) => n.id !== id);
      setNotes(notes);
      render();
      toast('노트를 삭제했어요.');
    }
  });

  window.addEventListener('hashchange', () => { if (!state.loading && !state.error) render(); });

  updateNotesBadge();
  loadData();
})();
