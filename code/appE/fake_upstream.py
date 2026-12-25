"""A fake model server for Appendix E: plain HTTP on 127.0.0.1 that streams realistic server-sent events.

No real model is called, so every time the harness reports is pipeline overhead. The model name in the
request selects the behaviour:

    bench-plain         non-streaming JSON answer
    bench-big           non-streaming; the answer text is the size of the first user message
    bench-stream-short  stream of 20 text deltas, 20 ms apart
    bench-stamp         stream of 50 text deltas, 20 ms apart; each delta's text is the send time
                        (time.perf_counter_ns, QueryPerformanceCounter on Windows), so a client in any
                        process on the same machine can compute per-token latency
    bench-burst         stream of 5,000 text deltas, back to back

Each stream opens with a thinking block (with a signature), as a reasoning model's stream does.
"""
from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

STREAMS = {"bench-stream-short": (20, 0.02), "bench-stamp": (50, 0.02), "bench-burst": (5000, 0.0)}


def _message(model: str, text: str) -> dict:
    return {"id": "msg_bench", "type": "message", "role": "assistant", "model": model,
            "content": [{"type": "text", "text": text}], "stop_reason": "end_turn", "stop_sequence": None,
            "usage": {"input_tokens": 12, "output_tokens": 3}}


def _ev(name: str, data: dict) -> bytes:
    return f"event: {name}\ndata: {json.dumps(data)}\n\n".encode()


def sse(model: str, n: int):
    start = {"id": "msg_bench", "type": "message", "role": "assistant", "model": model, "content": [],
             "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 12, "output_tokens": 1}}
    yield _ev("message_start", {"type": "message_start", "message": start})
    yield _ev("ping", {"type": "ping"})
    yield _ev("content_block_start", {"type": "content_block_start", "index": 0,
                                      "content_block": {"type": "thinking", "thinking": "", "signature": ""}})
    yield _ev("content_block_delta", {"type": "content_block_delta", "index": 0,
                                      "delta": {"type": "thinking_delta", "thinking": "Checking the sum."}})
    yield _ev("content_block_delta", {"type": "content_block_delta", "index": 0,
                                      "delta": {"type": "signature_delta", "signature": "EqQB" + "A" * 120}})
    yield _ev("content_block_stop", {"type": "content_block_stop", "index": 0})
    yield _ev("content_block_start", {"type": "content_block_start", "index": 1,
                                      "content_block": {"type": "text", "text": ""}})
    for i in range(n):
        if model == "bench-stamp":
            text = f"{time.perf_counter_ns()} "  # taken as the event is written
        elif model == "bench-burst":
            text = "tok "
        else:
            text = f"{i} "
        yield _ev("content_block_delta", {"type": "content_block_delta", "index": 1,
                                          "delta": {"type": "text_delta", "text": text}})
    yield _ev("content_block_stop", {"type": "content_block_stop", "index": 1})
    yield _ev("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                                "usage": {"output_tokens": n + 5}})
    yield _ev("message_stop", {"type": "message_stop"})


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"  # body until close; a new TCP connection per request

    def log_message(self, *args):
        pass

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.loads(raw or b"{}")
        model = body.get("model", "")
        if model == "bench-big":
            return self._json(_message(model, str(len(body["messages"][0]["content"]))))
        if not body.get("stream"):
            return self._json(_message(model, "plain"))
        n, delay = STREAMS.get(model, (0, 0.0))
        self.send_response(200)
        self.send_header("content-type", "text/event-stream")
        self.end_headers()
        try:
            for ev in sse(model, n):
                self.wfile.write(ev)
                self.wfile.flush()
                if delay and b"text_delta" in ev:
                    time.sleep(delay)
        except OSError:
            pass  # the client went away

    def _json(self, obj: dict):
        data = json.dumps(obj).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class FakeUpstream:
    """Start with `FakeUpstream()`; the server runs on a daemon thread until `close()`."""

    def __init__(self) -> None:
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    up = FakeUpstream()
    print(up.url, flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        up.close()
