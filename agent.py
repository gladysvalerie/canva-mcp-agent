#!/usr/bin/env python3
"""
Canva MCP Agent — Python CLI
Usage:
    python agent.py                  # interactive chat loop
    python agent.py "list my designs"  # single query
"""

import os
import sys
import json
import argparse
from dotenv import load_dotenv
import anthropic

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CANVA_ACCESS_TOKEN = os.getenv("CANVA_ACCESS_TOKEN")

SYSTEM_PROMPT = """You are a helpful Canva design assistant.
Use the available MCP tools to help users manage their Canva designs, templates, assets, and folders.
After using a tool, summarize the result clearly and concisely."""

MODEL = "claude-sonnet-4-20250514"


def check_env():
    if not ANTHROPIC_API_KEY:
        print("Error: ANTHROPIC_API_KEY not set in .env or environment")
        sys.exit(1)
    if not CANVA_ACCESS_TOKEN:
        print("Error: CANVA_ACCESS_TOKEN not set in .env or environment")
        sys.exit(1)


def run_agent(messages: list, verbose: bool = False) -> list:
    """Run the agentic loop. Returns updated messages list."""
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    for turn in range(10):
        response = client.beta.messages.create(
            model=MODEL,
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            messages=messages,
            mcp_servers=[
                {
                    "type": "url",
                    "url": "https://mcp.canva.com/mcp",
                    "name": "canva",
                    "authorization_token": CANVA_ACCESS_TOKEN,
                }
            ],
            betas=["mcp-client-2025-04-04"],
        )

        # Print each content block as it arrives
        for block in response.content:
            if block.type == "text":
                print(block.text)

            elif block.type == "tool_use":
                print(f"\n🔧  {block.name}({json.dumps(block.input, indent=2)})")
                if verbose:
                    print(f"    tool_use_id: {block.id}")

            elif block.type == "tool_result":
                result_text = (
                    block.content[0].text
                    if isinstance(block.content, list)
                    else str(block.content)
                )
                print(f"✅  {result_text[:300]}{'...' if len(result_text) > 300 else ''}\n")

        if response.stop_reason != "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            break

        # Feed tool results back
        messages.append({"role": "assistant", "content": response.content})
        tool_results = [
            {
                "type": "tool_result",
                "tool_use_id": b.id,
                "content": json.dumps(getattr(b, "output", {})),
            }
            for b in response.content
            if b.type == "tool_use"
        ]
        messages.append({"role": "user", "content": tool_results})

    return messages


def chat_loop(verbose: bool = False):
    """Interactive multi-turn chat."""
    messages = []
    print("Canva MCP Agent  (type 'exit' or Ctrl-C to quit)\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye!")
            break

        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            print("Bye!")
            break

        messages.append({"role": "user", "content": user_input})
        print()
        messages = run_agent(messages, verbose=verbose)
        print()


def single_query(query: str, verbose: bool = False):
    """Run a single query and exit."""
    messages = [{"role": "user", "content": query}]
    print()
    run_agent(messages, verbose=verbose)
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Canva MCP Agent CLI")
    parser.add_argument("query", nargs="?", help="Single query (omit for interactive mode)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show tool IDs and extra info")
    args = parser.parse_args()

    check_env()

    if args.query:
        single_query(args.query, verbose=args.verbose)
    else:
        chat_loop(verbose=args.verbose)