#!/usr/bin/env bash
# Installs the 3 tools codreview orchestrates. Safe to re-run; each step
# reports success/failure instead of silently continuing on error.
set -uo pipefail

ok=()
failed=()

echo "== Open Code Review (OCR) =="
if command -v npm >/dev/null 2>&1; then
    if npm install -g @alibaba-group/open-code-review; then
        ok+=("ocr")
    else
        failed+=("ocr (npm install failed)")
    fi
else
    failed+=("ocr (npm not found)")
fi

echo "== reviewdog =="
if curl -sfL https://raw.githubusercontent.com/reviewdog/reviewdog/master/install.sh \
    | sh -s -- -b "$HOME/.local/bin"; then
    ok+=("reviewdog")
else
    failed+=("reviewdog (install script failed)")
fi

echo "== PR-Agent =="
if command -v pip3 >/dev/null 2>&1; then
    if pip3 install --user pr-agent; then
        ok+=("pr-agent")
    else
        failed+=("pr-agent (pip install failed)")
    fi
else
    failed+=("pr-agent (pip3 not found)")
fi

echo
echo "===== 설치 결과 ====="
printf '성공: %s\n' "${ok[*]:-없음}"
printf '실패: %s\n' "${failed[*]:-없음}"

if [ ${#failed[@]} -gt 0 ]; then
    echo
    echo "일부 도구가 설치되지 않았습니다. review.py는 설치된 것만 사용하고, 나머지는 건너뛴 이유를 보고합니다."
fi
