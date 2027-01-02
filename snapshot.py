#!/usr/bin/env python3
"""GenRank.com API v2 스냅샷 → data/data.json

- 한국 인덱스(ko), 활성(active) 질문만 사용
- 각 질문의 최신 측정 주(week_start) 응답 가운데 현재 패널(6곳 AI)만 사용
- API 키는 환경 변수 GENRANK_API_KEY 에서만 읽고 저장소·출력 파일에 남기지 않는다.

사용:
    GENRANK_API_KEY=... python3 snapshot.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

import cancel_scan
import word_scan
from genrank_api import API, API_DOCS, api_get

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "scripts" / "config.json").read_text(encoding="utf-8"))
TYPE_CACHE_PATH = ROOT / "scripts" / "entity_types.json"
OUT_PATH = ROOT / "data" / "data.json"

KST = timezone(timedelta(hours=9))


def load_type_cache() -> dict:
    if TYPE_CACHE_PATH.exists():
        return json.loads(TYPE_CACHE_PATH.read_text(encoding="utf-8"))
    return {}


def save_type_cache(cache: dict) -> None:
    TYPE_CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")


def clean_text(s: str) -> str:
    if not s:
        return ""
    s = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = s.replace("[강조 표시 시작]", "").replace("[강조 표시 끝]", "")
    s = re.sub(r"\[\s*citation[:\s]*\d+\s*\]", "", s, flags=re.I)
    s = s.replace("**", "").replace("__", "").replace("`", "")
    s = re.sub(r"\[\d+\]", "", s)
    s = re.sub(r"^\s{0,3}#{1,6}\s*", "", s, flags=re.M)
    s = re.sub(r"^\s{0,3}[-*•]\s*", "", s, flags=re.M)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def core_name(name: str) -> str:
    return name.split("(")[0].strip() if "(" in name else name.strip()


def find_span(text: str, key: str):
    """text 에서 key 가 나오는 (start, end). 띄어쓰기를 무시한 2차 시도를 포함한다."""
    if not key:
        return None
    low_text, low_key = text.lower(), key.lower()
    i = low_text.find(low_key)
    if i >= 0:
        return i, i + len(key)
    # 띄어쓰기 무시 검색
    compact, pos = [], []
    for idx, ch in enumerate(text):
        if not ch.isspace():
            compact.append(ch.lower())
            pos.append(idx)
    key2 = re.sub(r"\s+", "", low_key)
    j = "".join(compact).find(key2)
    if j >= 0:
        return pos[j], pos[j + len(key2) - 1] + 1
    return None


def extract_quote(response_text: str, name: str, max_len: int = 150) -> str:
    """응답 원문에서 후보 이름이 나온 첫 문장을 잘라 돌려준다."""
    text = clean_text(response_text or "")
    if not text:
        return ""
    core = core_name(name)
    keys = [core]
    # 이름 전체가 안 보이면(다른 표기·띄어쓰기 차이) 긴 낱말부터 시도
    tokens = sorted([t for t in re.split(r"[\s,]+", core) if len(t) >= 2], key=len, reverse=True)
    keys += tokens
    span = None
    for k in keys:
        span = find_span(text, k)
        if span:
            break
    if not span:
        return ""
    idx = span[0]
    start = max(text.rfind("\n", 0, idx), text.rfind(". ", 0, idx), text.rfind("? ", 0, idx), text.rfind("! ", 0, idx), text.rfind("다. ", 0, idx))
    start = 0 if start < 0 else start + 1
    ends = [text.find(ch, idx) for ch in ["\n", ". ", "? ", "! ", "다. "]]
    ends = [e for e in ends if e >= 0]
    end = min(ends) + 1 if ends else len(text)
    sent = text[start:end].strip()
    if len(sent) > max_len:
        rel = sent.lower().find(core.lower()[:max(2, len(core) // 2)])
        rel = max(0, rel)
        left = max(0, rel - max_len // 2 + len(core) // 2)
        sent = ("…" if left > 0 else "") + sent[left:left + max_len].strip() + "…"
    return sent


def pick_sources(response: dict, limit: int = 3):
    out = []
    seen = set()
    for c in response.get("citations") or []:
        dom = c.get("domain") or ""
        url = c.get("url") or ""
        if not dom or dom in seen:
            continue
        seen.add(dom)
        out.append({"domain": dom, "url": url, "title": (c.get("title") or "")[:80]})
        if len(out) >= limit:
            break
    return out


# 응답 원문에서 세는 '빠진 말' 지표 (정규식)
TEXT_PATTERNS = {
    "cancel_refund_answers": r"취소|환불",
    "hours_answers": r"영업\s*시간|영업시간|휴무|오픈\s*시간",
    "price_answers": r"\d[\d,]*\s*(?:만\s*원|만원|원)",
}
HISTORY_PATH = ROOT / "data" / "history.json"


def week_top1(item: dict, panel_id_set: set, short_by_id: dict) -> dict:
    """한 주의 질문 결과에서 AI별 1위 후보 이름. (응답의 entities rank 1)"""
    out = {}
    for r in item.get("responses", []):
        mid = r.get("model_id")
        if mid not in panel_id_set:
            continue
        ents = [e for e in (r.get("entities") or []) if e.get("rank") == 1] or (r.get("entities") or [])
        if ents:
            out[short_by_id[mid]] = ents[0]["name"]
    return out


def weekly_stats_from(hist_top: dict, weeks: list[str], panel_shorts: list[str]) -> dict:
    """4주 주간 1위 기록에서: 다음 주에도 같은 1위인 비율 · 4주 내내 1위 · AI별 변경률."""
    slugs = list(hist_top[weeks[-1]].keys()) if weeks else []
    same = diff = missing = 0
    for slug in slugs:
        for m in panel_shorts:
            for a, b in zip(weeks, weeks[1:]):
                x, y = hist_top[a][slug].get(m), hist_top[b][slug].get(m)
                if not x or not y:
                    missing += 1
                elif x == y:
                    same += 1
                else:
                    diff += 1
    complete = stable = 0
    for slug in slugs:
        for m in panel_shorts:
            vals = [hist_top[w][slug].get(m) for w in weeks]
            if all(vals):
                complete += 1
                if len(set(vals)) == 1:
                    stable += 1
    by_model = {}
    for m in panel_shorts:
        s_ = d_ = 0
        for slug in slugs:
            for a, b in zip(weeks, weeks[1:]):
                x, y = hist_top[a][slug].get(m), hist_top[b][slug].get(m)
                if x and y:
                    if x == y:
                        s_ += 1
                    else:
                        d_ += 1
        by_model[m] = {"same": s_, "diff": d_, "change_pct": round(d_ / max(1, s_ + d_) * 100)}
    names = set()
    for w in weeks:
        for slug in slugs:
            names.update(hist_top[w][slug].values())
    last_a, last_b = weeks[-2], weeks[-1] if len(weeks) > 1 else (weeks[-1], weeks[-1])
    ch_q = sum(1 for s in slugs if any(hist_top[last_a][s].get(m) and hist_top[last_b][s].get(m)
                                       and hist_top[last_a][s][m] != hist_top[last_b][s][m] for m in panel_shorts))
    all_ch = sum(1 for s in slugs if all(hist_top[last_a][s].get(m) and hist_top[last_b][s].get(m)
                                         and hist_top[last_a][s][m] != hist_top[last_b][s][m] for m in panel_shorts))
    return {
        "weeks": weeks, "n_questions": len(slugs),
        "adjacent_same": same, "adjacent_diff": diff, "adjacent_missing": missing,
        "same_pct": round(same / max(1, same + diff) * 100, 1),
        "complete4": complete, "stable4": stable, "stable_pct": round(stable / max(1, complete) * 100, 1),
        "by_model": by_model, "questions_changed_last": ch_q,
        "questions_all_changed_last": all_ch, "distinct_first_names": len(names),
    }


def main() -> int:
    panel = {m["id"]: m for m in CONFIG["panel"]}
    exclude_types = {t.lower() for t in CONFIG.get("exclude_types", [])}
    exclude_names = set(CONFIG.get("exclude_names", []))
    topic_exclude_contains = CONFIG.get("topic_exclude_type_contains", {})

    models_resp = api_get("/models?language=ko")
    current_panel = {m["model_id"] for m in models_resp.get("models", [])}
    panel_ids = [mid for mid in panel if mid in current_panel]
    if len(panel_ids) != len(panel):
        print("경고: 현재 패널과 설정 패널이 다릅니다:", sorted(current_panel), file=sys.stderr)

    out_topics = []
    stats = {"topics": 0, "conditions": 0, "overall_absent": 0, "overall_first": 0, "distinct_top": set()}
    week_counter = defaultdict(int)
    panel_shorts = [m["short"] for m in CONFIG["panel"]]
    panel_id_set = set(panel_ids)
    short_by_id = {m["id"]: m["short"] for m in CONFIG["panel"]}
    all_slugs: list[str] = []
    latest_items: dict[str, dict] = {}
    response_stats = {
        "n_answers": 0, "n_citations": 0, "no_citation_answers": 0,
        "cancel_refund_answers": 0, "hours_answers": 0, "price_answers": 0,
        "naver_citations": 0, "domains": set(), "domain_counts": Counter(),
        "naver_by_model": {sh: {"citations": 0, "naver": 0} for sh in panel_shorts},
        "union_domains_sum": 0, "common_domain_questions": 0,
    }

    for topic in CONFIG["topics"]:
        tkey = topic["key"]
        qresp = api_get(f"/categories/{urllib.parse.quote(tkey)}/questions?language=ko")
        qmap = {q["slug"]: q for q in qresp.get("questions", [])}
        order = [slug for slug in topic["conditions"] if slug in qmap and qmap[slug].get("status") == "active"]

        # 질문 결과 (50개 이하 묶음이지만 주제당 8개 → 한 번에)
        res = api_get("/questions/results?language=ko&slugs=" + ",".join(order))
        results = {item["question"]["slug"]: item for item in res.get("results", [])}

        rk = api_get(f"/categories/{urllib.parse.quote(tkey)}/rankings?language=ko&limit=10")
        overall = [{"rank": r["rank"], "name": r["name"], "slug": r.get("slug"), "score": r.get("score")} for r in rk.get("rankings", [])[:5]]
        overall1 = overall[0]["name"] if overall else None

        conditions_out = []
        pending_type_ids = {}

        for slug in order:
            item = results.get(slug)
            if not item:
                continue
            q = item.get("question") or {}
            responses = [r for r in item.get("responses", []) if r.get("model_id") in panel and r.get("model_id") in current_panel]
            if not responses:
                continue
            week = max(r.get("week_start") or "" for r in responses)
            responses = [r for r in responses if (r.get("week_start") or "") == week]
            week_counter[week] += 1
            all_slugs.append(slug)
            latest_items[slug] = item

            # 응답 원문·인용(citations) 통계 — 매주 새로 센다
            cit_sets = []
            for r in responses:
                text = r.get("response_text") or ""
                response_stats["n_answers"] += 1
                if re.search(TEXT_PATTERNS["cancel_refund_answers"], text):
                    response_stats["cancel_refund_answers"] += 1
                if re.search(TEXT_PATTERNS["hours_answers"], text):
                    response_stats["hours_answers"] += 1
                if re.search(TEXT_PATTERNS["price_answers"], text):
                    response_stats["price_answers"] += 1
                cs = r.get("citations") or []
                if not cs:
                    response_stats["no_citation_answers"] += 1
                response_stats["n_citations"] += len(cs)
                domset = {c.get("domain") or "" for c in cs if c.get("domain")}
                response_stats["domains"].update(domset)
                response_stats["domain_counts"].update(domset)
                if domset:
                    cit_sets.append(domset)
                nv = sum(1 for c in cs if "naver" in (c.get("domain") or ""))
                response_stats["naver_citations"] += nv
                sh = panel[r["model_id"]]["short"]
                response_stats["naver_by_model"][sh]["citations"] += len(cs)
                response_stats["naver_by_model"][sh]["naver"] += nv
            if cit_sets:
                response_stats["union_domains_sum"] += len(set().union(*cit_sets))
                if len(cit_sets) == len(responses) and set.intersection(*cit_sets):
                    response_stats["common_domain_questions"] += 1

            agg = {}
            for r in responses:
                mid = r["model_id"]
                for i, e in enumerate(r.get("entities") or []):
                    eid = e.get("id")
                    a = agg.setdefault(eid, {
                        "id": eid, "name": e["name"], "slug": e.get("slug"),
                        "mentions": 0, "firsts": 0, "rank_sum": 0,
                        "models": [], "best_model": None,
                    })
                    a["mentions"] += 1
                    a["rank_sum"] += i + 1
                    if i == 0:
                        a["firsts"] += 1
                    a["models"].append({"id": mid, "short": panel[mid]["short"], "rank": i + 1})
                    if a["best_model"] is None or (i + 1) < a["best_model"]["rank"]:
                        a["best_model"] = {"id": mid, "short": panel[mid]["short"], "rank": i + 1, "response": r}

            for a in agg.values():
                a["avg_rank"] = round(a["rank_sum"] / a["mentions"], 2)
                a["best_rank"] = min(m["rank"] for m in a["models"])

            ranked = sorted(
                agg.values(),
                key=lambda a: (-a["firsts"], -a["mentions"], a["avg_rank"], a["name"]),
            )

            # 상위 후보의 엔티티 유형 확인 (캐시에 없으면 나중에 조회)
            for a in ranked[:10]:
                if a["id"] not in panel and a["id"] not in pending_type_ids:
                    pending_type_ids[a["id"]] = a["name"]
            conditions_out.append({
                "slug": slug, "label": topic["conditions"].get(slug, q.get("text", "")[:20]),
                "text": q.get("text", ""), "week_start": week, "week": None,
                "n_models": len(responses), "n_entities": len(agg),
                "_ranked": ranked, "_responses": responses, "_agg": agg,
            })

        # 엔티티 유형 조회
        tcache = load_type_cache()
        fetched = 0
        for eid, name in pending_type_ids.items():
            if eid in tcache:
                continue
            d = api_get(f"/entities/{eid}?language=ko")
            en = d.get("entity") or {}
            tcache[eid] = {"name": name, "type": en.get("type"), "slug": en.get("slug")}
            fetched += 1
            time.sleep(0.4)
            if fetched % 25 == 0:
                save_type_cache(tcache)
        save_type_cache(tcache)

        def allowed(a):
            if a["name"] in exclude_names:
                return False
            typ = (tcache.get(a["id"], {}).get("type") or "").lower()
            if any(t and t in typ for t in exclude_types):
                return False
            # 주제별 제외 유형 (예: 미용실 주제에서 헤어 제품 브랜드)
            for extra in topic_exclude_contains.get(tkey, []):
                if extra.lower() in typ:
                    return False
            return True

        for c in conditions_out:
            ranked = c.pop("_ranked")
            agg = c.pop("_agg")
            group = set()
            cands = []
            for a in ranked:
                grp = re.sub(r"\s+", " ", re.sub(r"\s*\([^)]*\)\s*", " ", a["name"])).strip().lower()
                if not allowed(a) or grp in group:
                    continue
                group.add(grp)
                quote = ""
                if a["best_model"]:
                    resp = a["best_model"]["response"]
                    quote = extract_quote(resp.get("response_text", ""), a["name"])
                    sources = pick_sources(resp)
                else:
                    sources = []
                cands.append({
                    "name": a["name"], "slug": a.get("slug"),
                    "mentions": a["mentions"], "firsts": a["firsts"],
                    "avg_rank": a["avg_rank"], "best_rank": a["best_rank"],
                    "models": [{"short": m["short"], "rank": m["rank"]} for m in a["models"]],
                    "quote": quote,
                    "quote_by": a["best_model"]["short"] if a["best_model"] else None,
                    "sources": sources,
                })
                if len(cands) >= 6:
                    break

            # 종합 순위권 브랜드가 이 조건에서 어떻게 됐나
            overall_check = []
            for o in overall[:3]:
                # 이름이 같은 엔티티 찾기
                match = next((v for v in agg.values() if v["name"] == o["name"]), None)
                overall_check.append({
                    "rank": o["rank"], "name": o["name"],
                    "mentions": match["mentions"] if match else 0,
                    "firsts": match["firsts"] if match else 0,
                    "avg_rank": match["avg_rank"] if match else None,
                })
            c["overall_check"] = overall_check
            c["candidates"] = cands

            # 통계
            stats["conditions"] += 1
            if overall1:
                o1 = next((v for v in agg.values() if v["name"] == overall1), None)
                if not o1:
                    stats["overall_absent"] += 1
                elif o1["firsts"] > 0:
                    stats["overall_first"] += 1
            for r in c["_responses"]:
                es = r.get("entities") or []
                if es:
                    stats["distinct_top"].add(es[0]["name"])
            c.pop("_responses")

        # 대표 측정 주
        week_start = max((c["week_start"] for c in conditions_out), default=None)
        for c in conditions_out:
            c["week"] = c["week_start"]

        out_topics.append({
            "key": tkey, "name": topic["name"], "emoji": topic.get("emoji", ""), "hook": topic.get("hook", ""),
            "url": f"https://www.genrank.com/ko-kr/c/{tkey}",
            "overall": overall, "overall_week": rk.get("meta", {}).get("week_start") or rk.get("meta", {}).get("week") or None,
            "conditions": conditions_out,
        })
        stats["topics"] += 1
        print(f"· {topic['name']}: 조건 {len(conditions_out)}개, 후보 {sum(len(c['candidates']) for c in conditions_out)}개")

    week_start = max(week_counter, key=week_counter.get) if week_counter else None
    methodology = None
    try:
        meth = api_get("/methodology?language=ko")
        methodology = (meth.get("current") or {}).get("version")
    except Exception:
        pass

    # ── 4주 주간 1위 기록: /questions/{slug}/results?week= ──
    try:
        runs = api_get("/runs?language=ko")
        kept = [r["week_start"] for r in runs.get("runs", []) if r.get("status") == "completed"]
    except Exception:
        kept = [week_start] if week_start else []
    weeks = sorted(k for k in kept if k)[-4:]
    hist_top: dict[str, dict] = {}
    week_items: dict[str, dict] = {wk: {} for wk in weeks}
    for wk in weeks:
        hist_top[wk] = {}
        for slug in all_slugs:
            if wk == week_start and slug in latest_items:
                item = latest_items[slug]
            else:
                try:
                    item = api_get(f"/questions/{urllib.parse.quote(slug)}/results?language=ko&week={wk}")
                except Exception:
                    item = {}
                time.sleep(2.05)
            week_items.setdefault(wk, {})[slug] = item
            hist_top[wk][slug] = week_top1(item, panel_id_set, short_by_id)

    # ── 취소·환불·위약금 언급 스캔: 응답 원문(response_text)에서 낱말을 센다 → data/cancel.json ──
    if weeks:
        topic_of = {slug: t["key"] for t in CONFIG["topics"] for slug in t["conditions"]}
        cancel_payload = cancel_scan.build_cancel(
            weeks, week_items, panel_id_set, short_by_id, topic_of, panel_shorts,
            week_start=week_start, methodology_version=methodology,
        )
        CANCEL_PATH = ROOT / "data" / "cancel.json"
        CANCEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        CANCEL_PATH.write_text(json.dumps(cancel_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("취소 스캔:", CANCEL_PATH, "숙소", cancel_payload["accom"]["total"], "전체", cancel_payload["totals"])
        # 취소표 실험 — 숙소 답 192편의 낱말(예약·요금·주말·성수기·취소·환불·위약금)과 구절(‘예약 전’·‘취소 전’) 스캔 → data/words.json
        acc_topic = next((t for t in CONFIG["topics"] if t["key"] == "places-accommodations"), None)
        slug_order = list(acc_topic["conditions"]) if acc_topic else []
        words_payload = word_scan.build_words(
            weeks, week_items, panel_id_set, short_by_id, topic_of, panel_shorts, slug_order,
            week_start=week_start,
        )
        WORDS_PATH = ROOT / "data" / "words.json"
        WORDS_PATH.write_text(json.dumps(words_payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("낱말 스캔:", WORDS_PATH, words_payload["accom"]["counts"], words_payload["phrases"].get("예약 전"), words_payload["phrases"].get("취소 전"))
    wstats = weekly_stats_from(hist_top, weeks, panel_shorts) if weeks else {}
    if weeks:
        HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_PATH.write_text(json.dumps({
            "generated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
            "weeks": weeks, "panel": panel_shorts, "top": hist_top,
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("주간 기록:", HISTORY_PATH, f"({HISTORY_PATH.stat().st_size/1024:.0f} KB)", weeks)

    # 응답 원문·인용 통계 정리
    ncit = response_stats["n_citations"]
    rs = {
        "n_answers": response_stats["n_answers"],
        "n_citations": ncit,
        "n_domains": len(response_stats["domains"]),
        "top_domains": [[d, c] for d, c in response_stats["domain_counts"].most_common(5)],
        "union_domains_sum": response_stats["union_domains_sum"],
        "common_domain_questions": response_stats["common_domain_questions"],
        "naver_citations": response_stats["naver_citations"],
        "naver_share": round(response_stats["naver_citations"] / max(1, ncit) * 100),
        "naver_by_model": {sh: {"citations": v["citations"], "naver": v["naver"],
                                "share": round(v["naver"] / max(1, v["citations"]) * 100)}
                           for sh, v in response_stats["naver_by_model"].items()},
        "cancel_refund_answers": response_stats["cancel_refund_answers"],
        "hours_answers": response_stats["hours_answers"],
        "price_answers": response_stats["price_answers"],
        "no_citation_answers": response_stats["no_citation_answers"],
    }

    payload = {
        "meta": {
            "generated_at": datetime.now(KST).strftime("%Y-%m-%d %H:%M KST"),
            "week_start": week_start,
            "methodology_version": methodology,
            "source": "GenRank.com",
            "source_url": "https://www.genrank.com",
            "api_docs": "https://www.genrank.com/api/v2/docs.md",
            "panel": [{"short": m["short"], "color": m["color"]} for m in CONFIG["panel"]],
            "stats": {
                "topics": stats["topics"],
                "conditions": stats["conditions"],
                "overall_absent": stats["overall_absent"],
                "overall_first": stats["overall_first"],
                "distinct_top": len(stats["distinct_top"]),
            },
            "response_stats": rs,
            "weekly_stats": wstats,
            "note": "모든 순위·후보·인용문·출처는 GenRank.com API v2 응답(한국 인덱스)에서 계산했습니다.",
        },
        "topics": out_topics,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 주별 보관: 새 측정 주가 나오면 data/weeks/{측정 주}.json 에도 같은 스냅샷을 남긴다
    if week_start:
        wk_dir = ROOT / "data" / "weeks"
        wk_dir.mkdir(parents=True, exist_ok=True)
        (wk_dir / f"{week_start}.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print("보관:", wk_dir / f"{week_start}.json")
    print("저장:", OUT_PATH, f"({OUT_PATH.stat().st_size/1024:.0f} KB)")
    print("stats:", payload["meta"]["stats"], "week:", week_start, "methodology:", methodology)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
