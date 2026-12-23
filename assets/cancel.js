/* 취소 마감 — 브라우저 안에서 계산 (서버로 보내는 값 없음)
   규칙 표는 assets/rules.js (build_site.py가 rules.py에서 생성) */
(function () {
  "use strict";
  var R = window.CANCEL_RULES;
  if (!R) return;
  var HOL = {};
  R.holidays.forEach(function (h) { HOL[h] = true; });
  var DAY = 86400000;
  var STORE = "cancel.saved.v1";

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
  function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }

  // ── 규칙: rules.py 와 같은 표 ──
  function seasonOf(d) {
    var m = d.getUTCMonth() + 1, day = d.getUTCDate();
    var v = m * 100 + day;
    if (v >= 1220 || v <= 220) return "winter";
    if (v >= 715 && v <= 824) return "summer";
    return null;
  }
  function isWeekend(ck) {
    var wd = ck.getUTCDay(); // 0=일 ... 5=금 6=토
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
    var cur = rows[idx];
    var w24 = !!within24;
    base.stageIndex = idx;
    base.current = {
      deduct: w24 ? 0 : cur.deduct, refund: Math.round(amount * (w24 ? 1 : (1 - cur.deduct))),
      deductWon: Math.round(amount * (w24 ? 0 : cur.deduct)), within24: w24,
      stageFrom: cur.from, stageTo: cur.to
    };
    base.next = null;
    if (idx + 1 < rows.length) {
      var nx = rows[idx + 1];
      base.next = { i: nx.i, label: nx.label, deduct: nx.deduct, refund: nx.refund, deductWon: nx.deductWon, when: iso(addDays(today, 1)) };
    }
    return base;
  }

  // ── 그리기 ──
  function rangeText(r) {
    if (r.from && r.to) return r.from === r.to ? md(r.from) : md(r.from) + "–" + md(r.to);
    if (r.to) return "~" + md(r.to);
    return md(r.from) + "~";
  }
  function verdictHtml(s, amount) {
    if (!amount) {
      return '<p class="v-when">' + esc(dko(s.checkin)) + ' 1박 · ' + esc(s.cls.name) + '<span class="v-d">D-' + s.d + '</span></p><p class="v-sub">총요금을 넣으면 오늘 취소할 때 돌려받을 돈을 계산합니다.</p>';
    }
    if (s.past) {
      return '<p class="v-when">이미 지난 날짜입니다</p><p class="v-amount"><strong>—</strong></p><p class="v-sub">체크인 날짜를 오늘 이후로 골라 주세요.</p>';
    }
    var c = s.current, out = "";
    out += '<p class="v-when">' + esc(dko(s.checkin)) + ' 1박 · ' + esc(s.cls.name) + '<span class="v-d">D-' + s.d + "</span></p>";
    out += '<p class="v-label">오늘(' + esc(md(s.today)) + ") 취소하면</p>";
    out += '<p class="v-amount"><strong>' + won(c.refund) + "</strong><span>돌려받음</span></p>";
    if (c.within24) {
      out += '<p class="v-sub">계약 후 24시간 이내 취소 — 계약금 환급 (사용예정일 0시 전까지)</p>';
    } else {
      out += '<p class="v-sub">총요금의 ' + pct(c.deduct) + " 공제(" + won(c.deductWon) + ") · 오늘 " + esc(md(c.stageTo)) + "까지 이 구간</p>";
    }
    if (s.next && !c.within24) {
      out += '<p class="v-next">내일(' + esc(md(s.next.when)) + ")부터는 <b>" + won(s.next.refund) + "</b>만 돌려받습니다 — " + pct(s.next.deduct) + " 공제(" + won(s.next.deductWon) + ")</p>";
    } else if (s.next && c.within24) {
      out += '<p class="v-next">24시간이 지나면 내일(' + esc(md(s.next.when)) + ")부터 <b>" + won(s.next.refund) + "</b> (" + pct(s.next.deduct) + " 공제)</p>";
    } else {
      out += '<p class="v-next">이 구간이 마지막입니다 — 이제부터는 취소해도 환급이 늘지 않습니다.</p>';
    }
    return out;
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

  // ── 상태 ──
  var el = {};
  function amountValue() {
    var digits = String(el.amount.value).replace(/[^\d]/g, "");
    var n = parseInt(digits || "0", 10);
    if (!isFinite(n)) n = 0;
    return Math.min(n, 100000000);
  }
  function currentState() {
    var ck = el.checkin.value;
    if (!ck) return null;
    var amount = amountValue();
    return schedule(ck, todayKST(), amount, el.within24.checked);
  }
  function render() {
    var s = currentState();
    if (!s) { el.verdict.innerHTML = '<p class="v-sub">체크인 날짜를 골라 주세요.</p>'; return; }
    el.verdict.innerHTML = verdictHtml(s, amountValue());
    el.ladderWrap.innerHTML = ladderHtml(s);
    Array.prototype.forEach.call(document.querySelectorAll(".chip"), function (b) {
      b.classList.toggle("is-on", b.getAttribute("data-date") === el.checkin.value);
    });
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
    var today = todayKST();
    var L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//취소 마감//숙박 취소 마감//KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"];
    function ev(uid, dateIso, summary, desc, alarm) {
      var ymd = dateIso.replace(/-/g, "");
      L.push("BEGIN:VEVENT", "UID:" + uid + "@pinuna.github.io", "DTSTART;TZID=Asia/Seoul:" + ymd + "T090000",
        "SUMMARY:" + icsEsc(summary), "DESCRIPTION:" + icsEsc(desc));
      if (alarm) L.push("BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:" + icsEsc(summary), "TRIGGER:PT0M", "END:VALARM");
      L.push("END:VEVENT");
    }
    if (!s.past) {
      // 지금 구간 마지막 날
      if (s.current.stageTo >= iso(today)) {
        ev("cancel-cur-" + s.checkin, s.current.stageTo,
          "취소 위약금 " + pct(s.current.deduct) + " 마지막 날 — " + won(s.current.refund),
          "오늘까지 취소하면 총요금 " + pct(s.current.deduct) + " 공제, " + won(s.current.refund) + " 환급. 내일부터 다음 구간.",
          true);
      }
      // 앞으로 오는 구간 시작일
      s.rows.forEach(function (r) {
        if (r.from && r.from > iso(today) && r.i > s.stageIndex) {
          ev("cancel-s" + r.i + "-" + s.checkin, r.from,
            "취소 위약금 " + pct(r.deduct) + " 구간 시작 — " + won(r.refund),
            "오늘 취소하면 총요금 " + pct(r.deduct) + " 공제, " + won(r.refund) + " 환급.",
            true);
        }
      });
      // 체크인 (종일)
      var ck = s.checkin.replace(/-/g, "");
      var nx = flush(addDays(parseISO(s.checkin), 1));
      L.push("BEGIN:VEVENT", "UID:cancel-ck-" + s.checkin + "@pinuna.github.io",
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
    if (s.past) return "";
    var c = s.current;
    return "[숙소 예약 취소 요청]\n"
      + "안녕하세요. " + s.checkin + " 체크인 1박 예약(총요금 " + won(amt) + ")을 취소하려고 합니다.\n"
      + "공정거래위원회 「소비자분쟁해결기준」 숙박업 기준(" + s.cls.name + ", " + c.deduct * 100 + "% 공제 구간)으로 오늘 취소 시 환급 기준액은 " + won(c.refund) + "입니다.\n"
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
    if (!list.length) { box.hidden = true; box.innerHTML = ""; return; }
    var today = todayKST();
    var h = "<h3>저장한 예약 (이 기기에만)</h3>";
    list.forEach(function (it, i) {
      var s = schedule(it.checkin, today, it.amount, false);
      var line = s.past ? "지난 날짜" : ("오늘 취소하면 " + won(s.current.refund) + " (" + pct(s.current.deduct) + " 공제 · D-" + s.d + ")");
      h += '<div class="saved-item"><div><b>' + esc(dko(it.checkin)) + " 1박 · " + won(it.amount) + '</b><span class="s-meta"> · ' + esc(line) + '</span></div>'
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

  // ── GenRank.com 질문 선택 → API 응답에서 센 숫자 표시 ──
  function renderQpick() {
    var sel = $("qpick"), box = $("apiText"), D = window.CANCEL_DATA;
    if (!sel || !box || !D) return;
    var sl = sel.value;
    if (!sl || !D.questions[sl]) {
      var a = D.accom;
      box.innerHTML = "숙소 질문 8개 · AI " + D.n_models + "곳 답 <b>" + Number(a.n_answers).toLocaleString("ko-KR") + "편</b>(4주) 중 ‘위약금’ <b>"
        + a.penalty + "편</b> · ‘취소·환불·위약금’ " + a.core + "편 — GenRank.com " + esc(D.week) + " 측정 · <a href=\"ai/\">4주 기록 →</a>";
      return;
    }
    var q = D.questions[sl];
    box.innerHTML = "‘" + esc(q.text) + "’ · 이번 주 1위 후보 <b>" + esc(q.top || "—") + "</b>(" + q.firsts + "곳 1위 · " + q.mentions + "곳 언급)"
      + " · 이 질문 AI " + D.n_models + "곳 답 " + q.n_answers + "편 중 ‘취소·환불·위약금’ <b>" + q.core + "편</b> · 4주 " + q.weeks.join("·") + "편(위약금 " + q.penalty4 + "편)"
      + " — <a href=\"" + esc(q.url) + "\" target=\"_blank\" rel=\"noopener\">GenRank.com 질문 →</a>";
  }

  // ── 자료 확인: 느린 응답·실패를 화면에 알린다 (1.5초 느림 · 8초 중단) ──
  function checkStatus() {
    var box = $("liveCheck");
    if (!box) return;
    var week = (window.CANCEL_DATA && window.CANCEL_DATA.week) || "";
    var done = false;
    var ctrl = (typeof AbortController !== "undefined") ? new AbortController() : null;
    var slow = setTimeout(function () {
      if (done) return;
      box.textContent = "연결이 느려요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.";
      box.className = "live-check is-warn";
    }, 1500);
    var hard = setTimeout(function () { if (ctrl && !done) ctrl.abort(); }, 8000);
    function fail() {
      if (done) return; done = true;
      clearTimeout(slow); clearTimeout(hard);
      box.textContent = "자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.";
      box.className = "live-check is-warn";
    }
    if (typeof fetch !== "function") { fail(); return; }
    var sc = document.querySelector('script[src*="assets/cancel.js"]');
    var base = "";
    if (sc) { var m = /^(.*)assets\/cancel\.js/.exec(sc.getAttribute("src") || ""); if (m) base = m[1]; }
    fetch(base + "data/cancel.json", { signal: ctrl ? ctrl.signal : undefined, cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (j) {
        if (done) return; done = true;
        clearTimeout(slow); clearTimeout(hard);
        box.textContent = "자료 확인됨 — data/cancel.json · 측정 주 " + (j.week_start || week) + " · 다음 측정 주가 나오면 snapshot.py가 다시 셉니다.";
        box.className = "live-check is-ok";
      })
      .catch(fail);
  }

  function init() {
    el.checkin = $("checkin"); el.amount = $("amount"); el.within24 = $("within24");
    el.verdict = $("verdict"); el.ladderWrap = $("ladderWrap"); el.savedList = $("savedList");
    if (!el.checkin) return;
    el.checkin.addEventListener("change", render);
    el.checkin.addEventListener("input", render);
    el.amount.addEventListener("input", render);
    el.amount.addEventListener("blur", function () {
      var n = amountValue(); el.amount.value = n ? n.toLocaleString("ko-KR") : "0"; render();
    });
    el.within24.addEventListener("change", render);
    Array.prototype.forEach.call(document.querySelectorAll(".chip"), function (b) {
      b.addEventListener("click", function () { el.checkin.value = b.getAttribute("data-date"); render(); });
    });
    $("icsBtn").addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      download("취소마감-" + s.checkin + ".ics", buildIcs(s));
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
      var list = loadSaved().filter(function (x) { return !(x.checkin === s.checkin && x.amount === amountValue()); });
      list.unshift({ checkin: s.checkin, amount: amountValue() });
      storeSaved(list); renderSaved(); toast("이 기기에 저장했어요");
    });
    el.savedList.addEventListener("click", function (ev) {
      var t = ev.target, list = loadSaved();
      if (t.getAttribute("data-load") != null) {
        var it = list[+t.getAttribute("data-load")]; if (!it) return;
        el.checkin.value = it.checkin; el.amount.value = it.amount.toLocaleString("ko-KR"); render();
        window.scrollTo({ top: 0, behavior: "smooth" }); toast("저장한 예약을 불러왔어요");
      } else if (t.getAttribute("data-del") != null) {
        list.splice(+t.getAttribute("data-del"), 1); storeSaved(list); renderSaved(); toast("삭제했어요");
      }
    });
    $("pasteBtn").addEventListener("click", function () {
      var txt = $("pasteText").value || "";
      var got = parsePaste(txt), msg = [];
      if (got.date) { el.checkin.value = got.date; msg.push(dko(got.date)); }
      if (got.amount) { el.amount.value = got.amount.toLocaleString("ko-KR"); msg.push(won(got.amount)); }
      render();
      $("pasteMsg").textContent = msg.length ? ("찾았어요: " + msg.join(" · ")) : "날짜나 금액을 찾지 못했어요. 직접 넣어 주세요.";
    });
    renderSaved();
    if ($("qpick")) { $("qpick").addEventListener("change", renderQpick); renderQpick(); }
    checkStatus();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
