"""Read-only perpetual DEX analytics."""

import argparse

from . import __version__, imperial_s1
from ._common import nonnegative, positive, print_json


def print_imperial_s1(r):
    print(f"Imperial Season 1 | Announcement {r['snapshot_date']}")
    print(f"Points lock {r['season_end']} with automatic rollover to Season 2. "
          f"Airdrop expected around {r['expected_airdrop']}.")
    print(f"Seasonal allocation {r['seasonal_supply_pct']}% of supply | "
          f"S1 {r['s1_supply_pct']}% | S2 {r['s2_supply_pct']}%")
    print(f"Snapshot: {r['minted_points']:,} of {r['points_cap']:,} minted, "
          f"{r['remaining_points']:,} remaining")
    print(f"Weekly emissions across all lanes fall 25% on {r['cut_date']} "
          f"from {r['weekly_emissions_before']:,} to {r['weekly_emissions_after']:,}.")
    print(f"Your assumed weekly points: {r['weekly_points_before']} before, "
          f"{r['weekly_points_after']} after, {r['weekly_points']} on {r['as_of']} UTC")
    print(f"Average OI ${r['avg_oi_usd']:,.2f} | Daily fills ${r['daily_volume_usd']:,.2f} | "
          f"Fees (1 bp) ${r['daily_fee_usd']:,.2f}")
    print(f"Legatus {r['legatus_tier']} (+{r['legatus_boost']}x) on "
          f"${r['effective_daily_volume_usd']:,.2f} | "
          f"Maelstrom {'yes' if r['maelstrom_eligible'] else 'no'}")
    floor = r["next_tier_oi_floor_usd"]
    if floor is not None:
        print(f"Next tier minimum average OI ${floor:,.2f}")
    print(f"FDV ${r['fdv_usd']:,.2f} implies ${r['point_value_usd']:,.2f} per point "
          f"and ${r['existing_points_value_usd']:,.2f} for {r['existing_points']} existing points.")
    print("\n             FDV    USD/point")
    for row in r["sensitivity"]:
        print(f"${row['fdv_usd']:>15,}    ${row['point_value_usd']:,.2f}")
    print(r["disclaimer"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="perp-dex-toolkit", description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    s1 = commands.add_parser("imperial-s1", help=imperial_s1.__doc__, description=imperial_s1.__doc__,
                             formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    s1.add_argument("--deposit", type=positive, default=1000, help="collateral in USD")
    s1.add_argument("--leverage", type=positive, default=10, help="leverage multiple")
    s1.add_argument("--daily-rounds", type=int, default=20, help="daily round trips, two fills each")
    s1.add_argument("--oi-share", type=positive, default=0.25, help="fraction held open, up to 1")
    s1.add_argument("--existing-points", type=nonnegative, default=0, help="S1 points already held")
    s1.add_argument("--weekly-points", type=nonnegative, default=0, help="assumed weekly points before Jan 3")
    s1.add_argument("--fdv", type=positive, default=250_000_000, help="assumed fully diluted valuation in USD")
    s1.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        result = imperial_s1.calculate(args.deposit, args.leverage, args.daily_rounds, args.oi_share,
                                       args.existing_points, args.weekly_points, args.fdv)
    except ValueError as exc:
        s1.error(str(exc))
    if args.json:
        print_json(result)
    else:
        print_imperial_s1(result)


if __name__ == "__main__":
    main()
