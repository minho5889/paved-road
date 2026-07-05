#!/usr/bin/env python3
"""Deterministic service scaffolder — the only way services are born.

Creates the source skeleton (logic + effects), the test file, and the
manifest entry in one idempotent step. Nothing else needs wiring: Terraform,
CI, and deploy all derive from the manifest.

Usage:
    python3 platform/scaffold.py lambda <kebab-name>
    python3 platform/scaffold.py site <kebab-name> [api-service-name]
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANIFEST = REPO / "platform" / "manifest.json"

# ------------------------------- lambda type ---------------------------------

EFFECTS_PY = '''"""Effects for {name}: everything that touches the world.

Logic lives in logic.py; this file should stay boring.
"""

import json

from logic import build_response


def lambda_handler(event: dict, context) -> dict:
    """Route a Lambda Function URL event through the logic.

    Args:
        event: Function URL event (payload v2).
        context: Lambda context (unused).

    Returns:
        Function URL response dict.
    """
    http = event.get("requestContext", {{}}).get("http", {{}})
    status, payload = build_response(
        path=http.get("path", "/"),
        method=http.get("method", "GET"),
        body=event.get("body") or "",
    )
    return {{
        "statusCode": status,
        "headers": {{"Content-Type": "application/json"}},
        "body": json.dumps(payload),
    }}
'''

LOGIC_PY = '''"""Logic for {name} — pure, judged, unit-tested. No I/O.

Every public function here gets a unit test in ../tests/test_logic.py.
"""

import json


def build_response(path: str, method: str, body: str) -> tuple[int, dict]:
    """Decide the response for one request.

    Args:
        path: Request path.
        method: HTTP method.
        body: Raw request body (may be empty).

    Returns:
        ``(status_code, payload)``.
    """
    if path == "/healthz":
        return 200, {{"ok": True, "service": "{name}"}}
    if path == "/echo" and method == "POST":
        try:
            return 200, {{"echo": json.loads(body or "null")}}
        except json.JSONDecodeError:
            return 400, {{"error": "body must be JSON"}}
    return 404, {{"error": "not found"}}
'''

TEST_PY = '''"""Unit tests for {name}'s logic."""

from logic import build_response


def test_healthz():
    status, payload = build_response("/healthz", "GET", "")
    assert status == 200 and payload["service"] == "{name}"


def test_echo_roundtrip():
    status, payload = build_response("/echo", "POST", '{{"a": 1}}')
    assert status == 200 and payload == {{"echo": {{"a": 1}}}}


def test_echo_rejects_bad_json():
    status, payload = build_response("/echo", "POST", "not json")
    assert status == 400 and "error" in payload


def test_unknown_path_404s():
    assert build_response("/nope", "GET", "")[0] == 404
'''

CONFTEST_PY = '''"""Make this service's src importable for its tests (per-service process)."""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
'''

# -------------------------------- site type ----------------------------------

PACKAGE_JSON = """{{
  "name": "{name}",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {{
    "dev": "vite",
    "lint": "prettier --check . && tsc --noEmit",
    "test": "vitest run",
    "build": "tsc --noEmit && vite build"
  }},
  "devDependencies": {{
    "prettier": "^3.4.0",
    "typescript": "^5.6.0",
    "vite": "^6.0.0",
    "vitest": "^2.1.0"
  }}
}}
"""

TSCONFIG_JSON = """{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "skipLibCheck": true,
    "isolatedModules": true,
    "noEmit": true
  },
  "include": ["src"]
}
"""

INDEX_HTML = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{name}</title>
    <link rel="stylesheet" href="/src/style.css" />
  </head>
  <body>
    <main id="app"></main>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
"""

LOGIC_TS = """// Logic for {name} — pure, judged, unit-tested. No DOM, no fetch.

export interface ApiStatus {{
  ok: boolean;
  detail: string;
}}

/** Decide the greeting line shown in the header. */
export function greeting(project: string): string {{
  return `${{project}} — on the paved road`;
}}

/** Decide how an /api/healthz probe result is presented. */
export function formatApiStatus(status: number | null, body: unknown): ApiStatus {{
  if (status === null) return {{ ok: false, detail: "no api_service wired" }};
  if (status === 200) return {{ ok: true, detail: `api healthy: ${{JSON.stringify(body)}}` }};
  return {{ ok: false, detail: `api returned ${{status}}` }};
}}
"""

EFFECTS_TS = """// Effects for {name}: everything that touches the world (DOM, fetch, streams).
// Logic lives in logic.ts; this file should stay boring.

import {{ formatApiStatus, greeting, type ApiStatus }} from "./logic";

/** Probe the wired api (CloudFront routes /api/* to it), if any. */
async function probeApi(): Promise<ApiStatus> {{
  try {{
    const res = await fetch("/api/healthz");
    return formatApiStatus(res.status, await res.json().catch(() => null));
  }} catch {{
    return formatApiStatus(null, null);
  }}
}}

/** Parse an SSE stream from a fetch body — for streaming AI endpoints. */
export async function* sseEvents(body: ReadableStream<Uint8Array>) {{
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {{
    const {{ done, value }} = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, {{ stream: true }});
    let sep: number;
    while ((sep = buffer.indexOf("\\n\\n")) >= 0) {{
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      let event = "message";
      let data = "";
      for (const line of frame.split("\\n")) {{
        if (line.startsWith("event: ")) event = line.slice(7).trim();
        else if (line.startsWith("data: ")) data += line.slice(6);
      }}
      if (data) yield {{ event, data: JSON.parse(data) }};
    }}
  }}
}}

export async function mount(root: HTMLElement): Promise<void> {{
  root.innerHTML = `<h1>${{greeting("{name}")}}</h1><p id="api"></p>`;
  const status = await probeApi();
  const p = root.querySelector("#api") as HTMLElement;
  p.textContent = status.detail;
  p.className = status.ok ? "ok" : "off";
}}
"""

MAIN_TS = """import { mount } from "./effects";

void mount(document.getElementById("app") as HTMLElement);
"""

STYLE_CSS = """:root {
  color-scheme: light dark;
  font-family: ui-sans-serif, system-ui, sans-serif;
}
main {
  max-width: 640px;
  margin: 4rem auto;
  padding: 0 1rem;
}
.ok {
  color: #1e854f;
}
.off {
  color: #8a6d00;
}
"""

LOGIC_TEST_TS = """// Unit tests for {name}'s logic (pure — node environment, no jsdom).
import {{ describe, expect, it }} from "vitest";

import {{ formatApiStatus, greeting }} from "./logic";

describe("greeting", () => {{
  it("names the project", () => {{
    expect(greeting("demo")).toContain("demo");
  }});
}});

describe("formatApiStatus", () => {{
  it("handles the unwired case", () => {{
    expect(formatApiStatus(null, null).ok).toBe(false);
  }});
  it("reports healthy on 200", () => {{
    const s = formatApiStatus(200, {{ ok: true }});
    expect(s.ok).toBe(true);
    expect(s.detail).toContain("ok");
  }});
  it("reports failures with the status code", () => {{
    expect(formatApiStatus(503, null).detail).toContain("503");
  }});
}});
"""

PRETTIERRC = """{
  "printWidth": 100
}
"""

PRETTIERIGNORE = """dist/
"""


def _load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _save_manifest(manifest: dict) -> None:
    manifest["services"].sort(key=lambda s: s["name"])
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _guard(name: str, manifest: dict) -> Path:
    """Validate the name and return the (non-existent) service root.

    Args:
        name: Proposed kebab-case service name.
        manifest: Parsed manifest.

    Returns:
        The service root path, guaranteed fresh.

    Raises:
        SystemExit: On invalid or duplicate names.
    """
    if not re.fullmatch(r"[a-z][a-z0-9-]{1,40}", name):
        sys.exit(f"invalid name '{name}': use kebab-case (a-z, 0-9, -)")
    if any(s["name"] == name for s in manifest["services"]):
        sys.exit(f"service '{name}' already in the manifest")
    root = REPO / "services" / name
    if root.exists():
        sys.exit(f"{root} already exists")
    return root


def scaffold_lambda(name: str) -> None:
    """Create one lambda service: sources, tests, and manifest entry.

    Args:
        name: Kebab-case service name; becomes ``<project>-<name>`` in AWS.
    """
    manifest = _load_manifest()
    root = _guard(name, manifest)
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "src" / "effects.py").write_text(EFFECTS_PY.format(name=name), encoding="utf-8")
    (root / "src" / "logic.py").write_text(LOGIC_PY.format(name=name), encoding="utf-8")
    (root / "tests" / "test_logic.py").write_text(TEST_PY.format(name=name), encoding="utf-8")
    (root / "tests" / "conftest.py").write_text(CONFTEST_PY, encoding="utf-8")
    manifest["services"].append(
        {
            "name": name,
            "type": "lambda",
            "memory_mb": 256,
            "timeout_s": 30,
            "url": "none",
            "description": "TODO: one line on what this service decides",
        }
    )
    _save_manifest(manifest)
    print(f"scaffolded lambda services/{name} + manifest entry")
    print("next: implement src/logic.py, `make check`, then `terraform apply` (new infra)")


def scaffold_site(name: str, api_service: str | None) -> None:
    """Create one site service: Vite+TS skeleton, vitest, and manifest entry.

    Args:
        name: Kebab-case service name; bucket becomes ``<project>-<name>-site-<acct>``.
        api_service: Optional sibling lambda wired behind /api/* (must use url="iam").
    """
    manifest = _load_manifest()
    root = _guard(name, manifest)
    if api_service and not any(
        s["name"] == api_service and s["type"] == "lambda" for s in manifest["services"]
    ):
        sys.exit(f"api_service '{api_service}' is not a lambda service in the manifest")
    (root / "src").mkdir(parents=True)
    (root / "package.json").write_text(PACKAGE_JSON.format(name=name), encoding="utf-8")
    (root / "tsconfig.json").write_text(TSCONFIG_JSON, encoding="utf-8")
    (root / "index.html").write_text(INDEX_HTML.format(name=name), encoding="utf-8")
    (root / ".prettierrc").write_text(PRETTIERRC, encoding="utf-8")
    (root / ".prettierignore").write_text(PRETTIERIGNORE, encoding="utf-8")
    (root / "src" / "logic.ts").write_text(LOGIC_TS.format(name=name), encoding="utf-8")
    (root / "src" / "effects.ts").write_text(EFFECTS_TS.format(name=name), encoding="utf-8")
    (root / "src" / "main.ts").write_text(MAIN_TS, encoding="utf-8")
    (root / "src" / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (root / "src" / "logic.test.ts").write_text(LOGIC_TEST_TS.format(name=name), encoding="utf-8")
    manifest["services"].append(
        {
            "name": name,
            "type": "site",
            "api_service": api_service,
            "description": "TODO: one line on what this site shows",
        }
    )
    _save_manifest(manifest)
    print(f"scaffolded site services/{name} + manifest entry (api_service={api_service})")
    print(
        "next: npm install in the service dir, implement src/logic.ts, `make check`, "
        "then `terraform apply` (new infra)"
    )


def main() -> None:
    """Dispatch scaffold subcommands."""
    if len(sys.argv) == 3 and sys.argv[1] == "lambda":
        scaffold_lambda(sys.argv[2])
    elif len(sys.argv) in (3, 4) and sys.argv[1] == "site":
        scaffold_site(sys.argv[2], sys.argv[3] if len(sys.argv) == 4 else None)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
