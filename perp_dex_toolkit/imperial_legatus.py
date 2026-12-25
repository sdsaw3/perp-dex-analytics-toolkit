"""Estimate Imperial Legatus tiers and Maelstrom qualification offline."""

import argparse
from bisect import bisect_right
from decimal import ROUND_CEILING, Decimal

from ._common import nonnegative, positive, print_json

THRESHOLDS = (250_000, 500_000, 1_000_000, 2_000_000, 3_000_000, 5_000_000, 7_500_000, 10_000_000)
BOOSTS = tuple(map(Decimal, ("0", "0.25", "0.5", "1", "2", "3", "5", "7.5", "10")))
OI_FACTOR = Decimal("35.7")
PAUSE_BUFFER = Decimal("1.27")
MAELSTROM = 25_000


def calculate(volume, oi, leverage=24):
    """Use total fill volume and 24h average account OI, both in USD."""
    volume, oi, leverage = nonnegative(volume), nonnegative(oi), positive(leverage)
    held = min(volume, oi * OI_FACTOR)
    tier = bisect_right(THRESHOLDS, held)
    return {
        "daily_volume": volume,
        "avg_oi": oi,
        "leverage": leverage,
        "held_volume": held,
        "tier": tier,
        "boost": BOOSTS[tier],
        "maelstrom": volume >= MAELSTROM,
        "fee_usd": volume / 10_000,
        "base_margin": oi / leverage,
        "order_size": oi * PAUSE_BUFFER,
    }


def plan(tier, leverage=24):
    """Round required OI up to cents so a plan meets its own threshold."""
    if tier not in range(1, 9):
        raise ValueError("tier must be between 1 and 8")
    goal = THRESHOLDS[tier - 1]
    oi = (goal / OI_FACTOR).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
    return calculate(goal, oi, leverage)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="imperial-legatus", description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--target-tier", type=int, choices=range(1, 9), help="plan a tier")
    mode.add_argument("--volume", type=nonnegative, help="daily traded USD, including closes")
    parser.add_argument("--oi", type=nonnegative, help="24h average open interest in USD")
    parser.add_argument("--leverage", type=positive, default=24, help="leverage multiple (default 24)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    if args.target_tier:
        if args.oi is not None:
            parser.error("--oi cannot be used with --target-tier")
        result = plan(args.target_tier, args.leverage)
    else:
        if args.oi is None:
            parser.error("--volume requires --oi")
        result = calculate(args.volume, args.oi, args.leverage)

    if args.json:
        print_json(result)
        return
    tier = f"L{result['tier']}" if result["tier"] else "none"
    print(f"Legatus {tier} (+{result['boost']}x) | Maelstrom {'yes' if result['maelstrom'] else 'no'}")
    print(f"Daily volume        ${result['daily_volume']:,.2f}")
    print(f"Held volume         ${result['held_volume']:,.2f}")
    print(f"Fees (1 bp)         ${result['fee_usd']:,.2f}")
    print(f"24h average OI      ${result['avg_oi']:,.2f}")
    print(f"Base margin         ${result['base_margin']:,.2f} at {result['leverage']}x")
    print(f"Order size (4h)     ${result['order_size']:,.2f}")


if __name__ == "__main__":
    main()
