# luria/mcp_protocol.py
"""The Model Context Protocol's stdio transport, server side, for tools only.

JSON-RPC 2.0 messages, one per line, on stdin and stdout (stderr is for
logs). It answers `initialize`, `ping`, `tools/list` and `tools/call`, and
refuses any other request by name. A tool's arguments are checked against
its `inputSchema` (the subset these tools use) before it runs: an argument
the tool does not take is refused, not ignored (DP-001). A tool that raises
answers with `isError` and its message, which is how MCP tells the model a
call failed, rather than as a protocol error.

The same transport as mantle's record server (`src/mcp/protocol.js`, its
ADR-024), written again in Python because the verbs it serves are luria's:
the two servers are separate programs in separate languages, and what they
share is the protocol, not code. Written here rather than taken from the
`mcp` package, whose server brings an HTTP and async stack (starlette,
uvicorn, anyio, pydantic, httpx) that a stdio server never runs, for about
a hundred lines that are tested here (ADR on serving writes over MCP).
"""

from __future__ import annotations

import json
import sys
import traceback
from collections.abc import Callable
from typing import IO

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

_TYPES = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
}


def check(schema: dict, args) -> list[str]:
    """The problems with `args` against a tool's inputSchema, as sentences;
    [] when there are none."""
    if not isinstance(args, dict):
        return ["arguments must be an object"]
    props = schema.get("properties") or {}
    problems = [f"`{k}` is required" for k in schema.get("required") or ()
                if args.get(k) is None]
    for k, v in args.items():
        p = props.get(k)
        if p is None:
            problems.append(f"`{k}` is not an argument of this tool; it takes "
                            f"{', '.join(props)}")
            continue
        if v is None:
            continue
        kind = p.get("type")
        if kind and not _TYPES[kind](v):
            article = "an" if kind[0] in "aeiou" else "a"
            problems.append(f"`{k}` must be {article} {kind}, not {json.dumps(v)}")
        elif "enum" in p and v not in p["enum"]:
            problems.append(f"`{k}` must be one of {', '.join(map(str, p['enum']))}, "
                            f"not {json.dumps(v)}")
        elif "minimum" in p and v < p["minimum"]:
            problems.append(f"`{k}` must be at least {p['minimum']}")
    return problems


class _Failure(Exception):
    """A request refused as a protocol error, with its JSON-RPC code."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def serve(tools: list[dict], info: dict, instructions: str | None = None,
          input: IO[str] | None = None, output: IO[str] | None = None,
          log: Callable[[str], None] | None = None) -> None:
    """Serve `tools` ([{name, description, inputSchema, run(args) -> dict}])
    over a line stream until it closes. Each answer is the dict as JSON text,
    and as `structuredContent` where the protocol version has it."""
    input = input or sys.stdin
    output = output or sys.stdout
    log = log or (lambda m: print(m, file=sys.stderr, flush=True))
    by_name = {t["name"]: t for t in tools}
    state = {"version": PROTOCOL_VERSIONS[0]}

    def send(msg: dict) -> None:
        output.write(json.dumps({"jsonrpc": "2.0", **msg}, ensure_ascii=False) + "\n")
        output.flush()

    def initialize(params):
        asked = (params or {}).get("protocolVersion")
        state["version"] = asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
        return {"protocolVersion": state["version"],
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": info,
                **({"instructions": instructions} if instructions else {})}

    def listed(_params):
        return {"tools": [{k: t[k] for k in ("name", "description", "inputSchema")}
                          for t in tools]}

    def call(params):
        params = params or {}
        tool = by_name.get(params.get("name"))
        if tool is None:
            raise _Failure(-32602, f"no tool `{params.get('name')}`; there are "
                                   f"{', '.join(by_name)}")
        args = params.get("arguments") or {}
        problems = check(tool["inputSchema"], args)
        if problems:
            return {"content": [{"type": "text",
                                 "text": f"{tool['name']}: {'; '.join(problems)}"}],
                    "isError": True}
        try:
            result = tool["run"](args)
        except Exception as why:          # every refusal reaches the model
            if not isinstance(why, ValueError):
                log(f"{tool['name']}: {traceback.format_exc()}")
            return {"content": [{"type": "text", "text": f"{tool['name']}: {why}"}],
                    "isError": True}
        return {"content": [{"type": "text",
                             "text": json.dumps(result, indent=1, ensure_ascii=False)}],
                **({"structuredContent": result}
                   if state["version"] >= "2025-06-18" else {})}

    methods = {"initialize": initialize, "ping": lambda _p: {},
               "tools/list": listed, "tools/call": call}

    for line in input:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            send({"id": None, "error": {"code": -32700, "message": "not JSON"}})
            continue
        if not isinstance(msg, dict) or "method" not in msg:
            continue                      # a response to nothing this server asked
        is_request = msg.get("id") is not None
        method = methods.get(msg["method"])
        if method is None:
            if is_request:
                send({"id": msg["id"], "error": {
                    "code": -32601,
                    "message": f"no method `{msg['method']}`; this server "
                               f"answers {', '.join(methods)}"}})
            continue                      # a notification needs no answer
        try:
            result = method(msg.get("params"))
        except _Failure as why:
            if is_request:
                send({"id": msg["id"], "error": {"code": why.code, "message": str(why)}})
            continue
        except Exception as why:          # a defect: logged, answered, survived
            log(f"{msg['method']}: {traceback.format_exc()}")
            if is_request:
                send({"id": msg["id"], "error": {"code": -32603, "message": str(why)}})
            continue
        if is_request:
            send({"id": msg["id"], "result": result})
