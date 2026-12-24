#!/usr/bin/env python3
"""GenRank.com 응답 원문(response_text)에서 '취소·환불·위약금·노쇼'를 센다.

- snapshot.py 가 매주 새 측정 주를 받을 때 이 모듈의 scan_responses()를 불러
  data/cancel.json 을 함께 갱신한다.
- 이미 받아 둔 원시 응답(raw)만 있을 때는 아래처럼 다시 만들 수 있다.

    python3 cancel_scan.py --raw ../raw --config scripts/config.json --out data/cancel.json

세는 단위는 '답변 1편에 그 낱말이 한 번이라도 나왔는가'이다. 센 것은 이 서비스
(취소 마감)가 한 것이며 GenRank.com의 발표가 아니다.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))

# 찾는 낱말 — 화면에는 이 네 낱말만 쓴다
TERMS = {"cancel": "취소", "refund": "환불", "penalty": "위약금", "noshow": "노쇼"}
# 대조용 낱말(취소·환불과 견주어 보여 주는 값) — core·any 계산에는 넣지 않는다
EXTRA_TERMS = {"reserve": "예약", "pool": "수영장", "breakfast": "조식", "price": "요금"}
TERM_KEYS = list(TERMS)
_TERM_RE = re.compile("|".join(TERMS.values()))
_AMOUNT_RE = re.compile(r"\d+\s*%|\d[\d,]*\s*원")


def scan_responses(responses: list[dict], short_by_id: dict[str, str]) -> dict:
    """한 질문·한 측정 주의 응답 배열 → 낱말별 언급 답 수 + 근거 조각."""
    out = {"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0}
    for k in EXTRA_TERMS:
        out[k] = 0
    evidence = []
    for r in responses:
        text = r.get("response_text") or ""
        out["n_answers"] += 1
        for k, word in EXTRA_TERMS.items():
            if word in text:
                out[k] += 1
        hits = [word for word in TERMS.values() if word in text]
        if not hits:
            continue
        out["any"] += 1
        for key, word in TERMS.items():
            if word in text:
                out[key] += 1
        if any(w in text for w in ("취소", "환불", "위약금")):
            out["core"] += 1
        m = _TERM_RE.search(text)
        start = max(0, m.start() - 45)
        end = min(len(text), m.end() + 55)
        snippet = re.sub(r"\s+", " ", text[start:end]).strip()
        around = text[max(0, m.start() - 40): m.end() + 40]
        evidence.append({
            "model": short_by_id.get(r.get("model_id"), r.get("model_id") or ""),
            "terms": hits,
            "snippet": snippet[:140],
            "has_amount": bool(_AMOUNT_RE.search(around)),
        })
    out["evidence"] = evidence
    return out


def _empty_counts() -> dict:
    return {"n_answers": 0, "cancel": 0, "refund": 0, "penalty": 0, "noshow": 0, "core": 0, "any": 0,
            **{k: 0 for k in EXTRA_TERMS}}


def build_cancel(weeks: list[str], items_by_week: dict[str, dict], panel_ids: set[str],
                 short_by_id: dict[str, str], topic_of: dict[str, str], panel_shorts: list[str],
                 week_start: str | None = None, methodology_version: str | None = None) -> dict:
    """주별 질문 결과(API 응답 item)에서 취소·환불 언급을 센다.

    items_by_week: {week: {slug: item}} — item 은 /questions/{slug}/results 응답 한 건.
    panel_ids: 지금 패널 6곳의 model_id (11-29 처럼 8곳이던 주도 6곳만 센다).
    """
    questions: dict[str, dict] = {}
    by_week: dict[str, dict] = {}
    topic_totals: dict[str, dict[str, dict]] = {}
    totals = _empty_counts()

    for wk in weeks:
        wk_total = _empty_counts()
        wk_topics: dict[str, dict] = {}
        for slug, item in (items_by_week.get(wk) or {}).items():
            responses = [r for r in item.get("responses", []) if r.get("model_id") in panel_ids]
            if not responses:
                continue
            scan = scan_responses(responses, short_by_id)
            tkey = topic_of.get(slug, "")
            q = questions.setdefault(slug, {
                "topic": tkey,
                "text": (item.get("question") or {}).get("text", ""),
                "by_week": {}, "evidence": [],
            })
            q["by_week"][wk] = {k: scan[k] for k in _empty_counts()}
            for ev in scan["evidence"]:
                q["evidence"].append({"week": wk, **ev})
            for k in _empty_counts():
                wk_total[k] += scan[k]
                if k != "n_answers":
                    pass
            tt = wk_topics.setdefault(tkey, _empty_counts())
            for k in _empty_counts():
                tt[k] += scan[k]
            tt_any = topic_totals.setdefault(tkey, {})
            tt_any[wk] = {k: tt[k] for k in _empty_counts()}
        by_week[wk] = {**wk_total, "topics": wk_topics}
        for k in _empty_counts():
            totals[k] += wk_total[k]

    accom = {s: q for s, q in questions.items() if q["topic"] == "places-accommodations"}
    accom_weeks = {}
    for wk in weeks:
        a = _empty_counts()
        for q in accom.values():
            c = q["by_week"].get(wk) or {}
            for k in _empty_counts():
                a[k] += c.get(k, 0)
        accom_weeks[wk] = a
    accom_total = _empty_counts()
    for wk in weeks:
        for k in _empty_counts():
            accom_total[k] += accom_weeks[wk][k]

    return {
        "generated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "week_start": week_start or (weeks[-1] if weeks else None),
        "methodology_version": methodology_version,
        "panel": panel_shorts,
        "terms": TERMS,
        "weeks": weeks,
        "by_week": by_week,
        "questions": questions,
        "accom": {
            "topic": "places-accommodations",
            "slugs": sorted(accom),
            "by_week": accom_weeks,
            "total": accom_total,
        },
        "totals": totals,
        "note": "응답 원문(response_text)에 낱말이 나온 답변 수를 센 것입니다. 센 것은 취소 마감이며 GenRank.com의 발표가 아닙니다.",
    }


def load_raw(raw_dir: Path, weeks: list[str]) -> dict[str, dict]:
    """--raw 폴더에서 주별 질문 결과를 읽는다.

    raw_dir/questions_results.json                 → 마지막 주(또는 가장 최근 파일)
    raw_dir/results_by_week/{week}/*.json          → 지난 주들
    """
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
    ap.add_argument("--history", default=str(ROOT / "data" / "history.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "cancel.json"))
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text(encoding="utf-8"))
    panel_ids = {m["id"] for m in cfg["panel"]}
    short_by_id = {m["id"]: m["short"] for m in cfg["panel"]}
    panel_shorts = [m["short"] for m in cfg["panel"]]
    topic_of = {slug: t["key"] for t in cfg["topics"] for slug in t["conditions"]}
    hist = json.loads(Path(a.history).read_text(encoding="utf-8"))
    weeks = hist.get("weeks") or sorted(p.name for p in (Path(a.raw) / "results_by_week").glob("*"))
    items = load_raw(Path(a.raw), weeks)
    data = build_cancel(weeks, items, panel_ids, short_by_id, topic_of, panel_shorts,
                        week_start=hist.get("week_start") or weeks[-1])
    out = Path(a.out)
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("저장:", out, f"({out.stat().st_size / 1024:.0f} KB)")
    print("전체:", data["totals"])
    print("숙소:", data["accom"]["total"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
