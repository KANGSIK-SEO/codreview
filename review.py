#!/usr/bin/env python3
"""
review.py -- run the codreview tools against a local git repository and
write one combined report.

Fully open-source / local-first by default:
    - reviewdog   : deterministic linting (ruff), no AI, no API key.
    - verify_repo : autonomous_coding_agent's 6-model local-Ollama LLM
                    cross-review (README-vs-code, logical bugs, efficiency).

Optional, off unless configured (both need something outside pure open
source to actually run):
    - OCR (alibaba/open-code-review): tries pointing it at a local Ollama
      endpoint first (OCR_LLM_URL=http://localhost:11434/v1) so it stays
      open-source-based -- this local-Ollama wiring is UNVERIFIED (OCR's
      own docs confirm custom OpenAI-compatible providers exist, but not
      that a local Ollama endpoint specifically works). If that fails and
      no paid API key is configured, it's skipped rather than silently
      using a cloud model.
    - PR-Agent: needs an actual open PR, skipped for local-repo review.

This only detects and reports. It never edits files, commits, or pushes --
that is a deliberate choice: letting a script silently "fix" code makes it
impossible to tell what changed and why. Read the report yourself (or ask
Claude Code to), then request fixes explicitly.

Usage:
    python3 review.py /path/to/finished/project
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

AUTONOMOUS_AGENT_DIR = Path.home() / "Downloads" / "autonomous_coding_agent"


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def run(cmd: list[str], cwd: Path, timeout: int = 180, env: dict | None = None) -> str:
    try:
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env,
        )
        return (result.stdout or "") + (result.stderr or "")
    except subprocess.TimeoutExpired:
        return f"(timed out after {timeout}s)"
    except FileNotFoundError as exc:
        return f"(failed to run: {exc})"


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


def run_verify_repo(target: Path) -> tuple[bool, str]:
    script = AUTONOMOUS_AGENT_DIR / "verify_repo.py"
    if not script.exists():
        return False, f"건너뜀: {script} 를 찾을 수 없음"
    if not have("ollama"):
        return False, "건너뜀: `ollama` 명령을 찾을 수 없음 (로컬 LLM 서버 필요 -- https://ollama.com)"
    # verify_repo.py clones its "url" argument -- git clone accepts a plain
    # local path too, so passing the target directory works without edits.
    output = run(["python3", str(script), str(target)], cwd=script.parent, timeout=900)
    return True, output


def run_ocr(target: Path) -> tuple[bool, str]:
    if not have("ocr"):
        return False, "건너뜀: `ocr` 명령을 찾을 수 없음 (install.sh로 설치 필요)"
    if not have("ollama"):
        return False, (
            "건너뜀: 로컬 Ollama가 없어서 오픈소스 모델로 OCR을 돌릴 수 없음 "
            "(유료 API 키 모드는 기본적으로 사용하지 않음)"
        )
    env = os.environ.copy()
    env.setdefault("OCR_LLM_URL", "http://localhost:11434/v1")
    env.setdefault("OCR_LLM_MODEL", "qwen2.5-coder:7b")
    env.setdefault("OCR_LLM_TOKEN", "local-ollama-no-key-needed")
    output = run(["ocr", "scan"], cwd=target, env=env)
    note = (
        "\n\n(참고: OCR_LLM_URL을 로컬 Ollama(http://localhost:11434/v1)로 지정해서 시도했습니다. "
        "이 연결이 실제로 동작하는지는 검증되지 않았습니다 -- 위 출력이 에러라면 이 설정 방식이 "
        "안 맞는 것이니 그대로 건너뛴 것으로 보면 됩니다.)"
    )
    return True, output + note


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

    tools = (
        ("reviewdog (오픈소스, 결정론적)", run_reviewdog),
        ("verify_repo (오픈소스, 로컬 Ollama 6모델)", run_verify_repo),
        ("Open Code Review (실험적 -- 로컬 Ollama 연결 시도)", run_ocr),
        ("PR-Agent (PR 전용, 로컬 리뷰 해당 없음)", run_pr_agent),
    )

    sections = []
    for name, fn in tools:
        print(f"[review] running {name}...")
        ran, output = fn(target)
        status = "실행됨" if ran else "건너뜀"
        sections.append(f"## {name} ({status})\n\n```\n{output.strip()}\n```\n")

    report = f"# codreview 결과 -- {target}\n\n" + "\n".join(sections)
    out_path = target / args.out
    out_path.write_text(report)

    ran_count = sum(1 for s in sections if "(실행됨)" in s)
    print(f"\n[review] {ran_count}/{len(tools)}개 도구 실행됨. 리포트: {out_path}")
    print("[review] 이 스크립트는 코드를 고치지 않습니다. 리포트를 읽고 수정은 별도로 요청하세요.")


if __name__ == "__main__":
    main()
