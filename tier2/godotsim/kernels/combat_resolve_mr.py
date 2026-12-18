"""combat_resolve_mr.py - Shared hit resolution (EXPERIMENTAL coefficients, pure functions).

One pipeline for every attack, physical or magical, so magic never bypasses the common rules:
    accuracy -> (optional) evasion -> critical -> raw damage -> armor -> CON mitigation -> resistance -> minimum
The amount it returns is what combat3d_mr.step_combat subtracts; that kernel still owns HP, floors it at 0
and declares death. Nothing here mutates state.

No coefficient is defined in this file. Every number arrives in `coef` (the Test Bench `test` column of
MATH TEST NUMBERS worked examples) and every choice the owner has not settled arrives in `settings`:
  crit_applies               "raw" | "net"          where the critical multiplier is applied
  evasion_roll               bool                   roll the defender's evasion after a hit (spec has both)
  armor_applies_to           list of ability kinds  e.g. ["physical"]
  con_mitigation_applies_to  list of ability kinds
  resist_combination         "sequential" | "additive" | "highest"   element resist with WIL magic resistance
An ability with an `element` goes through Battletest's chain kernel (vendored in kernels/battletest) after the
common steps. The chain kernel applies that element's resistance, the chain bonus and the final infliction, so
this file hands it one resistance figure (element resistance combined with WIL resistance per
resist_combination) and applies none itself: resistance is applied exactly once.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List, Optional, Tuple

from .battletest.chain_mr_sketch import Chain, Target, step_chain

KINDS = ("physical", "magic")
# The eight elements of the chain kernel (chain_mr_sketch.Element); Plasma is derived, never an ability element.
ELEMENTS = ("earth", "water", "fire", "lightning", "ice", "moon", "shadow", "spirit")
RESIST_COMBINATIONS = ("sequential", "additive", "highest")


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def derived_pools(attrs: Dict[str, float], coef: Dict[str, float]) -> Dict[str, float]:
    """Max HP and Stamina from the seven attributes (math spec §1.2)."""
    return {"hp": attrs["CON"] * coef["hp_per_con"] + attrs["STR"] * coef["hp_per_str"],
            "stamina": attrs["END"] * coef["stamina_per_end"] + attrs["CON"] * coef["stamina_per_con"]}


def hit_pct(att: Dict[str, float], dfn: Dict[str, float], coef: Dict[str, float]) -> float:
    return _clamp(coef["hit_base_pct"] + (att["PER"] - dfn["AGI"]) * coef["hit_per_point_pct"],
                  coef["hit_min_pct"], coef["hit_max_pct"])


def evasion_pct(dfn: Dict[str, float], coef: Dict[str, float]) -> float:
    return _clamp(dfn["AGI"] * coef["evasion_per_agi_pct"] + dfn["PER"] * coef["evasion_per_per_pct"],
                  0.0, coef["evasion_max_pct"])


def crit_pct(att: Dict[str, float], coef: Dict[str, float]) -> float:
    return _clamp(att["PER"] * coef["crit_per_per_pct"] + att["AGI"] * coef["crit_per_agi_pct"],
                  coef["crit_min_pct"], coef["crit_max_pct"])


def wil_resist(dfn: Dict[str, float], coef: Dict[str, float]) -> float:
    """General magic resistance as a fraction (math spec §3.2)."""
    w = dfn["WIL"]
    return _clamp(w * coef["wil_resist_mult"] / (w + coef["wil_resist_k"]) * 100.0, 0.0, coef["wil_resist_max_pct"]) / 100.0


def combine_resist(element: float, general: float, how: str) -> float:
    """Fraction of damage removed. Sequential reduction is order-independent for a single multiplier."""
    if how == "sequential":
        return 1.0 - (1.0 - element) * (1.0 - general)
    if how == "additive":
        return min(1.0, element + general)
    if how == "highest":
        return max(element, general)
    raise ValueError(f"resist_combination must be one of {RESIST_COMBINATIONS}, got {how!r}")


def chain_to_dict(c: Chain) -> Dict[str, Any]:
    return {"elements": list(c.elements), "state": c.state, "closed": c.closed, "ongoing": c.ongoing}


def chain_from_dict(d: Optional[Dict[str, Any]]) -> Chain:
    d = d or {}
    return Chain(tuple(d.get("elements") or ()), d.get("state"), bool(d.get("closed")), float(d.get("ongoing") or 0.0))


def resolve_hit(attacker: Dict[str, Any], defender: Dict[str, Any], ability: Dict[str, Any],
                coef: Dict[str, float], settings: Dict[str, Any], rng: random.Random,
                hit_id: str = "hit") -> Dict[str, Any]:
    """Resolve one attack. attacker/defender: {"attributes": {STR..END}, "armor": n, "resist": {element: 0..1},
    "chain": <defender's chain state>}. ability: {"action_id", "kind": physical|magic, "power": n,
    "element"?: one of ELEMENTS, "ongoing"?: n}. Returns every intermediate step (and the defender's new chain
    state for an elemental ability), so a log shows why the number is what it is. Rolls use `rng` only."""
    kind = ability["kind"]
    if kind not in KINDS:
        raise ValueError(f"ability kind must be one of {KINDS}, got {kind!r}")
    a, d = attacker["attributes"], defender["attributes"]
    out: Dict[str, Any] = {"action_id": ability["action_id"], "kind": kind, "element": ability.get("element")}

    out["hit_pct"] = hit_pct(a, d, coef)
    out["hit_roll"] = round(rng.random() * 100.0, 4)
    if out["hit_roll"] >= out["hit_pct"]:
        return {**out, "outcome": "miss", "amount": 0.0}
    if settings["evasion_roll"]:
        out["evasion_pct"] = evasion_pct(d, coef)
        out["evasion_roll"] = round(rng.random() * 100.0, 4)
        if out["evasion_roll"] < out["evasion_pct"]:
            return {**out, "outcome": "evaded", "amount": 0.0}

    out["crit_pct"] = crit_pct(a, coef)
    out["crit_roll"] = round(rng.random() * 100.0, 4)
    crit = out["crit_roll"] < out["crit_pct"]
    mult = coef["crit_mult_base"] + a["STR"] * coef["crit_mult_per_str"] if crit else 1.0
    out["crit"], out["crit_mult"] = crit, mult

    raw = float(ability["power"]) + (a["STR"] * coef["raw_per_str"] if kind == "physical" else 0.0)
    out["raw"] = raw
    dmg = raw * mult if settings["crit_applies"] == "raw" else raw
    if kind in settings["armor_applies_to"]:
        dmg -= float(defender.get("armor") or 0)
    if kind in settings["con_mitigation_applies_to"]:
        dmg *= 1.0 - d["CON"] / (d["CON"] + coef["con_mitigation_k"])
    element = ability.get("element")
    el = float((defender.get("resist") or {}).get(element, 0.0)) if element else 0.0
    if kind == "magic":
        gen = wil_resist(d, coef)
        if element:  # one combined figure, applied once, by the chain kernel (hit, chain bonus and stored ongoing)
            el = combine_resist(el, gen, settings["resist_combination"])
            out["resist"] = {"element": float((defender.get("resist") or {}).get(element, 0.0)), "wil": round(gen, 6),
                             "removed": round(el, 6), "applied_by": "chain kernel"}
        else:
            removed = combine_resist(0.0, gen, settings["resist_combination"])
            out["resist"] = {"element": 0.0, "wil": round(gen, 6), "removed": round(removed, 6)}
            dmg *= 1.0 - removed
    if settings["crit_applies"] == "net":
        dmg *= mult
    dmg = max(0.0, dmg)
    if element:
        before = chain_from_dict(defender.get("chain"))
        hit = {"id": hit_id, "target": "t", "primary": True, "damage": {element: dmg},
               "standard": float(ability["power"]), "ongoing": float(ability.get("ongoing") or 0.0), "strength": 1.0}
        res, _, alerts = step_chain({"t": Target(0.0, {element: el}, before)}, [hit], seed=rng.randrange(2 ** 31))
        out["chain"] = {"before": chain_to_dict(before), "after": chain_to_dict(res["t"].chain),
                        "alerts": alerts, "incoming": round(dmg, 4)}
        dmg = -res["t"].hp
    out["amount"] = round(max(coef["min_damage"], dmg), 4)
    out["outcome"] = "crit" if crit else "hit"
    return out



def resolve_action(snapshot: Dict[str, Any], actor_id: str, target_id: str, action_id: str,
                   coef: Dict[str, float], settings: Dict[str, Any], rng: random.Random,
                   hit_id: str = "hit") -> Tuple[List[str], Optional[Dict[str, Any]]]:
    """(refusal reasons, resolution) for an attack between two snapshot entities. Reads the entities' own
    "attributes", "armor", "resist", "abilities" and "chain"; never invents a missing one. Pure."""
    ents = snapshot.get("entities") or {}
    actor, target = ents.get(actor_id), ents.get(target_id)
    reasons = []
    for role, eid, ent in (("actor", actor_id, actor), ("target", target_id, target)):
        if not isinstance(ent, dict):
            reasons.append(f"{role} {eid!r} is not in the scene")
            continue
        attrs = ent.get("attributes")
        missing = [k for k in ("STR", "AGI", "CON", "PER", "INT", "WIL", "END")
                   if not isinstance((attrs or {}).get(k), (int, float))]
        if missing:
            reasons.append(f"{eid} has no {', '.join(missing)} attribute value; combat can't be resolved")
    if reasons:
        return reasons, None
    if target.get("alive") is False:
        return [f"{target_id} is already dead"], None
    ability = (actor.get("abilities") or {}).get(action_id)
    if not isinstance(ability, dict):
        return [f"{actor_id} has no ability {action_id!r}"], None
    if ability.get("kind") not in KINDS or not isinstance(ability.get("power"), (int, float)):
        return [f"{actor_id} ability {action_id!r} needs kind {KINDS} and a numeric power"], None
    if ability.get("element") is not None and ability["element"] not in ELEMENTS:
        return [f"{actor_id} ability {action_id!r}: element {ability['element']!r} is not one of {ELEMENTS}"], None
    return [], resolve_hit(actor, target, {"action_id": action_id, **ability}, coef, settings, rng, hit_id)
