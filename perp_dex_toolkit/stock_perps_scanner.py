"""Rank stock, index and metal perpetuals by annualized DEX funding spread."""

import argparse
import re

from ._common import DataError, nonnegative, number, print_json
from .mcp_client import MCPClient

TOOL = "get_stock_perps_scanner"
CATEGORIES = {"all": "all", "stock": "stock", "index": "index", "metal": "commodity"}


def label(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9._ -]{1,30}", value):
        raise ValueError("invalid ticker or venue")
    return value


def optional_number(value):
    return None if value is None else number(value)


def parse_market(row):
    category = row["category"]
    if category not in ("stock", "index", "commodity", "metal"):
        raise ValueError("unexpected market category")
    venues = row["dex_venues_count"]
    if type(venues) is not int or venues < 0:
        raise ValueError("invalid venue count")
    return {
        "symbol": label(row["symbol"]),
        "category": "metal" if category == "commodity" else category,
        "venues": venues,
        "apr_pct": optional_number(row.get("max_dex_funding_spread_apr_pct")),
        "long": label(row["best_long"]["exchange"]) if row.get("best_long") else None,
        "short": label(row["best_short"]["exchange"]) if row.get("best_short") else None,
        "ondo_bps": optional_number((row.get("ondo_perps_live") or {}).get("bid_ask_spread_bps")),
        "qfex_cpm": optional_number((row.get("qfex_live_7d") or {}).get("live_7d_cpm_usd_per_1m")),
    }


def scan(category="all", min_apr=None, limit=23, symbol=None):
    # The server ranks by coverage. Fetch its full page before ranking by APR.
    arguments = {"category": CATEGORIES[category], "limit": 30}
    if symbol:
        arguments["symbol"] = symbol.upper()
    client = MCPClient()
    client.initialize()
    payload = client.call_tool(TOOL, arguments)
    if not isinstance(payload.get("markets"), list):
        raise DataError("missing markets array")
    try:
        rows = [parse_market(row) for row in payload["markets"]]
    except (ValueError, KeyError, TypeError, AttributeError):
        raise DataError("invalid market data") from None
    if symbol:
        # MCP also searches display names, e.g. GOLD matches XAU.
        rows = [r for r in rows if r["symbol"] == symbol.upper()]
    if min_apr is not None:
        rows = [r for r in rows if r["apr_pct"] is not None and r["apr_pct"] >= min_apr]
    rows.sort(key=lambda r: (r["apr_pct"] is None, -(r["apr_pct"] or 0), r["symbol"]))
    return rows[:limit]


def print_table(rows):
    if not rows:
        print("No matching markets.")
        return

    def fmt(value):
        return "-" if value is None else f"{value:.2f}"

    print("Symbol    Class     DEX    APR %   Ondo bp   QFEX $/M")
    print("--------  -------  ----  -------  --------  ---------")
    for row in rows:
        print(f"{row['symbol']:<8}  {row['category']:<7}  {row['venues']:>4}  "
              f"{fmt(row['apr_pct']):>7}  {fmt(row['ondo_bps']):>8}  {fmt(row['qfex_cpm']):>9}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="perp-stock-scanner", description=__doc__)
    parser.add_argument("--category", choices=CATEGORIES, default="all")
    parser.add_argument("--symbol", type=label, help="single ticker, e.g. SNDK")
    parser.add_argument("--min-apr", type=nonnegative, help="minimum spread in percentage points")
    parser.add_argument("--limit", type=int, default=23, help="maximum results, 1 to 30 (default 23)")
    parser.add_argument("--json", action="store_true", help="include best long and short venues in JSON")
    args = parser.parse_args(argv)
    if not 1 <= args.limit <= 30:
        parser.error("--limit must be between 1 and 30")
    try:
        rows = scan(args.category, args.min_apr, args.limit, args.symbol)
    except DataError as exc:
        parser.exit(1, f"MCP: {exc}\n")
    if args.json:
        print_json(rows)
    else:
        print_table(rows)


if __name__ == "__main__":
    main()
