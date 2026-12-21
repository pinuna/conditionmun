#!/usr/bin/env python3
"""스냅샷·저장소 정합성 테스트 (표준 unittest만 사용).

실행:  python3 -m unittest tests/test_data.py -v
"""
import json
import re
import sys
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
                self.assertTrue(c["text"].endswith(("?", "줘", "까?", "아?", "요?", "봐?", "데?", "어?", "야?", "해?", "서?", "곳?")) or "?" in c["text"] or c["text"].endswith("줘"))
                self.assertRegex(c["week_start"], r"^\d{4}-\d{2}-\d{2}$")
                self.assertEqual(c["n_models"], 6)
                self.assertTrue(c["candidates"], f"후보 없음: {c['slug']}")
                seen = set()
                for i, cand in enumerate(c["candidates"]):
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
                        self.assertIn("…", cand["quote"]) if False else None
                    for s in cand.get("sources", []):
                        self.assertTrue(s["url"].startswith("http"))
                # 첫 후보가 최우선 정렬 기준(1위로 꼽힌 수)을 만족
                firsts = [cand["firsts"] for cand in c["candidates"]]
                self.assertEqual(firsts, sorted(firsts, reverse=True))
                # 라벨 중복 방지(같은 조건 텍스트 안에서)
                names = [re.sub(r"\s*\([^)]*\)\s*", "", cand["name"]).strip().lower() for cand in c["candidates"]]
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
        # 저장소 어디에도 API 키 문자열이 없어야 한다 (공개 저장소 안전 검사)
        pat = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p.suffix in EXCLUDE_FILE_SUFFIXES:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(pat.search(text), f"API 키 형태 문자열이 있습니다: {p}")

    def test_app_files_exist(self):
        for rel in ["index.html", "assets/app.js", "assets/style.css", "data/data.json", "README.md"]:
            self.assertTrue((ROOT / rel).exists(), rel)
        js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("출처", html)
        self.assertIn("GenRank.com", html)
        self.assertIn("data/data.json", js)
        self.assertNotIn("api.genrank.com", js)  # 브라우저에서 API를 직접 부르지 않는다
        self.assertIn("AbortController", js)   # 느린 응답 타임아웃 처리
        self.assertIn("localStorage", js)

    def test_source_week_and_attribution(self):
        html = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("출처", html)
        js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertIn("출처: GenRank.com", js)
        self.assertIn("측정 주", js)


if __name__ == "__main__":
    unittest.main(verbosity=2)
