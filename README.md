# codreview

내(강식)가 "codreview로 리뷰해"라고 말하면 꺼내 쓰는, 검증된 오픈소스 코드 리뷰 도구 3개를 모아둔 저장소입니다.

이 저장소 자체는 리뷰 엔진을 다시 구현하지 않습니다. 각 도구는 이미 잘 관리되는 원본 프로젝트가 있고, 여기서는 **설치 스크립트 + 어떤 상황에 뭘 쓸지 정리 + 하나로 묶어 돌리는 오케스트레이터(`review.py`)**만 둡니다.

## 들어있는 3개 도구

| 도구 | 깃허브 | 스타 | 뭘 하는가 | 언제 쓰나 |
|---|---|---|---|---|
| **Open Code Review (OCR)** | [alibaba/open-code-review](https://github.com/alibaba/open-code-review) | 57.3k | 결정론적 규칙(NPE, 스레드안전, XSS, SQL인젝션 등) + LLM 에이전트 하이브리드. 줄 단위로 문제 위치를 짚어줌 | **기본값.** 저장소 전체 또는 diff를 깊게 봐야 할 때 |
| **reviewdog** | [reviewdog/reviewdog](https://github.com/reviewdog/reviewdog) | 9.8k | LLM 없이, 이미 있는 린터(ruff, eslint 등) 출력을 받아서 통일된 포맷으로 보여줌 | 빠르고 결정론적인 1차 검사가 필요할 때 (API 키 불필요) |
| **PR-Agent** | [Codium-ai/pr-agent](https://github.com/Codium-ai/pr-agent) | 16.8k | GitHub/GitLab **Pull Request**를 대상으로 한 LLM 리뷰 (`/review`, `/improve` 커맨드) | 로컬 저장소가 아니라 **실제로 올린 PR**을 리뷰할 때만 |

OCR과 reviewdog는 로컬 저장소를 그대로 스캔할 수 있고, PR-Agent는 구조상 GitHub PR이 있어야 의미가 있습니다 — 용도가 달라서 셋 다 넣었습니다.

## 솔직한 한계 (검증 전/후 구분)

**실제로 돌려서 확인한 것:**
- `reviewdog` 설치 및 `--version` 실행 확인 (아래 설치 로그 참고)

**확인하지 못한 것 (API 키/세션이 필요해서):**
- OCR의 실제 리뷰 품질 — delegate 모드는 Claude Code 세션이 있어야 하고, native 모드는 자체 LLM API 키가 필요합니다. 설치만 됐는지 확인했고, 실제 리뷰 결과까지는 이 세션에서 테스트하지 않았습니다.
- PR-Agent — 리뷰할 실제 오픈 PR이 없어서 테스트하지 않았습니다. OpenAI/Anthropic API 키 환경변수가 필요합니다.

도구 하나가 "문제없음"이라고 해도 그건 그 도구의 의견이지 보장이 아닙니다. `verify_repo.py`(kangsik-seo/autonomous_coding_agent)와 같은 원칙: **결과는 사람이 직접 읽고 판단할 근거이지, 그 자체로 최종 검증이 아닙니다.**

## 설치

```bash
./install.sh
```

- OCR: `npm install -g @alibaba-group/open-code-review`
- reviewdog: 공식 설치 스크립트로 `~/.local/bin`에 설치
- PR-Agent: `pip install --user pr-agent` (실제 리뷰에는 `OPENAI_API_KEY` 또는 `ANTHROPIC_API_KEY` 환경변수 필요)

## 사용법

```bash
# 저장소 하나를 3개 도구로 훑어서 통합 리포트 생성
python3 review.py /path/to/finished/project
```

이 스크립트는 **검출만** 합니다. 코드를 고치지도, 커밋/푸시하지도 않습니다. 결과(`review_report.md`)를 읽고 수정은 Claude Code에게 "리포트 보고 고쳐줘"라고 별도로 요청하세요.

## 강식님의 워크플로 (이후 세션에서도 이걸 기억해서 따릅니다)

1. 프로젝트 작업 마치고 "codreview로 리뷰해" 라고 말함
2. Claude Code가 `python3 ~/Downloads/codreview/review.py <그 프로젝트 경로>` 실행 → 결과를 한국어로 요약해서 보여줌
3. 강식님이 "고쳐줘"라고 하면 Claude Code가 리포트 기반으로 직접 수정
4. 커밋/푸시는 **그때마다 따로 확인**받은 뒤 진행 (자동 푸시 없음)
