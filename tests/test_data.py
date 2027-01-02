#!/usr/bin/env python3
"""취소표 — 스냅샷·낱말 스캔·기준 표 계산(열 칸)·정적 페이지·키 부재 테스트 (표준 unittest만).

실행:  python3 -m unittest tests/test_data.py -v
"""
import json
import re
import sys
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "data.json"
CANCEL = ROOT / "data" / "cancel.json"
WORDS = ROOT / "data" / "words.json"
CONFIG = ROOT / "scripts" / "config.json"
EXCLUDE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".svg", ".mp4", ".pdf", ".gz", ".zip"}

sys.path.insert(0, str(ROOT))
import cancel_scan  # noqa: E402
import word_scan  # noqa: E402
import rules  # noqa: E402
import build_site as B  # noqa: E402


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.config = json.loads(CONFIG.read_text(encoding="utf-8"))
        cls.panel = [m["short"] for m in cls.config["panel"]]

    def test_meta(self):
        m = self.data["meta"]
        self.assertEqual(m["source"], "GenRank.com")
        self.assertRegex(m["week_start"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(m.get("methodology_version"))
        self.assertEqual(m["stats"]["topics"], len(self.data["topics"]))
        self.assertEqual(m["stats"]["conditions"], 53)
        self.assertEqual(m["stats"]["conditions"], sum(len(t["conditions"]) for t in self.data["topics"]))
        self.assertEqual(len(m["panel"]), 6)

    def test_topics_and_conditions(self):
        keys = [t["key"] for t in self.data["topics"]]
        self.assertIn("places-accommodations", keys)
        for t in self.data["topics"]:
            self.assertTrue(t["url"].startswith("https://www.genrank.com/ko-kr/c/"))
            self.assertGreaterEqual(len(t["conditions"]), 5)
            for c in t["conditions"]:
                self.assertTrue(c["text"])
                self.assertGreaterEqual(c["n_models"], 2)
                self.assertTrue(c["candidates"])
                for cd in c["candidates"]:
                    self.assertTrue(cd["name"])
                    self.assertGreaterEqual(cd["mentions"], 1)

    def test_response_stats(self):
        rs = self.data["meta"]["response_stats"]
        self.assertEqual(rs["n_answers"], 318)
        self.assertEqual(rs["cancel_refund_answers"], 1)
        self.assertGreater(rs["n_citations"], 1000)


class CancelScanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = json.loads(CANCEL.read_text(encoding="utf-8"))

    def test_weeks_and_panel(self):
        self.assertEqual(self.c["weeks"], ["2026-11-29", "2026-12-06", "2026-12-13", "2026-12-20"])
        self.assertEqual(self.c["week_start"], "2026-12-20")
        self.assertEqual(len(self.c["panel"]), 6)
        self.assertEqual(len(self.c["accom"]["slugs"]), 8)

    def test_accom_totals(self):
        a = self.c["accom"]["total"]
        self.assertEqual(a["n_answers"], 192)
        self.assertEqual(a["penalty"], 0)
        self.assertEqual(a["cancel"], 2)
        self.assertEqual(a["refund"], 2)
        self.assertEqual(a["core"], 3)
        self.assertEqual(a["noshow"], 1)
        self.assertEqual(self.c["accom"]["by_week"]["2026-12-20"]["core"], 0)
        self.assertEqual(self.c["accom"]["by_week"]["2026-12-06"]["core"], 0)
        self.assertEqual(self.c["accom"]["by_week"]["2026-12-13"]["core"], 0)

    def test_last_three_weeks_zero(self):
        c = self.c
        for wk in c["weeks"][1:]:
            self.assertEqual(c["accom"]["by_week"][wk]["core"], 0, wk)
        self.assertEqual(sum(c["accom"]["by_week"][wk]["n_answers"] for wk in c["weeks"][1:]), 144)

    def test_all_topics_this_week(self):
        w = self.c["by_week"]["2026-12-20"]
        self.assertEqual(w["n_answers"], 318)
        self.assertEqual(w["cancel"], 0)
        self.assertEqual(w["penalty"], 0)
        self.assertEqual(w["refund"], 1)
        self.assertEqual(self.c["totals"]["n_answers"], 1272)
        self.assertEqual(self.c["totals"]["penalty"], 0)

    def test_evidence_has_snippet_and_no_amount(self):
        ev = [x for q in self.c["questions"].values() for x in q["evidence"]]
        self.assertGreaterEqual(len(ev), 3)
        for x in ev:
            self.assertTrue(x["snippet"])
            self.assertTrue(x["terms"])
            if "취소" in x["terms"] or "위약금" in x["terms"]:
                self.assertFalse(x["has_amount"], x["snippet"])
        accom_ev = [x for q in self.c["questions"].values() if q["topic"] == "places-accommodations" for x in q["evidence"]]
        self.assertTrue(accom_ev)
        for x in accom_ev:
            self.assertFalse(x["has_amount"], x["snippet"])
        non_accom = [x for s, q in self.c["questions"].items() if q["topic"] != "places-accommodations" for x in q["evidence"]]
        self.assertTrue(non_accom)


class WordsTest(unittest.TestCase):
    """data/words.json — 취소표 낱말 찾기 (숙소 답 192편 · 질문별 24편)."""

    @classmethod
    def setUpClass(cls):
        cls.w = json.loads(WORDS.read_text(encoding="utf-8"))
        cls.c = json.loads(CANCEL.read_text(encoding="utf-8"))

    def test_chips_and_totals(self):
        self.assertEqual(self.w["chips"], ["예약", "요금", "주말", "성수기", "취소", "환불", "위약금"])
        self.assertEqual(self.w["week_start"], "2026-12-20")
        self.assertEqual(self.w["n_answers"], 192)
        ac = self.w["accom"]["counts"]
        self.assertEqual(ac["예약"], 139)
        self.assertEqual(ac["요금"], 66)
        self.assertEqual(ac["주말"], 34)
        self.assertEqual(ac["성수기"], 17)
        self.assertEqual(ac["취소"], 2)
        self.assertEqual(ac["환불"], 2)
        self.assertEqual(ac["위약금"], 0)

    def test_phrases(self):
        ph = self.w["phrases"]
        self.assertEqual(ph["예약 전"], 82)
        self.assertEqual(ph["취소 전"], 0)
        self.assertEqual(ph["취소 시"], 0)
        self.assertEqual(ph["환불 불가"], 0)
        self.assertEqual(ph["취소 수수료"], 0)
        self.assertEqual(ph["당일 취소"], 0)

    def test_questions_have_24_answers(self):
        self.assertEqual(len(self.w["questions"]), 8)
        self.assertEqual(sorted(self.w["questions"]), sorted(self.c["accom"]["slugs"]))
        for slug, q in self.w["questions"].items():
            self.assertEqual(q["n"], 24, slug)
            self.assertEqual(len(q["answers"]), 24, slug)
            # 모델 6곳 × 주 4주
            self.assertEqual(len({a["m"] for a in q["answers"]}), 6, slug)
            self.assertEqual(len({a["w"] for a in q["answers"]}), 4, slug)
            for word, n in q["counts"].items():
                self.assertEqual(n, sum(1 for a in q["answers"] if word in a["has"]), (slug, word))
            self.assertEqual(q["counts"]["위약금"], 0, slug)

    def test_hocance_counts(self):
        q = self.w["questions"]["accommodations-best-hocance"]
        self.assertEqual(q["text"], "호캉스로 인기 많은 호텔 추천해 줘")
        self.assertEqual(q["counts"], {"예약": 17, "요금": 6, "주말": 5, "성수기": 2, "취소": 0, "환불": 0, "위약금": 0})


class RulesTest(unittest.TestCase):
    def test_classify(self):
        cases = {
            "2026-12-24": "peak_weekend",   # 목요일이지만 성탄절 전일
            "2026-12-25": "peak_weekend",   # 금요일
            "2026-12-26": "peak_weekend",   # 토요일
            "2026-12-27": "peak_weekday",   # 일요일(주중)
            "2026-12-31": "peak_weekend",   # 신정 전일
            "2027-01-02": "peak_weekend",
            "2027-03-16": "off_weekday",    # 비수기 화요일 (겨울 성수기 2.20 이후)
            "2027-03-20": "off_weekend",
            "2027-02-08": "peak_weekend",   # 대체공휴일 전일
            "2027-02-09": "peak_weekday",   # 화요일
            "2027-07-20": "peak_weekday",   # 여름 성수기 화요일
        }
        for iso, want in cases.items():
            got = rules.classify(date.fromisoformat(iso))["table"]
            self.assertEqual(got, want, iso)

    def test_default_schedule(self):
        today = date(2026, 12, 23)
        ck = rules.default_checkin(today)
        self.assertEqual(ck, date(2026, 12, 26))
        s = rules.schedule(ck, today, 200000)
        self.assertEqual(s["d"], 3)
        self.assertEqual(s["table"], "peak_weekend")
        self.assertEqual(s["current"]["deduct"], 0.6)
        self.assertEqual(s["current"]["refund"], 80000)
        self.assertEqual(s["current"]["deduct_won"], 120000)
        self.assertEqual(s["next"]["deduct"], 0.9)
        self.assertEqual(s["next"]["refund"], 20000)
        self.assertEqual([r["deduct"] for r in s["rows"]], [0.0, 0.2, 0.4, 0.6, 0.9])
        self.assertEqual(s["rows"][0]["to"], "2026-12-16")

    def test_future_schedule_full_refund(self):
        s = rules.schedule(date(2027, 1, 2), date(2026, 12, 23), 200000)
        self.assertEqual(s["d"], 10)
        self.assertEqual(s["current"]["deduct"], 0.0)
        self.assertEqual(s["current"]["refund"], 200000)
        self.assertEqual(s["next"]["deduct"], 0.2)

    def test_off_season_and_within24_and_past(self):
        s = rules.schedule(date(2027, 3, 16), date(2027, 3, 15), 100000)   # 비수기 주중 D-1
        self.assertEqual(s["table"], "off_weekday")
        self.assertEqual(s["current"]["deduct"], 0.10)
        self.assertEqual(s["current"]["refund"], 90000)
        s2 = rules.schedule(date(2026, 12, 26), date(2026, 12, 23), 200000, booked_within_24h=True)
        self.assertEqual(s2["current"]["deduct"], 0.0)
        self.assertTrue(s2["current"]["within24"])
        s3 = rules.schedule(date(2026, 12, 20), date(2026, 12, 23), 200000)
        self.assertTrue(s3["past"])

    def test_js_rules_matches(self):
        js = rules.js_rules()
        self.assertTrue(js.startswith("window.CANCEL_RULES = "))
        payload = json.loads(js[len("window.CANCEL_RULES = "):].rstrip(";\n"))
        self.assertEqual(set(payload["tables"]), set(rules.TABLES))
        self.assertEqual(payload["holidays"], rules.HOLIDAYS)
        self.assertEqual((ROOT / "assets" / "rules.js").read_text(encoding="utf-8"), js)


class TicketMathTest(unittest.TestCase):
    """열 칸 찢김 = round(공제율 × 10) — 파이썬(build_site)과 브라우저(ticket.js)가 같은 규칙."""

    def test_torn_cells(self):
        self.assertEqual(B.torn_cells(0.0), 0)
        self.assertEqual(B.torn_cells(0.10), 1)
        self.assertEqual(B.torn_cells(0.20), 2)
        self.assertEqual(B.torn_cells(0.40), 4)
        self.assertEqual(B.torn_cells(0.60), 6)
        self.assertEqual(B.torn_cells(0.80), 8)
        self.assertEqual(B.torn_cells(0.90), 9)

    def test_stops_and_labels(self):
        today = date(2027, 1, 2)
        s = rules.schedule(date(2027, 1, 9), today, 200000)          # 성수기 주말 D-7
        stops = B.stops_of(s)
        self.assertEqual([r["deduct"] for r in stops], [0.2, 0.4, 0.6, 0.9])
        self.assertEqual([r["from"] for r in stops], ["2026-12-31", "2027-01-03", "2027-01-05", "2027-01-07"])
        self.assertEqual([r["to"] for r in stops], ["2027-01-02", "2027-01-04", "2027-01-06", "2027-01-09"])
        self.assertEqual(B.stop_label(stops[0], "2027-01-02"), "오늘 1/2")
        self.assertEqual(B.stop_label(stops[3], "2027-01-02"), "1/7–1/9")
        self.assertEqual(B.stop_when(stops[0], "2027-01-02"), "오늘(1/2) 취소하면")
        self.assertEqual(B.stop_when(stops[1], "2027-01-02"), "1/3(일)–1/4(월)에 취소하면")

    def test_ticket_result_texts(self):
        today = date(2027, 1, 2)
        s = rules.schedule(date(2027, 1, 9), today, 200000)
        stops = B.stops_of(s)
        r0 = B.ticket_result(stops[0], s, 200000, False, today.isoformat())
        self.assertEqual(r0[0], "오늘(1/2) 취소하면")
        self.assertEqual(r0[1], "160,000원")
        self.assertEqual(r0[2], "열 칸 중 8칸 남음 · 2칸(40,000원)이 찢겨 나갑니다 · 20% 공제")
        self.assertEqual(r0[3], "1/3(일)부터 40% 공제 — 120,000원만 돌려받습니다")
        r3 = B.ticket_result(stops[3], s, 200000, False, today.isoformat())
        self.assertEqual(r3[0], "1/7(목)–1/9(토)에 취소하면")
        self.assertEqual(r3[1], "20,000원")
        self.assertEqual(r3[2], "열 칸 중 1칸 남음 · 9칸(180,000원)이 찢겨 나갑니다 · 90% 공제")
        self.assertEqual(r3[3], "이 구간이 마지막입니다 — 체크인 당일까지 바뀌지 않습니다.")
        # 24시간 이내(오늘 구간만) → 0칸
        r24 = B.ticket_result(stops[0], s, 200000, True, today.isoformat())
        self.assertEqual(r24[1], "200,000원")
        self.assertIn("24시간 이내", r24[2])
        # 0원
        rz = B.ticket_result(stops[0], s, 0, False, today.isoformat())
        self.assertEqual(rz[1], "—")
        self.assertIn("총요금을 넣으면", rz[2])

    def test_cells_html(self):
        h0 = B.cells_html(0)
        self.assertEqual(h0.count('class="cell'), 10)
        self.assertNotIn(" torn", h0)
        h9 = B.cells_html(9)
        self.assertEqual(h9.count("cell torn"), 9)
        self.assertEqual(h9.count("cell  edge") + h9.count("cell edge"), 1)
        self.assertIn('id="tornTag"', h9)
        self.assertIn("9칸 찢김", h9)
        self.assertIn("hidden", B.cells_html(0))

    def test_default_checkin(self):
        self.assertEqual(B.default_checkin_v20.__doc__ is not None, True)
        # 오늘이 토요일이면 다음 주 토요일, 아니면 이번 주 토요일
        from datetime import timedelta
        got = B.default_checkin_v20()
        self.assertEqual(got.weekday(), 5)
        self.assertGreaterEqual(got, B.TODAY)
        self.assertLessEqual((got - B.TODAY).days, 7 if B.TODAY.weekday() != 5 else 7)
        self.assertEqual(got, B.TODAY + timedelta(days=(7 if B.TODAY.weekday() == 5 else (5 - B.TODAY.weekday()) % 7)))


class ScanUnitTest(unittest.TestCase):
    def test_scan_responses_counts_answers(self):
        rs = [
            {"model_id": "m1", "response_text": "예약 취소 규정을 확인하세요. 위약금 10%"},
            {"model_id": "m2", "response_text": "취소와 환불은 규정을 따릅니다."},
            {"model_id": "m3", "response_text": "좋은 숙소입니다."},
        ]
        out = cancel_scan.scan_responses(rs, {"m1": "A", "m2": "B", "m3": "C"})
        self.assertEqual(out["n_answers"], 3)
        self.assertEqual(out["cancel"], 2)
        self.assertEqual(out["penalty"], 1)
        self.assertEqual(out["refund"], 1)
        self.assertEqual(out["core"], 2)
        self.assertEqual(out["any"], 2)
        self.assertEqual(len(out["evidence"]), 2)
        self.assertTrue(out["evidence"][0]["has_amount"])
        self.assertFalse(out["evidence"][1]["has_amount"])

    def test_word_scan_unit(self):
        weeks = ["2026-12-13", "2026-12-20"]
        items = {
            "2026-12-13": {"q1": {"question": {"text": "질문"}, "responses": [
                {"model_id": "m1", "response_text": "예약 전에 확인하세요. 주말 요금"},
                {"model_id": "m2", "response_text": "취소 규정을 확인하세요"},
            ]}},
            "2026-12-20": {"q1": {"question": {"text": "질문"}, "responses": [
                {"model_id": "m1", "response_text": "예약하세요"},
                {"model_id": "m2", "response_text": "좋은 곳입니다"},
            ]}},
        }
        out = word_scan.build_words(weeks, items, {"m1", "m2"}, {"m1": "A", "m2": "B"}, {"q1": "places-accommodations"},
                                    ["A", "B"], ["q1"], week_start="2026-12-20")
        q = out["questions"]["q1"]
        self.assertEqual(q["n"], 4)
        self.assertEqual(q["counts"]["예약"], 2)
        self.assertEqual(q["counts"]["주말"], 1)
        self.assertEqual(q["counts"]["취소"], 1)
        self.assertEqual(q["counts"]["위약금"], 0)
        self.assertEqual(out["phrases"]["예약 전"], 1)
        self.assertEqual(out["phrases"]["취소 전"], 0)
        self.assertEqual(out["accom"]["counts"]["예약"], 2)
        # 모델 A 답 2편이 앞에, 이어서 모델 B 답 2편
        self.assertEqual([a["m"] for a in q["answers"]], ["A", "A", "B", "B"])
        self.assertEqual(q["answers"][0]["has"], ["예약", "요금", "주말"])
        self.assertEqual(q["answers"][1]["has"], ["예약"])


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.rule = (ROOT / "rule" / "index.html").read_text(encoding="utf-8")
        cls.ai = (ROOT / "ai" / "index.html").read_text(encoding="utf-8")
        cls.how = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        cls.sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        cls.cancel = json.loads(CANCEL.read_text(encoding="utf-8"))
        cls.words = json.loads(WORDS.read_text(encoding="utf-8"))

    def test_home_first_html_has_ticket_and_default_result(self):
        h = self.home
        for needle in ['id="checkin"', 'id="amount"', 'id="qpick"', 'id="tName"', 'id="strip"', 'id="dayRange"',
                       'id="stops"', 'id="rWhen"', 'id="rAmt"', 'id="rSub"', 'id="rNext"', 'id="tornTag"',
                       'id="wordsBox"', 'id="wRes"', 'id="slips"', 'id="wFoot"', 'id="dataState"', 'id="liveCheck"',
                       'id="savedList"', 'id="nextWeek"', 'id="stateTest"', 'id="ladderWrap"']:
            self.assertIn(needle, h, needle)
        # 기본 상태(체크인 1/9 토 · 200,000원 · 오늘 1/2)가 첫 HTML에 그대로 있다
        self.assertIn('value="2027-01-09"', h)
        self.assertIn('value="200,000"', h)
        self.assertIn("오늘(1/2) 취소하면", h)
        self.assertIn("160,000원", h)
        self.assertIn("열 칸 중 8칸 남음 · 2칸(40,000원)이 찢겨 나갑니다 · 20% 공제", h)
        self.assertIn("1/3(일)부터 40% 공제 — 120,000원만 돌려받습니다", h)
        self.assertIn("2칸 찢김", h)
        self.assertEqual(h.count('class="cell'), 10)
        self.assertIn("Sigiel Seoul" if False else "Signiel Seoul", h)

    def test_home_words_box_default(self):
        h = self.home
        self.assertIn("AI가 이 숙소를 추천한 답 24편", h)
        self.assertIn("‘위약금’을 말한 답 <b>0편</b> / 24편 — 24편 어디에도 없습니다", h)
        self.assertIn("‘예약 전에 확인하세요’ <b>82편</b>", h)
        self.assertIn("‘취소 전에 확인하세요’ <b>0편</b>", h)
        for w in ["예약", "요금", "주말", "성수기", "취소", "환불", "위약금"]:
            self.assertIn(f'data-w="{w}"', h, w)
        # 낱말 단추의 개수 (기본 질문 호캉스)
        for w, n in [("예약", 17), ("요금", 6), ("주말", 5), ("성수기", 2), ("취소", 0), ("환불", 0), ("위약금", 0)]:
            self.assertIn(f'{w} <b>{n}</b>', h, w)
        body_before_scripts = h.split("<script>")[0]
        self.assertEqual(body_before_scripts.count('class="slip-row'), 7)   # 머리줄 + 모델 6줄
        self.assertEqual(body_before_scripts.count('class="slip"'), 24)    # 24칸

    def test_home_has_inline_genrank_links(self):
        links = re.findall(r'href="https://www\.genrank\.com/ko-kr/[^"]+"', self.home)
        self.assertGreaterEqual(len(links), 10)
        for slug in self.cancel["accom"]["slugs"]:
            self.assertIn(f"genrank.com/ko-kr/q/{slug}", self.home, slug)
        self.assertIn('href="e/signiel-seoul/"', self.home)

    def test_home_sections_and_facts(self):
        h = self.home
        for needle in ["‘예약 전에 확인하세요’를", "‘취소 전에 확인하세요’는", "82편", "0편", "65.5%", "6,224건",
                       "소비자분쟁해결기준", "law.go.kr", "kca.go.kr", "예약표 저장", "측정 주 변경 감지",
                       "다음 측정 주", "weekly-refresh.sh", "상태 시험", "?state=slow", "?state=offline",
                       "round(공제율 × 10)", "data/words.json", "assets/ticket.js", "assets/cancel-weekly.ics"]:
            self.assertIn(needle, h, needle)
        self.assertNotIn("위약금 사각지대", h)
        self.assertNotIn("취소 마감", h)
        self.assertIn("취소표", h)

    def test_pages_exist_and_have_meta(self):
        pages = [
            "index.html", "rule/index.html", "ai/index.html", "how/index.html",
            "t/places-accommodations/index.html", "q/accommodations-best-hocance/index.html",
            "e/signiel-seoul/index.html", "404.html",
        ]
        for p in pages:
            path = ROOT / p
            self.assertTrue(path.exists(), p)
            t = path.read_text(encoding="utf-8")
            if p == "404.html":
                continue
            self.assertIn("<title>", t)
            self.assertRegex(t, r'<meta name="description" content="[^"]{30,}"')
            self.assertRegex(t, r'<meta property="og:image" content="https://pinuna\.github\.io/conditionmun/assets/og[^"]*\.png"')
            self.assertIn('rel="canonical"', t)
            self.assertNotIn("noindex", t)
            self.assertIn('lang="ko"', t)

    def test_question_and_entity_pages(self):
        q = (ROOT / "q" / "accommodations-best-hocance" / "index.html").read_text(encoding="utf-8")
        self.assertIn("호캉스로 인기 많은 호텔 추천해 줘", q)
        self.assertIn("0편", q)
        self.assertIn("genrank.com/ko-kr/q/accommodations-best-hocance", q)
        e = (ROOT / "e" / "signiel-seoul" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Signiel Seoul", e)
        self.assertIn("genrank.com/ko-kr/e/signiel-seoul", e)

    def test_rule_page_tables(self):
        r = self.rule
        for name in ["성수기 주중", "성수기 주말", "비수기 주중", "비수기 주말"]:
            self.assertIn(name, r)
        self.assertIn("90%", r)
        self.assertIn("12.20~2.20", r)
        self.assertIn("1372", r)
        self.assertIn("취소표로 돌아가기", r)

    def test_ai_page_numbers(self):
        a = self.ai
        self.assertIn("192", a)
        self.assertIn("위약금", a)
        self.assertIn("144", a)

    def test_how_page_v20(self):
        h = self.how
        for needle in ["round(공제율 × 10)", "word_scan.py", "build_words", "CHIPS", "‘예약 전’", "‘취소 전’",
                       "data/words.json", "assets/ticket.js", "ticket_data.js", "?state=slow|empty|offline", "def api_get"]:
            self.assertIn(needle, h, needle)

    def test_sitemap(self):
        locs = re.findall(r"<loc>(.*?)</loc>", self.sitemap)
        self.assertEqual(len(locs), 111)
        self.assertIn("https://pinuna.github.io/conditionmun/rule/", locs)
        self.assertIn("https://pinuna.github.io/conditionmun/ai/", locs)
        self.assertTrue(any("/q/" in u for u in locs))
        self.assertTrue(any("/e/" in u for u in locs))
        self.assertTrue(any("/t/" in u for u in locs))

    def test_robots_and_404(self):
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertIn("Sitemap:", robots)
        self.assertNotIn("Disallow: /", robots)
        nf = (ROOT / "404.html").read_text(encoding="utf-8")
        self.assertIn("취소표", nf)

    def test_assets(self):
        for f in ["assets/style.css", "assets/ticket.js", "assets/ticket_data.js", "assets/rules.js",
                  "assets/cancel-weekly.ics", "assets/og.png"]:
            self.assertTrue((ROOT / f).exists(), f)
        self.assertFalse((ROOT / "assets" / "cancel.js").exists())
        self.assertFalse((ROOT / "assets" / "cancel_data.js").exists())
        ics = (ROOT / "assets" / "cancel-weekly.ics").read_text(encoding="utf-8")
        self.assertIn("RRULE:FREQ=WEEKLY;BYDAY=SU", ics)
        self.assertIn(f"DTSTART:{B.NEXT_WEEK.replace('-', '')}T090000", ics)

    def test_source_line_and_api_code_visible(self):
        for p in ["index.html", "rule/index.html", "ai/index.html", "how/index.html",
                  "q/accommodations-best-hocance/index.html", "t/places-accommodations/index.html",
                  "e/signiel-seoul/index.html"]:
            t = (ROOT / p).read_text(encoding="utf-8")
            self.assertIn("출처: GenRank.com", t, p)
            self.assertIn("genrank.com/api/v2", t, p)
        for needle in ["genrank.com/api/v2", "def api_get", "urllib.request", "Authorization", "Bearer"]:
            self.assertIn(needle, self.how)
        g = (ROOT / "genrank_api.py").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", g)
        self.assertIn("def api_get", g)
        self.assertIn("urllib.request.urlopen", g)
        snap = (ROOT / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("from genrank_api import", snap)
        self.assertIn("word_scan.build_words", snap)

    def test_ticket_js_and_data(self):
        js = (ROOT / "assets" / "ticket.js").read_text(encoding="utf-8")
        for needle in ["stopsOf", "tornOf", "resultParts", "renderWords", "setCells", "setStop", "pointerdown",
                       "checkStatus", "AbortController", "1500", "8000", "연결이 느려요", "다시 읽지 못했어요",
                       "총요금을 넣으면", "지연", "오프라인 폴백", "빈 결과", "reportText", "saved-empty",
                       "window.TICKET_DATA", "ticket.saved.v1", "이 질문에는 아직 AI 답이 없습니다"]:
            self.assertIn(needle, js, needle)
        td = (ROOT / "assets" / "ticket_data.js").read_text(encoding="utf-8")
        self.assertTrue(td.startswith("window.TICKET_DATA = "))
        payload = json.loads(td[len("window.TICKET_DATA = "):].rstrip(";\n"))
        self.assertEqual(payload["week"], "2026-12-20")
        self.assertEqual(payload["chips"], self.words["chips"])
        self.assertEqual(payload["phrases"]["예약 전"], 82)
        self.assertEqual(payload["accom"]["n_answers"], 192)
        self.assertEqual(payload["accom"]["counts"]["위약금"], 0)
        self.assertEqual(len(payload["questions"]), 8)
        q = payload["questions"]["accommodations-best-hocance"]
        self.assertEqual(q["top"], "Signiel Seoul")
        self.assertEqual(q["n"], 24)
        self.assertEqual(len(q["answers"]), 24)
        self.assertEqual(q["counts"]["예약"], 17)
        # ticket_data.js는 HTML 안에 인라인으로 들어간다
        self.assertIn("window.TICKET_DATA", self.home)
        self.assertIn("function renderWords", self.home)
        self.assertIn("function stopsOf", self.home)
        self.assertIn("max-width:480px", self.home)

    def test_readme_has_api_and_run(self):
        r = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ["/questions/results", "/questions/{slug}/results", "/categories/{key}/questions",
                       "python3 build_site.py", "tests/test_data.py", "GENRANK_API_KEY", "word_scan.py",
                       "취소표", "예약표"]:
            self.assertIn(needle, r, needle)


class NoKeyTest(unittest.TestCase):
    def test_no_api_key_in_repo(self):
        for p in ROOT.rglob("*"):
            if ".git" in p.parts or "__pycache__" in p.parts or p.is_dir():
                continue
            if p.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            try:
                t = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            self.assertNotIn("grk" + "_", t, str(p))


if __name__ == "__main__":
    unittest.main(verbosity=2)
