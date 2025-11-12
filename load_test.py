import argparse
import json
import statistics
import time
import urllib.error
import urllib.request
from typing import List, Tuple

DEFAULT_API_URL = "http://localhost:8000/candidate-sync"
DEFAULT_EMAIL = "sivabuddi41@gmail.com"
DEFAULT_REQUESTS = 20

def call_api(api_url: str, email: str) -> Tuple[int, str]:
    payload = json.dumps({"email": email}).encode("utf-8")
    req = urllib.request.Request(
        api_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as response:
        body = response.read().decode("utf-8")
        return response.status, body

def run_test(api_url: str, email: str, requests_count: int, pause: float) -> None:
    durations: List[float] = []
    successes = 0
    rate_limited = 0
    other_errors = 0

    for i in range(requests_count):
        start = time.perf_counter()
        try:
            status, body = call_api(api_url, email)
            successes += 1
            duration = time.perf_counter() - start
            print(f"Request {i+1:02d}: {duration:.4f}s status={status}")
        except urllib.error.HTTPError as exc:
            duration = time.perf_counter() - start
            body = exc.read().decode("utf-8")
            status = exc.code
            if status == 429:
                rate_limited += 1
                print(f"Request {i+1:02d}: {duration:.4f}s status=429 rate-limited -> {body}")
            else:
                other_errors += 1
                print(f"Request {i+1:02d}: {duration:.4f}s status={status} error -> {body}")
        except Exception as exc:  # pragma: no cover - diagnostic
            duration = time.perf_counter() - start
            other_errors += 1
            print(f"Request {i+1:02d}: {duration:.4f}s unexpected error -> {exc}")
        finally:
            durations.append(time.perf_counter() - start)
            if pause:
                time.sleep(pause)

    print("\nSummary:")
    print(f"  Requests attempted: {requests_count}")
    print(f"  Successful (HTTP 200): {successes}")
    print(f"  Rate limited (HTTP 429): {rate_limited}")
    print(f"  Other errors: {other_errors}")
    print(f"  Min time: {min(durations):.4f}s")
    print(f"  Max time: {max(durations):.4f}s")
    print(f"  Mean time: {statistics.mean(durations):.4f}s")
    print(f"  Median time: {statistics.median(durations):.4f}s")

    if len(durations) > 1:
        print(f"  First request: {durations[0]:.4f}s")
        print(f"  Average of rest: {statistics.mean(durations[1:]):.4f}s")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load test the candidate sync endpoint.")
    parser.add_argument("--url", default=DEFAULT_API_URL, help="Candidate sync endpoint URL.")
    parser.add_argument("--email", default=DEFAULT_EMAIL, help="Email to use in the requests.")
    parser.add_argument("--requests", type=int, default=DEFAULT_REQUESTS, help="Number of requests to send.")
    parser.add_argument("--pause", type=float, default=0.0, help="Seconds to sleep between requests.")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    run_test(args.url, args.email, args.requests, args.pause)