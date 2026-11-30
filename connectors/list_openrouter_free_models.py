#!/usr/bin/env python3
"""Verify the stored OpenRouter credential and list currently-free models.

GET https://openrouter.ai/api/v1/models with the Bearer surrogate.
A model counts as free when both prompt and completion pricing are "0".
Prints JSON: {ok, free_models: [ids...]} — never prints the key.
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
    request = urllib.request.Request("https://openrouter.ai/api/v1/models")
    add_surrogate_to_request(request, "custom.openrouter", allowed_hosts=["openrouter.ai"])
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=30) as response:
            data = read_json_response(response)
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")[:400]
        print(json.dumps({"ok": False, "status": exc.code, "body": body}))
        return 1
    free = []
    for model in data.get("data", []):
        pricing = model.get("pricing") or {}
        if str(pricing.get("prompt")) == "0" and str(pricing.get("completion")) == "0":
            free.append(model.get("id"))
    print(json.dumps({"ok": True, "status": 200, "free_count": len(free), "free_models": free}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
