#!/usr/bin/env python3
"""Tiny standard-library API and dashboard server."""
from collections import defaultdict
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent
with (ROOT / "service-usage.json").open() as f:
    RAW = json.load(f)

def clean_rows():
    rows, seen = [], set()
    for source in RAW:
        row = dict(source)
        row["service"] = row["service"].strip().lower()
        key = (row["date"], row["service"], row["region"], row["requests"], row["errors"], row["p95_ms"], row["cost_usd"])
        if key in seen:
            continue
        seen.add(key)
        row["cost_flag"] = row["cost_usd"] < 0
        rows.append(row)
    return rows

ROWS = clean_rows()

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def send_json(self, payload):
        body = json.dumps(payload).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/usage":
            if parsed.path == "/":
                self.path = "/index.html"
            return super().do_GET()
        params = parse_qs(parsed.query)
        rows = ROWS
        service = params.get("service", ["all"])[0].lower()
        start, end = params.get("start", [""])[0], params.get("end", [""])[0]
        if service != "all": rows = [r for r in rows if r["service"] == service]
        if start: rows = [r for r in rows if r["date"] >= start]
        if end: rows = [r for r in rows if r["date"] <= end]
        requests = sum(r["requests"] for r in rows)
        errors = sum(r["errors"] for r in rows)
        costs = [r["cost_usd"] for r in rows if not r["cost_flag"]]
        latencies = [r["p95_ms"] for r in rows if r["p95_ms"] is not None]
        daily = defaultdict(lambda: {"requests": 0, "errors": 0, "cost": 0})
        for r in rows:
            daily[r["date"]]["requests"] += r["requests"]
            daily[r["date"]]["errors"] += r["errors"]
            if not r["cost_flag"]: daily[r["date"]]["cost"] += r["cost_usd"]
        self.send_json({"rows": rows, "services": sorted({r["service"] for r in ROWS}),
            "summary": {"spend": round(sum(costs), 2), "error_rate": errors / requests * 100 if requests else 0,
                        "avg_p95": round(sum(latencies) / len(latencies)) if latencies else None,
                        "requests": requests, "errors": errors, "records": len(rows)},
            "daily": [{"date": k, **v} for k, v in sorted(daily.items())],
            "quality": {"input_rows": len(RAW), "clean_rows": len(ROWS),
                        "duplicates_removed": len(RAW)-len(ROWS),
                        "missing_latency": sum(r["p95_ms"] is None for r in ROWS),
                        "negative_costs": sum(r["cost_flag"] for r in ROWS)}})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Dashboard ready on port {port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
