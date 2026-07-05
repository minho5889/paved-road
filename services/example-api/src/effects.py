"""Effects for example-api: everything that touches the world.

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
    http = event.get("requestContext", {}).get("http", {})
    status, payload = build_response(
        path=http.get("path", "/"),
        method=http.get("method", "GET"),
        body=event.get("body") or "",
    )
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(payload),
    }
