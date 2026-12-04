"""Where the luoke-mail checkout under test is, and putting it on the path.

LUOKE_MAIL names it; without it, ../luoke-mail next to this repository (the layout of ~/Codes/luoke). The runners
import the app's code from there (luoke_mail) and, for the constants and the release sets, its bench/; the
questions themselves come from sets/ here, which goes first on the path.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def setup() -> str:
    root = os.path.abspath(os.environ.get("LUOKE_MAIL") or os.path.join(HERE, "..", "..", "luoke-mail"))
    if not os.path.isdir(os.path.join(root, "luoke_mail")):
        sys.exit(f"luoke-mail not found at {root}: set LUOKE_MAIL to its checkout")
    for p in (root, os.path.join(root, "bench"), os.path.join(HERE, "sets")):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    return root
