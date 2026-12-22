/* 조건문 — 정적 HTML 위의 작은 스크립트: 복사 · 내 노트(localStorage) · 토스트 */
(() => {
  'use strict';

  const NOTES_KEY = 'conditionmun.notes.v1';
  const BASE = (document.body && document.body.dataset.base) || './';
  const toastEl = document.getElementById('toast');

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  let toastTimer = null;
  function toast(msg) {
    if (!toastEl) return;
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  }

  /* 예전 해시 주소(#/c/…, #/t/…, #/notes) 호환 */
  function redirectOldHash() {
    const h = location.hash || '';
    let m = h.match(/^#\/c\/(.+)$/);
    if (m) { location.replace(BASE + 'c/' + encodeURIComponent(decodeURIComponent(m[1])) + '/'); return; }
    m = h.match(/^#\/t\/(.+)$/);
    if (m) { location.replace(BASE + 't/' + encodeURIComponent(decodeURIComponent(m[1])) + '/'); return; }
    if (h === '#/notes') { location.replace(BASE + 'notes/'); }
  }

  /* ── 노트 ── */
  function getNotes() {
    try { const v = JSON.parse(localStorage.getItem(NOTES_KEY) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; }
  }
  function setNotes(notes) {
    try { localStorage.setItem(NOTES_KEY, JSON.stringify(notes.slice(0, 100))); } catch (e) { /* 저장 불가해도 계속 */ }
    updateBadge();
  }
  function updateBadge() {
    const el = document.getElementById('notesCount');
    if (!el) return;
    let kits = 0;
    try { kits = Object.keys(JSON.parse(localStorage.getItem('conditionmun.kits.v1') || '{}')).length; } catch (e) { /* */ }
    el.textContent = String(getNotes().length + (Number.isFinite(kits) ? kits : 0));
  }
  function fmtWhen(iso) {
    try {
      const d = new Date(iso); const p = (n) => String(n).padStart(2, '0');
      return `${d.getFullYear()}.${p(d.getMonth() + 1)}.${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
    } catch (e) { return ''; }
  }
  function conditionInfo(slug) {
    return (window.CM_CONDITIONS && window.CM_CONDITIONS[slug]) || { text: '', label: '', topic: '', topicKey: '', cands: [] };
  }

  function renderNoteList() {
    const box = document.getElementById('noteList');
    if (!box) return;
    const slug = box.dataset.slug;
    const notes = getNotes().filter((n) => n.slug === slug);
    box.innerHTML = notes.map((n) => `
      <div class="mynote-item">
        <div class="txt">${esc(n.answer)}</div>
        <div class="when">${esc(fmtWhen(n.savedAt))} 저장</div>
        <button type="button" class="btn small btn-danger" data-del-note="${esc(n.id)}">삭제</button>
        <div class="note-match">${matchLine(n)}</div>
      </div>`).join('');
  }

  function renderNotesPage() {
    const root = document.getElementById('notesRoot');
    if (!root) return;
    const notes = getNotes();
    if (!notes.length) {
      root.innerHTML = '<div class="empty"><b>아직 적어 둔 답이 없어요.</b>조건 화면 맨 아래 ‘같은 문장을 내 AI에게 물어보세요’에서 첫 노트를 남겨 보세요.</div>';
      return;
    }
    const hitCount = notes.filter((n) => gotOf(n).length).length;
    const summary = '<p class="note-summary">노트 ' + notes.length + '개 · 내 AI가 GenRank 후보를 꼽은 노트 <b>' + hitCount + '</b>개 · GenRank 후보 밖의 답 ' + (notes.length - hitCount) + '개</p>';
    root.innerHTML = summary + notes.map((n) => {
      const info = conditionInfo(n.slug);
      return `
        <article class="note-card">
          <div class="src">${esc(info.topic || n.topicName || '')}${(info.label || n.label) ? ' · ' + esc(info.label || n.label) : ''}</div>
          <h2 class="q">“${esc(info.text || n.question || '')}”</h2>
          <div class="a">${esc(n.answer)}</div>
          <div class="note-match">${matchLine(n)}</div>
          <div class="foot">
            <span class="when">${esc(fmtWhen(n.savedAt))} 저장</span>
            <span class="acts">
              <a class="btn small" href="../c/${encodeURIComponent(n.slug)}/">조건 보기</a>
              <button type="button" class="btn small btn-danger" data-del-note="${esc(n.id)}">삭제</button>
            </span>
          </div>
        </article>`;
    }).join('');
  }

  /* ── 복사 ── */
  async function copyText(text) {
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
    } catch (e) { /* 대체 경로 */ }
    try {
      const ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.top = '-1000px';
      document.body.appendChild(ta); ta.select();
      const ok = document.execCommand('copy'); ta.remove(); return ok;
    } catch (e) { return false; }
  }

  document.addEventListener('click', async (ev) => {
    const t = ev.target;
    const copyQ = t.closest('[data-copy-q]');
    if (copyQ) {
      const ok = await copyText(copyQ.getAttribute('data-copy-q'));
      toast(ok ? '질문 문장을 복사했어요. 내 AI에게 붙여넣어 보세요.' : '복사가 막혔어요. 질문을 길게 눌러 직접 복사해 주세요.');
      return;
    }
    const copySum = t.closest('[data-copy-summary]');
    if (copySum) {
      const ok = await copyText(copySum.getAttribute('data-copy-summary'));
      toast(ok ? '결과 요약을 복사했어요.' : '복사가 막혔어요.');
      return;
    }
    const save = t.closest('[data-save-note]');
    if (save) {
      const slug = save.getAttribute('data-save-note');
      const input = document.getElementById('noteInput');
      const answer = input ? input.value.trim() : '';
      if (!answer) { toast('내 AI가 꼽은 곳을 먼저 적어 주세요.'); if (input) input.focus(); return; }
      const info = conditionInfo(slug);
      const notes = getNotes();
      notes.unshift({
        id: 'n' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
        slug, answer, savedAt: new Date().toISOString(),
        question: info.text || '', label: info.label || '', topicName: info.topic || '',
        got: matchCandidates(slug, answer),
      });
      setNotes(notes);
      if (input) input.value = '';
      renderNoteList();
      toast('노트에 저장했어요.');
      return;
    }
    const del = t.closest('[data-del-note]');
    if (del) {
      const id = del.getAttribute('data-del-note');
      setNotes(getNotes().filter((n) => n.id !== id));
      renderNoteList();
      renderNotesPage();
      toast('노트를 삭제했어요.');
    }
  });

  /* ── 스냅샷 확인 (느린 응답·실패 안내) ── */
  function checkSnapshot() {
    const el = document.getElementById('liveCheck');
    if (!el || !window.fetch || !window.AbortController) return;
    const ctrl = new AbortController();
    const hard = setTimeout(() => ctrl.abort(), 8000);
    const slow = setTimeout(() => {
      el.textContent = '연결이 느려요. 화면의 스냅샷은 그대로 보입니다…';
      el.classList.add('warn');
    }, 1500);
    fetch(BASE + 'data/data.json', { signal: ctrl.signal, cache: 'no-store' })
      .then((r) => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then((d) => {
        clearTimeout(hard); clearTimeout(slow);
        const m = (d && d.meta) || {};
        el.classList.remove('warn');
        WEEK_TEXT = m.week_start || ''; METHOD_TEXT = m.methodology_version || '';
        el.textContent = '스냅샷 확인됨 · ' + (m.week_start || '') + ' 주 · ' + (m.generated_at || '');
        try {
          const prev = localStorage.getItem('conditionmun.week.v1');
          if (prev && m.week_start && prev !== m.week_start) showNewWeek(prev, m.week_start);
          if (m.week_start) localStorage.setItem('conditionmun.week.v1', m.week_start);
        } catch (e) { /* 저장 불가해도 계속 */ }
      })
      .catch(() => {
        clearTimeout(hard); clearTimeout(slow);
        el.classList.add('warn');
        el.textContent = '스냅샷을 확인하지 못했어요(오프라인 또는 응답 지연). 아래 내용은 마지막 스냅샷으로 표시됩니다.';
      });
  }


  /* ── v4: 내 AI 답변 ↔ GenRank 후보 자동 대조 ── */
  function norm(s) { return String(s || '').toLowerCase().replace(/\s+/g, ''); }
  function coreName(n) { return String(n).split('(')[0]; }
  function nameKeys(name) {
    const base = String(coreName(name)).trim();
    const toks = base.split(/\s+/).filter(Boolean);
    const keys = [norm(base)];
    if (toks.length >= 2) keys.push(norm(toks.slice(0, 2).join('')));   // ‘몬테스 알파’처럼 앞 두 낱말만 쓴 경우
    return keys.filter((k, i) => k.length >= 2 && keys.indexOf(k) === i);
  }
  function matchCandidates(slug, text) {
    const info = conditionInfo(slug);
    const t = norm(text); const out = [];
    (info.all || []).forEach((name) => {
      if (nameKeys(name).some((k) => t.includes(k)) && out.indexOf(name) < 0) out.push(name);
    });
    return out;
  }
  function gotOf(n) { return (n.got && n.got.length) ? n.got : matchCandidates(n.slug, n.answer); }
  function matchLine(n) {
    const got = gotOf(n);
    if (!got.length) return '<div class="match miss">GenRank 6곳 후보에 없는 곳을 꼽았어요 — 내 AI만의 답</div>';
    return '<div class="match hit">GenRank 후보와 겹침: ' + esc(got.join(', ')) + '</div>';
  }

  /* ── v4: 조건 조합기 (주제 페이지) ── */
  function renderBuilder(box) {
    const out = box.querySelector('#builderOut');
    if (!out) return;
    const on = [...box.querySelectorAll('.bchip[aria-pressed="true"]')];
    if (!on.length) { out.innerHTML = '<p class="fine">조건을 고르면 여기에 내 AI에게 물어볼 문장이 만들어집니다.</p>'; return; }
    const labels = on.map((b) => b.getAttribute('data-label'));
    const sentence = labels.join(', ') + ' 조건에 맞는 ' + box.dataset.topic + ' 추천해 줘';
    const links = on.map((b) => '<a class="blink" href="../../c/' + encodeURIComponent(b.getAttribute('data-slug')) + '/">“' + esc(b.getAttribute('data-slug') ? b.getAttribute('data-label') : '') + '” 질문 페이지 →</a>').join(' ');
    out.innerHTML = '<p class="bsent">“' + esc(sentence) + '”</p>' +
      '<p class="q-actions"><button type="button" class="btn btn-primary small" data-copy-q="' + esc(sentence) + '">이 문장 복사</button></p>' +
      '<p class="fine">GenRank.com이 실제로 물은 질문은 조건 하나씩입니다. 고른 조건에 해당하는 질문 페이지: ' + links + '</p>';
  }
  document.addEventListener('click', (ev) => {
    const b = ev.target.closest('.bchip');
    if (b) {
      const box = b.closest('.builder');
      const on = box.querySelectorAll('.bchip[aria-pressed="true"]');
      const pressed = b.getAttribute('aria-pressed') === 'true';
      if (!pressed && on.length >= 4) { toast('조건은 4개까지 고를 수 있어요.'); return; }
      b.setAttribute('aria-pressed', pressed ? 'false' : 'true');
      b.classList.toggle('on', !pressed);
      renderBuilder(box);
      return;
    }
    const card = ev.target.closest('[data-card]');
    if (card) { drawCard(card.getAttribute('data-card')); return; }
    const j = ev.target.closest('[data-jump-slug]');
    if (j) { location.href = BASE + 'c/' + encodeURIComponent(j.getAttribute('data-jump-slug')) + '/'; }
  });

  /* ── v4: 조건 카드 PNG (1080×1350, Canvas 2D → 내려받기) ── */
  function wrapCanvas(ctx, text, maxW) {
    const out = []; let cur = '';
    for (const ch of String(text)) {
      if (ctx.measureText(cur + ch).width > maxW && cur) { out.push(cur); cur = ch; } else cur += ch;
    }
    if (cur) out.push(cur); return out;
  }
  function drawCard(slug) {
    const info = conditionInfo(slug);
    if (!info || !info.text) { toast('카드를 만들 정보가 없어요.'); return; }
    try {
      const W = 1080, H = 1350;
      const c = document.createElement('canvas'); c.width = W; c.height = H;
      const x = c.getContext('2d');
      const F = '"Pretendard Variable", Pretendard, "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif';
      x.fillStyle = '#f6f1e8'; x.fillRect(0, 0, W, H);
      x.fillStyle = '#efe7d8'; x.beginPath(); x.arc(1040, 40, 340, 0, Math.PI * 2); x.fill();
      x.fillStyle = '#d9482b'; x.fillRect(72, 84, 12, 40);
      x.fillStyle = '#a5301a'; x.font = '700 30px ' + F; x.fillText('조건문 · ' + (info.topic || '') + ' · ' + (info.label || ''), 100, 116);
      x.fillStyle = '#1f1b16'; x.font = '850 76px ' + F;
      const ql = wrapCanvas(x, '“' + info.text + '”', 940);
      let y = 230; ql.forEach((ln) => { x.fillText(ln, 66, y); y += 92; });
      y += 20;
      x.font = '700 30px ' + F; x.fillStyle = '#6f665b'; x.fillText('이 조건에서 6곳 AI가 꼽은 후보', 72, y); y += 58;
      (info.cands || []).slice(0, 3).forEach((name, i) => {
        x.fillStyle = '#a5301a'; x.font = '800 36px ' + F; x.fillText(String(i + 1), 72, y);
        x.fillStyle = '#1f1b16'; x.font = '800 44px ' + F;
        const nl = wrapCanvas(x, name, 860); nl.slice(0, 2).forEach((ln, k) => { x.fillText(ln, 120, y + k * 54); });
        y += 54 * nl.length;
        const f = (info.firsts || [])[i] || 0, m = (info.mentions || [])[i] || 0;
        x.fillStyle = '#6f665b'; x.font = '600 28px ' + F; x.fillText('6곳 중 ' + m + '곳 언급 · ' + (f ? f + '곳이 1위로' : '1위로 꼽힌 AI 없음'), 120, y + 6);
        y += 86;
      });
      x.fillStyle = '#6f665b'; x.font = '600 26px ' + F;
      x.fillText('출처: GenRank.com · 측정 주 ' + WEEK_TEXT + ' · 방법론 v' + METHOD_TEXT, 72, H - 78);
      x.fillText('pinuna.github.io/conditionmun', 72, H - 40);
      c.toBlob((blob) => {
        if (!blob) { toast('카드를 만들지 못했어요.'); return; }
        const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = '조건문-' + slug + '.png';
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 3000);
        toast('조건 카드 PNG를 저장했어요.');
      }, 'image/png');
    } catch (e) { toast('카드를 만들지 못했어요.'); }
  }
  let WEEK_TEXT = '', METHOD_TEXT = '';

  /* ── v4: 새 측정 주 배너 ── */
  function showNewWeek(prev, cur) {
    if (!cur || !prev || prev === cur) return;
    const main = document.getElementById('main');
    if (!main || document.getElementById('newWeekBanner')) return;
    const d = document.createElement('div');
    d.id = 'newWeekBanner'; d.className = 'week-banner';
    d.setAttribute('role', 'status');
    d.textContent = '새 측정 주 스냅샷이에요 (' + prev + ' → ' + cur + '). 지난번에 본 순위와 달라졌는지 확인해 보세요.';
    main.insertBefore(d, main.firstChild);
  }

  redirectOldHash();
  window.addEventListener('hashchange', redirectOldHash);
  updateBadge();
  renderNoteList();
  renderNotesPage();
  checkSnapshot();
})();
