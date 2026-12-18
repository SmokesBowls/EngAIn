"""
test_gateway_combat_rules.py -- Regression tests: the 8080 gateway must apply
the gameplay AP rules to the live /combat/damage request.

The live route sends an attack intent, source/target/action_id
(tier1/engainos/runtime_client.py); EngAIn resolves the damage at the tick.
The gateway presents the request to the AP rules as an attack (attacker/target/
action_id). Before the 2026-12-15 fix the rules saw the raw request, no rule
matched and every attack was dispatched. Since 2026-12-17 a client-supplied
damage amount is refused (rule_attack_is_intent_only).
"""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from unittest import mock

from tier2.godotsim import sim_runtime
from tier2.godotsim.command_dispatcher import combat_action_intent
from tier2.godotsim.http_handlers import RuntimeHTTPHandler
from tier2.godotsim.runtime_core import EngAInRuntime

IDENTITY = {"actor_id": "test", "actor_authority_tier": 1, "reality_mode": "DRAFT"}


class TestGatewayCombatRules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runtime = EngAInRuntime()
        RuntimeHTTPHandler.runtime = cls.runtime
        sim_runtime._install_live_edit_shims(RuntimeHTTPHandler, cls.runtime)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), RuntimeHTTPHandler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.combat = mock.Mock(damage_queue=[])
        # Accepted damage is queued for the simulation thread; capture it here
        # so the live sim loop cannot race the assertions.
        self.add_command = mock.Mock()
        self._patches = [
            mock.patch.object(self.runtime, "combat", self.combat),
            mock.patch.object(self.runtime, "add_command", self.add_command),
            mock.patch.dict(self.runtime.snapshot, {
                "entities": {"weak": {"health": 5.0}, "guard": {"health": 50.0},
                             "fallen": {"health": 0.0, "alive": False}},
            }),
        ]
        for p in self._patches:
            p.start()

    def tearDown(self):
        for p in reversed(self._patches):
            p.stop()

    def _damage(self, source, target, **extra):
        body = {"source": source, "target": target, **extra, **IDENTITY}
        req = urllib.request.Request(self.base + "/combat/damage", data=json.dumps(body).encode(),
                                     method="POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"{}")
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read() or b"{}")

    def test_low_health_attacker_may_still_attack(self):
        # Owner 2026-12-15: low HP alone never blocks an attack; no universal minimum.
        status, _ = self._damage("weak", "guard")
        self.assertEqual(status, 200)
        self.add_command.assert_called_once()

    def test_dead_attacker_is_rejected_before_dispatch(self):
        status, body = self._damage("fallen", "guard")
        self.assertEqual(status, 403)
        self.assertEqual(body.get("error"), "governance_rejected")
        self.assertIn("dead actor cannot act", body.get("reason", ""))
        self.add_command.assert_not_called()

    def test_self_attack_is_rejected_before_dispatch(self):
        status, body = self._damage("guard", "guard")
        self.assertEqual(status, 403)
        self.assertIn("Cannot attack yourself", body.get("reason", ""))
        self.add_command.assert_not_called()

    def test_valid_attack_is_queued_unchanged(self):
        status, _ = self._damage("guard", "weak", action_id="action.basic_attack")
        self.assertEqual(status, 200)
        self.add_command.assert_called_once()
        queued = self.add_command.call_args.args[0]
        self.assertEqual(queued["command"], "combat/damage")
        self.assertEqual(combat_action_intent(queued),
                         {"source": "guard", "target": "weak", "action_id": "action.basic_attack"})

    def test_client_damage_is_refused_before_dispatch(self):
        for field in ("damage", "amount"):
            status, body = self._damage("guard", "weak", **{field: 7})
            self.assertEqual(status, 403)
            self.assertIn(f"client may not set {field}", body.get("reason", ""))
        self.add_command.assert_not_called()


    def test_missing_ap_checker_rejects_before_dispatch(self):
        from tier2.godotsim import runtime_gateway as gateway

        with mock.patch.object(gateway, "_HAS_COMPLEX_RULES", False):
            status, body = self._damage("guard", "weak")

        self.assertEqual(status, 403)
        self.assertEqual(body.get("error"), "governance_rejected")
        self.assertIn("AP rule checker unavailable", body.get("reason", ""))
        self.add_command.assert_not_called()

    def test_ap_checker_exception_rejects_before_dispatch(self):
        from tier2.godotsim import runtime_gateway as gateway

        with (
            mock.patch.object(gateway, "_HAS_COMPLEX_RULES", True),
            mock.patch.object(
                gateway,
                "check_complex_rules",
                side_effect=RuntimeError("SIMULATED_AP_FAILURE"),
            ),
        ):
            status, body = self._damage("guard", "weak")

        self.assertEqual(status, 403)
        self.assertEqual(body.get("error"), "governance_rejected")
        self.assertIn("AP rule validation failed", body.get("reason", ""))
        self.add_command.assert_not_called()


if __name__ == "__main__":
    unittest.main()
