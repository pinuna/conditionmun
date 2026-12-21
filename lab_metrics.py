#!/usr/bin/env python3
"""조건 민감도 지수 · A/B 맞대결 계산 (GenRank.com 스냅샷 data.json에서 파생).

화면의 모든 숫자는 GenRank.com API v2 응답에서 계산한 data/data.json 만으로 만든다.
- 조건 민감도 지수(S, 0~100): 조건 하나를 말했을 때 6곳 AI의 답이 얼마나 갈리며
  종합 1위(조건 없이 물었을 때)가 사라지는지를 세 가지 관찰값으로 합친 값.
    0.50 × (1 − 6곳 중 최다 1위 득표 / 6)
  + 0.25 × (종합 1위가 이 조건 답변에 한 번도 없으면 1)
  + 0.25 × (서로 다른 1위 후보 수 / 6)
- A/B 맞대결: 같은 주제에서 조건 하나만 바꿨을 때, AI별 1위 후보가 바뀌는지와
  두 조건의 상위 후보 교집합/차집합.
"""
from __future__ import annotations

from collections import Counter
from itertools import combinations

# 등급: (하한, 이름, 한 줄 설명)
TIERS = (
    (85, "폭풍", "6곳 AI의 1위가 거의 다 갈리고 종합 1위도 흔적이 없는 조건"),
    (65, "갈림", "AI마다 1위가 갈리고 종합 1위가 사라지기 쉬운 조건"),
    (40, "흔들림", "AI가 조금씩 갈리지만 종합 1위가 버티는 조건"),
    (0, "잔잔함", "6곳 AI가 비슷한 답을 내는 조건"),
)


def tier_of(score: int) -> str:
    for low, name, _ in TIERS:
        if score >= low:
            return name
    return TIERS[-1][1]


def tier_desc(name: str) -> str:
    for _, n, desc in TIERS:
        if n == name:
            return desc
    return ""


def model_top(c: dict) -> dict:
    """AI(short)별 1위 후보 이름. 후보 목록에 1위가 없는 AI는 넣지 않는다."""
    best: dict[str, tuple[int, str]] = {}
    for cd in c.get("candidates", []):
        for m in cd.get("models", []):
            s, r = m["short"], m["rank"]
            if s not in best or r < best[s][0]:
                best[s] = (r, cd["name"])
    return {s: v[1] for s, v in best.items() if v[0] == 1}


def condition_metrics(c: dict) -> dict:
    """조건 하나의 민감도 지표."""
    top = model_top(c)
    counts = Counter(top.values())
    distinct_top = len(counts)
    max_votes = max(counts.values()) if counts else 0
    o1 = (c.get("overall_check") or [{}])[0]
    o1_name = o1.get("name", "")
    o1_mentions = o1.get("mentions", 0) or 0
    vanish = o1_mentions == 0
    score = round(100 * (
        0.50 * (1 - max_votes / 6)
        + 0.25 * (1 if vanish else 0)
        + 0.25 * (distinct_top / 6)
    ))
    cands = c.get("candidates", [])
    return {
        "score": score,
        "tier": tier_of(score),
        "consensus_votes": max_votes,
        "consensus_pct": round(max_votes / 6 * 100),
        "distinct_top": distinct_top,
        "n_voters": len(top),
        "overall1_name": o1_name,
        "overall1_mentions": o1_mentions,
        "overall1_vanish": vanish,
        "top_name": cands[0]["name"] if cands else "",
        "top_slug": (cands[0].get("slug") or "") if cands else "",
        "top_firsts": cands[0].get("firsts", 0) if cands else 0,
        "model_top": top,
        "n_entities": c.get("n_entities", len(cands)),
        "n_cands": len(cands),
    }


def ab_diff(a: dict, b: dict, panel_order: list[str]) -> dict:
    """조건 A와 조건 B의 1위 맞대결."""
    ta, tb = model_top(a), model_top(b)
    rows = []
    for m in panel_order:
        va, vb = ta.get(m), tb.get(m)
        if va is None and vb is None:
            continue
        rows.append({"model": m, "a": va, "b": vb, "changed": va != vb})
    flips = sum(1 for r in rows if r["changed"])
    same = len(rows) - flips
    na = {cd["name"]: cd for cd in a.get("candidates", [])}
    nb = {cd["name"]: cd for cd in b.get("candidates", [])}
    common = [cd for n, cd in na.items() if n in nb]
    only_a = [cd for n, cd in na.items() if n not in nb]
    only_b = [cd for n, cd in nb.items() if n not in na]
    return {
        "a": a["slug"], "b": b["slug"],
        "rows": rows, "n_compared": len(rows),
        "flips": flips, "same": same,
        "common": common, "only_a": only_a, "only_b": only_b,
    }


def aggregate(metrics_list: list[dict]) -> dict:
    """고른 조건(1~4개)의 처방 지표."""
    if not metrics_list:
        return {}
    scores = [m["score"] for m in metrics_list]
    score = round(sum(scores) / len(scores))
    vanish_n = sum(1 for m in metrics_list if m["overall1_vanish"])
    consensus_votes = sum(m["consensus_votes"] for m in metrics_list)
    return {
        "score": score,
        "tier": tier_of(score),
        "n": len(metrics_list),
        "vanish_n": vanish_n,
        "consensus_avg": round(consensus_votes / len(metrics_list), 1),
        "most": max(metrics_list, key=lambda m: m["score"]),
        "least": min(metrics_list, key=lambda m: m["score"]),
    }


def all_pairs(topic: dict) -> list[tuple[dict, dict]]:
    return list(combinations(topic["conditions"], 2))
