#!/usr/bin/env python3
"""mcp.py — the servers a project names: .mcp.json's, and my Chrome's, which chrome-servers.json holds."""

import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHROME = os.path.join(".claude", "chrome-servers.json")


def read(root: str, rel: str) -> dict:
    """The mcpServers one file names, empty when it is missing or unreadable."""
    try:
        with open(os.path.join(root, rel), encoding="utf-8") as f:
            return dict(json.load(f)["mcpServers"])
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def servers(root: str = ROOT) -> dict:
    """Every server of the project, whether .mcp.json still names the chrome-* ones or not."""
    return {**read(root, ".mcp.json"), **read(root, CHROME)}


def chrome(root: str = ROOT) -> dict:
    """Each chrome-* server, by name."""
    return {k: v for k, v in servers(root).items() if k.startswith("chrome-")}


def name(profile: str) -> str:
    """The server of a Chrome profile's directory: "Profile 6" is chrome-profile-6."""
    return "chrome-" + profile.strip().lower().replace(" ", "-")
