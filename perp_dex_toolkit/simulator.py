"""Compare four execution modes at constant collateral and 20 round trips per day."""

import csv
import sys
import time
from decimal import Decimal
from urllib.request import Request

from . import imperial_legatus
from ._common import DataError, fetch_json, positive, print_json

URL = "https://sypherscore.com/perp-dex-deposit-simulator"
QFEX_URL = "https://sypherscore.com/static/qfex_public.json"
FALLBACK_CPM = Decimal(22)


def _us500():
    """Match the web calculator's seven-day freshness check when t is present."""
    try:
        data = fetch_json(Request(QFEX_URL, headers={"Accept": "application/json"}))
        if data.get("days", 7) != 7:
            raise ValueError("unexpected CPM window")
        if data.get("t") is not None and abs(int(time.time()) - positive(data["t"])) > 7 * 86400:
            raise ValueError("stale snapshot")
        for market in data["markets"]:
            if isinstance(market, dict) and market.get("sym") == "US500":
                return positive(market["cpm"]), "live"
    except (DataError, KeyError, TypeError, AttributeError, ValueError):
        pass
    return FALLBACK_CPM, "fallback"


def simulate(deposit, leverage=10, days=30, *, offline=False):
    """Estimate USD turnover for each alternative. Costs cover only the named component."""
    deposit, leverage = positive(deposit), positive(leverage)
    if not 50 <= deposit <= 100_000:
        raise ValueError("deposit must be between 50 and 100000 USD")
    if type(days) is not int or days <= 0:
        raise ValueError("days must be a positive integer")
    oi = deposit * leverage / 4
    daily = oi * 2 * 20
    volume = daily * days
    imp = imperial_legatus.calculate(daily, oi, leverage)
    cpm, source = (FALLBACK_CPM, "offline") if offline else _us500()
    tier = f"L{imp['tier']} (+{imp['boost']}x)" if imp["tier"] else "below L1"
    streak = days if imp["maelstrom"] else 0
    return {
        "url": URL, "deposit_usd": deposit, "leverage": leverage, "days": days,
        "avg_oi_usd": oi, "daily_volume_usd": daily, "volume_usd": volume,
        "modes": [
            {
                "mode": "QFEX US500", "component": "Execution", "cpm": cpm,
                "source": source, "cost_usd": volume * cpm / 1_000_000, "rebate_pct": 30,
                "note": f"7d CPM ${cpm:,.2f} ({source}). 30% referral rebate on eligible fees only. "
                        "Weekly Reward Pool excluded.",
            },
            {
                "mode": "Imperial Solana", "component": "Fees", "cpm": 100,
                "cost_usd": imp["fee_usd"] * days, "held_daily_usd": imp["held_volume"],
                "tier": imp["tier"], "boost": imp["boost"], "maelstrom_days": streak,
                "note": f"Single-account correlated hedge, 1 bp. Legatus {tier} on "
                        f"${imp['held_volume']:,.2f}/day. Maelstrom {streak}/{days} days at $25,000+.",
            },
            {
                "mode": "Ondo Perps LUMEN", "component": None, "cost_usd": None,
                "per_market_usd": volume / 3,
                "note": f"24/7, three equal markets at ${volume / 3:,.2f} each. Only eligible fills count.",
            },
            {
                "mode": "Vesper AXIS / PopDEX", "component": None, "cost_usd": None,
                "per_leg_usd": volume / 2, "cup_max_usd": volume,
                "note": f"AXIS HIP-3 and Lighter RH at ${volume / 2:,.2f} per leg. "
                        f"PopDEX Cup up to ${volume:,.2f} if all fills are taker.",
            },
        ],
    }


def print_result(result, fmt):
    """Write one complete report to stdout, keeping missing cost estimates empty."""
    modes = result["modes"]
    if fmt == "json":
        return print_json(result)
    if fmt == "csv":
        shared = {k: v for k, v in result.items() if k != "modes"}
        fields = dict.fromkeys(k for row in modes for k in row)
        writer = csv.DictWriter(sys.stdout, [*shared, *fields], lineterminator="\n")
        writer.writeheader()
        writer.writerows({**shared, **row} for row in modes)
        return

    print(f"Deposit ${result['deposit_usd']:,.2f} | {result['leverage']}x | {result['days']} days")
    print(f"Average OI ${result['avg_oi_usd']:,.2f} | Daily volume ${result['daily_volume_usd']:,.2f} "
          f"| Total volume ${result['volume_usd']:,.2f}\n")
    header = ("Mode", "Component", "USD/1M", "Cost USD")
    rows = [(r["mode"], r["component"] or "n/a", f"{r['cpm']:,.2f}" if "cpm" in r else "n/a",
             f"{r['cost_usd']:,.2f}" if r["cost_usd"] is not None else "n/a") for r in modes]
    if fmt == "markdown":
        print("| " + " | ".join(header) + " | Details |")
        print("| --- | --- | ---: | ---: | --- |")
        for row, mode in zip(rows, modes):
            print("| " + " | ".join(row) + " | " + mode["note"] + " |")
    else:
        for row in [header, *rows]:
            print("{:<21} {:<10} {:>10} {:>14}".format(*row))
        print()
        for mode in modes:
            print(f"{mode['mode']}: {mode['note']}")
    print("\n" + result["url"])
