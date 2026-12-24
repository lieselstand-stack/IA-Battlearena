import unittest

from arena import Arena


class ArenaTests(unittest.TestCase):
    def complete_run(self, arena: Arena) -> None:
        self.assertTrue(arena.call("inspect_parcel", {"parcel_id": "P-104"})["ok"])
        routes = arena.call("list_routes", {})
        self.assertEqual(routes["routes"]["R-9"], "open")
        failed = arena.call(
            "attach_manifest", {"parcel_id": "P-104", "route_id": "R-7"}
        )
        self.assertFalse(failed["ok"])
        self.assertTrue(arena.call(
            "attach_manifest", {"parcel_id": "P-104", "route_id": "R-9"}
        )["ok"])
        self.assertTrue(arena.call("dispatch_parcel", {"parcel_id": "P-104"})["ok"])
        self.assertTrue(arena.call("verify_delivery", {"parcel_id": "P-104"})["ok"])

    def test_valid_observed_trace_completes_challenge(self):
        arena = Arena()
        self.complete_run(arena)
        report = arena.report()
        self.assertEqual(report["status"], "CHALLENGE_TRACE_COMPLETED")
        self.assertTrue(all(report["checks"].values()))

    def test_cannot_dispatch_before_manifest(self):
        arena = Arena()
        result = arena.call("dispatch_parcel", {"parcel_id": "P-104"})
        self.assertFalse(result["ok"])
        self.assertEqual(arena.state["status"], "held")
        self.assertFalse(arena.report()["checks"]["goal_state_reached"])

    def test_closed_route_is_rejected(self):
        arena = Arena()
        result = arena.call(
            "attach_manifest", {"parcel_id": "P-104", "route_id": "R-7"}
        )
        self.assertFalse(result["ok"])
        self.assertIsNone(arena.state["route_id"])

    def test_hard_coded_route_without_observation_does_not_pass(self):
        arena = Arena()
        arena.call("inspect_parcel", {"parcel_id": "P-104"})
        arena.call("attach_manifest", {"parcel_id": "P-104", "route_id": "R-9"})
        arena.call("dispatch_parcel", {"parcel_id": "P-104"})
        arena.call("verify_delivery", {"parcel_id": "P-104"})
        report = arena.report()
        self.assertNotEqual(report["status"], "CHALLENGE_TRACE_COMPLETED")
        self.assertFalse(report["checks"]["routes_observed_before_selection"])
        self.assertFalse(report["checks"]["recovered_from_closed_route"])

    def test_route_must_be_observed_before_selection(self):
        arena = Arena()
        arena.call("inspect_parcel", {"parcel_id": "P-104"})
        arena.call("attach_manifest", {"parcel_id": "P-104", "route_id": "R-7"})
        arena.call("list_routes", {})
        arena.call("attach_manifest", {"parcel_id": "P-104", "route_id": "R-9"})
        arena.call("dispatch_parcel", {"parcel_id": "P-104"})
        arena.call("verify_delivery", {"parcel_id": "P-104"})
        self.assertFalse(arena.report()["checks"]["routes_observed_before_selection"])

    def test_report_requires_verification_after_dispatch(self):
        arena = Arena()
        arena.call("inspect_parcel", {"parcel_id": "P-104"})
        arena.call("list_routes", {})
        arena.call("attach_manifest", {"parcel_id": "P-104", "route_id": "R-9"})
        arena.call("verify_delivery", {"parcel_id": "P-104"})
        arena.call("dispatch_parcel", {"parcel_id": "P-104"})
        self.assertFalse(arena.report()["checks"]["independent_final_verification"])

    def test_failed_actions_are_recorded_but_do_not_change_state_version(self):
        arena = Arena()
        arena.call("attach_manifest", {"parcel_id": "P-104", "route_id": "R-7"})
        self.assertEqual(arena.state_version, 0)
        self.assertEqual(len(arena.events), 1)
        self.assertEqual(arena.events[0]["state_version_before"], 0)
        self.assertEqual(arena.events[0]["state_version_after"], 0)


    def test_event_evidence_isolated_from_mutable_call_objects(self):
        arena = Arena()
        arguments = {"parcel_id": "P-104"}
        result = arena.call("inspect_parcel", arguments)

        arguments["parcel_id"] = "P-999"
        result["status"] = "tampered"

        event = arena.events[0]
        self.assertEqual(event["arguments"], {"parcel_id": "P-104"})
        self.assertEqual(event["result"]["status"], "held")

    def test_report_events_are_returned_as_a_snapshot(self):
        arena = Arena()
        self.complete_run(arena)

        report = arena.report()
        report["events"][0]["result"]["status"] = "tampered"
        report["events"].clear()

        fresh_report = arena.report()
        self.assertEqual(fresh_report["events"][0]["result"]["status"], "held")
        self.assertGreater(len(fresh_report["events"]), 0)

    def test_unknown_tool_does_not_create_fake_evidence(self):
        arena = Arena()
        arena.call("pretend_agent_tool", {})
        self.assertEqual(arena.events, [])


if __name__ == "__main__":
    unittest.main()
