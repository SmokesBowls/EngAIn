"""Experimental arena match: legality, costs, death, termination, determinism and isolation."""
import copy
import random
import unittest

from tier2.godotsim import arena_match as am
from tier2.godotsim.kernels import combat_resolve_mr as cr

COEF = {"hp_per_con": 10, "hp_per_str": 5, "stamina_per_end": 10, "stamina_per_con": 2,
        "hit_base_pct": 75, "hit_per_point_pct": 2, "hit_min_pct": 5, "hit_max_pct": 95,
        "evasion_per_agi_pct": 1.5, "evasion_per_per_pct": 0.5, "evasion_max_pct": 80,
        "crit_per_per_pct": 0.8, "crit_per_agi_pct": 0.2, "crit_min_pct": 1, "crit_max_pct": 50,
        "crit_mult_base": 1.5, "crit_mult_per_str": 0.02, "raw_per_str": 1, "con_mitigation_k": 100,
        "wil_resist_mult": 1.2, "wil_resist_k": 40, "wil_resist_max_pct": 75, "min_damage": 1}
SETTINGS = {"initiative": "agi_desc", "initiative_tie": "seeded_random", "resist_combination": "sequential",
            "evasion_roll": False, "crit_applies": "raw", "armor_applies_to": ["physical"],
            "con_mitigation_applies_to": ["physical"], "turn_cap": 50}
SETTING_ROWS = {**SETTINGS, "evasion_roll": "no"}


def fighter(cid, side, agi=10, power=28.0, armor=0.0):
    attrs = {k: 10.0 for k in ("STR", "AGI", "CON", "PER", "INT", "WIL", "END")}
    attrs["AGI"] = agi
    return {"id": cid, "side": side, "attributes": attrs, "armor": armor, "resist": {},
            "abilities": {"action.basic_attack": {"kind": "physical", "power": power}}}


def bench(tp_capacity=None, tp_cost=None, turn_cap=None, drop=()):
    rows = [{"key": k, "parameter": f"combat.{k}", "scope": "global", "target": "", "value": v}
            for k, v in COEF.items() if k not in drop]
    rows += [{"key": k, "parameter": f"arena.{k}", "scope": "global", "target": "",
              "value": turn_cap if k == "turn_cap" and turn_cap else v} for k, v in SETTING_ROWS.items()]
    if tp_capacity is not None:
        rows.append({"key": "cap", "parameter": "tp.capacity", "scope": "global", "target": "", "value": tp_capacity})
    if tp_cost is not None:
        rows.append({"key": "cost", "parameter": "action.basic_attack.tp_cost", "scope": "global", "target": "",
                     "value": tp_cost})
    return {"schema": "engain.gameplay_test_config.v1", "test_only": True, "config_id": "arena test", "overrides": rows}


def match(**kw):
    m = {"seed": 7, "test_bench": bench(3, 1),
         "combatants": [fighter("a", "player", agi=12), fighter("b", "enemy")]}
    m.update(kw)
    return m


NO_PROD = {"values": []}


class ResolveHit(unittest.TestCase):
    def test_physical_pipeline_matches_spec_example(self):
        # math spec Scenario B: (40 - 5) * (1 - 20/120) = 29.17 when the hit lands without a crit
        att = {"attributes": {"STR": 0, "AGI": 10, "CON": 10, "PER": 12, "INT": 10, "WIL": 10, "END": 10}}
        dfn = {"attributes": {"STR": 22, "AGI": 15, "CON": 20, "PER": 14, "INT": 10, "WIL": 14, "END": 18}, "armor": 5}
        coef = {**COEF, "crit_max_pct": 0, "crit_min_pct": 0, "hit_min_pct": 100, "hit_max_pct": 100}
        h = cr.resolve_hit(att, dfn, {"action_id": "x", "kind": "physical", "power": 40}, coef, SETTINGS, random.Random(0))
        self.assertEqual(h["outcome"], "hit")
        self.assertAlmostEqual(h["amount"], 29.1667, places=3)

    def test_magic_skips_armor_and_uses_resistance(self):
        a = {"attributes": {k: 10.0 for k in ("STR", "AGI", "CON", "PER", "INT", "WIL", "END")}}
        d = {"attributes": dict(a["attributes"], WIL=40), "armor": 50, "resist": {"fire": 0.5}}
        coef = {**COEF, "crit_max_pct": 0, "crit_min_pct": 0, "hit_min_pct": 100, "hit_max_pct": 100}
        ab = {"action_id": "x", "kind": "magic", "power": 100, "element": "fire"}
        seq = cr.resolve_hit(a, d, ab, coef, SETTINGS, random.Random(0))
        self.assertAlmostEqual(seq["resist"]["wil"], 0.6)            # 40*1.2/80
        self.assertAlmostEqual(seq["amount"], 100 * 0.5 * 0.4)       # sequential, armor ignored for magic
        hi = cr.resolve_hit(a, d, ab, coef, {**SETTINGS, "resist_combination": "highest"}, random.Random(0))
        self.assertAlmostEqual(hi["amount"], 40.0)


class Match(unittest.TestCase):
    def test_someone_wins_by_hp_zero(self):
        r = am.run_match(match(), production=NO_PROD)
        self.assertEqual(r["result"]["reason"], "last side standing")
        loser = [e for e in r["final"].values() if not e["alive"]]
        self.assertEqual(len(loser), 1)
        self.assertEqual(loser[0]["health"], 0)
        self.assertTrue(any(a["type"] == "entity_died" for e in r["log"] if e["type"] == "action" for a in e["alerts"]))

    def test_reproducible_and_seed_sensitive(self):
        a, b = am.run_match(match(), production=NO_PROD), am.run_match(match(), production=NO_PROD)
        self.assertEqual(a, b)
        self.assertNotEqual(a["log"], am.run_match(match(seed=8), production=NO_PROD)["log"])

    def test_tp_spent_and_limits_actions(self):
        r = am.run_match(match(), production=NO_PROD)
        first_turn = [e for e in r["log"] if e["type"] == "action" and e["turn"] == 1]
        self.assertEqual(sum(e["actor"] == "a" for e in first_turn), 3)  # 3 TP, 1 TP each
        self.assertEqual(first_turn[0]["spent"], {"resource.tp": 1.0})
        self.assertEqual(first_turn[0]["actor"], "a")                    # higher AGI first

    def test_unaffordable_actions_end_in_draw(self):
        r = am.run_match(match(test_bench=bench(0, 1, turn_cap=3)), production=NO_PROD)
        self.assertEqual(r["result"], {"winner_side": None, "reason": "turn_cap", "turns": 3, "winners": []})
        self.assertFalse([e for e in r["log"] if e["type"] == "action"])

    def test_controller_cannot_pick_illegal_action(self):
        def cheat(view, actor, legal):
            return {"action_id": "action.basic_attack", "target": actor, "costs": {}, "origins": {}}
        r = am.run_match(match(test_bench=bench(3, 1, turn_cap=1)), controller=cheat, production=NO_PROD)
        self.assertTrue(all(e["type"] != "action" for e in r["log"]))
        self.assertEqual([e["type"] for e in r["log"]].count("refused"), 2)

    def test_input_untouched(self):
        m = match()
        before = copy.deepcopy(m)
        am.run_match(m, production=NO_PROD)
        self.assertEqual(m, before)

    def test_bad_test_bench_refused(self):
        with self.assertRaises(ValueError):
            am.run_match(match(test_bench={"schema": "nope"}), production=NO_PROD)

    def test_missing_combat_value_refused_not_filled(self):
        with self.assertRaises(ValueError) as cm:
            am.run_match(match(test_bench=bench(3, 1, drop=("crit_mult_base",))), production=NO_PROD)
        self.assertIn("combat.crit_mult_base", str(cm.exception))

    def test_resources_recorded(self):
        r = am.run_match(match(), production=NO_PROD)
        first = next(e for e in r["log"] if e["type"] == "action")
        self.assertEqual(first["resources_after"], {"entities/a/resources/resource.tp/current": 2.0})
        self.assertIn("start", r["log"][0])


def certain(coef):
    return {**coef, "crit_max_pct": 0, "crit_min_pct": 0, "hit_min_pct": 100, "hit_max_pct": 100}


class ChainIntegration(unittest.TestCase):
    """Elemental abilities: Battletest's chain applies element resistance once; this pipeline never repeats it."""
    A = {"attributes": {k: 10.0 for k in ("STR", "AGI", "CON", "PER", "INT", "WIL", "END")}}

    def target(self, chain=None, resist=None):
        return {"attributes": dict(self.A["attributes"], WIL=0), "armor": 0, "resist": resist or {}, "chain": chain}

    def test_element_resist_applied_once(self):
        ab = {"action_id": "x", "kind": "magic", "power": 100, "element": "fire"}
        h = cr.resolve_hit(self.A, self.target(resist={"fire": 0.5}), ab, certain(COEF), SETTINGS, random.Random(0))
        self.assertAlmostEqual(h["amount"], 50.0)                       # WIL 0: only the chain's 50% resist
        self.assertEqual(h["chain"]["after"]["elements"], ["fire"])
        for how in ("additive", "highest"):                             # combination can't re-apply it
            h2 = cr.resolve_hit(self.A, self.target(resist={"fire": 0.5}), ab, certain(COEF),
                                {**SETTINGS, "resist_combination": how}, random.Random(0))
            self.assertAlmostEqual(h2["amount"], 50.0)

    def test_reaction_and_final_infliction(self):
        fire = {"action_id": "f", "kind": "magic", "power": 0, "element": "fire", "ongoing": 50}
        water = {"action_id": "w", "kind": "magic", "power": 0, "element": "water"}
        h1 = cr.resolve_hit(self.A, self.target(), {**fire, "power": 10}, certain(COEF), SETTINGS, random.Random(0))
        h2 = cr.resolve_hit(self.A, self.target(chain=h1["chain"]["after"]), {**water, "power": 10},
                            certain(COEF), SETTINGS, random.Random(0))
        self.assertEqual(h2["chain"]["after"]["state"], "Steam")       # author-confirmed Fire -> Water
        self.assertAlmostEqual(h2["amount"], 10 + 50 * 1.02, delta=0.41)  # hit + Fire's ongoing at +2%, + 2-4% bonus

    def test_unknown_element_refused(self):
        snap = {"entities": {"a": {**self.A, "abilities": {"x": {"kind": "magic", "power": 1, "element": "void"}}},
                             "b": self.target()}}
        reasons, _ = cr.resolve_action(snap, "a", "b", "x", COEF, SETTINGS, random.Random(0))
        self.assertIn("void", reasons[0])

    def test_missing_attributes_refused(self):
        snap = {"entities": {"a": {"abilities": {"x": {"kind": "physical", "power": 1}}}, "b": self.target()}}
        reasons, _ = cr.resolve_action(snap, "a", "b", "x", COEF, SETTINGS, random.Random(0))
        self.assertIn("attribute", reasons[0])


if __name__ == "__main__":
    unittest.main()
