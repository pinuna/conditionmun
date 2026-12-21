#!/usr/bin/env python3
"""스냅샷·정적 페이지·저장소 정합성 테스트 (표준 unittest만 사용).

실행:  python3 -m unittest tests/test_data.py -v
"""
import html as htmlmod
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "data.json"
CONFIG = ROOT / "scripts" / "config.json"
EXCLUDE_FILE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".mp4", ".pdf", ".gz", ".zip"}


class SnapshotTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA.read_text(encoding="utf-8"))
        cls.config = json.loads(CONFIG.read_text(encoding="utf-8"))
        cls.topic_keys = [t["key"] for t in cls.config["topics"]]
        cls.exclude_names = set(cls.config.get("exclude_names", []))
        cls.panel = {m["short"] for m in cls.config["panel"]}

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
        self.assertIn("출처: GenRank.com", home)
        self.assertIn('property="og:image"', home)
        self.assertIn('rel="canonical"', home)
        self.assertNotIn("불러오는 중", home)

        for t in self.data["topics"]:
            p = ROOT / "t" / t["key"] / "index.html"
            self.assertTrue(p.exists(), p)
            html = p.read_text(encoding="utf-8")
            self.assertIn(t["name"], html)
            self.assertIn(t["overall"][0]["name"], html)
            self.assertIn("https://www.genrank.com/ko-kr/c/" + t["key"], html)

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

        notes = (ROOT / "notes" / "index.html").read_text(encoding="utf-8")
        self.assertIn("내 조건 노트", notes)

    def test_sitemap_robots(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        n = sum(len(t["conditions"]) for t in self.data["topics"])
        self.assertEqual(sm.count("<loc>"), 1 + 2 + len(self.data["topics"]) + n)  # 홈·노트·how + 주제 + 조건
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
        ci = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "assets" / "conditions.js").exists())
        cjs = (ROOT / "assets" / "conditions.js").read_text(encoding="utf-8")
        self.assertIn("CM_CONDITIONS", cjs)
        self.assertGreater(len(ci["topics"]), 0)

    def test_how_page_and_error_ui(self):
        how = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", how)      # API 호출 코드가 화면에도 그대로
        self.assertIn("Authorization", how)
        self.assertIn("snapshot.py", how)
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
        wf = ROOT / "scripts" / "weekly-snapshot.workflow.yml"
        self.assertTrue(wf.exists())
        text = wf.read_text(encoding="utf-8")
        self.assertIn("schedule", text)
        self.assertIn("snapshot.py", text)
        self.assertIn("build_site.py", text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
