#!/usr/bin/env python3
"""스냅샷·정적 페이지·3일 실험 키트·민감도/인용 계산·저장소 정합성 테스트 (표준 unittest만 사용).

실행:  python3 -m unittest tests/test_data.py -v
"""
import html as htmlmod
import json
import re
import sys
import unittest
from collections import Counter
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "data.json"
CONFIG = ROOT / "scripts" / "config.json"
EXCLUDE_FILE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".ico", ".mp4", ".pdf", ".gz", ".zip"}

sys.path.insert(0, str(ROOT))
import lab_metrics as L  # noqa: E402
import build_site as B  # noqa: E402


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
                        self.assertTrue(s["domain"])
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

    # ── 인용 출처(citations) 파생 지표 ──
    def test_citations(self):
        dom_all = Counter()
        n_with = 0
        n_cands = 0
        for t in self.data["topics"]:
            for c in t["conditions"]:
                for cd in c["candidates"]:
                    n_cands += 1
                    if cd.get("sources"):
                        n_with += 1
                        for s in cd["sources"]:
                            dom_all[s["domain"]] += 1
        self.assertGreater(n_with, n_cands * 0.8)       # 대부분의 후보가 인용 출처를 단다
        self.assertGreater(len(dom_all), 50)             # 여러 도메인에 흩어져 있다
        self.assertGreaterEqual(dom_all.most_common(1)[0][1], 10)
        # 조건 화면·홈에 인용 출처 지표가 계산되어 표시된다
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn("개 도메인", home)
        self.assertIn("가장 많이 인용된 곳은", home)
        some = next(t for t in self.data["topics"] if t["key"] == "products-food-wine")["conditions"][0]
        ch = (ROOT / "c" / some["slug"] / "index.html").read_text(encoding="utf-8")
        self.assertIn("인용 출처", ch)
        self.assertIn("개 도메인", ch)
        self.assertIn("citations", ch)

    # ── 조건 민감도 지수 · 비교 노트 (lab_metrics.py) ──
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
        self.assertEqual(d["flips"], 6)
        self.assertEqual(d["same"], 0)
        self.assertEqual(len(d["common"]), 0)
        self.assertEqual(d["flips"] + d["same"], d["n_compared"])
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

    # ── 3일 실험 키트 계산 (build_site.kit_questions / pick_alt) ──
    def test_kit_questions(self):
        wine = B.TOPIC_BY_KEY["products-food-wine"]
        gift = next(c for c in wine["conditions"] if c["label"] == "부모님 선물")
        pair = next(c for c in wine["conditions"] if c["label"] == "스테이크 페어링")
        q1, q2, q3, alt = B.kit_questions(wine, [gift, pair])
        self.assertEqual(q1, "와인 추천해 줘")                              # Day 1: 그냥 물어보기
        self.assertIn("조건에 맞는 와인 추천해 줘", q2)                     # Day 2: 조건 붙여 묻기
        self.assertIn("부모님 선물", q2)
        self.assertEqual(alt["label"], "편의점에서")                        # Day 3: 1위가 가장 크게 바뀌는 조건
        self.assertEqual(q3, alt["text"])
        # 조건 1개만 고르면 Day 2 질문은 GenRank가 실제로 물은 질문 원문 그대로
        q1, q2, q3, alt = B.kit_questions(wine, [gift])
        self.assertEqual(q2, gift["text"])
        d = L.ab_diff(gift, alt, self.panel_order)
        self.assertEqual(d["flips"], 6)
        # 모든 주제에서 키트 계산이 성립
        for t in self.data["topics"]:
            sel = B.preset_conditions(t, 0)
            q1, q2, q3, alt = B.kit_questions(t, sel)
            self.assertTrue(q1 and q2 and q3)
            self.assertNotEqual(sel[0]["slug"], alt["slug"])

    def test_no_api_key_in_repo(self):
        pat = re.compile(r"grk_[A-Za-z0-9]{8,}")
        for p in ROOT.rglob("*"):
            if not p.is_file() or ".git" in p.parts or p.suffix in EXCLUDE_FILE_SUFFIXES:
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            self.assertIsNone(pat.search(text), f"API 키 형태 문자열이 있습니다: {p}")

    # ── 정적 홈 ──
    def test_home_v7(self):
        home = (ROOT / "index.html").read_text(encoding="utf-8")
        for needle in ("결정 전 3일", "내 3일 실험 키트 만들기", "결정 전 3일 실험 키트",
                       "Day 1", "Day 2", "Day 3", "그냥 물어보기", "조건 붙여 묻기", "조건 하나 바꿔 묻기",
                       "참고 증거", "GenRank.com 질문 페이지 ↗", "내 조건 결정 카드",
                       "이번 주 GenRank.com 데이터에서 찾은 사실", "출처: GenRank.com",
                       "data-kit-widget", "data-kit-ics", "data-kit-card", "data-kit-share",
                       "data-kit-match", "자동 대조", "day-strip", "매일 저녁 8시",
                       "측정되지 않은 조건을 입력하면 이렇게 안내합니다", "비건 와인",
                       "이 화면의 값은 GenRank.com API v2"):
            self.assertIn(needle, home, needle)
        self.assertIn('property="og:image"', home)
        self.assertIn('rel="canonical"', home)
        self.assertIn('type="application/ld+json"', home)
        self.assertNotIn("불러오는 중", home)
        self.assertRegex(home, r"https://www\.genrank\.com/ko-kr/e/")
        self.assertIn("https://www.genrank.com/ko-kr/q/", home)
        self.assertIn("https://www.genrank.com/ko-kr/c/products-food-wine", home)
        # 첫 화면·히어로·홈에는 비교 중심 어휘(민감도 지수·맞대결·합의·불일치)를 두지 않는다
        hero_end = home.find("id=\"kit\"")
        hero = home[:hero_end] if hero_end > 0 else home[:3000]
        for word in ("민감도", "맞대결", "합의", "불일치"):
            self.assertNotIn(word, hero, f"히어로에 금지 어휘: {word}")
        self.assertNotIn("맞대결", home)
        self.assertNotIn("민감도", home)

    def test_kit_pages(self):
        kit = (ROOT / "kit" / "index.html").read_text(encoding="utf-8")
        for needle in ("3일 실험 키트", "비건 와인", "아직 6곳 AI에게 물어본 조건이 없습니다",
                       "example-kit.ics", "data-kit-widget", "조건을 하나 이상 골라 주세요",
                       "3일 일정 캘린더에 넣기 (.ics)", "내 조건 결정 카드"):
            self.assertIn(needle, kit, needle)
        for t in self.data["topics"]:
            p = ROOT / "kit" / t["key"] / "index.html"
            self.assertTrue(p.exists(), p)
            h = p.read_text(encoding="utf-8")
            self.assertIn(t["name"], h)
            for needle in ("Day 1", "Day 2", "Day 3", "그냥 물어보기", "조건 붙여 묻기", "조건 하나 바꿔 묻기",
                           "참고 증거", "GenRank.com 질문 페이지 ↗", t["url"]):
                self.assertIn(needle, h, f"{t['key']}: {needle}")

    def test_topic_pages(self):
        for t in self.data["topics"]:
            p = ROOT / "t" / t["key"] / "index.html"
            self.assertTrue(p.exists(), p)
            html = p.read_text(encoding="utf-8")
            self.assertIn(t["name"], html)
            self.assertIn(t["overall"][0]["name"], html)
            self.assertIn("https://www.genrank.com/ko-kr/c/" + t["key"], html)
            self.assertIn("조건 질문", html)
            self.assertIn("3일 실험 키트", html)
            self.assertIn("조건 하나를 바꿔 물은 기록", html)
            for c in t["conditions"][:3]:
                self.assertIn(htmlmod.escape(c["text"], quote=True), html)

    def test_condition_pages(self):
        for t in self.data["topics"]:
            for c in t["conditions"]:
                cp = ROOT / "c" / c["slug"] / "index.html"
                self.assertTrue(cp.exists(), cp)
                ch = cp.read_text(encoding="utf-8")
                self.assertIn(htmlmod.escape(c["text"], quote=True), ch)
                self.assertIn(htmlmod.escape(c["candidates"][0]["name"], quote=True), ch)
                self.assertIn(f"https://www.genrank.com/ko-kr/q/{c['slug']}", ch)
                self.assertIn("https://www.genrank.com/ko-kr/c/" + t["key"], ch)
                self.assertRegex(ch, r"https://www\.genrank\.com/ko-kr/e/")
                self.assertIn(c["week_start"], ch)
                self.assertIn("조건 민감도 관찰 시트", ch)
                self.assertIn("6곳 AI는 각각 무엇을 1위로 꼽았나", ch)
                self.assertIn("개 도메인", ch)                               # 인용 출처 파생 지표
                self.assertIn("citations", ch)
                self.assertIn("이 질문을 Day 2로 하는", ch)                   # 키트로 이어 가기
        self.assertIn("data-watch", ch)                                # v9: ☆ 찜 버튼

    def test_lab_and_ab_pages(self):
        lab = (ROOT / "lab" / "index.html").read_text(encoding="utf-8")
        for needle in ("증거 자료", "조건 민감도 실험실", "조건 A vs 조건 B 비교 노트", "빈 결과 안내",
                       "아직 6곳 AI에게 물어본 조건이 없습니다", "0.50 ×", "실험 일정에 넣기",
                       "예시 실험 일정", "출처: GenRank.com"):
            self.assertIn(needle, lab, needle)
        self.assertIn('id="abBox"', lab)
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

    def test_watch_page(self):
        w = (ROOT / "watch" / "index.html").read_text(encoding="utf-8")
        for needle in ("내 1위 찜", "data-watch-box", "watch-weekly.ics", "data-watch-ics",
                       "RRULE:FREQ=WEEKLY", "4주", "64%", "localStorage", "출처: GenRank.com"):
            self.assertIn(needle, w, needle)
        self.assertIn('rel="canonical"', w)
        self.assertIn('property="og:image"', w)

    def test_notes_page(self):
        notes = (ROOT / "notes" / "index.html").read_text(encoding="utf-8")
        self.assertIn("내 실험 일지", notes)
        self.assertIn('id="kitJournal"', notes)
        self.assertIn('id="notesRoot"', notes)

    def test_sitemap_robots(self):
        sm = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        n = sum(len(t["conditions"]) for t in self.data["topics"])
        n_ab = sum(len(t["conditions"]) * (len(t["conditions"]) - 1) // 2 for t in self.data["topics"])
        n_topics = len(self.data["topics"])
        expected = 1 + 1 + n_topics + 4 + n_topics + n + n_ab   # 홈·kit·kit/{주제}·(lab·notes·how·watch)·주제·조건·비교 노트
        self.assertEqual(sm.count("<loc>"), expected)
        self.assertIn("/conditionmun/watch/", sm)
        self.assertIn("/conditionmun/kit/", sm)
        self.assertIn("/conditionmun/kit/products-food-wine/", sm)
        self.assertIn("/conditionmun/lab/", sm)
        self.assertIn("--vs--", sm)
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Allow: /", robots)
        self.assertNotIn("Disallow: /", robots)
        self.assertTrue((ROOT / "assets" / "og.png").exists())
        for t in self.data["topics"]:
            self.assertTrue((ROOT / "assets" / f"og-{t['key']}.png").exists())

    def test_js_behaviour(self):
        js = (ROOT / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", js)   # 브라우저에서 API를 직접 부르지 않는다
        self.assertIn("localStorage", js)
        self.assertIn("navigator.clipboard", js)
        self.assertIn("data-copy-q", js)
        self.assertIn("AbortController", js)
        self.assertIn("liveCheck", js)
        lab = (ROOT / "assets" / "lab.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", lab)
        self.assertIn("아직 6곳 AI에게 물어본 조건이 없습니다", lab)
        self.assertIn("data-lab-empty", lab)
        self.assertIn("BEGIN:VCALENDAR", lab)
        self.assertIn("data-ics", lab)
        self.assertIn("abDiff", lab)
        self.assertIn("renderReport", lab)
        kit = (ROOT / "assets" / "kit.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", kit)
        self.assertIn("localStorage", kit)
        self.assertIn("conditionmun.kits.v1", kit)
        self.assertIn("BEGIN:VCALENDAR", kit)
        self.assertIn("VEVENT", kit)
        self.assertIn("아직 6곳 AI에게 물어본 조건이 없습니다", kit)   # 빈 결과 안내
        self.assertIn("조건을 하나 이상 골라 주세요", kit)
        self.assertIn("data-kit-ics", kit)
        self.assertIn("data-kit-card", kit)
        self.assertIn("data-kit-share", kit)
        self.assertIn("내 조건 결정 카드", kit)
        self.assertIn("renderKit", kit)
        self.assertIn("kitQuestions", kit)
        self.assertIn("drawKitCard", kit)
        self.assertIn("updateMatch", kit)
        self.assertIn("GenRank 6곳 후보와 겹침", kit)
        self.assertIn("GenRank 6곳 후보 밖의 답", kit)
        self.assertIn("data-kit-match", kit)
        self.assertIn("buildKitICS", kit)
        self.assertIn("renderJournal", kit)
        self.assertIn("data-kit-check", kit)
        self.assertIn("data-kit-answer", kit)
        self.assertIn("data-kit-choice", kit)
        ci = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
        self.assertTrue((ROOT / "assets" / "conditions.js").exists())
        self.assertIn("CM_CONDITIONS", (ROOT / "assets" / "conditions.js").read_text(encoding="utf-8"))
        self.assertIn("CM_LAB", (ROOT / "assets" / "lab_data.js").read_text(encoding="utf-8"))
        kd = (ROOT / "assets" / "kit_data.js").read_text(encoding="utf-8")
        self.assertIn("CM_KIT", kd)
        self.assertIn("quote", kd)
        self.assertIn("sources", kd)
        self.assertIn("overall1_mentions", kd)
        self.assertGreater(len(ci["topics"]), 0)
        # v9: 내 1위 찜 (4주 도장 줄 · 주간 확인 .ics) · 주간 기록 데이터
        wt = (ROOT / "assets" / "watch.js").read_text(encoding="utf-8")
        self.assertNotIn("api.genrank.com", wt)
        self.assertIn("conditionmun.watch.v2", wt)
        self.assertIn("BEGIN:VCALENDAR", wt)
        self.assertIn("RRULE:FREQ=WEEKLY", wt)
        self.assertIn("data-watch", wt)
        self.assertIn("localStorage", wt)
        self.assertIn("stampsOf", wt)
        self.assertIn("CM_WATCH", wt)
        wd = (ROOT / "assets" / "watch_data.js").read_text(encoding="utf-8")
        self.assertIn("CM_WATCH", wd)
        self.assertTrue((ROOT / "data" / "history.json").exists())
        hist = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))
        self.assertEqual(len(hist["weeks"]), 4)
        self.assertIn("top", hist)
        self.assertIn("weekly_stats", self.data["meta"])
        self.assertIn("response_stats", self.data["meta"])

    def test_ics_examples(self):
        ics = (ROOT / "assets" / "example-kit.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", ics)
        self.assertEqual(ics.count("BEGIN:VEVENT"), 3)          # Day 1 · Day 2 · Day 3 일정 3개
        self.assertEqual(ics.count("DTSTART:"), 3)
        self.assertIn("조건문 Day 1", ics)
        self.assertIn("조건문 Day 2", ics)
        self.assertIn("조건문 Day 3", ics)
        self.assertIn("GENRANK", ics.upper())
        self.assertIn("https://pinuna.github.io/conditionmun/kit/?topic=products-food-wine", ics)
        exp = (ROOT / "assets" / "example-experiment.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", exp)
        self.assertIn("BEGIN:VEVENT", exp)
        self.assertIn("조건문 실험", exp)
        self.assertIn("DTSTART:", exp)
        wk = (ROOT / "assets" / "watch-weekly.ics").read_text(encoding="utf-8")
        self.assertIn("BEGIN:VCALENDAR", wk)
        self.assertIn("RRULE:FREQ=WEEKLY;BYDAY=SU", wk)
        self.assertEqual(wk.count("BEGIN:VEVENT"), 1)
        self.assertIn("찜한 1위", wk)

    def test_how_page_and_error_ui(self):
        how = (ROOT / "how" / "index.html").read_text(encoding="utf-8")
        for needle in ("https://www.genrank.com/api/v2", "Authorization", "snapshot.py", "lab_metrics.py",
                       "0.50", "weekly-refresh.sh", "빈 결과", "pick_sources", "citations",
                       "questions/results", "rankings", "kit_questions", "kit.js", "data/weeks/",
                       "week_top1", "history.json", "results?week="):
            self.assertIn(needle, how, needle)
        self.assertTrue((ROOT / "404.html").exists())
        self.assertIn("없는 주소", (ROOT / "404.html").read_text(encoding="utf-8"))
        snap = (ROOT / "snapshot.py").read_text(encoding="utf-8")
        self.assertIn("https://www.genrank.com/api/v2", snap)
        self.assertIn('"Authorization": "Bearer " + key', snap)
        self.assertIn("GENRANK_API_KEY", snap)
        self.assertIn("pick_sources", snap)
        self.assertIn("citations", snap)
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

    def test_readme(self):
        rd = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in ("결정 전 3일", "3일 실험 키트", "Day 1", "Day 2", "Day 3", "pick_sources",
                       "citations", "questions/results", "rankings", "docs/", "snapshot.py",
                       "python3 -m unittest"):
            self.assertIn(needle, rd, needle)
        # README에 실제 화면 PNG가 저장소에 함께 있다
        shots = re.findall(r"docs/[A-Za-z0-9_.\-]+\.png", rd)
        self.assertGreaterEqual(len(set(shots)), 2)
        for s in set(shots):
            self.assertTrue((ROOT / s).exists(), s)


if __name__ == "__main__":
    unittest.main(verbosity=2)
