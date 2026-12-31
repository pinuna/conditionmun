#!/usr/bin/env bash
# AI 추천 유통기한 — GenRank.com 개발 트랙 0218 · 주간 스냅샷 갱신 (매주 월요일 10:00 KST 권장)
#   1) GenRank.com API v2에서 새 측정 주 스냅샷(data/data.json)·4주 기록(data/history.json)을 읽습니다 (GENRANK_API_KEY 필요)
#   2) expiry.py가 질문별 4주 1위 기록·통계(data/expiry.json)를 다시 셉니다
#   3) build_site.py가 정적 HTML 352쪽(홈·질문 53·주제 7·후보 288·규칙)과 sitemap·robots·OG 그림을 다시 만듭니다
#   4) tests/test_data.py로 정합성을 확인하고, 바뀐 것이 있으면 커밋·푸시합니다
#
# cron 예) 0 10 * * 1 /path/to/conditionmun/weekly-refresh.sh >> /tmp/conditionmun-weekly.log 2>&1
# GitHub Actions 예) docs/ci/weekly-snapshot.yml (저장소의 GENRANK_API_KEY Secret 사용)
set -euo pipefail
cd "$(dirname "$0")"
if [ -z "${GENRANK_API_KEY:-}" ]; then
  echo "GENRANK_API_KEY 환경 변수가 없습니다. (저장소·화면에 키를 쓰지 않습니다)" >&2
  exit 1
fi
python3 snapshot.py
python3 expiry.py
python3 build_site.py
python3 -m unittest tests/test_data.py
git add -A
if git diff --cached --quiet; then
  echo "변경 없음"
else
  git commit -m "주간 스냅샷 갱신 ($(TZ=Asia/Seoul date +%Y-%m-%d))"
  git push
fi
