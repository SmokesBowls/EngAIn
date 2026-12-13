"""Acceptance tests for Enginality's paced, capped, pausable host loop."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tier2.engionality.controlroom.bootstrap import build_runtime
from tier2.engionality.controlroom.host_loop import EnginalityHostLoop
from tier2.godotsim.enginality_clock_bridge import EnginalityClockBridge
from tier2.godotsim.runtime_core import EngAInRuntime


class FakeClock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = now

    def monotonic(self) -> float:
        return self.now

    def sleep(self, duration: float) -> None:
        self.now += duration


class ScriptedEnginalityRuntime:
    """Tiny driver seam for breach/drop tests; no persistent store is used."""

    def __init__(self, breach_ticks=()) -> None:
        self.tick_id = 0
        self.breach_ticks = set(breach_ticks)
        self.calls = []

    def run_tick(self, pending_deltas, domain_views=None, delta_time=None, turns_advanced=0):
        self.tick_id += 1
        self.calls.append({
            "pending_deltas": pending_deltas,
            "delta_time": delta_time,
            "turns_advanced": turns_advanced,
        })
        breached = self.tick_id in self.breach_ticks
        return SimpleNamespace(
            tick_id=self.tick_id,
            delta_time=delta_time,
            turns_advanced=turns_advanced,
            breached=breached,
            snapshot_out=None if breached else object(),
        )


class TestEnginalityHostLoop(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        with contextlib.redirect_stdout(io.StringIO()):
            self.enginality = build_runtime(
                anchor_dir=Path(self.tmp.name),
                with_performer=False,
                with_logging_abi=False,
            )
            self.d18 = EngAInRuntime(auto_start_thread=False)
        self.addCleanup(lambda: self.d18.shutdown())

        self.clock = FakeClock()
        self.bridge = EnginalityClockBridge(self.d18)
        self.loop = EnginalityHostLoop(
            self.enginality,
            max_delta_time=0.25,
            tick_rate_hz=10.0,
            after_tick=self.bridge.after_enginality_tick,
            monotonic=self.clock.monotonic,
            sleeper=self.clock.sleep,
        )

    def test_real_time_ticks_are_capped_and_pause_resets_the_baseline(self):
        self.assertIsNone(self.loop.pump_once(now=10.0), "first sample primes the clock")
        self.loop.queue_turns(2)

        first = self.loop.pump_once(now=10.1)
        self.assertAlmostEqual(first.delta_time, 0.1)
        self.assertEqual(first.turns_advanced, 2)
        self.assertEqual(self.d18._tick_counter, 1)
        self.assertAlmostEqual(self.d18.snapshot["world"]["time"], 0.1)

        # A long stall produces one capped step, not a catch-up burst.
        after_stall = self.loop.pump_once(now=13.0)
        self.assertAlmostEqual(after_stall.delta_time, 0.25)
        self.assertEqual(self.d18._tick_counter, 2)
        self.assertAlmostEqual(self.d18.snapshot["world"]["time"], 0.35)

        self.loop.pause()
        self.assertTrue(self.loop.paused)
        self.assertIsNone(self.loop.pump_once(now=100.0))
        self.assertEqual(self.d18._tick_counter, 2)

        # Resume at a fresh baseline: paused wall time is not simulated.
        self.loop.resume(now=100.0)
        resumed = self.loop.pump_once(now=100.1)
        self.assertAlmostEqual(resumed.delta_time, 0.1)
        self.assertEqual(self.d18._tick_counter, 3)
        self.assertAlmostEqual(self.d18.snapshot["world"]["time"], 0.45)

    def test_breached_tick_drops_its_time_slice(self):
        scripted = ScriptedEnginalityRuntime(breach_ticks={1})
        bridge = EnginalityClockBridge(self.d18)
        loop = EnginalityHostLoop(
            scripted,
            max_delta_time=0.2,
            after_tick=bridge.after_enginality_tick,
            monotonic=self.clock.monotonic,
            sleeper=self.clock.sleep,
        )

        self.assertIsNone(loop.pump_once(now=0.0))
        failed = loop.pump_once(now=0.1)
        self.assertTrue(failed.breached)
        self.assertEqual(self.d18._tick_counter, 0)

        accepted = loop.pump_once(now=0.15)
        self.assertFalse(accepted.breached)
        self.assertAlmostEqual(accepted.delta_time, 0.05)
        self.assertEqual(self.d18._tick_counter, 1)
        # The failed 0.1s slice was not carried forward.
        self.assertAlmostEqual(self.d18.snapshot["world"]["time"], 0.05)

    def test_run_forever_paces_in_calling_thread_until_stopped(self):
        scripted = ScriptedEnginalityRuntime()
        calls = {"sleeps": 0}
        loop_ref = {}

        def stop_after_four_sleeps(duration: float) -> None:
            self.clock.sleep(duration)
            calls["sleeps"] += 1
            if calls["sleeps"] == 4:
                loop_ref["loop"].stop()

        loop = EnginalityHostLoop(
            scripted,
            max_delta_time=0.2,
            tick_rate_hz=10.0,
            monotonic=self.clock.monotonic,
            sleeper=stop_after_four_sleeps,
        )
        loop_ref["loop"] = loop
        loop.run_forever()

        self.assertEqual(len(scripted.calls), 3)
        self.assertFalse(loop.running)
        self.assertEqual(calls["sleeps"], 4)

    def test_bridge_rejects_none_delta_time_deliberately(self):
        malformed_context = SimpleNamespace(
            tick_id=1,
            delta_time=None,
            breached=False,
            snapshot_out=object(),
        )
        with self.assertRaisesRegex(ValueError, "must be normalized to seconds"):
            self.bridge.after_enginality_tick(malformed_context)
        self.assertEqual(self.d18._tick_counter, 0)

    def test_run_tick_exception_requeues_deltas_and_turns_at_queue_front(self):
        host_ref = {}

        class FailOnceRuntime:
            def __init__(self):
                self.attempts = []

            def run_tick(self, pending_deltas, domain_views=None, delta_time=None, turns_advanced=0):
                self.attempts.append((list(pending_deltas), turns_advanced, delta_time))
                if len(self.attempts) == 1:
                    # Model inputs arriving while the failed attempt is running.
                    host_ref["loop"].queue_delta("arrived-during-failure")
                    host_ref["loop"].queue_turns(2)
                    raise RuntimeError("synthetic tick failure")
                return SimpleNamespace(
                    tick_id=1,
                    delta_time=delta_time,
                    turns_advanced=turns_advanced,
                    breached=False,
                    snapshot_out=object(),
                )

        runtime = FailOnceRuntime()
        loop = EnginalityHostLoop(
            runtime,
            max_delta_time=0.2,
            monotonic=self.clock.monotonic,
        )
        host_ref["loop"] = loop
        loop.pump_once(now=0.0)  # prime
        loop.queue_delta("original-command")
        loop.queue_turns(1)

        with self.assertRaisesRegex(RuntimeError, "synthetic tick failure"):
            loop.pump_once(now=0.1)

        # A later command arrives after the failure; retried items must remain first.
        loop.queue_delta("arrived-after-failure")
        loop.queue_turns(1)
        retry = loop.pump_once(now=0.2)

        self.assertEqual(runtime.attempts[0][0], ["original-command"])
        self.assertEqual(runtime.attempts[0][1], 1)
        self.assertEqual(runtime.attempts[1][0], [
            "original-command",
            "arrived-during-failure",
            "arrived-after-failure",
        ])
        self.assertEqual(runtime.attempts[1][1], 4)
        self.assertAlmostEqual(runtime.attempts[1][2], 0.1)
        self.assertEqual(retry.tick_id, 1)

    def test_turns_are_sent_to_enginality_not_the_d18_bridge(self):
        scripted = ScriptedEnginalityRuntime()
        bridge = EnginalityClockBridge(self.d18)
        loop = EnginalityHostLoop(
            scripted,
            max_delta_time=0.2,
            after_tick=bridge.after_enginality_tick,
            monotonic=self.clock.monotonic,
        )
        loop.pump_once(now=0.0)
        loop.queue_turns(3)
        ctx = loop.pump_once(now=0.1)

        self.assertEqual(ctx.turns_advanced, 3)
        self.assertEqual(scripted.calls[-1]["turns_advanced"], 3)
        self.assertEqual(self.d18._tick_counter, 1)
        self.assertAlmostEqual(self.d18.snapshot["world"]["time"], 0.1)


if __name__ == "__main__":
    unittest.main()
