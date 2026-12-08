"""`ps`를 한 번 돌려 줄 목록으로 돌려준다. 줄 해석은 부르는 쪽이 한다."""

from __future__ import annotations

import os
import subprocess


def lines(cols: str, *, timeout: float = 10, env: dict[str, str] | None = None) -> list[str]:
    """`ps -A -ww -o <cols>`의 출력 줄. 실패하면 OSError, 시간이 넘으면 subprocess.TimeoutExpired다.

    cols는 `pid=,command=`처럼 머리글을 뺀 열 목록이다. env를 주면 환경에 덧씌운다.
    """
    cp = subprocess.run(["ps", "-A", "-ww", "-o", cols], capture_output=True, encoding="utf-8", errors="replace",
                        stdin=subprocess.DEVNULL, timeout=timeout, env={**os.environ, **env} if env else None)
    if cp.returncode:
        raise OSError(f"ps 종료 코드 {cp.returncode}: {cp.stderr.strip()}")
    return cp.stdout.split("\n")  # ps는 프로세스마다 \n 한 줄이다. splitlines는 명령줄 안의 \x0c 등에서도 끊는다
