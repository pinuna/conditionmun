#!/usr/bin/env python3
"""AI 추천 유통기한 — 스냅샷·4주 기록(expiry)·정적 페이지·키 부재 테스트 (표준 unittest만).

실행:  python3 -m unittest tests/test_data.py -v
"""
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "data.json"
HIST = ROOT / "data" / "history.json"
EXPIRY = ROOT / "data" / "expiry.json"
EXCLUDE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".svg", ".mp4", ".pdf", ".gz", ".zip"}

sys.path.insert(0, str(ROOT))
import build_site as B  # noqa: E402


class DataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.hist = json.loads(HIST.read_text(encoding="utf-8"))
        cls.exp = json.loads(EXPIRY.read_text(encoding="utf-8"))
        cls.conds = {c["slug"]: c for t in cls.data["topics"] for c in t["conditions"]}

    def test_meta_source_and_week(self):
        m = self.data["meta"]
        self.assertEqual(m["source"], "GenRank.com")
        self.assertRegex(m["week_start"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertEqual(m["stats"]["conditions"], 53)
        self.assertEqual(len(m["panel"]), 6)
        self.assertEqual(len(self.data["topics"]), 7)

    def test_history_weeks_and_panel(self):
        self.assertEqual(self.hist["weeks"], ["2026-11-29", "2026-12-06", "2026-12-13", "2026-12-20"])
        self.assertEqual(len(self.hist["panel"]), 6)
        for w in self.hist["weeks"]:
            self.assertEqual(len(self.hist["top"][w]), 53)

    def test_stats_recomputed_from_history(self):
        s = self.exp["stats"]
        pairs = same = 0
        complete = stable = 0
        names = set()
        for slug in self.conds:
            for m in self.hist["panel"]:
                vals = [self.hist["top"][w][slug].get(m) for w in self.hist["weeks"]]
                names.update(v for v in vals if v)
                for a, b in zip(vals, vals[1:]):
                    if a and b:
                        pairs += 1
                        same += 1 if a == b else 0
                if all(vals):
                    complete += 1
                    stable += 1 if len(set(vals)) == 1 else 0
        self.assertEqual((s["adj_pairs"], s["adj_same"], s["complete4"], s["stable4"]),
                         (pairs, same, complete, stable))
        self.assertEqual(s["distinct_names"], len(names))
        self.assertEqual((s["complete4"], s["stable4"], s["stable_pct"]), (244, 46, 18.9))
        self.assertEqual((s["adj_pairs"], s["adj_same"], s["same_pct"]), (790, 281, 35.6))
        self.assertEqual(sum(v["change_pct"] for v in s["by_model"].values()) > 0, True)
        self.assertEqual(set(s["by_model"]), set(self.hist["panel"]))

    def test_expiry_questions_match_candidates(self):
        q = self.exp["questions"]
        self.assertEqual(len(q), 53)
        for slug, item in q.items():
            self.assertEqual(len(item["winners"]), 4)
            self.assertEqual(len(item["votes"]), 4)
            self.assertEqual(len(item["same_prev"]), 4)
            self.assertFalse(item["same_prev"][0])
            self.assertEqual(item["top"]["name"], self.conds[slug]["candidates"][0]["name"])
            self.assertTrue(1 <= item["streak"] <= 4)
            self.assertTrue(0 <= item["changed_models"] <= 6)
            self.assertEqual(set(item["model_week"]), set(self.hist["panel"]))

    def test_stable_pairs_list(self):
        sp = B.stable_pairs()
        self.assertEqual(len(sp), 46)
        self.assertEqual(len({(x["slug"], x["model"]) for x in sp}), 46)

    def test_no_stale_cancel_terms_in_home(self):
        h = (ROOT / "index.html").read_text(encoding="utf-8")
        for word in ("위약금", "취소 문자", "소비자분쟁해결기준", "사각지대"):
            self.assertNotIn(word, h)

    def test_expiry_py_is_deterministic(self):
        # expiry.json 의 질문별 streak 가 history 로 다시 계산한 값과 같다
        q = self.exp["questions"]
        for slug, item in q.items():
            w = item["winners"]
            st = 1
            for i in range(2, -1, -1):
                a = re.sub(r"\s+", "", re.sub(r"\(.*?\)", "", w[i] or "")).lower()
                b = re.sub(r"\s+", "", re.sub(r"\(.*?\)", "", w[-1] or "")).lower()
                if a and a == b:
                    st += 1
                else:
                    break
            self.assertEqual(item["streak"], st, slug)


class HtmlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.exp = json.loads(EXPIRY.read_text(encoding="utf-8"))
        cls.week = cls.exp["week"]
        cls.B = B

    def test_home_label_first_screen(self):
        h = self.home
        for needle in ('id="qpick"', 'id="labelCard"', 'id="labName"', 'id="labClock"', 'id="labD"',
                       'id="labWeeks"', 'id="labStreak"', 'id="labChanged"',
                       'id="icsBtn"', 'id="saveBtn"', 'id="copyBtn"', 'id="savedList"'):
            self.assertIn(needle, h)
        # 기본 질문(호캉스) 라벨 정적 값
        q = self.exp["questions"]["accommodations-best-hocance"]
        self.assertIn(q["top"]["name"], h)
        self.assertEqual(h.count('id="labWeeks"'), 1)
        # 4주 칸 4개 (첫 주는 '1위', 이번 주는 '이번 주 1위')
        self.assertIn("이번 주 1위</em>", h)
        self.assertNotIn("<em>바뀜</em></li></ol>", h.split('id="labWeeks"')[1][:4000])

    def test_home_key_numbers_and_source(self):
        h = self.home
        for s in ("533", "18.9%", "35.6%", "64.4%", "244쌍 중 46쌍", "790쌍 중 281쌍", "790쌍 중 509쌍"):
            self.assertIn(s, h)
        self.assertEqual(h.count("측정 주 2026-12-20") >= 5, True)
        self.assertEqual(h.count("genrank.com/ko-kr/q/") >= 10, True)
        self.assertEqual(h.count("genrank.com/ko-kr/c/") >= 2, True)
        self.assertIn("출처: GenRank.com", h)

    def test_home_state_test_and_status(self):
        h = self.home
        for s in ('id="stateTest"', 'data-st="slow"', 'data-st="empty"', 'data-st="fail"', 'data-st="ok"',
                  "지연 1.5초", "빈 결과", "연결 실패", "1.5초 넘게 응답이 없어", "data/expiry.json을 읽지 못해",
                  "이 질문에는 아직 AI 답이 없습니다", "?state=slow", "?state=offline", "?state=empty"):
            self.assertIn(s, h)
        for js in ("function checkStatus", "AbortController", "function initStateTest", "function renderLabel",
                   "function tick", "function buildIcs", "function renderSaved", "1500", "8000"):
            self.assertIn(js, h)

    def test_home_inline_css_and_js(self):
        h = self.home
        self.assertIn("<style>", h)
        self.assertIn("@media (max-width:480px)", h)
        self.assertIn("@media (min-width:640px)", h)
        self.assertIn("window.EXPIRY_DATA =", h)
        self.assertIn("expiry_saved_v1", h)
        self.assertNotIn("noindex", h.lower())

    def test_home_stable_and_question_lists(self):
        h = self.home
        self.assertIn('id="stable"', h)
        self.assertEqual(h.count('class="s-name"'), 46)
        self.assertIn('id="allq"', h)
        # 질문 53개 목록이 홈에 있다
        for slug in self.B.COND:
            self.assertIn(f'q/{slug}/', h)

    def test_pages_exist_with_meta(self):
        paths = ["", "q/", "t/", "how/", "404.html"]
        for t in self.B.TOPICS:
            paths.append(f"t/{t['key']}/index.html")
        for slug in self.B.COND:
            paths.append(f"q/{slug}/index.html")
        for p in paths:
            f = ROOT / p / "index.html" if not p.endswith(".html") and p else (ROOT / (p or "index.html"))
            if p in ("", "q/", "t/", "how/"):
                f = ROOT / p / "index.html" if p else ROOT / "index.html"
            elif p == "404.html":
                f = ROOT / "404.html"
            self.assertTrue(f.exists(), p)
            html = f.read_text(encoding="utf-8")
            if p != "404.html":
                self.assertIn('<meta name="description"', html, p)
                self.assertIn('property="og:image"', html, p)
                self.assertIn('rel="canonical"', html, p)
                self.assertIn("<title>", html, p)

    def test_question_pages(self):
        q = self.exp["questions"]["accommodations-best-hocance"]
        h = (ROOT / "q" / "accommodations-best-hocance" / "index.html").read_text(encoding="utf-8")
        self.assertIn("호캉스로 인기 많은 호텔 추천해 줘", h)
        self.assertIn(q["top"]["name"], h)
        self.assertIn("4주 기록", h)
        self.assertIn("AI별 1위 — 이번 주와 지난주", h)
        self.assertEqual(h.split("<tbody>")[1].split("</tbody>")[0].count("<tr><th>"), 6)
        self.assertIn("genrank.com/ko-kr/q/accommodations-best-hocance", h)
        self.assertIn("이번 주 AI 6곳이 꼽은 후보", h)
        self.assertIn("이번 주에 1위를 바꾼 AI", h)

    def test_entity_and_topic_pages(self):
        self.assertEqual(len(list((ROOT / "e").glob("*/index.html"))), 288)
        t = (ROOT / "t" / "places-accommodations" / "index.html").read_text(encoding="utf-8")
        self.assertIn("숙소", t)
        self.assertEqual(t.count('class="qitem"'), 8)
        e = (ROOT / "e" / "signiel-seoul" / "index.html").read_text(encoding="utf-8")
        self.assertIn("Signiel Seoul", e)
        self.assertIn("genrank.com/ko-kr/e/signiel-seoul", e)

    def test_sitemap_robots(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        self.assertEqual(sm.count("<loc>"), 352)
        self.assertIn("https://pinuna.github.io/conditionmun/q/accommodations-best-hocance/", sm)
        self.assertIn("https://pinuna.github.io/conditionmun/e/signiel-seoul/", sm)
        rb = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", rb)
        self.assertIn("Sitemap:", rb)
        self.assertNotIn("Disallow: /", rb)

    def test_how_page_api_and_run(self):
        h = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        for s in ("/questions/results", "/questions/{slug}/results", "/categories/{key}/questions",
                  "/categories/{key}/rankings", "/runs", "api_get", "GENRANK_API_KEY",
                  "python3 -m http.server 8000", "python3 expiry.py", "python3 build_site.py",
                  "python3 -m unittest tests/test_data.py"):
            self.assertIn(s, h)
        self.assertIn("expiry.py", h)

    def test_readme(self):
        r = (ROOT / "README.md").read_text(encoding="utf-8")
        for s in ("AI 추천 유통기한", "출처: GenRank.com", "git clone https://github.com/pinuna/conditionmun.git",
                  "python3 -m http.server 8000", "snapshot.py", "expiry.py", "build_site.py",
                  "unittest tests/test_data.py", "/questions/results", "/questions/{slug}/results",
                  "/categories/{key}/questions", "/runs", "533", "18.9", "35.6", "심사 항목"):
            self.assertIn(s, r)
        self.assertNotIn("\uae40\uc11c\ud604", r)
        self.assertNotIn("kimseo" + "hyeon", r.lower())

    def test_assets_and_refresh_paths(self):
        for p in ("assets/expiry.js", "assets/expiry_data.js", "assets/style.css", "assets/expiry-weekly.ics",
                  "weekly-refresh.sh", "crontab.example", "docs/ci/weekly-snapshot.yml",
                  "snapshot.py", "expiry.py", "build_site.py", "genrank_api.py",
                  "data/data.json", "data/history.json", "data/expiry.json", "data/weeks/2026-12-20.json"):
            self.assertTrue((ROOT / p).exists(), p)
        ics = (ROOT / "assets" / "expiry-weekly.ics").read_text(encoding="utf-8")
        self.assertIn("RRULE:FREQ=WEEKLY;BYDAY=SU", ics)
        wr = (ROOT / "weekly-refresh.sh").read_text(encoding="utf-8")
        self.assertIn("python3 snapshot.py", wr)
        self.assertIn("python3 expiry.py", wr)
        self.assertIn("python3 build_site.py", wr)

    def test_no_api_key_in_repo(self):
        bad = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in ROOT.rglob("*"):
            if not p.is_file() or p.suffix.lower() in EXCLUDE_SUFFIXES:
                continue
            if ".git" in p.parts or "__pycache__" in p.parts:
                continue
            if p.resolve() == Path(__file__).resolve():
                continue
            try:
                t = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            self.assertIsNone(bad.search(t), str(p))
            self.assertNotIn("Authorization: Bearer ey", t, str(p))


if __name__ == "__main__":
    unittest.main()
