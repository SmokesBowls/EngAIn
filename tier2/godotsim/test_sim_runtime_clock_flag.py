"""Acceptance tests for the opt-in live Enginality clock launcher flag."""

from __future__ import annotations

import contextlib
import io
import unittest
from unittest.mock import patch

from tier2.godotsim import sim_runtime


class TestSimRuntimeClockFlag(unittest.TestCase):
    def test_flag_starts_enginality_loop_without_d18_internal_thread(self):
        args = sim_runtime._parse_args(["--engionality-clock"])
        self.assertTrue(args.engionality_clock)

        with contextlib.redirect_stdout(io.StringIO()):
            d18 = sim_runtime._build_engain_runtime(args.engionality_clock)
        try:
            self.assertEqual(d18.clock_mode, "external")
            self.assertIsNone(d18.sim_thread, "D18's internal 60 Hz thread must remain off")

            with patch(
                "tier2.engionality.controlroom.bootstrap.SimpleAnchorStore",
                side_effect=AssertionError("opt-in clock must not create a disk save store"),
            ), contextlib.redirect_stdout(io.StringIO()):
                enginality, host_loop, host_thread = sim_runtime._start_enginality_clock(d18)
            try:
                self.assertTrue(host_thread.is_alive())
                self.assertIsNone(d18.sim_thread)
                self.assertIs(d18.enginality_host_loop, host_loop)
                self.assertEqual(d18.clock_status["state"], "running")
                self.assertTrue(d18.clock_status["ok"])
                self.assertIn("NOT A SAVE", enginality.anchor_store.label)
                self.assertIn("state lost on exit", enginality.anchor_store.label)
            finally:
                host_loop.stop()
                host_thread.join(timeout=3.0)
                self.assertFalse(host_thread.is_alive(), "host loop must stop cleanly")
        finally:
            with contextlib.redirect_stdout(io.StringIO()):
                d18.shutdown()

    def test_default_flag_keeps_the_existing_internal_clock(self):
        args = sim_runtime._parse_args([])
        self.assertFalse(args.engionality_clock)
        with contextlib.redirect_stdout(io.StringIO()):
            d18 = sim_runtime._build_engain_runtime(args.engionality_clock)
        try:
            self.assertEqual(d18.clock_mode, "internal")
            self.assertIsNotNone(d18.sim_thread)
        finally:
            with contextlib.redirect_stdout(io.StringIO()):
                d18.shutdown()

    def test_startup_line_names_the_active_clock_and_placeholder_cap(self):
        external = sim_runtime._clock_startup_line(True)
        internal = sim_runtime._clock_startup_line(False)
        self.assertIn("ACTIVE: Engionality host loop", external)
        self.assertIn("D18 internal 60 Hz thread OFF", external)
        self.assertIn("PLACEHOLDER_MAX_DELTA_TIME=0.25s", external)
        self.assertIn("PLACEHOLDER, NOT TUNED", external)
        self.assertIn("IN-MEMORY, NOT A SAVE, state lost on exit", external)
        self.assertIn("ACTIVE: D18 internal 60 Hz", internal)
        self.assertNotIn("Engionality host loop", internal)


if __name__ == "__main__":
    unittest.main()
