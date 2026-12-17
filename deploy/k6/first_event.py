"""Time /v1/ask/stream: first `progress` event and the final `result` (Phase 08 DoD 3).

Usage: uv run python deploy/k6/first_event.py [BASE_URL] [N]
       (default http://127.0.0.1:8088/api, 20 questions, one at a time)
Prints p50/p95 of time-to-first-progress and time-to-result in ms, plus the answer modes. The
questions are generic and invented; each gets a suffix so the answer cache does not serve it.
"""

import json
import statistics
import sys
import time

import httpx

QUESTIONS = [
    ("How much is the old age pension each month?", "en"),
    ("முதியோர் ஓய்வூதியத்திற்கு எப்படி விண்ணப்பிப்பது?", "ta"),
    ("Which documents are needed for the widow pension?", "en"),
    ("pudhumai penn scheme la evlo panam kidaikkum?", "en"),
]


def pct(values: list[float], q: float) -> float:
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, max(0, round(q * len(ordered) + 0.5) - 1))]


def main() -> None:
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8088/api"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    first: list[float] = []
    total: list[float] = []
    modes: dict[str, int] = {}
    with httpx.Client(timeout=60) as client:
        for i in range(n):
            text, lang = QUESTIONS[i % len(QUESTIONS)]
            body = {"question": f"{text} ({time.time_ns() % 100000})", "lang": lang}
            start = time.perf_counter()
            seen_first = None
            event = ""
            with client.stream("POST", f"{base}/v1/ask/stream", json=body) as r:
                r.raise_for_status()
                for line in r.iter_lines():
                    if line.startswith("event:"):
                        event = line.split(":", 1)[1].strip()
                        if event == "progress" and seen_first is None:
                            seen_first = time.perf_counter() - start
                    elif line.startswith("data:") and event in ("result", "error"):
                        data = json.loads(line.split(":", 1)[1])
                        mode = "error" if event == "error" else str(data.get("mode"))
                        modes[mode] = modes.get(mode, 0) + 1
                        break
            total.append((time.perf_counter() - start) * 1000)
            if seen_first is not None:
                first.append(seen_first * 1000)
    for name, values in (("first progress", first), ("result", total)):
        sys.stdout.write(
            f"{name}: N={len(values)} p50={statistics.median(values):.0f} ms "
            f"p95={pct(values, 0.95):.0f} ms max={max(values):.0f} ms\n"
        )
    sys.stdout.write(f"modes: {modes}\n")


if __name__ == "__main__":
    main()
