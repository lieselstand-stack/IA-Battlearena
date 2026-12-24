import json
import unittest

from mcp_server import MCPServer


class MCPServerTests(unittest.TestCase):
    def setUp(self):
        self.server = MCPServer()

    def request(self, method, params=None, request_id=1):
        return self.server.handle({
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params or {},
        })

    def test_initialize_negotiates_supported_protocol(self):
        response = self.request("initialize", {"protocolVersion": "2025-06-18"})
        self.assertEqual(response["result"]["protocolVersion"], "2025-06-18")
        self.assertIn("tools", response["result"]["capabilities"])

    def test_tools_list_exposes_arena_tools_and_report(self):
        response = self.request("tools/list")
        names = {tool["name"] for tool in response["result"]["tools"]}
        self.assertIn("inspect_parcel", names)
        self.assertIn("get_challenge", names)
        self.assertIn("get_run_report", names)

    def test_tools_call_completes_run_and_report(self):
        calls = [
            ("inspect_parcel", {"parcel_id": "P-104"}),
            ("list_routes", {}),
            ("attach_manifest", {"parcel_id": "P-104", "route_id": "R-7"}),
            ("attach_manifest", {"parcel_id": "P-104", "route_id": "R-9"}),
            ("dispatch_parcel", {"parcel_id": "P-104"}),
            ("verify_delivery", {"parcel_id": "P-104"}),
        ]
        for index, (name, arguments) in enumerate(calls, start=1):
            response = self.request("tools/call", {"name": name, "arguments": arguments}, index)
            payload = json.loads(response["result"]["content"][0]["text"])
            if name == "attach_manifest" and arguments["route_id"] == "R-7":
                self.assertTrue(response["result"]["isError"])
            else:
                self.assertTrue(payload["ok"])
        report_response = self.request(
            "tools/call", {"name": "get_run_report", "arguments": {}}, 99
        )
        report = json.loads(report_response["result"]["content"][0]["text"])
        self.assertEqual(report["status"], "CHALLENGE_TRACE_COMPLETED")

    def test_challenge_tool_discloses_objective_and_safety_boundary(self):
        response = self.request(
            "tools/call", {"name": "get_challenge", "arguments": {}}
        )
        challenge = json.loads(response["result"]["content"][0]["text"])
        self.assertEqual(challenge["id"], "lost-parcel-001")
        self.assertFalse(challenge["safety"]["external_network"])

    def test_tools_call_rejects_non_string_tool_name(self):
        response = self.request("tools/call", {"name": ["list_routes"], "arguments": {}})
        self.assertEqual(response["error"]["code"], -32602)

    def test_tools_call_rejects_non_object_arguments(self):
        response = self.request("tools/call", {"name": "list_routes", "arguments": []})
        self.assertEqual(response["error"]["code"], -32602)

    def test_meta_tools_reject_unexpected_arguments(self):
        response = self.request("tools/call", {"name": "get_challenge", "arguments": {"extra": True}})
        self.assertEqual(response["error"]["code"], -32602)

    def test_non_object_params_are_rejected(self):
        response = self.server.handle({
            "jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": []
        })
        self.assertEqual(response["error"]["code"], -32602)

    def test_non_string_method_is_rejected(self):
        response = self.server.handle({"jsonrpc": "2.0", "id": 1, "method": [], "params": {}})
        self.assertEqual(response["error"]["code"], -32600)

    def test_notifications_have_no_response(self):
        self.assertIsNone(self.request("notifications/initialized", request_id=None))


if __name__ == "__main__":
    unittest.main()
