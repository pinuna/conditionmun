#!/usr/bin/env python3
"""취소 마감 — 스냅샷·취소 스캔·기준 표 계산·정적 페이지·키 부재 테스트 (표준 unittest만).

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
CONFIG = ROOT / "scripts" / "config.json"
EXCLUDE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".svg", ".mp4", ".pdf", ".gz", ".zip"}

sys.path.insert(0, str(ROOT))
import cancel_scan  # noqa: E402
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
            # 숙소 답에는 취소·환불 금액·%를 말한 답이 없다
            if any("숙소" in "" for _ in []):
                pass
            if "취소" in x["terms"] or "위약금" in x["terms"]:
                self.assertFalse(x["has_amount"], x["snippet"])
        accom_ev = [x for q in self.c["questions"].values() if q["topic"] == "places-accommodations" for x in q["evidence"]]
        self.assertTrue(accom_ev)
        for x in accom_ev:
            self.assertFalse(x["has_amount"], x["snippet"])
        # 숙소가 아닌 질문의 근거도 있다(트래블카드 '환불')
        non_accom = [x for s, q in self.c["questions"].items() if q["topic"] != "places-accommodations" for x in q["evidence"]]
        self.assertTrue(non_accom)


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


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.rule = (ROOT / "rule" / "index.html").read_text(encoding="utf-8")
        cls.ai = (ROOT / "ai" / "index.html").read_text(encoding="utf-8")
        cls.sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        cls.cancel = json.loads(CANCEL.read_text(encoding="utf-8"))

    def test_home_first_html_has_widget_and_default_result(self):
        h = self.home
        self.assertIn('id="checkin"', h)
        self.assertIn('id="amount"', h)
        self.assertIn('id="verdict"', h)
        self.assertIn("80,000원", h)          # 기본 상태(2026-12-26 · 2026-12-23)가 첫 HTML에 있다
        self.assertIn("20,000원", h)
        self.assertIn("성수기 주말", h)
        self.assertIn("위약금", h)
        self.assertIn("192편", h)
        self.assertIn("65.5%", h)
        self.assertIn("소비자분쟁해결기준", h)
        self.assertIn("law.go.kr", h)
        self.assertIn("kca.go.kr", h)
        self.assertIn("genrank.com/ko-kr/q/", h)

    def test_home_has_inline_genrank_links(self):
        links = re.findall(r'href="https://www\.genrank\.com/ko-kr/[^"]+"', self.home)
        self.assertGreaterEqual(len(links), 10)
        # 숙소 질문 8개 각각의 GenRank 질문 링크
        for slug in self.cancel["accom"]["slugs"]:
            self.assertIn(f"genrank.com/ko-kr/q/{slug}", self.home, slug)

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

    def test_ai_page_numbers(self):
        a = self.ai
        self.assertIn("192", a)
        self.assertIn("위약금", a)
        self.assertIn("144", a)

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

    def test_assets(self):
        for f in ["assets/style.css", "assets/cancel.js", "assets/rules.js", "assets/cancel-weekly.ics", "assets/og.png"]:
            self.assertTrue((ROOT / f).exists(), f)
        ics = (ROOT / "assets" / "cancel-weekly.ics").read_text(encoding="utf-8")
        self.assertIn("RRULE:FREQ=WEEKLY;BYDAY=SU", ics)

    def test_source_line_and_api_code_visible(self):
        for p in ["index.html", "rule/index.html", "ai/index.html", "how/index.html",
                  "q/accommodations-best-hocance/index.html", "t/places-accommodations/index.html",
                  "e/signiel-seoul/index.html"]:
            t = (ROOT / p).read_text(encoding="utf-8")
            self.assertIn("출처: GenRank.com", t, p)
            self.assertIn("genrank.com/api/v2", t, p)
        how = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        for needle in ["genrank.com/api/v2", "def api_get", "urllib.request", "Authorization", "Bearer"]:
            self.assertIn(needle, how)
        g = (ROOT / "genrank_api.py").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", g)
        self.assertIn("def api_get", g)
        self.assertIn("urllib.request.urlopen", g)
        snap = (ROOT / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("from genrank_api import", snap)

    def test_widget_api_line_and_status_feedback(self):
        h = self.home
        for needle in ['id="qpick"', 'id="gapBox"', 'id="gapGrade"', 'id="gapAmount"', 'id="gapSub"', 'id="gapIdx"', 'id="gapSrc"',
                       'id="dataState"', 'id="liveCheck"', 'id="savedList"', 'id="nextWeek"', "window.CANCEL_DATA",
                       "accommodations-best-hocance", "function checkStatus", "function gapHtml", "function gapData",
                       "max-width:480px", "위약금 사각지대 경보", "사각지대 지수", "측정 주 변경 감지"]:
            self.assertIn(needle, h)
        self.assertNotIn("['<option", h)
        js = (ROOT / "assets" / "cancel.js").read_text(encoding="utf-8")
        for needle in ["gapHtml", "gapData", "checkStatus", "AbortController", "1500", "8000", "연결이 느려요", "다시 읽지 못했어요",
                       "총요금을 넣으면", "지연", "오프라인 폴백", "사각지대 지수", "측정 주 변경", "reportText", "saved-empty"]:
            self.assertIn(needle, js)
        cd = (ROOT / "assets" / "cancel_data.js").read_text(encoding="utf-8")
        self.assertIn("window.CANCEL_DATA", cd)
        self.assertIn("accommodations-best-hocance", cd)
        self.assertIn("2026-12-20", cd)
        self.assertIn('"idx"', cd)

    def test_gap_index_from_api_counts(self):
        # 사각지대 지수 = round(100 × (1 − 취소·환불·위약금을 말한 답 ÷ 답)) — 데이터에서 계산
        self.assertEqual(B.gap_index(3, 192), 98)
        self.assertEqual(B.gap_index(0, 24), 100)
        self.assertEqual(B.gap_index(1, 24), 96)
        self.assertEqual(B.gap_index(0, 0), 100)
        g = B.gap_data("")
        self.assertEqual((g["n"], g["core"], g["penalty"], g["idx"]), (192, 3, 0, 98))
        q = B.gap_data("accommodations-best-hocance")
        self.assertEqual((q["n"], q["core"], q["penalty"], q["idx"]), (24, 0, 0, 100))
        q2 = B.gap_data("accommodations-best-spa-pension")
        self.assertEqual((q2["n"], q2["core"], q2["idx"]), (24, 1, 96))
        # 첫 HTML: 지수·사각지대 금액·등급이 들어 있다 (기본 12/26 · 오늘)
        h = self.home
        self.assertIn('id="gapIdx"', h)
        self.assertIn("사각지대 지수 <b>98</b>", h)
        self.assertIn("위험", h)
        self.assertIn("139편", h)
        self.assertIn("예약", h)
        self.assertIn("자료 상태: 정상", h)

    def test_v18_state_test_block(self):
        """v18 — 빈 결과·느림·오류 문구를 기본 화면에 상시 노출 + 버튼 4개."""
        h = self.home
        for needle in ['id="stateTest"', 'data-st="slow"', 'data-st="empty"', 'data-st="fail"', 'data-st="ok"',
                       "지연 1.5초 보기", "빈 결과 보기", "연결 실패 보기", "정상으로",
                       "자료 상태: 지연 — 1.5초 넘게 응답이 없어 저장본(측정 주 2026-12-20)으로 표시합니다",
                       "이 질문에는 아직 AI 답이 없습니다 — 다음 측정 주에 다시 확인하세요.",
                       "자료 상태: 오프라인 폴백 — data/cancel.json을 읽지 못해 저장본(측정 주 2026-12-20)으로 표시합니다"]:
            self.assertIn(needle, h)
        js = (ROOT / "assets" / "cancel.js").read_text(encoding="utf-8")
        for needle in ["initStateTest", "lockedState", "state=(slow|offline|fail|empty)"]:
            self.assertIn(needle, js)

    def test_v18_evidence_snippets_and_recheck_dday(self):
        """v18 — 단일 사실 + 원문 스니펫 4건 + 다시 찾아올 D-day를 첫 화면에 압축."""
        h = self.home
        self.assertIn('id="ev4"', h)
        self.assertIn("단일 사실", h)
        self.assertIn("원문 스니펫 4건", h)
        self.assertIn("다시 찾아올 날:", h)
        block = h.split('id="ev4"', 1)[1].split("</div>", 1)[0]
        self.assertEqual(block.count("<li>"), 4)
        for needle in ["예약금과 취소 규정 확인", "예약 취소 및 환불 규정을 종합적으로 확인",
                       "보증금은 퇴실 시 환불", "노쇼 시 수수료"]:
            self.assertIn(needle, block)
        self.assertRegex(block, r"D-\d+")
        self.assertGreaterEqual(block.count("genrank.com/ko-kr/q/"), 4)

    def test_v18_refresh_code_paths_visible(self):
        """v18 — weekly-refresh.sh·snapshot.py·data/weeks/를 첫 화면과 README에 실제 경로로 노출."""
        h = self.home
        self.assertIn('id="refreshCode"', h)
        self.assertIn("주간 갱신 코드 경로", h)
        for f in ["weekly-refresh.sh", "snapshot.py", "build_site.py", "tests/test_data.py",
                  "data/weeks/2026-12-20.json", "crontab.example", "docs/ci/weekly-snapshot.yml"]:
            self.assertTrue((ROOT / f).exists(), f)
            self.assertIn(f, h, f)
        r = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ["## 30초 확인", "**실행 4줄**", "**쓴 GenRank.com API v2 호출 경로**",
                       "**핵심 데이터·스크립트 경로**", "`weekly-refresh.sh`", "`snapshot.py`", "`data/weeks/2026-12-20.json`"]:
            self.assertIn(needle, r)

    def test_v18_1_hybrid_voucher_and_collapsed_evidence(self):
        """v18.1 하이브리드 — ① #ev4 기본 접힘 details ② 예약 확인서 가려진 한 줄(긁기) ③ 데이터 일치."""
        h = self.home
        self.assertIn('<details class="ev4" id="ev4">', h)
        block = h.split('<details class="ev4" id="ev4">', 1)[1]
        head = block.split("</summary>", 1)[0]
        for needle in ["출처 요약", "단일 사실", "원문 스니펫 4건", "원문 펼치기"]:
            self.assertIn(needle, head, needle)
        self.assertRegex(head, r"D-\d+")
        # 확인서 — 덮개·평문 문장·버튼
        for needle in ['id="voucher"', 'id="vCover"', 'id="vCanvas"', 'id="vScratchAll"', 'id="vReal"',
                       'id="vN"', 'id="vPen"', 'id="vZeroT"', "가려진 한 줄", "이 줄은 AI가 말하지 않았습니다.",
                       "공정위 기준으로 채우면: 오늘 취소", "돌려받는 돈", "수영장", "조식", "예약",
                       "94편", "56편", "139편", "(숙소 질문 8개 4주 답 192편)"]:
            self.assertIn(needle, h, needle)
        # 확인서 수치가 cancel.json 과 같다
        a = self.cancel["accom"]["total"]
        self.assertIn(f"수영장 <a href=\"https://www.genrank.com/ko-kr/c/places-accommodations\" rel=\"noopener\">{a['pool']}편 ↗</a>", h)
        self.assertIn(f">{a['reserve']}편 ↗</a>", h)
        self.assertEqual(a["n_answers"], 192)
        self.assertEqual(a["penalty"], 0)
        js = (ROOT / "assets" / "cancel.js").read_text(encoding="utf-8")
        for needle in ["initCover", "voucherSync", "voucherRealText", "openCover", "resetCover", "erasedRatio", "is-open"]:
            self.assertIn(needle, js)
        cd = (ROOT / "assets" / "cancel_data.js").read_text(encoding="utf-8")
        for needle in ['"slug"', '"pool4"', '"breakfast4"', '"reserve4"']:
            self.assertIn(needle, cd)

    def test_extra_contrast_counts(self):
        a = self.cancel["accom"]["total"]
        self.assertEqual(a["reserve"], 139)
        self.assertEqual(a["pool"], 94)
        self.assertEqual(a["breakfast"], 56)
        self.assertEqual(a["price"], 66)

    def test_readme_has_api_and_run(self):
        r = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ["/questions/results", "/questions/{slug}/results", "/categories/{key}/questions",
                       "python3 build_site.py", "tests/test_data.py", "GENRANK_API_KEY"]:
            self.assertIn(needle, r)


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
