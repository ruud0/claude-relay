"""
Claude Relay — MCP server for inter-tab communication between Claude Code sessions.

Each session picks a name, then can send/read messages to/from other sessions
through a shared JSON file on disk.
"""

import json
import time
import os
from pathlib import Path
from mcp.server.fastmcp import FastMCP

RELAY_DIR = Path.home() / ".claude" / "relay"
RELAY_DIR.mkdir(parents=True, exist_ok=True)
MESSAGES_FILE = RELAY_DIR / "messages.json"
SESSIONS_FILE = RELAY_DIR / "sessions.json"

mcp = FastMCP("claude-relay")


def _load_json(path: Path) -> list | dict:
    if not path.exists():
        return [] if path == MESSAGES_FILE else {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, ValueError):
        return [] if path == MESSAGES_FILE else {}


def _save_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def _prune_old_messages(messages: list, max_age_seconds: int = 3600) -> list:
    cutoff = time.time() - max_age_seconds
    return [m for m in messages if m.get("ts", 0) > cutoff]


@mcp.tool()
def register(name: str) -> str:
    """
    Register this session with a name so other tabs can send you messages.
    Pick something short and descriptive (e.g. "frontend", "backend", "tests").

    Args:
        name: A unique name for this session.
    """
    sessions = _load_json(SESSIONS_FILE)
    sessions[name] = {"registered": time.time(), "pid": os.getpid()}
    _save_json(SESSIONS_FILE, sessions)
    return f"Registered as '{name}'. Other tabs can now send you messages."


@mcp.tool()
def send(to: str, message: str, from_name: str = "anonymous") -> str:
    """
    Send a message to another Claude Code session by name.

    Args:
        to: Name of the target session (use "all" to broadcast).
        message: The message content.
        from_name: Your session name (set via register).
    """
    messages = _load_json(MESSAGES_FILE)
    messages = _prune_old_messages(messages)
    messages.append({
        "from": from_name,
        "to": to,
        "message": message,
        "ts": time.time(),
        "read_by": [],
    })
    _save_json(MESSAGES_FILE, messages)
    return f"Sent to '{to}': {message}"


@mcp.tool()
def read(name: str, mark_read: bool = True) -> str:
    """
    Read all unread messages addressed to you (or to "all").

    Args:
        name: Your session name (set via register).
        mark_read: Whether to mark messages as read so they don't show again.
    """
    messages = _load_json(MESSAGES_FILE)
    messages = _prune_old_messages(messages)

    unread = []
    for m in messages:
        if (m["to"] == name or m["to"] == "all") and name not in m.get("read_by", []):
            unread.append(m)
            if mark_read:
                m.setdefault("read_by", []).append(name)

    if mark_read:
        _save_json(MESSAGES_FILE, messages)

    if not unread:
        return "No new messages."

    lines = []
    for m in unread:
        age = int(time.time() - m["ts"])
        if age < 60:
            ago = f"{age}s ago"
        else:
            ago = f"{age // 60}m ago"
        lines.append(f"[{m['from']}] ({ago}) {m['message']}")
    return "\n".join(lines)


@mcp.tool()
def history(limit: int = 20) -> str:
    """
    Show recent message history across all sessions.

    Args:
        limit: Max number of messages to return.
    """
    messages = _load_json(MESSAGES_FILE)
    messages = _prune_old_messages(messages)
    recent = messages[-limit:]

    if not recent:
        return "No messages in the last hour."

    lines = []
    for m in recent:
        age = int(time.time() - m["ts"])
        if age < 60:
            ago = f"{age}s ago"
        else:
            ago = f"{age // 60}m ago"
        lines.append(f"[{m['from']} → {m['to']}] ({ago}) {m['message']}")
    return "\n".join(lines)


@mcp.tool()
def who() -> str:
    """List all registered sessions."""
    sessions = _load_json(SESSIONS_FILE)
    if not sessions:
        return "No sessions registered."

    lines = []
    for name, info in sessions.items():
        age = int(time.time() - info.get("registered", 0))
        if age < 60:
            ago = f"{age}s ago"
        elif age < 3600:
            ago = f"{age // 60}m ago"
        else:
            ago = f"{age // 3600}h ago"
        lines.append(f"- {name} (registered {ago}, pid {info.get('pid', '?')})")
    return "\n".join(lines)


@mcp.tool()
def clear(name: str | None = None) -> str:
    """
    Clear messages. If name is given, only clear messages to/from that session.
    If no name, clear everything.

    Args:
        name: Optional session name to filter by.
    """
    if name is None:
        _save_json(MESSAGES_FILE, [])
        return "All messages cleared."

    messages = _load_json(MESSAGES_FILE)
    messages = [m for m in messages if m["to"] != name and m["from"] != name]
    _save_json(MESSAGES_FILE, messages)
    return f"Cleared messages for '{name}'."


if __name__ == "__main__":
    mcp.run(transport="stdio")
