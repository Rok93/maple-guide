#!/bin/bash
# 배포된 페이지가 로컬 index.html 과 같아질 때까지 기다린다 (최대 약 2분).
set -u
cd "$(dirname "$0")/.."
url=$(python3 -c 'import json; print(json.load(open("data/site.json"))["url"])')
for i in $(seq 1 12); do
  if curl -s --max-time 10 "$url?t=$i" | diff -q - index.html >/dev/null; then
    echo "배포 반영 확인: $url"; exit 0
  fi
  sleep 10
done
echo "2분 안에 반영되지 않았습니다: $url"; exit 1
