# Connect SypherScore to an MCP client

[SypherScore MCP v1.4.0](https://sypherscore.com/mcp) exposes nine read-only
tools. No API key, account or wallet is required. The link opens the catalog.
Use the following Streamable HTTP endpoint for JSON-RPC requests.

```text
https://sypherscore.com/api/mcp
```

Copy one JSON file. If you already have servers, merge only
`mcpServers.sypherscore` into your existing `mcpServers` object.
Reload the client and enable the server.

| Client | Config | Where to put it |
| --- | --- | --- |
| [Cursor](https://cursor.com/guides/coding-agent-mcp) | [cursor.json](cursor.json) | Project `.cursor/mcp.json` or global `~/.cursor/mcp.json` |
| [Windsurf](https://docs.windsurf.com/windsurf/cascade/mcp) | [windsurf.json](windsurf.json) | Cascade MCP settings, open the raw `mcp_config.json` |
| [Cline](https://docs.cline.bot/mcp/mcp-overview) | [cline.json](cline.json) | MCP Servers, Configure MCP Servers, `cline_mcp_settings.json`. Keep `streamableHttp` explicit |
| [Antigravity](https://antigravity.google/docs/mcp/) | [antigravity.json](antigravity.json) | MCP Servers, open `mcp_config.json` and use `serverUrl` |
| Generic Streamable HTTP | [streamable-http.json](streamable-http.json) | Clients supporting `mcpServers` and `type: http`. For form-based clients use the URL above |
| [Claude Desktop](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) | [claude-desktop.json](claude-desktop.json) | Settings, Developer, Edit Config. See interpreter setup below |

## Claude Desktop

The simplest option is Settings, Connectors, Add custom connector. Enter
the endpoint above, skip authentication and enable it for the conversation.

For JSON setup, the Desktop config launches a local stdio process. The
included Python adapter forwards requests only to the public endpoint.
Install the [toolkit](../README.md#install) first. In that environment run

```sh
python3 -c "import sys; print(sys.executable)"
```

If Desktop's `python3` cannot import the toolkit, replace `command` in
[claude-desktop.json](claude-desktop.json) with the printed absolute path.
Paste into `claude_desktop_config.json` and fully restart Claude. Choose
one connection method to avoid duplicate tools.

## Check the connection

Look for `get_stock_perps_scanner` in the tool list. Try this prompt.

> Call get_stock_perps_scanner with category index and limit 5.
> Show the symbols, venue counts and annualized funding spreads.

An HTML response usually means the catalog URL was copied. Select Streamable
HTTP and check the `/api/mcp` path. For a terminal check, run
`perp-stock-scanner --category index --limit 5`.
