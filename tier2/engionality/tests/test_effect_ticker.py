"""
Engionality's one clock driving ongoing effects: hit + bleeding, potion, bandage, frost (turns).

!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
!!  EVERY NUMBER AND EFFECT IN THIS FILE IS A PLACEHOLDER INVENTED FOR TESTING.      !!
!!  NOT CANON. NOT BALANCE. NOT A DEFAULT. Do not copy these values into a profile,  !!
!!  a rule note, Combat3D or Codex Runtime. The author has not set any of them.      !!
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
"""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tier2.engionality.controlroom.bootstrap import build_runtime  # noqa: E402
from tier2.engionality.controlroom.runtime_loop import Delta  # noqa: E402

PLACEHOLDER = "PLACEHOLDER -- invented test number, NOT canon, NOT balance"

# PLACEHOLDER values, all of them.
PLACEHOLDER_HP_MAX = 100
PLACEHOLDER_BLOOD_MAX = 50
PLACEHOLDER_HIT = -5
PLACEHOLDER_BLEED_PER_SECOND = -2
PLACEHOLDER_POTION_HP = 20
PLACEHOLDER_FROST_PER_TURN = -3
PLACEHOLDER_FROST_TURNS = 2

PLACEHOLDER_BLEEDING = {
    "unit": "seconds", "every": 1, "remaining": None, "placeholder": PLACEHOLDER,
    "changes": [{"path": ["resources", "blood_volume", "current"], "amount": PLACEHOLDER_BLEED_PER_SECOND, "min": 0}],
}
PLACEHOLDER_FROSTBITE = {
    "unit": "turns", "every": 1, "remaining": PLACEHOLDER_FROST_TURNS, "placeholder": PLACEHOLDER,
    "changes": [{"path": ["resources", "hp", "current"], "amount": PLACEHOLDER_FROST_PER_TURN, "min": 0}],
}


def op_delta(i, ops):
    return Delta(id=f"PLACEHOLDER_{i}", source_id="test", entity_ref="PLACEHOLDER_geralt",
                 temporal_index=0.0, temporal_scope=(0.0, 0.0), parent_ids=[], payload=ops)


G = ["entities", "PLACEHOLDER_geralt"]
HP = G + ["resources", "hp", "current"]
BLOOD = G + ["resources", "blood_volume", "current"]
BLEED = G + ["effects", "PLACEHOLDER_bleeding"]
FROST = G + ["effects", "PLACEHOLDER_frostbite"]


def at(state, path):
    for k in path:
        state = state[k]
    return state


class EffectTickerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        with contextlib.redirect_stdout(io.StringIO()):
            self.rt = build_runtime(anchor_dir=Path(self.tmp.name), with_performer=False, with_logging_abi=False)
        self.tick([op_delta("spawn", [{"op": "set", "path": G, "value": {"resources": {
            "hp": {"current": PLACEHOLDER_HP_MAX, "max": PLACEHOLDER_HP_MAX},
            "blood_volume": {"current": PLACEHOLDER_BLOOD_MAX, "max": PLACEHOLDER_BLOOD_MAX}}}}])], dt=0)

    def tearDown(self):
        self.tmp.cleanup()

    def tick(self, deltas=(), dt=1.0, turns=0):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            ctx = self.rt.run_tick(pending_deltas=list(deltas), delta_time=dt, turns_advanced=turns)
        self.assertFalse(ctx.breached, ctx.alerts)
        return ctx, err.getvalue()

    def state(self):
        return self.rt.current_snapshot.zon4d_state

    def test_hit_bleed_potion_bandage_frost_on_one_clock(self):
        # Hit: -5 HP and bleeding starts, same tick (bleeding has not fired yet: elapsed starts at 0, dt=0).
        self.tick([op_delta("hit", [
            {"op": "set", "path": HP, "value": PLACEHOLDER_HP_MAX + PLACEHOLDER_HIT},
            {"op": "set", "path": BLEED, "value": PLACEHOLDER_BLEEDING}])], dt=0)
        self.assertEqual(at(self.state(), HP), 95)
        self.assertEqual(at(self.state(), BLOOD), 50)

        # Two seconds of bleeding; every firing is announced as PLACEHOLDER.
        ctx, err = self.tick(dt=1.0)
        self.assertIn("PLACEHOLDER EFFECT FIRED", err)
        self.assertIn("NOT CANON", err)
        self.assertTrue(any(a["level"] == "PLACEHOLDER" for a in ctx.alerts))
        self.tick(dt=1.0)
        self.assertEqual(at(self.state(), BLOOD), 46)

        # Potion heals HP only; bleeding continues.
        self.tick([op_delta("potion", [{"op": "set", "path": HP, "value": min(95 + PLACEHOLDER_POTION_HP, PLACEHOLDER_HP_MAX)}])], dt=1.0)
        self.assertEqual(at(self.state(), HP), 100)
        self.assertEqual(at(self.state(), BLOOD), 44)
        self.assertIn("PLACEHOLDER_bleeding", at(self.state(), G)["effects"])

        # Bandage removes bleeding; blood stops dropping.
        self.tick([op_delta("bandage", [{"op": "delete", "path": BLEED}])], dt=1.0)
        self.tick(dt=5.0)
        self.assertEqual(at(self.state(), BLOOD), 44)

        # Frostbite counts turns on the same clock: seconds alone never fire it; it ends after 2 turns.
        self.tick([op_delta("frost", [{"op": "set", "path": FROST, "value": PLACEHOLDER_FROSTBITE}])], dt=0)
        self.tick(dt=10.0)
        self.assertEqual(at(self.state(), HP), 100)
        self.tick(dt=0, turns=1)
        self.assertEqual(at(self.state(), HP), 97)
        self.tick(dt=0, turns=1)
        self.assertEqual(at(self.state(), HP), 94)
        self.assertNotIn("PLACEHOLDER_frostbite", at(self.state(), G)["effects"])

    def test_fractional_seconds_accumulate(self):
        self.tick([op_delta("bleed", [{"op": "set", "path": BLEED, "value": PLACEHOLDER_BLEEDING}])], dt=0)
        for _ in range(5):
            self.tick(dt=0.3)  # 1.5 s total -> one firing, 0.5 s carried
        self.assertEqual(at(self.state(), BLOOD), 48)
        self.assertAlmostEqual(at(self.state(), BLEED + ["elapsed"]), 0.5)

    def test_missing_target_is_reported_not_zeroed(self):
        bad = dict(PLACEHOLDER_BLEEDING, changes=[{"path": ["resources", "barrier", "current"], "amount": -1}])
        self.tick([op_delta("bad", [{"op": "set", "path": BLEED, "value": bad}])], dt=0)
        ctx, _ = self.tick(dt=1.0)
        self.assertTrue(any("missing or not a number" in a["message"] for a in ctx.alerts))
        self.assertNotIn("barrier", at(self.state(), G)["resources"])

    def test_tick_never_changes_previous_snapshot(self):
        before = self.rt.current_snapshot
        self.tick([op_delta("hit", [{"op": "set", "path": HP, "value": 1}])], dt=0)
        self.assertEqual(at(before.zon4d_state, HP), PLACEHOLDER_HP_MAX)


if __name__ == "__main__":
    unittest.main()
