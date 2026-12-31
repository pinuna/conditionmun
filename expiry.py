#!/usr/bin/env python3
"""AI 추천 유통기한 — 4주 주간 1위 기록 → data/expiry.json

입력: data/history.json (주 × 질문 × AI별 1위 이름, GenRank.com API v2 응답)
      data/data.json   (이번 주 후보·인용문·인용 출처·질문 목록)
출력: data/expiry.json  (질문별 4주 1위 기록·연속 주 수·바뀐 AI 수 / 전체 통계)

실행: python3 expiry.py
"""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
KST = timezone(timedelta(hours=9))


def norm(s: str | None) -> str:
    """이름 비교용 — 괄호와 공백을 뺀 소문자."""
    return re.sub(r"\s+", "", re.sub(r"\(.*?\)", "", s or "")).lower()


def main() -> int:
    D = json.loads((ROOT / "data" / "data.json").read_text(encoding="utf-8"))
    H = json.loads((ROOT / "data" / "history.json").read_text(encoding="utf-8"))
    weeks = H["weeks"]
    panel = H["panel"]
    top = H["top"]
    cond = {c["slug"]: (t, c) for t in D["topics"] for c in t["conditions"]}

    # 전체 통계 — history.json 에서 직접 다시 센다
    adj_pairs = adj_same = adj_diff = 0
    complete4 = stable4 = 0
    by_model = {m: {"same": 0, "diff": 0} for m in panel}
    names_all = set()
    for slug in cond:
        for m in panel:
            vals = [top[w].get(slug, {}).get(m) for w in weeks]
            vals = [v for v in vals if v]
            names_all.update(vals)
            for a, b in zip(vals, vals[1:]):
                pass
            for i in range(1, len(weeks)):
                a = top[weeks[i - 1]].get(slug, {}).get(m)
                b = top[weeks[i]].get(slug, {}).get(m)
                if a and b:
                    adj_pairs += 1
                    if a == b:
                        adj_same += 1
                        by_model[m]["same"] += 1
                    else:
                        adj_diff += 1
                        by_model[m]["diff"] += 1
            seq = [top[w].get(slug, {}).get(m) for w in weeks]
            if all(seq):
                complete4 += 1
                if len(set(seq)) == 1:
                    stable4 += 1
    same_pct = round(adj_same / adj_pairs * 100, 1) if adj_pairs else 0
    stable_pct = round(stable4 / complete4 * 100, 1) if complete4 else 0
    for m in panel:
        s, d = by_model[m]["same"], by_model[m]["diff"]
        by_model[m]["change_pct"] = round(d / (s + d) * 100) if (s + d) else 0

    name_count = Counter()
    for w in weeks:
        for slug in cond:
            for m in panel:
                n = top[w].get(slug, {}).get(m)
                if n:
                    name_count[n] += 1

    questions = {}
    changed_last_q = 0
    all_changed_last = 0
    for slug, (t, c) in cond.items():
        cand = c["candidates"][0] if c["candidates"] else {"name": "", "slug": "", "firsts": 0, "mentions": 0}
        winners, votes, same_prev = [], [], []
        for i, w in enumerate(weeks):
            models = top[w].get(slug, {})
            if i == len(weeks) - 1:
                # 이번 주 1위 = data.json 후보 1순위 (firsts → mentions)
                nm = cand["name"]
                v = cand.get("firsts", 0)
            else:
                cnt = Counter(n for n in models.values() if n)
                if not cnt:
                    nm, v = "", 0
                else:
                    best = max(cnt.values())
                    tied = [n for n, k in cnt.items() if k == best]
                    pick = None
                    if cand["name"] in tied:
                        pick = cand["name"]
                    else:
                        # 패널 순서에서 먼저 나온 이름
                        for m in panel:
                            if models.get(m) in tied:
                                pick = models[m]
                                break
                    nm, v = pick or sorted(tied)[0], best
            winners.append(nm)
            votes.append(v)
            same_prev.append(bool(i > 0 and nm and winners[i - 1] and norm(nm) == norm(winners[i - 1])))
        streak = 1
        for i in range(len(weeks) - 2, -1, -1):
            if winners[i] and norm(winners[i]) == norm(winners[-1]):
                streak += 1
            else:
                break
        model_week = {}
        changed = 0
        for m in panel:
            a = top[weeks[-2]].get(slug, {}).get(m) if len(weeks) > 1 else None
            b = top[weeks[-1]].get(slug, {}).get(m)
            ch = bool(a and b and a != b)
            if ch:
                changed += 1
            model_week[m] = {"this": b, "prev": a, "changed": ch}
        if changed:
            changed_last_q += 1
        if changed == len(panel):
            all_changed_last += 1
        questions[slug] = {
            "text": c["text"],
            "label": c.get("label") or c["text"],
            "topic": t["key"],
            "topic_name": t["name"],
            "top": {"name": cand["name"], "slug": cand.get("slug") or "", "firsts": cand.get("firsts", 0),
                    "mentions": cand.get("mentions", 0)},
            "winners": winners,
            "votes": votes,
            "same_prev": same_prev,
            "streak": streak,
            "weeks_won": sum(1 for w in winners if w and norm(w) == norm(cand["name"])),
            "changed_models": changed,
            "model_week": model_week,
        }

    payload = {
        "generated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
        "week": D["meta"]["week_start"],
        "weeks": weeks,
        "panel": panel,
        "n_answers": sum(len(cond) * len(panel) for _ in [0]) * len(weeks),
        "n_this_week": sum(len(cond) * len(panel) for _ in [0]),
        "stats": {
            "n_questions": len(cond), "n_models": len(panel), "n_weeks": len(weeks),
            "distinct_names": len(names_all),
            "adj_pairs": adj_pairs, "adj_same": adj_same, "adj_diff": adj_diff,
            "same_pct": same_pct, "change_pct": round(100 - same_pct, 1),
            "complete4": complete4, "stable4": stable4, "stable_pct": stable_pct,
            "changed_questions_last": changed_last_q, "all_changed_last": all_changed_last,
            "by_model": by_model,
            "most_name": [name_count.most_common(1)[0][0], name_count.most_common(1)[0][1]] if name_count else ["", 0],
        },
        "questions": questions,
    }
    out = ROOT / "data" / "expiry.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    s = payload["stats"]
    print(f"expiry.json: 질문 {s['n_questions']} · 이름 {s['distinct_names']} · 유지 {s['same_pct']}% · 개근 {s['stable4']}/{s['complete4']} ({s['stable_pct']}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
