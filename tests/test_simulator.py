"""Simulation model, feed selection and command contracts."""

import csv
import io
import json
import subprocess
import sys
import time
import urllib.request
from decimal import Decimal

import pytest

URL = "https://sypherscore.com/perp-dex-deposit-simulator"


@pytest.fixture
def sim(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("unexpected network request")

    monkeypatch.setattr(urllib.request, "urlopen", deny)
    from perp_dex_toolkit import simulator
    return simulator


def test_web_example(sim):
    result = sim.simulate(500, 10, 30, offline=True)
    assert result["url"] == URL
    assert result["avg_oi_usd"] == 1250
    assert result["daily_volume_usd"] == 50000
    assert result["volume_usd"] == 1500000
    q, imp, ondo, pair = result["modes"]
    assert q["cpm"] == 22 and q["cost_usd"] == 33
    assert q["rebate_pct"] == 30 and "Weekly Reward Pool" in q["note"]
    assert imp["cost_usd"] == 150 and imp["held_daily_usd"] == 44625
    assert imp["tier"] == 0 and imp["boost"] == 0
    assert imp["maelstrom_days"] == 30
    assert ondo["per_market_usd"] == 500000 and ondo["cost_usd"] is None
    assert pair["per_leg_usd"] == 750000 and pair["cost_usd"] is None
    assert pair["cup_max_usd"] == 1500000


@pytest.mark.parametrize("deposit", ["50", "50.75", "100000"])
def test_range(sim, deposit):
    r = sim.simulate(deposit, "1.5", 1, offline=True)
    assert r["volume_usd"] == Decimal(deposit) * 15


@pytest.mark.parametrize("deposit,leverage,days", [
    ("49.99", 10, 30), (100001, 10, 30), ("NaN", 1, 1),
    (500, 0, 1), (500, -1, 1), (500, "inf", 1),
    (500, 1, 0), (500, 1, -2), (500, 1, 1.5), (500, 1, True),
])
def test_bad_inputs_before_fetch(sim, deposit, leverage, days):
    with pytest.raises(ValueError):
        sim.simulate(deposit, leverage, days)


@pytest.mark.parametrize("deposit,days", [(249.99, 0), (250, 7)])
def test_maelstrom_daily_threshold(sim, deposit, days):
    row = sim.simulate(deposit, 10, 7, offline=True)["modes"][1]
    assert row["maelstrom_days"] == days
    assert row["tier"] == 0


@pytest.mark.parametrize("tier,deposit,boost", [
    (1, 1401, ".25"), (2, 2802, ".5"), (3, 5603, "1"), (4, 11205, "2"),
    (5, 16807, "3"), (6, 28012, "5"), (7, 42017, "7.5"), (8, 56023, "10"),
])
def test_tiers_use_daily_oi_cap(sim, tier, deposit, boost):
    row = sim.simulate(deposit, 20, 30, offline=True)["modes"][1]
    assert row["tier"] == tier
    assert row["boost"] == Decimal(boost)
    assert row["held_daily_usd"] == deposit * 5 * Decimal("35.7")


def test_live_market_by_sym(sim, monkeypatch):
    def feed(request, timeout):
        assert request.full_url == "https://sypherscore.com/static/qfex_public.json"
        assert timeout > 0
        data = {"t": int(time.time()), "days": 7, "markets": [
            {"sym": "US100", "cpm": 99}, {"sym": "US500", "cpm": 21.25}]}
        return io.BytesIO(json.dumps(data).encode())

    monkeypatch.setattr(urllib.request, "urlopen", feed)
    q = sim.simulate(500)["modes"][0]
    assert q["source"] == "live" and q["cost_usd"] == Decimal("31.875")


@pytest.mark.parametrize("reply", [
    TimeoutError(), b"{", {}, {"markets": None}, {"markets": [{"sym": "US100", "cpm": 25}]},
    {"markets": [{"sym": "US500", "cpm": "nan"}]},
    {"markets": [{"sym": "US500", "cpm": -1}]},
    {"t": 1, "markets": [{"sym": "US500", "cpm": 88}]},
    {"days": 30, "markets": [{"sym": "US500", "cpm": 88}]},
])
def test_fallback(sim, monkeypatch, reply):
    def feed(*args, **kwargs):
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(reply if isinstance(reply, bytes) else json.dumps(reply).encode())

    monkeypatch.setattr(urllib.request, "urlopen", feed)
    q = sim.simulate(500)["modes"][0]
    assert q["source"] == "fallback" and q["cpm"] == 22


def cli(*args):
    return subprocess.run([sys.executable, "-m", "perp_dex_analytics", "simulate",
                           "--offline", *args], text=True, capture_output=True)


@pytest.mark.parametrize("fmt", ["table", "markdown", "csv", "json"])
def test_formats(fmt):
    p = cli("--deposit", "500", "--leverage", "10", "--days", "30", "--format", fmt)
    assert p.returncode == 0 and not p.stderr, p.stderr
    assert URL in p.stdout
    for name in ("QFEX", "Imperial", "Ondo", "AXIS", "PopDEX", "Maelstrom"):
        assert name in p.stdout
    if fmt == "json":
        result = json.loads(p.stdout)
        assert result["modes"][0]["source"] == "offline"
        assert result["modes"][1]["cost_usd"] == 150
    elif fmt == "csv":
        rows = list(csv.DictReader(io.StringIO(p.stdout)))
        assert len(rows) == 4 and all(r["url"] == URL and None not in r for r in rows)
        assert Decimal(rows[0]["cost_usd"]) == 33 and rows[2]["cost_usd"] == ""
        assert rows[1]["maelstrom_days"] == "30"
    elif fmt == "markdown":
        lines = [line for line in p.stdout.splitlines() if line.startswith("|")]
        assert len(lines) == 6 and len({line.count("|") for line in lines}) == 1
    else:
        assert "1,500,000" in p.stdout and "33.00" in p.stdout and "150.00" in p.stdout


@pytest.mark.parametrize("args", [[], ["--deposit", "100001"], ["--deposit", "500", "--days", "0"],
                                  ["--deposit", "500", "--format", "xlsx"]])
def test_cli_errors(args):
    p = cli(*args)
    assert p.returncode == 2 and "error" in p.stderr and not p.stdout
