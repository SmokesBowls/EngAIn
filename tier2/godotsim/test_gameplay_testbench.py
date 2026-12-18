"""
test_gameplay_testbench.py -- TP and resource costs, the turn step and Test Bench values, end to end:
real gateway (AP rules) -> dispatcher -> queue -> tick boundary (_execute_command) -> snapshot.

Every number below is a TEST-ONLY PLACEHOLDER chosen to exercise the mechanics. None is an approved
gameplay value (owner 2026-12-15: exact action costs remain open).
"""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from unittest.mock import patch

from tier1.engainos.aproom import gameplay_balance as gb
from tier2.godotsim import runtime_core
from tier2.godotsim.combat_test_support import exact_damage_rows, fighter_fields
from tier2.godotsim.runtime_gateway import RuntimeGateway

SID = "scene.testbench.fixture"
OPERATOR = {"reality_mode": "DRAFT", "actor_authority_tier": 2, "actor_id": "owner"}
AGENT = {"reality_mode": "DRAFT", "actor_authority_tier": 1, "actor_id": "agent"}


def placeholder_config(*rows, config_id="PLACEHOLDER mechanics check"):
    return {"schema": gb.CONFIG_SCHEMA, "test_only": True, "config_id": config_id,
            "overrides": [{"key": f"r{i}", "parameter": p, "scope": s, "target": t, "value": v}
                          for i, (p, s, t, v) in enumerate(rows)]}


BASE = placeholder_config(
    ("tp.capacity", "global", "", 1),
    ("tp.capacity", "side", "enemy", 2),
    ("action.basic_attack.tp_cost", "global", "", 1),
    ("action.basic_attack.cost.resource.stamina", "global", "", 3),
    ("resource.stamina.recovery_per_turn", "global", "", 2),
    *exact_damage_rows(),  # combat values: every hit lands for exactly the ability's power (1 below)
)


class TestBenchRuntimeCase(unittest.TestCase):
    def setUp(self):
        self.log = tempfile.NamedTemporaryFile(suffix=".log", delete=False).name
        self.env = patch.dict(os.environ, {runtime_core.EngAInRuntime.TESTBENCH_LOG_ENV: self.log})
        self.env.start()
        with patch.object(runtime_core.EngAInRuntime, "_simulation_loop", lambda self: None):
            self.rt = runtime_core.EngAInRuntime()
        self.rt.scene_manager.load_scene({
            "scene_id": SID,
            "entities": [{"id": "hero", "health": 5.0, "max_health": 100.0},
                         {"id": "brute", "health": 100.0, "max_health": 100.0}],
            "=segments": [{"type": "narration", "text": "Test fixture."}],
        }, activate=True, override_id=SID)
        ents = self.rt.snapshot["entities"]
        ents["hero"].update(side="player", resources={"resource.stamina": {"current": 4.0, "max": 6.0}},
                            **fighter_fields(power=1))
        ents["brute"].update(side="enemy", resources={"resource.stamina": {"current": 10.0, "max": 10.0}},
                             **fighter_fields(power=1))
        self.gate = RuntimeGateway(self.rt, self.rt.command_dispatcher)

    def tearDown(self):
        self.env.stop()
        os.unlink(self.log)

    def submit(self, body, who=OPERATOR):
        return self.gate.submit({**body, **who})

    def step(self):
        self.rt._internal_clock_enabled = True
        self.rt.tick(0.0)

    def attack(self, source="hero", target="brute", who=AGENT):
        return self.submit({"command": "combat/damage", "source": source, "target": target}, who)

    def tp(self, eid):
        return self.rt.snapshot["entities"][eid].get("resources", {}).get(gb.TP, {}).get("current")

    def stamina(self, eid):
        return self.rt.snapshot["entities"][eid]["resources"]["resource.stamina"]["current"]

    def load(self, config=BASE):
        decision = self.submit({"command": "testbench/apply", "config": config})
        self.assertTrue(decision.accepted, decision.reason)
        self.step()
        return decision

    def events(self, kind):
        return [e for e in self.rt.snapshot["events"] if e.get("type") == kind]


class TestNoValuesNoRules(TestBenchRuntimeCase):
    def test_without_any_values_attacks_cost_nothing_and_resolve_nothing(self):
        # No cost values: the gateway has nothing to refuse. No combat values: EngAIn can't resolve damage, so the
        # attack is refused at the tick (2026-12-17: a client no longer supplies the amount) and nothing is spent.
        self.assertTrue(self.attack().accepted)
        self.step()
        self.assertEqual(self.stamina("hero"), 4.0)
        self.assertEqual(self.rt.snapshot["entities"]["brute"]["health"], 100.0)
        self.assertIn("combat values not configured", self.events("gameplay/action_refused")[-1]["reasons"][0])


class TestTestBench(TestBenchRuntimeCase):
    def test_apply_waits_for_the_tick_boundary(self):
        decision = self.submit({"command": "testbench/apply", "config": BASE})
        self.assertEqual(decision.result["status"], "queued")
        self.assertNotIn("gameplay_test_bench", self.rt.snapshot)
        self.step()
        self.assertEqual(self.rt.snapshot["gameplay_test_bench"]["revision"], decision.result["revision"])

    def test_agent_tier_cannot_change_test_values(self):
        decision = self.submit({"command": "testbench/apply", "config": BASE}, AGENT)
        self.assertFalse(decision.accepted)
        self.assertIn("tier 2", decision.reason)

    def test_invalid_config_is_refused_with_every_error(self):
        bad = placeholder_config(("tp.capacity", "global", "", -1),
                                 ("action.fireball.tp_cost", "global", "", 1),
                                 ("tp.capacity", "character", "", 1))
        result = self.submit({"command": "testbench/apply", "config": bad}).result
        self.assertEqual(result["status"], "invalid_test_config")
        text = "\n".join(result["errors"])
        self.assertIn("negative", text)
        self.assertIn("not a registered action", text)
        self.assertIn("needs a target id", text)
        self.assertNotIn("gameplay_test_bench", self.rt.snapshot)

    def test_turn_refills_tp_by_scope_and_recovers_stamina(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        self.assertEqual(self.tp("hero"), 1)
        self.assertEqual(self.tp("brute"), 2)          # side override beats global
        self.assertEqual(self.stamina("hero"), 6.0)    # 4 + 2, capped at max 6

    def test_attack_spends_tp_and_stamina_together(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        self.assertTrue(self.attack().accepted)
        self.step()
        self.assertEqual(self.tp("hero"), 0)
        self.assertEqual(self.stamina("hero"), 3.0)
        action = self.events("gameplay/action")[-1]
        self.assertEqual(action["test_config"]["revision"], self.rt.snapshot["gameplay_test_bench"]["revision"])

    def test_low_health_hero_can_attack(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        self.assertEqual(self.rt.snapshot["entities"]["hero"]["health"], 5.0)
        self.assertTrue(self.attack().accepted)

    def test_short_resource_refuses_and_spends_nothing(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        self.rt.snapshot["entities"]["hero"]["resources"]["resource.stamina"]["current"] = 2.0
        decision = self.attack()
        self.assertFalse(decision.accepted)
        self.assertIn("resource.stamina", decision.reason)
        self.assertEqual(self.tp("hero"), 1)   # TP was enough but is not partly spent

    def test_second_queued_attack_is_rechecked_at_the_boundary(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        self.assertTrue(self.attack().accepted)
        self.assertTrue(self.attack().accepted)   # both pass at submit: nothing spent yet
        self.step()
        self.assertEqual(self.tp("hero"), 0)
        self.assertEqual(self.stamina("hero"), 3.0)  # the second spent nothing
        refused = self.events("gameplay/action_refused")
        self.assertEqual(len(refused), 1)
        self.assertEqual(self.rt.snapshot["entities"]["brute"]["health"], 99.0)

    def test_authored_min_health_applies_only_to_its_action(self):
        self.load(placeholder_config(("action.basic_attack.min_health", "character", "hero", 10)))
        decision = self.attack()
        self.assertFalse(decision.accepted)
        self.assertIn("at least 10 HP", decision.reason)
        self.assertTrue(self.attack(source="brute", target="hero").accepted)

    def test_results_name_their_config_in_the_log(self):
        self.load()
        self.submit({"command": "turn/advance"}, AGENT)
        self.step()
        with open(self.log, encoding="utf-8") as fh:
            rows = [json.loads(line) for line in fh]
        self.assertTrue(rows)
        self.assertTrue(all(r["test_config"]["config_id"] == BASE["config_id"] for r in rows))

    def test_clear_returns_to_production(self):
        self.load()
        self.submit({"command": "testbench/clear"})
        self.step()
        self.assertNotIn("gameplay_test_bench", self.rt.snapshot)
        self.assertEqual(self.events("gameplay/test_bench_cleared")[-1]["test_config"]["config_id"],
                         BASE["config_id"])

    def test_values_survive_scene_activation(self):
        self.load()
        self.rt.scene_manager.load_scene({"scene_id": "scene.other", "entities": [],
                                          "=segments": [{"type": "narration", "text": "x"}]},
                                         activate=True, override_id="scene.other",
                                         expected_activation=self.rt.scene_manager.current_activation())
        self.assertIn("gameplay_test_bench", self.rt.snapshot)


class TestPureRules(unittest.TestCase):
    def test_production_file_is_never_a_test_config(self):
        self.assertNotEqual(gb.load_production().get("schema"), gb.CONFIG_SCHEMA)

    def test_revision_follows_content(self):
        _, a = gb.validate_config(BASE)
        changed = json.loads(json.dumps(BASE))
        changed["overrides"][0]["value"] = 2
        _, b = gb.validate_config(changed)
        self.assertNotEqual(a["revision"], b["revision"])
        self.assertEqual(gb.compare(a, b), [{"parameter": "tp.capacity", "scope": "global", "target": "",
                                            "a": 1, "b": 2}])

    def test_test_only_flag_is_required(self):
        errors, _ = gb.validate_config({**BASE, "test_only": False})
        self.assertTrue(any("never production" in e for e in errors))

    def test_tp_has_no_fixed_maximum(self):
        errors, _ = gb.validate_config(placeholder_config(("tp.capacity", "global", "", 12)))
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
