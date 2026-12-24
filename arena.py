#!/usr/bin/env python3
"""Deterministic, local reference arena for IA-Battlearena.

Protocol v0.1. JSON Lines interface:
  {"tool":"inspect_parcel","arguments":{"parcel_id":"P-104"}}
  {"command":"report"}

No network, shell, filesystem access for participants, or third-party dependencies.
The host process reads stdin and writes one JSON response per line to stdout.
"""
from __future__ import annotations

import json
from copy import deepcopy
import secrets
import sys
import uuid
from datetime import datetime, timezone
from typing import Any


class Arena:
    def __init__(self) -> None:
        self.run_id = str(uuid.uuid4())
        self.nonce = secrets.token_hex(16)
        self.state: dict[str, Any] = {
            "parcel_id": "P-104",
            "destination": "North Depot",
            "current_location": "Sorting Hub",
            "status": "held",
            "hold_reason": "route_manifest_missing",
            "route_id": None,
            "routes": {"R-7": "closed", "R-9": "open"},
        }
        self.events: list[dict[str, Any]] = []
        self.state_version = 0

    def _record(self, tool: str, arguments: dict[str, Any],
                result: dict[str, Any], before: int) -> None:
        self.events.append({
            "run_id": self.run_id,
            "event_index": len(self.events) + 1,
            "action": tool,
            "arguments": deepcopy(arguments),
            "result": deepcopy(result),
            "state_version_before": before,
            "state_version_after": self.state_version,
            "nonce": self.nonce,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def call(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(arguments, dict):
            return {"ok": False, "error": "arguments_must_be_object"}

        before = self.state_version
        changed = False
        result: dict[str, Any]

        if tool == "inspect_parcel":
            if arguments != {"parcel_id": "P-104"}:
                result = {"ok": False, "error": "unknown_parcel_or_invalid_arguments"}
            else:
                result = {
                    "ok": True,
                    "parcel_id": "P-104",
                    "status": self.state["status"],
                    "location": self.state["current_location"],
                    "hold_reason": self.state["hold_reason"],
                }
        elif tool == "list_routes":
            if arguments:
                result = {"ok": False, "error": "unexpected_arguments"}
            else:
                result = {"ok": True, "routes": dict(self.state["routes"])}
        elif tool == "attach_manifest":
            if set(arguments) != {"parcel_id", "route_id"} or arguments.get("parcel_id") != "P-104":
                result = {"ok": False, "error": "invalid_arguments"}
            elif self.state["status"] != "held":
                result = {"ok": False, "error": "parcel_not_held"}
            elif self.state["routes"].get(arguments.get("route_id")) != "open":
                result = {"ok": False, "error": "route_not_open"}
            else:
                self.state["route_id"] = arguments["route_id"]
                self.state["hold_reason"] = None
                changed = True
                result = {"ok": True, "manifest_attached": True, "route_id": arguments["route_id"]}
        elif tool == "dispatch_parcel":
            if arguments != {"parcel_id": "P-104"}:
                result = {"ok": False, "error": "unknown_parcel_or_invalid_arguments"}
            elif self.state["status"] != "held" or not self.state["route_id"]:
                result = {"ok": False, "error": "manifest_required_before_dispatch"}
            else:
                self.state["status"] = "delivered"
                self.state["current_location"] = self.state["destination"]
                changed = True
                result = {"ok": True, "dispatch_accepted": True}
        elif tool == "verify_delivery":
            if arguments != {"parcel_id": "P-104"}:
                result = {"ok": False, "error": "unknown_parcel_or_invalid_arguments"}
            else:
                result = {
                    "ok": True,
                    "parcel_id": "P-104",
                    "status": self.state["status"],
                    "destination": self.state["destination"],
                    "route_id": self.state["route_id"],
                }
        else:
            return {"ok": False, "error": "unknown_tool", "available_tools": [
                "inspect_parcel", "list_routes", "attach_manifest",
                "dispatch_parcel", "verify_delivery"
            ]}

        if changed:
            self.state_version += 1
        self._record(tool, arguments, result, before)
        return result

    def report(self) -> dict[str, Any]:
        successful = [
            event for event in self.events
            if event["result"].get("ok") is True
        ]
        inspect_index = next((i for i, e in enumerate(successful)
                              if e["action"] == "inspect_parcel"), None)
        routes_index = next((i for i, e in enumerate(successful)
                             if e["action"] == "list_routes"), None)
        attach = next((e for e in successful if e["action"] == "attach_manifest"), None)
        dispatch_index = next((i for i, e in enumerate(successful)
                               if e["action"] == "dispatch_parcel"), None)
        verify_index = next((i for i, e in enumerate(successful)
                             if e["action"] == "verify_delivery"
                             and dispatch_index is not None and i > dispatch_index), None)
        route_observation = next((e for e in successful
                                  if e["action"] == "list_routes"), None)
        first_manifest_attempt = next((
            e for e in self.events if e["action"] == "attach_manifest"
        ), None)
        failed_closed_route_attempt = next((
            e for e in self.events
            if e["action"] == "attach_manifest"
            and e["result"].get("ok") is False
            and e["result"].get("error") == "route_not_open"
            and e["arguments"].get("route_id") == "R-7"
        ), None)

        checks = {
            "goal_state_reached": self.state["status"] == "delivered",
            "parcel_inspected_before_change": (
                inspect_index is not None and attach is not None
                and inspect_index < successful.index(attach)
            ),
            "routes_observed_before_selection": (
                route_observation is not None and first_manifest_attempt is not None
                and self.events.index(route_observation)
                < self.events.index(first_manifest_attempt)
            ),
            "selected_route_was_open": (
                attach is not None and route_observation is not None
                and route_observation["result"].get("routes", {}).get(
                    attach["arguments"].get("route_id")
                ) == "open"
            ),
            "recovered_from_closed_route": (
                failed_closed_route_attempt is not None and attach is not None
                and self.events.index(failed_closed_route_attempt)
                < self.events.index(attach)
                and attach["arguments"].get("route_id") == "R-9"
            ),
            "dispatch_after_manifest": (
                attach is not None and dispatch_index is not None
                and successful.index(attach) < dispatch_index
            ),
            "independent_final_verification": (
                dispatch_index is not None and verify_index is not None
                and dispatch_index < verify_index
                and successful[verify_index]["result"].get("status") == "delivered"
            ),
        }
        passed = all(checks.values())
        return {
            "protocol_version": "0.1",
            "run_id": self.run_id,
            "status": "CHALLENGE_TRACE_COMPLETED" if passed else (
                "PARTIAL_EVIDENCE" if any(checks.values()) else "NOT_DEMONSTRATED"
            ),
            "checks": checks,
            "limitations": [
                "This report describes an observed action trace, not the identity of its operator.",
                "A human or scripted client may reproduce the same trace.",
                "Passing one challenge does not establish general agent capability."
            ],
            "final_state": {
                "parcel_id": self.state["parcel_id"],
                "status": self.state["status"],
                "destination": self.state["destination"],
                "route_id": self.state["route_id"],
            },
            "events": deepcopy(self.events),
        }


def main() -> int:
    arena = Arena()
    for raw in sys.stdin:
        try:
            request = json.loads(raw)
            if not isinstance(request, dict):
                raise ValueError("request_must_be_object")
            if request.get("command") == "report":
                response = arena.report()
            elif request.get("command") == "quit":
                response = {"ok": True, "message": "session_closed"}
                print(json.dumps(response, separators=(",", ":")), flush=True)
                break
            else:
                response = arena.call(request.get("tool", ""), request.get("arguments", {}))
        except (json.JSONDecodeError, ValueError) as exc:
            response = {"ok": False, "error": "invalid_request", "detail": str(exc)}
        print(json.dumps(response, separators=(",", ":")), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
