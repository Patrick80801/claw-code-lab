#!/usr/bin/env python3
"""Verify the stored Groq credential and list available chat models.

GET https://api.groq.com/openai/v1/models with the Bearer surrogate.
Prints JSON: {ok, status, models: [ids...]} — never prints the key.
"""
import json
import sys
import urllib.request
import urllib.error

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def main() -> int:
    request = urllib.request.Request("https://api.groq.com/openai/v1/models")
    add_surrogate_to_request(request, "custom.groq", allowed_hosts=["api.groq.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
            data = read_json_response(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:400]
        print(json.dumps({"ok": False, "status": exc.code, "body": body}))
        return 1
    models = sorted(m.get("id") for m in data.get("data", []))
    print(json.dumps({"ok": True, "status": 200, "count": len(models), "models": models}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
