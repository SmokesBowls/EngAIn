"""Acceptance tests for a single, call-driven Enginality -> D18 clock path."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tier2.engionality.controlroom.bootstrap import build_runtime
from tier2.godotsim import http_handlers
from tier2.godotsim.enginality_clock_bridge import EnginalityClockBridge
from tier2.godotsim.runtime_core import EngAInRuntime


class TestEnginalityClockBridge(unittest.TestCase):
    def _d18_external(self) -> EngAInRuntime:
        with contextlib.redirect_stdout(io.StringIO()):
            runtime = EngAInRuntime(auto_start_thread=False)
        self.addCleanup(lambda: runtime.shutdown())
        return runtime

    def test_enginality_ticks_manually_step_d18_once_using_supplied_delta_time(self):
        d18 = self._d18_external()
        self.assertEqual(d18.clock_mode, "external")
        self.assertIsNone(d18.sim_thread, "external-clock D18 must not create its 60 Hz thread")
        bridge = EnginalityClockBridge(d18)

        # Keep Enginality's bootstrap anchor store test-local. The bridge relays
        # tick time only; this acceptance does not connect either runtime's saves.
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                enginality = build_runtime(
                    anchor_dir=Path(tmp),
                    with_performer=False,
                    with_logging_abi=False,
                )
                first = enginality.run_tick(pending_deltas=[], delta_time=0.25)
            self.assertTrue(bridge.after_enginality_tick(first))
            self.assertEqual(d18._tick_counter, 1)
            self.assertAlmostEqual(d18.snapshot["world"]["time"], 0.25)

            with contextlib.redirect_stdout(io.StringIO()):
                second = enginality.run_tick(pending_deltas=[], delta_time=0.5)
            self.assertTrue(bridge.after_enginality_tick(second))
            self.assertEqual(d18._tick_counter, 2)
            self.assertAlmostEqual(d18.snapshot["world"]["time"], 0.75)

            with self.assertRaisesRegex(ValueError, "duplicate or out-of-order"):
                bridge.after_enginality_tick(second)
            self.assertEqual(d18._tick_counter, 2, "a replay must not double-step D18")

    def test_breached_enginality_tick_does_not_advance_d18(self):
        d18 = self._d18_external()
        bridge = EnginalityClockBridge(d18)
        failed_tick = SimpleNamespace(
            tick_id=1,
            delta_time=0.2,
            breached=True,
            snapshot_out=None,
        )

        self.assertFalse(bridge.after_enginality_tick(failed_tick))
        self.assertEqual(d18._tick_counter, 0)
        self.assertEqual(d18.snapshot["world"]["time"], 0.0)
        self.assertEqual(bridge.last_tick_id, 1)

    def test_dual_clock_configuration_is_rejected(self):
        # The default D18 configuration owns its internal timer; neither the
        # external step API nor the Enginality bridge may also drive it.
        with contextlib.redirect_stdout(io.StringIO()):
            d18 = EngAInRuntime(auto_start_thread=True)
        try:
            self.assertEqual(d18.clock_mode, "internal")
            self.assertIsNotNone(d18.sim_thread)
            with self.assertRaisesRegex(ValueError, "auto_start_thread=False"):
                EnginalityClockBridge(d18)
            with self.assertRaisesRegex(RuntimeError, "auto_start_thread=False"):
                d18.external_step(0.01)
        finally:
            with contextlib.redirect_stdout(io.StringIO()):
                d18.shutdown()

    def test_external_mode_rejects_fixed_clock_tick_api(self):
        d18 = self._d18_external()
        with self.assertRaisesRegex(RuntimeError, "use external_step"):
            d18.tick()
        self.assertEqual(d18._tick_counter, 0)

    def test_external_mode_keeps_http_commands_queued_until_clock_step(self):
        d18 = self._d18_external()
        bridge = EnginalityClockBridge(d18)
        executed = []
        d18._execute_command = executed.append
        command = {"command": "acceptance_probe"}
        d18.add_command(command)

        with self.assertRaisesRegex(RuntimeError, "drained by external_step"):
            d18.drain_commands()
        self.assertEqual(executed, [])
        self.assertEqual(d18.command_queue, [command])

        context = SimpleNamespace(
            tick_id=1,
            delta_time=0.1,
            breached=False,
            snapshot_out=object(),
        )
        self.assertTrue(bridge.after_enginality_tick(context))
        self.assertEqual(executed, [command])
        self.assertEqual(d18.command_queue, [])

    def test_http_command_failsafe_does_not_drain_external_clock_queue(self):
        runtime = SimpleNamespace(
            scene_manager=object(),
            sim_thread=None,
            clock_mode="external",
            drain_commands=Mock(),
        )
        handler = object.__new__(http_handlers.RuntimeHTTPHandler)
        handler.runtime = runtime
        handler._send_json = Mock(return_value="response")
        gateway = Mock()
        gateway.submit.return_value = SimpleNamespace(
            accepted=True,
            result={"status": "queued"},
        )

        with patch("tier2.godotsim.http_handlers.CommandDispatcher") as dispatcher_cls, \
             patch("tier2.godotsim.runtime_gateway.RuntimeGateway", return_value=gateway):
            self.assertEqual(handler._handle_command({"command": "move_entity"}), "response")

        runtime.drain_commands.assert_not_called()
        handler._send_json.assert_called_once()


if __name__ == "__main__":
    unittest.main()
