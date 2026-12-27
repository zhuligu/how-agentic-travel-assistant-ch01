# `--server` 与 `--env` 用法说明

适用版本：第 1 章模块化重构后的 `travel-agent-ch01`（`zhuligu/how-agentic-travel-assistant-ch01`）。
所有示例均在项目根目录执行；`-X utf8` 用于保证 Windows 终端正确输出中文。

速查：

```bash
python -X utf8 main.py --env ../travel-agent-ch02/.env      # 指定配置，跑一次真实行程
python -X utf8 main.py --server --port 8765                  # 启动本地 HTML 界面
```

一句话结论：`--env` 只作用于**命令行运行路径**；`--server` 启动的 Web 服务不读取 `--env`，而是按默认规则查找 `.env`。两者同时传入时，`--env` 会被忽略（见「组合用法」）。

## 1. 参数总览

| 参数 | 默认值 | 作用 | 生效路径 |
| --- | --- | --- | --- |
| `--env PATH` | 无 | 指定 `.env` 文件路径 | 仅命令行运行；`--server` 路径不读取 |
| `--server` | 关闭 | 启动本地 Web 界面，进入 `serve_forever()` 后不再执行命令行规划 | 单独分支 |
| `--port N` | `8765` | Web 服务监听端口 | 仅 `--server` |
| `--task TEXT` | `harness.TASK`（杭州两日游） | 本次用户任务描述 | 仅命令行运行 |
| `--docs DIR` | `documents/` | 资料目录，读取其中的 `A.md` / `B.md` | 仅命令行运行 |

`main.py` 的分支顺序是：先判断 `args.server`，命中就启动服务并 `return`；否则才 `config_report(args.env)` → `load_config(args.env)` → `run_once(...)`。

## 2. `--env`：指定配置文件

### 2.1 四项必需配置

`.env` 为 `KEY=VALUE` 文本，可由 `.env.example` 复制得到：

```text
BOOK_BASE_URL=https://api.example.com/v1   # 兼容 OpenAI Chat Completions 的接口地址
BOOK_API_KEY=...                          # 模型服务密钥
BOOK_MODEL=...                            # 需支持 Function Calling
TAVILY_API_KEY=...                        # 网页搜索服务密钥
```

四项全部必需，缺任意一项 `load_config()` 抛 `ValueError("请在 .env 中填写：...")`；`config_status()` 只返回变量名，不返回密钥值。

### 2.2 查找顺序与优先级

| 场景 | 读取方式 |
| --- | --- |
| 传了 `--env PATH` | 只解析该路径；文件不存在则报 `指定的 .env 文件不存在：...` |
| 未传 `--env` | 依次查找 `项目根/.env`、`项目父目录/.env`；装了 `python-dotenv` 优先用 `load_dotenv(override=False)`，否则用标准库解析 |

优先级：**进程里已有的环境变量 > 指定的 `.env` > 自动查找到的 `.env`**。`_parse_env_file` 不会覆盖已存在的环境变量，所以 `export BOOK_MODEL=xxx` 会盖过文件里的值。

注意 `config_status(env_path)` 返回的 `env_file` 字段始终是自动查找的结果，不代表 `--env` 指定的那个文件；它只用于前端展示，不影响实际读取。

### 2.3 常用示例

```bash
# 用同系列 ch02 的配置跑一次（不改动 ch01 目录）
python -X utf8 main.py --env ../travel-agent-ch02/.env

# 指定配置 + 自定义任务 + 自定义资料
python -X utf8 main.py --env ../travel-agent-ch02/.env \
  --task "读取 A.md 与 B.md，安排成都三日游" --docs ./my_docs

# 只检查配置是否齐全（不发起模型调用）
python -X utf8 -c "from travel_agent.model_client import config_status; print(config_status('../travel-agent-ch02/.env'))"
```

正常输出形如：

```text
本次输出目录： .../travel-agent-ch01/runs/20261227-104010-601946
模型调用：3 轮，工具调用：6 次
<完整行程方案>
```

运行留痕写入 `runs/<时间戳>/`：`answer.md`、`messages.json`、`trace.json`、`documents/` 资料快照。无论成功或异常，`finally` 都会保留 `messages.json` 与 `trace.json`。

## 3. `--server`：启动本地 Web 界面

### 3.1 启动与访问

```bash
python -X utf8 main.py --server                 # 默认 8765
python -X utf8 main.py --server --port 8766     # 换端口
python -X utf8 -m travel_agent.server --port 8765   # 等价写法
```

打开 http://127.0.0.1:8765/ ，`Ctrl+C` 停止。服务只监听 `127.0.0.1`，不对外暴露。

端口占用时不会静默失败，而是提示：

```text
端口 127.0.0.1:8765 已被占用：服务可能已在运行，直接访问 http://127.0.0.1:8765 即可；
或改用 --port 8766 启动，或先停止占用该端口的进程。
```

### 3.2 配置状态与两种模式

Web 服务端 `config_status()` 不带参数，按默认规则查找 `.env`，结果由 `/api/status` 的 `config` 字段返回：

| 状态 | 前端表现 |
| --- | --- |
| `ready: False` | 点「载入演示示例」走 `/api/demo`，明确标注「演示样例 · 非实时检索结果」，不含虚构来源链接 |
| `ready: True` | 点「开始规划」走 `/api/run`，真实调用模型与 Tavily，返回行程、轨迹、来源与调用计数 |

想让 Web 进入真实模式，把 `.env` 放到项目根目录（或父目录）后重启服务即可。`.env` 已在 `.gitignore` 中，不会被推送到仓库。

### 3.3 接口一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/`、`/index.html` | 单文件 HTML 前端 |
| GET | `/api/status` | 配置就绪状态、默认任务、A.md / B.md 内容、最近运行目录 |
| GET | `/api/demo` | 演示样例（4 轮轨迹，无来源链接） |
| GET | `/api/runs` | 最近 20 个运行目录 |
| GET | `/api/runs/<id>/<file>` | 读取 `answer.md` / `messages.json` / `trace.json`，带路径白名单 |
| POST | `/api/run` | 真实规划；未配置返回 412 并附 `missing` 列表 |
| POST | `/api/docs` | 把界面编辑的 A.md / B.md 保存到 `documents/` |

## 4. 组合用法与边界

| 命令 | 结果 |
| --- | --- |
| `--env PATH` | 生效，命令行真实运行 |
| `--server --env PATH` | `--env` **不生效**，`--server` 分支提前返回；服务仍按默认查找 `.env` |
| `--server --port N` | 生效，换端口启动 |
| `--env PATH --task ... --docs ...` | 全部生效 |
| `--task ...`（无 `--server`） | 生效，但仍要求配置齐全 |

`--server --env` 的替代方案（任选其一）：

1. 把 `.env` 复制到项目根目录，再 `--server`（推荐，前端 `/api/status` 会显示实际路径）；
2. 在启动命令前用 shell 注入环境变量，例如 `BOOK_MODEL=xxx python -X utf8 main.py --server`，因 `_parse_env_file` 不覆盖已有变量；
3. 直接改 `create_server()` 之前调用 `config_report(args.env)`，使 `--server` 也支持该参数（当前版本未实现）。

## 5. 本次实测记录

| 场景 | 结果 |
| --- | --- |
| 无 `.env` 启动 `--server` | `/api/status` 返回 `ready: False`，`missing` 为 `BOOK_BASE_URL / BOOK_API_KEY / BOOK_MODEL`；`/api/demo` 返回 4 轮轨迹 |
| `main.py --env ../travel-agent-ch02/.env` | 成功，`runs/20261227-104010-601946`，3 轮模型 / 6 次工具 |
| 复制 `.env` 后重启 `--server` | `/api/status` `ready: True`；`/api/run` 成功，3 轮模型 / 6 次工具 / 12 条来源，输出 `runs/20261227-104326-561423` |
| 一次上游模型服务瞬时异常 | 返回 500，但 `finally` 保留 `runs/20261227-104129-739320/messages.json`（10 条消息）；随后同任务复测成功 |

实测中修复了 `travel_agent/server.py` 重构导入遗漏 `load_config` 导致的 `/api/run` 500 `NameError`，并新增 `tests/test_server.py::test_run_endpoint_with_config` 回归用例。当前自测为 35/35 单元测试 × 3 轮与 13/13 静态扫描。

## 6. 排障清单

| 现象 | 原因与处理 |
| --- | --- |
| `配置不完整，请在 .env 中填写：...` | 四项必需配置缺项；检查 `--env` 路径、文件拼写，或已有环境变量是否为空 |
| `指定的 .env 文件不存在：...` | `--env` 的相对路径是相对当前工作目录解析的，先 `cd` 到项目根目录 |
| `/api/run` 返回 412 `missing` | Web 服务按默认路径找 `.env`，`--env` 不影响它；把文件放到项目根目录并重启 |
| `/api/run` 返回 500 | 查看响应体中的异常类型；上游模型/搜索服务异常属瞬时错误，`runs/<时间戳>/` 已保留轨迹 |
| 端口已被占用 | 服务可能已在运行直接访问即可，或 `--port` 换端口 |
| 前端改动 A.md / B.md 后命令行未生效 | `/api/docs` 写入 `documents/`；`--docs` 指定其他目录时会覆盖，不传则用 `documents/` |
| 密钥出现在日志或前端 | 不应发生；`config_status()` 只返回变量名，工具异常经脱敏处理。若发现请按安全问题处理 |

## 7. 相关文件

| 文件 | 作用 |
| --- | --- |
| `main.py` | 参数解析、`--server` 与命令行运行分支 |
| `travel_agent/model_client.py` | `_find_env_file` / `_load_env` / `load_config` / `config_status` |
| `travel_agent/harness.py` | `run_once`、轨迹与来源整理、运行留痕 |
| `travel_agent/server.py` | `create_server`、`/api/*` 接口、端口占用提示 |
| `.env.example` | 四项配置模板 |
| `README.md` | 快速开始与五节结构说明 |
| `tests/test_server.py` | `/api/run` 等接口回归测试 |
