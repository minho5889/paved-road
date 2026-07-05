#!/usr/bin/env python3
"""Repo invariants for paved-road projects. Exit 0 = green, 1 = findings.

Functional core / imperative shell: finding functions take content, the shell
reads the tree. Checks: manifest shape and placeholders, manifest <-> service
directories (both directions), logic/effects layout per service, tests present,
and markdown link integrity.
"""

import json
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", ".terraform", "node_modules", "__pycache__", ".build"}
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

# --------------------------- functional core ---------------------------------


def manifest_findings(manifest: dict, service_dirs: set[str]) -> list[str]:
    """Validate the manifest and its agreement with the services tree.

    Args:
        manifest: Parsed platform/manifest.json.
        service_dirs: Directory names present under services/.

    Returns:
        Finding strings; placeholder project name is a warning, not a finding.
    """
    findings = []
    services = manifest.get("services", [])
    names = [s.get("name", "") for s in services]
    lambda_urls = {s["name"]: s.get("url") for s in services if s.get("type") == "lambda"}
    if manifest.get("project") in {"", "CHANGE-ME"}:
        print("WARN: platform/manifest.json project is still the placeholder")
    elif not re.fullmatch(r"[a-z][a-z0-9-]{1,30}", manifest["project"]):
        findings.append("manifest: project must be kebab-case")
    for s in services:
        n = s.get("name", "")
        if not re.fullmatch(r"[a-z][a-z0-9-]{1,40}", n):
            findings.append(f"manifest: bad service name {n!r}")
        if n not in service_dirs:
            findings.append(f"manifest lists '{n}' but services/{n}/ is missing")
        if s.get("type") not in {"lambda", "site"}:
            findings.append(f"manifest: {n}: unknown type {s.get('type')!r}")
        if s.get("type") == "lambda" and s.get("url") not in {"none", "public", "iam"}:
            findings.append(f"manifest: {n}: url must be none|public|iam")
        if s.get("type") == "site":
            api = s.get("api_service")
            if api is not None and api not in lambda_urls:
                findings.append(f"manifest: {n}: api_service '{api}' is not a lambda service")
            elif api is not None and lambda_urls[api] != "iam":
                findings.append(f"manifest: {n}: api_service '{api}' must declare url=\"iam\"")
    if len(names) != len(set(names)):
        findings.append("manifest: duplicate service names")
    for d in sorted(service_dirs - set(names)):
        findings.append(f"services/{d}/ exists but is not in the manifest")
    return findings


LAYOUTS = {
    "lambda": {
        "required": ("src/effects.py", "src/logic.py", "tests/conftest.py"),
        "test_marker": "tests/test_",
    },
    "site": {
        "required": ("src/effects.ts", "src/logic.ts", "src/main.ts", "index.html", "package.json"),
        "test_marker": "src/logic.test",
    },
}


def layout_findings(name: str, svc_type: str, files: set[str]) -> list[str]:
    """Check one service's logic/effects layout for its type.

    Args:
        name: Service name.
        svc_type: "lambda" or "site".
        files: Relative paths present under services/<name>/.

    Returns:
        Finding strings for missing logic/effects/tests.
    """
    layout = LAYOUTS.get(svc_type)
    if layout is None:
        return []  # unknown type already reported by manifest_findings
    findings = [
        f"services/{name}: missing {required}"
        for required in layout["required"]
        if required not in files
    ]
    if not any(f.startswith(layout["test_marker"]) for f in files):
        findings.append(f"services/{name}: no tests matching {layout['test_marker']}*")
    return findings


def link_refs(md_contents: dict[str, str]) -> list[tuple[str, str, str]]:
    """Extract relative markdown links; existence is the shell's job.

    Args:
        md_contents: Path -> markdown content.

    Returns:
        ``(source, raw_target, resolved)`` tuples.
    """
    refs = []
    for path, content in md_contents.items():
        for target in LINK_RE.findall(content):
            if target.startswith(("http", "#", "mailto:")):
                continue
            rel = target.split("#")[0]
            if rel:
                refs.append(
                    (path, target, os.path.normpath(os.path.join(os.path.dirname(path), rel)))
                )
    return refs


# --------------------------- imperative shell --------------------------------


def main() -> None:
    """Run all checks against the repo tree."""
    os.chdir(REPO)
    findings = []

    manifest = json.loads(Path("platform/manifest.json").read_text(encoding="utf-8"))
    service_dirs = {p.name for p in Path("services").iterdir() if p.is_dir()}
    findings += manifest_findings(manifest, service_dirs)

    types = {s["name"]: s.get("type", "") for s in manifest.get("services", [])}
    for name in sorted(service_dirs):
        files = {
            str(p.relative_to(f"services/{name}"))
            for p in Path(f"services/{name}").rglob("*")
            if p.is_file() and "node_modules" not in p.parts and "dist" not in p.parts
        }
        findings += layout_findings(name, types.get(name, ""), files)

    md = {}
    for root, dirs, files in os.walk("."):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            if f.endswith(".md"):
                p = os.path.join(root, f)
                md[p] = Path(p).read_text(encoding="utf-8")
    findings += [
        f"{src}: broken link -> {target}"
        for src, target, resolved in link_refs(md)
        if not os.path.exists(resolved)
    ]

    for f in findings:
        print(f"FAIL: {f}")
    if findings:
        print(f"\n{len(findings)} finding(s).")
        sys.exit(1)
    print("All repo checks passed.")


if __name__ == "__main__":
    main()
