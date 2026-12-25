"""Compare monthly execution costs and break-even point prices in USD."""

import argparse
from decimal import Decimal
from urllib.request import Request

from ._common import DataError, fetch_json, nonnegative, number, positive, print_json

BENCHMARK_URL = "https://sypherscore.com/data/qfex-benchmark-dec2026.json"


def calculate(volume_m, cpm, saas_monthly=149, points_per_m=1000):
    """Hold execution CPM and points per million constant across both plans."""
    volume_m, cpm = positive(volume_m), nonnegative(cpm)
    points_per_m, saas_monthly = positive(points_per_m), nonnegative(saas_monthly)
    points = volume_m * points_per_m

    def scenario(subscription):
        cost = volume_m * cpm + subscription
        return {
            "cost_usd": cost,
            "effective_cpm": cost / volume_m,
            "break_even_usd": cost / points,
        }

    return {
        "volume_m": volume_m,
        "points_per_m": points_per_m,
        "points": points,
        "non_custodial": scenario(0),
        "saas": scenario(saas_monthly),
        "savings_usd": saas_monthly,
    }


def weighted_cpm(periods, prefix):
    """Pool published buckets by volume. Zero reported weight gives no estimate."""
    cost = volume = Decimal(0)
    for name, bucket in periods.items():
        if name.startswith(prefix):
            weight = nonnegative(bucket["vol_m"])
            volume += weight
            cost += weight * number(bucket["cpm"])
    return cost / volume if volume else None


def load_benchmark(market):
    data = fetch_json(Request(BENCHMARK_URL, headers={"Accept": "application/json"}))
    try:
        markets = data["markets_10d"]
        if market not in markets:
            raise DataError("market absent from the QFEX benchmark")
        periods = data["by_period"][market]
        return {
            "market": market,
            "total_rounds": int(positive(data["total_rounds"])),
            "total_volume_usd": positive(data["total_volume_usd"]),
            "cpm_10d": nonnegative(markets[market]["cpm"]),
            "weekend_cpm": weighted_cpm(periods, "wknd_"),
            "weekday_cpm": weighted_cpm(periods, "wkday_"),
        }
    except (KeyError, ValueError, TypeError, AttributeError):
        raise DataError("invalid QFEX benchmark data") from None


def main(argv=None):
    parser = argparse.ArgumentParser(prog="perp-cpm-calc", description=__doc__)
    parser.add_argument("--volume-m", type=positive, default=1, help="monthly USD millions (default 1)")
    parser.add_argument("--cpm", type=nonnegative, help="USD per $1M, overrides the benchmark")
    parser.add_argument("--saas-monthly", type=nonnegative, default=149, help="fixed USD fee (default 149)")
    parser.add_argument("--points-per-m", type=positive, default=1000, help="points per $1M (default 1000)")
    parser.add_argument("--live", action="store_true", help="fetch the Dec 2026 QFEX benchmark")
    parser.add_argument("--market", type=str.upper, help="benchmark symbol (default US500-USD)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    if args.market and not args.live:
        parser.error("--market requires --live")
    if args.cpm is None and not args.live:
        parser.error("provide --cpm or --live")
    try:
        benchmark = load_benchmark(args.market or "US500-USD") if args.live else None
    except DataError as exc:
        parser.exit(1, f"QFEX: {exc}\n")
    cpm = args.cpm if args.cpm is not None else benchmark["cpm_10d"]
    result = calculate(args.volume_m, cpm, args.saas_monthly, args.points_per_m)
    if benchmark:
        result["benchmark"] = benchmark
    if args.json:
        print_json(result)
        return

    if benchmark:
        print(f"QFEX Dec 2026 | {benchmark['total_rounds']:,} rounds | "
              f"${benchmark['total_volume_usd']:,.2f} across all markets")
        print(f"{benchmark['market']} 10d CPM ${benchmark['cpm_10d']:.2f}")
        for label in ("weekend", "weekday"):
            value = benchmark[label + "_cpm"]
            print(f"{label.title()} CPM " + ("n/a" if value is None else f"${value:.2f}"))
    print(f"Monthly volume ${args.volume_m}M | {args.points_per_m} points/$1M | {result['points']} points")
    print("Plan                Cost USD   USD/1M   USD/point")
    for label, key in (("Non-custodial", "non_custodial"), ("SaaS", "saas")):
        row = result[key]
        print(f"{label:<18}{row['cost_usd']:>10.2f}{row['effective_cpm']:>9.2f}"
              f"{row['break_even_usd']:>12.6f}")
    print(f"Monthly savings ${result['savings_usd']:.2f}")


if __name__ == "__main__":
    main()
