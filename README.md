### AI/SW BASIC 3-3 
# Git 변경을 읽고 초안을 써 주는 AI 도우미 : CommitMate

Git 저장소의 변경 사항(`git status`, `git diff`)을 수집해 Codyssey Public API에 전달하고, 변경 내용에 맞는 **커밋 메시지**와 **Pull Request 제목·본문 초안**을 터미널에 출력하는 Python CLI 도구다.

생성된 문구는 정답이 아니라 **초안**이다. 사용자가 검토한 뒤 직접 커밋하거나 PR에 붙여 넣는다. `git push`나 GitHub PR 등록 같은 원격 반영은 하지 않는다.

## 목차

1. [프로젝트 소개](#1-프로젝트-소개)
2. [빠른 시작](#2-빠른-시작)
3. [명령어와 옵션](#3-명령어와-옵션)
4. [출력 예시](#4-출력-예시)
5. [주의사항: 민감정보·비용](#5-주의사항-민감정보비용)
6. [동작 흐름](#6-동작-흐름)
7. [프로젝트 구조](#7-프로젝트-구조)
8. [핵심 개념](#8-핵심-개념)
9. [요구사항 구현 확인](#9-요구사항-구현-확인)
10. [트러블슈팅](#10-트러블슈팅)
11. [배운 점과 한계](#11-배운-점과-한계)
12. [GitHub 업로드 절차](#12-github-업로드-절차)
13. [부록: 용어 정리](#13-부록-용어-정리)

---

## 1. 프로젝트 소개

### 해결하려는 문제

Git 변경 내용을 읽고 적절한 커밋 메시지와 PR 설명을 작성하는 일은 시간이 들고, 사람마다 형식이 달라지기 쉽다. 이 도구는 변경 내용을 AI에 전달해 **일관된 형식의 초안**을 만든다.

### 주요 기능

- `status`: 현재 브랜치, 변경 파일 목록, diff 확인 (AI 요청 없음)
- `commit`: 커밋 메시지 초안 생성
- `pr`: PR 제목과 본문(Why / What / How to Test) 초안 생성
- 변경 요약 로그: 변경 파일 수, 추가·삭제된 줄 수 출력
- `--model`, `--temperature`, `--max-tokens`: AI 요청 파라미터 조정
- `--safe-mode`: diff 속 민감 정보 마스킹과 전송량 제한
- 출력 형식 검증: 제목 길이, PR 섹션·불릿 확인, 실패 시 최대 1회 재생성
- 예외 처리: API 키 누락, 네트워크·인증 오류, 응답 형식 오류

---

## 2. 빠른 시작

### 요구 환경

- Windows 10/11 + WSL2 Ubuntu (Linux/macOS 터미널도 가능)
- Python 3.10 이상
- Git 2.x 이상
- Codyssey Public API 키

외부 패키지를 설치할 필요가 없다. HTTP 요청은 Python 표준 라이브러리(`urllib.request`)로 처리한다.

Windows에서는 PowerShell에서 WSL2 Ubuntu로 들어간다.

~~~powershell
# PowerShell에서 실행
wsl
~~~

이후 명령은 모두 WSL2 Ubuntu 터미널에서 실행한다.

~~~bash
# 버전 확인
python3 --version
git --version
~~~

### 1) 저장소 내려받기

~~~bash
# <GitHub 사용자명>과 <저장소 이름>을 실제 값으로 바꾼다
git clone https://github.com/<GitHub 사용자명>/<저장소 이름>.git
cd <저장소 이름>
~~~

### 2) API 키 설정

API 키는 **환경 변수 `AI_API_KEY`로만** 전달하고, 코드나 파일에 직접 적지 않는다. 입력할 때 화면에 문자가 보이지 않는 것은 정상이다.

~~~bash
# API 키를 현재 터미널 세션에 저장 (입력 내용은 화면에 표시되지 않음)
read -rsp 'Codyssey API 키 입력: ' AI_API_KEY; echo
export AI_API_KEY

# 키 값은 출력하지 않고 설정 여부만 확인
if [ -n "$AI_API_KEY" ]; then echo 'API 키가 설정되었습니다.'; else echo 'API 키가 설정되지 않았습니다.'; fi
~~~

이 설정은 현재 터미널 창에서만 유지된다. 새 터미널을 열면 다시 설정한다.

> 📷 **캡처 01. API 키 환경 변수 설정 확인**  
> 위 명령 실행 후 `API 키가 설정되었습니다.`가 보이는 화면. 키 값은 화면에 나오지 않아야 한다.

<img width="1565" height="87" alt="image" src="https://github.com/user-attachments/assets/cc2e8711-835f-48c0-af01-ada9a18c0e5c" />

### 3) 실행

이 도구는 **Git이 초기화된 프로젝트 루트 디렉토리**에서 실행한다. 다른 저장소에 쓰려면 그 저장소 루트로 이동한 뒤 `main.py`의 경로를 지정한다.

~~~bash
# 변경 사항 확인 (AI 요청 없음)
python3 main.py status

# 커밋 메시지 초안 생성
python3 main.py commit

# PR 제목/본문 초안 생성
python3 main.py pr

# 다른 저장소에서 사용하는 경우
cd ~/다른-프로젝트
python3 ~/<저장소 이름>/main.py commit
~~~

---

## 3. 명령어와 옵션

### 명령어

| 명령 | 하는 일 | API 요청 |
|---|---|---|
| `status` | 브랜치, 변경 파일 목록, diff 출력 | 없음 |
| `commit` | 커밋 메시지 초안 생성 | 정상 1회, 재생성 시 최대 2회 |
| `pr` | PR 제목·본문 초안 생성 | 정상 1회, 재생성 시 최대 2회 |

변경 사항이 없거나 API 키가 없으면 `commit`, `pr`도 API를 호출하지 않고 바로 종료한다.

> 📷 **캡처 02. status 명령 실행**  
> 파일을 하나 수정한 상태에서 `python3 main.py status` 실행. 브랜치, 변경 파일 목록, diff가 함께 보이도록 캡처한다.
<img width="692" height="332" alt="image" src="https://github.com/user-attachments/assets/f730d4dd-1e7e-4831-9869-aa6ac42cdd28" />



### 공통 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` | `gpt-5.5` | 사용할 AI 모델 이름 |
| `--temperature` | `0.2` | 일반 모델의 응답 다양성 조절. GPT-5 계열에는 전송하지 않는다 (8.4 참고) |
| `--max-tokens` | 명령별 기본값 | 응답 최대 길이(토큰). GPT-5 계열은 `max_completion_tokens`로 변환해 전송한다 |
| `--safe-mode` | 꺼짐 | 민감 정보 마스킹과 diff 전송량 제한 (5장 참고) |

~~~bash
# 옵션 사용 예
python3 main.py commit --model gpt-5.5 --max-tokens 500
python3 main.py pr --safe-mode
~~~

> 📷 **캡처 03. CLI 옵션으로 파라미터 변경**  
> `python3 main.py commit --model <다른 지원 모델> --temperature 0.0 --max-tokens 300`처럼 기본값과 다른 옵션으로 실행한 화면.
<img width="1173" height="132" alt="image" src="https://github.com/user-attachments/assets/62307b9d-78e3-49e4-81a3-08802d14884e" />

---

## 4. 출력 예시

> 아래는 예시이며, 실제 문구는 변경 내용과 모델 응답에 따라 달라진다.

### 커밋 메시지 생성

~~~bash
python3 main.py commit
~~~

~~~text
[INFO] Git 변경 사항 수집 완료
[INFO] 변경 파일: 1개
[INFO] 추가된 줄: 80줄
[INFO] 삭제된 줄: 4줄
[INFO] Codyssey AI API 요청 중...
[INFO] AI API 호출 횟수: 1회

=== 커밋 메시지 ===
feat: diff 안전 모드 옵션 추가

- main.py에 민감 정보 마스킹과 전송량 제한 추가
- commit/pr 명령에 --safe-mode 옵션 추가
===================
~~~

> 📷 **캡처 04. commit 명령 실제 실행**  
> `python3 main.py commit` 실행. 변경 요약 로그, 호출 횟수 1회, `=== 커밋 메시지 ===` 구획이 모두 보이게 캡처한다.

<img width="682" height="253" alt="image" src="https://github.com/user-attachments/assets/58cf74a2-d1f0-4aab-b487-2519febcc838" />

### PR 초안 생성

~~~bash
python3 main.py pr
~~~

~~~text
[INFO] 현재 브랜치: feature/safe-mode
[INFO] Git 변경 사항 수집 완료
[INFO] 변경 파일: 1개
[INFO] 추가된 줄: 80줄
[INFO] 삭제된 줄: 4줄
[INFO] Codyssey AI API 요청 중...
[INFO] AI API 호출 횟수: 1회

=== PR 제목 ===
feat: diff 전송 전 민감 정보 마스킹을 위한 safe mode 추가

=== PR 본문 ===
## Why
- git diff에 API 키나 이메일이 포함되면 그대로 외부 API로 전송될 수 있어서

## What
- 민감 정보 패턴을 [REDACTED]로 치환하는 마스킹 추가
- diff 전송량을 최대 10개 파일·200줄로 제한
- commit/pr 명령에 --safe-mode 옵션 추가

## How to Test
- python3 main.py pr --safe-mode 실행
- 출력된 본문에 세 섹션과 불릿이 모두 있는지 확인
===============
~~~

> 📷 **캡처 05. pr 명령 실제 실행**  
> feature 브랜치에서 `python3 main.py pr` 실행. 현재 브랜치, PR 제목, Why/What/How to Test 본문이 모두 보이게 캡처한다. 길면 두 장으로 나눠도 된다.

<img width="1295" height="502" alt="image" src="https://github.com/user-attachments/assets/3bf621a6-4a9e-493d-8060-1370bae286e2" />

### 형식 검증 실패 후 재생성

~~~text
[INFO] Codyssey AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[WARN] 출력 형식이 기준에 맞지 않아 1회 재생성합니다.
[INFO] AI API 호출 횟수: 2회
~~~

검증에 실패하면 어긴 규칙을 수정 지시로 프롬프트에 넣어 최대 1회 재생성한다. 재생성 후에도 기준을 충족하지 못하면 경고를 출력하고, 사용자가 직접 검토·수정한다.

> 📷 **캡처 06. 형식 검증 실패 후 재생성**  
> `[WARN] ... 재생성합니다`와 `호출 횟수: 2회`가 보이는 화면. 일부러 만들기 어렵다면 `--max-tokens`를 작게 주어 응답이 잘리게 하는 방법을 시도해 본다.

![캡처 06 형식 검증 실패 후 재생성](docs/images/06-regenerate.png)

### 변경 사항이 없는 경우

~~~text
[INFO] 변경 사항이 없습니다.
[INFO] AI 요청을 실행하지 않고 종료합니다.
~~~

> 📷 **캡처 07. 변경 사항이 없을 때**  
> 커밋을 마쳐 `git status`가 깨끗한 상태에서 `python3 main.py commit` 실행. API를 호출하지 않고 끝나는 화면.

<img width="636" height="70" alt="image" src="https://github.com/user-attachments/assets/571006b6-3cd8-44a8-b3ec-96815cf81567" />

### API 키가 설정되지 않은 경우

~~~text
[INFO] AI API 호출 횟수: 0회
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
~~~

> 📷 **캡처 08. API 키가 없을 때**  
> `env -u AI_API_KEY python3 main.py commit` 실행. 현재 터미널의 키를 지우지 않고 키 없는 상황을 재현할 수 있다. `호출 횟수: 0회`가 보여야 한다.

<img width="982" height="63" alt="image" src="https://github.com/user-attachments/assets/b4e6a615-89c3-4989-8a27-d8917d777291" />

### 출력 형식 규칙

생성 결과는 아래 규칙으로 검증한다.

| 대상 | 규칙 |
|---|---|
| 커밋 제목 | 1줄, 50자 이내 권장, 최대 72자 |
| 커밋 본문 | 선택. 포함하면 변경 파일 1~3개 언급 또는 핵심 변경 1~2개를 불릿으로 요약 |
| PR 제목 | 1줄, 최대 80자 |
| PR 본문 | `Why` / `What` / `How to Test` 섹션 헤더 필수, 섹션마다 불릿 1개 이상 |

---

## 5. 주의사항: 민감정보·비용

### 민감 정보

`git diff`에는 API 키, 토큰, 이메일 같은 민감 정보가 들어 있을 수 있고, 이 내용은 그대로 외부 API로 전송된다. 공개되면 안 되는 내용이 있는 저장소에서는 `--safe-mode`를 사용한다.

| safe mode 정책 | 기준 |
|---|---|
| 마스킹 대상 | API 키 형태 문자열, `Bearer` 토큰, 이메일 주소 → `[REDACTED]`로 치환 |
| 파일 수 제한 | 최대 10개 파일까지만 전송 |
| 줄 수 제한 | diff 최대 200줄까지만 전송 |

~~~bash
python3 main.py commit --safe-mode
~~~

safe mode는 위험을 줄이는 장치일 뿐 완벽하지 않다. 비밀 정보는 처음부터 `.gitignore`로 커밋 대상에서 제외하는 것이 원칙이다.

~~~bash
# 마스킹 동작 확인 (가짜 값으로만 테스트한다)
python3 -c 'from main import sanitize_diff; print(sanitize_diff("diff --git a/test.txt b/test.txt\n+API_KEY=sk-test-fake-1234567890\n+user@example.com"))'
~~~

> 📷 **캡처 09. safe mode 마스킹과 실행**  
> 위 명령 결과에서 가짜 키와 이메일이 `[REDACTED]`로 바뀐 화면, 그리고 `python3 main.py commit --safe-mode` 실행 화면. 실제 키는 절대 넣지 않는다.

<img width="1111" height="486" alt="image" src="https://github.com/user-attachments/assets/0957db0e-ba7a-4274-b1e3-6876c7c0ed97" />

### 비용과 요청 횟수

- `commit`, `pr`는 정상 실행 시 **API 요청 1회**만 보낸다.
- 형식 검증에 실패하면 최대 1회 재생성하므로 실행당 **총 2회 이내**다.
- API 키가 없거나 변경 사항이 없으면 API를 호출하지 않는다.
- 실제 호출 횟수는 매번 로그로 출력된다.
- `status`로 변경 내용을 먼저 확인한 뒤 `commit`/`pr`를 실행하는 것을 권장한다.
- diff가 매우 크면 토큰 사용량이 늘어나므로 `--safe-mode`로 전송량을 제한한다.

### 결과 검토

AI가 만든 문구는 변경 의도를 잘못 이해할 수 있다. 반드시 내용을 확인하고 필요하면 고친 뒤 적용한다.

---

## 6. 동작 흐름

```mermaid
flowchart TD
    A[CLI 명령 입력] --> B[git status / git diff 수집]
    B --> C[변경 요약 로그 출력]
    C --> D{변경 사항 존재?}
    D -- 아니오 --> E[안내 후 종료]
    D -- 예 --> S{status 명령?}
    S -- 예 --> T[Git 결과 출력 후 종료]
    S -- 아니오 --> K0{API 키 있음?}
    K0 -- 아니오 --> K1[호출 0회 출력 후 오류 종료]
    K0 -- 예 --> F{safe mode?}
    F -- 예 --> G[마스킹 · 파일/줄 제한]
    F -- 아니오 --> H[원본 diff 사용]
    G --> I[프롬프트 생성]
    H --> I
    I --> J[Codyssey API 요청]
    J --> K{형식 검증 통과?}
    K -- 예 --> L[결과 출력]
    K -- 아니오 --> M[수정 지시 후 1회 재생성]
    M --> N[재검증 후 결과 출력]
```

---

## 7. 프로젝트 구조

~~~text
.
├─ main.py       # CLI, Git 수집, API 호출, 프롬프트·검증 로직
├─ README.md     # 사용 가이드와 개념 설명
├─ docs/images/  # README에 넣는 실행 화면 캡처
└─ .gitignore    # __pycache__/, *.pyc 제외
~~~

### 주요 함수

| 함수 | 역할 |
|---|---|
| `run_git_command` | Git 명령 실행 및 결과 반환, 실패 시 `RuntimeError` |
| `collect_git_changes` | status와 diff를 함께 수집 |
| `summarize_git_changes` | 변경 파일 수, 추가·삭제된 줄 수 계산 |
| `sanitize_diff` | 민감 정보 마스킹과 전송량 제한 (safe mode) |
| `call_codyssey_api` | API 요청 전송 및 응답 텍스트 추출 |
| `build_commit_prompt` | 커밋 메시지 생성용 프롬프트 작성 |
| `build_pr_prompt` | PR 초안 생성용 프롬프트 작성 |
| `validate_commit_output` | 커밋 제목 줄 수·길이 검사 |
| `validate_pr_output` | PR 제목 길이, 섹션 헤더, 불릿 검사 |

### 브랜치 작업 흐름

기능 단위로 브랜치를 나눠 작업한 뒤 `main`에 병합했다.

| 브랜치 | 작업 내용 |
|---|---|
| `feature/ai-git-flow` | API 호출 로그를 포함한 AI Git 작업 흐름 완성 |
| `feature/validate-title-length` | 커밋 제목 권장 길이 검증 추가 |
| `feature/validation-and-summary` | 형식 검증 실패 시 재생성, API 키 누락 시 호출 0회 처리, 변경 요약 로그 추가 |

~~~bash
# 작업 예시
git switch -c feature/validate-title-length
git add main.py
git commit -m "feat: validate recommended commit title length"
git switch main
git merge --no-ff feature/validate-title-length -m "merge: add commit title length validation"

# 브랜치 병합 흐름 확인
git log --oneline --graph --decorate --all
~~~

> 📷 **캡처 10. 브랜치 병합 흐름**  
> `git log --oneline --graph --decorate --all` 실행 결과. feature 브랜치 3개가 `main`에 병합된 모양이 보이게 캡처한다.

<img width="932" height="326" alt="image" src="https://github.com/user-attachments/assets/15a5f273-a636-417f-8fa6-52888ad629d8" />

---

## 8. 핵심 개념

### 8.1 Git 상태와 diff

`git status --short`는 파일의 추가·수정·삭제 상태를, `git diff`는 실제 코드 차이를 보여 준다. 프로그램은 두 결과를 묶어 AI 입력으로 사용한다. 변경 요약 로그는 diff를 분석해 변경 파일 수와 추가·삭제된 줄 수를 세며, `+++`, `---` 파일 헤더는 줄 수에서 제외한다. 변경이 없으면 의미 없는 API 호출을 하지 않는다.

### 8.2 Python에서 Git 실행

`subprocess.run()`에 `capture_output=True`, `text=True`를 주어 Git 출력을 문자열로 받는다. 반환 코드가 0이 아니면 `RuntimeError`를 발생시켜 오류를 숨기지 않는다.

### 8.3 REST API 요청과 응답 처리

1. **요청 구성**: HTTP POST 본문(JSON)에 모델 이름과 메시지(프롬프트)를 담고, `Authorization: Bearer <API 키>` 헤더로 인증한다.
2. **응답 처리**: 응답 JSON에서 `choices[0].message.content`를 꺼내 출력한다.
3. **예외 대응**: API 키 누락은 요청 전에 확인해 호출 없이 종료한다. 네트워크 오류, 인증 실패(401), 지원하지 않는 모델, JSON 형식 오류는 구분해 원인이 담긴 메시지를 출력한다.

> 📷 **캡처 11. API 호출 실패 시 오류 메시지**  
> `AI_API_KEY=invalid python3 main.py commit`(인증 실패) 또는 `--model not-a-model`(모델 오류)로 실행해 원인이 담긴 오류 메시지가 보이는 화면.

![캡처 11 API 호출 실패 시 오류 메시지](docs/images/11-api-error.png)

### 8.4 파라미터가 결과에 주는 영향

| 파라미터 | 영향 | 이 도구에서의 권장 |
|---|---|---|
| `temperature` | 낮으면(0~0.3) 같은 입력에 비슷한 결과가 나와 형식이 안정적이다. 높으면(0.7 이상) 표현이 다양해지지만 형식을 벗어나기 쉽다 | 커밋/PR은 형식이 중요하므로 낮은 값이 적합 |
| `max_tokens` | 응답 길이의 상한. 너무 작으면 PR 본문이 중간에 잘리고, 너무 크면 비용이 늘 수 있다 | PR 본문이 잘리지 않을 정도로 설정 |
| `model` | 모델에 따라 요약 품질, 속도, 비용, 지원 파라미터가 다르다 | 기본값 `gpt-5.5` |

GPT-5 계열 모델은 `max_tokens` 대신 `max_completion_tokens`를 받고 `temperature` 조정을 지원하지 않아, 이 모델을 쓸 때는 temperature를 보내지 않도록 처리했다. 따라서 기본 모델에서는 `--temperature` 값이 결과에 반영되지 않는다.

`temperature`는 응답의 다양성을 높일 가능성이 있지만 항상 다른 결과를 보장하지는 않는다. 실제로 `gemini-3.1-flash-lite`에 같은 창의적 프롬프트를 보내 `temperature 0.0`과 `1.5`를 비교했으며, 두 요청은 정상 처리되었지만 이번 실행에서는 눈에 띄는 차이가 나타나지 않았다.

### 8.5 프롬프트 설계와 출력 검증

- **커밋 프롬프트**: Conventional Commits 형식(`feat:`, `fix:`, `docs:` 등)의 한 줄 제목과, 필요하면 짧은 불릿 본문을 요구한다.
- **PR 프롬프트**: `Why`, `What`, `How to Test` 세 섹션과 섹션별 불릿을 요구한다.
- **검증이 필요한 이유**: AI는 지시를 받아도 형식을 어길 수 있다. 그래서 제목 길이와 섹션 존재 여부를 코드로 다시 확인하고, 불필요한 역슬래시·백틱 같은 Markdown 잔여물을 정리한다.
- **재생성**: 검증에 실패하면 경고만 출력하지 않고, 어긴 규칙을 수정 지시로 만들어 최대 1회 재생성한다.

### 8.6 환경 변수와 비밀 정보

API 키를 소스 코드나 README에 적으면 Git 기록에 영구히 남을 수 있다. 그래서 키는 실행 환경의 환경 변수(`AI_API_KEY`)로만 받는다.

---

## 9. 요구사항 구현 확인

| 구분 | 과제 요구사항 | 구현 결과 |
|---|---|---|
| Git 수집 | 프로젝트 루트에서 status·diff 수집 | `run_git_command`, `collect_git_changes` |
| 변경 요약 | 변경 내용 요약 출력 | 파일 수·추가 줄·삭제 줄 로그 (`summarize_git_changes`) |
| 변경 없음 | 안내 후 종료 | `변경 사항이 없습니다.` 출력, API 미호출 |
| API 키 | 환경 변수로만 관리 | `AI_API_KEY`, 코드에 키 미기록 |
| API 키 누락 | 원인이 포함된 오류 메시지 | 요청 전 확인, 호출 0회 출력 후 종료 |
| AI 연동 | 호출 결과를 터미널에 출력 | `urllib.request` 기반 POST 요청 |
| 오류 처리 | 원인이 포함된 오류 메시지 | 네트워크·인증·모델·형식 오류 구분 |
| 파라미터 | 모델·temperature·토큰 수 CLI 옵션 | `--model`, `--temperature`, `--max-tokens` |
| 커밋 초안 | 제목 1줄 필수, 본문 선택 | 프롬프트 + `validate_commit_output` |
| PR 초안 | Why/What/How to Test + 불릿 | 프롬프트 + `validate_pr_output` |
| 형식 규칙 | 커밋 제목 50/72자, PR 제목 80자 | 검증 함수에서 길이 확인 |
| 형식 오류 처리 | 검증 후 재생성 또는 후처리 | 최대 1회 재생성 (총 2회 이내) |
| 출력 구획 | 구분선·헤더로 나눠 표시 | `=== ... ===` 헤더 |
| 안전 모드 | 마스킹 또는 diff 제한 | 마스킹 + 최대 10개 파일·200줄 (둘 다 적용) |
| 요청 횟수 | 실행당 1~2회 이내, 로그 출력 | 정상 1회, 재생성 시 2회, 실제 횟수 로그 출력 |
| 브랜치 흐름 | 커밋 히스토리와 브랜치 작업 확인 | feature 브랜치 작업 후 `main`에 `--no-ff` 병합 |

### 실행 화면 목록

과제 요구사항마다 실행 화면을 한 장씩 캡처해 해당 장에 넣었다. 같은 기능을 두 번 캡처하지 않도록 아래 표로 위치를 정리한다.

| 캡처 | 확인하는 요구사항 | 실행 명령 | 위치 |
|---|---|---|---|
| 01 | API 키를 환경 변수로 설정 | `read -rsp ...; export AI_API_KEY` | 2장 |
| 02 | status·diff 수집, 변경 파일 목록 | `python3 main.py status` | 3장 |
| 03 | 파라미터 CLI 옵션 변경 | `commit --model ... --temperature ... --max-tokens ...` | 3장 |
| 04 | 커밋 메시지 생성, 변경 요약, 호출 1회, 구획 | `python3 main.py commit` | 4장 |
| 05 | PR 제목·본문 템플릿 생성 | `python3 main.py pr` | 4장 |
| 06 | 형식 검증 후 재생성, 호출 2회 | `python3 main.py commit` (검증 실패 시) | 4장 |
| 07 | 변경 없음 안내 후 종료 | `python3 main.py commit` | 4장 |
| 08 | API 키 누락 오류, 호출 0회 | `env -u AI_API_KEY python3 main.py commit` | 4장 |
| 09 | safe mode 마스킹·전송 제한 | `sanitize_diff` 확인, `commit --safe-mode` | 5장 |
| 10 | 커밋 히스토리와 브랜치 작업 흐름 | `git log --oneline --graph --decorate --all` | 7장 |
| 11 | API 호출 실패 원인 메시지 | 잘못된 키 또는 모델로 실행 | 8.3 |
| 12 | GitHub push | `git push -u origin main`, `git push origin --all` | 12장 |
| 13 | GitHub 저장소 파일 구조 | 브라우저 | 12장 |
| 14 | GitHub 커밋 히스토리·브랜치 | 브라우저 | 12장 |

캡처 규칙

- 파일은 `docs/images/`에 위 이름(`01-api-key-set.png` 등)으로 저장한다.
- 실행한 명령 줄과 결과가 한 화면에 같이 보이게 캡처한다.
- API 키, 토큰, 이메일, 개인 폴더 경로처럼 노출되면 안 되는 값은 캡처 전에 가리거나 잘라 낸다.

### 검증에 사용한 명령

~~~bash
# 문법 검사
python3 -m py_compile main.py

# 공백 오류 검사
git diff --check

# 명령 테스트
python3 main.py status
python3 main.py commit
python3 main.py pr

# 안전 모드
python3 main.py commit --safe-mode
python3 main.py pr --safe-mode
~~~

---

## 10. 트러블슈팅

| 증상 | 원인 | 해결 |
|---|---|---|
| `AI_API_KEY 환경변수가 설정되지 않았습니다` | 새 터미널에서 키를 다시 설정하지 않음 | 2장의 API 키 설정을 다시 실행 |
| 키 입력이 화면에 안 보임 | `read -s`가 입력을 숨김 | 정상 동작, 입력 후 Enter |
| `not a git repository` | Git 저장소가 아닌 폴더에서 실행 | 저장소 루트로 이동하거나 `git init` |
| `Model not found` | 지원하지 않는 모델 이름 | `--model gpt-5.5` 사용 또는 지원 모델 목록 확인 |
| `Provider returned an error` | 모델과 요청 옵션 불일치 | GPT-5 계열의 토큰 옵션·temperature 처리 확인 |
| `Author identity unknown` (커밋 시) | Git 사용자 정보 미설정 | `git config --global user.name "이름"`, `git config --global user.email "메일"` |
| `Directory not empty` | `rmdir`는 빈 폴더만 삭제 | 파일 확인 후 `rm -r 폴더명` 사용 |
| `__pycache__`가 status에 표시됨 | Python 캐시가 추적 대상 | `.gitignore`에 `__pycache__/`, `*.pyc` 추가 |
| 출력에 역슬래시·백틱이 남음 | API 응답의 Markdown escape | 출력 전 정리 로직 확인 |
| 변경했는데 "변경 사항 없음" | 커밋이 이미 끝났거나 diff 대상 밖의 상태 | `git status`, `git log --oneline`으로 상태 확인 |

---

## 11. 배운 점과 한계

### 배운 점

Git의 status와 diff가 AI 자동화의 입력 자료가 될 수 있고, Python CLI가 Git과 HTTP API를 잇는 중간 계층 역할을 할 수 있음을 확인했다. 결과 품질은 API 호출 자체보다 **어떤 입력과 형식 지시를 주는지**에 크게 좌우되었다. 또 API 키를 환경 변수로 분리하고, safe mode와 출력 검증, 검증 실패 시 재생성을 두어 자동 생성 결과를 그대로 믿지 않는 방법을 익혔다.

### 현재 한계와 개선 방향

- 원격 push와 실제 PR 등록은 범위 밖이라 수동으로 진행한다.
- AI가 만든 메시지는 반드시 사람이 검토해야 한다.
- 단위 테스트 코드를 추가해 마스킹·검증 함수를 자동으로 확인할 수 있다.
- 팀 커밋 컨벤션을 설정 파일(예: `.ai-gitgen.yml`)로 바꿀 수 있게 확장할 수 있다.
- 응답을 JSON schema로 구조화하면 형식 검증의 신뢰도를 높일 수 있다.

> API 키, 세션 ID, 개인 이메일 같은 민감 정보는 README·스크린샷·커밋에 남기지 않는다. push 전에 `git status`, `git diff`, `.gitignore`를 다시 확인한다.

---

## 12. GitHub 업로드 절차

작업한 프로젝트를 GitHub 원격 저장소에 올리는 절차다. 아래 경로와 이름은 자리표시이므로 본인 환경에 맞게 바꾼다.

| 자리표시 | 의미 |
|---|---|
| `<Windows 작업 폴더>` | Windows에서 README를 작성한 폴더 (WSL에서는 `/mnt/c/Users/...` 형태) |
| `<프로젝트 폴더>` | Ubuntu(WSL2) 안의 프로젝트 폴더 |
| `<GitHub 사용자명>`, `<저장소 이름>` | GitHub 계정 이름과 새로 만들 저장소 이름 |

### 1) Windows에서 작성한 README를 Ubuntu 프로젝트로 복사

README를 Windows 폴더에서 작성했다면 먼저 Ubuntu 프로젝트 폴더로 복사한다. WSL에서는 Windows의 `C:` 드라이브가 `/mnt/c`로 보인다.

~~~bash
# Windows 로컬의 README를 Ubuntu 프로젝트로 복사
# 경로에 공백이 있으면 반드시 따옴표로 감싼다
cp "/mnt/c/Users/<Windows 사용자명>/<Windows 작업 폴더>/README.md" ~/<프로젝트 폴더>/README.md

# Ubuntu에 내용이 들어왔는지 확인
cd ~/<프로젝트 폴더>
wc -l README.md
head -n 5 README.md
~~~

### 2) 변경 사항 커밋

~~~bash
git status                        # 커밋할 파일과 제외할 파일 확인
git diff                          # API 키·이메일 같은 민감 정보가 없는지 확인
git add README.md main.py .gitignore
git commit -m "docs: add usage guide to README"
~~~

### 3) GitHub에 빈 저장소 만들기

1. GitHub에 로그인한 뒤 오른쪽 위 `+` → **New repository**를 누른다.
2. Repository name에 `<저장소 이름>`을 입력한다.
3. **Add a README file, .gitignore, license는 모두 체크하지 않는다.** 로컬에 이미 커밋이 있으므로 원격을 비워 두어야 push 충돌이 나지 않는다.
4. **Create repository**를 누르고, 화면에 나온 HTTPS 주소를 복사한다.

### 4) 원격 저장소 연결과 push

~~~bash
# 기본 브랜치 이름을 main으로 맞춤 (이미 main이면 변화 없음)
git branch -M main

# 원격 저장소 연결
git remote add origin https://github.com/<GitHub 사용자명>/<저장소 이름>.git
git remote -v                     # 연결된 주소 확인

# main 브랜치 push, 이후 git push만으로 올릴 수 있도록 추적 설정
git push -u origin main

# feature 브랜치까지 모두 올려 브랜치 작업 흐름을 GitHub에서 확인할 수 있게 함
git push origin --all
~~~

이미 `origin`이 등록되어 있다는 오류(`remote origin already exists`)가 나오면 `git remote set-url origin <주소>`로 주소를 바꾼다.

> 📷 **캡처 12. GitHub push 성공**  
> `git push -u origin main`과 `git push origin --all` 실행 결과. 토큰 입력 줄은 화면에 표시되지 않지만, 혹시 보이는 값이 있으면 가리고 캡처한다.

![캡처 12 GitHub push 성공](docs/images/12-push.png)

### 5) 비밀번호 대신 Personal Access Token 사용

GitHub는 HTTPS push에서 계정 비밀번호를 받지 않는다. push할 때 `Password` 입력란에는 **Personal Access Token(PAT)** 을 입력한다.

**토큰 만들기**

1. GitHub 오른쪽 위 프로필 → **Settings**
2. 왼쪽 맨 아래 **Developer settings** → **Personal access tokens** → **Tokens (classic)**
3. **Generate new token (classic)** 선택
4. Note에 용도(예: WSL push)를 적고, Expiration(만료 기간)을 정한다.
5. Scope에서 **`repo`** 를 체크하고 **Generate token**을 누른다.
6. 토큰은 이 화면에서 한 번만 보이므로 안전한 곳에 바로 보관한다.

**push할 때 입력하기**

~~~text
Username for 'https://github.com': <GitHub 사용자명>
Password for 'https://<GitHub 사용자명>@github.com': (토큰 붙여넣기, 화면에는 표시되지 않음)
~~~

### 6) 토큰 반복 입력 줄이기 (credential.helper)

매번 토큰을 입력하지 않으려면 Git의 자격 증명 도우미를 설정한다.

~~~bash
# 메모리에 1시간(3600초) 동안 기억 (파일로 저장하지 않음)
git config --global credential.helper 'cache --timeout=3600'

# 또는 디스크에 저장해 계속 기억 (~/.git-credentials에 평문으로 저장됨)
git config --global credential.helper store
~~~

`store`는 토큰을 암호화하지 않고 홈 폴더 파일에 저장하므로 개인 PC에서만 사용한다. 설정 후 처음 한 번 push할 때 토큰을 입력하면 그 뒤로는 묻지 않는다.

### 7) 업로드 확인과 주의사항

~~~bash
git log --oneline --graph --decorate --all   # 로컬 브랜치 병합 흐름 확인
git status                                   # working tree clean인지 확인
~~~

- GitHub 저장소 페이지에서 파일 구조, 커밋 히스토리, 브랜치 목록이 보이는지 확인한다.

> 📷 **캡처 13. GitHub 저장소 파일 구조**  
> GitHub 저장소 첫 화면. `main.py`, `README.md`, `.gitignore`가 보이게 캡처한다.

![캡처 13 GitHub 저장소 파일 구조](docs/images/13-github-repo.png)

> 📷 **캡처 14. GitHub 커밋 히스토리와 브랜치**  
> 저장소의 Commits 화면과 Branches 화면. 한 장에 담기 어려우면 `14-github-history.png`, `14b-github-branches.png`처럼 나눈다.

![캡처 14 GitHub 커밋 히스토리와 브랜치](docs/images/14-github-history.png)
- **토큰과 API 키는 README, 코드, 커밋, 스크린샷 어디에도 적지 않는다.** 실수로 노출했다면 GitHub에서 해당 토큰을 즉시 삭제(Revoke)하고 새로 만든다.
- 토큰이 만료되면 push 시 인증 오류가 난다. 새 토큰을 만들고, `store`를 쓴 경우 `~/.git-credentials`의 기존 값을 지운 뒤 다시 입력한다.

---

## 13. 부록: 용어 정리

| 용어 | 의미 |
|---|---|
| Git | 파일의 변경 이력을 저장하고 여러 버전을 관리하는 분산 버전 관리 시스템 |
| 저장소(repository) | Git이 추적하는 프로젝트 폴더 |
| working tree | 현재 작업 중인 파일 상태 |
| staging area | 다음 커밋에 포함할 파일을 올려 두는 영역 |
| commit | 특정 시점의 변경 내용을 이력으로 저장하는 단위 |
| branch | 작업 흐름을 분리하는 포인터 |
| Pull Request(PR) | 한 브랜치의 변경을 다른 브랜치에 합쳐 달라고 요청하는 GitHub 기능 |
| diff | 기준 시점과 현재 파일의 차이 |
| API | 프로그램이 다른 서비스의 기능을 호출하는 통신 규칙 |
| REST / JSON | HTTP 요청·응답 방식과 구조화된 데이터 표현 형식 |
| 환경 변수 | 코드 밖에서 실행 환경별 값을 전달하는 운영체제 변수 |
| CLI | 터미널에서 명령어로 사용하는 인터페이스 |
| 프롬프트 | AI에게 작업 목적과 출력 형식을 설명하는 입력문 |
| bullet(불릿) | Markdown 목록의 각 항목을 나타내는 `-` 또는 `*` 기호 |
| remote / origin | 로컬 저장소와 연결된 원격 저장소와 그 기본 이름 |
| Personal Access Token | GitHub HTTPS 인증에서 비밀번호 대신 쓰는 토큰 |
| safe mode | 외부 전송 전에 민감 정보와 diff 크기를 제한하는 실행 모드 |
