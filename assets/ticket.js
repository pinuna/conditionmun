/* 취소표 — 브라우저 안에서 계산 (서버로 보내는 값 없음)
   규칙 표는 assets/rules.js (build_site.py가 rules.py에서 생성),
   낱말 자료는 assets/ticket_data.js (data/words.json · data/cancel.json) */
(function () {
  "use strict";
  var R = window.CANCEL_RULES;
  if (!R) return;
  var D = window.TICKET_DATA || {};
  var HOL = {};
  R.holidays.forEach(function (h) { HOL[h] = true; });
  var DAY = 86400000;
  var STORE = "ticket.saved.v1";
  var state = { word: "위약금" };
  var el = {};

  function $(id) { return document.getElementById(id); }
  function parseISO(s) {
    var p = String(s).split("-");
    return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2]));
  }
  function iso(d) { return d.toISOString().slice(0, 10); }
  function addDays(d, n) { return new Date(d.getTime() + n * DAY); }
  function todayKST() {
    var n = new Date(Date.now() + 9 * 3600 * 1000);
    return new Date(Date.UTC(n.getUTCFullYear(), n.getUTCMonth(), n.getUTCDate()));
  }
  function md(s) { var d = parseISO(s); return (d.getUTCMonth() + 1) + "/" + d.getUTCDate(); }
  function dko(s) {
    var d = parseISO(s);
    return (d.getUTCMonth() + 1) + "/" + d.getUTCDate() + "(" + R.weekday_ko[(d.getUTCDay() + 6) % 7] + ")";
  }
  function won(n) { return Number(n).toLocaleString("ko-KR") + "원"; }
  function pct(x) { return Math.round(x * 100) + "%"; }
  function josa(w) { var c = String(w).charCodeAt(String(w).length - 1); return (c >= 0xAC00 && c <= 0xD7A3 && ((c - 0xAC00) % 28)) ? "을" : "를"; }
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }

  // ── 규칙: rules.py 와 같은 표 ──
  function seasonOf(d) {
    var v = (d.getUTCMonth() + 1) * 100 + d.getUTCDate();
    if (v >= 1220 || v <= 220) return "winter";
    if (v >= 715 && v <= 824) return "summer";
    return null;
  }
  function isWeekend(ck) {
    var wd = ck.getUTCDay(); // 0=일 … 5=금 6=토
    if (wd === 5 || wd === 6) return true;
    return !!HOL[iso(addDays(ck, 1))];
  }
  function classify(ck) {
    var season = seasonOf(ck);
    var weekend = isWeekend(ck);
    var key = (season ? "peak" : "off") + (weekend ? "_weekend" : "_weekday");
    return { season: season, weekend: weekend, table: key, name: R.tables[key].name };
  }
  function stageIndex(stages, d) {
    for (var i = 0; i < stages.length; i++) {
      var st = stages[i];
      if (st.min_d != null && d < st.min_d) continue;
      if (st.max_d != null && d > st.max_d) continue;
      return i;
    }
    return null;
  }
  function schedule(checkinIso, today, amount, within24) {
    var ck = parseISO(checkinIso);
    var d = Math.round((ck - today) / DAY);
    var cls = classify(ck);
    var stages = R.tables[cls.table].stages;
    var rows = stages.map(function (st, i) {
      var from = null, to = null;
      if (st.min_d != null && st.max_d != null) {
        from = addDays(ck, -st.max_d); to = addDays(ck, -st.min_d);
      } else if (st.min_d != null) {
        to = addDays(ck, -st.min_d);
      } else {
        from = addDays(ck, -st.max_d); to = ck;
      }
      return {
        i: i, label: st.label, deduct: st.deduct, refundRate: 1 - st.deduct,
        refund: Math.round(amount * (1 - st.deduct)),
        deductWon: Math.round(amount * st.deduct),
        from: from ? iso(from) : null, to: to ? iso(to) : null
      };
    });
    var base = { checkin: checkinIso, today: iso(today), d: d, cls: cls, rows: rows, past: d < 0 };
    if (d < 0) return base;
    var idx = stageIndex(stages, d);
    base.stageIndex = idx;
    return base;
  }

  // ── 열 칸: 공제율 × 10 을 반올림한 칸이 찢겨 나간다 (0% → 0칸, 90% → 9칸) ──
  function tornOf(deduct) { return Math.round(deduct * 10); }
  function stopsOf(s) {
    if (s.past) return [];
    var idx = s.stageIndex == null ? 0 : s.stageIndex;
    return s.rows.slice(idx);
  }
  function stopIsToday(row, todayIso) {
    if (!row) return false;
    var a = row.from ? row.from <= todayIso : true;
    var b = row.to ? todayIso <= row.to : true;
    return a && b;
  }
  function rangeText(r) {
    if (r.from && r.to) return r.from === r.to ? md(r.from) : md(r.from) + "–" + md(r.to);
    if (r.to) return "~" + md(r.to);
    return md(r.from) + "~";
  }
  function stopLabel(row, todayIso) {
    return stopIsToday(row, todayIso) ? "오늘 " + md(todayIso) : rangeText(row);
  }
  function stopWhen(row, todayIso) {
    if (stopIsToday(row, todayIso)) return "오늘(" + md(todayIso) + ") 취소하면";
    if (row.from && row.to && row.from !== row.to) return dko(row.from) + "–" + dko(row.to) + "에 취소하면";
    return dko(row.from || row.to) + "에 취소하면";
  }
  function resultParts(s, amount, row) {
    if (!row) return { when: "이미 지난 날짜입니다", amt: "—", sub: "체크인 날짜를 오늘 이후로 골라 주세요.", nxt: "" };
    var w24 = !!(el.within24 && el.within24.checked && row.i === s.stageIndex);
    var deduct = w24 ? 0 : row.deduct;
    var refund = Math.round(amount * (1 - deduct));
    var deductWon = Math.round(amount * deduct);
    var torn = tornOf(deduct), keep = 10 - torn;
    var when = stopWhen(row, s.today);
    if (amount <= 0) {
      return { when: when, amt: "—", sub: "총요금을 넣으면 그날 취소할 때 돌려받을 돈을 계산합니다.", nxt: "" };
    }
    var sub;
    if (w24) sub = "계약 후 24시간 이내 취소 — 계약금 환급 (사용예정일 0시 전까지). 열 칸 모두 남습니다.";
    else if (torn === 0) sub = "열 칸 모두 그대로 · 0% 공제 · " + row.label;
    else sub = "열 칸 중 " + keep + "칸 남음 · " + torn + "칸(" + won(deductWon) + ")이 찢겨 나갑니다 · " + pct(deduct) + " 공제";
    var nxt = null;
    for (var i = 0; i < s.rows.length; i++) { if (s.rows[i].i === row.i + 1) { nxt = s.rows[i]; break; } }
    var nxtLine;
    if (!nxt) nxtLine = "이 구간이 마지막입니다 — 체크인 당일까지 바뀌지 않습니다.";
    else {
      var d0 = nxt.from || nxt.to;
      nxtLine = (w24 ? "24시간이 지나면 " : "") + dko(d0) + "부터 " + pct(nxt.deduct) + " 공제 — "
        + won(Math.round(amount * (1 - nxt.deduct))) + "만 돌려받습니다";
    }
    return { when: when, amt: won(refund), sub: sub, nxt: nxtLine };
  }

  // ── 그리기 ──
  function amountValue() {
    var digits = String(el.amount.value).replace(/[^\d]/g, "");
    var n = parseInt(digits || "0", 10);
    if (!isFinite(n)) n = 0;
    return Math.min(n, 100000000);
  }
  function currentState() {
    var ck = el.checkin.value;
    if (!ck) return null;
    return schedule(ck, todayKST(), amountValue(), el.within24.checked);
  }
  function setCells(torn) {
    var keep = 10 - torn;
    var cells = el.strip.querySelectorAll(".cell");
    for (var i = 0; i < cells.length; i++) {
      cells[i].classList.toggle("torn", i >= keep);
      cells[i].classList.toggle("edge", i === keep - 1);
    }
    var tag = $("tornTag");
    if (tag) {
      if (torn > 0) { tag.hidden = false; tag.style.width = (torn * 10) + "%"; tag.textContent = torn + "칸 찢김"; }
      else { tag.hidden = true; tag.style.width = "0"; tag.textContent = ""; }
    }
  }
  function renderStops(stops, k, s) {
    var h = "";
    for (var i = 0; i < stops.length; i++) {
      var r = stops[i];
      h += '<button type="button" class="stop' + (i === k ? " is-on" : "") + '" data-v="' + i + '" aria-pressed="' + (i === k) + '">'
        + "<b>" + esc(stopLabel(r, s.today)) + "</b><em>" + pct(r.deduct) + "</em></button>";
    }
    el.stops.innerHTML = h;
  }
  function ladderHtml(s) {
    var h = '<table class="ladder"><thead><tr><th>취소일</th><th>기준</th><th>공제</th><th>돌려받음</th></tr></thead><tbody>';
    s.rows.forEach(function (r) {
      var st, cls;
      if (s.past) { st = "지남"; cls = "past"; }
      else if (r.i === s.stageIndex) { st = "오늘"; cls = "now"; }
      else if (r.i < s.stageIndex) { st = "지남"; cls = "past"; }
      else { st = "예정"; cls = ""; }
      h += '<tr class="' + cls + '" data-i="' + r.i + '"><th>' + esc(rangeText(r)) + '<span class="lbl">' + esc(r.label) + "</span></th>"
        + '<td class="st">' + st + "</td><td>" + pct(r.deduct) + '</td><td class="won">' + won(r.refund) + "</td></tr>";
    });
    return h + "</tbody></table>";
  }
  function render() {
    var s = currentState();
    if (!s) return;
    var amount = amountValue();
    var stops = stopsOf(s);
    if (s.past || !stops.length) {
      el.dayRange.max = "0"; el.dayRange.value = "0";
      el.stops.innerHTML = "";
      setCells(10);
      var r0 = resultParts(s, amount, null);
      el.rWhen.textContent = r0.when; el.rAmt.textContent = r0.amt;
      el.rSub.textContent = r0.sub; el.rNext.textContent = r0.nxt;
      el.strip.setAttribute("aria-valuenow", "0"); el.strip.setAttribute("aria-valuetext", r0.when);
      if (el.ladderWrap) el.ladderWrap.innerHTML = ladderHtml(s);
      return;
    }
    var maxK = stops.length - 1;
    var k = parseInt(el.dayRange.value, 10);
    if (!isFinite(k) || k < 0) k = 0;
    if (k > maxK) k = maxK;
    el.dayRange.max = String(maxK);
    el.dayRange.value = String(k);
    var row = stops[k];
    var res = resultParts(s, amount, row);
    var w24 = !!(el.within24.checked && row.i === s.stageIndex);
    setCells(tornOf(w24 ? 0 : row.deduct));
    renderStops(stops, k, s);
    el.rWhen.textContent = res.when;
    el.rAmt.textContent = res.amt;
    el.rSub.textContent = res.sub;
    el.rNext.textContent = res.nxt;
    el.strip.setAttribute("aria-valuenow", String(k));
    el.strip.setAttribute("aria-valuemax", String(maxK));
    el.strip.setAttribute("aria-valuetext", res.when + " " + res.amt + " " + res.sub);
    if (el.ladderWrap) el.ladderWrap.innerHTML = ladderHtml(s);
    Array.prototype.forEach.call(document.querySelectorAll(".chip"), function (b) {
      b.classList.toggle("is-on", b.getAttribute("data-date") === el.checkin.value);
    });
    function tck(iso) { var d = parseISO(iso); return dko(iso) + " 1박 · " + s.cls.name + " · D-" + s.d; }
    if (el.tClass) el.tClass.textContent = tck(s.checkin);
  }
  function setStop(k) {
    k = parseInt(k, 10);
    if (!isFinite(k)) return;
    if (String(el.dayRange.value) !== String(k)) {
      el.dayRange.value = String(k);
      render();
    }
  }

  // ── 질문(예약표 이름 · 낱말 찾기) ──
  function qData() { return (D.questions || {})[el.qpick ? el.qpick.value : ""] || null; }
  function renderTicketHead() {
    var q = qData();
    if (!q || !el.tName) return;
    el.tName.textContent = q.top || "—";
    var sub = '<a href="' + esc(q.qurl) + '" target="_blank" rel="noopener">' + esc(q.text) + " ↗</a> · AI "
      + (D.n_models || 6) + "곳 중 " + q.firsts + "곳 1위 · " + q.mentions + "곳 언급";
    if (q.eurl) sub += ' · <a href="' + esc(q.eurl) + '">' + esc(q.top) + " 기록</a>";
    el.tSub.innerHTML = sub;
  }
  function renderWords() {
    var q = qData();
    if (!q || !el.wordsBox) return;
    var counts = q.counts || {};
    var chips = D.chips || [];
    var h = "";
    for (var i = 0; i < chips.length; i++) {
      var w = chips[i], on = w === state.word;
      h += '<button type="button" class="wchip' + (on ? " is-on" : "") + '" data-w="' + esc(w) + '" aria-pressed="' + on + '">'
        + esc(w) + " <b>" + (counts[w] || 0) + "</b></button>";
    }
    var chipBox = $("wchips");
    if (chipBox) chipBox.innerHTML = h;
    var n = q.n || 0, c = counts[state.word] || 0;
    var res = "‘" + esc(state.word) + "’" + josa(state.word)
      + " 말한 답 <b>" + c + "편</b> / " + n + "편";
    if (c === 0) res += " — " + n + "편 어디에도 없습니다";
    el.wRes.innerHTML = res;
    el.wRes.className = "w-res" + (c === 0 ? " zero" : "");
    // 답 24편 = 모델 6줄 × 주 4칸
    var weeks = D.weeks || [];
    var ans = q.answers || [];
    var models = [];
    ans.forEach(function (a) { if (models.indexOf(a.m) < 0) models.push(a.m); });
    var s = '<div class="slip-row slip-head"><span class="slip-m"></span>';
    weeks.forEach(function (wk) { s += '<span class="slip-w">' + md(wk) + "</span>"; });
    s += "</div>";
    models.forEach(function (m) {
      s += '<div class="slip-row"><span class="slip-m">' + esc(m) + "</span>";
      weeks.forEach(function (wk) {
        var wl = md(wk);
        var a = null;
        for (var j = 0; j < ans.length; j++) { if (ans[j].m === m && ans[j].w === wl) { a = ans[j]; break; } }
        var has = !!(a && a.has && a.has.indexOf(state.word) >= 0);
        s += '<span class="slip' + (has ? " on" : "") + '" title="' + esc(m + " · " + wl) + '"></span>';
      });
      s += "</div>";
    });
    el.slips.innerHTML = s;
    var ph = D.phrases || {}, ac = (D.accom && D.accom.counts) || {};
    if (el.wFoot) {
      el.wFoot.innerHTML = "숙소 답 " + ((D.accom && D.accom.n_answers) || 192) + "편 전체: ‘예약 전에 확인하세요’ <b>"
        + (ph["예약 전"] || 0) + "편</b> · ‘취소 전에 확인하세요’ <b>" + (ph["취소 전"] || 0) + "편</b> · ‘위약금’ <b>"
        + (ac["위약금"] || 0) + "편</b><br>"
        + '<a href="' + esc(q.qurl) + '" target="_blank" rel="noopener">질문 ‘' + esc(q.text) + "’ ↗</a> · "
        + '<a href="https://www.genrank.com/ko-kr/c/places-accommodations" target="_blank" rel="noopener">숙소 카테고리 ↗</a> · '
        + '<a href="q/' + esc(el.qpick.value) + '/">이 질문의 4주 기록</a>';
    }
  }
  function toast(msg) {
    var t = $("toast");
    if (!t) return;
    t.textContent = msg; t.classList.add("on");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { t.classList.remove("on"); }, 2400);
  }

  // ── .ics ──
  function icsEsc(s) { return String(s).replace(/\\/g, "\\\\").replace(/;/g, "\\;").replace(/,/g, "\\,").replace(/\n/g, "\\n"); }
  function flush(d) { return d.getUTCFullYear() + String(d.getUTCMonth() + 1).padStart(2, "0") + String(d.getUTCDate()).padStart(2, "0"); }
  function buildIcs(s) {
    var today = todayKST(), todayIso = iso(today);
    var L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//취소표//숙박 취소 위약금//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"];
    function ev(uid, dateIso, summary, desc, alarm) {
      var ymd = dateIso.replace(/-/g, "");
      L.push("BEGIN:VEVENT", "UID:" + uid + "@pinuna.github.io", "DTSTART;TZID=Asia/Seoul:" + ymd + "T090000",
        "SUMMARY:" + icsEsc(summary), "DESCRIPTION:" + icsEsc(desc));
      if (alarm) L.push("BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + icsEsc(summary), "TRIGGER:PT0M", "END:VALARM");
      L.push("END:VEVENT");
    }
    if (!s.past) {
      var cur = s.rows[s.stageIndex];
      if (cur && cur.to && cur.to >= todayIso) {
        ev("ticket-cur-" + s.checkin, cur.to,
          "취소 위약금 " + pct(cur.deduct) + " 마지막 날 — " + won(cur.refund),
          "오늘까지 취소하면 총요금 " + pct(cur.deduct) + " 공제, " + won(cur.refund) + " 환급. 내일부터 다음 구간.",
          true);
      }
      s.rows.forEach(function (r) {
        if (r.from && r.from > todayIso && r.i > s.stageIndex) {
          ev("ticket-s" + r.i + "-" + s.checkin, r.from,
            "취소 위약금 " + pct(r.deduct) + " 구간 시작 — " + won(r.refund),
            "이날부터 취소하면 총요금 " + pct(r.deduct) + " 공제, " + won(r.refund) + " 환급(열 칸 중 " + (10 - tornOf(r.deduct)) + "칸).",
            true);
        }
      });
      var ck = s.checkin.replace(/-/g, "");
      var nx = flush(addDays(parseISO(s.checkin), 1));
      L.push("BEGIN:VEVENT", "UID:ticket-ck-" + s.checkin + "@pinuna.github.io",
        "DTSTART;VALUE=DATE:" + ck, "DTEND;VALUE=DATE:" + nx,
        "SUMMARY:" + icsEsc("체크인 — " + dko(s.checkin) + " 1박"),
        "DESCRIPTION:" + icsEsc("이 날부터 당일 취소·노쇼 구간입니다. 숙박업 기준은 위약금 마지막 단계."),
        "END:VEVENT");
    }
    L.push("END:VCALENDAR", "");
    return L.join("\r\n");
  }
  function download(name, text, mime) {
    var blob = new Blob([text], { type: mime || "text/calendar;charset=utf-8" });
    var url = URL.createObjectURL(blob);
    var a = document.createElement("a");
    a.href = url; a.download = name; document.body.appendChild(a); a.click();
    setTimeout(function () { URL.revokeObjectURL(url); a.remove(); }, 400);
  }

  // ── 복사 문장 ──
  function copyText(s) {
    var amt = amountValue();
    if (!s || s.past) return "";
    var k = parseInt(el.dayRange.value, 10) || 0;
    var row = stopsOf(s)[k] || s.rows[s.stageIndex];
    var w24 = !!(el.within24.checked && row.i === s.stageIndex);
    var deduct = w24 ? 0 : row.deduct;
    var refund = Math.round(amt * (1 - deduct));
    return "[숙소 예약 취소 요청]\n"
      + "안녕하세요. " + s.checkin + " 체크인 1박 예약(총요금 " + won(amt) + ")을 취소하려고 합니다.\n"
      + "공정거래위원회 「소비자분쟁해결기준」 숙박업 기준(" + s.cls.name + ", " + pct(deduct) + " 공제 구간)으로 취소 시 환급 기준액은 " + won(refund) + "입니다.\n"
      + "이 금액으로 취소 처리 부탁드립니다. 환급 규정과 처리 결과를 문자로 회신해 주세요.";
  }
  function copyToClipboard(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).catch(function () { return legacyCopy(text); });
    }
    return Promise.resolve(legacyCopy(text));
  }
  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.left = "-999px";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    ta.remove();
  }

  // ── 저장 ──
  function loadSaved() {
    try { return JSON.parse(localStorage.getItem(STORE) || "[]"); } catch (e) { return []; }
  }
  function storeSaved(list) {
    try { localStorage.setItem(STORE, JSON.stringify(list.slice(0, 4))); } catch (e) {}
  }
  function renderSaved() {
    var box = el.savedList, list = loadSaved();
    if (!box) return;
    var h = '<h3>저장한 예약표 · 측정 주 변경 감지 <span class="saved-wk">측정 주 ' + esc(D.week || "") + "</span></h3>";
    if (!list.length) {
      h += '<p class="saved-empty">아직 저장한 예약표가 없습니다. <b>[예약표 저장]</b>을 누르면 이 기기에 남고, 다시 열면 D-day와 그날 취소하면 돌려받을 돈을 다시 계산합니다. 저장할 때의 측정 주와 값을 함께 적어 두어, 새 측정 주(일요일)에 열면 “측정 주 2026-12-20 → 2027-01-03 · 위약금 0편 → 0편”처럼 바뀐 것만 보여 줍니다.</p>';
      box.innerHTML = h; box.hidden = false; return;
    }
    var today = todayKST();
    list.forEach(function (it, i) {
      var s = schedule(it.checkin, today, it.amount, false);
      var line = s.past ? "지난 날짜" : ("오늘 취소하면 " + won(s.current ? s.current.refund : s.rows[s.stageIndex].refund) + " (" + pct(s.rows[s.stageIndex].deduct) + " 공제 · D-" + s.d + ")");
      var q = (D.questions || {})[it.q];
      var qn = q ? (" · " + q.top) : "";
      var chg;
      var curPen = (D.accom && D.accom.counts && D.accom.counts["위약금"] != null) ? D.accom.counts["위약금"] : (D.accom ? D.accom.penalty : "?");
      if (it.week && D.week && it.week !== D.week) {
        chg = '<span class="s-chg">측정 주 변경: ' + esc(it.week) + " → " + esc(D.week) + " · ‘위약금’ "
          + (it.penalty != null ? it.penalty : "?") + "편 → " + curPen + "편</span>";
      } else {
        chg = '<span class="s-chg ok">측정 주 ' + esc(D.week || "") + " 그대로 · 변화 없음 (‘위약금’ " + curPen + "편)</span>";
      }
      h += '<div class="saved-item"><div><b>' + esc(dko(it.checkin)) + " 1박 · " + won(it.amount) + qn + "</b>"
        + '<span class="s-meta"> · ' + esc(line) + "</span>" + chg + "</div>"
        + '<div><button type="button" data-load="' + i + '">불러오기</button> <button type="button" data-del="' + i + '">삭제</button></div></div>';
    });
    box.innerHTML = h; box.hidden = false;
  }

  // ── 붙여넣기에서 날짜·금액 찾기 ──
  function parsePaste(txt) {
    var today = todayKST();
    var out = { date: null, amount: null };
    var m = txt.match(/(20\d{2})\s*[.\-\/년]\s*(\d{1,2})\s*[.\-\/월]\s*(\d{1,2})\s*일?/);
    var y, mo, da;
    if (m) { y = +m[1]; mo = +m[2]; da = +m[3]; }
    else {
      m = txt.match(/(\d{1,2})\s*월\s*(\d{1,2})\s*일/);
      if (!m) m = txt.match(/(\d{1,2})\s*[.\-\/]\s*(\d{1,2})\s*(?:\(|토|일|월|화|수|목|금|체크인|\s)/);
      if (m) { mo = +m[1]; da = +m[2]; }
    }
    if (mo) {
      y = y || today.getUTCFullYear();
      var cand = new Date(Date.UTC(y, mo - 1, da));
      if (cand < today) cand = new Date(Date.UTC(y + 1, mo - 1, da));
      out.date = iso(cand);
    }
    var amts = [];
    var re = /(\d[\d,]{2,})\s*원/g, mm;
    while ((mm = re.exec(txt)) !== null) amts.push(parseInt(mm[1].replace(/,/g, ""), 10));
    var re2 = /(\d+(?:\.\d+)?)\s*만\s*원/g;
    while ((mm = re2.exec(txt)) !== null) amts.push(Math.round(parseFloat(mm[1]) * 10000));
    if (amts.length) out.amount = Math.max.apply(null, amts);
    return out;
  }

  // ── 대조 리포트 문장 ──
  function reportText(s) {
    if (!s || s.past) return "";
    var amt = amountValue();
    var k = parseInt(el.dayRange.value, 10) || 0;
    var row = stopsOf(s)[k] || s.rows[s.stageIndex];
    var w24 = !!(el.within24.checked && row.i === s.stageIndex);
    var deduct = w24 ? 0 : row.deduct;
    var refund = Math.round(amt * (1 - deduct));
    var torn = tornOf(deduct);
    var q = qData() || {};
    var counts = q.counts || {};
    var L = [];
    L.push("[취소표 — 대조 리포트]");
    L.push("예약: " + s.checkin + " 체크인 1박 · 총요금 " + won(amt) + " (" + s.cls.name + " · D-" + s.d + ")");
    L.push("고른 취소일: " + stopWhen(row, s.today).replace(" 취소하면", "") + " → 공정위 소비자분쟁해결기준으로 " + won(refund) + " 돌려받음 · " + pct(deduct) + " 공제 · 열 칸 중 " + (10 - torn) + "칸 남음");
    var nxt = null;
    for (var i = 0; i < s.rows.length; i++) { if (s.rows[i].i === row.i + 1) nxt = s.rows[i]; }
    if (nxt) L.push("다음 구간: " + (nxt.from || nxt.to) + "부터 " + pct(nxt.deduct) + " 공제 — " + won(Math.round(amt * (1 - nxt.deduct))));
    if (q.text) {
      L.push("AI 응답 실측(GenRank.com " + (D.week || "") + "): 질문 ‘" + q.text + "’ AI " + (D.n_models || 6) + "곳 4주 답 " + (q.n || 0) + "편 — ‘예약’ " + (counts["예약"] || 0) + "편 · ‘주말’ " + (counts["주말"] || 0) + "편 · ‘성수기’ " + (counts["성수기"] || 0) + "편 · ‘취소’ " + (counts["취소"] || 0) + "편 · ‘환불’ " + (counts["환불"] || 0) + "편 · ‘위약금’ " + (counts["위약금"] || 0) + "편");
    }
    if (q.top) L.push("이 질문 이번 주 1위 후보: " + q.top + " (" + q.firsts + "곳 1위 · " + q.mentions + "곳 언급)");
    var ph = D.phrases || {};
    L.push("숙소 답 192편 전체: ‘예약 전’ " + (ph["예약 전"] || 0) + "편 · ‘취소 전’ " + (ph["취소 전"] || 0) + "편 · ‘위약금’ " + ((D.accom && D.accom.counts && D.accom.counts["위약금"]) || 0) + "편");
    L.push("출처: GenRank.com · 측정 주 " + (D.week || "") + " · 공정위 소비자분쟁해결기준 별표 2 숙박업");
    return L.join("\n");
  }

  // ── 자료 확인: 느린 응답·실패를 화면에 알린다 (1.5초 느림 · 8초 중단) ──
  function checkStatus() {
    var box = $("liveCheck"), top = $("dataState");
    if (!box && !top) return;
    var week = D.week || "", gen = D.generated_at || "";
    if (window.__stateMode === "offline") {
      put("자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn",
        "자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다");
      return;
    }
    function nowHM() {
      var n = new Date(Date.now() + 9 * 3600 * 1000);
      return String(n.getUTCHours()).padStart(2, "0") + ":" + String(n.getUTCMinutes()).padStart(2, "0");
    }
    function put(footMsg, cls, topMsg) {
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
    var hard = setTimeout(function () { if (ctrl && !done) ctrl.abort(); }, window.__stateMode === "slow" ? 1800 : 8000);
    function fail() {
      if (done) return; done = true;
      clearTimeout(slow); clearTimeout(hard);
      put("자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn",
        "자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다");
    }
    if (typeof fetch !== "function") { fail(); return; }
    var base = (document.body && document.body.getAttribute("data-base")) || "";
    fetch(base + "data/cancel.json", { signal: ctrl ? ctrl.signal : undefined, cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (j) {
        if (done) { clearTimeout(slow); clearTimeout(hard); return; }
        done = true;
        clearTimeout(slow); clearTimeout(hard);
        var wk = j.week_start || week;
        put("자료 확인됨 — data/cancel.json · 측정 주 " + wk + " · 마지막 갱신 " + (j.generated_at || gen) + " · " + nowHM() + " 확인 · 다음 측정 주가 나오면 snapshot.py가 다시 셉니다.", "is-ok",
          "자료 상태: 정상 · 측정 주 " + wk + " · " + nowHM() + " 확인");
      })
      .catch(fail);
  }
  function initStateTest() {
    var box = $("stateTest");
    if (!box) return;
    box.addEventListener("click", function (ev) {
      var t = ev.target;
      var m = t && t.getAttribute ? t.getAttribute("data-mode") : null;
      if (!m) return;
      if (m === "ok") { window.__stateMode = ""; checkStatus(); toast("자료 상태를 정상으로 되돌렸어요"); return; }
      if (m === "slow") { window.__stateMode = ""; slowDemo(); return; }
      if (m === "empty") { emptyDemo(); return; }
      if (m === "offline") { window.__stateMode = "offline"; checkStatus(); toast("연결 실패 상태를 흉내 냈어요"); return; }
    });
  }
  function slowDemo() {
    var box = $("liveCheck"), top = $("dataState"), week = D.week || "";
    var msg = "자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 " + week + ")으로 표시합니다";
    if (top) { top.textContent = msg; top.className = "data-state is-warn"; }
    if (box) { box.textContent = "연결이 느려요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다."; box.className = "live-check is-warn"; }
  }
  function emptyDemo() {
    // 빈 결과: 이 질문에 AI 답이 없을 때의 화면 (문구를 확인하는 시험)
    el.wRes.innerHTML = "이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.";
    el.wRes.className = "w-res zero";
    el.slips.innerHTML = '<p class="fine">답 0편 — 이 질문의 AI 응답이 아직 없습니다.</p>';
    toast("빈 결과 안내를 표시했어요 (시험)");
  }

  function init() {
    el.checkin = $("checkin"); el.amount = $("amount"); el.within24 = $("within24");
    el.qpick = $("qpick"); el.dayRange = $("dayRange"); el.strip = $("strip"); el.stops = $("stops");
    el.rWhen = $("rWhen"); el.rAmt = $("rAmt"); el.rSub = $("rSub"); el.rNext = $("rNext");
    el.tClass = $("tClass"); el.tName = $("tName"); el.tSub = $("tSub");
    el.ladderWrap = $("ladderWrap"); el.wordsBox = $("wordsBox"); el.wRes = $("wRes"); el.slips = $("slips"); el.wFoot = $("wFoot");
    el.savedList = $("savedList");
    var qs = (typeof URLSearchParams !== "undefined") ? new URLSearchParams(location.search) : null;
    window.__stateMode = (qs && qs.get("state")) || "";
    if (qs && qs.get("state") === "offline") window.__stateMode = "offline";
    checkStatus();   // 모든 페이지에서 자료 확인(느림·실패 안내)을 실행한다
    initStateTest();
    if (!el.checkin) return;
    if (qs) {
      var q0 = qs.get("q"); if (q0 && (D.questions || {})[q0] && el.qpick) el.qpick.value = q0;
      var d0 = qs.get("d"); if (d0 && /^\d{4}-\d{2}-\d{2}$/.test(d0)) el.checkin.value = d0;
      var a0 = qs.get("a"); if (a0 && /^\d{1,9}$/.test(a0)) el.amount.value = (+a0).toLocaleString("ko-KR");
      if (qs.get("state") === "slow") setTimeout(slowDemo, 30);
      if (qs.get("state") === "empty") setTimeout(emptyDemo, 30);
    }
    function onCheckin() { el.dayRange.value = "0"; render(); }
    el.checkin.addEventListener("change", onCheckin);
    el.checkin.addEventListener("input", onCheckin);
    el.amount.addEventListener("input", render);
    el.amount.addEventListener("blur", function () {
      var n = amountValue(); el.amount.value = n ? n.toLocaleString("ko-KR") : "0"; render();
    });
    el.within24.addEventListener("change", render);
    el.dayRange.addEventListener("input", render);
    el.dayRange.addEventListener("change", render);
    Array.prototype.forEach.call(document.querySelectorAll(".chip"), function (b) {
      b.addEventListener("click", function () { el.checkin.value = b.getAttribute("data-date"); el.dayRange.value = "0"; render(); });
    });
    if (el.stops) el.stops.addEventListener("click", function (ev) {
      var t = ev.target;
      while (t && t !== el.stops && !(t.getAttribute && t.getAttribute("data-v") != null)) t = t.parentNode;
      if (t && t !== el.stops) setStop(t.getAttribute("data-v"));
    });
    // 예약표(띠)를 손가락으로 끌어 취소하는 날을 정한다
    var dragging = false;
    function stopFromX(clientX) {
      var rect = el.strip.getBoundingClientRect();
      var n = (parseInt(el.dayRange.max, 10) || 0) + 1;
      if (!rect.width || n < 1) return 0;
      var ratio = (clientX - rect.left) / rect.width;
      return Math.max(0, Math.min(n - 1, Math.floor(ratio * n)));
    }
    el.strip.addEventListener("pointerdown", function (ev) {
      dragging = true;
      try { el.strip.setPointerCapture(ev.pointerId); } catch (e) {}
      setStop(stopFromX(ev.clientX));
      ev.preventDefault();
    });
    el.strip.addEventListener("pointermove", function (ev) { if (dragging) setStop(stopFromX(ev.clientX)); });
    function endDrag() { dragging = false; }
    el.strip.addEventListener("pointerup", endDrag);
    el.strip.addEventListener("pointercancel", endDrag);
    el.strip.addEventListener("keydown", function (ev) {
      var k = parseInt(el.dayRange.value, 10) || 0, max = parseInt(el.dayRange.max, 10) || 0;
      if (ev.key === "ArrowRight") { setStop(Math.min(max, k + 1)); ev.preventDefault(); }
      else if (ev.key === "ArrowLeft") { setStop(Math.max(0, k - 1)); ev.preventDefault(); }
    });
    if (el.qpick) el.qpick.addEventListener("change", function () { el.dayRange.value = "0"; renderTicketHead(); renderWords(); render(); });
    if (el.wordsBox) el.wordsBox.addEventListener("click", function (ev) {
      var t = ev.target;
      while (t && t !== el.wordsBox && !(t.getAttribute && t.getAttribute("data-w") != null)) t = t.parentNode;
      if (t && t !== el.wordsBox && t.className.indexOf("wchip") >= 0) { state.word = t.getAttribute("data-w"); renderWords(); }
    });
    $("icsBtn").addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      download("취소표-" + s.checkin + ".ics", buildIcs(s));
      toast("캘린더 파일(.ics)을 내려받았어요");
    });
    $("copyBtn").addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      copyToClipboard(copyText(s)).then(function () { toast("취소 요청 문자를 복사했어요"); });
    });
    $("saveBtn").addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      var qk = el.qpick ? el.qpick.value : "";
      var list = loadSaved().filter(function (x) { return !(x.checkin === s.checkin && x.amount === amountValue() && x.q === qk); });
      list.unshift({ checkin: s.checkin, amount: amountValue(), q: qk, week: D.week || "",
        penalty: (D.accom && D.accom.counts && D.accom.counts["위약금"] != null) ? D.accom.counts["위약금"] : null });
      storeSaved(list); renderSaved(); toast("이 기기에 저장했어요 — 다시 열면 변경을 감지합니다");
    });
    el.savedList.addEventListener("click", function (ev) {
      var t = ev.target, list = loadSaved();
      if (t.getAttribute("data-load") != null) {
        var it = list[+t.getAttribute("data-load")]; if (!it) return;
        el.checkin.value = it.checkin; el.amount.value = it.amount.toLocaleString("ko-KR");
        if (it.q && (D.questions || {})[it.q] && el.qpick) el.qpick.value = it.q;
        el.dayRange.value = "0"; renderTicketHead(); renderWords(); render();
        window.scrollTo({ top: 0, behavior: "smooth" }); toast("저장한 예약표를 불러왔어요");
      } else if (t.getAttribute("data-del") != null) {
        list.splice(+t.getAttribute("data-del"), 1); storeSaved(list); renderSaved(); toast("삭제했어요");
      }
    });
    $("pasteBtn").addEventListener("click", function () {
      var txt = $("pasteText").value || "";
      var got = parsePaste(txt), msg = [];
      if (got.date) { el.checkin.value = got.date; el.dayRange.value = "0"; msg.push(dko(got.date)); }
      if (got.amount) { el.amount.value = got.amount.toLocaleString("ko-KR"); msg.push(won(got.amount)); }
      render();
      $("pasteMsg").textContent = msg.length ? ("찾았어요: " + msg.join(" · ")) : "날짜나 금액을 찾지 못했어요. 직접 넣어 주세요.";
    });
    var rb = $("reportBtn");
    if (rb) rb.addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      copyToClipboard(reportText(s)).then(function () { toast("대조 리포트를 복사했어요"); });
    });
    renderTicketHead();
    renderWords();
    renderSaved();
    render();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
