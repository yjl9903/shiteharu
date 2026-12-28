"""Queue a review comment against the snapshot shown by the player."""
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from project import REPOSITORY


def comment_prompt(config, snapshot, data):
    text = data.get("text")
    if not isinstance(text, str) or not text.strip() or len(text) > 4000 or "\0" in text:
        raise ValueError("请输入 1 到 4000 字的评论")
    time = data.get("time")
    media = snapshot["media"]
    if type(time) not in (float, int) or not 0 <= time <= media["original"]["duration"]:
        raise ValueError("播放位置无效")
    selected = data.get("selected")
    if selected and not any(e["id"] == selected for e in snapshot["timeline"]):
        raise ValueError("所选字幕不存在")

    path = config.relative_to(REPOSITORY) if config.is_relative_to(REPOSITORY) else Path(config.parent.name, config.name)
    minutes, ms = divmod(round(time * 1000), 60000)
    hours, minutes = divmod(minutes, 60)
    frame = math.floor(time * media["original"]["fps"])
    lines = [
        f'请处理这条 Loupe 审阅评论。工程：{snapshot["title"]}（{path.as_posix()}）',
        f'播放位置：{hours:02}:{minutes:02}:{ms / 1000:06.3f}（{time:.3f} 秒，原片约第 {frame} 帧，从 0 计）',
        f'原片：{media["original"]["source"]}',
    ]
    if "rendered" in media:
        label = "上次导出，可能与工作稿不同" if snapshot.get("video_state", {}).get("dirty") else "成片"
        lines.append(f'{label}：{media["rendered"]["source"]}')
    has_active = False
    for event in snapshot["timeline"]:
        chosen = event["id"] == selected
        active = event["start"] <= time < event["end"]
        if not chosen and not active:
            continue
        has_active |= active
        label = "选中" if chosen else "同屏"
        if not active:
            label += "，不在当前时段"
        lines.append(f'{label}：{event["id"]} [{event["start"]:.3f}–{event["end"]:.3f} 秒] '
                     f'原文：{event["source_text"]} / 译文：{event["text"]}')
    if not has_active:
        lines.append("此刻工作稿无字幕。")
    lines.extend(["", "审阅意见：", text.strip()])
    return "\n".join(lines)


class CodexQueue:
    provider = "Codex"

    def __init__(self, session):
        self.session = session.strip()
        if not self.session:
            raise ValueError("--codex-session 需要会话 UUID 或完整名称")
        self.token = secrets.token_urlsafe()
        self.executable = shutil.which(os.environ.get("CODEX_PATH", "codex"))
        # Windows batch launchers reparse user text through cmd.exe.
        if not self.executable or Path(self.executable).suffix.lower() in (".cmd", ".bat"):
            raise ValueError("找不到 Codex 可执行文件，请用 CODEX_PATH 指定支持 queue 的 Codex CLI")

    def send(self, prompt):
        try:
            # A newly started Codex daemon can keep inherited pipes open after queue exits.
            result = subprocess.run(
                [self.executable, "queue", "--thread", self.session, "--message", prompt],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("排队超时，请先检查 Codex 会话再重试") from None
        except OSError:
            raise RuntimeError("无法执行 Codex，请检查 CODEX_PATH 和评论长度") from None
        if result.returncode:
            raise RuntimeError("排队失败，请检查 Codex 会话、CODEX_HOME 和 CLI 的 queue 支持")
        return "queued"


def lody_command():
    entry = os.environ.get("LODY_CLI_PATH")
    if not entry and os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        # The Windows desktop bundle includes the matching JS CLI alongside a separate native binary.
        script = Path(os.environ["LOCALAPPDATA"]) / "Programs/@lodyelectron/resources/app.asar.unpacked/resources/cli/index.js"
        if script.is_file():
            entry = str(script)
    if entry and entry.endswith(".js"):
        node = shutil.which("node")
        if not node or not Path(entry).is_file():
            raise ValueError("请检查 LODY_CLI_PATH 指向的 Lody CLI 脚本和 Node.js 环境")
        return [node, str(Path(entry).resolve())]
    executable = shutil.which(entry or "lody")
    if not executable or Path(executable).suffix.lower() in (".bat", ".cmd"):
        raise ValueError("找不到 Lody CLI，请用 LODY_CLI_PATH 指定可执行文件或 CLI 的 index.js")
    return [executable]


class LodyQueue:
    provider = "Lody"

    def __init__(self, session):
        self.session = session.strip()
        link = re.fullmatch(r"lody://session/([A-Za-z0-9_-]+)(?:\?workspace=[A-Za-z0-9_-]+)?", self.session)
        self.session_id = link[1] if link else self.session
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*", self.session_id):
            raise ValueError("--lody-session 需要 Lody 会话 ID 或链接，子标签页请直接使用其会话 ID")
        self.token = secrets.token_urlsafe()
        self.command = lody_command()

    def send(self, prompt):
        try:
            result = subprocess.run(
                [*self.command, "session", "chat", self.session, "--delivery-mode", "queue",
                 "--prompt-file", "-", "--json"],
                input=prompt.encode("utf-8"), capture_output=True, timeout=90,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError("Lody 提交超时，请核对会话记录后再决定是否重试") from None
        except OSError:
            raise RuntimeError("无法启动 Lody CLI，请检查 LODY_CLI_PATH") from None
        if result.returncode:
            raise RuntimeError("Lody 提交失败，请核对会话记录、登录状态和 CLI 配置后再重试")
        try:
            receipt = json.loads(result.stdout)
        except ValueError:
            receipt = None
        if (not isinstance(receipt, dict) or receipt.get("ok") is not True
                or receipt.get("sessionId") != self.session_id or not receipt.get("userTurnId")):
            raise RuntimeError("未收到目标 Lody 会话的有效回执，请先核对会话记录，避免重复提交")
        delivery = receipt.get("delivery")
        return delivery if delivery in ("queued", "dispatched") else "accepted"
