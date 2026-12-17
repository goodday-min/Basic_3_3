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
    """현재 Git 저장소의 상태와 변경 내용을 수집한다."""
    status = run_git_command("status", "--short")
    diff = run_git_command("diff")

    return status, diff


def main():
    """Git 변경 사항을 터미널에 출력한다."""
    try:
        status, diff = collect_git_changes()
    except RuntimeError as error:
        print(f"[ERROR] Git 명령 실행 실패: {error}")
        return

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


if __name__ == "__main__":
    main()
