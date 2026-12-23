#!/usr/bin/env python3
"""旅行规划助手本地 Web 服务（仅使用 Python 标准库）。

启动：python -X utf8 -m travel_agent.server --port 8765
访问：http://127.0.0.1:8765
"""

import argparse
import errno
import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .core import (
    ROOT,
    TASK,
    config_status,
    load_config,
    run_once,
    summarize_trace,
)
from .demo import DEMO_ANSWER, DEMO_NOTICE, DEMO_TRACE

WEB_DIR = ROOT / "web"
DOCS_DIR = ROOT / "documents"
RUNS_DIR = ROOT / "runs"
SAFE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


class Handler(BaseHTTPRequestHandler):
    server_version = "TravelPlanner/1.0"

    def log_message(self, fmt, *args):
        print("[web]", self.address_string(), fmt % args)

    def _json(self, payload, status=HTTPStatus.OK):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _file(self, path, content_type):
        if not path.is_file():
            self._json({"ok": False, "error": "文件不存在"}, HTTPStatus.NOT_FOUND)
            return
        body = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > 2 * 1024 * 1024:
            raise ValueError("请求体为空或超过 2MB 限制")
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            if path in ("/", "/index.html"):
                self._file(WEB_DIR / "index.html", "text/html; charset=utf-8")
            elif path == "/api/status":
                self._json({
                    "ok": True,
                    "config": config_status(),
                    "default_task": TASK,
                    "documents": {
                        name: (DOCS_DIR / name).read_text(encoding="utf-8")
                        if (DOCS_DIR / name).is_file() else ""
                        for name in ("A.md", "B.md")
                    },
                    "runs": self._list_runs(),
                })
            elif path == "/api/demo":
                self._json({
                    "ok": True, "notice": DEMO_NOTICE,
                    "answer": DEMO_ANSWER, "trace": DEMO_TRACE,
                    "sources": [], "counts": {"tools": 6, "searches": 4},
                    "run_dir": None, "demo": True,
                })
            elif path == "/api/runs":
                self._json({"ok": True, "runs": self._list_runs()})
            elif path.startswith("/api/runs/"):
                parts = path[len("/api/runs/"):].split("/")
                if len(parts) != 2 or not SAFE_NAME.match(parts[0]) or parts[1] not in ("answer.md", "messages.json", "trace.json"):
                    self._json({"ok": False, "error": "非法路径"}, HTTPStatus.BAD_REQUEST)
                    return
                target = (RUNS_DIR / parts[0] / parts[1]).resolve()
                if not target.is_relative_to(RUNS_DIR.resolve()):
                    self._json({"ok": False, "error": "越界访问被拒绝"}, HTTPStatus.FORBIDDEN)
                    return
                ctype = "text/markdown; charset=utf-8" if parts[1].endswith(".md") else "application/json; charset=utf-8"
                self._file(target, ctype)
            else:
                self._json({"ok": False, "error": "接口不存在"}, HTTPStatus.NOT_FOUND)
        except Exception as exc:
            self._json({"ok": False, "error": f"服务异常：{type(exc).__name__}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = unquote(parsed.path)
        try:
            data = self._read_json_body()
            if path == "/api/run":
                # 先校验请求参数，再检查外部配置依赖，避免非法参数被 412 掩盖。
                task = str(data.get("task") or TASK).strip()
                if not 1 <= len(task) <= 2000:
                    raise ValueError("任务描述必须为 1~2000 个字符")
                docs = {}
                for key in ("A.md", "B.md"):
                    value = data.get(key)
                    if value is not None:
                        if not isinstance(value, str) or len(value) > 8000:
                            raise ValueError(f"{key} 必须是 8000 字符以内的文本")
                        docs[key] = value
                status = config_status()
                if not status["ready"]:
                    self._json({
                        "ok": False,
                        "error": "尚未配置完整，请在 .env 中填写：" + ", ".join(status["missing"]),
                        "missing": status["missing"],
                        "demo_available": True,
                    }, HTTPStatus.PRECONDITION_FAILED)
                    return
                config = load_config()
                result = run_once(task=task, docs=docs, config=config)
                self._json({
                    "ok": True,
                    "answer": result["answer"],
                    "trace": summarize_trace(result["messages"]),
                    "sources": result["sources"],
                    "counts": result["counts"],
                    "run_dir": Path(result["run_dir"]).name,
                    "demo": False,
                })
            elif path == "/api/docs":
                # 将用户在界面编辑的偏好/约束保存到项目 documents/，便于命令行复用
                for key in ("A.md", "B.md"):
                    value = data.get(key)
                    if value is not None:
                        if not isinstance(value, str) or len(value) > 8000:
                            raise ValueError(f"{key} 必须是 8000 字符以内的文本")
                        (DOCS_DIR / key).write_text(value, encoding="utf-8")
                self._json({"ok": True, "message": "已保存到 documents/ 目录"})
            else:
                self._json({"ok": False, "error": "接口不存在"}, HTTPStatus.NOT_FOUND)
        except ValueError as exc:
            self._json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_REQUEST)
        except RuntimeError as exc:
            self._json({"ok": False, "error": str(exc)}, HTTPStatus.BAD_GATEWAY)
        except Exception as exc:
            self._json({"ok": False, "error": f"服务异常：{type(exc).__name__}"}, HTTPStatus.INTERNAL_SERVER_ERROR)

    @staticmethod
    def _list_runs():
        if not RUNS_DIR.is_dir():
            return []
        items = sorted(
            (p.name for p in RUNS_DIR.iterdir() if p.is_dir() and SAFE_NAME.match(p.name)),
            reverse=True,
        )
        return items[:20]


def create_server(host="127.0.0.1", port=8765):
    try:
        return ThreadingHTTPServer((host, port), Handler)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            raise SystemExit(
                f"端口 {host}:{port} 已被占用：服务可能已在运行，直接访问 "
                f"http://{host}:{port} 即可；或改用 --port {port + 1} 启动，"
                "或先停止占用该端口的进程。"
            ) from exc
        raise


def main():
    parser = argparse.ArgumentParser(description="旅行规划助手 Web 界面")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = create_server(args.host, args.port)
    print(f"旅行规划助手已启动：http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
