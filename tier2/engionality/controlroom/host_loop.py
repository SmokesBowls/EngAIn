"""Real-time host loop for call-driven Enginality ticks.

The host samples a monotonic clock and submits at most one variable-delta Tick
per pump. Stalled time above `max_delta_time` is intentionally discarded rather
than replayed in a catch-up burst. Pause/resume resets the clock baseline.
`tick_rate_hz=60.0` is only an engineering pacing default, not game tuning.

This module owns pacing only. It does not choose a persistence store or make
Enginality's snapshot the application's save authority.
"""

from __future__ import annotations

import math
import threading
import time
from typing import Any, Callable, Dict, List, Optional


class EnginalityHostLoop:
    """Pace Enginality ticks from real elapsed time, with pause and a stall cap.

    `pump_once()` is useful when another host owns the outer event loop;
    `run_forever()` is the simple blocking host loop. If `after_tick` is set,
    it runs after each Enginality TickContext is returned (including breached
    contexts, which a clock bridge can consume without stepping D18).
    """

    def __init__(
        self,
        runtime: Any,
        *,
        max_delta_time: float,
        tick_rate_hz: float = 60.0,
        after_tick: Optional[Callable[[Any], Any]] = None,
        monotonic: Optional[Callable[[], float]] = None,
        sleeper: Optional[Callable[[float], None]] = None,
    ) -> None:
        self.runtime = runtime
        self.after_tick = after_tick
        self.tick_rate_hz = self._positive_finite("tick_rate_hz", tick_rate_hz)
        self.max_delta_time = self._positive_finite("max_delta_time", max_delta_time)
        self.tick_period = 1.0 / self.tick_rate_hz
        self._monotonic = monotonic or time.monotonic
        self._sleep = sleeper or time.sleep

        self._lock = threading.RLock()
        self._step_lock = threading.Lock()
        self._running_event = threading.Event()
        self._paused = False
        self._running = False
        self._last_sample_time: Optional[float] = None
        self._last_delta_time: Optional[float] = None
        self._pending_deltas: List[Any] = []
        self._pending_turns = 0

    @staticmethod
    def _positive_finite(name: str, value: float) -> float:
        if isinstance(value, bool):
            raise ValueError(f"{name} must be a finite positive number")
        try:
            result = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{name} must be a finite positive number") from exc
        if not math.isfinite(result) or result <= 0.0:
            raise ValueError(f"{name} must be a finite positive number")
        return result

    @staticmethod
    def _time_value(value: float) -> float:
        if isinstance(value, bool):
            raise ValueError("monotonic clock sample must be finite")
        try:
            result = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("monotonic clock sample must be finite") from exc
        if not math.isfinite(result):
            raise ValueError("monotonic clock sample must be finite")
        return result

    @property
    def paused(self) -> bool:
        with self._lock:
            return self._paused

    @property
    def running(self) -> bool:
        with self._lock:
            return self._running

    @property
    def last_delta_time(self) -> Optional[float]:
        with self._lock:
            return self._last_delta_time

    def wait_until_running(self, timeout: Optional[float] = None) -> bool:
        """Wait for `run_forever()` to enter its active loop."""
        return self._running_event.wait(timeout)

    def queue_delta(self, delta: Any) -> None:
        """Queue a Delta for the next unpaused Enginality tick."""
        with self._lock:
            self._pending_deltas.append(delta)

    def queue_turns(self, turns: int = 1) -> None:
        """Queue completed turns for Enginality's turn-unit effects."""
        if isinstance(turns, bool) or not isinstance(turns, int) or turns < 0:
            raise ValueError("turns must be a non-negative integer")
        with self._lock:
            self._pending_turns += turns

    def pause(self) -> None:
        """Pause tick generation; elapsed pause time is not simulated later."""
        with self._lock:
            if not self._paused:
                self._paused = True
                self._last_sample_time = None

    def resume(self, now: Optional[float] = None) -> None:
        """Resume with a fresh time baseline, avoiding a pause-duration spike."""
        sample = self._time_value(self._monotonic() if now is None else now)
        with self._lock:
            if self._paused:
                self._paused = False
                self._last_sample_time = sample

    def stop(self) -> None:
        """Ask a currently-running `run_forever()` loop to return."""
        with self._lock:
            self._running = False

    def pump_once(
        self,
        *,
        now: Optional[float] = None,
        domain_views: Optional[Dict[str, Any]] = None,
    ) -> Any:
        """Sample time and, once primed, run one Enginality tick.

        The first unpaused call primes the monotonic baseline and returns None;
        the next call creates the first tick. The effective `delta_time` is
        `min(now - previous_sample, max_delta_time)`. Any excess over the cap is
        dropped. No catch-up ticks are emitted.
        """
        sample = self._time_value(self._monotonic() if now is None else now)
        with self._step_lock:
            with self._lock:
                if self._paused:
                    return None

                previous = self._last_sample_time
                if previous is None:
                    self._last_sample_time = sample
                    return None
                if sample < previous:
                    raise ValueError("monotonic clock moved backwards")

                raw_delta = sample - previous
                delta_time = min(raw_delta, self.max_delta_time)
                self._last_sample_time = sample
                self._last_delta_time = delta_time
                pending_deltas = self._pending_deltas
                self._pending_deltas = []
                turns_advanced = self._pending_turns
                self._pending_turns = 0

            # A breach returned by Enginality is still a consumed wall-clock
            # slice. It is not carried into a later tick.
            try:
                ctx = self.runtime.run_tick(
                    pending_deltas=list(pending_deltas),
                    domain_views=domain_views,
                    delta_time=delta_time,
                    turns_advanced=turns_advanced,
                )
            except BaseException:
                # A tick that never returned did not consume its queued inputs.
                # Put them ahead of anything queued concurrently during the
                # failed attempt, then let the host handle the original error.
                with self._lock:
                    self._pending_deltas = pending_deltas + self._pending_deltas
                    self._pending_turns += turns_advanced
                raise

            if self.after_tick is not None:
                self.after_tick(ctx)
            return ctx

    def run_forever(self) -> None:
        """Run the paced host loop in the calling thread until `stop()`.

        There is no catch-up burst: each iteration emits at most one tick and
        sleeps for the remainder of the target period. The host loop is opt-in;
        the application entrypoint must call this method or pump it itself.
        """
        with self._lock:
            if self._running:
                raise RuntimeError("EnginalityHostLoop is already running")
            self._running = True
            self._last_sample_time = None
            self._running_event.set()

        try:
            while self.running:
                cycle_start = self._time_value(self._monotonic())
                self.pump_once(now=cycle_start)
                elapsed = max(0.0, self._time_value(self._monotonic()) - cycle_start)
                delay = max(0.0, self.tick_period - elapsed)
                if delay:
                    self._sleep(delay)
        finally:
            with self._lock:
                self._running = False
                self._last_sample_time = None
                self._running_event.clear()
