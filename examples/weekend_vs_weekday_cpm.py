"""Print volume-weighted QFEX bucket comparisons and optionally save Markdown."""

import argparse
import json
import urllib.request
from decimal import Decimal, InvalidOperation
from http.client import HTTPException
from pathlib import Path

BENCHMARK_URL = "https://sypherscore.com/data/qfex-benchmark-dec2026.json"
SNAPSHOT = Path(__file__).with_name("qfex-benchmark-dec2026.json")


def load(live=False):
    if not live and SNAPSHOT.is_file():
        return json.loads(SNAPSHOT.read_text(encoding="utf-8"), parse_float=Decimal)
    request = urllib.request.Request(BENCHMARK_URL, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.load(response, parse_float=Decimal)


def weighted_cpm(buckets, prefix):
    """Pool only matching intervals, preserving signed execution costs."""
    cost = volume = Decimal(0)
    for name, bucket in buckets.items():
        if name.startswith(prefix):
            weight = Decimal(str(bucket["vol_m"]))
            cpm = Decimal(str(bucket["cpm"]))
            if not weight.is_finite() or weight < 0 or not cpm.is_finite():
                raise ValueError("invalid volume or CPM")
            cost += cpm * weight
            volume += weight
    return cost / volume if volume else None


def report(data):
    lines = [
        "# QFEX execution cost by period",
        "",
        f"[December 2026 benchmark]({BENCHMARK_URL}) | "
        f"{data['total_rounds']:,} rounds | ${data['total_volume_usd']:,.2f} across all markets",
        "",
        "USD per $1M traded. Delta = weekend minus weekday. Negative means cheaper on weekends.",
        "",
        "| Market | Weekday | Weekend | Delta |",
        "| --- | ---: | ---: | ---: |",
    ]
    for symbol in data["markets_10d"]:
        buckets = data["by_period"].get(symbol, {})
        day = weighted_cpm(buckets, "wkday_")
        end = weighted_cpm(buckets, "wknd_")
        delta = "n/a" if day is None or end is None else f"{end - day:+.2f}"
        weekday = "n/a" if day is None else f"{day:.2f}"
        weekend = "n/a" if end is None else f"{end:.2f}"
        lines.append(f"| {symbol} | {weekday} | {weekend} | {delta} |")
    lines.extend(["", "Each mean uses published volume weights. Missing or zero total weight gives n/a.",
                  "Buckets cover selected intervals. Deltas use unrounded means."])
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="download the public benchmark again")
    parser.add_argument("--output", type=Path, help="also save the table to this Markdown file")
    args = parser.parse_args(argv)
    try:
        table = report(load(args.live))
        if args.output:
            args.output.write_text(table, encoding="utf-8")
    except (OSError, HTTPException, InvalidOperation, KeyError, TypeError, ValueError, AttributeError) as exc:
        parser.exit(1, f"Benchmark unavailable: {exc}\n")
    print(table, end="")


if __name__ == "__main__":
    main()
