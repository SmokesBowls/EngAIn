# controlroom/effects.py
"""
Per-tick effect processing: one step on the one Engionality clock for every
ongoing effect (bleeding, burning, frost, poison, regeneration, spell DoT).

An effect is data, not code. It lives in state at
    entities.<entity_id>.effects.<effect_id>
and looks like:
    {
        "unit": "seconds" | "turns",   # which clock advance it counts
        "every": 1,                     # seconds or turns between firings (> 0)
        "changes": [                    # applied each firing; paths are relative to the entity
            {"path": ["resources", "hp", "current"], "amount": -2, "min": 0, "max": 100}
        ],
        "remaining": 3 | None,          # firings left; None = until something removes the effect
        "elapsed": 0,                   # engine-owned accumulator; omit when authoring
        "placeholder": "<why>"          # present => every firing is reported as PLACEHOLDER
    }

Ending an effect early (a bandage stopping bleeding, water putting out burning) is an
ordinary delete delta from whatever caused it; healing that only sets HP leaves effects alone.

Invalid effects and missing or non-numeric targets are reported and skipped; a missing value
is never treated as 0.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Tuple

UNITS = ("seconds", "turns")


def _get(container: Any, path: List[Any]) -> Tuple[bool, Any]:
    for key in path:
        if not isinstance(container, dict) or key not in container:
            return False, None
        container = container[key]
    return True, container


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def tick_effects(
    state: Dict[str, Any], delta_time: float, turns: int
) -> Tuple[Dict[str, List[Dict[str, Any]]], List[Dict[str, str]]]:
    """
    Read-only over `state`. Returns (ops per entity id, notices).
    ops are ZON4D "set"/"delete" ops with absolute paths, ready for one Delta per entity.
    notices: {"level": "WARNING" | "PLACEHOLDER", "message": ...}
    """
    advance = {"seconds": max(float(delta_time), 0.0), "turns": max(int(turns), 0)}
    ops_by_entity: Dict[str, List[Dict[str, Any]]] = {}
    notices: List[Dict[str, str]] = []
    entities = state.get("entities")
    if not isinstance(entities, dict):
        return ops_by_entity, notices

    for entity_id in sorted(entities):
        entity = entities[entity_id]
        effects = entity.get("effects") if isinstance(entity, dict) else None
        if not isinstance(effects, dict):
            continue
        ops: List[Dict[str, Any]] = []
        pending: Dict[Tuple[Any, ...], float] = {}  # values already changed this tick by an earlier effect

        for effect_id in sorted(effects):
            effect = effects[effect_id]
            where = f"{entity_id}.effects.{effect_id}"
            base = ["entities", entity_id, "effects", effect_id]
            unit = effect.get("unit") if isinstance(effect, dict) else None
            every = effect.get("every") if isinstance(effect, dict) else None
            changes = effect.get("changes") if isinstance(effect, dict) else None
            remaining = effect.get("remaining") if isinstance(effect, dict) else None
            elapsed = effect.get("elapsed", 0) if isinstance(effect, dict) else None
            if (
                unit not in UNITS
                or not _is_number(every) or every <= 0
                or not isinstance(changes, list) or not changes
                or not _is_number(elapsed) or elapsed < 0
                or (remaining is not None and (not isinstance(remaining, int) or isinstance(remaining, bool) or remaining < 0))
            ):
                notices.append({"level": "WARNING", "message": f"Skipped invalid effect {where}"})
                continue

            total = round(float(elapsed) + advance[unit], 6)
            firings = int(math.floor(total / every + 1e-9))
            if remaining is not None:
                firings = min(firings, remaining)
            if firings == 0:
                if advance[unit]:
                    ops.append({"op": "set", "path": base + ["elapsed"], "value": total})
                continue

            if effect.get("placeholder"):
                notices.append({
                    "level": "PLACEHOLDER",
                    "message": f"PLACEHOLDER EFFECT FIRED x{firings}: {where} -- {effect['placeholder']} -- NOT CANON, NOT BALANCE",
                })

            for change in changes:
                rel = change.get("path") if isinstance(change, dict) else None
                amount = change.get("amount") if isinstance(change, dict) else None
                if not isinstance(rel, list) or not rel or not _is_number(amount):
                    notices.append({"level": "WARNING", "message": f"Skipped invalid change in {where}"})
                    continue
                target = ["entities", entity_id] + rel
                key = tuple(target)
                if key in pending:
                    current = pending[key]
                else:
                    found, current = _get(state, target)
                    if not found or not _is_number(current):
                        notices.append({"level": "WARNING", "message": f"{where}: target {'.'.join(map(str, rel))} missing or not a number; not changed"})
                        continue
                value = current + amount * firings
                if _is_number(change.get("min")):
                    value = max(value, change["min"])
                if _is_number(change.get("max")):
                    value = min(value, change["max"])
                pending[key] = value
                ops.append({"op": "set", "path": target, "value": value})

            left = None if remaining is None else remaining - firings
            if left == 0:
                ops.append({"op": "delete", "path": base})
            else:
                ops.append({"op": "set", "path": base + ["elapsed"], "value": round(total - firings * every, 6)})
                if left is not None:
                    ops.append({"op": "set", "path": base + ["remaining"], "value": left})

        if ops:
            ops_by_entity[entity_id] = ops
    return ops_by_entity, notices
