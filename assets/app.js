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
    if (el) el.textContent = String(getNotes().length);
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
    root.innerHTML = notes.map((n) => {
      const info = conditionInfo(n.slug);
      return `
        <article class="note-card">
          <div class="src">${esc(info.topic || n.topicName || '')}${(info.label || n.label) ? ' · ' + esc(info.label || n.label) : ''}</div>
          <h2 class="q">“${esc(info.text || n.question || '')}”</h2>
          <div class="a">${esc(n.answer)}</div>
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
        el.textContent = '스냅샷 확인됨 · ' + (m.week_start || '') + ' 주 · ' + (m.generated_at || '');
      })
      .catch(() => {
        clearTimeout(hard); clearTimeout(slow);
        el.classList.add('warn');
        el.textContent = '스냅샷을 확인하지 못했어요(오프라인 또는 응답 지연). 아래 내용은 마지막 스냅샷으로 표시됩니다.';
      });
  }

  redirectOldHash();
  window.addEventListener('hashchange', redirectOldHash);
  updateBadge();
  renderNoteList();
  renderNotesPage();
  checkSnapshot();
})();
