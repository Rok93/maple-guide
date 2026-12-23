---
name: maple-deploy
description: 메이플 공략집을 GitHub Pages에 배포한다. "배포해줘", "사이트에 반영해줘", "push 해줘" 같은 요청에 사용한다. 빌드 확인, 개인정보 검사, 커밋, push, 반영 확인까지 진행한다.
---

# maple-deploy

## 절차

1. **빌드 확인**: `python3 scripts/build.py`를 실행한다.
2. **개인정보 검사**: `bash scripts/pii_check.sh`. 실패하면 걸린 내용을 고치고 다시 검사한다. 검사를 건너뛰거나 금지 단어 목록을 줄여서 통과시키지 않는다.
3. **변경 내용 제시**: `git status --short`와 `git diff --stat`, 그리고 본문에서 바뀐 문장을 사용자에게 보여준다. 디자인을 고쳤다면 화면을 캡처해 직접 확인한다.
4. **승인 받기**: push는 공개 배포다. 사용자가 이번 요청에서 배포를 명시했더라도 3번 내용을 보여준 뒤 진행한다.
5. **커밋**: 바꾼 파일만 `git add`로 지정해 커밋한다. 메시지는 영어로 간결하게 쓴다.
6. **push**: `bash scripts/push.sh`. 이 스크립트만 쓴다. `gh auth switch`는 쓰지 않는다.
7. **반영 확인**: `bash scripts/verify_live.sh`. 반영되지 않으면 원인을 확인하고 그대로 보고한다.
8. **보고**: 배포 주소와 반영 여부를 알린다.
