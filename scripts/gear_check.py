"""낀 장비를 공략집 목표(content/35-gear.md)와 비교한다. 외부 호출 없는 순수 계산.

evaluate(장비 목록, 세트 목록, 주스탯, 공격력|마력) -> [{"name", "ok", "min", "text"}, ...]
ok 는 권장 기준 통과, min 은 권장에는 못 미치지만 최소 기준은 통과했다는 뜻이다.
목표를 바꾸면 content/35-gear.md 도 같이 고친다. 결과 순서가 화면에 보이는 우선순위다.
"""
import re

GRADES = ["레어", "에픽", "유니크", "레전드리"]
DAWN_RING = "여명의 가디언 엔젤 링"
EVENT_RING_BEST, EVENT_RING_MIN = 21, 18  # 레전드리 주스탯 %
# 이벤트 링이 아닌 반지. 특수 스킬 반지는 special_ring_level 로 따로 거른다
NOT_EVENT_RINGS = {DAWN_RING, "가디언 엔젤 링", "실버블라썸 링", "고귀한 이피아의 반지", "거대한 공포", "마이스터링"}


def grade_at_least(grade, target):
    return grade in GRADES and GRADES.index(grade) >= GRADES.index(target)


def percent_lines(item, prefix, names):
    """잠재 세 줄 중 이름이 names 에 있는 % 옵션의 수치 목록."""
    values = []
    for i in (1, 2, 3):
        match = re.fullmatch(r"(.+?)\s*:?\s*\+(\d+)%", (item.get(f"{prefix}_{i}") or "").strip())
        if match and match.group(1) in names:
            values.append(int(match.group(2)))
    return values


def number(value):
    return int(value or 0)


def result(name, problems, done, minimum=False):
    return {"name": name, "ok": not problems, "min": bool(problems) and minimum, "text": " / ".join(problems) or done}


def check_emblem(items, attack):
    item = next((i for i in items if i["item_equipment_slot"] == "엠블렘"), None)
    if not item:
        return result("엠블렘", ["착용 안 함"], "")
    problems = []
    upper = percent_lines(item, "potential_option", {attack})
    lower = percent_lines(item, "additional_potential_option", {attack})
    if not grade_at_least(item.get("potential_option_grade"), "유니크"):
        problems.append(f"윗잠재 {item.get('potential_option_grade') or '없음'} → 유니크")
    elif max(upper, default=0) < 9:
        problems.append(f"윗잠재에 {attack} 9% 한 줄")
    if not grade_at_least(item.get("additional_potential_option_grade"), "에픽"):
        problems.append(f"에디셔널 {item.get('additional_potential_option_grade') or '없음'} → 에픽")
    elif max(lower, default=0) < 6:
        problems.append(f"에디셔널에 {attack} 6% 한 줄")
    return result("엠블렘", problems, f"{attack} 윗잠재 {sum(upper)}%, 에디셔널 {sum(lower)}%")


def check_special_ring(rings):
    levels = [number(r.get("special_ring_level")) for r in rings]
    best = max(levels, default=0)
    problems = [] if best >= 4 else [f"{best}레벨 → 4레벨" if best else "착용 안 함"]
    return result("특수 스킬 반지", problems, f"{best}레벨")


def check_event_rings(rings, stat):
    events = [r for r in rings
              if not number(r.get("special_ring_level")) and r["item_name"] not in NOT_EVENT_RINGS]
    problems = []
    if len(events) < 2:
        problems.append(f"{len(events)}개 착용 → 2개")
    minimum = len(events) >= 2
    # 목표에 가까운 2개만 본다
    scored = sorted(((sum(percent_lines(r, "potential_option", {stat, "올스탯"})), r) for r in events),
                    key=lambda pair: -pair[0])[:2]
    for total, ring in scored:
        if not grade_at_least(ring.get("potential_option_grade"), "레전드리") or total < EVENT_RING_BEST:
            grade = ring.get("potential_option_grade") or "잠재 없음"
            minimum = minimum and grade_at_least(grade, "레전드리") and total >= EVENT_RING_MIN
            problems.append(f"{ring['item_name']} {grade} {stat} {total}% (권장 레전드리 {EVENT_RING_BEST}%, 최소 {EVENT_RING_MIN}%)")
    return result("이벤트 링 2개", problems, f"둘 다 레전드리 {stat} {EVENT_RING_BEST}% 이상", minimum)


def check_named(items, slot, target):
    item = next((i for i in items if i["item_equipment_slot"] == slot), None)
    problems = [] if item and item["item_name"] == target else [f"{item['item_name'] if item else '착용 안 함'} → {target}"]
    return item, problems


def check_set(sets, keyword, target):
    count = max((number(s.get("total_set_count")) for s in sets if keyword in (s.get("set_name") or "")), default=0)
    return result(f"{keyword} {target}세트", [] if count >= target else [f"지금 {count}개"], f"{count}개 착용")


def check_dawn_ring(rings):
    ring = next((r for r in rings if r["item_name"] == DAWN_RING), None)
    if not ring:
        return result("여명 링", ["착용 안 함"], "")
    problems = []
    left = number(ring.get("scroll_upgradeable_count"))
    if left:
        problems.append(f"주문서 {left}칸 남음")
    if number(ring.get("starforce")) < 17:
        problems.append(f"스타포스 {number(ring.get('starforce'))}성 → 17성")
    if not grade_at_least(ring.get("potential_option_grade"), "유니크"):
        problems.append(f"윗잠재 {ring.get('potential_option_grade') or '없음'} → 유니크")
    return result("여명 링", problems, "주문서, 17성, 유니크 완료")


def evaluate(items, sets, stat, attack):
    rings = [i for i in items if i["item_equipment_slot"].startswith("반지")]
    _, pocket = check_named(items, "포켓 아이템", "핑크빛 성배")
    heart_item, heart = check_named(items, "기계 심장", "페어리 하트")
    if not heart and number(heart_item.get("scroll_upgradeable_count")):
        heart = [f"주문서 {number(heart_item['scroll_upgradeable_count'])}칸 남음"]
    return [
        check_emblem(items, attack),
        check_special_ring(rings),
        check_event_rings(rings, stat),
        result("포켓", pocket, "핑크빛 성배"),
        check_set(sets, "여명", 2),
        check_set(sets, "보스 장신구", 9),
        check_dawn_ring(rings),
        result("하트", heart, "페어리 하트, 주문서 완료"),
    ]
