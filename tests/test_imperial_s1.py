"""Offline Season 1 arithmetic and the public CLI contract."""

import json
import subprocess
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest


def cli(*args):
    return subprocess.run([sys.executable, "-m", "perp_dex_toolkit.cli", "imperial-s1", *args],
                          capture_output=True, text=True)


def test_cli_default_json():
    run = cli("--deposit", "1000", "--fdv", "250000000", "--json")
    assert run.returncode == 0 and not run.stderr, run.stderr
    result = json.loads(run.stdout)
    json.dumps(result, allow_nan=False)
    assert result["point_value_usd"] == 40
    assert result["existing_points"] == result["weekly_points"] == 0
    assert result["avg_oi_usd"] == 2500
    assert result["daily_volume_usd"] == 100_000
    assert result["effective_daily_volume_usd"] == 89_250
    assert result["legatus_tier"] == "L0"
    assert result["next_tier_oi_floor_usd"] == 7002.81
    assert result["maelstrom_eligible"] is True
    assert result["daily_fee_usd"] == 10
    assert "illustrative arithmetic, not a guaranteed token value" in result["disclaimer"]


def test_cli_table():
    run = cli("--deposit", "25000", "--leverage", "5", "--daily-rounds", "10",
              "--oi-share", ".4", "--existing-points", "3", "--weekly-points", "8",
              "--fdv", "125000000")
    assert run.returncode == 0 and not run.stderr, run.stderr
    for part in ("Imperial Season 1", "Legatus L3", "Maelstrom yes", "$100.00",
                 "2027-01-03", "2027-05-15", "2027-06-15", "325,000",
                 "$20.00", "$60.00", "$16.00", "$40.00", "$80.00", "$160.00",
                 "illustrative arithmetic, not a guaranteed token value"):
        assert part in run.stdout


@pytest.mark.parametrize("flag,value", [
    ("--deposit", "NaN"), ("--leverage", "0"), ("--oi-share", "1.01"),
    ("--daily-rounds", "2.5"), ("--daily-rounds", "0"), ("--existing-points", "-1"),
    ("--weekly-points", "inf"), ("--fdv", "-5"),
])
def test_cli_bad_input(flag, value):
    run = cli(flag, value, "--json")
    assert run.returncode == 2 and not run.stdout
    assert "error:" in run.stderr and "Traceback" not in run.stderr


def test_entry_point():
    meta = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text()
    assert 'perp-dex-toolkit = "perp_dex_toolkit.cli:main"' in meta


@pytest.fixture
def calculate():
    from perp_dex_toolkit.imperial_s1 import calculate
    return calculate


def test_snapshot_and_fdv_sensitivity(calculate):
    result = calculate(fdv="123456789.01", existing_points="2.5")
    assert result["snapshot_date"] == "2026-12-25"
    assert result["season_end"] == "2027-05-15" and result["automatic_rollover"] is True
    assert result["expected_airdrop"] == "2027-06-15"
    assert result["points_cap"] == 1_000_000
    assert result["minted_points"] == 675_000
    assert result["remaining_points"] == 325_000
    assert result["seasonal_supply_pct"] == 30
    assert result["s1_supply_pct"] == 16 and result["s2_supply_pct"] == 8
    assert result["point_value_usd"] == Decimal("19.7530862416")
    assert result["existing_points_value_usd"] == Decimal("49.382715604")
    assert [(row["fdv_usd"], row["point_value_usd"]) for row in result["sensitivity"]] == [
        (100_000_000, 16), (250_000_000, 40), (500_000_000, 80), (1_000_000_000, 160)
    ]


@pytest.mark.parametrize("day,expected", [
    ("2027-01-02", "12.5"), ("2027-01-03", "9.375"), ("2027-05-15", "9.375"),
    ("2027-05-16", "0"),
])
def test_weekly_cut_and_lock(calculate, day, expected):
    result = calculate(existing_points=17, weekly_points="12.5", as_of=date.fromisoformat(day))
    assert result["cut_date"] == "2027-01-03"
    assert result["weekly_emissions_before"] == 20_000
    assert result["weekly_emissions_after"] == 15_000
    assert result["weekly_points_before"] == Decimal("12.5")
    assert result["weekly_points_after"] == Decimal("9.375")
    assert result["weekly_points"] == Decimal(expected)
    assert result["existing_points_value_usd"] == 680


@pytest.mark.parametrize("level,threshold,boost", [
    (1, 250_000, ".25"), (2, 500_000, ".5"), (3, 1_000_000, "1"),
    (4, 2_000_000, "2"), (5, 3_000_000, "3"), (6, 5_000_000, "5"),
    (7, 7_500_000, "7.5"), (8, 10_000_000, "10"),
])
def test_tier_boundaries_and_oi_floor(calculate, level, threshold, boost):
    # One round binds on fills. Twenty rounds bind on the OI cap.
    def tier_at(oi, rounds):
        return calculate(deposit=oi, leverage=1, oi_share=1, daily_rounds=rounds)

    oi = Decimal(threshold) / 2
    below = tier_at(oi - Decimal(".01"), 1)
    assert below["legatus_tier"] == f"L{level - 1}"
    floor = below["next_tier_oi_floor_usd"]
    assert tier_at(floor - Decimal(".01"), 20)["legatus_tier"] == f"L{level - 1}"
    assert tier_at(floor, 20)["legatus_tier"] == f"L{level}"
    at = tier_at(oi, 1)
    assert at["legatus_tier"] == f"L{level}" and at["legatus_boost"] == Decimal(boost)
    assert (at["next_tier_oi_floor_usd"] is None) == (level == 8)


def test_fee_and_streak_use_uncapped_fills(calculate):
    assert calculate(deposit="249.99")["maelstrom_eligible"] is False
    result = calculate(deposit=250)
    assert result["maelstrom_eligible"] is True
    assert result["effective_daily_volume_usd"] < 25_000
    assert calculate(deposit=10_000)["daily_fee_usd"] == 100


@pytest.mark.parametrize("key,value", [
    ("deposit", 0), ("leverage", -1), ("daily_rounds", True), ("daily_rounds", 1.5),
    ("daily_rounds", -1), ("oi_share", 0), ("oi_share", "1.001"),
    ("existing_points", "NaN"), ("weekly_points", -1), ("fdv", float("inf")), ("fdv", 0),
])
def test_invalid_library_inputs(calculate, key, value):
    with pytest.raises(ValueError):
        calculate(**{key: value})
