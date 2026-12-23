#!/usr/bin/env python3
"""GenRank.com API v2 호출 — https://www.genrank.com/api/v2

snapshot.py 가 이 모듈의 api_get() 으로 GenRank.com API v2 를 부릅니다.
키는 환경 변수 GENRANK_API_KEY 로만 읽고, 저장소·화면에 남기지 않습니다.

쓰는 경로:
  GET /models?language=ko
  GET /categories/{key}/questions?language=ko
  GET /questions/results?language=ko&slugs=…
  GET /categories/{key}/rankings?language=ko&limit=10
  GET /questions/{slug}/results?language=ko&week={주}
  GET /runs?language=ko
  GET /entities/{id}?language=ko
  GET /methodology?language=ko
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

API = "https://www.genrank.com/api/v2"
API_DOCS = "https://www.genrank.com/api/v2/docs.md"


def api_get(path: str, retries: int = 4):
    """GenRank.com API v2 GET — Authorization: Bearer $GENRANK_API_KEY"""
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        raise SystemExit("GENRANK_API_KEY 환경 변수가 없습니다.")
    url = API + path
    for attempt in range(retries):
        req = urllib.request.Request(url, headers={"Authorization": "Bearer " + key})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "20")) + 2
                time.sleep(wait)
                continue
            raise
        except Exception:
            if attempt == retries - 1:
                raise
            time.sleep(3)
    raise RuntimeError("API 요청 실패: " + path)
