[English](README.md) | [&#20013;&#25991;](README.zh-CN.md) | [&#54620;&#44397;&#50612;](README.ko.md) | [&#26085;&#26412;&#35486;](README.ja.md)

# perp-dex-analytics-toolkit

Compare perpetual DEX execution costs, scan funding spreads and estimate
Imperial rewards thresholds. **v0.3.0** runs on Python 3.9+ with the standard
library. MIT licensed. No wallet, account or order placement.

[Try the deposit simulator](https://sypherscore.com/perp-dex-deposit-simulator) |
[Explore 206,974 QFEX rounds](examples/qfex_206k_microstructure_study.ipynb) |
[Copy an MCP config](configs/README.md)

From a fresh clone, run this example without installation or network access.

```sh
python3 -m perp_dex_analytics simulate --deposit 500 --leverage 10 --days 30 --offline
```

With 25% of leveraged capital open on average and 20 round trips a day,
$500 at 10x generates $50,000 of daily turnover in the model. Over 30 days
the same $1.5M volume gives four independent scenarios.

| Mode | Result for 30 days |
| --- | --- |
| QFEX US500 | $33 execution cost at the offline $22/M reference |
| Imperial Solana | $150 in fees, below Legatus L1, 30 days above the Maelstrom threshold |
| Ondo Perps LUMEN | $500,000 per market across three 24/7 markets |
| Vesper AXIS / PopDEX | $750,000 per AXIS leg or up to $1.5M of PopDEX Cup taker volume |

| Command | Question | Network |
| --- | --- | --- |
| `perp-dex-analytics simulate` | What turnover and costs could my deposit support? | QFEX unless `--offline` |
| `perp-stock-scanner` | Which stock, index or metal has the widest funding spread? | Public MCP |
| `perp-dex-toolkit imperial-s1` | How does FDV affect the implied value of a Season 1 point? | Offline |
| `imperial-legatus` | Which daily tier does my average open interest support? | Offline |
| `perp-cpm-calc` | What point price covers execution and subscription costs? | Offline unless `--live` |

## Install

Use a virtual environment and pip 21.3 or later for editable installs.

```sh
git clone https://github.com/sdsaw3/perp-dex-analytics-toolkit.git
cd perp-dex-analytics-toolkit
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -e .
```

Use `--help` for options. The simulator accepts `--format json`. The
other commands accept `--json`. Errors go to stderr. Exit status 1 indicates
a data source failure and 2 indicates invalid arguments.

## Simulate a deposit

```sh
perp-dex-analytics simulate --deposit 500 --leverage 10 --days 30
perp-dex-analytics simulate --deposit 500 --offline --format json
perp-dex-analytics simulate --deposit 500 --offline --format markdown > comparison.md
perp-dex-analytics simulate --deposit 500 --offline --format csv > comparison.csv
```

Deposit accepts $50 to $100,000 inclusive. Leverage defaults to 10x and
the horizon to 30 whole UTC days. Each mode gets the full deposit separately.

```python
from perp_dex_toolkit.simulator import simulate

result = simulate(500, leverage=10, days=30, offline=True)
print(result["avg_oi_usd"], result["volume_usd"])
for row in result["modes"]:
    print(row["mode"], row["cost_usd"])
```

Average OI equals deposit times leverage divided by four. Each daily round
trip counts two fills at that size, across all legs. The model holds
collateral constant. Funding, losses and liquidation can reduce real turnover.

- QFEX uses [US500 seven-day CPM](https://sypherscore.com/static/qfex_public.json).
  Missing, invalid or stale data sets `source` to `fallback` at $22/M.
  The 30% referral rebate applies only to eligible fees. Execution CPM
  excludes those fees and any Weekly Reward Pool payout.
- Imperial models a single-account correlated hedge. Legatus and the
  $25,000 Maelstrom streak threshold reset daily. See the [tiers below](#imperial-legatus-and-maelstrom).
- LUMEN splits volume evenly. AXIS pairs Hyperliquid HIP-3 with Lighter RH.
  One leg may fill first. Only taker fills count toward the PopDEX Cup.

Execution cost and trading fees cover different expenses. Unpriced costs
appear as `n/a`, JSON `null` or empty CSV cells. No reward value is assumed.
[Compare stock perp venues](https://sypherscore.com/stock-perps-exchange-comparison)
for coverage and market differences.

## Scan 24/7 perpetual markets

```sh
perp-stock-scanner --category stock --min-apr 20 --limit 5
perp-stock-scanner --category index --json
perp-stock-scanner --category metal --limit 3
perp-stock-scanner --symbol SNDK
```

Historical SNDK example from December 2026, formatted by the scanner.
Live values and venue counts vary.

```text
Symbol    Class     DEX    APR %   Ondo bp   QFEX $/M
--------  -------  ----  -------  --------  ---------
SNDK      stock      11    56.64      2.28     163.00
```

The [public scanner](https://sypherscore.com/best-stock-perps-trading-bot)
covers 23 market symbols across 16 perp DEXs. DEX counts venues reporting
funding for that symbol. APR is the annualized difference between the
highest and lowest funding rates in percentage points. Ondo bp is the
bid-ask spread in basis points. QFEX $/M is rolling 7-day execution cost per
$1 million traded. These metrics have different time horizons. Funding can
reverse and the spread excludes costs, slippage and leg risk.

- `--category` accepts `all` (default), `stock`, `index` or `metal`. The MCP
  category for metals is `commodity`.
- The scanner requests up to 30 rows, filters by inclusive `--min-apr`,
  sorts by descending APR, then applies `--limit` (1 to 30, default 23).
- Missing APR sorts last and fails any explicit APR filter. Missing values
  appear as `-` in the table and `null` in JSON. JSON includes the lowest
  funding venue (`long`) and highest funding venue (`short`).

## Imperial Season 1

```sh
perp-dex-toolkit imperial-s1 --deposit 1000 --fdv 250000000
perp-dex-toolkit imperial-s1 --deposit 1000 --existing-points 12 --weekly-points 8 --json
```

From a clone, use `python3 -m perp_dex_toolkit.cli imperial-s1`. The Python
entry point is `perp_dex_toolkit.imperial_s1.calculate`. Both run offline.

Imperial's December 25, 2026 announcement put minted points at 675,000
out of 1,000,000, leaving 325,000. Points lock on May 15, 2027 and accounts
roll into Season 2 automatically. The airdrop is expected around June 15, 2027.

Set `--weekly-points` to your own estimate before January 3, 2027. That week,
emissions across all lanes drop from 20,000 to 15,000. The model scales 8
points per week to 6, leaving the 12 existing points unchanged. Both inputs
default to zero. The active rate uses today's UTC date and stops after May 15.
The model does not infer points from volume.

With `--leverage 10 --oi-share 0.25 --daily-rounds 20` (defaults), $1,000
gives $2,500 average OI. Counting both fills per round gives $100,000
daily volume, $89,250 toward Legatus and $10 in fees. Maelstrom qualifies.

Of total supply, 30% is reserved for seasonal airdrops, including 16% for
Season 1 and 8% for Season 2. At $250M fully diluted valuation (FDV),
`0.16 * FDV / 1,000,000` gives $40 per point. The table also shows $100M,
$500M and $1B. These examples do not guarantee any token value.
[Try the Season 1 calculator](https://sypherscore.com/imperial-season-1-airdrop-calculator).

## Imperial Legatus and Maelstrom

[Imperial on Solana](https://sypherscore.com/imperial-trading-bot) supports
single-account hedged pairs such as US500+SPY, US100+QQQ, XAU+PAXG and
BTC+ETH. Use the account's 24h average open interest (OI) and total USD
fill volume for the same UTC day. Count each fill once, including closes.

```sh
imperial-legatus --volume 250000 --oi 7003 --leverage 24
```

```text
Legatus L1 (+0.25x) | Maelstrom yes
Daily volume        $250,000.00
Held volume         $250,000.00
Fees (1 bp)         $25.00
24h average OI      $7,003.00
Base margin         $291.79 at 24x
Order size (4h)     $8,893.81
```

```text
held_volume = min(daily_volume, avg_oi * 35.7)
fee_usd     = daily_volume / 10000
base_margin = avg_oi / leverage
order_size  = avg_oi * 1.27
```

Maelstrom uses the $25,000 daily traded volume threshold independently of
held volume. Legatus uses the highest threshold reached by held volume.
The flat 1 bp fee applies to all volume. The 1.27 factor estimates pair
notional with roughly four hours of pause headroom. Base margin excludes
that buffer, rotation reserves, funding and losses from basis moves.

```sh
imperial-legatus --target-tier 1 --leverage 24
imperial-legatus --target-tier 8 --json
```

Target mode sets daily volume to the threshold and rounds required OI
up to cents before sizing. The table uses 24x leverage (default). All
amounts are USD. Boosts are incremental.

| Tier | Held volume | Boost | Minimum avg OI | Base margin | Order size |
| --- | ---: | ---: | ---: | ---: | ---: |
| L1 | 250,000 | +0.25x | 7,002.81 | 291.78 | 8,893.57 |
| L2 | 500,000 | +0.5x | 14,005.61 | 583.57 | 17,787.12 |
| L3 | 1,000,000 | +1x | 28,011.21 | 1,167.13 | 35,574.24 |
| L4 | 2,000,000 | +2x | 56,022.41 | 2,334.27 | 71,148.46 |
| L5 | 3,000,000 | +3x | 84,033.62 | 3,501.40 | 106,722.70 |
| L6 | 5,000,000 | +5x | 140,056.03 | 5,835.67 | 177,871.16 |
| L7 | 7,500,000 | +7.5x | 210,084.04 | 8,753.50 | 266,806.73 |
| L8 | 10,000,000 | +10x | 280,112.05 | 11,671.34 | 355,742.30 |

## Cost per $1M and point break-even

```sh
perp-cpm-calc --volume-m 2 --cpm 24 --saas-monthly 149
```

```text
Monthly volume $2M | 1000 points/$1M | 2000 points
Plan                Cost USD   USD/1M   USD/point
Non-custodial          48.00    24.00    0.024000
SaaS                  197.00    98.50    0.098500
Monthly savings $149.00
```

Supply monthly volume in millions of USD (default 1) and your measured
execution cost per $1M (CPM), excluding subscription fees. Both scenarios
use the same execution and points assumptions. Fixed monthly fees are $0
and `--saas-monthly` (default $149). Use `--points-per-m` to replace the
illustrative 1,000 points per $1M with your observed rate.

```text
monthly_cost  = volume_m * cpm + monthly_fee
effective_cpm = monthly_cost / volume_m
break_even    = monthly_cost / (volume_m * points_per_m)
```

USD/point is the break-even redemption price. Points may have no cash
value. Use positive volume and points rates. Zero fees and CPM are valid.

### QFEX weekend and weekday comparison

```sh
perp-cpm-calc --live --volume-m 2
perp-cpm-calc --live --market US100-USD --points-per-m 800 --json
```

The first command downloads the December 2026 benchmark and uses the
selected market's 10-day CPM, defaulting to US500-USD. Pass `--cpm` with
`--live` to keep your own cost assumption alongside the comparison.

```text
QFEX Dec 2026 | 206,974 rounds | $170,192,869.37 across all markets
US500-USD 10d CPM $39.61
Weekend CPM $16.72
Weekday CPM $42.78
Monthly volume $2M | 1000 points/$1M | 2000 points
Plan                Cost USD   USD/1M   USD/point
Non-custodial          79.22    39.61    0.039610
SaaS                  228.22   114.11    0.114110
Monthly savings $149.00
```

The download is a historical snapshot. The parser uses `markets_10d` for
the full window. Within `by_period`, it pools `wknd_*` and `wkday_*` buckets
separately as `sum(cpm * vol_m) / sum(vol_m)`. Published weights are rounded.
The buckets cover selected periods within the window. Missing or zero total
weight yields `n/a` (`null` in JSON).

## Reproduce the QFEX study

[Open the notebook](examples/qfex_206k_microstructure_study.ipynb) in a
Python 3.9+ Jupyter kernel, or run the script directly from the clone.

```sh
python3 examples/weekend_vs_weekday_cpm.py --output weekend.md
python3 examples/weekend_vs_weekday_cpm.py --live
```

The [bundled snapshot](examples/qfex-benchmark-dec2026.json) contains
published aggregates for $170.19M across eight markets. The script prints
a Markdown table and optionally saves a copy. `--live` downloads the
historical file again. A standalone copy of the script also downloads the
file if the snapshot is missing. US500 weekend CPM was $26.06 lower than weekday
CPM. GOLD weekend CPM was $31.47 higher. Check bucket sizes before
comparing markets.

The notebook also examines exit types, duration and volume concentration.
Its final cell queries the live 23-market scanner. The historical section
runs offline. No third-party analysis packages are required.

## Public MCP access

[Copy a config](configs/README.md) for Claude Desktop, Cursor, Windsurf,
Cline, Antigravity or a generic Streamable HTTP client.
[SypherScore MCP v1.4.0](https://sypherscore.com/mcp) exposes nine read-only
tools at `https://sypherscore.com/api/mcp`. No API key is required.

**Python**. The client handles JSON-RPC 2.0 initialization, discovery and
tool calls. The timeout is in seconds per HTTP request.

```python
from perp_dex_toolkit.mcp_client import MCPClient

client = MCPClient(timeout=10)
client.initialize()
print([tool["name"] for tool in client.list_tools()])
data = client.call_tool("get_stock_perps_scanner", {"category": "index", "limit": 5})
for row in data["markets"]:
    print(row["symbol"], row["max_dex_funding_spread_apr_pct"])
```

## Open data and free web tools

| Resource | Contents |
| --- | --- |
| [QFEX benchmark JSON](https://sypherscore.com/data/qfex-benchmark-dec2026.json) | Dec 3 to Dec 13, 2026 UTC. Aggregates for 206,974 rounds and $170.19M volume |
| [Stock perps scanner](https://sypherscore.com/best-stock-perps-trading-bot) | Funding, liquidity and execution metrics |
| [Imperial calculator](https://sypherscore.com/imperial-trading-bot) | Legatus and Maelstrom thresholds |
| [Points calculator](https://sypherscore.com/perp-dex-points-value) | Cost, subscriptions and point prices |
| [MCP reference](https://sypherscore.com/mcp) | Tool catalog and request examples |

## Offline tests

pytest is a development tool. The test suite replaces HTTP calls with local
fixtures and blocks unexpected connections.

```sh
python -m pip install "pytest>=7"
python -m pytest -v
```

[Release notes](CHANGELOG.md) | [MIT License](LICENSE). Copyright (c) 2026 Vesper by SypherScore.
