#!/usr/bin/env python3
"""넥슨 오픈 API 에서 캐릭터 현황을 받아 status.json 을 만든다. 외부 라이브러리 없음.

  NEXON_API_KEY=... python3 scripts/fetch_status.py <저장할 경로>

GitHub Actions(.github/workflows/deploy.yml)가 실행한다. 토큰은 레포 Secrets 에만 둔다.
조회에 실패한 캐릭터는 지금 배포된 status.json 의 값을 그대로 쓴다. 그래서 점검 중에도 배포는 계속된다.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from gear_check import evaluate

ROOT = Path(__file__).resolve().parent.parent
API = "https://open.api.nexon.com/maplestory/v1"
KST = timezone(timedelta(hours=9))
HISTORY_DAYS = 29  # 넥슨 약관: 받은 데이터는 30일 안에 갱신해야 한다. 오늘 값까지 30일
HISTORY_MAX_FAILURES = 3


def warn(message):
    print(f"::warning::{message}")


def call(path, key, **params):
    time.sleep(0.25)  # 개발용 토큰은 초당 5건까지
    request = urllib.request.Request(
        f"{API}{path}?{urllib.parse.urlencode(params)}", headers={"x-nxopen-api-key": key})
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def fetch_numbers(ocid, key, **date):
    basic = call("/character/basic", key, ocid=ocid, **date)
    level, exp = int(basic["character_level"]), float(basic["character_exp_rate"])
    stats = call("/character/stat", key, ocid=ocid, **date)["final_stat"]
    power = next(s["stat_value"] for s in stats if s["stat_name"] == "전투력")
    return {"level": level, "exp": exp, "power": int(power)}


def fetch_status(ocid, key):
    return {**fetch_numbers(ocid, key), "time": datetime.now(KST).isoformat(timespec="minutes")}


def history_dates(now, season_start):
    """기록할 날짜들. 어제 값은 오늘 오전 2시부터 조회되므로 그 전에는 그제까지만 본다."""
    last = (now - timedelta(hours=26)).date()
    first = max(date.fromisoformat(season_start), now.date() - timedelta(days=HISTORY_DAYS))
    return [(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)]


def fetch_history(name, ocid, key, old, dates):
    """날짜별 기록. 이미 있는 날은 그대로 쓰고 빠진 날만 최근 날짜부터 채운다.
    캐릭터를 만들기 전 날짜는 조회되지 않으므로 몇 번 실패하면 멈춘다."""
    days = {row["date"]: row for row in old if row.get("date") in dates}
    failures = 0
    for day in sorted(set(dates) - set(days), reverse=True):
        try:
            days[day] = {"date": day, **fetch_numbers(ocid, key, date=day)}
        except (OSError, ValueError, KeyError, TypeError, StopIteration) as error:
            failures += 1
            print(f"{name} {day} 기록 없음: {type(error).__name__}")
            if failures >= HISTORY_MAX_FAILURES:
                break
    return [days[day] for day in sorted(days)]


def fetch_gear(ocid, key, character):
    equipment = call("/character/item-equipment", key, ocid=ocid)["item_equipment"]
    sets = call("/character/set-effect", key, ocid=ocid)["set_effect"]
    if not equipment:
        raise ValueError("장비 목록이 비어 있음")
    return evaluate(equipment, sets, character["stat"], character["attack"])


def attempt(label, fetch):
    """실패하면 경고만 남기고 None. 하나가 실패해도 나머지는 계속한다."""
    try:
        return fetch()
    except urllib.error.HTTPError as error:
        warn(f"{label} 조회 실패: HTTP {error.code}")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration) as error:
        warn(f"{label} 조회 실패: {type(error).__name__}")
    return None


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
    characters = json.loads((ROOT / "data/characters.json").read_text(encoding="utf-8"))
    site = json.loads((ROOT / "data/site.json").read_text(encoding="utf-8"))
    previous = load_previous(site["url"])
    dates = history_dates(datetime.now(KST), site["season_start"])

    if not key:
        warn("NEXON_API_KEY 가 없어 조회를 건너뜁니다")
    result = {}
    for character in characters:
        name = character["name"]
        old = previous.get(name) or {}
        status, gear, history = None, None, old.get("history") or []
        ocid = attempt(name, lambda: call("/id", key, character_name=name)["ocid"]) if key else None
        if ocid:
            status = attempt(f"{name} 현황", lambda: fetch_status(ocid, key))
            gear = attempt(f"{name} 장비", lambda: fetch_gear(ocid, key, character))
            history = fetch_history(name, ocid, key, history, dates)
        # 새 값이 없으면 지금 배포된 값을 쓴다
        status = status or {k: v for k, v in old.items() if k not in ("gear", "history")}
        gear = gear or old.get("gear")
        if status:
            extra = {"gear": gear, "history": history}
            result[name] = {**status, **{k: v for k, v in extra.items() if v}}

    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if key and key in text:
        sys.exit("status.json 에 토큰이 섞여 있어 중단합니다")
    Path(sys.argv[1]).write_text(text, encoding="utf-8")
    print(f"status.json 저장: {len(result)}명")


if __name__ == "__main__":
    main()
