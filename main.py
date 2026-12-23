#!/usr/bin/env python3
"""旅行规划助手命令行入口（对应《How Agentic》1.3 节 travel_assistant/main.py）。

用法：
    python -X utf8 main.py                       # 使用默认杭州两日游任务
    python -X utf8 main.py --task "..."           # 自定义任务
    python -X utf8 main.py --docs ./my_docs       # 指定自己的 A.md / B.md 目录
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from travel_agent.core import (
    ROOT,
    TASK,
    agent_loop,
    build_initial_messages,
    call_model,
    config_status,
    load_config,
    make_search_client,
    run_tool,
    summarize_trace,
)


def main():
    parser = argparse.ArgumentParser(description="旅行规划助手 · Agent Loop")
    parser.add_argument("--task", default=TASK, help="本次任务描述")
    parser.add_argument("--docs", default=None, help="资料目录（含 A.md / B.md），默认 documents/")
    parser.add_argument("--env", default=None, help=".env 文件路径")
    args = parser.parse_args()

    status = config_status()
    if not status["ready"]:
        print("配置不完整，请在 .env 中填写：" + ", ".join(status["missing"]))
        print("可参考 .env.example；然后重新运行。")
        return 1

    config = load_config(args.env)
    search_client = make_search_client(config["TAVILY_API_KEY"])
    messages = build_initial_messages(task=args.task)
    counts = {"tools": 0, "searches": 0}
    base_dir = Path(args.docs).resolve() if args.docs else (ROOT / "documents").resolve()

    def model(current_messages):
        return call_model(current_messages, config)

    def tools(call):
        return run_tool(call, search_client, counts, base_dir=base_dir)

    output = ROOT / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    output.mkdir(parents=True)
    print("本次输出目录：", output)
    try:
        answer = agent_loop(messages, model, tools)
        (output / "answer.md").write_text(answer, encoding="utf-8")
        print(answer)
    finally:
        (output / "messages.json").write_text(
            json.dumps(messages, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        (output / "trace.json").write_text(
            json.dumps(summarize_trace(messages), ensure_ascii=False, indent=2), encoding="utf-8",
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
