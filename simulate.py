"""Generate sample HTTP occupancy updates without ESP32 hardware."""
import argparse
import random
import time
import urllib.error
import urllib.request
import json


def main():
    parser = argparse.ArgumentParser(description="Simulate SmartPark sensor updates")
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="FastAPI base URL")
    parser.add_argument("--interval", type=float, default=2, help="Seconds between updates")
    parser.add_argument("--count", type=int, default=15, help="Number of updates")
    args = parser.parse_args()
    if args.interval < 0 or args.count < 1:
        parser.error("--interval must be >= 0 and --count must be >= 1")

    for index in range(args.count):
        space_id = random.randint(1, 3)
        occupied = random.choice([False, True])
        payload = json.dumps({"is_occupied": occupied}).encode("utf-8")
        request = urllib.request.Request(
            f"{args.url.rstrip('/')}/spaces/{space_id}/occupancy",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                result = json.load(response)
            print(f"[{index + 1}/{args.count}] Space {space_id}: "
                  f"{'occupied' if occupied else 'available'}; "
                  f"changed={result['changed']}")
        except (urllib.error.URLError, TimeoutError) as exc:
            print(f"Request failed: {exc}. Is the API running?")
            raise SystemExit(1) from exc
        if index + 1 < args.count:
            time.sleep(args.interval)


if __name__ == "__main__":
    main()
