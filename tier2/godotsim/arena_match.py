"""arena_match.py - EXPERIMENTAL headless arena match on an isolated snapshot.

Not a second combat engine: every step calls the code the runtime already uses.
  turn start    gameplay_balance.turn_advance_deltas   (TP refill, recovery/drain; Test Bench values)
  legality      gameplay_balance.check_action + alive  (the same checks as runtime_core._commit_action_costs)
  costs         gameplay_balance.spend_deltas          (all or nothing)
  parameters    gameplay_balance.combat_parameters     (combat.* / arena.* Test Bench rows, as the runtime reads them)
  resolution    kernels.combat_resolve_mr.resolve_action (shared pipeline; elemental abilities via Battletest's chain)
  HP and death  kernels.combat3d_mr.step_combat        (floors HP at 0, alive=False, entity_died)
The snapshot is built from the match input and discarded; no profile, scene or campaign state is read or written.
No protective mechanic exists yet, so HP 0 is death.

Match input (JSON):
  {"seed": int,
   "test_bench": <engain.gameplay_test_config.v1: TP/costs plus every combat.* coefficient and arena.* setting>,
   "combatants": [{"id", "side": player|enemy, "attributes": {STR..END}, "armor", "resist": {},
                   "abilities": {action_id: {"kind", "power", "element"?, "ongoing"?}}}]}
Missing combat values refuse the match (listed), they are never filled in.
Not modelled, by decision: Barrier absorption, protective mechanics, stamina spending (stamina is tracked only).
A controller is any callable (view, actor_id, legal) -> one entry of legal, or None to end its turn.
The match checks the choice is in legal, so a controller (later: a human client) can't pick an illegal action.

Usage (repo root): python3 -m tier2.godotsim.arena_match MATCH.json [--out LOG.json]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import random
import sys
from typing import Any, Callable, Dict, List, Optional

from tier1.engainos.aproom import gameplay_balance as gb
from tier2.godotsim.kernels import combat3d_mr as c3
from tier2.godotsim.kernels.combat_resolve_mr import derived_pools, resolve_action

SCHEMA = "engain.arena_match_log.v0"
MAX_ACTIONS_PER_TURN = 100  # guard against a zero-cost loop; never reached with TP costs set

Controller = Callable[[Dict[str, Any], str, List[Dict[str, Any]]], Optional[Dict[str, Any]]]


def basic_controller(view: Dict[str, Any], actor: str, legal: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Deterministic: the first listed ability against the living enemy with the least HP (ties by id)."""
    if not legal:
        return None
    hp = {eid: e["health"] for eid, e in view["entities"].items()}
    order = list(view["entities"][actor]["abilities"])
    return min(legal, key=lambda c: (order.index(c["action_id"]), hp[c["target"]], c["target"]))


def _set(snapshot: Dict[str, Any], path: str, value: Any) -> None:
    node, keys = snapshot, path.split("/")
    for k in keys[:-1]:
        node = node.setdefault(k, {})
    node[keys[-1]] = value


def build_snapshot(match: Dict[str, Any], production: Dict[str, Any]) -> Dict[str, Any]:
    snap: Dict[str, Any] = {"scene_id": "arena_experiment", "encounter_id": "arena_experiment", "entities": {}}
    errors, cfg = gb.validate_config(match.get("test_bench"))
    if errors:
        raise ValueError("test_bench: " + "; ".join(errors))
    snap["gameplay_test_bench"] = cfg
    for c in match["combatants"]:
        snap["entities"][c["id"]] = {"side": c["side"], "alive": True, "attributes": dict(c["attributes"]),
                                     "armor": c.get("armor", 0), "resist": dict(c.get("resist") or {}),
                                     "abilities": copy.deepcopy(c["abilities"]), "chain": None}
    missing = sorted({m for eid in snap["entities"] for m in gb.combat_parameters(snap, eid, production=production)[2]})
    if missing:
        raise ValueError("test_bench lacks combat values: " + ", ".join(missing))
    for eid, e in snap["entities"].items():
        pools = derived_pools(e["attributes"], gb.combat_parameters(snap, eid, production=production)[0])
        e.update({"health": pools["hp"], "max_health": pools["hp"],
                  "resources": {gb.TP: {"current": 0, "max": None},
                                "resource.stamina": {"current": pools["stamina"], "max": pools["stamina"]}}})
    return snap


def legal_actions(snap: Dict[str, Any], actor: str, production: Dict[str, Any]) -> List[Dict[str, Any]]:
    me = snap["entities"][actor]
    if not me["alive"]:
        return []
    targets = sorted(eid for eid, e in snap["entities"].items() if e["side"] != me["side"] and e["alive"])
    out = []
    for aid in me["abilities"]:
        reasons, req = gb.check_action(snap, actor, aid, production=production)
        if not reasons:
            out += [{"action_id": aid, "target": t, "costs": req["costs"], "origins": req["origins"]} for t in targets]
    return out


def initiative(match: Dict[str, Any], settings: Dict[str, Any], rng: random.Random) -> List[str]:
    s, listed = settings, [c["id"] for c in match["combatants"]]
    if s["initiative"] == "listed":
        return listed
    if s["initiative"] != "agi_desc":
        raise ValueError(f"initiative must be agi_desc or listed, got {s['initiative']!r}")
    tie = {cid: (rng.random() if s["initiative_tie"] == "seeded_random" else i) for i, cid in enumerate(listed)}
    agi = {c["id"]: c["attributes"]["AGI"] for c in match["combatants"]}
    return sorted(listed, key=lambda cid: (-agi[cid], tie[cid]))


def standing(snap: Dict[str, Any]) -> List[str]:
    return sorted({e["side"] for e in snap["entities"].values() if e["alive"]})


def run_match(match: Dict[str, Any], controller: Controller = basic_controller,
              production: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    match = copy.deepcopy(match)
    production = production if production is not None else gb.load_production()
    rng = random.Random(match["seed"])
    snap = build_snapshot(match, production)
    _, settings, _ = gb.combat_parameters(snap, production=production)
    order = initiative(match, settings, rng)
    start = {eid: {"health": e["health"], "stamina": e["resources"]["resource.stamina"]["current"]}
             for eid, e in snap["entities"].items()}
    log: List[Dict[str, Any]] = [{"type": "initiative", "order": order, "start": start}]
    result = {"winner_side": None, "reason": "turn_cap", "turns": 0}
    hits = 0

    for turn in range(1, settings["turn_cap"] + 1):
        result["turns"] = turn
        deltas, notes = gb.turn_advance_deltas(snap, production=production)
        for d in deltas:
            _set(snap, d["path"], d["value"])
        log.append({"type": "turn_start", "turn": turn, "changes": {d["path"]: d["value"] for d in deltas},
                    "notes": notes})
        for actor in order:
            for _ in range(MAX_ACTIONS_PER_TURN):
                legal = legal_actions(snap, actor, production)
                choice = controller(copy.deepcopy(snap), actor, legal)
                if choice is None:
                    break
                if choice not in legal:
                    log.append({"type": "refused", "turn": turn, "actor": actor, "choice": choice,
                                "reason": "not a legal action now"})
                    break
                target = choice["target"]
                coef, cset, _ = gb.combat_parameters(snap, actor, production=production)
                hits += 1
                reasons, hit = resolve_action(snap, actor, target, choice["action_id"], coef, cset, rng, f"h{hits}")
                if reasons:
                    log.append({"type": "refused", "turn": turn, "actor": actor, "choice": choice, "reason": reasons})
                    break
                spent = gb.spend_deltas(snap, actor, {"costs": choice["costs"]})
                for d in spent:
                    _set(snap, d["path"], d["value"])
                if "chain" in hit:
                    snap["entities"][target]["chain"] = hit["chain"]["after"]
                alerts = []
                if hit["amount"] > 0:
                    t = snap["entities"][target]
                    out = c3.step_combat(
                        c3.CombatSnapshot({target: c3.CombatEntity(target, t["health"], t["max_health"], t["alive"])}),
                        [c3.DamageEvent(actor, target, hit["amount"], hit["kind"])])
                    new = out.new_snapshot.entities[target]
                    t["health"], t["alive"], alerts = new.health, new.alive, out.alerts
                log.append({"type": "action", "turn": turn, "actor": actor, "target": target,
                            "spent": choice["costs"], "origins": choice["origins"],
                            "resources_after": {d["path"]: d["value"] for d in spent}, "resolution": hit,
                            "target_hp": snap["entities"][target]["health"], "alerts": alerts})
                sides = standing(snap)
                if len(sides) <= 1:
                    result = {"winner_side": sides[0] if sides else None, "reason": "last side standing", "turns": turn}
                    return _finish(match, snap, log, result)
                if not choice["costs"].get(gb.TP):
                    break  # shortcut: no TP cost configured -> one action per turn, so a free action can't loop
    return _finish(match, snap, log, result)


def _finish(match, snap, log, result) -> Dict[str, Any]:
    body = json.dumps({k: match[k] for k in ("seed", "test_bench", "combatants")},
                      sort_keys=True, separators=(",", ":"))
    bench = snap.get("gameplay_test_bench")
    winners = sorted(eid for eid, e in snap["entities"].items() if result["winner_side"] and e["side"] == result["winner_side"])
    return {"schema": SCHEMA, "experimental": True, "match_digest": hashlib.sha256(body.encode()).hexdigest()[:16],
            "seed": match["seed"], "settings": gb.combat_parameters(snap)[1],
            "test_bench": {"config_id": bench["config_id"], "revision": bench["revision"]} if bench else None,
            "result": {**result, "winners": winners},
            "final": {eid: {"side": e["side"], "health": e["health"], "max_health": e["max_health"], "alive": e["alive"],
                            "tp": e["resources"][gb.TP]["current"]} for eid, e in sorted(snap["entities"].items())},
            "log": log}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="EXPERIMENTAL headless arena match")
    ap.add_argument("match")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    with open(a.match, encoding="utf-8") as fh:
        res = run_match(json.load(fh))
    text = json.dumps(res, indent=1)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
