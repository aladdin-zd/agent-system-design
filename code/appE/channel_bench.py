"""Model-channel benchmark for Appendix E, Table E-4.

    python channel_bench.py                        # direct column: the SDK's own transport to the fake upstream
    python channel_bench.py --transport mod:Class --transport-arg NAME
                                                   # your transport, e.g. an httpx transport over a named pipe

The direct run needs only `anthropic`, `httpx` and this folder. For the pipe column of Table E-4, pass the
`httpx.BaseTransport` class that carries requests to your broker (Chapters 6 and 26) and run this script
inside the sandbox; the broker must forward to the URL printed by `fake_upstream.py`.

Output: one JSON object with the same measures as Table E-4. Times are milliseconds.
"""
from __future__ import annotations

import argparse
import importlib
import json
import threading
import time

import anthropic
import httpx

from fake_upstream import FakeUpstream

MSG = [{"role": "user", "content": "Add the two columns and report the total."}]


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return round(xs[min(len(xs) - 1, int(p * len(xs)))], 2)


def make_client_factory(args, upstream_url: str | None):
    if args.transport:
        module, cls = args.transport.split(":")
        transport_cls = getattr(importlib.import_module(module), cls)
        return lambda: anthropic.Anthropic(api_key="broker-injected", max_retries=0,
                                           http_client=httpx.Client(transport=transport_cls(args.transport_arg)))
    # trust_env=False: no proxy lookup, as with a pipe transport
    return lambda: anthropic.Anthropic(api_key="bench", base_url=upstream_url, max_retries=0,
                                       http_client=httpx.Client(trust_env=False))


def stream_once(c: anthropic.Anthropic, model: str) -> float:
    t0 = time.perf_counter()
    with c.messages.stream(model=model, max_tokens=1024, messages=MSG) as s:
        for _ in s:
            pass
    return (time.perf_counter() - t0) * 1000


def latency(c: anthropic.Anthropic, streams: int) -> dict:
    """Per token: upstream send time -> SDK event time, both on the same high-resolution clock."""
    for _ in range(3):
        stream_once(c, "bench-stream-short")  # warm the client and the SDK
    token_lat, gaps, first_event = [], [], []
    for _ in range(streams):
        t0 = time.perf_counter_ns()
        fe = last = None
        with c.messages.stream(model="bench-stamp", max_tokens=1024, messages=MSG) as s:
            for ev in s:
                now = time.perf_counter_ns()
                if fe is None:
                    fe = now
                if ev.type == "content_block_delta" and ev.delta.type == "text_delta":
                    token_lat.append((now - int(ev.delta.text)) / 1e6)
                    if last is not None:
                        gaps.append((now - last) / 1e6)
                    last = now
        first_event.append((fe - t0) / 1e6)
    roundtrip = []
    for _ in range(streams):
        t = time.perf_counter_ns()
        c.messages.create(model="bench-plain", max_tokens=8, messages=MSG)
        roundtrip.append((time.perf_counter_ns() - t) / 1e6)
    return {"tokens": len(token_lat),
            "token_latency_p50": pct(token_lat, .5), "token_latency_p95": pct(token_lat, .95),
            "token_latency_max": round(max(token_lat), 2), "gap_p50": pct(gaps, .5),
            "first_event_p50_warm": pct(first_event, .5),
            "nonstream_p50_warm": pct(roundtrip, .5), "nonstream_p95_warm": pct(roundtrip, .95)}


def throughput(c: anthropic.Anthropic) -> dict:
    runs = []
    for _ in range(3):
        t, n = time.perf_counter(), 0
        with c.messages.stream(model="bench-burst", max_tokens=8192, messages=MSG) as s:
            for ev in s:
                if ev.type == "content_block_delta" and ev.delta.type == "text_delta":
                    n += 1
        runs.append((n, time.perf_counter() - t))
    n, best = min(runs, key=lambda r: r[1])
    return {"burst_deltas": n, "burst_deltas_per_s_best_of_3": round(n / best)}


def parallel(factory, n: int = 8) -> dict:
    errors: list[str] = []

    def one():
        try:
            stream_once(factory(), "bench-stream-short")
        except Exception as e:  # noqa: BLE001  (a failure is a result here)
            errors.append(f"{type(e).__name__}: {e}")
    threads = [threading.Thread(target=one) for _ in range(n)]
    t = time.perf_counter()
    for th in threads:
        th.start()
    for th in threads:
        th.join()
    return {f"parallel_{n}_streams_wall": round((time.perf_counter() - t) * 1000), "parallel_errors": errors}


def big_body(c: anthropic.Anthropic, mib: int = 5) -> dict:
    body = "x" * (mib * 1024 * 1024)
    t = time.perf_counter()
    m = c.messages.create(model="bench-big", max_tokens=16, messages=[{"role": "user", "content": body}])
    ms = round((time.perf_counter() - t) * 1000)
    assert int(m.content[0].text) == len(body), "the upstream did not receive the whole body"
    return {f"request_{mib}_mib": ms}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--transport", help="module:Class of an httpx.BaseTransport to test instead of the direct path")
    ap.add_argument("--transport-arg", default="", help="the single argument passed to that class, e.g. a pipe name")
    ap.add_argument("--streams", type=int, default=20, help="streams in the latency sample (Table E-4: 20)")
    args = ap.parse_args()
    upstream = None if args.transport else FakeUpstream()
    try:
        factory = make_client_factory(args, upstream.url if upstream else None)
        c = factory()
        result = {"mode": "transport" if args.transport else "direct"}
        result |= latency(c, args.streams)
        result |= throughput(c)
        result |= parallel(factory)
        result |= big_body(c)
        print(json.dumps(result, indent=2))
    finally:
        if upstream:
            upstream.close()


if __name__ == "__main__":
    main()
