"""Test-only combat values for the live runtime (not balance, never production).

With these Test Bench rows every attack hits, never crits and is not mitigated, so the damage EngAIn resolves
equals the ability's power and tests can assert exact HP. Every registered combat coefficient and arena setting
is present, because the runtime refuses to resolve combat while any is missing.
"""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

from tier1.engainos.aproom import gameplay_balance as gb

EXACT_COEFFICIENTS = {
    "hp_per_con": 10, "hp_per_str": 5, "stamina_per_end": 10, "stamina_per_con": 2,
    "hit_base_pct": 100, "hit_per_point_pct": 0, "hit_min_pct": 100, "hit_max_pct": 100,
    "evasion_per_agi_pct": 0, "evasion_per_per_pct": 0, "evasion_max_pct": 0,
    "crit_per_per_pct": 0, "crit_per_agi_pct": 0, "crit_min_pct": 0, "crit_max_pct": 0,
    "crit_mult_base": 1, "crit_mult_per_str": 0, "raw_per_str": 0, "con_mitigation_k": 100,
    "wil_resist_mult": 0, "wil_resist_k": 40, "wil_resist_max_pct": 0, "min_damage": 0,
}
EXACT_SETTINGS = {
    "initiative": "listed", "initiative_tie": "listed", "resist_combination": "sequential", "evasion_roll": "no",
    "crit_applies": "raw", "armor_applies_to": [], "con_mitigation_applies_to": [], "turn_cap": 50,
}


def exact_damage_rows() -> List[Tuple[str, str, str, Any]]:
    """(parameter, scope, target, value) rows, the shape test helpers already build configs from."""
    return ([(f"combat.{k}", "global", "", v) for k, v in EXACT_COEFFICIENTS.items()]
            + [(f"arena.{k}", "global", "", v) for k, v in EXACT_SETTINGS.items()])


def exact_damage_config(config_id: str = "exact damage test") -> Dict[str, Any]:
    errors, cfg = gb.validate_config({
        "schema": gb.CONFIG_SCHEMA, "test_only": True, "config_id": config_id,
        "overrides": [{"key": f"x{i}", "parameter": p, "scope": s, "target": t, "value": v}
                      for i, (p, s, t, v) in enumerate(exact_damage_rows())]})
    assert not errors, errors
    return cfg


def fighter_fields(power: float = 10.0) -> Dict[str, Any]:
    """Entity fields combat resolution reads: ordinary-human attributes and one basic attack of `power`."""
    return {"attributes": {k: 10 for k in ("STR", "AGI", "CON", "PER", "INT", "WIL", "END")},
            "abilities": {"action.basic_attack": {"kind": "physical", "power": power}}}
