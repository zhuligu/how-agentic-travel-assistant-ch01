"""本地 Web 服务接口单元测试（标准库 unittest）。"""

import json
import os
import sys
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from travel_agent.model_client import ENV_NAMES
from travel_agent.server import create_server


class TestWebServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = {k: os.environ.get(k) for k in ENV_NAMES}
        for k in ENV_NAMES:
            os.environ.pop(k, None)
        # 隔离项目真实 .env，避免已配置密钥时「未配置」用例失败
        cls.env_patcher = mock.patch("travel_agent.model_client._find_env_file", return_value=None)
        cls.env_patcher.start()
        cls.server = create_server("127.0.0.1", 0)
        cls.port = cls.server.server_address[1]
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)
        cls.env_patcher.stop()
        for k, v in cls.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    def _get(self, path):
        with urlopen(self.base + path, timeout=5) as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post(self, path, payload):
        req = Request(
            self.base + path,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(req, timeout=5) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except HTTPError as exc:
            return exc.code, json.loads(exc.read().decode("utf-8"))

    def test_index_html(self):
        status, body = self._get("/")
        self.assertEqual(status, 200)
        self.assertIn("旅行规划助手", body)
        self.assertIn("开始规划", body)

    def test_status_endpoint(self):
        status, body = self._get("/api/status")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertIn("A.md", data["documents"])
        self.assertIn("B.md", data["documents"])
        self.assertNotIn("BOOK_API_KEY=", body)
        self.assertIsInstance(data["config"]["missing"], list)

    def test_demo_endpoint(self):
        status, body = self._get("/api/demo")
        data = json.loads(body)
        self.assertEqual(status, 200)
        self.assertTrue(data["demo"])
        self.assertIn("非实时检索结果", data["notice"])
        self.assertEqual(data["sources"], [])
        self.assertEqual(len(data["trace"]), 4)

    def test_run_without_config_returns_412(self):
        status, data = self._post("/api/run", {"task": "安排杭州两日游"})
        self.assertEqual(status, 412)
        self.assertFalse(data["ok"])
        self.assertEqual(set(data["missing"]), set(ENV_NAMES))
        self.assertTrue(data["demo_available"])

    def test_run_endpoint_with_config(self):
        fake = {
            "ok": True,
            "answer": "## 行程建议",
            "messages": [{"role": "system", "content": "SYSTEM"},
                         {"role": "user", "content": "安排杭州两日游"},
                         {"role": "assistant", "content": "## 行程建议"}],
            "trace": [{"round": 1, "calls": [], "answer": "## 行程建议"}],
            "sources": [{"title": "官方", "url": "https://example.org/official"}],
            "counts": {"model_calls": 1, "tools": 0, "searches": 0},
            "run_dir": "20261227-000000-000000",
        }
        with mock.patch("travel_agent.server.config_status", return_value={"ready": True, "missing": []}), \
             mock.patch("travel_agent.server.load_config", return_value={"TAVILY_API_KEY": "t"}), \
             mock.patch("travel_agent.server.run_once", return_value=fake) as run:
            status, data = self._post("/api/run", {"task": "安排杭州两日游"})
        self.assertEqual(status, 200)
        self.assertTrue(data["ok"])
        self.assertEqual(data["answer"], "## 行程建议")
        self.assertEqual(data["run_dir"], "20261227-000000-000000")
        run.assert_called_once()

    def test_path_traversal_rejected(self):
        for path in ("/api/runs/..%2Fmain.py/answer.md", "/api/runs/bad%20name/answer.md",
                     "/api/runs/ok/../../main.py"):
            with self.assertRaises(HTTPError) as ctx:
                self._get(path)
            self.assertIn(ctx.exception.code, (400, 403, 404))

    def test_invalid_post_payload(self):
        status, data = self._post("/api/run", {"task": "x" * 3000})
        self.assertEqual(status, 400)
        self.assertFalse(data["ok"])
        status, data = self._post("/api/docs", {"A.md": 123})
        self.assertEqual(status, 400)
        self.assertFalse(data["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
