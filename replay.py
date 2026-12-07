"""Compare incident timelines using matching proxy and application requests."""

import argparse
import json
from collections import Counter
from datetime import datetime, timedelta
from itertools import combinations
from pathlib import Path
from statistics import median

DEMO = Path(__file__).parent / "demo"


def load_events(path, source):
    events = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            timestamp = datetime.fromisoformat(row["timestamp"])
            if timestamp.utcoffset() is None:
                raise ValueError("timestamp must include a timezone")
            events.append({
                **row, "time": timestamp, "source": source,
                "evidence": f"{path.name}:{number}", "raw": line,
            })
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError(f"{path.name}:{number}: {error}") from error
    return events


def unique_requests(events):
    counts = Counter(event["request_id"] for event in events if event.get("request_id"))
    return {event["request_id"]: event for event in events
            if counts[event.get("request_id")] == 1}


def estimate_offset(proxy, app):
    proxy_requests = unique_requests(proxy)
    app_requests = unique_requests(app)
    return {
        request: (app_requests[request]["time"] - proxy_requests[request]["time"]).total_seconds()
        for request in sorted(proxy_requests.keys() & app_requests.keys())
    }


def wrong_pairs(events, time_key):
    expected = sorted(events, key=lambda event: event["known_order"])
    return sum(first[time_key] >= second[time_key]
               for first, second in combinations(expected, 2))


def align_events(proxy, app):
    events = proxy + app
    matches = estimate_offset(proxy, app)
    if len(matches) < 3:
        return events, matches, None, None

    offset = median(matches.values())
    spread = max(abs(difference - offset) for difference in matches.values())
    for event in events:
        shift = offset if event["source"] == "app" else 0
        event["adjusted"] = event["time"] - timedelta(seconds=shift)
    return events, matches, offset, spread


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proxy", type=Path, default=DEMO / "proxy.jsonl")
    parser.add_argument("--app", type=Path, default=DEMO / "app.jsonl")
    parser.add_argument("--evidence", action="store_true", help="Show the original log lines")
    args = parser.parse_args()

    try:
        proxy = load_events(args.proxy, "proxy")
        app = load_events(args.app, "app")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")

    events, matches, offset, spread = align_events(proxy, app)
    print("Matched request IDs:", len(matches))
    for request, difference in matches.items():
        print(f"  {request}: app minus proxy = {difference:+g}s")
    if offset is None:
        print("Alignment uncertain: at least three unique shared requests are required.")
        return

    print(f"Estimated app offset: {offset:+g}s relative to proxy")
    print(f"Largest observed deviation from estimate: {spread:g}s")

    for label, key in (("Original timeline", "time"), ("Adjusted timeline", "adjusted")):
        print(f"\n{label}")
        for event in sorted(events, key=lambda event: event[key]):
            print(f"  {event[key].isoformat()} | {event['event']} [{event['evidence']}]")
            if args.evidence:
                print(f"    {event['raw']}")

    incident = [event for event in events if "known_order" in event]
    for first in incident:
        for second in incident:
            if (first["source"] == "proxy" and second["source"] == "app"
                    and abs((first["adjusted"] - second["adjusted"]).total_seconds()) <= spread):
                print(f"Order uncertain within observed spread: {first['event']} / {second['event']}")
    if len(incident) > 1:
        print(f"\nIncorrect or tied event pairs: {wrong_pairs(incident, 'time')} before, "
              f"{wrong_pairs(incident, 'adjusted')} after")


if __name__ == "__main__":
    main()

