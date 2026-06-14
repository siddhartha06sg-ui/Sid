#!/usr/bin/env python3
"""Omni-Agent command-line interface.

Run:  python cli.py
Type your message. Use slash commands to force a mode:
  /image a red fox in snow, cinematic
  /video a paper plane flying over mountains
  /code  write a python function to merge two sorted lists
  /research who won the 2024 nobel prize in physics
Other commands:  /caps  (show capabilities)   /quit
"""

from __future__ import annotations

import sys
from omni.agent import Agent


BANNER = r"""
  ___                  _      _                 _
 / _ \ _ __ ___  _ __ (_)    / \   __ _  ___ _ | |_
| | | | '_ ` _ \| '_ \| |   / _ \ / _` |/ _ \ '_| __|
| |_| | | | | | | | | | |  / ___ \ (_| |  __/ | | |_
 \___/|_| |_| |_|_| |_|_| /_/   \_\__, |\___|_|  \__|
                                   |___/
 One agent: research · images · code · video   (free/BYOK)
"""


def main() -> int:
    print(BANNER)
    agent = Agent(open_browser=True)  # CLI runs locally, so auto-open sites

    print("Capabilities:")
    for name, (ok, msg) in agent.capabilities().items():
        flag = "[ON ]" if ok else "[OFF]"
        print(f"  {flag} {name}: {msg}")
    print("\nType a message, or /quit to exit. /caps to re-check.\n")

    while True:
        try:
            user = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye!")
            return 0
        if not user:
            continue
        if user.lower() in ("/quit", "/exit", "quit", "exit"):
            print("bye!")
            return 0
        if user.lower() == "/caps":
            for name, (ok, msg) in agent.capabilities().items():
                print(f"  {'[ON ]' if ok else '[OFF]'} {name}: {msg}")
            continue

        resp = agent.handle(user)
        print(f"\n[{resp.intent.value}] {resp.text}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
