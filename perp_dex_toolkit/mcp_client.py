"""Minimal JSON-RPC client for the stateless public SypherScore MCP endpoint."""

import json
from itertools import count
from urllib.request import Request

from . import __version__
from ._common import DataError, fetch_json, positive

ENDPOINT = "https://sypherscore.com/api/mcp"
PROTOCOL = "2025-03-26"


class MCPError(DataError):
    """Transport, protocol or remote tool failure."""


def post_message(body, timeout=10):
    """Send one JSON-RPC message to the stateless public endpoint."""
    request = Request(
        ENDPOINT,
        data=json.dumps(body, allow_nan=False).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": f"perp-dex-analytics-toolkit/{__version__}",
        },
    )
    return fetch_json(request, timeout, notification="id" not in body)


class MCPClient:
    def __init__(self, timeout=10):
        self.timeout = float(positive(timeout))
        self._ids = count(1)

    def _send(self, method, params, *, notification=False):
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notification:
            body["id"] = next(self._ids)
        try:
            reply = post_message(body, self.timeout)
        except DataError as exc:
            raise MCPError(f"{method}: {exc}") from None
        if notification:
            return
        if (
            not isinstance(reply, dict)
            or reply.get("jsonrpc") != "2.0"
            or type(reply.get("id")) is not int
            or reply["id"] != body["id"]
        ):
            raise MCPError(f"{method}: invalid JSON-RPC response or request ID")
        if "error" in reply:
            error = reply["error"]
            code = error.get("code") if isinstance(error, dict) else None
            raise MCPError(f"{method}: JSON-RPC error {code}" if isinstance(code, int)
                           else f"{method}: JSON-RPC error")
        if not isinstance(reply.get("result"), dict):
            raise MCPError(f"{method}: missing result")
        return reply["result"]

    def initialize(self):
        result = self._send("initialize", {
            "protocolVersion": PROTOCOL,
            "capabilities": {},
            "clientInfo": {"name": "perp-dex-analytics-toolkit", "version": __version__},
        })
        if result.get("protocolVersion") != PROTOCOL:
            raise MCPError("unsupported MCP protocol version")
        self._send("notifications/initialized", {}, notification=True)
        return result

    def list_tools(self):
        tools = self._send("tools/list", {}).get("tools")
        if not isinstance(tools, list):
            raise MCPError("invalid tool list")
        return tools

    def call_tool(self, name, arguments=None):
        """Decode a JSON object from the server's MCP text content."""
        result = self._send("tools/call", {"name": name, "arguments": arguments or {}})
        if result.get("isError"):
            raise MCPError("tool failed, check arguments and data availability")
        payload = result.get("structuredContent")
        if payload is None:
            try:
                block = result["content"][0]
                if block["type"] != "text":
                    raise ValueError
                payload = json.loads(block["text"])
            except (KeyError, IndexError, ValueError, TypeError):
                raise MCPError("expected JSON text in tool response") from None
        if not isinstance(payload, dict):
            raise MCPError("expected a tool result object")
        return payload
