#!/usr/bin/env python3
"""shot_labels.py — what each picture of a walk shows: its path gives kind and site; its screen and address sit beside it in labels.json."""

import json
import os
import urllib.parse

import project
import shot_path

FILE = "labels.json"
# Why a picture was taken: to check what we built, to check a drawing, to study how others do it, to check a
# window inside our page, or to do work on someone's site.
KINDS = ("Ours", "Prototype", "Peer", "Vendor", "Platform")
# The entry every picture of its folder starts from; a picture's own name adds to it.
ALL = "*"
PARTS = ("kind", "site", "screen", "address")


def sites() -> dict:
    """Each frontend by its local port, tunnel and deployed host."""
    found = {}
    for group, servers in project.BAND:
        for port, role in servers:
            if role == "Backend":
                continue
            label = group if role == "Frontend" else role
            # A walk run while the ports are shifted reaches the port its shift moved.
            found[f"localhost:{port}"] = found[f"localhost:{port + project.SHIFT}"] = label
            for addresses in (project.SHARED["names"], project.DEPLOYED):
                if port in addresses:
                    found[urllib.parse.urlsplit(addresses[port]).netloc] = label
    return found


OURS = sites()


def plain(address: str) -> str:
    """An address as a label keeps it: no scheme, and no query or fragment, since either can carry a secret."""
    at = urllib.parse.urlsplit(address)
    return (at.netloc.rpartition("@")[2] + at.path).rstrip("/")


def ours(address: str, site: str = "") -> dict:
    """The label of a picture one of our own walks took at ADDRESS, on SITE when its walk knows it; {} for neither."""
    at = plain(address) + "/"
    host, _, path = at.partition("/")
    if path.startswith("p/") and (host in OURS or host.startswith("localhost:")):
        site = "Our page"
    elif host in OURS:
        site = "Docs" if path.startswith("docs/") else OURS[host]
    # What follows /p opens one person's own link to our page.
    said = at.partition("/p/")[0] + "/p" if site == "Our page" else plain(address)
    return {"kind": "Ours", "site": site, "address": said} if site else {}


def read(folder: str) -> dict:
    """FOLDER's labels by picture name, or {} with none, or with a file no one can read."""
    try:
        with open(os.path.join(folder, FILE), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in got.items() if isinstance(v, dict)} if isinstance(got, dict) else {}


def of(labels: dict, name: str, path: str = "") -> dict:
    """One picture's label out of its folder's, or {} unless it names a known kind and a site; PATH, when it holds the rule, gives both."""
    # A picture taken before the path ruled still carries its kind and site in labels.json.
    got = {**labels.get(ALL, {}), **labels.get(name, {}), **shot_path.label(path)}
    got = {k: got[k] for k in PARTS if isinstance(got.get(k), str) and got[k]}
    return got if got.get("kind") in KINDS and got.get("site") else {}


def write(folder: str, labels: dict) -> None:
    """LABELS, put in FOLDER's file whole: a walk taken again replaces its pictures, so its labels too."""
    with open(os.path.join(folder, FILE), "w", encoding="utf-8") as f:
        json.dump(labels, f, ensure_ascii=False, indent=1)
