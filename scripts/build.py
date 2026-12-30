#!/usr/bin/env python3
"""content/*.md + data/*.json + templates/page.html -> index.html

외부 라이브러리 없이 동작한다. 같은 입력이면 항상 같은 index.html 이 나온다.

  python3 scripts/build.py          # index.html 생성
  python3 scripts/build.py --check  # index.html 이 최신인지 검사만 (다르면 exit 1)

지원하는 마크다운 문법 (이것만 지원한다):
  ### 소제목 / 문단 / - 목록 / 1. 번호 목록 / | 표 | / > 참고 문구
  **굵게** / [글자](주소)
머리말(front matter) 키: id, title, nav, kind(steps 만 지원), tab(data/site.json 의 tabs 중 하나. 없으면 첫 탭)
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
DATA_DIR = ROOT / "data"
TEMPLATE = ROOT / "templates" / "page.html"
OUTPUT = ROOT / "index.html"

REQUIRED_KEYS = ("id", "title", "nav")
BOSS_TABLE_HEAD = "| 보스 | 전투력 컷 | 메린이 컷 |"


def fail(message):
    sys.exit(f"build 실패: {message}")


def inline(text):
    """굵게와 링크만 변환한다. 나머지는 전부 이스케이프한다."""
    out = html.escape(text, quote=False)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        r'<a href="\2" target="_blank" rel="noopener">\1</a>',
        out,
    )
    return out


def parse_front_matter(path):
    lines = path.read_text(encoding="utf-8").split("\n")
    if not lines or lines[0].strip() != "---":
        fail(f"{path.name}: 첫 줄이 --- 가 아닙니다")
    try:
        end = lines.index("---", 1)
    except ValueError:
        fail(f"{path.name}: 머리말을 닫는 --- 가 없습니다")
    meta = {}
    for line in lines[1:end]:
        if not line.strip():
            continue
        key, sep, value = line.partition(":")
        if not sep:
            fail(f"{path.name}: 머리말 형식 오류 -> {line}")
        meta[key.strip()] = value.strip()
    for key in REQUIRED_KEYS:
        if not meta.get(key):
            fail(f"{path.name}: 머리말에 {key} 가 없습니다")
    return meta, lines[end + 1:]


def split_blocks(lines):
    blocks, current = [], []
    for line in lines:
        if line.strip():
            current.append(line.rstrip())
        elif current:
            blocks.append(current)
            current = []
    if current:
        blocks.append(current)
    return blocks


def render_table(block, name):
    rows = [[cell.strip() for cell in line.strip().strip("|").split("|")] for line in block]
    if len(rows) < 2 or not all(re.fullmatch(r":?-+:?", cell) for cell in rows[1]):
        fail(f"{name}: 표의 둘째 줄은 |---|---| 형태여야 합니다")
    head, body = rows[0], rows[2:]
    out = ['<div class="table-wrap"><table>']
    out.append("<tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>")
    for row in body:
        if len(row) != len(head):
            fail(f"{name}: 표의 칸 수가 맞지 않습니다 -> {' | '.join(row)}")
        out.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>")
    out.append("</table></div>")
    return "\n".join(out)


def render_step(text, name):
    match = re.fullmatch(r"\*\*(.+?)\*\*:\s*(.+)", text)
    if not match:
        fail(f"{name}: steps 항목은 '**제목**: 설명' 형태여야 합니다 -> {text}")
    title, desc = match.groups()
    return f"<li><strong>{inline(title)}</strong><span>{inline(desc)}</span></li>"


def render_block(block, kind, name):
    first = block[0]
    if first.startswith("### "):
        return f"<h3>{inline(first[4:])}</h3>"
    if first.startswith("|"):
        return render_table(block, name)
    if all(line.startswith("> ") for line in block):
        return f'<p class="note">{inline(" ".join(line[2:] for line in block))}</p>'
    if all(line.startswith("- ") for line in block):
        items = "\n".join(f"<li>{inline(line[2:])}</li>" for line in block)
        return f"<ul>\n{items}\n</ul>"
    if all(re.match(r"\d+\. ", line) for line in block):
        texts = [re.sub(r"^\d+\. ", "", line) for line in block]
        if kind == "steps":
            items = "\n".join(render_step(text, name) for text in texts)
            return f'<ol class="steps">\n{items}\n</ol>'
        items = "\n".join(f"<li>{inline(text)}</li>" for text in texts)
        return f"<ol>\n{items}\n</ol>"
    return f"<p>{inline(' '.join(block))}</p>"


def render_section(path):
    meta, body_lines = parse_front_matter(path)
    kind = meta.get("kind", "")
    if kind not in ("", "steps"):
        fail(f"{path.name}: kind 는 steps 만 지원합니다")
    blocks = [render_block(b, kind, path.name) for b in split_blocks(body_lines)]
    section = (
        f'  <section id="{html.escape(meta["id"])}">\n'
        f'    <h2>{inline(meta["title"])}</h2>\n'
        f'    <div class="body">\n' + "\n".join(blocks) + "\n    </div>\n  </section>"
    )
    nav = f'    <a href="#{html.escape(meta["id"])}">{inline(meta["nav"])}</a>'
    return meta["id"], nav, section, meta.get("tab", "")


def load_json(name):
    try:
        return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        fail(f"data/{name}: {error}")


def parse_power(text, name):
    """'1,900만', '1억 5,000만', '1.5억' -> 숫자. '없음' -> None"""
    if text == "없음":
        return None
    match = re.fullmatch(r"(?:([\d.]+)억)?\s*(?:([\d,]+)만)?", text)
    if not text or not match:
        fail(f"{name}: 전투력을 읽을 수 없습니다 -> {text}")
    eok, man = match.groups()
    return round(float(eok or 0) * 10**8) + int((man or "0").replace(",", "")) * 10**4


def load_bosses():
    """본문의 보스 전투력 컷 표를 그대로 읽는다. 숫자를 두 곳에 적지 않기 위해서다."""
    path = CONTENT_DIR / "20-weekly.md"
    lines = path.read_text(encoding="utf-8").split("\n")
    try:
        start = lines.index(BOSS_TABLE_HEAD) + 2
    except ValueError:
        fail(f"{path.name}: '{BOSS_TABLE_HEAD}' 표가 없습니다")
    bosses = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        names, cut, beginner = [cell.strip() for cell in line.strip().strip("|").split("|")]
        cut, beginner = parse_power(cut, path.name), parse_power(beginner, path.name)
        if not cut:
            fail(f"{path.name}: 전투력 컷이 없습니다 -> {names}")
        bosses += [{"name": n.strip(), "cut": cut, "beginner": beginner or cut} for n in names.split(",")]
    return sorted(bosses, key=lambda b: (b["beginner"], b["cut"]))


def js_literal(value):
    # </script> 로 스크립트가 끊기지 않게 한다
    return json.dumps(value, ensure_ascii=False, indent=2).replace("</", "<\\/")


def build():
    site = load_json("site.json")
    characters = load_json("characters.json")
    sites = load_json("sites.json")
    tiers = load_json("tiers.json")

    for character in characters:
        if not all(character.get(key) for key in ("label", "name", "stat", "attack")):
            fail("data/characters.json: 각 항목에 label, name, stat, attack 이 필요합니다")
    for entry in sites.get("character", []):
        if "{name}" not in entry.get("url", ""):
            fail(f"data/sites.json: character 링크에 {{name}} 이 없습니다 -> {entry.get('title')}")

    files = sorted(CONTENT_DIR.glob("*.md"))
    if not files:
        fail("content/ 에 .md 파일이 없습니다")
    tabs = site.get("tabs") or []
    if not tabs or not all(t.get("id") and t.get("label") for t in tabs):
        fail("data/site.json: tabs 에 id 와 label 을 가진 항목이 하나 이상 필요합니다")
    tab_ids = [t["id"] for t in tabs]
    seen = {"sites", "status", "race", "bosses"} | {f"tab-{tab_id}" for tab_id in tab_ids}
    navs = {tab_id: [] for tab_id in tab_ids}
    sections = {tab_id: [] for tab_id in tab_ids}
    for path in files:
        section_id, nav, section, tab = render_section(path)
        tab = tab or tab_ids[0]
        if tab not in navs:
            fail(f"{path.name}: tab '{tab}' 은 data/site.json 의 tabs 에 없습니다")
        if section_id in seen:
            fail(f"{path.name}: id '{section_id}' 가 중복됩니다")
        seen.add(section_id)
        navs[tab].append(nav)
        sections[tab].append(section)
    for tab_id in tab_ids[1:]:
        if not sections[tab_id]:
            fail(f"data/site.json: 탭 '{tab_id}' 에 속한 content 파일이 없습니다")

    tab_buttons = "\n".join(
        f'    <button type="button" role="tab" data-tab="{html.escape(t["id"])}" '
        f'aria-selected="{"true" if i == 0 else "false"}">{html.escape(t["label"])}</button>'
        for i, t in enumerate(tabs)
    )
    other_panels = "\n\n".join(
        f'  <div class="panel" id="tab-{html.escape(tab_id)}" data-tab="{html.escape(tab_id)}" '
        f'role="tabpanel" hidden>\n  <nav>\n' + "\n".join(navs[tab_id]) + "\n  </nav>\n\n"
        + "\n\n".join(sections[tab_id]) + "\n  </div>"
        for tab_id in tab_ids[1:]
    )

    general = "\n".join(
        f'        <li><a href="{html.escape(s["url"])}" target="_blank" rel="noopener">'
        f'<b>{inline(s["title"])}</b><small>{inline(s["desc"])}</small></a></li>'
        for s in sites.get("general", [])
    )

    values = {
        "title": html.escape(site["title"]),
        "subtitle": html.escape(site["subtitle"]),
        "updated": html.escape(site["updated"]),
        "tabs": tab_buttons,
        "first_tab": html.escape(tab_ids[0]),
        "nav": "\n".join(navs[tab_ids[0]]),
        "other_panels": other_panels,
        "general_sites": general,
        "sections": "\n\n".join(sections[tab_ids[0]]),
        "characters_json": js_literal(characters),
        "tiers_json": js_literal(tiers),
        "bosses_json": js_literal(load_bosses()),
        "character_sites_json": js_literal(sites.get("character", [])),
    }
    page = TEMPLATE.read_text(encoding="utf-8")
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)] if m.group(1) in values
                  else fail(f"templates/page.html: 모르는 자리표시자 {m.group(0)}"), page)
    return page


def main():
    page = build()
    if "--check" in sys.argv[1:]:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != page:
            sys.exit("index.html 이 최신이 아닙니다. python3 scripts/build.py 를 실행하세요.")
        print("index.html 최신 상태")
        return
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"index.html 생성 완료 ({len(page):,}자)")


if __name__ == "__main__":
    main()
