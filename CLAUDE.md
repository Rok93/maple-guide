# maple-guide

메이플스토리 육성 공략 메모를 정리해 GitHub Pages로 공개하는 레포.
배포 주소: https://rok93.github.io/maple-guide/

## 구조

| 경로 | 역할 |
|---|---|
| `content/*.md` | 공략 본문. 파일 하나가 페이지의 창(섹션) 하나. 파일명 앞 숫자가 표시 순서 |
| `data/site.json` | 제목, 부제, 기준일(`updated`), 배포 주소, 성장 기록을 시작할 날(`season_start`) |
| `data/characters.json` | 캐릭터 목록. `label`은 화면 표시, `name`은 사이트 조회에 쓰는 실제 닉네임, `stat`·`attack`은 템 세팅 진단에 쓰는 주스탯과 공격력/마력 |
| `data/sites.json` | 링크. `character`는 `{name}` 자리에 닉네임이 들어가는 링크, `general`은 고정 링크 |
| `data/tiers.json` | 현황 카드의 "도전 권장 전투력". `content/15-tier.md` 표의 초보 기준과 같아야 한다 |
| `content/20-weekly.md`의 보스 전투력 컷 표 | "지금 잡을 수 있는 보스" 판정에도 쓴다. 표 제목줄과 `1,900만` 형식을 유지한다 |
| `templates/page.html` | 디자인(CSS)과 페이지 뼈대. 디자인은 여기서만 고친다 |
| `scripts/build.py` | 위 셋을 합쳐 `index.html` 생성. 외부 라이브러리 없음 |
| `scripts/fetch_status.py` | 넥슨 오픈 API로 레벨·경험치·전투력·장비를 받아 `status.json` 생성. 날짜별 기록(`history`, 최근 30일)은 빠진 날을 스스로 채운다. GitHub Actions에서만 실행한다 |
| `scripts/gear_check.py` | 낀 장비를 목표와 비교하는 규칙. 목표는 `content/35-gear.md` 표와 같아야 한다 |
| `.github/workflows/deploy.yml` | push 때와 매시 7분 예약(GitHub 사정으로 실제로는 5~7시간 간격)에 `index.html`과 `status.json`을 배포 |
| `index.html` | 생성 결과물. **직접 고치지 않는다** |

## 명령

```bash
python3 scripts/build.py           # index.html 생성
python3 scripts/build.py --check   # 최신인지 검사
bash scripts/pii_check.sh          # 개인정보 검사
bash scripts/push.sh               # 검사 후 push (커밋은 미리)
bash scripts/verify_live.sh        # 배포 반영 확인
```

## 본문 작성 규칙

- 지원 문법은 `scripts/build.py` 상단 주석에 적힌 것이 전부다. 그 밖의 문법이 필요하면 스크립트를 먼저 고친다.
- 페이지는 탭으로 나뉜다. 탭 목록은 `data/site.json`의 `tabs`이고, 본문 머리말에 `tab: boss`처럼 적으면 그 탭에 들어간다. 안 적으면 첫 탭(육성 공략)이다. 보스별 공략은 `content/boss-*.md`로 만들어 `tab: boss`를 준다.
- 머리말에 `id`, `title`, `nav`가 필수다. 육성 순서처럼 단계 배지가 필요하면 `kind: steps`를 넣고 항목을 `**제목**: 설명` 형태로 쓴다.
- 게임 정보는 패치로 바뀐다. 시점이 중요한 내용은 본문에 날짜를 적고, 내용을 고치면 `data/site.json`의 `updated`도 같이 고친다.
- 확인되지 않은 내용은 사실처럼 쓰지 않는다. `content/90-todo.md`(아직 모르는 것)에 둔다.
- 루미너스 캐릭터는 실제 닉네임이 `늙은EI`(대문자 I)이고 표시만 `늙은Ei`로 둔다. 히어로 캐릭터 `늙은El`(소문자 L)과 눈으로 구분하기 위해 일부러 다르게 둔 것이므로 맞추지 않는다.
- 새 사이트 링크는 접속해서 맞는 사이트인지 확인한 뒤 넣는다.

## 공개 레포 규칙 (완화하지 않는다)

- 이 레포와 배포 사이트는 누구나 볼 수 있다. 실명, 회사·소속, 이메일, 전화번호, 대화 원문, 가족에 관한 언급을 넣지 않는다. 게임 닉네임은 넣어도 된다.
- 출처는 "지인에게 들은 조언" 수준으로만 적는다. 누가 말했는지는 적지 않는다.
- 커밋 전에 `scripts/pii_check.sh`가 통과해야 한다. pre-commit 훅이 강제한다.
- 커밋 작성자는 `Rok93`의 GitHub noreply 주소만 쓴다. push는 `scripts/push.sh`로만 한다. `gh auth switch`로 활성 계정을 바꾸지 않는다.
- 넥슨 API 토큰은 레포 Secrets의 `NEXON_API_KEY`에만 둔다. 파일, 페이지, 로그, 대화에 적지 않는다. `status.json`은 레포에 커밋하지 않는다.
- push는 공개 배포다. 바뀌는 내용을 사용자에게 보여주고 승인을 받은 뒤에 한다.

## 디자인 규칙

- 분위기는 메이플풍(하늘, 잔디, 주황색 창, 메이플스토리 서체)이되, 게임의 이미지·로고·캐릭터 등 공식 그림은 쓰지 않는다. 단풍잎과 장식은 직접 그린 것만 쓴다.
- 글꼴은 넥슨이 무료 배포하는 메이플스토리 서체를 CDN으로 불러온다.
- 디자인을 고치면 밝은 화면과 어두운 화면, 모바일 폭을 모두 확인한다.

## 처음 설정 (새로 clone 했을 때)

```bash
git config core.hooksPath .githooks
git config user.name "Rok93"
git config user.email "47850258+Rok93@users.noreply.github.com"
```

`.pii-denylist` 파일을 레포 최상위에 만들고, 공개되면 안 되는 단어(실명, 회사명 등)를 한 줄에 하나씩 적는다. 이 파일은 `.gitignore`에 있어 커밋되지 않는다.

## 스킬

- `/maple-update`: 새 정보(대화 링크, 붙여넣은 글, 이미지)를 받아 본문 반영안을 만든다.
- `/maple-deploy`: 빌드, 검사, 커밋, push, 반영 확인까지 진행한다.
