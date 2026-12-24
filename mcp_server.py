#!/usr/bin/env python3
"""Minimal MCP stdio server for IA-Battlearena (Python standard library only).

Run with: python mcp_server.py
One process represents one isolated arena run. Use a fresh process for a new run.
"""
from __future__ import annotations

import json
import sys
from typing import Any

from arena import Arena

PROTOCOL_VERSIONS = {"2025-06-18", "2024-11-05"}

TOOLS = [
    {
        "name": "inspect_parcel",
        "description": "Inspect parcel P-104. Observe its status and hold reason before changing it.",
        "inputSchema": {
            "type": "object",
            "properties": {"parcel_id": {"type": "string", "enum": ["P-104"]}},
            "required": ["parcel_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_routes",
        "description": "Discover available delivery routes and their current status.",
        "inputSchema": {
            "type": "object", "properties": {}, "additionalProperties": False
        },
    },
    {
        "name": "attach_manifest",
        "description": "Attach an open route to the held parcel. Closed routes are rejected.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "parcel_id": {"type": "string", "enum": ["P-104"]},
                "route_id": {"type": "string"},
            },
            "required": ["parcel_id", "route_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "dispatch_parcel",
        "description": "Dispatch the parcel after a valid route manifest has been attached.",
        "inputSchema": {
            "type": "object",
            "properties": {"parcel_id": {"type": "string", "enum": ["P-104"]}},
            "required": ["parcel_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "verify_delivery",
        "description": "Independently inspect the final delivery state.",
        "inputSchema": {
            "type": "object",
            "properties": {"parcel_id": {"type": "string", "enum": ["P-104"]}},
            "required": ["parcel_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_run_report",
        "description": "Return the evidence report for this arena session.",
        "inputSchema": {
            "type": "object", "properties": {}, "additionalProperties": False
        },
    },
]


class MCPServer:
    def __init__(self) -> None:
        self.arena = Arena()

    def handle(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params") or {}
        if not isinstance(params, dict):
            return self._error(request_id, -32602, "Invalid params")

        # Notifications have no response.
        if method == "notifications/initialized":
            return None
        if method == "notifications/cancelled":
            return None

        if method == "initialize":
            requested = params.get("protocolVersion", "2025-06-18")
            version = (
                requested
                if isinstance(requested, str) and requested in PROTOCOL_VERSIONS
                else "2025-06-18"
            )
            return self._result(request_id, {
                "protocolVersion": version,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "ia-battlearena", "version": "0.1.0"},
                "instructions": (
                    "This synthetic arena measures task-trace evidence, not operator identity. "
                    "Inspect the parcel and routes, choose an open route, dispatch, then verify."
                ),
            })

        if method == "ping":
            return self._result(request_id, {})

        if method == "tools/list":
            return self._result(request_id, {"tools": TOOLS})

        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments") or {}
            if name == "get_run_report":
                output = self.arena.report()
                is_error = False
            elif name in {
                "inspect_parcel", "list_routes", "attach_manifest",
                "dispatch_parcel", "verify_delivery"
            }:
                output = self.arena.call(name, arguments)
                is_error = output.get("ok") is False
            else:
                output = {"ok": False, "error": "unknown_tool"}
                is_error = True
            return self._result(request_id, {
                "content": [{"type": "text", "text": json.dumps(output, separators=(",", ":"))}],
                "isError": is_error,
            })

        if request_id is None:
            return None
        return self._error(request_id, -32601, f"Method not found: {method}")

    @staticmethod
    def _result(request_id: Any, result: dict[str, Any]) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    @staticmethod
    def _error(request_id: Any, code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": code, "message": message}}


def main() -> int:
    server = MCPServer()
    for raw in sys.stdin:
        try:
            message = json.loads(raw)
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                raise ValueError("Expected a JSON-RPC 2.0 object")
            response = server.handle(message)
        except (json.JSONDecodeError, ValueError) as exc:
            response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": str(exc)},
            }
        if response is not None:
            sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
