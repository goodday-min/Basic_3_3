### codysse AI/SW BASIC 3-3   
# Git 변경을 읽고 초안을 써 주는 AI 도우미 : CommitMate

Git 저장소의 변경 사항(`git status`, `git diff`)을 수집해 Codyssey Public API에 전달하고, 변경 내용에 맞는 **커밋 메시지**와 **Pull Request 제목·본문 초안**을 터미널에 출력하는 Python CLI 도구다.

생성된 문구는 정답이 아니라 **초안**이다. 사용자가 검토한 뒤 직접 커밋하거나 PR에 붙여 넣는다. `git push`나 GitHub PR 등록 같은 원격 반영은 하지 않는다.

## 목차

1. [프로젝트 소개](#1-프로젝트-소개)
2. [설치 및 실행](#2-설치-및-실행)
3. [명령어와 옵션](#3-명령어와-옵션)
4. [출력 예시](#4-출력-예시)
5. [주의사항](#5-주의사항)
6. [동작 흐름](#6-동작-흐름)
7. [프로젝트 구조](#7-프로젝트-구조)
8. [핵심 개념](#8-핵심-개념)
9. [요구사항 구현 확인](#9-요구사항-구현-확인)
10. [트러블슈팅](#10-트러블슈팅)
11. [배운 점과 한계](#11-배운-점과-한계)
12. [GitHub 업로드 절차](#12-github-업로드-절차)
13. [부록](#13-부록)

---

## 1. 프로젝트 소개

### 1.1 해결하려는 문제

Git 변경 내용을 읽고 적절한 커밋 메시지와 PR 설명을 작성하는 일은 시간이 들고, 사람마다 형식이 달라지기 쉽다. 이 도구는 변경 내용을 AI에 전달해 **일관된 형식의 초안**을 만든다.

### 1.2 주요 기능

- `status`: 현재 브랜치, 변경 파일 목록, diff 확인 (AI 요청 없음)
- `commit`: 커밋 메시지 초안 생성
- `pr`: PR 제목과 본문(Why / What / How to Test) 초안 생성
- 변경 요약 로그: 변경 파일 수, 추가·삭제된 줄 수 출력
- `--model`, `--temperature`, `--max-tokens`: AI 요청 파라미터 조정
- `--safe-mode`: diff 속 민감 정보 마스킹과 전송량 제한
- 출력 형식 검증: 제목 길이, PR 섹션·불릿 확인, 실패 시 최대 1회 재생성
- 예외 처리: API 키 누락, 네트워크·인증 오류, 응답 형식 오류

---

## 2. 설치 및 실행

### 2.1 요구 환경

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

### 2.2 저장소 내려받기

~~~bash
git clone https://github.com/<GitHub 사용자명>/<저장소 이름>.git    # <GitHub 사용자명>과 <저장소 이름>을 실제 값으로 바꾼다
cd <저장소 이름>
~~~

### 2.3 API 키 설정

API 키는 **환경 변수 `AI_API_KEY`로만** 전달하고, 코드나 파일에 직접 적지 않는다. 입력할 때 화면에 문자가 보이지 않는 것은 정상이다.

~~~bash
read -rsp 'Codyssey API 키 입력: ' AI_API_KEY; echo            # API 키를 현재 터미널 세션에 저장 (입력 내용은 화면에 표시되지 않음)
export AI_API_KEY

# 키 값은 출력하지 않고 설정 여부만 확인
if [ -n "$AI_API_KEY" ]; then echo 'API 키가 설정되었습니다.'; else echo 'API 키가 설정되지 않았습니다.'; fi
~~~

이 설정은 현재 터미널 창에서만 유지된다. 새 터미널을 열면 다시 설정한다.

> 📷 **캡처 01. API 키 환경 변수 설정 확인**  
> 위 명령 실행 후 `API 키가 설정되었습니다.`가 보이는 화면. 키 값은 화면에 나오지 않아야 한다.

<img width="1565" height="87" alt="image" src="https://github.com/user-attachments/assets/cc2e8711-835f-48c0-af01-ada9a18c0e5c" />

### 2.4 실행

이 도구는 **Git이 초기화된 프로젝트 루트 디렉토리**에서 실행한다. 다른 저장소에 쓰려면 그 저장소 루트로 이동한 뒤 `main.py`의 경로를 지정한다.

~~~bash

python3 main.py status                            # 변경 사항 확인 (AI 요청 없음)

python3 main.py commit                            # 커밋 메시지 초안 생성

python3 main.py pr                                # PR 제목/본문 초안 생성

cd ~/다른-프로젝트                                # 다른 저장소에서 사용하는 경우
python3 ~/<저장소 이름>/main.py commit
~~~

---

## 3. 명령어와 옵션

### 3.1 명령어

| 명령 | 하는 일 | API 요청 |
|---|---|---|
| `status` | 브랜치, 변경 파일 목록, diff 출력 | 없음 |
| `commit` | 커밋 메시지 초안 생성 | 정상 1회, 재생성 시 최대 2회 |
| `pr` | PR 제목·본문 초안 생성 | 정상 1회, 재생성 시 최대 2회 |

변경 사항이 없거나 API 키가 없으면 `commit`, `pr`도 API를 호출하지 않고 바로 종료한다.

> 📷 **캡처 02. status 명령 실행**  
> 파일을 하나 수정한 상태에서 `python3 main.py status` 실행. 브랜치, 변경 파일 목록, diff가 함께 보이도록 캡처한다.
<img width="692" height="332" alt="image" src="https://github.com/user-attachments/assets/f730d4dd-1e7e-4831-9869-aa6ac42cdd28" />



### 3.2 공통 옵션

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--model` | `gpt-5.5` | 사용할 AI 모델 이름 |
| `--temperature` | `0.2` | 일반 모델의 응답 다양성 조절. GPT-5 계열에는 전송하지 않는다 (8.4 참고) |
| `--max-tokens` | 명령별 기본값 | 응답 최대 길이(토큰). GPT-5 계열은 `max_completion_tokens`로 변환해 전송한다 |
| `--safe-mode` | 꺼짐 | 민감 정보 마스킹과 diff 전송량 제한 (5.1 참고) |

~~~bash
python3 main.py commit --model gpt-5.5 --max-tokens 500            # 옵션 사용 예
python3 main.py pr --safe-mode
~~~

### 3.3 옵션이 반복 실험과 재현에 유리한 이유

모델, temperature, 최대 토큰 수를 코드 상수가 아니라 CLI 옵션으로 받기 때문에 실험 조건을 바꾸고 다시 재현하기가 쉽다.

- **코드 수정 없이 조건만 바꾼다**: 값을 바꾸려고 `main.py`를 고치면 그 수정 자체가 `git diff`에 잡혀 AI 입력이 달라진다. 옵션을 쓰면 같은 변경 사항(diff)을 그대로 두고 파라미터만 바꿔 비교할 수 있다.
- **한 번에 한 변수만 바꿔 비교한다**: 기본값을 기준으로 두고 `--temperature`나 `--max-tokens` 하나만 바꿔 실행하면, 결과 차이가 어떤 파라미터 때문인지 구분할 수 있다. 실제로 temperature만 바꿔 비교한 결과는 8.4의 캡처 12·13에 정리했다.
- **실행 명령이 곧 실험 기록이다**: 사용한 모델과 값이 명령 줄에 모두 드러나므로, 같은 명령을 다시 실행하면 같은 조건이 재현된다. 터미널 기록이나 README에 명령만 남겨도 다른 사람이 같은 실험을 반복할 수 있다.
- **기본값이 비교 기준이 된다**: 옵션을 생략하면 항상 같은 기본값(`gpt-5.5`, `0.2`, 명령별 토큰 수)으로 실행되므로, 실험 결과를 기본 동작과 비교할 수 있다.

~~~bash
# 같은 diff에 대해 조건 하나씩만 바꿔 비교하는 예
python3 main.py commit                                                    # 기준: 기본값
python3 main.py commit --model gemini-3.1-flash-lite --temperature 0.0    # 모델·temperature 변경
python3 main.py commit --model gemini-3.1-flash-lite --temperature 1.5    # temperature만 변경
python3 main.py pr --max-tokens 200                                       # 토큰 상한을 줄여 본문이 잘리는지 확인
~~~

단, 같은 옵션으로 실행해도 AI 응답이 매번 완전히 같지는 않다. 옵션이 보장하는 것은 **같은 조건으로 다시 요청할 수 있다는 것**이다. 또 GPT-5 계열에는 temperature를 보내지 않으므로, temperature 비교 실험은 이를 지원하는 모델로 해야 한다(8.4 참고).

> 📷 **캡처 03. CLI 옵션으로 파라미터 변경**  
> `python3 main.py commit --model <다른 지원 모델> --temperature 0.0 --max-tokens 300`처럼 기본값과 다른 옵션으로 실행한 화면.
<img width="1173" height="132" alt="image" src="https://github.com/user-attachments/assets/62307b9d-78e3-49e4-81a3-08802d14884e" />

---

## 4. 출력 예시

> 아래는 예시이며, 실제 문구는 변경 내용과 모델 응답에 따라 달라진다.

### 4.1 커밋 메시지 생성

~~~bash
python3 main.py commit
~~~

~~~text
[INFO] Git 변경 사항 수집 완료
[INFO] Codyssey AI API 요청 중...
[INFO] AI API 호출 횟수: 1회

=== 커밋 메시지 ===
feat: 온도 테스트를 위한 설정 파일 추가

- temperature_test.txt 파일 생성
- 온도 측정 및 테스트를 위한 초기 데이터 구조 정의
===================
~~~

> 📷 **캡처 04. commit 명령 실제 실행**  
> `python3 main.py commit` 실행. 변경 요약 로그, 호출 횟수 1회, `=== 커밋 메시지 ===` 구획이 모두 보이게 캡처한다.

<img width="682" height="253" alt="image" src="https://github.com/user-attachments/assets/58cf74a2-d1f0-4aab-b487-2519febcc838" />

### 4.2 PR 초안 생성

~~~bash
python3 main.py pr
~~~

> 📷 **캡처 05. pr 명령 실제 실행**  
> feature 브랜치에서 `python3 main.py pr` 실행. 현재 브랜치, PR 제목, Why/What/How to Test 본문이 모두 보이게 캡처한다. 길면 두 장으로 나눠도 된다.

<img width="1295" height="502" alt="image" src="https://github.com/user-attachments/assets/3bf621a6-4a9e-493d-8060-1370bae286e2" />

### 4.3 형식 검증 실패 후 재생성

~~~text
[INFO] Codyssey AI API 요청 중...
[INFO] AI API 호출 횟수: 1회
[WARN] 출력 형식이 기준에 맞지 않아 1회 재생성합니다.
[INFO] AI API 호출 횟수: 2회
~~~

검증에 실패하면 어긴 규칙을 수정 지시로 프롬프트에 넣어 최대 1회 재생성한다. 재생성 후에도 기준을 충족하지 못하면 경고를 출력하고, 사용자가 직접 검토·수정한다.

#### 재생성과 후처리 비교, 그리고 재생성을 고른 이유

과제는 형식 규칙을 "검증 후 재생성" 또는 "후처리" 중 하나로 적용하도록 요구한다. 두 방식을 비교한 뒤 재생성을 택했다.

| 구분 | 재생성 (어긴 규칙을 알려 주고 다시 요청) | 후처리 (받은 응답을 코드로 고침) |
|---|---|---|
| 장점 | AI가 내용을 이해한 채로 다시 쓰므로 문장이 자연스럽다. 제목이 길면 핵심을 남겨 줄이고, 빠진 섹션은 변경 내용에 맞는 불릿으로 채운다 | API를 다시 부르지 않아 비용과 대기 시간이 늘지 않는다. 같은 입력에 항상 같은 결과가 나온다 |
| 단점 | API 호출이 1회 늘어 비용과 시간이 든다. 다시 요청해도 규칙을 또 어길 수 있다 | 기계적으로 고친다. 72자에서 자르면 문장이 중간에 끊기고, 빠진 섹션에는 "- (내용 없음)" 같은 의미 없는 불릿만 채울 수 있다 |
| 잘 맞는 경우 | 내용을 새로 써야 하는 오류 (제목 길이 초과, 섹션·불릿 누락) | 내용과 무관한 표기 오류 (역슬래시·백틱 같은 Markdown 잔여물, 앞뒤 공백) |

**재생성을 고른 이유**

- 이 도구의 목적은 **바로 쓸 수 있는 초안**이다. 잘린 제목이나 빈 섹션은 형식 검사는 통과해도 결국 사람이 다시 써야 하므로, 후처리만으로는 목적을 채우지 못한다.
- 비용 증가가 제한적이다. 재생성은 **최대 1회**로 막아 실행당 요청이 과제 권장 범위(1~2회) 안에 머문다. 형식을 잘 지키는 대부분의 실행은 1회로 끝난다.
- 재생성해도 규칙을 어기면 더 요청하지 않고 경고를 출력해, 무한 재시도나 비용 폭증을 막는다.
- 단, 내용과 무관한 Markdown 잔여물 정리는 재생성할 이유가 없으므로 출력 전에 코드로 후처리한다(8.5 참고). 즉 **구조 오류는 재생성, 표기 오류는 후처리**로 나눠 처리한다.

> 📷 **캡처 06. 형식 검증 실패 후 재생성**

<img width="558" height="175" alt="image" src="https://github.com/user-attachments/assets/47d3210e-3a40-401a-80f4-3547e33a8996" />


### 4.4 변경 사항이 없는 경우

~~~text
[INFO] 변경 사항이 없습니다.
[INFO] AI 요청을 실행하지 않고 종료합니다.
~~~

> 📷 **캡처 07. 변경 사항이 없을 때**  
> 커밋을 마쳐 `git status`가 깨끗한 상태에서 `python3 main.py commit` 실행. API를 호출하지 않고 끝나는 화면.

<img width="636" height="70" alt="image" src="https://github.com/user-attachments/assets/571006b6-3cd8-44a8-b3ec-96815cf81567" />

### 4.5 API 키가 설정되지 않은 경우

~~~text
[INFO] AI API 호출 횟수: 0회
[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.
~~~

> 📷 **캡처 08. API 키가 없을 때**  
> `env -u AI_API_KEY python3 main.py commit` 실행. 현재 터미널의 키를 지우지 않고 키 없는 상황을 재현할 수 있다. `호출 횟수: 0회`가 보여야 한다.

<img width="982" height="63" alt="image" src="https://github.com/user-attachments/assets/b4e6a615-89c3-4989-8a27-d8917d777291" />

### 4.6 출력 형식 규칙

생성 결과는 아래 규칙으로 검증한다.

| 대상 | 규칙 |
|---|---|
| 커밋 제목 | 1줄, 50자 이내 권장, 최대 72자 |
| 커밋 본문 | 선택. 포함하면 변경 파일 1~3개 언급 또는 핵심 변경 1~2개를 불릿으로 요약 |
| PR 제목 | 1줄, 최대 80자 |
| PR 본문 | `Why` / `What` / `How to Test` 섹션 헤더 필수, 섹션마다 불릿 1개 이상 |

---

## 5. 주의사항: 민감정보·비용

### 5.1 민감 정보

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

#### 마스킹의 한계

safe mode의 마스킹은 정해 둔 **패턴(정규표현식)과 일치하는 문자열만** 찾아 바꾼다. 그래서 다음과 같은 경우는 놓치거나 잘못 바꿀 수 있다.

| 한계 | 예시 | 결과 |
|---|---|---|
| 패턴에 없는 형태의 비밀 정보 | `password = myp@ss`, DB 접속 주소, 전화번호, 주민등록번호 | 그대로 전송된다 |
| 형태를 바꾼 값 | Base64로 인코딩한 키, 여러 줄로 나눠 적은 키, 문자열을 이어 붙여 만든 키 | 패턴과 일치하지 않아 놓친다 |
| 오탐 | 키처럼 보이는 해시값, UUID, 테스트용 긴 문자열 | 필요 없는 값까지 `[REDACTED]`로 바뀌어 AI가 맥락을 잃는다 |
| diff 밖의 정보 | `git status`의 파일 이름 (예: `prod-secret.json`) | 파일 이름 자체는 마스킹하지 않는다 |
| 전송량 제한의 성격 | 최대 10개 파일·200줄 | 앞부분만 보내는 것이라, 비밀 정보가 앞부분에 있으면 그대로 포함된다 |

#### 추가 방어책

- **커밋 전에 막기**: 키는 `.env` 같은 파일에 두고 `.gitignore`로 제외한다. 처음부터 diff에 들어가지 않는 것이 가장 확실하다.
- **보내기 전에 확인하기**: `python3 main.py status`로 diff를 먼저 보고, 민감한 내용이 있으면 `commit`/`pr`를 실행하지 않거나 `--safe-mode`를 켠다.
- **도구로 한 번 더 검사하기**: gitleaks, git-secrets 같은 비밀 정보 탐지 도구를 pre-commit 훅으로 걸어 두면, 패턴 기반 마스킹이 놓친 값을 커밋 단계에서 잡을 수 있다.
- **테스트에는 가짜 값만 쓰기**: 마스킹을 확인할 때도 실제 키가 아닌 가짜 값(`sk-test-fake-...`)을 쓴다.
- **노출되면 즉시 폐기하기**: 키가 외부로 전송되었거나 커밋에 남았다면, 지우는 것만으로는 부족하다. 해당 키를 폐기하고 새로 발급한다.
- **패턴 확장하기**: 프로젝트에 맞는 비밀 정보 형태가 있으면 마스킹 패턴에 추가한다(11.2 개선 방향 3순위).

~~~bash
# 마스킹 동작 확인 (가짜 값으로만 테스트한다)
python3 -c 'from main import sanitize_diff; print(sanitize_diff("diff --git a/test.txt b/test.txt\n+API_KEY=sk-test-fake-1234567890\n+user@example.com"))'
~~~

> 📷 **캡처 09. safe mode 마스킹과 실행**  
> 위 명령 결과에서 가짜 키와 이메일이 `[REDACTED]`로 바뀐 화면, 그리고 `python3 main.py commit --safe-mode` 실행 화면. 실제 키는 절대 넣지 않는다.
> 
<img width="430" height="81" alt="image" src="https://github.com/user-attachments/assets/16824601-eb1c-4997-90fb-5193fe784bc8" />

> `python3 main.py commit --safe-mode` 실행 화면: 마스킹과 최대 10개 파일·200줄 제한을 적용한 diff로 커밋 메시지를 생성한다.

![캡처 09 safe mode로 commit 실행](docs/images/09-safe-mode-commit.png)

<img width="1111" height="486" alt="image" src="https://github.com/user-attachments/assets/0957db0e-ba7a-4274-b1e3-6876c7c0ed97" />

### 5.2 비용과 요청 횟수

- `commit`, `pr`는 정상 실행 시 **API 요청 1회**만 보낸다.
- 형식 검증에 실패하면 최대 1회 재생성하므로 실행당 **총 2회 이내**다.
- API 키가 없거나 변경 사항이 없으면 API를 호출하지 않는다.
- 실제 호출 횟수는 매번 로그로 출력된다.
- `status`로 변경 내용을 먼저 확인한 뒤 `commit`/`pr`를 실행하는 것을 권장한다.
- diff가 매우 크면 토큰 사용량이 늘어나므로 `--safe-mode`로 전송량을 제한한다.

### 5.3 결과 검토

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

### 7.1 주요 함수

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

### 7.2 브랜치 작업 흐름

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

<img width="978" height="212" alt="image" src="https://github.com/user-attachments/assets/050d85b1-6f7c-4ddd-8b62-e5868ed952c1" />

| Git 명령어 | 확인할 수 있는 정보 |
|---|---|
| `git status` | 수정·추가·삭제된 파일과 스테이징 여부 |
| `git status --short` | 사람이 읽거나 프로그램에서 처리하기 좋은 간결한 상태 표시 |
| `git status --porcelain` | 자동화에서 사용하는 안정적인 형식의 상태 정보 |
| `git diff` | 스테이징되지 않은 추적 파일의 변경 내용 |
| `git diff --cached` | 다음 커밋에 포함되도록 스테이징한 변경 내용 |
| `git diff HEAD` | 마지막 커밋 대비 스테이징·미스테이징된 추적 파일 변경 내용 (HEAD가 있는 경우) |

`git status --short`는 파일의 추가·수정·삭제 상태를, `git diff`는 실제 코드 차이를 보여 준다. 프로그램은 두 결과를 묶어 AI 입력으로 사용한다. 변경 요약 로그는 diff를 분석해 변경 파일 수와 추가·삭제된 줄 수를 세며, `+++`, `---` 파일 헤더는 줄 수에서 제외한다. 변경이 없으면 의미 없는 API 호출을 하지 않는다.

>예를 들어 git status만 AI에게 전달하면 main.py가 수정됐다는 것은 알지만, 무엇을 왜 수정했는지는 파악하기 어렵습니다.  
반대로 git diff만 전달하면 실제 코드 변경은 알 수 있지만, 미추적 신규 파일이나 전체 스테이징 상태는 파악하기 어렵습니다.  
그래서 이번 과제에서는 두 정보를 함께 수집하여 AI가 변경 내용을 더 정확하게 이해하도록 설계했습니다.




- git status는 변경 현황이고, git diff는 변경 상세 내역입니다  

### 8.2 Python에서 Git 실행

#### subprocess를 이용한 외부 명령어 실행

`subprocess.run()`에 `capture_output=True`, `text=True`를 주어 Git 출력을 문자열로 받는다. 반환 코드가 0이 아니면 `RuntimeError`를 발생시켜 오류를 숨기지 않는다.

>`subprocess`는 Python 밖의 프로그램이나 명령어를 실행하고 결과를 가져올 수 있는 표준 라이브러리야. 
> Python이 Git 자체를 구현하는 것이 아니라 설치된 Git 프로그램을 호출해 결과를 전달받는 방식이야.

```mermaid
sequenceDiagram
    participant P as Python 프로그램
    participant G as Git 프로세스
    participant R as 로컬 Git 저장소
    P->>G: subprocess.run
    G->>R: status / diff 조회
    R-->>G: 변경 정보
    G-->>P: stdout, stderr, returncode
    P->>P: 출력 텍스트를 프롬프트 입력으로 변환
```


### 8.3 REST API 요청과 응답 처리

<img width="930" height="150" alt="image" src="https://github.com/user-attachments/assets/8d7fb576-9f88-4a35-892f-be1243da7bbe" />


```mermaid
sequenceDiagram
    participant C as Python CLI (Client)
    participant S as AI API (Server)
    C->>S: HTTPS POST (인증 헤더 + JSON 요청)
    S->>S: 인증 / 입력 검증 / 모델 추론
    S-->>C: HTTP 상태 코드 + JSON 응답
    C->>C: 응답 해석 및 형식 검증
```


1. **요청 구성**: HTTP POST 본문(JSON)에 모델 이름과 메시지(프롬프트)를 담고, `Authorization: Bearer <API 키>` 헤더로 인증한다.
2. **응답 처리**: 응답 JSON에서 `choices[0].message.content`를 꺼내 출력한다.
3. **예외 대응**: API 키 누락은 요청 전에 확인해 호출 없이 종료한다. 네트워크 오류, 인증 실패(401), 지원하지 않는 모델, JSON 형식 오류는 구분해 원인이 담긴 메시지를 출력한다.

> 📷 **캡처 11. API 호출 실패 시 오류 메시지**  
> `AI_API_KEY=invalid python3 main.py commit`(인증 실패) 또는 `--model not-a-model`(모델 오류)로 실행해 원인이 담긴 오류 메시지가 보이는 화면.

> 인증 실패: 잘못된 키로 요청하면 401 인증 오류와 원인을 출력한다.

![캡처 11 인증 실패 오류 메시지](./docs/images/11-auth-error.png)

> 모델 오류  
<img width="1735" height="202" alt="image" src="https://github.com/user-attachments/assets/4027064d-5dab-4e41-bdd1-e8e4115856e6" />

<img width="1242" height="267" alt="image" src="https://github.com/user-attachments/assets/269f1b41-2011-4a62-9e08-346e94693eaa" />

#### Git 수집과 API 호출을 분리한 이유

Git 변경 사항을 모으는 부분(`run_git_command`, `collect_git_changes`)과 AI API를 호출하는 부분(`call_codyssey_api`)을 별도 함수로 나눴다. 두 부분은 하는 일과 실패하는 이유가 다르기 때문이다.

| 구분 | Git 수집 | API 호출 |
|---|---|---|
| 책임 | 로컬 저장소에서 status·diff를 읽어 문자열로 돌려준다 | 완성된 프롬프트를 보내고 응답 텍스트를 꺼낸다 |
| 입력 | 현재 폴더의 Git 저장소 | 프롬프트, 모델, temperature, 최대 토큰 수, API 키 |
| 출력 | status 문자열, diff 문자열 | AI가 생성한 텍스트 |
| 실패 원인 | Git 저장소가 아님, Git 명령 오류 | 키 누락, 네트워크 오류, 인증 실패, 모델 오류, 응답 형식 오류 |
| 외부 의존 | 없음 (로컬에서만 동작) | 네트워크와 외부 서비스, 비용 발생 |

**분리해서 얻는 장점**

- **비용을 아낀다**: Git 결과를 먼저 받아 변경 사항이 없는지 확인한 뒤에만 API를 부른다. `status` 명령은 API 키 없이도 동작한다.
- **오류 원인이 분명하다**: Git 오류와 API 오류가 서로 다른 함수에서 나므로, 오류 메시지만 보고 어느 단계 문제인지 알 수 있다.
- **중간 단계를 끼워 넣기 쉽다**: 수집과 호출 사이에 safe mode 마스킹, 변경 요약, 프롬프트 작성을 순서대로 넣을 수 있다. 수집 함수와 호출 함수는 바꿀 필요가 없다.
- **따로 확인하고 바꿀 수 있다**: Git 수집은 API 없이 확인할 수 있고, API 제공자나 요청 형식이 바뀌어도 `call_codyssey_api`만 고치면 된다.


### 8.4 파라미터가 결과에 주는 영향

| 파라미터 | 영향 | 이 도구에서의 권장 |
|---|---|---|
| `temperature` | 낮으면(0~0.3) 같은 입력에 비슷한 결과가 나와 형식이 안정적이다. 높으면(0.7 이상) 표현이 다양해지지만 형식을 벗어나기 쉽다 | 커밋/PR은 형식이 중요하므로 낮은 값이 적합 |
| `max_tokens` | 응답 길이의 상한. 너무 작으면 PR 본문이 중간에 잘리고, 너무 크면 비용이 늘 수 있다 | PR 본문이 잘리지 않을 정도로 설정 |
| `model` | 모델에 따라 요약 품질, 속도, 비용, 지원 파라미터가 다르다 | 기본값 `gpt-5.5` |

GPT-5 계열 모델은 `max_tokens` 대신 `max_completion_tokens`를 받고 `temperature` 조정을 지원하지 않아, 이 모델을 쓸 때는 temperature를 보내지 않도록 처리했다. 따라서 기본 모델에서는 `--temperature` 값이 결과에 반영되지 않는다.

#### temperature 비교 실험

`temperature`는 AI가 답변을 만들 때 얼마나 정해진 방식대로 답할지, 아니면 다양한 표현을 시도할지 조절하는 값이다. 기본 모델(GPT-5 계열)에는 temperature가 전송되지 않으므로, temperature를 지원하는 `gemini-3.1-flash-lite`로 두 가지 실험을 했다.

**실험 1. 같은 변경으로 커밋 메시지 생성 (0.1 / 0.9)**

새 파일 `temperature_test.txt`를 만든 같은 상태에서 `--max-tokens 200`은 고정하고 temperature만 바꿔 `commit`을 실행했다.

| temperature | 커밋 제목 | 본문 불릿 |
|---|---|---|
| 0.1 | feat: 온도 테스트를 위한 설정 파일 추가 | 파일 생성 / 초기 데이터 구조 정의 |
| 0.9 | feat: 온도 테스트를 위한 초기 파일 생성 | 파일 신규 추가 / 기본 환경 설정 구성 |

두 결과 모두 `feat:` 제목과 불릿 2개라는 형식은 같고, 단어 선택만 달라졌다. 프롬프트가 출력 형식을 강하게 지정하고 있어 temperature를 올려도 형식은 유지되고 표현만 조금 바뀐다.

> 📷 **캡처 12. temperature 0.1과 0.9로 커밋 메시지 비교**  
> 같은 변경에 temperature만 바꿔 실행했다. 형식은 같고 "설정 파일 추가"가 "초기 파일 생성"으로 바뀌는 등 표현만 달라졌다.

![캡처 12 temperature 0.1과 0.9로 커밋 메시지 비교](docs/images/12-temperature-commit.png)

**실험 2. 창의적인 프롬프트 (0.0 / 1.5)**

형식 제약이 없는 질문("스마트폰 없이 하루를 보내도록 돕는 앱 이름과 광고 문구 5개")을 `call_codyssey_api`로 직접 보내, 최대 토큰 300에서 temperature 0.0과 1.5를 비교했다.

| 항목 | temperature 0.0 | temperature 1.5 |
|---|---|---|
| 앱 이름 | 오프라인, 틈새시간, 아날로그 모드처럼 주제를 직접 드러내는 이름 | 숲의 숨결, 잉크와 펜, 아날로그 망명처럼 비유적인 이름 |
| 광고 문구 | 한 문장 위주로 짧고 무난함 | 두 문장으로 길어지고, 감각적인 묘사와 구체적 장면이 늘어남 |

이 경우에는 차이가 뚜렷했다. 형식 지시가 약한 창의적 과제일수록 temperature의 영향이 크게 드러난다.

> 📷 **캡처 13. temperature 0.0과 1.5로 창의적 응답 비교**  
> 같은 프롬프트에서 0.0은 직관적인 이름과 짧은 문구를, 1.5는 비유적인 이름과 더 길고 감각적인 문구를 만들었다.

![캡처 13 temperature 0.0과 1.5로 창의적 응답 비교](docs/images/13-temperature-creative.png)

**정리**

- 커밋·PR처럼 형식이 정해진 출력은 temperature를 올려도 형식은 유지되고 표현만 조금 달라진다. 안정성을 위해 낮은 값(기본 0.2)을 쓴다.
- 형식 제약이 약한 창의적 출력은 temperature가 높을수록 표현이 눈에 띄게 다양해진다.
- 각 조건을 한 번씩만 실행했으므로, 차이의 일부는 매 실행마다 생기는 무작위성일 수 있다. temperature는 다양성을 높일 가능성을 조절할 뿐 항상 다른 결과를 보장하지는 않는다.

### 8.5 프롬프트 설계와 출력 검증

- **커밋 프롬프트**: Conventional Commits 형식(`feat:`, `fix:`, `docs:` 등)의 한 줄 제목과, 필요하면 짧은 불릿 본문을 요구한다.
- **PR 프롬프트**: `Why`, `What`, `How to Test` 세 섹션과 섹션별 불릿을 요구한다.
- **검증이 필요한 이유**: AI는 지시를 받아도 형식을 어길 수 있다. 그래서 제목 길이와 섹션 존재 여부를 코드로 다시 확인하고, 불필요한 역슬래시·백틱 같은 Markdown 잔여물을 정리한다.
- **재생성**: 검증에 실패하면 경고만 출력하지 않고, 어긴 규칙을 수정 지시로 만들어 최대 1회 재생성한다.

#### 단계별 역할: 프롬프트 생성과 출력 후처리

| 단계 | 담당 | 하는 일 | 하지 않는 일 |
|---|---|---|---|
| 프롬프트 생성 | `build_commit_prompt`, `build_pr_prompt` | Git 상태·diff를 넣고, 출력 형식(Conventional Commits, Why/What/How to Test, 길이 규칙)을 지시한다 | 응답을 고치거나 판단하지 않는다 |
| API 호출 | `call_codyssey_api` | 프롬프트를 보내고 응답에서 텍스트만 꺼낸다 | 형식을 확인하지 않는다 |
| 형식 검증 | `validate_commit_output`, `validate_pr_output` | 제목 줄 수·길이, 섹션 헤더, 섹션별 불릿이 규칙에 맞는지 확인하고 어긴 항목을 돌려준다 | 내용을 고치지 않는다 |
| 재생성 | 검증 결과 + 프롬프트 | 어긴 항목을 수정 지시로 덧붙여 최대 1회 다시 요청한다 | 2회를 넘겨 요청하지 않는다 |
| 출력 후처리 | 출력 전 정리 로직 | 역슬래시·백틱 같은 Markdown 잔여물과 앞뒤 공백을 정리하고 `=== ... ===` 구획으로 나눠 출력한다 | 제목을 자르거나 섹션을 지어내지 않는다 |

프롬프트는 "무엇을 어떤 형식으로 쓸지"를 AI에게 알려 주는 단계이고, 후처리는 "받은 결과를 사람이 읽기 좋게 다듬는" 단계다. 형식이 틀린 경우는 후처리에서 억지로 고치지 않고 재생성으로 넘긴다(4.3 참고).

#### 컨텍스트·규칙·검증의 연결

```mermaid
flowchart LR
    subgraph CTX[컨텍스트: 무엇을 썼는가]
        S[git status<br/>변경 파일 목록]
        D[git diff<br/>실제 변경 내용]
        B[현재 브랜치<br/>PR 맥락]
    end
    subgraph RULE[형식 규칙: 어떻게 쓸 것인가]
        R1[커밋 제목 50자 권장·72자 최대]
        R2[PR 제목 80자]
        R3[Why / What / How to Test + 불릿]
    end
    CTX --> P[프롬프트]
    RULE --> P
    P --> AI[AI 응답]
    AI --> V{형식 검증}
    RULE -. 같은 규칙으로 확인 .-> V
    V -- 통과 --> O[후처리 후 출력]
    V -- 실패 --> F[어긴 규칙을 수정 지시로 추가]
    F --> P
```

| 정보 | 왜 필요한가 | 연결되는 결과 |
|---|---|---|
| `git status` | 어떤 파일이 바뀌었는지 알아야 본문에서 파일 1~3개를 언급할 수 있다 | 커밋 본문의 파일 언급, 변경 요약 로그 |
| `git diff` | 실제로 무엇이 바뀌었는지 알아야 제목과 What을 정확히 쓸 수 있다 | 커밋 제목, PR의 What |
| 현재 브랜치 | 브랜치 이름이 작업 목적을 담고 있어 PR의 배경을 추측하는 단서가 된다 | PR 제목, Why |
| 형식 규칙 | 프롬프트에 넣어 AI가 처음부터 형식을 지키게 하고, 검증에서도 같은 규칙으로 확인한다 | 검증 통과 여부, 재생성 지시 |

컨텍스트는 **내용의 정확성**을, 규칙은 **형식의 일관성**을 담당한다. 같은 규칙을 프롬프트와 검증에 함께 쓰기 때문에, AI가 형식을 어기면 무엇을 어겼는지 그대로 수정 지시로 돌려줄 수 있다.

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

### 9.1 실행 화면 목록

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
| 12 | temperature가 커밋 메시지에 주는 영향 (0.1 / 0.9) | `commit --model gemini-3.1-flash-lite --temperature 0.1` / `0.9` | 8.4 |
| 13 | temperature가 창의적 응답에 주는 영향 (0.0 / 1.5) | `call_codyssey_api(prompt, "gemini-3.1-flash-lite", 0.0 / 1.5, 300)` | 8.4 |
| 14 | GitHub push | `git push -u origin main`, `git push origin --all` | 12장 |

캡처 규칙

- 파일은 `docs/images/`에 위 이름(`01-api-key-set.png` 등)으로 저장한다.
- 실행한 명령 줄과 결과가 한 화면에 같이 보이게 캡처한다.
- API 키, 토큰, 이메일, 개인 폴더 경로처럼 노출되면 안 되는 값은 캡처 전에 가리거나 잘라 낸다.

### 9.2 검증에 사용한 명령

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
| `AI_API_KEY 환경변수가 설정되지 않았습니다` | 새 터미널에서 키를 다시 설정하지 않음 | 2.3의 API 키 설정을 다시 실행 |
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

### 11.1 배운 점

Git의 status와 diff가 AI 자동화의 입력 자료가 될 수 있고, Python CLI가 Git과 HTTP API를 잇는 중간 계층 역할을 할 수 있음을 확인했다. 결과 품질은 API 호출 자체보다 **어떤 입력과 형식 지시를 주는지**에 크게 좌우되었다. 또 API 키를 환경 변수로 분리하고, safe mode와 출력 검증, 검증 실패 시 재생성을 두어 자동 생성 결과를 그대로 믿지 않는 방법을 익혔다.

### 11.2 현재 한계와 개선 방향

**현재 한계**

- 원격 push와 실제 PR 등록은 과제 범위 밖이라 수동으로 진행한다.
- AI가 만든 메시지는 변경 의도를 잘못 이해할 수 있어 반드시 사람이 검토해야 한다.
- 마스킹·검증 함수가 맞게 동작하는지 매번 손으로 실행해 확인하고 있다.

**개선 방향과 우선순위**

영향도는 "문제가 생겼을 때 피해가 얼마나 큰가"와 "얼마나 자주 쓰이는가"를 기준으로 판단했다.

| 순위 | 추가 기능 | 영향도 | 근거 |
|---|---|---|---|
| 1 | 단위 테스트 추가 (마스킹·검증 함수) | 상 | 마스킹이 실패하면 API 키나 이메일이 외부 API로 그대로 전송된다. 보안과 직결되는데 지금은 수동 확인뿐이라 코드를 고칠 때마다 회귀를 놓칠 수 있다. 외부 API 없이 테스트할 수 있어 구현 비용도 낮다. |
| 2 | 응답을 JSON schema로 구조화 | 상 | 형식 검증에 실패하면 재생성으로 API를 한 번 더 호출해 비용이 늘어난다. 제목과 섹션을 필드로 받으면 형식 오류와 재생성 횟수가 줄어 매 실행의 품질과 비용에 바로 영향을 준다. |
| 3 | safe mode 정책 설정 (마스킹 패턴, 파일·줄 제한 조정) | 중 | 저장소마다 비밀 정보 형태와 diff 크기가 달라 고정된 10개 파일·200줄 기준이 맞지 않을 수 있다. 다만 현재 기본 정책으로도 주요 위험은 막고 있다. |
| 4 | 팀 컨벤션 설정 파일 (예: `.ai-gitgen.yml`) | 중 | 팀마다 커밋 prefix, 스코프, PR 템플릿이 달라 같은 도구를 여러 저장소에 쓰려면 필요하다. 개인 사용에서는 지금 형식으로도 충분해 1·2순위보다 뒤에 둔다. |
| 5 | GitHub API 연동 (PR 자동 등록) | 하 | 수동 붙여넣기를 줄여 주지만, 과제 제약상 원격 자동 반영은 구현하지 않으며 사람 검토 단계를 건너뛸 위험도 있다. |

> API 키, 세션 ID, 개인 이메일 같은 민감 정보는 README·스크린샷·커밋에 남기지 않는다. push 전에 `git status`, `git diff`, `.gitignore`를 다시 확인한다.

---

## 12. GitHub 업로드 절차

작업한 프로젝트를 GitHub 원격 저장소에 올리는 절차다. 아래 경로와 이름은 자리표시이므로 본인 환경에 맞게 바꾼다.

| 자리표시 | 의미 |
|---|---|
| `<Windows 작업 폴더>` | Windows에서 README를 작성한 폴더 (WSL에서는 `/mnt/c/Users/...` 형태) |
| `<프로젝트 폴더>` | Ubuntu(WSL2) 안의 프로젝트 폴더 |
| `<GitHub 사용자명>`, `<저장소 이름>` | GitHub 계정 이름과 새로 만들 저장소 이름 |

### 12.1 Windows에서 작성한 README를 Ubuntu 프로젝트로 복사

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

### 12.2 변경 사항 커밋

~~~bash
git status                        # 커밋할 파일과 제외할 파일 확인
git diff                          # API 키·이메일 같은 민감 정보가 없는지 확인
git add README.md main.py .gitignore
git commit -m "docs: add usage guide to README"
~~~

### 12.3 GitHub에 빈 저장소 만들기

1. GitHub에 로그인한 뒤 오른쪽 위 `+` → **New repository**를 누른다.
2. Repository name에 `<저장소 이름>`을 입력한다.
3. **Add a README file, .gitignore, license는 모두 체크하지 않는다.** 로컬에 이미 커밋이 있으므로 원격을 비워 두어야 push 충돌이 나지 않는다.
4. **Create repository**를 누르고, 화면에 나온 HTTPS 주소를 복사한다.

### 12.4 원격 저장소 연결과 push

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

> 📷 **캡처 14. GitHub push 성공**  
> `git push -u origin main`과 `git push origin --all` 실행 결과. 토큰 입력 줄은 화면에 표시되지 않지만, 혹시 보이는 값이 있으면 가리고 캡처한다.

<img width="1090" height="421" alt="image" src="https://github.com/user-attachments/assets/769e1bc7-7bfb-499a-838a-02cfd268f581" />

### 12.5 비밀번호 대신 Personal Access Token 사용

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

### 12.6 토큰 반복 입력 줄이기 (credential.helper)

매번 토큰을 입력하지 않으려면 Git의 자격 증명 도우미를 설정한다.

~~~bash
# 메모리에 1시간(3600초) 동안 기억 (파일로 저장하지 않음)
git config --global credential.helper 'cache --timeout=3600'

# 또는 디스크에 저장해 계속 기억 (~/.git-credentials에 평문으로 저장됨)
git config --global credential.helper store
~~~

`store`는 토큰을 암호화하지 않고 홈 폴더 파일에 저장하므로 개인 PC에서만 사용한다. 설정 후 처음 한 번 push할 때 토큰을 입력하면 그 뒤로는 묻지 않는다.

### 12.7 업로드 확인과 주의사항

~~~bash
git log --oneline --graph --decorate --all   # 로컬 브랜치 병합 흐름 확인
git status                                   # working tree clean인지 확인
~~~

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
