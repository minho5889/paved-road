#!/usr/bin/env python3
"""Map changed files to affected services — the CD matrix generator.

Deterministic: reads a git diff range, intersects with the manifest, prints a
JSON list of {name, type} objects for the deploy matrix. `all` short-circuits (workflow_dispatch).

Usage:
    python3 platform/changed.py <base>..<head>
    python3 platform/changed.py all
"""

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def services_from_diff(diff_range: str) -> list[dict]:
    """Compute affected service names from a git diff range.

    Args:
        diff_range: e.g. "HEAD^..HEAD", or "all" for every manifest service.

    Returns:
        Sorted {name, type} dicts for services whose files changed (or all).
    """
    manifest = json.loads((REPO / "platform" / "manifest.json").read_text(encoding="utf-8"))
    types = {s["name"]: s["type"] for s in manifest["services"]}
    if diff_range == "all":
        return [{"name": n, "type": types[n]} for n in sorted(types)]
    out = subprocess.run(
        ["git", "diff", "--name-only", diff_range],
        capture_output=True,
        text=True,
        check=True,
        cwd=REPO,
    ).stdout
    hit = set()
    for line in out.splitlines():
        parts = line.split("/")
        if len(parts) >= 2 and parts[0] == "services" and parts[1] in types:
            hit.add(parts[1])
    return [{"name": n, "type": types[n]} for n in sorted(hit)]


if __name__ == "__main__":
    print(json.dumps(services_from_diff(sys.argv[1] if len(sys.argv) > 1 else "HEAD^..HEAD")))
