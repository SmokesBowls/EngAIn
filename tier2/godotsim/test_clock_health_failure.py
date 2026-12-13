"""A dead opt-in host clock must be visible in logs and /health."""

from __future__ import annotations

import contextlib
import io
import unittest

from tier2.godotsim import sim_runtime
from tier2.godotsim.http_handlers import RuntimeHTTPHandler


class CrashingHostLoop:
    def run_forever(self) -> None:
        raise ValueError("synthetic non-RuntimeError tick failure")


class ReturningHostLoop:
    def run_forever(self) -> None:
        return None


class TestClockHealthFailure(unittest.TestCase):
    def test_non_runtime_error_marks_clock_fatal_and_health_unhealthy(self):
        runtime = sim_runtime._build_engain_runtime(engionality_clock=True)
        try:
            log = io.StringIO()
            with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
                sim_runtime._run_enginality_host_loop(
                    runtime,
                    CrashingHostLoop(),
                    runtime.enginality_clock_stop_requested,
                )

            self.assertIn("[CLOCK] FATAL: host loop stopped", log.getvalue())
            self.assertIn("ValueError: synthetic non-RuntimeError tick failure", log.getvalue())
            self.assertEqual(runtime.clock_status["state"], "stopped")
            self.assertFalse(runtime.clock_status["running"])
            self.assertFalse(runtime.clock_status["ok"])

            handler = object.__new__(RuntimeHTTPHandler)
            handler.path = "/health"
            handler.runtime = runtime
            response = {}
            handler._send_json = lambda status, payload: response.update(status=status, payload=payload)
            handler.do_GET()

            self.assertEqual(response["status"], 200)
            self.assertFalse(response["payload"]["ok"])
            self.assertEqual(response["payload"]["clock"]["mode"], "engionality")
            self.assertEqual(response["payload"]["clock"]["state"], "stopped")
            self.assertFalse(response["payload"]["clock"]["running"])
            self.assertFalse(response["payload"]["clock"]["ok"])
            self.assertIn("ValueError", response["payload"]["clock"]["error"])
        finally:
            runtime.shutdown()

    def test_requested_shutdown_is_not_logged_as_fatal(self):
        runtime = sim_runtime._build_engain_runtime(engionality_clock=True)
        runtime.enginality_clock_stop_requested.set()
        log = io.StringIO()
        try:
            with contextlib.redirect_stdout(log):
                sim_runtime._run_enginality_host_loop(
                    runtime,
                    ReturningHostLoop(),
                    runtime.enginality_clock_stop_requested,
                )
            self.assertNotIn("[CLOCK] FATAL", log.getvalue())
            self.assertEqual(runtime.clock_status["state"], "stopped")
            self.assertTrue(runtime.clock_status["ok"])
        finally:
            runtime.shutdown()


if __name__ == "__main__":
    unittest.main()
