"""Smoke-тест stdio: initialize -> tools/list -> tools/call.

Запуск: uv run python scripts/smoke_stdio.py

Скрипт поднимает сервер отдельным процессом, выполняет JSON-RPC handshake
и проверяет, что все три инструмента зарегистрированы, а вызов
get_current_time не возвращает ошибку. Сетевые запросы к Open-Meteo
для этого вызова не требуются.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_VERSION = "2024-11-05"
EXPECTED_TOOLS = {"get_current_weather", "get_forecast", "get_current_time"}


def send(process: subprocess.Popen[str], payload: dict[str, Any]) -> None:
    """Отправить JSON-RPC сообщение в stdin сервера."""

    assert process.stdin is not None
    process.stdin.write(json.dumps(payload) + "\n")
    process.stdin.flush()


def read(process: subprocess.Popen[str]) -> dict[str, Any]:
    """Прочитать одно JSON-RPC сообщение из stdout сервера."""

    assert process.stdout is not None
    line = process.stdout.readline()
    if not line:
        raise RuntimeError("server closed stdout before sending a response")
    return json.loads(line)


def pump_stderr(process: subprocess.Popen[str]) -> threading.Thread:
    """Читать stderr сервера в отдельном потоке и печатать его на экран.

    Сервер пишет логи вызовов инструментов в stderr (stdout занят JSON-RPC),
    поэтому без этого потока они остаются в pipe и не видны в консоли.
    """

    def _reader() -> None:
        assert process.stderr is not None
        for line in process.stderr:
            print(f"[server] {line.rstrip()}", file=sys.stderr, flush=True)

    thread = threading.Thread(target=_reader, name="server-stderr", daemon=True)
    thread.start()
    return thread


def main() -> int:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src") + os.pathsep + env.get("PYTHONPATH", "")

    process = subprocess.Popen(
        [sys.executable, "-m", "mcp_example"],
        cwd=ROOT,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
    )
    stderr_thread = pump_stderr(process)

    try:
        send(
            process,
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {},
                    "clientInfo": {"name": "smoke-stdio", "version": "0.1.0"},
                },
            },
        )
        init_response = read(process)
        print("initialize:", json.dumps(init_response, ensure_ascii=False))

        send(process, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        send(process, {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        tools_response = read(process)

        tools = tools_response.get("result", {}).get("tools", [])
        names = {tool.get("name") for tool in tools}
        print("tools:", sorted(name for name in names if name))

        send(
            process,
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "get_current_time",
                    "arguments": {"timezone": "Europe/Moscow"},
                },
            },
        )
        call_response = read(process)
        print("tools/call:", json.dumps(call_response, ensure_ascii=False))

        if not EXPECTED_TOOLS.issubset(names):
            print("smoke: missing tools", EXPECTED_TOOLS - names, file=sys.stderr)
            return 1

        if call_response.get("result", {}).get("isError"):
            print("smoke: get_current_time returned an error", file=sys.stderr)
            return 1

        print("smoke: OK")
        return 0
    finally:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=5)
        # Дождаться, пока поток-читатель допечатает остатки stderr.
        stderr_thread.join(timeout=2)
        print("smoke: server stderr drained", file=sys.stderr, flush=True)


if __name__ == "__main__":
    raise SystemExit(main())
