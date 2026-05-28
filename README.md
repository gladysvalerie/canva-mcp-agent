# Canva MCP Agent

A Python CLI that lets you manage your Canva designs through natural language. Powered by Claude (Anthropic) and Canva's [Model Context Protocol (MCP)](https://mcp.canva.com) server.

```
You: list my recent designs
Claude: Here are your 5 most recent designs — "Q3 Pitch Deck", "Instagram Story June", ...

You: create a folder called "Client Work"
Claude: Folder "Client Work" created successfully.
```

## What it does

- Chat interactively with a Claude-powered agent that has access to your Canva account
- Run one-off commands directly from the terminal
- Supports multi-turn conversation with full context across turns
- Uses Canva's official MCP server — no unofficial scraping or workarounds

## Requirements

- Python 3.11+
- An [Anthropic API key](https://console.anthropic.com/)
- A Canva account with a connected app (for the OAuth token)

## Setup

**1. Install dependencies**

```bash
pip install anthropic python-dotenv
```

Or with `uv`:

```bash
uv sync
```

**2. Get a Canva access token**

Run the MCP token helper (recommended — scoped to the MCP server):

```bash
python get_mcp_token.py
```

Or use the standard OAuth flow (broader scopes):

```bash
python get_token.py
```

Both scripts open your browser, handle the OAuth redirect locally, and print the token to copy.

**3. Create a `.env` file**

```env
ANTHROPIC_API_KEY=your_anthropic_api_key
CANVA_ACCESS_TOKEN=your_canva_token
```

## Usage

**Interactive mode** (multi-turn chat):

```bash
python agent.py
```

**Single query:**

```bash
python agent.py "list my designs"
python agent.py "create a folder called Marketing Assets"
```

**Verbose mode** (shows tool call IDs):

```bash
python agent.py -v
python agent.py "show my templates" -v
```

## How it works

`agent.py` runs an agentic loop using Claude's tool-use API. Each turn:

1. Your message is sent to Claude along with the Canva MCP server URL
2. Claude decides which Canva tools to call (list designs, create folders, etc.)
3. Tool results are fed back to Claude, which summarises them in plain English
4. The loop continues until Claude produces a final response (no more tool calls)

The agent caps at 10 turns per query to prevent runaway loops.

## Project structure

```
agent.py          # Main agent — agentic loop + CLI entry point
get_mcp_token.py  # OAuth 2.0 + PKCE flow for the Canva MCP server
get_token.py      # OAuth 2.0 + PKCE flow for the standard Canva REST API
main.py           # Placeholder entry point
pyproject.toml    # Project metadata and dependencies
```

## Security note

Never commit your `.env` file. It is listed in `.gitignore` and should stay there.
