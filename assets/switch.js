/* 조건문 v8 — 조건 스위치: 왼쪽 조건 ↔ 오른쪽 조건을 넘기면 6곳 AI의 1위가 바뀐다.
   데이터: window.CM_SWITCH (build_site.py build_switch_data_js 가 만든 정적 JSON)
   계산: 두 조건의 model_top(AI별 1위 후보)을 비교해 바뀐 AI 수와 1위 목록을 그린다. */
(() => {
  'use strict';

  const D = window.CM_SWITCH;
  if (!D) return;
  const BASE = (document.body && document.body.dataset.base) || './';
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const topicByKey = {};
  (D.topics || []).forEach((t) => { topicByKey[t.key] = t; });

  function condOf(topic, slug) {
    return (topic.conditions || []).find((c) => c.slug === slug) || topic.conditions[0];
  }

  function counts(topic, a, b) {
    const pa = a.model_top || {}, pb = b.model_top || {};
    let compared = 0, flips = 0;
    (D.panel || []).forEach((m) => {
      const va = pa[m], vb = pb[m];
      if (va == null && vb == null) return;
      compared += 1;
      if (va !== vb) flips += 1;
    });
    return { compared, flips };
  }

  function rowsHtml(topic, a, b, side) {
    const pa = a.model_top || {}, pb = b.model_top || {};
    return (D.panel || []).map((m) => {
      const cur = side === 'a' ? pa[m] : pb[m];
      const oth = side === 'a' ? pb[m] : pa[m];
      const changed = pa[m] !== pb[m];
      const badge = changed ? '<span class="sw-badge">바뀜</span>' : '<span class="sw-badge same">그대로</span>';
      const other = (cur != null || oth != null)
        ? `<span class="sw-other">다른 쪽: ${oth != null ? esc(oth) : '1위 없음'}</span>` : '';
      const color = (D.colors && D.colors[m]) || '#6f665b';
      return `<li class="sw-row"><span class="sw-m"><i style="background:${esc(color)}"></i>${esc(m)}</span>`
        + `<span class="sw-v">${cur != null ? esc(cur) : '1위 후보 없음'}${badge}${other}</span></li>`;
    }).join('');
  }

  function init(root) {
    const state = {
      key: root.getAttribute('data-topic') || D.topics[0].key,
      a: root.getAttribute('data-a') || '',
      b: root.getAttribute('data-b') || '',
      side: 'a',
    };
    const q = (sel) => root.querySelector(sel);
    const qa = (sel) => [...root.querySelectorAll(sel)];
    if (!state.a || !state.b) {
      const t0 = topicByKey[state.key];
      state.a = state.a || t0.pair[0];
      state.b = state.b || t0.pair[1];
    }

    function render() {
      const topic = topicByKey[state.key] || D.topics[0];
      const a = condOf(topic, state.a), b = condOf(topic, state.b);
      state.a = a.slug; state.b = b.slug;

      qa('[data-sw-topic]').forEach((el) => {
        const on = el.getAttribute('data-sw-topic') === topic.key;
        el.classList.toggle('on', on);
        el.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
      const selA = q('[data-sw-a]'), selB = q('[data-sw-b]');
      if (selA) { selA.innerHTML = topic.conditions.map((c) => `<option value="${esc(c.slug)}"${c.slug === a.slug ? ' selected' : ''}>${esc(c.label)}</option>`).join(''); selA.value = a.slug; }
      if (selB) { selB.innerHTML = topic.conditions.map((c) => `<option value="${esc(c.slug)}"${c.slug === b.slug ? ' selected' : ''}>${esc(c.label)}</option>`).join(''); selB.value = b.slug; }

      const nameA = q('[data-sw-a-name]'), nameB = q('[data-sw-b-name]');
      if (nameA) nameA.textContent = a.label;
      if (nameB) nameB.textContent = b.label;

      const toggle = q('[data-sw-toggle]');
      if (toggle) toggle.setAttribute('aria-checked', state.side === 'b' ? 'true' : 'false');
      const boxA = q('[data-sw-side="a"]'), boxB = q('[data-sw-side="b"]');
      if (boxA) boxA.classList.toggle('on', state.side === 'a');
      if (boxB) boxB.classList.toggle('on', state.side === 'b');

      const cnt = q('[data-sw-count]');
      if (a.slug === b.slug) {
        if (cnt) cnt.innerHTML = '왼쪽과 오른쪽 조건이 같습니다 — 다른 조건을 고르세요.';
      } else {
        const c = counts(topic, a, b);
        if (cnt) cnt.innerHTML = `<b>${c.compared}곳 중 ${c.flips}곳</b>의 1위가 바뀝니다`;
      }
      const rows = q('[data-sw-rows]');
      if (rows) rows.innerHTML = rowsHtml(topic, a, b, state.side);

      const qline = q('[data-sw-q]');
      if (qline) qline.innerHTML = `“${esc(a.text)}” ↔ “${esc(b.text)}”`;

      const copyA = q('[data-sw-copy="a"]'), copyB = q('[data-sw-copy="b"]');
      if (copyA) copyA.setAttribute('data-copy-q', a.text);
      if (copyB) copyB.setAttribute('data-copy-q', b.text);
      const linkA = q('[data-sw-link="a"]'), linkB = q('[data-sw-link="b"]');
      if (linkA) linkA.setAttribute('href', BASE + 'c/' + encodeURIComponent(a.slug) + '/');
      if (linkB) linkB.setAttribute('href', BASE + 'c/' + encodeURIComponent(b.slug) + '/');
    }

    root.addEventListener('click', (ev) => {
      const chip = ev.target.closest('[data-sw-topic]');
      if (chip) {
        const key = chip.getAttribute('data-sw-topic');
        const t = topicByKey[key];
        if (!t) return;
        state.key = key; state.a = t.pair[0]; state.b = t.pair[1]; state.side = 'a';
        render();
        return;
      }
      const tog = ev.target.closest('[data-sw-toggle]');
      if (tog) {
        state.side = state.side === 'a' ? 'b' : 'a';
        if (navigator.vibrate) { try { navigator.vibrate(8); } catch (e) { /* 진동 없음 */ } }
        render();
        return;
      }
      const sideBox = ev.target.closest('[data-sw-side]');
      if (sideBox && !ev.target.closest('a')) {
        state.side = sideBox.getAttribute('data-sw-side');
        render();
      }
    });

    root.addEventListener('change', (ev) => {
      if (ev.target.matches('[data-sw-a]')) { state.a = ev.target.value; render(); }
      if (ev.target.matches('[data-sw-b]')) { state.b = ev.target.value; render(); }
    });

    render();
  }

  document.querySelectorAll('[data-sw]').forEach(init);
})();
