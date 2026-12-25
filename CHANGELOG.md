# Changelog

## v0.3.0 (2026-12-26)

- Add `perp-dex-toolkit imperial-s1` and `perp_dex_toolkit.imperial_s1.calculate`
  for offline scenarios based on Imperial's December 25, 2026 announcement.
  Show weekly rates before and after the January 3 cut, daily fees, Legatus
  and Maelstrom eligibility, and FDV sensitivity in a table or JSON.
- Add Season 1 examples and calculator links in English, Simplified Chinese,
  Korean and Japanese.

## v0.2.0 (2026-12-26)

- Compare QFEX US500, Imperial Solana, Ondo Perps LUMEN and Vesper AXIS / PopDEX
  with `perp-dex-analytics simulate` or `perp_dex_toolkit.simulator.simulate`.
  Export a terminal table, JSON, Markdown or CSV. Use `--offline` to fix
  US500 execution CPM at $22. Live results identify the source.
- Model Imperial's daily Legatus cap, all eight boosts and the independent
  Maelstrom streak threshold. Show Ondo volume per market, AXIS volume per
  leg and the PopDEX Cup taker volume ceiling.
- Reproduce the [QFEX study](examples/qfex_206k_microstructure_study.ipynb)
  with the bundled December aggregates for 206,974 rounds. Export weighted
  [weekday and weekend CPM](examples/weekend_vs_weekday_cpm.py) to Markdown.
- Add [MCP configurations](configs/README.md) for Claude Desktop, Cursor,
  Windsurf, Cline, Antigravity and generic HTTP clients. The optional
  Desktop stdio adapter runs on the Python standard library.
- Publish English, Simplified Chinese, Korean and Japanese guides.

Existing commands and imports remain available. Python 3.9+ is required.
There are no third-party runtime dependencies.

## v0.1.0

- Initial stock perps scanner, Imperial Legatus planner, CPM calculator
  and read-only MCP client.
