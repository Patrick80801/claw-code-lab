#!/usr/bin/env python3
"""Harmless verification of the stored Anthropic credential (custom.anthropic).

Makes one read-only call: GET https://api.anthropic.com/v1/models
The surrogate is placed in the x-api-key header; the real key is swapped in
on egress and never appears here.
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
    request = urllib.request.Request("https://api.anthropic.com/v1/models?limit=5")
    request.add_header("anthropic-version", "2023-06-01")
    add_surrogate_to_request(request, "custom.anthropic", allowed_hosts=["api.anthropic.com"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            data = read_json_response(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:500]
        print(json.dumps({"ok": False, "status": exc.code, "body": body}))
        return 1
    models = [m.get("id") for m in data.get("data", [])]
    print(json.dumps({"ok": True, "status": 200, "models_sample": models}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
