"""Single-clock handoff from an Enginality TickContext to the D18 runtime.

This bridge relays only the tick's elapsed time. It does not copy snapshots,
apply Enginality deltas to D18, or alter either runtime's persistence path.
"""

from __future__ import annotations

import threading
from typing import Any


class EnginalityClockBridge:
    """Advance a D18 runtime once for each successful external clock tick."""

    def __init__(self, d18_runtime: Any) -> None:
        if getattr(d18_runtime, "clock_mode", None) != "external":
            raise ValueError(
                "D18 must be constructed with auto_start_thread=False before "
                "Enginality can own the clock"
            )
        if getattr(d18_runtime, "sim_thread", None) is not None:
            raise ValueError("D18 internal simulation thread is active")
        if not callable(getattr(d18_runtime, "external_step", None)):
            raise TypeError("D18 runtime does not expose external_step(delta_time)")

        self.d18_runtime = d18_runtime
        self._last_tick_id: int | None = None
        self._lock = threading.Lock()

    @property
    def last_tick_id(self) -> int | None:
        return self._last_tick_id

    def after_enginality_tick(self, tick_context: Any) -> bool:
        """Relay a completed Enginality tick to D18 exactly once.

        Returns True when D18 advanced. Breached/rolled-back Enginality ticks
        are consumed but do not advance D18; their elapsed slice is deliberately
        dropped rather than carried into the next tick. Replays and out-of-order
        contexts raise ValueError; this prevents a caller retry from double-stepping.
        A missing delta_time is rejected explicitly; this bridge never guesses.
        """
        tick_id = getattr(tick_context, "tick_id", None)
        if isinstance(tick_id, bool) or not isinstance(tick_id, int) or tick_id < 1:
            raise ValueError("Enginality TickContext must have a positive integer tick_id")

        with self._lock:
            if self._last_tick_id is not None and tick_id <= self._last_tick_id:
                raise ValueError(
                    f"duplicate or out-of-order Enginality tick {tick_id}; "
                    f"last consumed tick is {self._last_tick_id}"
                )

            # Consume a rejected/rolled-back clock tick so it cannot be replayed,
            # but do not let failed Enginality state advance D18 simulation state.
            if bool(getattr(tick_context, "breached", False)):
                self._last_tick_id = tick_id
                return False

            if getattr(tick_context, "snapshot_out", None) is None:
                raise ValueError("successful Enginality TickContext has no snapshot_out")

            delta_time = getattr(tick_context, "delta_time", None)
            if delta_time is None:
                raise ValueError(
                    "Enginality TickContext.delta_time must be normalized to seconds; "
                    "the clock bridge does not guess or coerce missing time"
                )
            self.d18_runtime.external_step(delta_time)
            self._last_tick_id = tick_id
            return True
