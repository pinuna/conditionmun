/* 조건문 v8 — 내 1위 찜: 후보를 찜하면 4주 생존 도장과 주간 확인(.ics)이 붙는다.
   저장: localStorage('conditionmun.watch.v2') — 이 기기에만.
   기록: window.CM_SWITCH.history (4주 주간 1위, /questions/{slug}/results?week=). */
(() => {
  'use strict';

  const D = window.CM_SWITCH;
  if (!D) return;
  const BASE = (document.body && document.body.dataset.base) || './';
  const KEY = 'conditionmun.watch.v2';
  const WEEKS = (D.history && D.history.weeks) || [];
  const TOP = (D.history && D.history.top) || {};
  const PANEL_N = (D.panel || []).length || 6;
  const COND = window.CM_CONDITIONS || {};

  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const idOf = (slug, name) => slug + '|' + name;

  function getList() {
    try { const v = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(v) ? v.filter((x) => x && x.slug && x.name) : []; }
    catch (e) { return []; }
  }
  function setList(list) {
    try { localStorage.setItem(KEY, JSON.stringify(list.slice(0, 60))); } catch (e) { /* 저장 불가해도 계속 */ }
    reflect();
  }

  function stampsOf(slug, name) {
    return WEEKS.map((w) => {
      const map = (TOP[w] || {})[slug] || {};
      const n = Object.values(map).filter((v) => v === name).length;
      return { week: w, n };
    });
  }

  function nextWhen() {
    const wk = D.nextWeek || '';
    if (!wk) return '';
    const d = new Date(wk + 'T00:00:00+09:00');
    const day = ['일', '월', '화', '수', '목', '금', '토'][d.getDay()] || '';
    return wk + (day ? '(' + day + ')' : '');
  }

  function itemHtml(it, full) {
    const info = COND[it.slug] || { label: '', topic: '', text: '' };
    const st = stampsOf(it.slug, it.name);
    const last = st.length ? st[st.length - 1] : { n: 0 };
    const cells = st.map((s, i) => `<span class="wstamp${s.n > 0 ? ' on' : ''}${i === st.length - 1 ? ' now' : ''}">`
      + `<em>${esc(s.week.slice(5))}</em><b>${s.n}</b></span>`).join('');
    const note = full
      ? `<p class="w-meta">${esc(info.topic || '')} · <a href="${BASE}c/${encodeURIComponent(it.slug)}/">‘${esc(info.label || '')}’ 조건 시트 →</a></p>`
      : '';
    return `<article class="watch-item">${note}
      <h3 class="w-name">${esc(it.name)}</h3>
      <p class="w-stamps" aria-label="4주 각 주에 이 후보를 1위로 꼽은 AI 수">${cells}</p>
      <p class="w-now">이번 주 <b>${last.n}/${PANEL_N}곳</b>이 1위로 꼽음 · 다음 확인 ${esc(nextWhen())} 09:00</p>
      <p class="w-acts"><button type="button" class="btn small" data-watch-del="${esc(idOf(it.slug, it.name))}">찜 취소</button></p>
    </article>`;
  }

  function renderBoxes() {
    const list = getList();
    document.querySelectorAll('[data-watch-box]').forEach((box) => {
      const full = box.getAttribute('data-watch-mode') === 'full';
      if (!list.length) {
        box.innerHTML = full
          ? '<div class="empty"><b>아직 찜한 1위가 없어요.</b>조건 페이지의 후보 목록에서 ‘☆ 찜’을 누르면 여기에 4주 도장 줄이 붙습니다.</div>'
          : '';
        return;
      }
      const head = `<p class="watch-count">찜한 1위 <b>${list.length}</b>개 · 4주 기록은 ${esc(WEEKS[0] || '')}~${esc(WEEKS[WEEKS.length - 1] || '')}</p>`;
      box.innerHTML = head + `<div class="watch-list">${list.map((it) => itemHtml(it, full)).join('')}</div>`;
    });
  }

  function reflect() {
    const list = getList();
    const ids = new Set(list.map((x) => idOf(x.slug, x.name)));
    document.querySelectorAll('[data-watch]').forEach((btn) => {
      const on = ids.has(idOf(btn.getAttribute('data-watch'), btn.getAttribute('data-watch-name')));
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.classList.toggle('on', on);
      btn.textContent = on ? '★ 찜함' : '☆ 찜';
    });
    renderBoxes();
  }

  function icsDate(d) {
    const p = (n) => String(n).padStart(2, '0');
    return `${d.getUTCFullYear()}${p(d.getUTCMonth() + 1)}${p(d.getUTCDate())}T${p(d.getUTCHours())}${p(d.getUTCMinutes())}00Z`;
  }

  function buildIcs(list) {
    const startStr = (D.nextWeek || '').slice(0, 10);
    let first = new Date((startStr || D.today) + 'T00:00:00Z');   // KST 09:00 = UTC 00:00
    if (isNaN(first.getTime())) first = new Date();
    const end = new Date(first.getTime() + 30 * 60000);
    const until = new Date(first.getTime() + 21 * 24 * 3600000);
    const escI = (s) => String(s || '').replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\n/g, '\\n');
    const names = list.length
      ? list.map((x) => '- ' + x.name + ' (' + ((COND[x.slug] || {}).label || x.slug) + ')').join('\n')
      : '- (아직 찜한 1위가 없어요 — 조건 페이지에서 ☆ 찜을 누르세요)';
    const desc = 'GenRank.com 새 측정 주가 나왔어요. 같은 질문·같은 AI의 1위는 다음 주에 절반 이상이 바뀝니다.\n찜한 1위:\n' + names + '\n확인: https://pinuna.github.io/conditionmun/watch/';
    const lines = [
      'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//conditionmun//AI 1위 생존 확인//KO', 'CALSCALE:GREGORIAN',
      'BEGIN:VEVENT',
      'UID:conditionmun-watch-' + Date.now().toString(36) + '@pinuna.github.io',
      'DTSTAMP:' + icsDate(new Date()),
      'DTSTART:' + icsDate(first),
      'DTEND:' + icsDate(end),
      'RRULE:FREQ=WEEKLY;BYDAY=SU;UNTIL=' + icsDate(until),
      'SUMMARY:' + escI('조건문 — 찜한 1위가 아직 1위인가 확인'),
      'DESCRIPTION:' + escI(desc),
      'URL:https://pinuna.github.io/conditionmun/watch/',
      'BEGIN:VALARM', 'ACTION:DISPLAY', 'DESCRIPTION:' + escI('조건문 — 내 1위 찜 확인'), 'TRIGGER:-PT15M', 'END:VALARM',
      'END:VEVENT', 'END:VCALENDAR', '',
    ];
    return lines.join('\r\n');
  }

  function download(name, text) {
    try {
      const blob = new Blob([text], { type: 'text/calendar;charset=utf-8' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    } catch (e) { /* 다운로드 차단 시 무시 */ }
  }

  document.addEventListener('click', (ev) => {
    const w = ev.target.closest('[data-watch]');
    if (w) {
      const slug = w.getAttribute('data-watch');
      const name = w.getAttribute('data-watch-name');
      const id = idOf(slug, name);
      const list = getList();
      const i = list.findIndex((x) => idOf(x.slug, x.name) === id);
      if (i >= 0) list.splice(i, 1); else list.unshift({ slug, name, added: new Date().toISOString() });
      setList(list);
      return;
    }
    const del = ev.target.closest('[data-watch-del]');
    if (del) {
      const id = del.getAttribute('data-watch-del');
      setList(getList().filter((x) => idOf(x.slug, x.name) !== id));
      return;
    }
    const ics = ev.target.closest('[data-watch-ics]');
    if (ics) {
      download('조건문-주간확인.ics', buildIcs(getList()));
    }
  });

  reflect();
})();
