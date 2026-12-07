# SPDX-FileCopyrightText: 2026 Harmony contributors
# SPDX-License-Identifier: CC-BY-SA-4.0
"""Checks that relative Markdown links resolve to files and that the test vectors parse."""
import json
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
bad = []
for md in root.rglob("*.md"):
    for target in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", md.read_text()):
        if re.match(r"[a-z]+:", target) or not target.endswith((".md", ".json")):
            continue
        if not (md.parent / target).exists():
            bad.append(f"{md.relative_to(root)}: {target}")
json.loads((root / "markdown-vectors.json").read_text())
if bad:
    sys.exit("broken links:\n" + "\n".join(bad))
print("ok")
