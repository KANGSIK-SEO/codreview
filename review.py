#!/usr/bin/env python3
"""
review.py -- run whichever of the 3 codreview tools are actually installed
against a local git repository, and write one combined report.

This only detects and reports. It never edits files, commits, or pushes --
that is a deliberate choice: letting a script silently "fix" code makes it
impossible to tell what changed and why. Read the report yourself (or ask
Claude Code to), then request fixes explicitly.

Usage:
    python3 review.py /path/to/finished/project
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def run(cmd: list[str], cwd: Path, timeout: int = 180) -> str:
    try:
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout,
        )
        return (result.stdout or "") + (result.stderr or "")
    except subprocess.TimeoutExpired:
        return f"(timed out after {timeout}s)"
    except FileNotFoundError as exc:
        return f"(failed to run: {exc})"


def run_ocr(target: Path) -> tuple[bool, str]:
    if not have("ocr"):
        return False, "건너뜀: `ocr` 명령을 찾을 수 없음 (install.sh로 설치 필요)"
    output = run(["ocr", "scan"], cwd=target)
    return True, output


def run_reviewdog(target: Path) -> tuple[bool, str]:
    if not have("reviewdog"):
        return False, "건너뜀: `reviewdog` 명령을 찾을 수 없음 (install.sh로 설치 필요)"
    if not have("ruff"):
        return False, "건너뜀: reviewdog에 입력을 줄 린터(`ruff`)가 없음 -- pip install ruff"
    if not any(target.rglob("*.py")):
        return False, "건너뜀: 대상 저장소에 .py 파일이 없음 (reviewdog 설정은 Python 기준)"

    ruff_output = run(
        ["ruff", "check", ".", "--output-format", "checkstyle"], cwd=target,
    )
    try:
        rd = subprocess.run(
            ["reviewdog", "-f=checkstyle", "-reporter=local", "-diff="],
            input=ruff_output, cwd=target, capture_output=True, text=True, timeout=60,
        )
        return True, (rd.stdout or "") + (rd.stderr or "")
    except Exception as exc:  # noqa: BLE001 -- report, don't crash the whole run
        return True, f"reviewdog 실행 실패: {exc}\n(ruff 원본 출력)\n{ruff_output}"


def run_pr_agent(target: Path) -> tuple[bool, str]:
    # PR-Agent reviews an actual open GitHub/GitLab PR, not an arbitrary local
    # checkout -- there is no local-repo mode worth pretending to run here.
    return False, (
        "건너뜀: PR-Agent는 실제 열려 있는 Pull Request를 대상으로 동작합니다. "
        "PR을 올린 뒤 `pr-agent --pr_url=<PR 주소> review`로 따로 실행하세요."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("target", help="리뷰할 git 저장소 경로")
    parser.add_argument("--out", default="review_report.md")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not (target / ".git").exists():
        print(f"[review] {target} 는 git 저장소가 아닙니다 (.git 없음)")
        raise SystemExit(1)

    sections = []
    for name, fn in (("Open Code Review", run_ocr), ("reviewdog", run_reviewdog), ("PR-Agent", run_pr_agent)):
        print(f"[review] running {name}...")
        ran, output = fn(target)
        status = "실행됨" if ran else "건너뜀"
        sections.append(f"## {name} ({status})\n\n```\n{output.strip()}\n```\n")

    report = f"# codreview 결과 -- {target}\n\n" + "\n".join(sections)
    out_path = target / args.out
    out_path.write_text(report)

    ran_count = sum(1 for s in sections if "(실행됨)" in s)
    print(f"\n[review] {ran_count}/3개 도구 실행됨. 리포트: {out_path}")
    print("[review] 이 스크립트는 코드를 고치지 않습니다. 리포트를 읽고 수정은 별도로 요청하세요.")


if __name__ == "__main__":
    main()
