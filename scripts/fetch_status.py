#!/usr/bin/env python3
"""넥슨 오픈 API 에서 캐릭터 현황을 받아 status.json 을 만든다. 외부 라이브러리 없음.

  NEXON_API_KEY=... python3 scripts/fetch_status.py <저장할 경로>

GitHub Actions(.github/workflows/deploy.yml)가 실행한다. 토큰은 레포 Secrets 에만 둔다.
조회에 실패한 캐릭터는 지금 배포된 status.json 의 값을 그대로 쓴다. 그래서 점검 중에도 배포는 계속된다.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://open.api.nexon.com/maplestory/v1"
KST = timezone(timedelta(hours=9))


def warn(message):
    print(f"::warning::{message}")


def call(path, key, **params):
    request = urllib.request.Request(
        f"{API}{path}?{urllib.parse.urlencode(params)}", headers={"x-nxopen-api-key": key})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def fetch_character(name, key):
    ocid = call("/id", key, character_name=name)["ocid"]
    basic = call("/character/basic", key, ocid=ocid)
    stats = call("/character/stat", key, ocid=ocid)["final_stat"]
    power = next(s["stat_value"] for s in stats if s["stat_name"] == "전투력")
    return {
        "level": int(basic["character_level"]),
        "exp": float(basic["character_exp_rate"]),
        "power": int(power),
        "time": datetime.now(KST).isoformat(timespec="minutes"),
    }


def load_previous(site_url):
    try:
        with urllib.request.urlopen(site_url + "status.json", timeout=15) as response:
            previous = json.load(response)
        return previous if isinstance(previous, dict) else {}
    except (OSError, ValueError):
        return {}


def main():
    if len(sys.argv) != 2:
        sys.exit("사용법: fetch_status.py <저장할 경로>")
    key = os.environ.get("NEXON_API_KEY", "").strip()
    names = [c["name"] for c in json.loads((ROOT / "data/characters.json").read_text(encoding="utf-8"))]
    site_url = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))["url"]
    previous = load_previous(site_url)

    if not key:
        warn("NEXON_API_KEY 가 없어 조회를 건너뜁니다")
    result = {}
    for name in names:
        if key:
            try:
                result[name] = fetch_character(name, key)
                continue
            except urllib.error.HTTPError as error:
                warn(f"{name} 조회 실패: HTTP {error.code}")
            except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
                warn(f"{name} 조회 실패: {type(error).__name__}")
        if name in previous:
            result[name] = previous[name]

    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if key and key in text:
        sys.exit("status.json 에 토큰이 섞여 있어 중단합니다")
    Path(sys.argv[1]).write_text(text, encoding="utf-8")
    print(f"status.json 저장: {len(result)}명")


if __name__ == "__main__":
    main()
