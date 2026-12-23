#!/bin/bash
# 공개 레포에 개인정보가 들어가지 않았는지 검사한다. 하나라도 걸리면 exit 1.
#   1) 이메일 주소, 휴대폰 번호 (형식 검사)
#   2) .pii-denylist 에 적힌 단어 (실명·회사명 등. 이 파일은 로컬 전용이고 커밋하지 않는다)
#   3) 커밋 작성자 이메일이 GitHub noreply 주소인지
set -u
cd "$(dirname "$0")/.."

fail=0
files=$(git ls-files -co --exclude-standard | grep -v -E '\.(png|jpg|jpeg|gif|webp|ico|woff2?)$')

report() { echo "[개인정보 검사 실패] $1"; fail=1; }

hits=$(echo "$files" | xargs grep -n -I -E -o '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' 2>/dev/null \
  | grep -v -E '@users\.noreply\.github\.com|noreply@anthropic\.com')
[ -n "$hits" ] && report "이메일 주소" && echo "$hits"

hits=$(echo "$files" | xargs grep -n -I -E '01[016789][- ]?[0-9]{3,4}[- ]?[0-9]{4}' 2>/dev/null)
[ -n "$hits" ] && report "휴대폰 번호" && echo "$hits"

if [ -f .pii-denylist ]; then
  terms=$(grep -v -E '^\s*(#|$)' .pii-denylist)
  if [ -n "$terms" ]; then
    hits=$(echo "$files" | xargs grep -n -I -i -F -f <(echo "$terms") 2>/dev/null)
    [ -n "$hits" ] && report "금지 단어 (.pii-denylist)" && echo "$hits"
  fi
else
  echo "[주의] .pii-denylist 가 없어 실명·회사명 검사는 건너뜁니다. CLAUDE.md 의 '처음 설정' 참고."
fi

email=$(git config user.email || true)
case "$email" in
  *@users.noreply.github.com) ;;
  *) report "git user.email 이 GitHub noreply 주소가 아닙니다 (현재 값은 출력하지 않음)" ;;
esac

[ "$fail" -eq 0 ] && echo "개인정보 검사 통과"
exit "$fail"
