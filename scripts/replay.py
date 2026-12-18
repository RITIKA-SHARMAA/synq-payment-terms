"""Replay Synq's events.jsonl fixture against POST /events.

Each fixture line wraps a feed label and one event:

    {"feed": "alder_feed", "event": {...}}

Only the inner "event" object is sent, using the API key of that feed taken
from the environment (exported variables win over values in .env):

    alder_feed -> ALDER_FEED_KEY
    birch_feed -> BIRCH_FEED_KEY

Lines are sent one at a time, in file order. Expected HTTP errors, such as the
intentional 409 on the last Alder event, are printed and the replay continues.
API keys and response bodies are never printed.

Usage:
    python scripts/replay.py
    python scripts/replay.py --base-url http://localhost:8000 --file fixtures/events.jsonl

Exit codes: 0 replay finished, 1 some requests could not reach the service,
2 configuration problem (missing fixture or missing key variable).
"""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

FEED_KEY_ENV = {
    "alder_feed": "ALDER_FEED_KEY",
    "birch_feed": "BIRCH_FEED_KEY",
}


def parse_args():
    parser = argparse.ArgumentParser(
        description="Replay events.jsonl against POST /events, one line per request."
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("SYNQ_BASE_URL", "http://localhost:8000"),
        help="Service base URL (default: $SYNQ_BASE_URL or http://localhost:8000)",
    )
    parser.add_argument(
        "--file",
        default=str(ROOT / "fixtures" / "events.jsonl"),
        help="Path to the JSONL fixture (default: fixtures/events.jsonl)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="Per-request timeout in seconds (default: 10)",
    )
    return parser.parse_args()


def read_fixture(path):
    """Return (line_number, feed, event, problem) for every non-blank line, in file order.

    problem is None for a usable line, otherwise the reason the line is skipped.
    """
    records = []
    with open(path, encoding="utf-8") as handle:
        for number, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError:
                records.append((number, None, None, "line is not valid JSON"))
                continue
            if not isinstance(record, dict) or "feed" not in record or "event" not in record:
                records.append((number, None, None, "line has no 'feed' and 'event' fields"))
                continue
            records.append((number, record["feed"], record["event"], None))
    return records


def result_label(response):
    """Machine-readable result of one request, without echoing event content."""
    try:
        body = response.json()
    except ValueError:
        return "non_json_response"
    if isinstance(body, dict):
        if isinstance(body.get("status"), str):
            return body["status"]
        detail = body.get("detail")
        if isinstance(detail, dict) and isinstance(detail.get("error"), str):
            return detail["error"]
        if isinstance(detail, list):
            # Validation errors can include the submitted values, so only label them.
            return "invalid_event"
        if isinstance(detail, str):
            return detail
    return "unexpected_response"


def main():
    args = parse_args()
    load_dotenv(ROOT / ".env")  # does not override variables that are already exported

    path = Path(args.file)
    if not path.is_file():
        print(f"Fixture not found: {path}", file=sys.stderr)
        return 2

    records = read_fixture(path)
    usable = [r for r in records if r[3] is None]
    skipped = len(records) - len(usable)

    keys, missing = {}, []
    feeds_used = {feed for _, feed, _, _ in usable if isinstance(feed, str)}
    for feed in sorted(feeds_used):
        env_name = FEED_KEY_ENV.get(feed)
        if env_name is None:
            continue  # unknown labels are reported on their own lines
        value = os.getenv(env_name)
        if value:
            keys[feed] = value
        else:
            missing.append(env_name)
    if missing:
        print("Missing environment variable(s): " + ", ".join(missing), file=sys.stderr)
        return 2

    url = args.base_url.rstrip("/") + "/events"
    http_codes, results = Counter(), Counter()
    request_errors = 0

    print(f"Replaying {len(usable)} event(s) from {path} to {url}")

    with httpx.Client(timeout=args.timeout) as client:
        for number, feed, event, problem in records:
            if problem is not None:
                print(f"line {number:>4}  SKIPPED  {problem}")
                continue

            event_id = event.get("event_id", "?") if isinstance(event, dict) else "?"
            prefix = f"line {number:>4}  {str(feed):<11} {str(event_id):<16}"

            key = keys.get(feed) if isinstance(feed, str) else None
            if key is None:
                results["skipped_unknown_feed"] += 1
                print(f"{prefix} SKIPPED  unknown feed label")
                continue

            try:
                response = client.post(url, json=event, headers={"X-API-Key": key})
            except httpx.HTTPError as error:
                request_errors += 1
                print(f"{prefix} ERROR    {type(error).__name__}")
                continue

            label = result_label(response)
            http_codes[response.status_code] += 1
            results[label] += 1
            print(f"{prefix} HTTP {response.status_code}  {label}")

    def joined(counter):
        return ", ".join(f"{name}={count}" for name, count in sorted(counter.items())) or "none"

    print()
    print("Summary")
    print(f"  requests sent : {sum(http_codes.values())}")
    print(f"  HTTP status   : {joined(http_codes)}")
    print(f"  results       : {joined(results)}")
    if skipped:
        print(f"  skipped lines : {skipped}")
    if request_errors:
        print(f"  request errors: {request_errors} (is the service running at {args.base_url}?)")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
