import argparse
import subprocess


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


def create_parser():
    """명령어와 옵션을 설정한다."""
    parser = argparse.ArgumentParser(
        description="Git 변경 사항을 AI 입력용으로 수집하는 도구"
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
    )

    # status 명령 설정
    subparsers.add_parser(
        "status",
        help="Git 변경 상태를 확인한다.",
    )

    # commit 명령 설정
    commit_parser = subparsers.add_parser(
        "commit",
        help="커밋 메시지 초안을 생성한다.",
    )
    commit_parser.add_argument(
        "--model",
        default="default",
        help="사용할 AI 모델 이름",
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

    # pr 명령 설정
    pr_parser = subparsers.add_parser(
        "pr",
        help="Pull Request 초안을 생성한다.",
    )
    pr_parser.add_argument(
        "--model",
        default="default",
        help="사용할 AI 모델 이름",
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

    return parser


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
        print("=== Git 상태 ===")

        if status:
            print(status)
        else:
            print("변경 사항이 없습니다.")

        print("\n=== Git 변경 내용 ===")

        if diff:
            print(diff)
        else:
            print("변경된 내용이 없습니다.")

    elif args.command == "commit":
        print("[INFO] commit 명령을 인식했습니다.")
        print(f"[INFO] 사용 모델: {args.model}")
        print(f"[INFO] temperature: {args.temperature}")
        print(f"[INFO] max_tokens: {args.max_tokens}")
        print("[INFO] 다음 단계에서 AI 커밋 메시지 생성을 연결합니다.")

    elif args.command == "pr":
        print("[INFO] pr 명령을 인식했습니다.")
        print(f"[INFO] 사용 모델: {args.model}")
        print(f"[INFO] temperature: {args.temperature}")
        print(f"[INFO] max_tokens: {args.max_tokens}")
        print("[INFO] 다음 단계에서 AI PR 초안 생성을 연결합니다.")


if __name__ == "__main__":
    main()
