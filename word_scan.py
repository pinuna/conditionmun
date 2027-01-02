#!/usr/bin/env python3
"""GenRank.com 응답 원문(response_text)에서 ‘예약표’ 실험에 쓰는 낱말을 센다.

- 한 답변(1편)에 그 낱말이 한 번이라도 나왔는가를 센다.
- 숙소 질문 8개 × AI 6곳 × 4주 = 192편이 대상이다.
- 결과: data/words.json
  · chips        화면의 낱말 단추 7개 (예약 · 요금 · 주말 · 성수기 · 취소 · 환불 · 위약금)
  · phrases      구절 단위 (‘예약 전’ 82편 / ‘취소 전’ 0편 …)
  · questions    질문별 24편(모델 6 × 주 4)의 낱말 포함 여부와 개수
  · accom        192편 전체 개수

이미 받아 둔 원시 응답(raw)만 있을 때:

    python3 word_scan.py --raw ../raw --config scripts/config.json --cancel data/cancel.json --out data/words.json

snapshot.py 가 새 측정 주를 받을 때 build_words()를 불러 data/words.json 을 함께 갱신한다.
"""
from __future__ import annotations

import argparse
import glob
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))

# 화면의 낱말 단추 — AI가 말하는 말 4개(예약·요금·주말·성수기)와 말하지 않는 말 3개(취소·환불·위약금)
CHIPS = ["예약", "요금", "주말", "성수기", "취소", "환불", "위약금"]
# 구절 — ‘예약 전에 확인하세요’와 ‘취소 전에 확인하세요’를 견준다
PHRASES = ["예약 전", "취소 전", "환불 전", "예약 시", "취소 시", "마감", "1박",
           "가격", "수영장", "조식", "노쇼", "환불 불가", "취소 수수료", "당일 취소"]


def _md(week: str) -> str:
    """2026-11-29 → 11/29"""
    return f"{int(week[5:7])}/{int(week[8:10])}"


def build_words(weeks: list[str], items_by_week: dict[str, dict], panel_ids: set[str],
                        short_by_id: dict[str, str], topic_of: dict[str, str], panel_shorts: list[str],
                        slug_order: list[str], week_start: str | None = None) -> dict:
    """숙소 질문 slug_order 순서로 질문별 24편(모델 6 × 주 4)의 낱말 포함 여부를 센다."""
    questions: dict[str, dict] = {}
    accom_counts = {w: 0 for w in CHIPS}
    phrase_counts = {p: 0 for p in PHRASES}
    n_answers = 0

    for slug in slug_order:
        text = ""
        answers = []
        counts = {w: 0 for w in CHIPS}
        for wk in weeks:
            item = (items_by_week.get(wk) or {}).get(slug) or {}
            if item.get("question", {}).get("text"):
                text = item["question"]["text"]
        # 모델 순서: panel_shorts 순서대로 short_by_id 의 역순 표를 만든다
        short_to_id = {}
        for mid, sh in short_by_id.items():
            short_to_id.setdefault(sh, mid)
        for sh in panel_shorts:
            mid = short_to_id.get(sh)
            if not mid:
                continue
            for wk in weeks:
                item = (items_by_week.get(wk) or {}).get(slug) or {}
                resp = next((r for r in item.get("responses", []) if r.get("model_id") == mid), None)
                if resp is None:
                    continue
                t = resp.get("response_text") or ""
                has = [w for w in CHIPS if w in t]
                for w in has:
                    counts[w] += 1
                for p in PHRASES:
                    if p in t:
                        phrase_counts[p] += 1
                n_answers += 1
                answers.append({"m": sh, "w": _md(wk), "has": has})
        for w in CHIPS:
            accom_counts[w] += counts[w]
        questions[slug] = {"text": text, "n": len(answers), "counts": counts, "answers": answers}

    return {
        "generated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "week_start": week_start or (weeks[-1] if weeks else None),
        "weeks": weeks,
        "panel": panel_shorts,
        "chips": CHIPS,
        "phrases": phrase_counts,
        "n_answers": n_answers,
        "accom": {"counts": accom_counts},
        "questions": questions,
        "note": "응답 원문(response_text)에 낱말이 나온 답변 수를 센 것입니다. 센 것은 취소표이며 GenRank.com의 발표가 아닙니다.",
    }


def load_raw(raw_dir: Path, weeks: list[str]) -> dict[str, dict]:
    """--raw 폴더에서 주별 질문 결과를 읽는다 (cancel_scan.load_raw 와 같은 모양)."""
    out: dict[str, dict] = {}
    for wk in weeks:
        wdir = raw_dir / "results_by_week" / wk
        items = {}
        if wdir.is_dir():
            for f in sorted(glob.glob(str(wdir / "*.json"))):
                d = json.loads(Path(f).read_text(encoding="utf-8"))
                slug = (d.get("question") or {}).get("slug")
                if slug:
                    items[slug] = d
        out[wk] = items
    latest = raw_dir / "questions_results.json"
    if latest.exists() and weeks:
        d = json.loads(latest.read_text(encoding="utf-8"))
        out[weeks[-1]] = d
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(ROOT.parent / "raw"))
    ap.add_argument("--config", default=str(ROOT / "scripts" / "config.json"))
    ap.add_argument("--cancel", default=str(ROOT / "data" / "cancel.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "words.json"))
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    panel_ids = {m["id"] for m in cfg["panel"]}
    short_by_id = {m["id"]: m["short"] for m in cfg["panel"]}
    panel_shorts = [m["short"] for m in cfg["panel"]]
    topic_of = {slug: t["key"] for t in cfg["topics"] for slug in t["conditions"]}
    acc_topic = next(t for t in cfg["topics"] if t["key"] == "places-accommodations")
    slug_order = list(acc_topic["conditions"])
    cancel = json.loads(Path(a.cancel).read_text(encoding="utf-8"))
    weeks = cancel.get("weeks") or sorted(p.name for p in (Path(a.raw) / "results_by_week").glob("*"))
    items = load_raw(Path(a.raw), weeks)
    data = build_words(weeks, items, panel_ids, short_by_id, topic_of, panel_shorts, slug_order,
                       week_start=cancel.get("week_start") or weeks[-1])
    out = Path(a.out)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("저장:", out, f"({out.stat().st_size / 1024:.0f} KB)")
    print("답 192편 낱말:", data["accom"]["counts"])
    print("구절:", {k: data["phrases"][k] for k in ("예약 전", "취소 전")})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
