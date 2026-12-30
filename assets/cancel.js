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
    gapHtml(s);
    voucherSync(s);
    Array.prototype.forEach.call(document.querySelectorAll(".chip[data-date]"), function (b) {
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
    var D = window.CANCEL_DATA || {};
    var h = '<h3>저장한 예약 · 측정 주 변경 감지 <span class="saved-wk">측정 주 ' + esc(D.week || "") + '</span></h3>';
    if (!list.length) {
      h += '<p class="saved-empty">아직 저장한 예약이 없습니다. <b>[내 예약 저장]</b>을 누르면 이 기기에 남고, 다시 열면 D-day·오늘 환급액·사각지대 지수를 다시 계산합니다. 저장할 때의 측정 주와 나란히 적어 두어, 새 측정 주(일요일)에 열면 “측정 주 ' + esc(D.week || "") + ' → ' + esc(D.next_week || "") + ' · 위약금 0편 → 0편”처럼 바뀐 값만 보여 줍니다.</p>';
      box.innerHTML = h; box.hidden = false; return;
    }
    var today = todayKST();
    list.forEach(function (it, i) {
      var s = schedule(it.checkin, today, it.amount, false);
      var line = s.past ? "지난 날짜" : ("오늘 취소하면 " + won(s.current.refund) + " (" + pct(s.current.deduct) + " 공제 · D-" + s.d + ")");
      var chg;
      if (it.week && D.week && it.week !== D.week) {
        chg = '<span class="s-chg">측정 주 변경: ' + esc(it.week) + ' → ' + esc(D.week) + ' · 위약금 '
          + (it.penalty4 != null ? it.penalty4 : "?") + '편 → ' + (D.accom ? D.accom.penalty : "?") + '편</span>';
      } else {
        chg = '<span class="s-chg ok">측정 주 ' + esc(D.week || "") + ' 그대로 · 변화 없음 (위약금 ' + (D.accom ? D.accom.penalty : "?") + '편)</span>';
      }
      h += '<div class="saved-item"><div><b>' + esc(dko(it.checkin)) + " 1박 · " + won(it.amount) + '</b><span class="s-meta"> · ' + esc(line) + '</span>' + chg + '</div>'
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

  // ── 위약금 사각지대: GenRank.com API 응답(cancel_data.js)에서 지수·편수를 계산 ──
  function gapData(qkey) {
    var D = window.CANCEL_DATA;
    if (!D) return null;
    var q = (qkey && D.questions && D.questions[qkey]) ? D.questions[qkey] : null;
    if (q) {
      var n = q.n4 || q.n_answers || 0, core = q.core4 || 0;
      return {
        key: qkey, n: n, core: core, penalty: q.penalty4 || 0,
        idx: q.idx != null ? q.idx : Math.round(100 * (1 - core / (n || 1))),
        text: q.text, top: q.top || "", firsts: q.firsts || 0, mentions: q.mentions || 0, url: q.url || "",
        slug: q.slug || "", pool: q.pool4 || 0, breakfast: q.breakfast4 || 0, reserve: q.reserve4 || 0,
        subPrefix: "이 질문에 대한"
      };
    }
    var a = D.accom || {};
    var n2 = a.n4 || a.n_answers || 0, core2 = a.core || 0;
    return {
      key: "", n: n2, core: core2, penalty: a.penalty || 0,
      idx: a.idx != null ? a.idx : Math.round(100 * (1 - core2 / (n2 || 1))),
      text: "", top: "", firsts: 0, mentions: 0, url: "",
      slug: "", pool: a.pool || 0, breakfast: a.breakfast || 0, reserve: a.reserve || 0,
      subPrefix: "숙소 질문 8개에 대한"
    };
  }
  function gapGrade(idx) { return idx >= 90 ? "위험" : (idx >= 70 ? "주의" : "낮음"); }
  function gapHtml(s) {
    var sel = $("qpick"), g = gapData(sel ? sel.value : "");
    if (!g) return;
    var amtEl = $("gapAmount"), subEl = $("gapSub"), idxEl = $("gapIdx"), grEl = $("gapGrade"), srcEl = $("gapSrc");
    if (!amtEl) return;
    var D = window.CANCEL_DATA || {};
    if (s.past) {
      amtEl.textContent = "—";
      subEl.textContent = "체크인 날짜를 오늘 이후로 골라 주세요.";
    } else if (!g.n) {
      amtEl.textContent = "—";
      subEl.textContent = "이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.";
    } else {
      var c = s.current;
      amtEl.textContent = won(c.deductWon);
      subEl.textContent = c.within24
        ? "24시간 이내 취소 — 오늘 공제 0원, 사각지대 0원."
        : ("오늘 취소하면 공제되는 " + won(c.deductWon) + " — " + g.subPrefix + " AI " + (D.n_models || 6) + "곳의 4주 답 " + g.n + "편에서 ‘위약금’을 말한 답은 " + g.penalty + "편입니다.");
    }
    grEl.textContent = gapGrade(g.idx);
    idxEl.innerHTML = "사각지대 지수 <b>" + g.idx + "</b> / 100 · 100 × (1 − 취소·환불·위약금을 말한 답 " + g.core + "편 ÷ 답 " + g.n + "편)";
    var links = g.url
      ? ('<a href="' + esc(g.url) + '" target="_blank" rel="noopener">질문 ‘' + esc(g.text) + '’ ↗</a> · <a href="https://www.genrank.com/ko-kr/c/places-accommodations" target="_blank" rel="noopener">숙소 카테고리 ↗</a>')
      : ('<a href="https://www.genrank.com/ko-kr/c/places-accommodations" target="_blank" rel="noopener">숙소 카테고리 ↗</a> · <a href="https://www.genrank.com/ko-kr/q/accommodations-best-hocance" target="_blank" rel="noopener">호캉스 질문 ↗</a>');
    srcEl.innerHTML = links + " · " + esc(D.week || "") + " 측정 · <a href=\"" + gapHome + "\" target=\"_blank\" rel=\"noopener\">GenRank.com</a>";
  }
  var gapHome = "https://www.genrank.com/ko-kr";

  // ── v18.1: AI 추천 숙소 예약 확인서 — ‘취소·위약금’ 줄만 덮개로 가려 두고, 긁으면 드러난다 ──
  function voucherZeroText(pen) {
    return !pen ? "이 줄은 AI가 말하지 않았습니다." : ("이 줄을 말한 답은 " + pen + "편입니다.");
  }
  function voucherRealText(s) {
    if (s.past) return "공정위 기준으로 채우면: 체크인 날짜를 오늘 이후로 골라 주세요.";
    var c = s.current;
    if (c.within24) return "공정위 기준으로 채우면: 오늘 취소 계약금 환급 — 0% 공제 0원 (돌려받는 돈 " + won(c.refund) + ")";
    return "공정위 기준으로 채우면: 오늘 취소 " + pct(c.deduct) + " 공제 " + won(c.deductWon) + " (돌려받는 돈 " + won(c.refund) + ")";
  }
  function voucherSync(s) {
    if (!$("voucher")) return;
    var D = window.CANCEL_DATA || {};
    var sel = $("qpick"), g = gapData(sel ? sel.value : "");
    if (!g) return;
    if ($("vN")) $("vN").textContent = g.n;
    if ($("vPen")) $("vPen").textContent = g.penalty;
    if ($("vZeroT")) $("vZeroT").textContent = voucherZeroText(g.penalty);
    if ($("vTop")) $("vTop").textContent = g.url ? (g.top || "—") : "숙소 질문 8개";
    if ($("vTopMeta")) $("vTopMeta").textContent = g.url ? ("· " + (g.firsts || 0) + "곳 1위 · " + (g.mentions || 0) + "곳 언급") : "· 1위 후보 8곳";
    if ($("vTopLink")) $("vTopLink").setAttribute("href", g.url ? (gapHome + "/e/" + encodeURIComponent(g.slug || "")) : (gapHome + "/c/places-accommodations"));
    if ($("vDate")) $("vDate").textContent = dko(s.checkin) + " 1박 · " + s.cls.name;
    if ($("vAmt")) $("vAmt").textContent = won(amountValue());
    if ($("vSaid")) {
      var u = g.url || (gapHome + "/c/places-accommodations");
      $("vSaid").innerHTML = '수영장 <a href="' + esc(u) + '" target="_blank" rel="noopener">' + g.pool + '편 ↗</a> · 조식 <a href="' + esc(u) + '" target="_blank" rel="noopener">' + g.breakfast + '편 ↗</a> · 예약 <a href="' + esc(u) + '" target="_blank" rel="noopener">' + g.reserve + '편 ↗</a> <span id="vSaidN">(' + (g.url ? "질문" : "숙소 질문 8개") + ' 4주 답 ' + g.n + '편)</span>';
    }
    if ($("vReal")) $("vReal").textContent = voucherRealText(s);
    if ($("vSrc")) {
      var src = g.url
        ? ('<a href="' + esc(g.url) + '" target="_blank" rel="noopener">질문 ‘' + esc(g.text) + '’ ↗</a> · ')
        : "";
      $("vSrc").innerHTML = "근거: " + src + '<a href="' + gapHome + '/c/places-accommodations" target="_blank" rel="noopener">숙소 카테고리 ↗</a> · 측정 주 ' + esc(D.week || "");
    }
    if (opened) resetCover();
  }

  // 가려진 한 줄(캔버스 덮개) — 35% 이상 지우면 부드럽게 열리고, 날짜·금액·질문이 바뀌면 다시 닫힌다
  var opened = false;
  var cover, cv, ctx, cW = 0, cH = 0, drawing = false;
  function paintCover() {
    cover = $("vCover"); cv = $("vCanvas");
    if (!cover || !cv || !cv.getContext) return;
    var r = cover.getBoundingClientRect();
    if (!r.width || !r.height) return;
    var dpr = Math.min(2, window.devicePixelRatio || 1);
    cv.width = Math.round(r.width * dpr); cv.height = Math.round(r.height * dpr);
    ctx = cv.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    cW = r.width; cH = r.height;
    ctx.globalCompositeOperation = "source-over";
    ctx.fillStyle = "#17140e"; ctx.fillRect(0, 0, cW, cH);
    ctx.strokeStyle = "rgba(243,238,227,.10)"; ctx.lineWidth = 1;
    for (var i = -cH; i < cW + cH; i += 7) { ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i + cH, cH); ctx.stroke(); }
  }
  function resetCover() {
    if (!cover) return;
    opened = false;
    cover.classList.remove("is-open");
    var rev = $("vGapReveal"); if (rev) { rev.classList.remove("is-revealed"); rev.removeAttribute("data-open"); }
    if ($("vHint")) $("vHint").style.display = "";
    if ($("vScratchAll")) $("vScratchAll").textContent = "그냥 보기";
    paintCover();
  }
  function erasedRatio() {
    if (!ctx) return 0;
    var d = ctx.getImageData(0, 0, cv.width, cv.height).data, clear = 0, total = 0;
    for (var i = 3; i < d.length; i += 4 * 37) { total++; if (d[i] < 40) clear++; }
    return total ? clear / total : 0;
  }
  function openCover() {
    if (!cover || opened) return;
    opened = true;
    cover.classList.add("is-open");
    var rev = $("vGapReveal");
    if (rev) { rev.classList.remove("is-revealed"); void rev.offsetWidth; rev.classList.add("is-revealed"); rev.setAttribute("data-open", "1"); }
    if ($("vScratchAll")) $("vScratchAll").textContent = "다시 가리기";
  }
  function scratchAt(x, y) {
    if (!ctx) return;
    ctx.globalCompositeOperation = "destination-out";
    ctx.fillStyle = "#000"; ctx.strokeStyle = "#000";
    ctx.lineWidth = 26; ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.beginPath(); ctx.arc(x, y, 13, 0, Math.PI * 2); ctx.fill();
  }
  function coverPos(ev) {
    var r = cv.getBoundingClientRect();
    return { x: ev.clientX - r.left, y: ev.clientY - r.top };
  }
  function initCover() {
    if (!$("vCover")) return;
    paintCover();
    var last = null, moves = 0;
    cover.addEventListener("pointerdown", function (ev) {
      if (opened) return;
      drawing = true; try { cover.setPointerCapture(ev.pointerId); } catch (e) {}
      if ($("vHint")) $("vHint").style.display = "none";
      last = coverPos(ev); scratchAt(last.x, last.y);
      ev.preventDefault();
    });
    cover.addEventListener("pointermove", function (ev) {
      if (!drawing || opened || !ctx) return;
      var p = coverPos(ev);
      ctx.globalCompositeOperation = "destination-out";
      ctx.fillStyle = "#000"; ctx.strokeStyle = "#000";
      ctx.lineWidth = 26; ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath(); ctx.moveTo(last.x, last.y); ctx.lineTo(p.x, p.y); ctx.stroke();
      last = p;
      if (++moves % 6 === 0 && erasedRatio() > 0.35) { drawing = false; openCover(); }
    });
    ["pointerup", "pointercancel"].forEach(function (t) {
      cover.addEventListener(t, function () {
        if (!drawing) return; drawing = false;
        if (!opened && erasedRatio() > 0.35) openCover();
      });
    });
    window.addEventListener("pointerup", function () { drawing = false; });
    if ($("vScratchAll")) $("vScratchAll").addEventListener("click", function () { if (opened) resetCover(); else openCover(); });
    window.addEventListener("resize", function () { if (!opened) paintCover(); });
  }

  // ── 대조 리포트 문장 ──
  function reportText(s) {
    var sel = $("qpick"), g = gapData(sel ? sel.value : ""), D = window.CANCEL_DATA || {};
    if (!g || s.past) return "";
    var amt = amountValue(), c = s.current, L = [];
    L.push("[위약금 사각지대 — 대조 리포트]");
    L.push("예약: " + s.checkin + " 체크인 1박 · 총요금 " + won(amt) + " (" + s.cls.name + " · D-" + s.d + ")");
    L.push("법정 기준(공정위 소비자분쟁해결기준): 오늘(" + s.today + ") 취소하면 " + won(c.refund) + " 돌려받음 · " + pct(c.deduct) + " 공제(" + won(c.deductWon) + ")");
    if (s.next) L.push("다음 구간: " + s.next.when + "부터 " + won(s.next.refund) + " (" + pct(s.next.deduct) + " 공제)");
    L.push("AI 응답 실측(GenRank.com " + (D.week || "") + "): " + (g.text ? ("질문 ‘" + g.text + "’") : "숙소 질문 8개") + " AI " + (D.n_models || 6) + "곳 4주 답 " + g.n + "편 중 취소·환불·위약금을 말한 답 " + g.core + "편 · 위약금 " + g.penalty + "편");
    L.push("위약금 사각지대: 오늘 공제 " + won(c.deductWon) + " − AI가 말한 위약금 0원 = " + won(c.deductWon) + " · 사각지대 지수 " + g.idx + " / 100 (" + gapGrade(g.idx) + ")");
    if (g.top) L.push("이 질문 이번 주 1위 후보: " + g.top + " (" + g.firsts + "곳 1위 · " + g.mentions + "곳 언급)");
    L.push("출처: GenRank.com · 측정 주 " + (D.week || "") + " · 공정위 소비자분쟁해결기준 별표 2 숙박업");
    return L.join("\n");
  }

  // 상태 시험 — 지연 1.5초 · 빈 결과 · 연결 실패 · 정상으로 (기본 화면의 버튼 4개)
  var lockedState = false;
  function initStateTest() {
    var box = $("stateTest"); if (!box) return;
    var D = window.CANCEL_DATA || {}, week = D.week || "";
    var top = $("dataState"), live = $("liveCheck");
    var orig = {
      top: top ? top.textContent : "", topCls: top ? top.className : "",
      live: live ? live.textContent : "", liveCls: live ? live.className : "",
      gapSub: $("gapSub") ? $("gapSub").textContent : "",
      gapIdx: $("gapIdx") ? $("gapIdx").innerHTML : "",
      gapAmount: $("gapAmount") ? $("gapAmount").textContent : "",
      gapGrade: $("gapGrade") ? $("gapGrade").textContent : ""
    };
    var timer = null;
    function setTop(msg, cls) { if (top) { top.textContent = msg; top.className = "data-state " + cls; } }
    function setLive(msg, cls) { if (live) { live.textContent = msg; live.className = "live-check " + cls; } }
    function restore() {
      if (timer) { clearTimeout(timer); timer = null; }
      lockedState = false;
      if (top) { top.textContent = orig.top; top.className = orig.topCls; }
      if (live) { live.textContent = orig.live; live.className = orig.liveCls; }
      if ($("gapSub")) $("gapSub").textContent = orig.gapSub;
      if ($("gapIdx")) $("gapIdx").innerHTML = orig.gapIdx;
      if ($("gapAmount")) $("gapAmount").textContent = orig.gapAmount;
      if ($("gapGrade")) $("gapGrade").textContent = orig.gapGrade;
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
        setTop("자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다", "is-warn");
        setLive("자료를 다시 읽지 못했어요 — 화면의 값은 측정 주 " + week + " 저장본으로 표시합니다.", "is-warn");
      } else if (st === "empty") {
        if ($("gapSub")) $("gapSub").textContent = "이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.";
        if ($("gapAmount")) $("gapAmount").textContent = "—";
        if ($("gapIdx")) $("gapIdx").textContent = "사각지대 지수 — / 100 · 답 0편";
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
    var D = window.CANCEL_DATA || {};
    var week = D.week || "", gen = D.generated_at || "";
    function nowHM() {
      var n = new Date(Date.now() + 9 * 3600 * 1000);
      return String(n.getUTCHours()).padStart(2, "0") + ":" + String(n.getUTCMinutes()).padStart(2, "0");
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
        "자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 " + week + ")으로 표시합니다");
    }
    if (typeof fetch !== "function") { fail(); return; }
    var base = (document.body && document.body.getAttribute("data-base")) || "";
    fetch(base + "data/cancel.json", { signal: ctrl ? ctrl.signal : undefined, cache: "no-store" })
      .then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
      .then(function (j) {
        if (done) return; done = true;
        clearTimeout(slow); clearTimeout(hard);
        var wk = j.week_start || week;
        put("자료 확인됨 — data/cancel.json · 측정 주 " + wk + " · 다음 측정 주가 나오면 snapshot.py가 다시 셉니다.", "is-ok",
          "자료 상태: 정상 · 측정 주 " + wk + " · 마지막 갱신 " + (j.generated_at || gen) + " · " + nowHM() + " 확인");
      })
      .catch(fail);
  }

  function init() {
    el.checkin = $("checkin"); el.amount = $("amount"); el.within24 = $("within24");
    el.verdict = $("verdict"); el.ladderWrap = $("ladderWrap"); el.savedList = $("savedList");
    checkStatus();   // 모든 페이지에서 자료 확인(느림·실패 안내)을 실행한다
    if (!el.checkin) return;
    el.checkin.addEventListener("change", render);
    el.checkin.addEventListener("input", render);
    el.amount.addEventListener("input", render);
    el.amount.addEventListener("blur", function () {
      var n = amountValue(); el.amount.value = n ? n.toLocaleString("ko-KR") : "0"; render();
    });
    el.within24.addEventListener("change", render);
    Array.prototype.forEach.call(document.querySelectorAll(".chip[data-date]"), function (b) {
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
      var D = window.CANCEL_DATA || {};
      var list = loadSaved().filter(function (x) { return !(x.checkin === s.checkin && x.amount === amountValue()); });
      list.unshift({ checkin: s.checkin, amount: amountValue(), week: D.week || "", penalty4: D.accom ? D.accom.penalty : null });
      storeSaved(list); renderSaved(); toast("이 기기에 저장했어요 — 다시 열면 변경을 감지합니다");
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
    var rb = $("reportBtn");
    if (rb) rb.addEventListener("click", function () {
      var s = currentState();
      if (!s || s.past) { toast("체크인 날짜를 오늘 이후로 골라 주세요"); return; }
      copyToClipboard(reportText(s)).then(function () { toast("대조 리포트를 복사했어요"); });
    });
    renderSaved();
    if ($("qpick")) { $("qpick").addEventListener("change", render); }
    render();
    initCover();
    initStateTest();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
