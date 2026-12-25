"""Model Imperial Solana Season 1 using the December 25, 2026 announcement."""

from datetime import date, datetime, timezone
from decimal import Decimal

from . import imperial_legatus
from ._common import nonnegative, positive

SEASON_END = date(2027, 5, 15)
CUT_DATE = date(2027, 1, 3)
WEEKLY_BEFORE = 20_000
WEEKLY_AFTER = 15_000
POINTS_CAP = 1_000_000
MINTED = 675_000
S1_SUPPLY_PCT = 16
FDVS = (100_000_000, 250_000_000, 500_000_000, 1_000_000_000)
DISCLAIMER = "FDV sensitivity is illustrative arithmetic, not a guaranteed token value."


def point_value_usd(fdv):
    """Divide the Season 1 allocation by the full points cap."""
    return positive(fdv) * S1_SUPPLY_PCT / (100 * POINTS_CAP)


def calculate(deposit=1000, leverage=10, daily_rounds=20, oi_share=0.25,
              existing_points=0, weekly_points=0, fdv=250_000_000, *, as_of=None):
    """Return a daily trading scenario and point values, using today's UTC date by default.

    weekly_points is the user's assumed pre-cut rate, independent of trading volume.
    Pass a datetime.date as as_of to reproduce an earlier rate.
    """
    deposit, leverage, oi_share = positive(deposit), positive(leverage), positive(oi_share)
    if oi_share > 1:
        raise ValueError("oi-share must be greater than 0 and at most 1")
    if type(daily_rounds) is not int or daily_rounds <= 0:
        raise ValueError("daily-rounds must be a positive integer")
    existing_points, weekly_points = nonnegative(existing_points), nonnegative(weekly_points)
    fdv = positive(fdv)
    if as_of is None:
        as_of = datetime.now(timezone.utc).date()
    if type(as_of) is not date:
        raise ValueError("as_of must be a date")

    avg_oi = deposit * leverage * oi_share
    daily = avg_oi * 2 * daily_rounds
    venue = imperial_legatus.calculate(daily, avg_oi, leverage)
    tier = venue["tier"]
    floor = None
    if tier < len(imperial_legatus.THRESHOLDS):
        floor = imperial_legatus.plan(tier + 1)["avg_oi"]

    after = weekly_points * WEEKLY_AFTER / WEEKLY_BEFORE
    current = weekly_points if as_of < CUT_DATE else after
    value = point_value_usd(fdv)
    return {
        "snapshot_date": "2026-12-25", "as_of": as_of.isoformat(),
        "season_end": SEASON_END.isoformat(), "automatic_rollover": True,
        "expected_airdrop": "2027-06-15",
        "seasonal_supply_pct": 30, "s1_supply_pct": S1_SUPPLY_PCT, "s2_supply_pct": 8,
        "points_cap": POINTS_CAP, "minted_points": MINTED, "remaining_points": POINTS_CAP - MINTED,
        "cut_date": CUT_DATE.isoformat(),
        "weekly_emissions_before": WEEKLY_BEFORE, "weekly_emissions_after": WEEKLY_AFTER,
        "weekly_points_before": weekly_points, "weekly_points_after": after,
        "weekly_points": current if as_of <= SEASON_END else Decimal(0),
        "existing_points": existing_points, "existing_points_value_usd": existing_points * value,
        "fdv_usd": fdv, "point_value_usd": value,
        "sensitivity": [{"fdv_usd": n, "point_value_usd": point_value_usd(n)} for n in FDVS],
        "deposit_usd": deposit, "leverage": leverage, "daily_rounds": daily_rounds,
        "oi_share": oi_share, "avg_oi_usd": avg_oi, "daily_volume_usd": daily,
        "effective_daily_volume_usd": venue["held_volume"],
        "legatus_tier": f"L{tier}", "legatus_boost": venue["boost"],
        "next_tier_oi_floor_usd": floor, "maelstrom_eligible": venue["maelstrom"],
        "daily_fee_usd": venue["fee_usd"], "disclaimer": DISCLAIMER,
    }
