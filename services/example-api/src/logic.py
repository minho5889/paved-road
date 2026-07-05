"""Logic for example-api — pure, judged, unit-tested. No I/O.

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
        return 200, {"ok": True, "service": "example-api"}
    if path == "/echo" and method == "POST":
        try:
            return 200, {"echo": json.loads(body or "null")}
        except json.JSONDecodeError:
            return 400, {"error": "body must be JSON"}
    return 404, {"error": "not found"}
