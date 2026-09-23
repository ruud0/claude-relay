# Claude Relay

MCP server for inter-tab communication between Claude Code sessions. Send messages, broadcast updates, and coordinate work across multiple tabs through a shared file-based queue.

## Demo

![demo](docs/demo.gif)

<!-- Record a short screen capture of a real session and save it to
     docs/demo.gif. Until then this image renders as broken. -->

## How it works

Sessions register with a name, then send and read messages through a shared JSON file at `~/.claude/relay/`. Messages auto-expire after 1 hour.

## Tools

| Tool | Description |
|------|-------------|
| `register` | Name your session (e.g. "frontend", "tests") |
| `send` | Send a message to another session or broadcast to "all" |
| `read` | Read unread messages addressed to you |
| `who` | List all registered sessions |
| `history` | Show recent messages across all sessions |
| `clear` | Clear messages (all or per-session) |

## Setup

```bash
pip install mcp
```

Add to your Claude Code MCP config (`~/.claude/settings.json`):

```json
{
  "mcpServers": {
    "relay": {
      "command": "python",
      "args": ["C:/Users/YOU/claude-relay/server.py"]
    }
  }
}
```

## Usage

**Tab 1:**
```
> register as "frontend"
> send "backend" "API endpoint /users returns 500. Are you seeing this?"
```

**Tab 2:**
```
> register as "backend"
> read messages
> send "frontend" "Fixed, it was a missing env var. Restart the dev server."
```

**Broadcast:**
```
> send "all" "deploying to staging in 2 minutes"
```

## Architecture

- File-based queue at `~/.claude/relay/messages.json`
- No daemon and no sockets; each MCP call reads/writes the file directly
- Messages are pruned after 1 hour to prevent unbounded growth
- Read tracking per-session so messages only show as "new" once
