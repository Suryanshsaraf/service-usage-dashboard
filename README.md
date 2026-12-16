# Pulse · service operations

A compact operations dashboard for 30 days of service usage. It runs on Python's standard library; no packages to install.

## Run

```sh
./run.sh
```

Open http://localhost:8000. API: `GET /api/usage`, with optional `service`, `start` and `end` query parameters.

## Data handling

- Service names are trimmed and lowercased (`Payments-API` becomes `payments-api`).
- Exact duplicate records are removed.
- Missing p95 values remain visible as `—` and are excluded from the latency average.
- Negative cost remains visible in the table with a flag and is excluded from tracked spend until verified as a credit.

The overview shows spend, error rate, average available daily p95, daily spend and a recent error-rate signal. Filters apply to the summary, chart, signal and table; search narrows table rows.

## One tradeoff

This treats any negative cost as a questionable record rather than a legitimate credit. If the source system confirms credits are valid, they should be included in net spend and labeled accordingly.
