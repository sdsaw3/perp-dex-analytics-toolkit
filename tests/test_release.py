"""Public examples, client configurations and release text."""

import hashlib
import html
import io
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

from perp_dex_toolkit import __version__
from perp_dex_toolkit.mcp_client import ENDPOINT

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"
NOTEBOOK = EXAMPLES / "qfex_206k_microstructure_study.ipynb"
DATA = EXAMPLES / "qfex-benchmark-dec2026.json"
CONFIGS = ROOT / "configs"


def test_release_metadata():
    meta = (ROOT / "pyproject.toml").read_text()
    assert __version__ == "0.3.0" and 'version = "0.3.0"' in meta
    assert 'perp-dex-analytics = "perp_dex_analytics:main"' in meta
    assert "dependencies = []" in meta
    assert "0.3.0" in (ROOT / "CHANGELOG.md").read_text()


@pytest.mark.parametrize("filename,lang", [
    ("README.md", ""), ("README.zh-CN.md", "zh/"),
    ("README.ko.md", "ko/"), ("README.ja.md", "ja/"),
])
def test_readme(filename, lang):
    readme = html.unescape((ROOT / filename).read_text(encoding="utf-8"))
    for name in ("English", "中文", "한국어", "日本語"):
        assert name in readme.splitlines()[0]
    for slug in ("perp-dex-deposit-simulator", "stock-perps-exchange-comparison",
                 "best-stock-perps-trading-bot", "imperial-trading-bot",
                 "imperial-season-1-airdrop-calculator"):
        assert f"https://sypherscore.com/{lang}{slug}" in readme
    assert "perp-dex-toolkit imperial-s1 --deposit 1000" in readme
    assert "simulate --deposit 500" in readme and "0.3.0" in readme
    for target in re.findall(r"\]\(([^)#]+)", readme):
        if not target.startswith("https://"):
            assert (ROOT / target).exists(), target


def test_public_hygiene():
    files = [*ROOT.glob("README*.md"), CONFIGS / "README.md", ROOT / "CHANGELOG.md",
             NOTEBOOK, *EXAMPLES.glob("*.py"), *CONFIGS.glob("*.json"),
             *ROOT.glob("*.py"), *(ROOT / "perp_dex_toolkit").glob("*.py")]
    for path in files:
        text = html.unescape(path.read_text(encoding="utf-8"))
        assert not re.search(r"[\u2013\u2014\u2600-\u27bf\ufe0f\U0001f000-\U0001faff]", text), path
        assert not re.search(r"delve|game-changer|seamless|unlock|crucial|not just", text, re.I), path


@pytest.mark.parametrize("client,key", [
    ("cursor", "url"), ("cline", "url"), ("antigravity", "serverUrl"),
    ("windsurf", "serverUrl"), ("streamable-http", "url"), ("claude-desktop", "args"),
])
def test_client_config(client, key):
    filename = client + ".json"
    entry = json.loads((CONFIGS / filename).read_text())["mcpServers"]["sypherscore"]
    assert filename in (CONFIGS / "README.md").read_text()
    if client == "claude-desktop":
        assert entry["command"] == "python3"
        assert entry[key] == ["-m", "perp_dex_toolkit.mcp_stdio", ENDPOINT]
    else:
        assert entry[key] == ENDPOINT
    if client == "cline":
        assert entry["type"] == "streamableHttp"


def test_desktop_bridge(monkeypatch, capsys):
    from perp_dex_toolkit import mcp_stdio
    calls = []

    def serve(request, timeout):
        assert request.full_url == ENDPOINT
        body = json.loads(request.data)
        calls.append(body["method"])
        if "id" not in body:
            return io.BytesIO()
        return io.BytesIO(b'{"jsonrpc":"2.0","id":"q","result":{"tools":[]}}')

    monkeypatch.setattr(urllib.request, "urlopen", serve)
    monkeypatch.setattr(sys, "stdin", io.StringIO(
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        '{"jsonrpc":"2.0","method":"tools/list","id":"q"}\n'))
    mcp_stdio.main([ENDPOINT])
    assert calls == ["notifications/initialized", "tools/list"]
    assert json.loads(capsys.readouterr().out) == {"jsonrpc": "2.0", "id": "q", "result": {"tools": []}}


def test_pinned_public_aggregate():
    assert hashlib.sha256(DATA.read_bytes()).hexdigest() == (
        "e0c757f25d87f0da6eb827f733db209d8170816bb7a131568d816b59c07300a9")
    data = json.loads(DATA.read_text())
    assert sum(m["rounds"] for m in data["markets_10d"].values()) == data["total_rounds"] == 206974
    assert data["total_volume_usd"] == 170192869.37


def test_research_script(tmp_path):
    output = tmp_path / "report.md"
    run = subprocess.run([sys.executable, str(EXAMPLES / "weekend_vs_weekday_cpm.py"),
                          "--output", str(output)], cwd=tmp_path, text=True, capture_output=True)
    assert run.returncode == 0, run.stderr
    assert output.read_text() == run.stdout
    assert "| US500-USD | 42.78 | 16.72 | -26.06 |" in run.stdout
    assert "| GOLD-USD | 92.89 | 124.36 | +31.47 |" in run.stdout
    assert "| BRENT-USD | n/a | n/a | n/a |" in run.stdout


def test_notebook_structure():
    nb = json.loads(NOTEBOOK.read_text())
    assert nb["nbformat"] == 4 and nb["metadata"]["kernelspec"]["name"] == "python3"
    assert nb["cells"][0]["cell_type"] == "markdown"
    assert len({c["id"] for c in nb["cells"]}) == len(nb["cells"])
    for cell in nb["cells"]:
        assert cell["source"] and isinstance(cell["metadata"], dict)
        if cell["cell_type"] == "code":
            assert cell["outputs"] == [] and cell["execution_count"] is None
            compile("".join(cell["source"]), cell["id"], "exec")


@pytest.mark.parametrize("online", [True, False])
def test_run_notebook(monkeypatch, capsys, online):
    from perp_dex_toolkit import stock_perps_scanner

    def scan(limit):
        assert limit == 23
        if not online:
            raise stock_perps_scanner.DataError("offline")
        return [{"symbol": "US500", "apr_pct": 12, "venues": 3, "qfex_cpm": 22},
                {"symbol": "XYZ", "apr_pct": None, "venues": 1, "qfex_cpm": None}]

    def deny(*args, **kwargs):
        pytest.fail("unexpected network request")

    monkeypatch.setattr(urllib.request, "urlopen", deny)
    monkeypatch.setattr(stock_perps_scanner, "scan", scan)
    monkeypatch.chdir(EXAMPLES if online else ROOT)
    scope = {}
    for cell in json.loads(NOTEBOOK.read_text())["cells"]:
        if cell["cell_type"] == "code":
            exec("".join(cell["source"]), scope)
    text = capsys.readouterr().out
    assert "206,974" in text and "-26.06" in text
    assert ("-17.61" if online else "offline") in text


def test_script_copied_without_repo(tmp_path, monkeypatch, capsys):
    import runpy
    import shutil

    script = Path(shutil.copy(EXAMPLES / "weekend_vs_weekday_cpm.py", tmp_path))
    shutil.copy(DATA, tmp_path)
    run = subprocess.run([sys.executable, "-I", str(script)], cwd=tmp_path,
                         text=True, capture_output=True)
    assert run.returncode == 0, run.stderr

    def serve(request, timeout):
        assert request.full_url == "https://sypherscore.com/data/qfex-benchmark-dec2026.json"
        return io.BytesIO(DATA.read_bytes())

    monkeypatch.setattr(urllib.request, "urlopen", serve)
    (tmp_path / DATA.name).unlink()
    runpy.run_path(str(script))["main"]([])
    assert capsys.readouterr().out == run.stdout


def test_bridge_network_failure(monkeypatch, capsys):
    from perp_dex_toolkit import mcp_stdio

    def fail(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(urllib.request, "urlopen", fail)
    monkeypatch.setattr(sys, "stdin", io.StringIO(
        '{"jsonrpc":"2.0","method":"notifications/initialized"}\n'
        '{"jsonrpc":"2.0","method":"tools/list","id":0}\n'))
    mcp_stdio.main([ENDPOINT])
    reply = json.loads(capsys.readouterr().out)
    assert reply["id"] == 0 and reply["error"]["code"] == -32000
