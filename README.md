# codreview

내(강식)가 "codreview로 리뷰해"라고 말하면 꺼내 쓰는 코드 리뷰 오케스트레이터입니다.

**기본값은 전부 오픈소스 + 로컬 실행, API 키 불필요.** OCR/PR-Agent처럼 유료 API 키나 Claude 같은 상용 모델이 있어야 제대로 도는 도구는 기본에서 뺐습니다 (오픈소스 기반 검증을 원한다는 요청에 맞춘 선택).

## 기본 구성 (오픈소스, API 키 불필요)

| 도구 | 깃허브 | 뭘 하는가 |
|---|---|---|
| **reviewdog** | [reviewdog/reviewdog](https://github.com/reviewdog/reviewdog) | LLM 없이, 이미 있는 린터(ruff) 출력을 받아서 통일된 포맷으로 보여줌. 결정론적, 빠름 |
| **verify_repo.py** | 이 저장소에 자체 포함 (원래 [kangsik-seo/autonomous_coding_agent](https://github.com/KANGSIK-SEO/autonomous_coding_agent)에서 가져와 독립 실행되도록 다시 담음) | 로컬 Ollama로 돌아가는 오픈소스 모델 6개(gemma3:12b, llama3.2:3b, phi3:mini, mistral:7b, qwen2.5-coder:7b, deepseek-r1:8b)가 README-코드 불일치/논리적 모순/효율성을 교차검증 |

## 보조 구성 (기본 꺼둠, 조건부)

| 도구 | 조건 |
|---|---|
| **Open Code Review (OCR)** | [alibaba/open-code-review](https://github.com/alibaba/open-code-review) — 로컬 Ollama 엔드포인트(`OCR_LLM_URL=http://localhost:11434/v1`)로 연결을 시도합니다. **이 연결 방식 자체가 검증되지 않았습니다** — 공식 문서는 커스텀 OpenAI-호환 엔드포인트를 지원한다고만 하고, 로컬 Ollama로 실제로 되는지는 확인 안 됨. 유료 API 키는 기본적으로 안 씀 |
| **PR-Agent** | [Codium-ai/pr-agent](https://github.com/Codium-ai/pr-agent) — 로컬 저장소가 아니라 **실제로 열려 있는 GitHub/GitLab PR**이 있어야 의미가 있어서, 로컬 리뷰에서는 항상 건너뜁니다 |

## 솔직한 검증 현황 (직접 실행해서 확인한 결과, 2026-11-30)

**실제로 끝까지 돌려서 확인:**
- `verify_repo.py`를 codreview 저장소 자신에게 실행 — 로컬 Ollama 6모델이 실제로 응답했고, 리포트가 생성됨
- 다만 **나온 findings 대부분이 소스코드와 대조했을 때 틀렸습니다** (허위양성/할루시네이션): "README가 PR-Agent로 로컬 저장소 스캔 가능하다고 적었다"(아님, README는 반대로 적혀 있음), "OCR에 Clipboard detection 모드가 있다"(README 어디에도 없는 내용), "reviewdog를 설치 여부만 체크하고 실제로 안 돌린다"(코드를 보면 실제로 돌리는 로직이 있음). 효율성 제안(`concurrent.futures`로 병렬화, stderr 출력 줄이기) 정도만 타당해 보였습니다.
- 이게 바로 이 도구들의 본질적 한계입니다: **모델 6개가 다 뭔가 찾아도, 사람이 코드를 직접 대조해보지 않으면 뭐가 진짜인지 모릅니다.**

**아직 못 돈 것:**
- `reviewdog`, `ocr` — 둘 다 install.sh 실행 전이라 설치 안 됨. 이 세션에서는 전역 패키지 설치가 권한상 막혀서 강식님이 직접 `./install.sh` 실행해야 함

## 설치

```bash
./install.sh
```

- reviewdog: 공식 설치 스크립트로 `~/.local/bin`에 설치
- OCR: `npm install -g @alibaba-group/open-code-review` (기본 꺼둠, 로컬 Ollama 실험용)
- PR-Agent: `pip install --user pr-agent` (실제 PR 리뷰 시에만 필요, API 키 별도)

verify_repo.py는 이미 `~/Downloads/autonomous_coding_agent`에 있고 로컬 Ollama 모델도 이미 설치돼 있어서, 별도 설치 없이 바로 돌아갑니다.

## 사용법

```bash
python3 review.py /path/to/finished/project
```

이 스크립트는 **검출만** 합니다. 코드를 고치지도, 커밋/푸시하지도 않습니다. 결과(`review_report.md`)를 읽고 수정은 Claude Code에게 "리포트 보고 고쳐줘"라고 별도로 요청하세요. 어느 도구가 찾은 것이든, 사람(또는 Claude Code)이 실제 코드와 대조해보기 전까지는 "발견"이 아니라 "볼 근거"일 뿐입니다.

## 동료에게 공유했을 때 쓰는 법

이 저장소 하나만 clone하면 됩니다 (더 이상 `autonomous_coding_agent`를 따로 받을 필요 없음 -- `verify_repo.py`가 이 저장소 안에 자체 포함돼 있음).

```bash
git clone https://github.com/KANGSIK-SEO/codreview
cd codreview
```

**필요한 것 (한 번만 설치):**
1. [Ollama](https://ollama.com) 설치
2. 리뷰에 쓸 모델 받기 -- 6개 다 받으면 약 25GB, 느리면 1~2개만 받아서 `--models`로 지정해도 됨
   ```bash
   ollama pull gemma3:12b
   ollama pull qwen2.5-coder:7b
   # (나머지는 선택)
   ```
3. `./install.sh` 실행 (reviewdog 설치)

**그다음부턴 둘 중 하나:**
```bash
# 전체 오케스트레이터 (reviewdog + verify_repo 등 한 번에)
python3 review.py /path/to/their/repo

# verify_repo만 바로 쓰고 싶으면 (모델 지정 가능)
python3 verify_repo.py https://github.com/누구/저장소 --models gemma3:12b,qwen2.5-coder:7b
```

**동료가 꼭 알아야 할 것**: 결과는 "검증된 사실"이 아니라 "사람이 확인해야 할 후보"입니다. 이 저장소를 테스트하면서 실제로 AI 6개가 내놓은 지적 대부분이 틀린 걸 직접 확인했습니다 (위 "솔직한 검증 현황" 참고). 동료에게도 이 점을 같이 전달하세요 -- 안 그러면 리포트를 그대로 믿고 잘못된 수정을 할 수 있습니다.

## 강식님의 워크플로 (이후 세션에서도 이걸 기억해서 따릅니다)

1. 프로젝트 작업 마치고 "codreview로 리뷰해" 라고 말함
2. Claude Code가 `python3 ~/Downloads/codreview/review.py <그 프로젝트 경로>` 실행 → 결과를 직접 소스코드와 대조해본 뒤 한국어로 요약해서 보여줌 (모델이 찾았다는 것을 그대로 전달하지 않음)
3. 강식님이 "고쳐줘"라고 하면 Claude Code가 검증된 항목 기반으로 직접 수정
4. 커밋/푸시는 **그때마다 따로 확인**받은 뒤 진행 (자동 푸시 없음)
