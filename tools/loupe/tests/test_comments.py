"""Exercise the player-to-CLI boundary without contacting a real session."""
from functools import partial
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

TOOL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL))
from comments import CodexQueue, LodyQueue, comment_prompt
from loupe import Handler, Preview, main, render_index


class PlayerComments(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        config = Path(folder.name) / "preview.toml"
        fixture = TOOL / "tests/fixtures/portable"
        config.write_bytes((fixture / config.name).read_bytes())
        self.preview = Preview(config)
        timeline = json.loads((fixture / "timeline.json").read_bytes())
        timeline.append(dict(id="overlay", start=.5, end=1, source_text="Sign", text="招牌"))
        self.snapshot = dict(title="临时工程", revision="v1", timeline=timeline,
                             media={"original": dict(display_ratio=1, source="original.mp4", fps=24, duration=2)})
        (self.preview.output / "snapshot.json").write_text(json.dumps(self.snapshot))
        self.data = dict(revision="v1", time=.8, selected="end", text='请核对 "Adiós"\n字号 & 颜色')

    def start_server(self, comments):
        handler = partial(Handler, preview=self.preview, comments=comments)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.origin = f"http://127.0.0.1:{server.server_port}"
        self.headers = {"Content-Type": "application/json", "Origin": self.origin}
        if comments:
            self.headers["X-Loupe-Comment"] = comments.token

    def post(self, data):
        request = Request(self.origin + "/api/comment", json.dumps(data).encode(), self.headers)
        with urlopen(request) as response:
            return json.load(response)

    def rejected(self, status, **changes):
        with self.assertRaises(HTTPError) as error:
            self.post({**self.data, **changes})
        with error.exception as response:
            self.assertEqual(response.code, status)
            self.assertTrue(json.load(response)["message"])

    def test_disabled_by_default(self):
        self.start_server(None)
        self.assertIn(b'id="comment" hidden', render_index(self.snapshot))
        self.rejected(404)
        with self.assertRaises(SystemExit), patch("sys.stderr"):
            main(["--config", str(self.preview.config), "--codex-session", "test"])
        with self.assertRaises(SystemExit), patch("sys.stderr"):
            main(["--config", str(self.preview.config), "--serve", "--codex-session", "test", "--lody-session"])

    @patch.dict(os.environ, {"LODY_SESSION_ID": "current-lody-session"})
    def test_lody_session_from_environment(self):
        with patch("loupe.LodyQueue", side_effect=ValueError("stop before serving")) as queue:
            with self.assertRaises(SystemExit), patch("sys.stderr"):
                main(["--config", str(self.preview.config), "--serve", "--lody-session"])
            queue.assert_called_once_with("current-lody-session")

    @patch("comments.lody_command", return_value=["node", "index.js"])
    @patch("comments.subprocess.run")
    def test_lody_queue_and_receipt(self, run, command):
        for invalid in ("", "--help", "lody://session/parent?tab=child"):
            with self.assertRaises(ValueError):
                LodyQueue(invalid)
        link = "lody://session/review?workspace=test"
        self.start_server(LodyQueue(link))
        with urlopen(self.origin) as response:
            self.assertIn("发送到 Lody 会话", response.read().decode())
        receipt = dict(ok=True, sessionId="review", userTurnId="turn-1")
        run.return_value.returncode = 0
        for delivery in ["queued", "dispatched", None]:
            run.return_value.stdout = json.dumps(dict(receipt, delivery=delivery)).encode()
            self.assertEqual(self.post(self.data), {"delivery": delivery or "accepted"})
        self.assertEqual(run.call_args.args[0], ["node", "index.js", "session", "chat", link,
                                                 "--delivery-mode", "queue", "--prompt-file", "-", "--json"])
        prompt = run.call_args.kwargs["input"].decode()
        self.assertIn("选中：end", prompt)
        self.assertTrue(prompt.endswith(self.data["text"]))
        for bad in [b"invalid", b"{}", json.dumps(dict(receipt, sessionId="other")).encode()]:
            run.return_value.stdout = bad
            self.rejected(502)
        run.return_value.returncode = 1
        self.rejected(502)
        run.side_effect = subprocess.TimeoutExpired("lody", 90)
        self.rejected(502)
        self.assertEqual(run.call_count, 8)

    @patch("comments.shutil.which", return_value="codex.exe")
    @patch("comments.subprocess.run")
    def test_queue_and_failures(self, run, which):
        queue = CodexQueue("review <一>")
        self.start_server(queue)
        with urlopen(self.origin) as response:
            page = response.read().decode()
        self.assertIn(f'data-token="{queue.token}"', page)
        self.assertIn("review &lt;一&gt;", page)
        self.assertNotIn(queue.token, (self.preview.output / "snapshot.json").read_text())
        with patch.dict(self.headers, {"Origin": "http://elsewhere.invalid"}):
            self.rejected(403)
        with patch.dict(self.headers, {"X-Loupe-Comment": "old-server"}):
            self.rejected(403)
        self.rejected(409, revision="v0")
        for invalid in [dict(time=-1), dict(time=True), dict(time=3), dict(time=float("nan")),
                        dict(selected="missing"), dict(text="  "), dict(text="a" * 4001)]:
            self.rejected(400, **invalid)
        run.assert_not_called()
        run.return_value.returncode = 0
        self.assertEqual(self.post({**self.data, "session": "wrong"}), {"delivery": "queued"})
        run.assert_called_once()
        args, = run.call_args.args
        self.assertEqual(args[:-1], ["codex.exe", "queue", "--thread", queue.session, "--message"])
        prompt = args[-1]
        self.assertIn("00:00:00.800", prompt)
        self.assertIn("选中：end [0.800–1.800 秒]", prompt)
        self.assertIn("同屏：overlay", prompt)
        self.assertIn("Goodbye / 译文：Adiós", prompt)
        self.assertNotIn("intro", prompt)
        self.assertNotIn(str(self.preview.config), prompt)
        self.assertTrue(prompt.endswith(self.data["text"]))
        run.return_value.returncode = 1
        self.rejected(502)
        run.side_effect = subprocess.TimeoutExpired("codex", 15)
        self.rejected(502)

    def test_gap_and_previous_export(self):
        self.snapshot["media"]["rendered"] = {"source": "export.mp4"}
        self.snapshot["video_state"] = {"dirty": True}
        self.data["time"] = 1.9
        prompt = comment_prompt(self.preview.config, self.snapshot, self.data)
        self.assertIn("上次导出", prompt)
        self.assertIn("选中，不在当前时段：end", prompt)
        self.assertIn("此刻工作稿无字幕", prompt)
        self.snapshot["timeline"] = []
        self.data["selected"] = ""
        self.assertIn("此刻工作稿无字幕", comment_prompt(self.preview.config, self.snapshot, self.data))
