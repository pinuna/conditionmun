/* AI 추천 유통기한 — 라벨 렌더 · 카운트다운 · 저장 · .ics · 상태 시험 (서버 없음, 브라우저 안에서만) */
(function () {
  "use strict";
  var D = window.EXPIRY_DATA || {};
  var DAY = 86400000;

  function $(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function md(s) { var p = String(s || "").split("-"); return p.length === 3 ? (+p[1]) + "/" + (+p[2]) : s; }
  function toast(msg) {
    var t = $("toast"); if (!t) return;
    t.textContent = msg; t.classList.add("on");
    clearTimeout(toast._t); toast._t = setTimeout(function () { t.classList.remove("on"); }, 2200);
  }
  function download(name, text, mime) {
    try {
      var blob = new Blob([text], { type: mime || "text/plain;charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob); a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    } catch (err) { toast("내려받을 수 없어요 — 브라우저를 확인해 주세요"); }
  }
  function copyToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(text);
    return new Promise(function (res, rej) {
      try {
        var ta = document.createElement("textarea"); ta.value = text; ta.setAttribute("readonly", "");
        ta.style.position = "fixed"; ta.style.left = "-999px"; document.body.appendChild(ta);
        ta.select(); document.execCommand("copy"); ta.remove(); res();
      } catch (e) { rej(e); }
    });
  }
  function icsEsc(s) { return String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n"); }

  function qOf(slug) { return (D.questions || {})[slug] || null; }
  function base() { return (document.body && document.body.getAttribute("data-base")) || ""; }
  function curSlug() {
    var bq = document.body && document.body.getAttribute("data-q");
    if (bq && qOf(bq)) return bq;
    var sel = $("qpick");
    if (sel && qOf(sel.value)) return sel.value;
    return D.default_slug || Object.keys(D.questions || {})[0] || "";
  }

  // ── 라벨 렌더 ─────────────────────────────────────────────────────────
  function renderLabel(slug) {
    var q = qOf(slug); if (!q) return;
    var name = q.top_name || "—";
    var ln = $("labName"), lm = $("labMeta"), lw = $("labWeeks"), ls = $("labStreak"), lc = $("labChanged");
    if (ln) ln.textContent = name;
    if (lm) {
      var bits = [];
      bits.push("<b>" + esc(D.n_models || 6) + "곳 중 " + esc(q.firsts) + "곳이 1위</b> · " + esc(q.mentions) + "곳이 언급");
      if (q.entity_slug) bits.push('<a href="' + esc(base() + "e/" + encodeURIComponent(q.entity_slug) + "/") + '">GenRank 엔티티 ↗</a>');
      bits.push('<a href="' + esc(base() + "q/" + encodeURIComponent(slug) + "/") + '">질문 원문 ↗</a>');
      lm.innerHTML = bits.join(" · ");
    }
    if (ls) ls.textContent = "4주 중 " + q.weeks_won + "주 1위 · 연속 " + q.streak + "주";
    if (lc) lc.textContent = "이번 주에 1위를 바꾼 AI: " + D.n_models + "곳 중 " + q.changed_models + "곳";
    if (lw) {
      var html = "";
      for (var i = 0; i < q.winners.length; i++) {
        var isNow = i === q.winners.length - 1;
        var same = i > 0 && q.same_prev[i];
        var cls, em;
        if (isNow) { cls = "is-now"; em = "이번 주 1위"; }
        else if (i === 0) { cls = ""; em = "1위"; }
        else if (same) { cls = "is-same"; em = "같음"; }
        else { cls = "is-diff"; em = "바뀜"; }
        html += '<li class="' + cls + '"><i>' + esc(md(D.weeks[i])) + "</i><b>" + esc(q.winners[i] || "—") + "</b><em>" + em + "</em></li>";
      }
      lw.innerHTML = html;
    }
    // 저장 버튼 라벨 상태
    var sb = $("saveBtn");
    if (sb) {
      var saved = loadSaved().some(function (x) { return x.slug === slug; });
      sb.textContent = saved ? "저장됨 ✓" : "이 1위 저장";
    }
  }

  // ── 유통기한 카운트다운 ───────────────────────────────────────────────
  var tickTimer = null;
  function targetMs() {
    var t = Date.parse(D.next_at || "");
    if (isNaN(t)) return 0;
    return t;
  }
  function pad(n) { return String(n).padStart(2, "0"); }
  function tick() {
    var el = $("labClock"), dd = $("labD");
    if (!el) return;
    var target = targetMs(); if (!target) return;
    var now = Date.now(), diff = target - now;
    if (diff <= 0) {
      el.textContent = "유통기한이 지났습니다 — 새 측정을 기다리는 중";
      el.classList.add("is-over");
      if (dd) { dd.textContent = "지남"; dd.classList.add("is-over"); }
      return;
    }
    el.classList.remove("is-over");
    var days = Math.floor(diff / DAY), h = Math.floor((diff % DAY) / 3600000), m = Math.floor((diff % 3600000) / 60000), s = Math.floor((diff % 60000) / 1000);
    el.textContent = (days > 0 ? days + "일 " : "") + pad(h) + ":" + pad(m) + ":" + pad(s);
    if (dd) { dd.textContent = "D-" + days; dd.classList.remove("is-over"); }
  }
  function initClock() {
    if (tickTimer) clearInterval(tickTimer);
    tick(); tickTimer = setInterval(tick, 1000);
  }

  // ── 저장 (localStorage) ──────────────────────────────────────────────
  var LS = "expiry_saved_v1";
  function loadSaved() {
    try { return JSON.parse(localStorage.getItem(LS) || "[]") || []; } catch (e) { return []; }
  }
  function storeSaved(list) {
    try { localStorage.setItem(LS, JSON.stringify(list)); } catch (e) {}
  }
  function renderSaved() {
    var box = $("savedList"); if (!box) return;
    var list = loadSaved();
    if (!list.length) {
      box.innerHTML = '<p class="saved-empty">아직 저장한 1위가 없어요. 위 라벨에서 [이 1위 저장]을 누르면 이 기기에만 남습니다(서버로 보내지 않습니다).</p>';
      return;
    }
    var html = "";
    var target = targetMs();
    for (var i = 0; i < list.length; i++) {
      var it = list[i], q = qOf(it.slug);
      var text = q ? q.text : it.slug;
      var dleft = target ? Math.floor((target - Date.now()) / DAY) : 0;
      var meta = "측정 주 " + esc(it.week || D.week || "") + " · " + (target && target - Date.now() > 0 ? ("유통기한 D-" + dleft) : "유통기한 지남");
      html += '<div class="saved-item"><div><a href="' + esc(base() + "q/" + encodeURIComponent(it.slug) + "/") + '"><b>' + esc(it.name || text) + '</b></a>'
        + '<span class="s-meta' + (target && target - Date.now() <= 0 ? " is-over" : "") + '">' + esc(text) + " · " + meta + "</span></div>"
        + '<button type="button" data-del="' + i + '" aria-label="저장 빼기">빼기</button></div>';
    }
    box.innerHTML = html;
  }
  function initSaved() {
    var box = $("savedList"); if (!box) return;
    box.addEventListener("click", function (ev) {
      var t = ev.target, list = loadSaved();
      if (t && t.getAttribute && t.getAttribute("data-del") != null) {
        list.splice(+t.getAttribute("data-del"), 1); storeSaved(list); renderSaved(); toast("저장에서 뺐어요");
      }
    });
    renderSaved();
  }

  // ── .ics ─────────────────────────────────────────────────────────────
  function sunday9Kst() {
    // 다음 일요일 09:00 KST(UTC+9) = 일요일 00:00 UTC
    var nowK = new Date(Date.now() + 9 * 3600000);
    var wd = nowK.getUTCDay(); // 0=일
    var add = (7 - wd) % 7;
    if (add === 0) { // 오늘이 일요일이면 이미 오늘 09:00 이전이면 오늘, 지났으면 다음 주
      var hm = nowK.getUTCHours() * 60 + nowK.getUTCMinutes();
      if (hm >= 9 * 60) add = 7;
    }
    var d = new Date(Date.UTC(nowK.getUTCFullYear(), nowK.getUTCMonth(), nowK.getUTCDate() + add, 0, 0, 0));
    return d;
  }
  function flushUtc(d) {
    return d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) + "T" + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + "00Z";
  }
  function buildIcs(slug) {
    var q = qOf(slug) || { text: slug, label: slug };
    var start = sunday9Kst();
    var share = location.origin + location.pathname + "?q=" + encodeURIComponent(slug);
    return [
      "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//AI 추천 유통기한//GenRank 0218//KO", "CALSCALE:GREGORIAN",
      "BEGIN:VEVENT",
      "UID:expiry-" + encodeURIComponent(slug) + "-" + flushUtc(start) + "@pinuna.github.io",
      "DTSTART:" + flushUtc(start), "DURATION:PT15M",
      "RRULE:FREQ=WEEKLY;BYDAY=SU",
      "SUMMARY:" + icsEsc("AI 추천 유통기한 — " + (q.label || q.text) + " 1위 다시 확인"),
      "DESCRIPTION:" + icsEsc("질문: " + q.text + "\n이번 주 1위: " + (q.top_name || "") + " (" + (q.firsts || 0) + "곳이 1위 · " + (q.mentions || 0) + "곳 언급)\n4주 기록: " + (q.winners || []).join(" → ") + "\n측정 주 " + (D.week || "") + " · GenRank.com API 응답 기준. 새 측정 주가 나오면 이 라벨을 다시 확인하세요.\n" + share),
      "URL:" + share, "END:VEVENT", "END:VCALENDAR", ""
    ].join("\r\n");
  }

  // ── 상태 시험: 지연 1.5초 · 빈 결과 · 연결 실패 · 정상으로 ─────────────
  var lockedState = false;
  function initStateTest() {
    var box = $("stateTest"); if (!box) return;
    var week = D.week || "";
    var top = $("dataState"), live = $("liveCheck");
    var orig = {
      top: top ? top.textContent : "", topCls: top ? top.className : "",
      live: live ? live.textContent : "", liveCls: live ? live.className : ""
    };
    var timer = null;
    function setTop(msg, cls) { if (top) { top.textContent = msg; top.className = "data-state " + cls; } }
    function setLive(msg, cls) { if (live) { live.textContent = msg; live.className = "live-check " + cls; } }
    function restore() {
      if (timer) { clearTimeout(timer); timer = null; }
      lockedState = false;
      if (top) { top.textContent = orig.top; top.className = orig.topCls; }
      if (live) { live.textContent = orig.live; live.className = orig.liveCls; }
      var em = $("labEmpty"); if (em) em.hidden = true;
      renderLabel(curSlug());
    }
    function apply(st) {
      if (timer) { clearTimeout(timer); timer = null; }
      if (st === "ok") { restore(); return; }
      restore(); lockedState = true;
      if (st === "slow") {
        setTop("자료 상태: 정상 (저장본) · 측정 주 " + week, "is-ok");
        setLive("자료 확인 중… — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다", "is-ok");
        timer = setTimeout(function () {
          setTop("자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 " + week + ")으로 표시합니다", "is-warn");
          setLive("연결이 느려요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn");
        }, 1500);
      } else if (st === "fail") {
        setTop("자료 상태: 오프라인 폴백 — data/expiry.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다", "is-warn");
        setLive("자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn");
      } else if (st === "empty") {
        var em = $("labEmpty"); if (em) em.hidden = false;
        if ($("labName")) $("labName").textContent = "아직 답이 없습니다";
        if ($("labMeta")) $("labMeta").innerHTML = "";
        if ($("labWeeks")) $("labWeeks").innerHTML = "";
        if ($("labStreak")) $("labStreak").textContent = "—";
        if ($("labChanged")) $("labChanged").textContent = "";
      }
    }
    box.addEventListener("click", function (ev) {
      var b = ev.target && ev.target.closest ? ev.target.closest("button[data-st]") : null;
      if (!b) return;
      apply(b.getAttribute("data-st"));
    });
    var m = (location.search || "").match(/[?&]state=(slow|offline|fail|empty)/);
    if (m) apply(m[1] === "offline" ? "fail" : m[1]);
  }

  // ── 자료 확인: 느린 응답·실패를 화면에 알린다 (1.5초 느림 · 8초 중단) ──
  function checkStatus() {
    var box = $("liveCheck"), top = $("dataState");
    if (!box && !top) return;
    var week = D.week || "", gen = D.generated_at || "";
    function nowHM() {
      var n = new Date(Date.now() + 9 * 3600 * 1000);
      return pad(n.getUTCHours()) + ":" + pad(n.getUTCMinutes());
    }
    function put(footMsg, cls, topMsg) {
      if (lockedState) return;
      if (box) { box.textContent = footMsg; box.className = "live-check " + cls; }
      if (top) { top.textContent = topMsg || footMsg; top.className = "data-state " + cls; }
    }
    var done = false;
    var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    var slow = setTimeout(function () {
      if (done) return;
      put("연결이 느려요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn",
        "자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 " + week + ")으로 표시합니다");
    }, 1500);
    var hard = setTimeout(function () { if (ctrl && !done) ctrl.abort(); }, 8000);
    function fail() {
      if (done) return; done = true;
      clearTimeout(slow); clearTimeout(hard);
      put("자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn",
        "자료 상태: 오프라인 폴백 — data/expiry.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다");
    }
    if (typeof fetch !== "function") { fail(); return; }
    var base = (document.body && document.body.getAttribute("data-base")) || "";
    fetch(base + "data/expiry.json", { signal: ctrl ? ctrl.signal : undefined, cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (j) {
        if (done) return; done = true;
        clearTimeout(slow); clearTimeout(hard);
        var wk = j.week || week;
        put("자료 확인됨 — data/expiry.json · 측정 주 " + wk + " · 다음 측정 주가 나오면 snapshot.py → expiry.py → build_site.py가 다시 씁니다.", "is-ok",
          "자료 상태: 정상 · 측정 주 " + wk + " · 마지막 갱신 " + (j.generated_at || gen) + " · " + nowHM() + " 확인");
      })
      .catch(fail);
  }

  // ── 시작 ─────────────────────────────────────────────────────────────
  function init() {
    checkStatus();
    var sel = $("qpick");
    var bq = document.body && document.body.getAttribute("data-q");
    var params = (location.search || "");
    var mq = params.match(/[?&]q=([^&]+)/);
    if (sel && !bq && mq) {
      var want = decodeURIComponent(mq[1]);
      if (qOf(want)) {
        sel.value = want;
      }
    }
    var slug = curSlug();
    if (sel) {
      sel.addEventListener("change", function () {
        var s = sel.value;
        renderLabel(s);
        try { history.replaceState(null, "", location.pathname + "?q=" + encodeURIComponent(s)); } catch (e) {}
      });
    }
    if ($("labelCard")) { renderLabel(slug); initClock(); }
    initSaved();
    initStateTest();

    var icsBtn = $("icsBtn");
    if (icsBtn) icsBtn.addEventListener("click", function () {
      var s = curSlug(), q = qOf(s) || {};
      download("유통기한-" + s + ".ics", buildIcs(s));
      toast("캘린더 파일(.ics)을 내려받았어요 — 매주 일요일 9시에 알려 드려요");
    });
    var saveBtn = $("saveBtn");
    if (saveBtn) saveBtn.addEventListener("click", function () {
      var s = curSlug(), q = qOf(s); if (!q) return;
      var list = loadSaved().filter(function (x) { return x.slug !== s; });
      var existed = loadSaved().some(function (x) { return x.slug === s; });
      if (existed) {
        storeSaved(list); toast("저장에서 뺐어요"); renderSaved(); renderLabel(s); return;
      }
      list.unshift({ slug: s, name: q.top_name || "", week: D.week || "" });
      storeSaved(list); renderSaved(); renderLabel(s);
      toast("이 기기에 저장했어요 — 다시 열면 유통기한을 다시 셉니다");
    });
    var copyBtn = $("copyBtn");
    if (copyBtn) copyBtn.addEventListener("click", function () {
      var s = curSlug();
      var url = location.origin + location.pathname + "?q=" + encodeURIComponent(s);
      copyToClipboard(url).then(function () { toast("이 라벨 주소를 복사했어요"); },
        function () { toast("복사할 수 없어요 — 주소창을 복사해 주세요"); });
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
