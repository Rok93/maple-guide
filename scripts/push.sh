#!/bin/bash
# 검사 통과 후 Rok93 계정으로 push 한다. 커밋은 미리 해 둔다.
# gh 의 활성 계정은 바꾸지 않고, Rok93 토큰만 이 명령에 한해 쓴다.
set -eu
cd "$(dirname "$0")/.."

python3 scripts/build.py --check
bash scripts/pii_check.sh

if [ -n "$(git status --porcelain)" ]; then
  echo "커밋하지 않은 변경이 있습니다. 먼저 커밋하세요."; git status --short; exit 1
fi

GH_TOKEN="$(gh auth token --user Rok93)" \
  git -c credential.helper= -c credential.helper='!gh auth git-credential' push origin main
echo "push 완료. 반영 확인: bash scripts/verify_live.sh"
