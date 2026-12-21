#!/usr/bin/env python3
"""스냅샷·정적 페이지·민감도 계산·저장소 정합성 테스트 (표준 unittest만 사용).

실행:  python3 -m unittest tests/test_data.py -v
"""
import html as htmlmod
import json
import re
import unittest
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "data.json"
CONFIG = ROOT / "scripts" / "config.json"
EXCLUDE_FILE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".mp4", ".pdf", ".gz", ".zip"}

import sys
sys.path.insert(0, str(ROOT))
import lab_metrics as L  # noqa: E402


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.config = json.loads(CONFIG.read_text(encoding="utf-8"))
        cls.topic_keys = [t["key"] for t in cls.config["topics"]]
        cls.exclude_names = set(cls.config.get("exclude_names", []))
        cls.panel = {m["short"] for m in cls.config["panel"]}
        cls.panel_order = [m["short"] for m in cls.config["panel"]]

    def test_meta(self):
        m = self.data["meta"]
        self.assertEqual(m["source"], "GenRank.com")
        self.assertRegex(m["week_start"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertTrue(m.get("methodology_version"))
        s = m["stats"]
        self.assertEqual(s["topics"], len(self.data["topics"]))
        self.assertEqual(s["conditions"], sum(len(t["conditions"]) for t in self.data["topics"]))
        self.assertGreaterEqual(s["conditions"], 40)
        self.assertLessEqual(s["overall_absent"], s["conditions"])
        self.assertGreater(s["distinct_top"], 50)

    def test_topics(self):
        keys = [t["key"] for t in self.data["topics"]]
        self.assertEqual(keys, self.topic_keys)
        for t in self.data["topics"]:
            self.assertTrue(t["name"])
            self.assertTrue(t["url"].startswith("https://www.genrank.com/ko-kr/c/"))
            self.assertGreaterEqual(len(t["overall"]), 3)
            self.assertEqual(t["overall"][0]["rank"], 1)
            self.assertGreaterEqual(len(t["conditions"]), 5)
            labels = [c["label"] for c in t["conditions"]]
            self.assertEqual(len(labels), len(set(labels)), f"중복 조건 라벨: {t['key']}")

    def test_conditions_and_candidates(self):
        for t in self.data["topics"]:
            for c in t["conditions"]:
                self.assertTrue(c["text"])
                self.assertRegex(c["week_start"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertEqual(c["n_models"], 6)
                self.assertTrue(c["candidates"], f"후보 없음: {c['slug']}")
                seen = set()
                for cand in c["candidates"]:
                    self.assertTrue(cand["name"])
                    self.assertNotIn(cand["name"], self.exclude_names)
                    self.assertLessEqual(cand["mentions"], 6)
                    self.assertLessEqual(cand["firsts"], cand["mentions"])
                    self.assertEqual(len(cand["models"]), cand["mentions"])
                    for mm in cand["models"]:
                        self.assertIn(mm["short"], self.panel)
                        self.assertGreaterEqual(mm["rank"], 1)
                    if cand.get("quote"):
                        self.assertLessEqual(len(cand["quote"]), 220)
                        self.assertNotIn("[강조 표시", cand["quote"])
                    for s in cand.get("sources", []):
                        self.assertTrue(s["url"].startswith("http"))
                firsts = [cand["firsts"] for cand in c["candidates"]]
                self.assertEqual(firsts, sorted(firsts, reverse=True))
                names = [re.sub(r"\s*\([^)]*\)\s*", " ", cand["name"]).strip().lower() for cand in c["candidates"]]
                for n in names:
                    self.assertNotIn(n, seen)
                    seen.add(n)

    def test_overall_check(self):
        for t in self.data["topics"]:
            top_names = [o["name"] for o in t["overall"][:3]]
            for c in t["conditions"]:
                self.assertEqual([o["name"] for o in c["overall_check"]], top_names)
                for o in c["overall_check"]:
                    self.assertLessEqual(o["mentions"], 6)

    # ── 조건 민감도 지수 · 맞대결 (lab_metrics.py) ──
    def test_sensitivity_metrics(self):
        n_scored = 0
        for t in self.data["topics"]:
            for c in t["conditions"]:
                m = L.condition_metrics(c)
                self.assertGreaterEqual(m["score"], 0)
                self.assertLessEqual(m["score"], 100)
                self.assertIn(m["tier"], ("폭풍", "갈림", "흔들림", "잔잔함"))
                self.assertEqual(m["tier"], L.tier_of(m["score"]))
                self.assertLessEqual(m["consensus_votes"], 6)
                self.assertLessEqual(m["distinct_top"], 6)
                self.assertEqual(m["overall1_vanish"], m["overall1_mentions"] == 0)
                self.assertEqual(len(m["model_top"]), m["n_voters"])
                n_scored += 1
        self.assertEqual(n_scored, self.data["meta"]["stats"]["conditions"])
        # 알려진 예: 와인 ‘부모님 선물’ = 67점 (갈림) — lab 페이지의 계산 예와 같은 값
        wine = next(t for t in self.data["topics"] if t["key"] == "products-food-wine")
        gift = next(c for c in wine["conditions"] if c["slug"] == "food-wine-best-wine-gift")
        gm = L.condition_metrics(gift)
        self.assertEqual((gm["score"], gm["tier"]), (67, "갈림"))
        self.assertEqual(gm["consensus_votes"], 1)
        self.assertEqual(gm["distinct_top"], 6)

    def test_ab_diff(self):
        wine = next(t for t in self.data["topics"] if t["key"] == "products-food-wine")
        a = next(c for c in wine["conditions"] if c["label"] == "부모님 선물")
        b = next(c for c in wine["conditions"] if c["label"] == "편의점에서")
        d = L.ab_diff(a, b, self.panel_order)
        self.assertEqual(d["n_compared"], 6)
        self.assertEqual(d["flips"], 6)          # 와인 부모님 선물 vs 편의점: 6곳 모두 1위가 바뀜
        self.assertEqual(d["same"], 0)
        self.assertEqual(len(d["common"]), 0)
        self.assertEqual(d["flips"] + d["same"], d["n_compared"])
        # 모든 쌍에서 계산이 성립
        n_pairs = 0
        for t in self.data["topics"]:
            for x, y in combinations(t["conditions"], 2):
                dd = L.ab_diff(x, y, self.panel_order)
                self.assertEqual(dd["n_compared"], len(dd["rows"]))
                self.assertEqual(dd["flips"] + dd["same"], dd["n_compared"])
                self.assertEqual(len(dd["common"]) + len(dd["only_a"]), len(x["candidates"]))
                self.assertEqual(len(dd["common"]) + len(dd["only_b"]), len(y["candidates"]))
                n_pairs += 1
        expected = sum(len(t["conditions"]) * (len(t["conditions"]) - 1) // 2 for t in self.data["topics"])
        self.assertEqual(n_pairs, expected)

    def test_no_api_key_in_repo(self):
        pat = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p.suffix in EXCLUDE_FILE_SUFFIXES:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(pat.search(text), f"API 키 형태 문자열이 있습니다: {p}")

    # ── 정적 페이지 ──
    def test_static_pages_exist_with_content(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("AI에게는 조건을 말해야 합니다", home)          # 첫 HTML에 실제 내용
        self.assertIn("조건 민감도 지수", home)
        self.assertIn("내 조건 처방전 만들기", home)
        self.assertIn("조건 처방전 · 와인", home)
        self.assertIn("출처: GenRank.com", home)
        self.assertIn('property="og:image"', home)
        self.assertIn('rel="canonical"', home)
        self.assertNotIn("불러오는 중", home)
        self.assertRegex(home, r"https://www\.genrank\.com/ko-kr/e/")
        self.assertIn("https://www.genrank.com/ko-kr/q/", home)

        for t in self.data["topics"]:
            p = ROOT / "t" / t["key"] / "index.html"
            self.assertTrue(p.exists(), p)
            html = p.read_text(encoding="utf-8")
            self.assertIn(t["name"], html)
            self.assertIn(t["overall"][0]["name"], html)
            self.assertIn("https://www.genrank.com/ko-kr/c/" + t["key"], html)
            self.assertIn("조건 민감도 기록", html)
            self.assertIn("조건 A vs B 맞대결", html)

            for c in t["conditions"]:
                cp = ROOT / "c" / c["slug"] / "index.html"
                self.assertTrue(cp.exists(), cp)
                ch = cp.read_text(encoding="utf-8")
                self.assertIn(htmlmod.escape(c["text"], quote=True), ch)
                self.assertIn(htmlmod.escape(c["candidates"][0]["name"], quote=True), ch)
                self.assertIn(f"https://www.genrank.com/ko-kr/q/{c['slug']}", ch)   # 질문 페이지 링크
                self.assertIn("https://www.genrank.com/ko-kr/c/" + t["key"], ch)      # 카테고리 링크
                self.assertRegex(ch, r"https://www\.genrank\.com/ko-kr/e/")           # 브랜드 링크
                self.assertIn(c["week_start"], ch)
                self.assertIn("조건 민감도 관찰 시트", ch)
                self.assertIn("6곳 AI는 각각 무엇을 1위로 꼽았나", ch)

        notes = (ROOT / "notes" / "index.html").read_text(encoding="utf-8")
        self.assertIn("내 조건 노트", notes)

    def test_lab_and_ab_pages(self):
        lab = (ROOT / "lab" / "index.html").read_text(encoding="utf-8")
        for needle in ("조건 민감도 실험실", "조건 A vs 조건 B 맞대결", "빈 결과 안내",
                       "아직 6곳 AI에게 물어본 조건이 없습니다", "0.50 ×", "실험 일정에 넣기",
                       "실험실 전체 보기", "출처: GenRank.com"):
            self.assertIn(needle, lab)
        self.assertIn('id="abTopic"', lab)
        self.assertIn("data-lab-widget", lab)

        n_ab = 0
        for t in self.data["topics"]:
            for a, b in combinations(t["conditions"], 2):
                p = ROOT / "ab" / t["key"] / f"{a['slug']}--vs--{b['slug']}" / "index.html"
                self.assertTrue(p.exists(), p)
                h = p.read_text(encoding="utf-8")
                self.assertIn(htmlmod.escape(a["label"], quote=True), h)
                self.assertIn(htmlmod.escape(b["label"], quote=True), h)
                self.assertIn("곳의 1위가 바뀐다", h)
                self.assertIn("함께 오른 후보", h)
                self.assertIn(f"https://www.genrank.com/ko-kr/q/{a['slug']}", h)
                n_ab += 1
        self.assertEqual(n_ab, sum(len(t["conditions"]) * (len(t["conditions"]) - 1) // 2 for t in self.data["topics"]))

    def test_sitemap_robots(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        n = sum(len(t["conditions"]) for t in self.data["topics"])
        n_ab = sum(len(t["conditions"]) * (len(t["conditions"]) - 1) // 2 for t in self.data["topics"])
        self.assertEqual(sm.count("<loc>"), 1 + 3 + len(self.data["topics"]) + n + n_ab)  # 홈·lab·노트·how + 주제 + 조건 + 맞대결
        self.assertIn("/conditionmun/lab/", sm)
        self.assertIn("--vs--", sm)
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertNotIn("Disallow: /", robots)
        self.assertTrue((ROOT / "assets" / "og.png").exists())

    def test_js_behaviour(self):
        js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", js)   # 브라우저에서 API를 직접 부르지 않는다
        self.assertIn("localStorage", js)
        self.assertIn("navigator.clipboard", js)
        self.assertIn("data-copy-q", js)
        lab = (ROOT / "assets" / "lab.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", lab)
        self.assertIn("아직 6곳 AI에게 물어본 조건이 없습니다", lab)   # 빈 결과 안내
        self.assertIn("두 조건이 같습니다", (ROOT / "lab" / "index.html").read_text(encoding="utf-8"))
        self.assertIn("data-lab-empty", lab)
        self.assertIn("BEGIN:VCALENDAR", lab)                         # .ics 일정
        self.assertIn("data-ics", lab)
        self.assertIn("abDiff", lab)
        self.assertIn("renderReport", lab)
        ci = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "assets" / "conditions.js").exists())
        cjs = (ROOT / "assets" / "conditions.js").read_text(encoding="utf-8")
        self.assertIn("CM_CONDITIONS", cjs)
        ljs = (ROOT / "assets" / "lab_data.js").read_text(encoding="utf-8")
        self.assertIn("CM_LAB", ljs)
        self.assertIn("\"tiers\"", ljs)
        self.assertGreater(len(ci["topics"]), 0)

    def test_ics_example(self):
        ics = (ROOT / "assets" / "example-experiment.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertIn("BEGIN:VEVENT", ics)
        self.assertIn("조건문 실험", ics)
        self.assertIn("DTSTART:", ics)

    def test_how_page_and_error_ui(self):
        how = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", how)      # API 호출 코드가 화면에도 그대로
        self.assertIn("Authorization", how)
        self.assertIn("snapshot.py", how)
        self.assertIn("lab_metrics.py", how)
        self.assertIn("0.50", how)
        self.assertIn("weekly-refresh.sh", how)
        self.assertIn("빈 결과", how)
        self.assertTrue((ROOT / "404.html").exists())
        self.assertIn("없는 주소", (ROOT / "404.html").read_text(encoding="utf-8"))
        js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertIn("AbortController", js)
        self.assertIn("liveCheck", js)
        snap = (ROOT / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", snap)
        self.assertIn('"Authorization": "Bearer " + key', snap)
        self.assertIn("GENRANK_API_KEY", snap)
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="liveCheck"', home)
        self.assertIn("how/", home)

    def test_workflow_exists(self):
        for rel in ("scripts/weekly-snapshot.workflow.yml", "docs/ci/weekly-snapshot.yml"):
            wf = ROOT / rel
            self.assertTrue(wf.exists(), wf)
            text = wf.read_text(encoding="utf-8")
            self.assertIn("schedule", text)
            self.assertIn("cron", text)
            self.assertIn("snapshot.py", text)
            self.assertIn("build_site.py", text)
        sh = ROOT / "weekly-refresh.sh"
        self.assertTrue(sh.exists())
        text = sh.read_text(encoding="utf-8")
        self.assertIn("snapshot.py", text)
        self.assertIn("build_site.py", text)
        self.assertIn("GENRANK_API_KEY", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
