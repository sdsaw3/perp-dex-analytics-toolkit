"""Forward line-delimited MCP messages from desktop clients to SypherScore."""

import argparse
import json
import sys

from ._common import DataError
from .mcp_client import ENDPOINT, post_message


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("endpoint", choices=[ENDPOINT])
    parser.parse_args(argv)
    for line in sys.stdin:
        try:
            body = json.loads(line)
            if not isinstance(body, dict) or not isinstance(body.get("method"), str):
                raise ValueError
        except ValueError:
            print("Invalid MCP message", file=sys.stderr)
            continue
        try:
            reply = post_message(body)
        except DataError as exc:
            if "id" not in body:
                continue
            reply = {"jsonrpc": "2.0", "id": body["id"],
                     "error": {"code": -32000, "message": str(exc)}}
        if reply is not None:
            print(json.dumps(reply, default=float, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
