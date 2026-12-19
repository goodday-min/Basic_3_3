import re
import argparse
import json
import os
import subprocess
import urllib.error
import urllib.request


DEFAULT_API_BASE_URL = "https://copa.codyssey.kr/v1"
DEFAULT_MODEL = "gpt-5.5"


def run_git_command(*args):
    """Git 명령을 실행하고 결과를 반환한다."""
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    return result.stdout.strip()


def collect_git_changes():
    """Git 상태와 변경 내용을 수집한다."""
    status = run_git_command("status", "--short")
    diff = run_git_command("diff")

    return status, diff

def summarize_git_changes(status, diff):
    """Git 변경 파일 수와 추가·삭제 줄 수를 계산한다."""
    changed_files = [
        line for line in status.splitlines()
        if line.strip()
    ]

    added_lines = sum(
        1
        for line in diff.splitlines()
        if line.startswith("+") and not line.startswith("+++")
    )

    deleted_lines = sum(
        1
        for line in diff.splitlines()
        if line.startswith("-") and not line.startswith("---")
    )

    return len(changed_files), added_lines, deleted_lines




def call_codyssey_api(prompt, model, temperature, max_tokens):
    """Codyssey Public API에 요청하고 AI 응답을 반환한다."""
    api_key = os.getenv("AI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "AI_API_KEY 환경변수가 설정되지 않았습니다."
        )

    api_base_url = os.getenv(
        "AI_API_BASE_URL",
        DEFAULT_API_BASE_URL,
    )

    api_url = f"{api_base_url.rstrip('/')}/chat/completions"

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    session_id = os.getenv("CODYSSEY_SESSION_ID")

    if session_id:
        headers["X-Codyssey-Session-Id"] = session_id


    # API 요청에 기본으로 포함할 항목
    request_body = {
        "model": model,
	"messages": [
	    {
	        "role": "user",
	        "content": prompt,
	    }
	],
    }

    # GPT-5 계열은 temperature 대신 max_completion_tokens 사용
    if model.startswith("gpt-5"):
        request_body["max_completion_tokens"] = max_tokens

    # 그 외 모델은 일반적인 옵션 사용
    else:
        request_body["temperature"] = temperature
        request_body["max_tokens"] = max_tokens





    request = urllib.request.Request(
        api_url,
        data=json.dumps(request_body).encode("utf-8"),
        headers=headers,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            response_text = response.read().decode("utf-8")
            response_data = json.loads(response_text)

    except urllib.error.HTTPError as error:
        error_body = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"API 요청 실패 ({error.code}): {error_body}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(
            f"네트워크 연결 실패: {error.reason}"
        )

    except json.JSONDecodeError:
        raise RuntimeError(
            "API 응답을 JSON으로 해석할 수 없습니다."
        )


    try:
        # API 응답에서 AI가 생성한 텍스트 추출
        content = response_data["choices"][0]["message"]["content"].strip()

        # AI 응답에 포함된 불필요한 역슬래시와 백택 제거
        return content.replace("\\", "").replace("`", "")

    except (KeyError, IndexError, TypeError):
        raise RuntimeError(
            f"예상하지 못한 API 응답 형식입니다: {response_data}"
        )



def sanitize_diff(diff, max_files=10, max_lines=200):
    """diff에서 민감정보를 가리고 전송량을 제한한다."""
    lines = diff.splitlines()
    sanitized_lines = []
    file_count = 0

    for line in lines:
        if line.startswith("diff --git "):
            file_count += 1

            if file_count > max_files:
                break

        if len(sanitized_lines) >= max_lines:
            break

        # API 키와 인증 헤더 형태의 값 가리기
        line = re.sub(
            r"(?i)(api[_-]?key|authorization|bearer)\s*[:=]\s*[^\s]+",
            r"\1=[REDACTED]",
            line,
        )

        # 이메일 주소 가리기
        line = re.sub(
            r"\b[\w.+-]+@[\w.-]+\.\w+\b",
            "[REDACTED_EMAIL]",
            line,
        )

        sanitized_lines.append(line)

    return "\n".join(sanitized_lines)





def build_commit_prompt(status, diff):
    """커밋 메시지 생성용 프롬프트를 만든다."""
    return f"""
너는 Git 커밋 메시지를 작성하는 개발 보조 AI야.

아래 Git 변경 사항을 분석해서 커밋 메시지를 작성해 줘.

작성 규칙:
- 첫 줄은 72자 이내의 커밋 제목
- 제목은 feat:, fix:, docs:, refactor:, chore: 중 하나로 시작
- 본문에는 핵심 변경 사항을 1~3개의 불릿으로 작성
- 변경된 파일 이름을 반드시 1개 이상 언급
- 설명은 한국어로 작성
- 불필요한 인사말이나 설명은 작성하지 않기

Git 상태:
{status}

Git diff:
{diff}
""".strip()


def build_pr_prompt(status, diff):
    """PR 초안 생성용 프롬프트를 만든다."""
    return f"""
너는 GitHub Pull Request 초안을 작성하는 개발 보조 AI야.

아래 Git 변경 사항을 바탕으로 PR 제목과 본문을 작성해 줘.

작성 규칙:
- PR 제목은 80자 이내
- 제목은 한 줄로 작성
- 본문은 반드시 아래 세 섹션을 포함
- 각 섹션에는 1개 이상의 불릿 포함
- 설명은 한국어로 작성

## Why
변경 배경과 문제를 작성한다.

## What
핵심 변경 사항을 작성한다.

## How to Test
테스트 방법을 작성한다.

Git 상태:
{status}

Git diff:
{diff}
""".strip()


def create_parser():
    """명령어와 옵션을 설정한다."""
    parser = argparse.ArgumentParser(
        description="Git 변경 사항 기반 커밋과 PR 초안 생성 도구"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    subparsers.add_parser(
        "status",
        help="Git 변경 상태를 확인한다.",
    )

    commit_parser = subparsers.add_parser(
        "commit",
        help="AI 커밋 메시지를 생성한다.",
    )
    commit_parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="사용할 AI 모델",
    )

    # commit 명령에서 안전 모드 사용
    commit_parser.add_argument(
        "--safe-mode",
        action="store_true",
        help="민감정보를 가리고 diff 크기를 제한한다.",
    )

    commit_parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="AI 응답의 창의성 정도",
    )
    commit_parser.add_argument(
        "--max-tokens",
        type=int,
        default=300,
        help="AI 응답의 최대 토큰 수",
    )

    pr_parser = subparsers.add_parser(
        "pr",
        help="AI PR 초안을 생성한다.",
    )
    pr_parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help="사용할 AI 모델",
    )
    pr_parser.add_argument(
        "--temperature",
        type=float,
        default=0.2,
        help="AI 응답의 창의성 정도",
    )
    pr_parser.add_argument(
        "--max-tokens",
        type=int,
        default=500,
        help="AI 응답의 최대 토큰 수",
    )

    # pr 명령에서 안전 모드 사용
    pr_parser.add_argument(
        "--safe-mode",
        action="store_true",
        help="민감정보를 가리고 diff 크기를 제한한다.",
    )


    return parser


def validate_commit_output(text):
    """커밋 메시지 형식을 검사한다."""
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    warnings = []

    if not lines:
        warnings.append("커밋 메시지 제목이 없습니다.")
        return warnings

    title = lines[0]

    # 커밋 제목 50자 권장 기준 검사
    if len(title) > 50:
        warnings.append(
            f"커밋 제목이 50자를 초과했습니다. 현재 길이: {len(title)}"
        )    




    # 커밋 제목 최대 길이 검사
    if len(title) > 72:
        warnings.append(
            f"커밋 제목이 72자를 초과했습니다. 현재 길이: {len(title)}"
        )

    body = lines[1:]

    if body:
        # 본문에 불릿이 있는지 검사
        has_bullet = any(
            line.startswith(("-", "*"))
            for line in body
        )

        if not has_bullet:
            warnings.append(
                "커밋 본문에 불릿이 없습니다."
            )

        # 본문에 파일 이름 또는 모듈 이름이 있는지 검사
        has_file_name = any(
            ".py" in line
            or ".md" in line
            or "파일" in line
            or "모듈" in line
            for line in body
        )

        if not has_file_name:
            warnings.append(
                "커밋 본문에 변경된 파일이나 모듈 언급이 없습니다."
            )

    return warnings


def validate_pr_output(text):
    """PR 제목과 본문 형식을 검사한다."""
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    warnings = []

    if not lines:
        warnings.append("PR 제목이 없습니다.")
        return warnings

    # 첫 번째 줄을 PR 제목으로 간주
    title = lines[0]

    # PR 제목 최대 길이 검사
    if len(title) > 80:
        warnings.append(
            f"PR 제목이 80자를 초과했습니다. 현재 길이: {len(title)}"
        )

    required_sections = [
        "## Why",
        "## What",
        "## How to Test",
    ]

    for section in required_sections:
        if section not in text:
            warnings.append(
                f"PR 본문에 {section} 섹션이 없습니다."
            )

    # 각 섹션에 불릿이 있는지 간단히 확인
    for section in required_sections:
        section_start = text.find(section)

        if section_start == -1:
            continue

        next_section = text.find(
            "## ",
            section_start + len(section),
        )

        if next_section == -1:
            section_text = text[section_start:]
        else:
            section_text = text[section_start:next_section]

        if "- " not in section_text:
            warnings.append(
                f"{section} 섹션에 불릿이 없습니다."
            )

    return warnings



def main():
    """명령어에 따라 작업을 실행한다."""
    parser = create_parser()
    args = parser.parse_args()

    try:
        status, diff = collect_git_changes()
    except RuntimeError as error:
        print(f"[ERROR] Git 명령 실행 실패: {error}")
        return

    if args.command == "status":

        # Git 변경 요약을 계산해 로그로 출력
        changed_file_count, added_line_count, deleted_line_count = (
            summarize_git_changes(status, diff)
        )

        print(f"[INFO] 변경 파일: {changed_file_count}개")
        print(f"[INFO] 추가된 줄: {added_line_count}줄")
        print(f"[INFO] 삭제된 줄: {deleted_line_count}줄")


        print("=== Git 상태 ===")
        print(status or "변경 사항이 없습니다.")

        print("\n=== Git 변경 내용 ===")
        print(diff or "변경된 내용이 없습니다.")
        return

    if not status and not diff:
        print("[INFO] 변경 사항이 없습니다.")
        print("[INFO] AI 요청을 실행하지 않고 종료합니다.")
        return


    # 안전 모드가 활성화되면 diff를 정리해서 API에 전달
    if args.safe_mode:
        diff = sanitize_diff(diff)
        print("[INFO] safe-mode 적용: 최대 10개 파일, 최대 200줄")


    if args.command == "commit":
        prompt = build_commit_prompt(status, diff)
        title = "커밋 메시지"

    else:
        prompt = build_pr_prompt(status, diff)
        title = "PR 초안"


        # API 키가 없으면 API 요청 전에 종료
    if not os.getenv("AI_API_KEY"):
        print("[INFO] AI API 호출 횟수: 0회")
        print("[ERROR] AI_API_KEY 환경변수가 설정되지 않았습니다.")
        return

    print("[INFO] Git 변경 사항 수집 완료")
    print("[INFO] Codyssey AI API 요청 중...")

    api_call_count = 1

    try:
        result = call_codyssey_api(
            prompt=prompt,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
        )
    except RuntimeError as error:
        print(f"[INFO] AI API 호출 횟수: {api_call_count}회")
        print(f"[ERROR] {error}")
        return

    # 생성 결과 형식 검증
    if args.command == "commit":
        warnings = validate_commit_output(result)
    else:
        warnings = validate_pr_output(result)

    # 형식 오류가 있으면 최대 1회 재생성
    if warnings:
        print("[WARN] 출력 형식이 기준에 맞지 않아 1회 재생성합니다.")

        retry_prompt = (
            f"{prompt}\n\n"
            "[재생성 요구사항]\n"
            + "\n".join(f"- {warning}" for warning in warnings)
            + "\n위 형식 오류를 모두 수정한 결과만 출력하세요."
        )

        api_call_count = 2

        try:
            result = call_codyssey_api(
                prompt=retry_prompt,
                model=args.model,
                temperature=args.temperature,
                max_tokens=args.max_tokens,
            )
        except RuntimeError as error:
            print(f"[INFO] AI API 호출 횟수: {api_call_count}회")
            print(f"[ERROR] {error}")
            return

        # 재생성 결과를 다시 검증
        if args.command == "commit":
            warnings = validate_commit_output(result)
        else:
            warnings = validate_pr_output(result)

    print(f"[INFO] AI API 호출 횟수: {api_call_count}회")

    # 최종 검증 경고 출력
    for warning in warnings:
        print(f"[WARN] {warning}")

    # 최종 AI 결과 출력
    print(f"\n=== {title} ===")
    print(result)




if __name__ == "__main__":
    main()
