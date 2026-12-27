#!/usr/bin/env python3
"""旅行规划助手命令行入口（对应《How Agentic》1.3 节 travel_assistant/main.py）。

用法：
    python -X utf8 main.py                       # 使用默认杭州两日游任务
    python -X utf8 main.py --task "..."           # 自定义任务
    python -X utf8 main.py --docs ./my_docs       # 指定自己的 A.md / B.md 目录
    python -X utf8 main.py --server --port 8765   # 启动 HTML 交互界面
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from travel_agent.harness import TASK, config_report, run_once  # noqa: E402
from travel_agent.model_client import load_config  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="旅行规划助手 · Agent Loop（第 1 章）")
    parser.add_argument("--task", default=TASK, help="本次任务描述")
    parser.add_argument("--docs", default=None, help="资料目录（含 A.md / B.md），默认 documents/")
    parser.add_argument("--env", default=None, help=".env 文件路径")
    parser.add_argument("--server", action="store_true", help="启动本地 Web 界面")
    parser.add_argument("--port", type=int, default=8765, help="Web 服务端口，默认 8765")
    args = parser.parse_args()

    if args.server:
        from travel_agent.server import create_server
        server = create_server(port=args.port)
        print(f"旅行规划助手已启动：http://127.0.0.1:{args.port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\n已停止")
        finally:
            server.server_close()
        return 0

    status = config_report(args.env)
    if not status["ready"]:
        print("配置不完整，请在 .env 中填写：" + ", ".join(status["missing"]))
        print("可参考 .env.example；然后重新运行。")
        return 1

    docs = None
    if args.docs:
        directory = Path(args.docs)
        docs = {name: (directory / name).read_text(encoding="utf-8")
                for name in ("A.md", "B.md") if (directory / name).is_file()}

    result = run_once(task=args.task, docs=docs, config=load_config(args.env))
    print("本次输出目录：", result["run_dir"])
    print(f"模型调用：{result['counts']['model_calls']} 轮，工具调用：{result['counts']['tools']} 次")
    print(result["answer"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
