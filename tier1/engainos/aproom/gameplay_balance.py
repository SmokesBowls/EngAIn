"""gameplay_balance.py - Gameplay values the AP rules and the runtime read, and the Test Bench overrides.

Three sources, kept apart:
  - gameplay/REGISTRY_V0.json            the ids a value may bind to (resources, actions, sides)
  - gameplay/PRODUCTION_BALANCE_V0.json  approved values; only the owner edits it (it starts empty)
  - a Test Bench configuration           test-only overrides, compiled from a SheetSmith note and loaded into the
                                         runtime snapshot (snapshot["gameplay_test_bench"]); never written to the
                                         production file, the manuscript or a canonical profile.

No value is invented here. A parameter with no test override and no production value resolves to None, and the
rule that needs it does not apply. Pure functions: nothing here mutates a snapshot; callers apply what is returned.

Parameters (value kinds are checked by validate_config):
  tp.capacity                       TP an actor has at the start of each turn (integer >= 0, no fixed maximum)
  action.<action>.tp_cost           TP a voluntary action spends (integer >= 0)
  action.<action>.cost.<resource>   another pool the action spends, e.g. action.heal.cost.resource.mp (number >= 0)
  action.<action>.min_health        authored minimum HP to use this action (number >= 0); no universal minimum
  <resource>.recovery_per_turn      amount the pool regains at each turn advance, capped at its max (number >= 0)
  <resource>.drain_per_turn         amount the pool loses at each turn advance, floored at 0 (number >= 0)
  combat.<coefficient>              EXPERIMENTAL combat coefficient (number >= 0), names in registry combat_coefficients
  arena.<setting>                   EXPERIMENTAL arena choice, options in registry arena_settings (a word, a comma list
                                    for multi settings, or a whole number for turn_cap)

Scopes, most specific first: character (target = entity id), encounter (target = encounter id), side (target =
player|enemy), global (no target). Test overrides win over production values at every scope.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DATA_DIR = Path(__file__).resolve().parent / "gameplay"
CONFIG_SCHEMA = "engain.gameplay_test_config.v1"
SCOPES = ("character", "encounter", "side", "global")  # precedence order
TP = "resource.tp"
HP = "resource.hp"
DEFAULT_ACTION_FOR_DAMAGE = "action.basic_attack"

_ID = r"[a-z][a-z0-9_]*(?:\.[a-z0-9_]+)+"
_PARAM = re.compile(
    rf"^(?:(?P<tp>tp\.capacity)"
    rf"|(?P<action>action\.[a-z0-9_]+)\.(?:(?P<tp_cost>tp_cost)|(?P<min_health>min_health)|cost\.(?P<cost>{_ID}))"
    rf"|(?P<resource>{_ID})\.(?P<flow>recovery_per_turn|drain_per_turn)"
    rf"|combat\.(?P<combat>[a-z0-9_]+)|arena\.(?P<arena>[a-z0-9_]+))$"
)


def _load(name: str) -> Dict[str, Any]:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


def load_registry() -> Dict[str, Any]:
    return _load("REGISTRY_V0.json")


def load_production() -> Dict[str, Any]:
    prod = _load("PRODUCTION_BALANCE_V0.json")
    if prod.get("test_only") or prod.get("schema") == CONFIG_SCHEMA:
        raise ValueError("PRODUCTION_BALANCE_V0.json holds a test configuration; test values are never production")
    return prod


# ── Validation ────────────────────────────────────────────────────────────────

def _param_kind(param: str, registry: Dict[str, Any]) -> Tuple[Optional[str], Optional[str]]:
    """(value kind 'int'|'number'|'setting', None) for a valid parameter, else (None, error)."""
    m = _PARAM.match(param or "")
    if not m:
        return None, f"unknown parameter {param!r} (see gameplay_balance module doc for the forms)"
    if m["combat"]:
        if m["combat"] not in registry.get("combat_coefficients", {}).get("names", []):
            return None, f"{m['combat']!r} is not a registered combat coefficient"
        return "number", None
    if m["arena"]:
        spec = registry.get("arena_settings", {}).get("settings", {}).get(m["arena"])
        if spec is None:
            return None, f"{m['arena']!r} is not a registered arena setting"
        return ("int", None) if spec.get("type") == "int" else ("setting", None)
    resources, actions = registry["resources"], registry["actions"]
    if m["tp"]:
        return "int", None
    if m["action"]:
        if m["action"] not in actions:
            return None, f"{m['action']!r} is not a registered action"
        if m["tp_cost"]:
            return "int", None
        if m["min_health"]:
            return "number", None
        if m["cost"] not in resources:
            return None, f"{m['cost']!r} is not a registered resource"
        if m["cost"] == TP:
            return None, f"TP cost is set with {m['action']}.tp_cost, not .cost.{TP}"
        return "number", None
    if m["resource"] not in resources:
        return None, f"{m['resource']!r} is not a registered resource"
    if m["resource"] == TP:
        return None, "TP refills to tp.capacity each turn; it has no recovery or drain"
    if m["resource"] == HP:
        return None, "HP changes go through combat (death rules); per-turn HP recovery/drain is not supported yet"
    return "number", None


def _number(raw: Any, kind: str) -> Tuple[Optional[float], Optional[str]]:
    if isinstance(raw, bool):
        return None, "must be a number, not true/false"
    if isinstance(raw, str):
        raw = raw.strip()
        if raw == "":
            return None, "is empty"
        try:
            raw = float(raw)
        except ValueError:
            return None, f"{raw!r} is not a number"
    if not isinstance(raw, (int, float)) or not math.isfinite(raw):
        return None, "must be a finite number"
    if raw < 0:
        return None, f"{raw:g} is negative; must be >= 0"
    if kind == "int":
        if raw != int(raw):
            return None, f"{raw:g} must be a whole number"
        return int(raw), None
    return raw, None


def _setting(raw: Any, spec: Dict[str, Any]) -> Tuple[Any, Optional[str]]:
    """A choice (string) or, for multi settings, a sorted list of choices; accepts a list or a comma string."""
    items = raw if isinstance(raw, list) else str(raw if raw is not None else "").split(",")
    items = [str(i).strip() for i in items if str(i).strip()]
    bad = [i for i in items if i not in spec["options"]]
    if bad:
        return None, f"{', '.join(bad)} not in {', '.join(spec['options'])}"
    if spec.get("multi"):
        return sorted(set(items)), None
    if len(items) != 1:
        return None, f"must be exactly one of {', '.join(spec['options'])}"
    return items[0], None


def validate_config(config: Any, registry: Optional[Dict[str, Any]] = None) -> Tuple[List[str], Optional[Dict[str, Any]]]:
    """Return (errors, normalized config). The normalized config carries a content revision."""
    registry = registry or load_registry()
    if not isinstance(config, dict):
        return ["configuration must be a JSON object"], None
    errors: List[str] = []
    if config.get("schema") != CONFIG_SCHEMA:
        errors.append(f"schema must be {CONFIG_SCHEMA!r}")
    if config.get("test_only") is not True:
        errors.append("test_only must be true: a Test Bench configuration is never production")
    cid = config.get("config_id")
    if not isinstance(cid, str) or not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.\- ]*$", cid):
        errors.append("config_id must be a non-empty name (letters, digits, space, _ . -)")
    rows = config.get("overrides")
    if not isinstance(rows, list):
        return errors + ["overrides must be a list"], None

    out, seen, keys = [], {}, set()
    for i, row in enumerate(rows):
        where = f"override {row.get('key') if isinstance(row, dict) and row.get('key') else '#' + str(i + 1)}"
        if not isinstance(row, dict):
            errors.append(f"{where}: must be an object")
            continue
        key = str(row.get("key") or f"#{i + 1}")
        if key in keys:
            errors.append(f"{where}: duplicate row key")
        keys.add(key)
        param = str(row.get("parameter") or "").strip()
        kind, err = _param_kind(param, registry)
        if err:
            errors.append(f"{where}: parameter: {err}")
        scope = str(row.get("scope") or "").strip()
        target = str(row.get("target") or "").strip()
        if scope not in SCOPES:
            errors.append(f"{where}: scope must be one of {', '.join(SCOPES)}")
        elif scope == "global" and target:
            errors.append(f"{where}: target: a global override has no target")
        elif scope != "global" and not target:
            errors.append(f"{where}: target: a {scope} override needs a target id")
        elif scope == "side" and target not in registry["sides"]:
            errors.append(f"{where}: target: side must be one of {', '.join(registry['sides'])}")
        if kind == "setting":
            value, verr = _setting(row.get("value"), registry["arena_settings"]["settings"][param.split(".", 1)[1]])
        else:
            value, verr = _number(row.get("value"), kind or "number")
        if verr:
            errors.append(f"{where}: value {verr}")
        slot = (param, scope, target)
        if slot in seen:
            errors.append(f"{where}: same parameter/scope/target as override {seen[slot]}")
        seen[slot] = key
        out.append({"key": key, "parameter": param, "scope": scope, "target": target, "value": value})
    if errors:
        return errors, None
    out.sort(key=lambda r: (r["parameter"], SCOPES.index(r["scope"]), r["target"], r["key"]))
    norm = {"schema": CONFIG_SCHEMA, "test_only": True, "config_id": cid, "overrides": out}
    norm["revision"] = config_revision(norm)
    return [], norm


def config_revision(config: Dict[str, Any]) -> str:
    """Content revision: changes whenever any override changes, so a result names exactly what produced it."""
    body = json.dumps({"config_id": config["config_id"], "overrides": config["overrides"]},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


# ── Resolution ────────────────────────────────────────────────────────────────

def encounter_id(snapshot: Dict[str, Any]) -> Optional[str]:
    # shortcut: no encounter object exists yet, so the active scene stands in unless the snapshot names one.
    return snapshot.get("encounter_id") or snapshot.get("scene_id")


def _pick(rows: List[Dict[str, Any]], param: str, actor_id: Optional[str], side: Optional[str],
          encounter: Optional[str]) -> Tuple[Optional[float], Optional[Dict[str, Any]]]:
    wanted = {"character": actor_id, "encounter": encounter, "side": side, "global": ""}
    for scope in SCOPES:
        for row in rows:
            if row["parameter"] == param and row["scope"] == scope and wanted[scope] is not None \
                    and row["target"] == wanted[scope]:
                return row["value"], row
    return None, None


def resolve(snapshot: Dict[str, Any], param: str, actor_id: Optional[str] = None,
            production: Optional[Dict[str, Any]] = None) -> Tuple[Optional[float], Optional[str]]:
    """(value, origin) for one parameter: origin is 'test:<config>@<revision>', 'production' or None."""
    ent = (snapshot.get("entities") or {}).get(actor_id) if actor_id else None
    side = ent.get("side") if isinstance(ent, dict) else None
    enc = encounter_id(snapshot)
    bench = snapshot.get("gameplay_test_bench")
    if bench:
        v, _ = _pick(bench["overrides"], param, actor_id, side, enc)
        if v is not None:
            return v, f"test:{bench['config_id']}@{bench['revision']}"
    production = production if production is not None else load_production()
    v, _ = _pick(production.get("values", []), param, actor_id, side, enc)
    return (v, "production") if v is not None else (None, None)


def pool(entity: Dict[str, Any], resource: str) -> Tuple[float, Optional[float]]:
    """(current, max) of a pool on a snapshot entity; a missing pool is (0, None)."""
    if resource == HP:
        return float(entity.get("health") or 0), entity.get("max_health")
    p = (entity.get("resources") or {}).get(resource) or {}
    return float(p.get("current") or 0), p.get("max")


def pool_path(eid: str, resource: str) -> str:
    return f"entities/{eid}/health" if resource == HP else f"entities/{eid}/resources/{resource}/current"


def action_requirements(snapshot: Dict[str, Any], actor_id: str, action_id: str,
                        registry: Optional[Dict[str, Any]] = None,
                        production: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """{'costs': {resource: amount}, 'min_health': n|None, 'origins': {...}} from the values that apply."""
    registry = registry or load_registry()
    costs, origins = {}, {}
    tp, o = resolve(snapshot, f"{action_id}.tp_cost", actor_id, production)
    if tp is not None:
        costs[TP], origins[TP] = tp, o
    for rid in registry["resources"]:
        if rid == TP:
            continue
        c, o = resolve(snapshot, f"{action_id}.cost.{rid}", actor_id, production)
        if c is not None:
            costs[rid], origins[rid] = c, o
    mh, o = resolve(snapshot, f"{action_id}.min_health", actor_id, production)
    if mh is not None:
        origins["min_health"] = o
    return {"costs": costs, "min_health": mh, "origins": origins}


def check_action(snapshot: Dict[str, Any], actor_id: str, action_id: str,
                 registry: Optional[Dict[str, Any]] = None,
                 production: Optional[Dict[str, Any]] = None) -> Tuple[List[str], Dict[str, Any]]:
    """(refusal reasons, requirements). Every requirement is checked; nothing is spent here."""
    registry = registry or load_registry()
    if action_id not in registry["actions"]:
        return [f"{action_id!r} is not a registered action"], {"costs": {}, "min_health": None, "origins": {}}
    req = action_requirements(snapshot, actor_id, action_id, registry, production)
    ent = (snapshot.get("entities") or {}).get(actor_id)
    if not isinstance(ent, dict):
        return ([f"actor {actor_id!r} is not in the scene"] if req["costs"] or req["min_health"] is not None
                else []), req
    reasons = []
    for rid, amount in sorted(req["costs"].items()):
        have, _ = pool(ent, rid)
        if have < amount:
            reasons.append(f"{actor_id} needs {amount:g} {rid} for {action_id} and has {have:g}")
    if req["min_health"] is not None:
        hp, _ = pool(ent, HP)
        if hp < req["min_health"]:
            reasons.append(f"{action_id} needs at least {req['min_health']:g} HP; {actor_id} has {hp:g}")
    return reasons, req


def spend_deltas(snapshot: Dict[str, Any], actor_id: str, req: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Set-deltas that spend every cost at once. Call only after check_action found no refusal."""
    ent = snapshot["entities"][actor_id]
    return [{"domain": "gameplay", "op": "set", "path": pool_path(actor_id, rid),
             "value": pool(ent, rid)[0] - amount}
            for rid, amount in sorted(req["costs"].items()) if amount]


def turn_advance_deltas(snapshot: Dict[str, Any], registry: Optional[Dict[str, Any]] = None,
                        production: Optional[Dict[str, Any]] = None) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Start-of-turn step for every combatant (an entity with a registered side).

    TP refills to tp.capacity; each pool with a recovery/drain value changes by it (drain is external and may reach
    0; recovery stops at the pool's max). Returns (deltas, notes); unset values change nothing.
    """
    registry = registry or load_registry()
    deltas, notes = [], []
    for eid, ent in sorted((snapshot.get("entities") or {}).items()):
        if not isinstance(ent, dict) or ent.get("side") not in registry["sides"]:
            continue
        if ent.get("alive") is False:
            continue
        cap, _ = resolve(snapshot, "tp.capacity", eid, production)
        if cap is not None:
            deltas.append({"domain": "gameplay", "op": "set", "path": pool_path(eid, TP), "value": cap})
        else:
            notes.append(f"{eid}: no tp.capacity value applies; TP unchanged")
        for rid in registry["resources"]:
            if rid in (TP, HP):
                continue
            rec, _ = resolve(snapshot, f"{rid}.recovery_per_turn", eid, production)
            drain, _ = resolve(snapshot, f"{rid}.drain_per_turn", eid, production)
            if rec is None and drain is None:
                continue
            cur, mx = pool(ent, rid)
            new = cur + (rec or 0)
            if mx is not None:
                new = min(new, float(mx))
            new = max(0.0, new - (drain or 0))
            if new != cur:
                deltas.append({"domain": "gameplay", "op": "set", "path": pool_path(eid, rid), "value": new})
    return deltas, notes


def compare(a: Optional[Dict[str, Any]], b: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Rows (parameter, scope, target, a, b) where two configurations differ; None means 'not set'.

    Pass production as {'overrides': production['values']} to compare a configuration with approved values.
    """
    def table(cfg):
        return {(r["parameter"], r["scope"], r["target"]): r["value"] for r in (cfg or {}).get("overrides", [])}
    ta, tb = table(a), table(b)
    return [{"parameter": k[0], "scope": k[1], "target": k[2], "a": ta.get(k), "b": tb.get(k)}
            for k in sorted(set(ta) | set(tb), key=lambda k: (k[0], SCOPES.index(k[1]), k[2]))
            if ta.get(k) != tb.get(k)]


# ── Combat parameters (experimental) ─────────────────────────────────────────

def combat_parameters(snapshot: Dict[str, Any], actor_id: Optional[str] = None,
                      registry: Optional[Dict[str, Any]] = None,
                      production: Optional[Dict[str, Any]] = None) -> Tuple[Dict[str, float], Dict[str, Any], List[str]]:
    """(coefficients, settings, missing parameter names) as they apply to one actor.

    The headless arena and the live runtime both read combat values only through this function. A missing value
    is reported, never filled in: callers refuse to resolve combat while anything is missing.
    """
    registry = registry or load_registry()
    production = production if production is not None else load_production()
    coef, settings, missing = {}, {}, []
    for name in registry.get("combat_coefficients", {}).get("names", []):
        v, _ = resolve(snapshot, f"combat.{name}", actor_id, production)
        if v is None:
            missing.append(f"combat.{name}")
        else:
            coef[name] = v
    for name, spec in registry.get("arena_settings", {}).get("settings", {}).items():
        v, _ = resolve(snapshot, f"arena.{name}", actor_id, production)
        if v is None:
            missing.append(f"arena.{name}")
        elif spec.get("options") == ["yes", "no"]:
            settings[name] = v == "yes"
        else:
            settings[name] = v
    return coef, settings, missing

