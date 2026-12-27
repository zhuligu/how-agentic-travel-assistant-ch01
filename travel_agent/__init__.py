"""旅行规划助手：按《How Agentic》第 1 章 1.3 节实现的模块化 Agent Loop。"""

from .documents import READ_DOCUMENT_SCHEMA, read_document, register_documents
from .harness import (
    MAX_MODEL_CALLS,
    MAX_SEARCHES,
    MAX_TOOL_CALLS,
    SYSTEM,
    TASK,
    TOOLS,
    build_initial_messages,
    build_registry,
    collect_sources,
    config_report,
    prepare_documents,
    run_once,
    summarize_trace,
)
from .loop import agent_loop
from .model_client import ENV_NAMES, NoRedirect, call_model, config_status, load_config
from .registry import ToolRegistry
from .search import (
    MAX_SEARCH_RESULTS,
    SEARCH_SCHEMA,
    make_search_client,
    register_search,
    search_web,
)

__all__ = [
    "ENV_NAMES",
    "MAX_MODEL_CALLS",
    "MAX_SEARCHES",
    "MAX_SEARCH_RESULTS",
    "MAX_TOOL_CALLS",
    "NoRedirect",
    "READ_DOCUMENT_SCHEMA",
    "SEARCH_SCHEMA",
    "SYSTEM",
    "TASK",
    "TOOLS",
    "ToolRegistry",
    "agent_loop",
    "build_initial_messages",
    "build_registry",
    "call_model",
    "collect_sources",
    "config_report",
    "config_status",
    "load_config",
    "make_search_client",
    "prepare_documents",
    "read_document",
    "register_documents",
    "register_search",
    "run_once",
    "search_web",
    "summarize_trace",
]
