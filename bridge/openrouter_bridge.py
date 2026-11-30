#!/usr/bin/env python3
"""Loopback bridge for Claw Code on this VM.

Claw's own outbound HTTP fails on this machine (its proxied client silently
falls back to a direct connection, and direct egress here is intercepted).
This bridge listens on 127.0.0.1:8799 and forwards /v1/* requests to
https://openrouter.ai using urllib, which honours the VM's egress proxy —
the same path JR's verified helpers use. Headers (including the credential
surrogate in Authorization) pass through untouched; the egress proxy swaps
the surrogate for the real key on the way out. Responses stream back
chunk-by-chunk so SSE works.
"""
import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("BRIDGE_UPSTREAM", "https://openrouter.ai/api")
PORT = int(os.environ.get("BRIDGE_PORT", "8799"))
STRIP_IS_ERROR = os.environ.get("BRIDGE_STRIP_IS_ERROR") == "1"
HOP_BY_HOP = {"host", "connection", "content-length", "transfer-encoding", "keep-alive"}


def strip_tool_is_error(body):
    """Remove the `is_error` property Claw puts on tool-result messages.

    Groq's API rejects that property outright (400: "for 'role:tool' ...
    property 'is_error' is unsupported"), which kills every multi-step
    Claw job at its first tool result. Other providers accept it, so this
    is enabled per-instance (BRIDGE_STRIP_IS_ERROR=1) for Groq only.
    Returns the body unchanged if it is not a chat-completions JSON body.
    """
    try:
        payload = json.loads(body)
    except Exception:
        return body
    if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
        return body
    changed = False
    for message in payload["messages"]:
        if isinstance(message, dict) and "is_error" in message:
            del message["is_error"]
            changed = True
    if not changed:
        return body
    return json.dumps(payload).encode()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):  # quiet
        pass

    def _forward(self):
        if not self.path.startswith("/v1/"):
            self.send_error(404, "only /v1/* is bridged")
            return
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else None
        if body and STRIP_IS_ERROR:
            body = strip_tool_is_error(body)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in HOP_BY_HOP}
        ua_override = os.environ.get("BRIDGE_UA")
        if ua_override:
            headers = {k: v for k, v in headers.items() if k.lower() != "user-agent"}
            headers["User-Agent"] = ua_override
        request = urllib.request.Request(
            UPSTREAM + self.path, data=body, headers=headers, method=self.command
        )
        try:
            response = urllib.request.urlopen(request, timeout=600)
        except urllib.error.HTTPError as exc:
            response = exc
        except Exception as exc:  # connection-level failure
            payload = f"bridge upstream error: {exc}".encode()
            self.send_response(502)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return
        self.send_response(response.status)
        for key, value in response.headers.items():
            if key.lower() not in HOP_BY_HOP:
                self.send_header(key, value)
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        while True:
            chunk = response.read(8192)
            if not chunk:
                break
            self.wfile.write(f"{len(chunk):X}\r\n".encode() + chunk + b"\r\n")
            self.wfile.flush()
        self.wfile.write(b"0\r\n\r\n")
        self.wfile.flush()

    do_GET = _forward
    do_POST = _forward


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
