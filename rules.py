#!/usr/bin/env python3
"""숙박 취소 위약금 기준 — 공정거래위원회 「소비자분쟁해결기준」 별표 2 숙박업.

출처: 공정거래위원회고시 제2025-14호 (시행 2025-12-18)
      https://www.law.go.kr/admRulRvsInfoR.do?admRulId=36810&admRulSeq=2100000270136&chrClsCd=010202&joTpYn=Y&languageType=KO

- 기준 표의 숫자만 옮겼다. 소비자 귀책사유로 인한 계약해제 기준.
- 성수기: 사업자 약관에 표시한 기간. 없으면 여름 7.15~8.24, 겨울 12.20~2.20.
- 주말: 금요일·토요일 숙박, 공휴일 전일 숙박.
- 기준 표에 '2일 전'은 따로 적혀 있지 않다. 이 계산기는 1일 전 구간과 같이 본다(화면에 적는다).
"""
from __future__ import annotations

import json
from datetime import date, timedelta

SOURCE_TITLE = "소비자분쟁해결기준 (공정거래위원회고시 제2025-14호, 시행 2025-12-18) 별표 2 Ⅱ. 제8호 숙박업"
SOURCE_URL = (
    "https://www.law.go.kr/admRulRvsInfoR.do?admRulId=36810&admRulSeq=2100000270136"
    "&chrClsCd=010202&joTpYn=Y&languageType=KO"
)
KCA_TITLE = "한국소비자원 피해예방주의보 — 온라인 숙박 예약 시 환불 불가 상품 신중하게 선택해야 (2026-06-22)"
KCA_URL = "https://www.kca.go.kr/home/sub.do?menukey=4005&mode=view&no=1004481539"
KCA_OLD_TITLE = "한국소비자원 피해예방주의보 — 숙박플랫폼 소비자분쟁 급증, 62.1%가 주요 7개 플랫폼에서 발생 (2025-11-03)"
KCA_OLD_URL = "https://www.kca.go.kr/home/sub.do?menukey=4005&mode=view&no=1003951827"

# 공휴일 (관공서의 공휴일에 관한 규정 · 2027년 월력요항). 2026-12 ~ 2027-08 범위.
# 공휴일 '전일' 숙박이 주말 숙박으로 본다: 예) 12/24(성탄절 전일), 12/31(신정 전일), 2/5(설 전일).
HOLIDAYS = [
    "2026-12-25",
    "2027-01-01",
    "2027-02-06", "2027-02-07", "2027-02-08", "2027-02-09",
    "2027-03-01",
    "2027-05-01", "2027-05-03", "2027-05-05", "2027-05-13",
    "2027-07-17", "2027-07-19", "2027-08-15", "2027-08-16",
]

# 계절 기본 기간 (월, 일)
SEASONS = {
    "winter": {"from": [12, 20], "to": [2, 20], "name": "겨울 성수기"},
    "summer": {"from": [7, 15], "to": [8, 24], "name": "여름 성수기"},
}

# 단계 표 (소비자 귀책). min_d~max_d = 사용예정일까지 남은 날(D). None = 제한 없음.
TABLES = {
    "peak_weekend": {
        "name": "성수기 주말", "deducts": [0.0, 0.20, 0.40, 0.60, 0.90],
        "stages": [
            {"min_d": 10, "max_d": None, "deduct": 0.0, "label": "10일 전까지"},
            {"min_d": 7, "max_d": 9, "deduct": 0.20, "label": "7일 전까지"},
            {"min_d": 5, "max_d": 6, "deduct": 0.40, "label": "5일 전까지"},
            {"min_d": 3, "max_d": 4, "deduct": 0.60, "label": "3일 전까지"},
            {"min_d": None, "max_d": 2, "deduct": 0.90, "label": "1일 전까지·당일"},
        ],
    },
    "peak_weekday": {
        "name": "성수기 주중", "deducts": [0.0, 0.10, 0.30, 0.50, 0.80],
        "stages": [
            {"min_d": 10, "max_d": None, "deduct": 0.0, "label": "10일 전까지"},
            {"min_d": 7, "max_d": 9, "deduct": 0.10, "label": "7일 전까지"},
            {"min_d": 5, "max_d": 6, "deduct": 0.30, "label": "5일 전까지"},
            {"min_d": 3, "max_d": 4, "deduct": 0.50, "label": "3일 전까지"},
            {"min_d": None, "max_d": 2, "deduct": 0.80, "label": "1일 전까지·당일"},
        ],
    },
    "off_weekday": {
        "name": "비수기 주중", "deducts": [0.0, 0.10, 0.20],
        "stages": [
            {"min_d": 2, "max_d": None, "deduct": 0.0, "label": "2일 전까지"},
            {"min_d": 1, "max_d": 1, "deduct": 0.10, "label": "1일 전까지"},
            {"min_d": None, "max_d": 0, "deduct": 0.20, "label": "당일·노쇼"},
        ],
    },
    "off_weekend": {
        "name": "비수기 주말", "deducts": [0.0, 0.20, 0.30],
        "stages": [
            {"min_d": 2, "max_d": None, "deduct": 0.0, "label": "2일 전까지"},
            {"min_d": 1, "max_d": 1, "deduct": 0.20, "label": "1일 전까지"},
            {"min_d": None, "max_d": 0, "deduct": 0.30, "label": "당일·노쇼"},
        ],
    },
}

WEEKDAY_KO = ["월", "화", "수", "목", "금", "토", "일"]

_HOLIDAY_SET = {date.fromisoformat(h) for h in HOLIDAYS}


def _md(d: date) -> tuple[int, int]:
    return (d.month, d.day)


def season_of(d: date) -> str | None:
    """기본 성수기 기간이면 'winter'|'summer', 아니면 None(비수기)."""
    md = _md(d)
    if md >= (12, 20) or md <= (2, 20):
        return "winter"
    if (7, 15) <= md <= (8, 24):
        return "summer"
    return None


def is_weekend_night(d: date) -> bool:
    """주말 숙박: 금요일·토요일 숙박 또는 공휴일 전일 숙박."""
    if d.weekday() in (4, 5):
        return True
    return (d + timedelta(days=1)) in _HOLIDAY_SET


def classify(d: date) -> dict:
    season = season_of(d)
    weekend = is_weekend_night(d)
    key = ("peak" if season else "off") + ("_weekend" if weekend else "_weekday")
    return {"season": season, "weekend": weekend, "table": key, "name": TABLES[key]["name"]}


def stage_index(table_key: str, d: int) -> int | None:
    """남은 날 D(정수)가 속한 단계 번호. 범위 밖이면 None."""
    for i, st in enumerate(TABLES[table_key]["stages"]):
        lo = st["min_d"]
        hi = st["max_d"]
        if lo is not None and d < lo:
            continue
        if hi is not None and d > hi:
            continue
        return i
    return None


def _stage_range(checkin: date, st: dict) -> tuple[date | None, date | None]:
    """단계가 덮는 취소일 범위 (시작일, 끝일)."""
    lo = checkin - timedelta(days=st["min_d"]) if st["min_d"] is not None else None
    hi = checkin - timedelta(days=st["max_d"]) if st["max_d"] is not None else None
    return lo, hi


def schedule(checkin: date, today: date, amount: int = 200000, booked_within_24h: bool = False) -> dict:
    """오늘 기준 계산: 지금 취소하면 돌려받는 돈, 다음 단계, 단계 표 전체."""
    cls = classify(checkin)
    table_key = cls["table"]
    stages = TABLES[table_key]["stages"]
    d = (checkin - today).days

    rows = []
    for i, st in enumerate(stages):
        lo, hi = _stage_range(checkin, st)          # 단계가 덮는 취소일 범위
        # 표시용: D 구간 → 날짜 범위
        if st["min_d"] is not None and st["max_d"] is not None:
            span_from = checkin - timedelta(days=st["max_d"])   # 더 이른 날
            span_to = checkin - timedelta(days=st["min_d"])
        elif st["min_d"] is not None:                            # D >= min_d
            span_from = None
            span_to = checkin - timedelta(days=st["min_d"])
        else:                                                    # D <= max_d
            span_from = checkin - timedelta(days=st["max_d"])
            span_to = checkin
        deduct = st["deduct"]
        rows.append({
            "i": i,
            "label": st["label"],
            "deduct": deduct,
            "refund_rate": round(1 - deduct, 2),
            "refund": int(round(amount * (1 - deduct))),
            "deduct_won": int(round(amount * deduct)),
            "from": span_from.isoformat() if span_from else None,
            "to": span_to.isoformat() if span_to else None,
        })

    if d < 0:
        return {"checkin": checkin.isoformat(), "today": today.isoformat(), "d": d, "class": cls,
                "table": table_key, "rows": rows, "past": True}

    idx = stage_index(table_key, d)
    # 계약 후 24시간 이내(사용예정일 0시 전) → 계약금 환급 (deduct 0)
    within24 = bool(booked_within_24h and d >= 0)
    cur = rows[idx]
    cur_deduct = 0.0 if within24 else cur["deduct"]

    nxt = None
    if idx is not None and idx + 1 < len(rows):
        nxt_row = rows[idx + 1]
        nxt = {
            "i": nxt_row["i"], "label": nxt_row["label"], "deduct": nxt_row["deduct"],
            "refund": nxt_row["refund"], "deduct_won": nxt_row["deduct_won"],
            "when": (today + timedelta(days=1)).isoformat(),
            "days_away": 0,
        }
    return {
        "checkin": checkin.isoformat(), "today": today.isoformat(), "d": d, "class": cls,
        "table": table_key, "rows": rows, "past": False,
        "stage_index": idx, "current": {
            "deduct": cur_deduct, "refund": int(round(amount * (1 - cur_deduct))),
            "deduct_won": int(round(amount * cur_deduct)), "within24": within24,
            "stage_to": cur["to"], "stage_from": cur["from"],
        },
        "next": nxt,
    }


def default_checkin(today: date) -> date:
    """첫 화면의 기본 체크인 날 — 이번 주 토요일(오늘 토요일이면 오늘, 일요일이면 다음 토요일)."""
    # date.weekday(): 월=0 ... 토=5, 일=6
    if today.weekday() == 5:
        return today
    if today.weekday() == 6:
        return today + timedelta(days=6)
    return today + timedelta(days=(5 - today.weekday()))


def js_rules() -> str:
    """브라우저 계산기(assets/cancel.js)가 쓰는 규칙 — build_site.py가 assets/rules.js로 쓴다."""
    payload = {
        "seasons": SEASONS,
        "holidays": HOLIDAYS,
        "tables": {k: {"name": v["name"], "stages": v["stages"]} for k, v in TABLES.items()},
        "weekday_ko": WEEKDAY_KO,
        "default_amount": 200000,
    }
    return "window.CANCEL_RULES = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    t = date(2026, 12, 23)
    c = default_checkin(t)
    print("기본 체크인:", c, WEEKDAY_KO[c.weekday()])
    print(json.dumps(schedule(c, t), ensure_ascii=False, indent=1)[:2000])
