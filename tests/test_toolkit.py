"""Offline checks for CLI contracts, arithmetic and public HTTP formats."""

import io
import json
import re
import socket
import urllib.request
from decimal import Decimal
from pathlib import Path
from urllib.error import HTTPError, URLError

import pytest

from perp_dex_toolkit import cpm_calculator as cpm
from perp_dex_toolkit import imperial_legatus as legatus
from perp_dex_toolkit import mcp_client as mcp
from perp_dex_toolkit import stock_perps_scanner as scanner


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def deny(*args, **kwargs):
        pytest.fail("Unexpected network access")

    monkeypatch.setattr(socket, "create_connection", deny)
    monkeypatch.setattr(urllib.request, "urlopen", deny)


def respond(monkeypatch, *replies):
    requests = []
    queue = iter(replies)

    def send(request, timeout):
        requests.append((request, timeout))
        data = next(queue)
        if isinstance(data, Exception):
            raise data
        return io.BytesIO(data if isinstance(data, bytes) else json.dumps(data).encode())

    monkeypatch.setattr(urllib.request, "urlopen", send)
    return requests


def run_json(capsys, module, *args):
    module.main([*args, "--json"])
    output = capsys.readouterr()
    assert not output.err
    return json.loads(output.out, parse_float=Decimal)


TIERS = [
    (1, 250000, "0.25"), (2, 500000, "0.5"), (3, 1000000, "1"),
    (4, 2000000, "2"), (5, 3000000, "3"), (6, 5000000, "5"),
    (7, 7500000, "7.5"), (8, 10000000, "10"),
]


@pytest.mark.parametrize("tier,goal,boost", TIERS)
def test_legatus_thresholds_and_target_rounding(capsys, tier, goal, boost):
    plan = run_json(capsys, legatus, "--target-tier", str(tier))
    assert plan["tier"] == tier
    assert plan["boost"] == Decimal(boost)
    assert plan["held_volume"] == plan["daily_volume"] == goal
    oi = plan["avg_oi"]
    assert (oi - Decimal(".01")) * Decimal("35.7") < goal <= oi * Decimal("35.7")
    for volume, avg_oi in [(goal - Decimal(".01"), oi), (goal, oi - Decimal(".01"))]:
        result = run_json(capsys, legatus, "--volume", str(volume), "--oi", str(avg_oi))
        assert result["tier"] == tier - 1


@pytest.mark.parametrize("volume,oi,held,qualified", [
    ("250000", "7003", "250000", True),
    ("500000", "7000", "249900", True),
    ("25000", "0", "0", True),
    ("24999.99", "1000", "24999.99", False),
    ("0", "0", "0", False),
])
def test_held_volume_and_fees(capsys, volume, oi, held, qualified):
    r = run_json(capsys, legatus, "--volume", volume, "--oi", oi, "--leverage", "20")
    assert r["held_volume"] == Decimal(held)
    assert r["maelstrom"] is qualified
    assert r["fee_usd"] == Decimal(volume) / 10000
    assert r["base_margin"] == Decimal(oi) / 20
    assert r["order_size"] == Decimal(oi) * Decimal("1.27")


def test_subscription_and_break_even(capsys):
    r = run_json(capsys, cpm, "--volume-m", "2", "--cpm", "24", "--saas-monthly", "149")
    assert r["points"] == 2000
    assert r["non_custodial"] == {
        "cost_usd": 48, "effective_cpm": 24, "break_even_usd": Decimal(".024")
    }
    assert r["saas"] == {
        "cost_usd": 197, "effective_cpm": Decimal("98.5"), "break_even_usd": Decimal(".0985")
    }
    assert r["savings_usd"] == 149


def test_custom_points_and_fractional_volume(capsys):
    r = run_json(capsys, cpm, "--volume-m", ".1", "--cpm", ".2", "--points-per-m", "25")
    assert r["points"] == Decimal("2.5")
    assert r["non_custodial"]["cost_usd"] == Decimal(".02")
    assert r["non_custodial"]["break_even_usd"] == Decimal(".008")


def test_zero_cost(capsys):
    r = run_json(capsys, cpm, "--volume-m", "1", "--cpm", "0", "--saas-monthly", "0")
    assert r["non_custodial"] == r["saas"]
    assert r["saas"]["break_even_usd"] == 0


@pytest.fixture
def benchmark():
    return {
        "total_rounds": 206974, "total_volume_usd": 170192869.37,
        "markets_10d": {"US500-USD": {"cpm": 39.61}},
        "by_period": {"US500-USD": {
            "wknd_before": {"vol_m": 1, "cpm": 30},
            "wkday_dec7_11": {"vol_m": 3, "cpm": 42.78},
            "wknd_after": {"vol_m": 3, "cpm": 10},
        }},
    }


def test_live_uses_volume_weights(monkeypatch, capsys, benchmark):
    calls = respond(monkeypatch, benchmark)
    r = run_json(capsys, cpm, "--live", "--volume-m", "2")
    request, timeout = calls[0]
    assert request.full_url == "https://sypherscore.com/data/qfex-benchmark-dec2026.json"
    assert request.get_method() == "GET" and timeout > 0
    assert r["benchmark"]["weekend_cpm"] == 15
    assert r["benchmark"]["weekday_cpm"] == Decimal("42.78")
    assert r["non_custodial"]["cost_usd"] == Decimal("79.22")


def test_live_respects_override_and_missing_periods(monkeypatch, capsys, benchmark):
    benchmark["by_period"]["US500-USD"] = {"wknd_before": {"vol_m": 0, "cpm": 7}}
    respond(monkeypatch, benchmark)
    r = run_json(capsys, cpm, "--live", "--cpm", "24")
    assert r["non_custodial"]["effective_cpm"] == 24
    assert r["benchmark"]["weekend_cpm"] is None
    assert r["benchmark"]["weekday_cpm"] is None


def rpc(result, request_id=1):
    return {"jsonrpc": "2.0", "id": request_id, "result": result}


INIT = rpc({"protocolVersion": "2025-03-26", "serverInfo": {"version": "1.4.0"}})


def tool(payload, request_id=2):
    return rpc({"content": [{"type": "text", "text": json.dumps(payload)}]}, request_id)


def test_rpc_lifecycle(monkeypatch):
    tools = [{"name": "get_stock_perps_scanner"}]
    calls = respond(monkeypatch, INIT, b"", rpc({"tools": tools}, 2), tool({"markets": []}, 3))
    client = mcp.MCPClient(timeout=4)
    assert client.initialize()["serverInfo"]["version"] == "1.4.0"
    assert client.list_tools() == tools
    assert client.call_tool(tools[0]["name"], {"limit": 1}) == {"markets": []}
    bodies = []
    for req, timeout in calls:
        assert req.full_url == "https://sypherscore.com/api/mcp"
        assert timeout == 4 and req.get_method() == "POST"
        assert req.get_header("Content-type") == "application/json"
        bodies.append(json.loads(req.data))
    assert all(body["jsonrpc"] == "2.0" for body in bodies)
    assert [body["method"] for body in bodies] == [
        "initialize", "notifications/initialized", "tools/list", "tools/call"
    ]
    assert [body.get("id") for body in bodies] == [1, None, 2, 3]
    assert bodies[3]["params"] == {"name": tools[0]["name"], "arguments": {"limit": 1}}


@pytest.mark.parametrize("reply", [
    b"not-json", [], rpc({}, 9), {"id": 1, "result": {}},
    {"id": 1, "jsonrpc": "2.0", "error": {"code": -32602, "message": "invalid"}},
    rpc({"isError": True}), rpc({"content": []}),
    rpc({"content": [{"type": "text", "text": "broken"}]}),
    TimeoutError(), URLError("unreachable"), pytest.param(HTTPError("", 429, "busy", {}, io.BytesIO()), id="http429"),
])
def test_mcp_errors(monkeypatch, reply):
    respond(monkeypatch, reply)
    with pytest.raises(mcp.MCPError):
        mcp.MCPClient().call_tool("example", {})


@pytest.mark.parametrize("timeout", [0, -1, float("nan"), float("inf")])
def test_timeout_validation(timeout):
    with pytest.raises(ValueError):
        mcp.MCPClient(timeout=timeout)


def market(symbol, apr, category="stock"):
    return {"symbol": symbol, "category": category, "dex_venues_count": 11,
            "max_dex_funding_spread_apr_pct": apr, "best_long": {"exchange": "lighter"},
            "best_short": {"exchange": "ondo"}}


def test_rank_before_limit(monkeypatch, capsys):
    rows = [market("AAPL", 3), market("AMD", None), market("SNDK", 56.64), market("META", 25)]
    calls = respond(monkeypatch, INIT, b"", tool({"markets": rows}))
    r = run_json(capsys, scanner, "--category", "stock", "--limit", "2", "--min-apr", "25")
    assert [row["symbol"] for row in r] == ["SNDK", "META"]
    assert r[0]["long"] == "lighter" and r[0]["short"] == "ondo"
    assert json.loads(calls[-1][0].data)["params"] == {
        "name": "get_stock_perps_scanner", "arguments": {"category": "stock", "limit": 30}
    }


def test_metal_and_missing_apr(monkeypatch, capsys):
    calls = respond(monkeypatch, INIT, b"", tool({"markets": [market("XAU", None, "commodity")]}))
    rows = run_json(capsys, scanner, "--category", "metal")
    assert rows[0]["category"] == "metal" and rows[0]["apr_pct"] is None
    assert json.loads(calls[-1][0].data)["params"]["arguments"]["category"] == "commodity"


def test_scanner_table(monkeypatch, capsys):
    row = market("SNDK", 56.64)
    row["ondo_perps_live"] = {"bid_ask_spread_bps": 2.28}
    row["qfex_live_7d"] = {"live_7d_cpm_usd_per_1m": 163}
    respond(monkeypatch, INIT, b"", tool({"markets": [row]}))
    scanner.main(["--symbol", "SNDK"])
    out = capsys.readouterr().out
    assert out.isascii()
    assert all(value in out for value in ("SNDK", "56.64", "2.28", "163.00"))


def test_empty_filter(monkeypatch, capsys):
    respond(monkeypatch, INIT, b"", tool({"markets": [market("AMD", None)]}))
    assert run_json(capsys, scanner, "--min-apr", "0") == []


@pytest.mark.parametrize("module,args", [
    (legatus, "--volume 1"), (legatus, "--oi 1"), (legatus, "--target-tier 9"),
    (legatus, "--target-tier 0"), (legatus, "--volume 1 --oi 1 --target-tier 1"),
    (legatus, "--target-tier 1 --oi 3"), (legatus, "--volume -1 --oi 1"),
    (legatus, "--volume 2 --oi NaN"), (legatus, "--target-tier 1 --leverage 0"),
    (legatus, "--target-tier 1 --leverage inf"), (cpm, "--volume-m 0 --cpm 1"),
    (cpm, "--volume-m nan --cpm 1"), (cpm, "--volume-m 1 --cpm -1"),
    (cpm, "--cpm 2 --saas-monthly -1"), (cpm, "--cpm 2 --points-per-m 0"),
    (cpm, "--volume-m 1"), (scanner, "--limit 0"), (scanner, "--limit 31"),
    (scanner, "--min-apr NaN"), (scanner, "--category unknown"),
])
def test_invalid_arguments(capsys, module, args):
    with pytest.raises(SystemExit) as exc:
        module.main(args.split())
    assert exc.value.code == 2
    assert "error" in capsys.readouterr().err


@pytest.mark.parametrize("module,args,replies", [
    (cpm, ["--live"], [{}]), (cpm, ["--live"], [TimeoutError()]),
    (scanner, [], [INIT, b"", tool({"markets": "bad"})]),
    (scanner, [], [INIT, b"", tool({"markets": [market("AMD", "NaN")]})]),
    (scanner, [], [URLError("unreachable")]),
])
def test_clean_data_failure(monkeypatch, capsys, module, args, replies):
    respond(monkeypatch, *replies)
    with pytest.raises(SystemExit) as exc:
        module.main(args + ["--json"])
    assert exc.value.code == 1
    output = capsys.readouterr()
    assert not output.out and output.err and "Traceback" not in output.err


def test_public_text():
    root = Path(__file__).resolve().parents[1]
    files = [root / name for name in ("README.md", "LICENSE", ".gitignore", "pyproject.toml")]
    files.extend((root / "perp_dex_toolkit").glob("*.py"))
    files.append(Path(__file__))
    for path in files:
        assert path.read_text(encoding="utf-8").isascii(), path.name
    readme = files[0].read_text().lower()
    assert not re.search(r"delve|game-changer|seamless|unlock|crucial|not just", readme)


def test_exact_symbol_after_server_name_search(monkeypatch, capsys):
    rows = [market("GOLD", 20, "commodity"), market("XAU", 30, "commodity")]
    calls = respond(monkeypatch, INIT, b"", tool({"markets": rows}))
    out = run_json(capsys, scanner, "--symbol", "gold")
    assert [row["symbol"] for row in out] == ["GOLD"]
    assert json.loads(calls[-1][0].data)["params"]["arguments"]["symbol"] == "GOLD"


def test_invalid_rpc_id_is_not_request_one(monkeypatch):
    respond(monkeypatch, rpc({"tools": []}, True))
    with pytest.raises(mcp.MCPError):
        mcp.MCPClient().list_tools()


def test_protocol_mismatch(monkeypatch):
    respond(monkeypatch, rpc({"protocolVersion": "unknown"}))
    with pytest.raises(mcp.MCPError):
        mcp.MCPClient().initialize()


def test_structured_content(monkeypatch):
    respond(monkeypatch, rpc({"structuredContent": {"markets": []}}))
    assert mcp.MCPClient().call_tool("example") == {"markets": []}


def test_readme_cli_examples(monkeypatch, capsys):
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text()
    legatus.main("--volume 250000 --oi 7003 --leverage 24".split())
    assert capsys.readouterr().out in readme
    cpm.main("--volume-m 2 --cpm 24 --saas-monthly 149".split())
    assert capsys.readouterr().out in readme
    # Public aggregate buckets for US500-USD, December 2026.
    respond(monkeypatch, {
        "total_rounds": 206974, "total_volume_usd": 170192869.37,
        "markets_10d": {"US500-USD": {"cpm": 39.61}},
        "by_period": {"US500-USD": {
            "wknd_before": {"vol_m": 12.36, "cpm": 22.91},
            "wkday_dec7_11": {"vol_m": 78.951, "cpm": 42.78},
            "wknd_after": {"vol_m": 9.797, "cpm": 8.92},
        }},
    })
    cpm.main(["--live", "--volume-m", "2"])
    assert capsys.readouterr().out in readme
