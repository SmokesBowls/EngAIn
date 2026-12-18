"""
ap_complex_rules.py - Complex AP Rules (Pre-Execution Vetting)

Defense Layer 2: Multi-kernel validation before execution.

These rules require Empire to query kernel state BEFORE
authorizing commands. Proves narrative canon enforcement.

A check function returns True (valid), False (invalid: the rule's description is the message) or a
non-empty string (invalid: the string is the message, for refusals that must say exactly what is missing).
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional, Callable

from .ap_core import Violation


@dataclass
class ComplexAPRule:
    """
    AP rule requiring pre-execution kernel queries.
    
    Unlike simple AP rules (check after), these check BEFORE.
    Empire must query kernel state to validate.
    """
    rule_id: str
    description: str
    check_fn: Callable
    severity: str = "error"


class ComplexAPRuleRegistry:
    """Registry for complex pre-execution AP rules"""
    
    def __init__(self):
        self.rules: Dict[str, ComplexAPRule] = {}
    
    def register(self, rule: ComplexAPRule):
        """Register a complex rule"""
        self.rules[rule.rule_id] = rule
    
    def check_all(self, command: Dict, empire_state: Dict) -> list[Violation]:
        """
        Check all complex rules against command.
        
        Args:
            command: Command about to be executed
            empire_state: Current kernel states (for queries)
        
        Returns: List of violations (empty if valid)
        """
        violations = []
        
        for rule in self.rules.values():
            try:
                # Call rule's check function
                is_valid = rule.check_fn(command, empire_state)

                if is_valid is not True:
                    detail = is_valid if isinstance(is_valid, str) and is_valid else rule.description
                    violations.append(Violation(
                        rule_id=rule.rule_id,
                        message=f"Pre-execution check failed: {detail}",
                        severity=rule.severity,
                        context={"command": command}
                    ))
            except Exception as e:
                violations.append(Violation(
                    rule_id=rule.rule_id,
                    message=f"Rule check error: {e}",
                    severity="error",
                    context={"command": command}
                ))
        
        return violations


# ================================================================
# EXAMPLE COMPLEX RULES
# ================================================================

def _entities(empire_state: Dict) -> Dict:
    if 'entities' in empire_state:
        return empire_state['entities'] or {}
    combat_state = empire_state.get('combat')
    if hasattr(combat_state, 'entities'):
        return combat_state.entities
    if isinstance(combat_state, dict):
        return combat_state.get('entities', {})
    return {}


def rule_actor_must_be_alive(command: Dict, empire_state: Dict) -> bool:
    """A dead actor takes no action (Task 6: HP 0 = death unless a protective mechanic intervened).

    Low health alone never blocks an action; a minimum is authored per action (action.<id>.min_health).
    """
    if not _is_attack_command(command):
        return True
    attacker = _entities(empire_state).get(command.get("attacker"))
    if attacker is None:
        return True  # not this rule's concern
    if hasattr(attacker, 'alive'):
        return bool(attacker.alive)
    if isinstance(attacker, dict):
        if attacker.get('alive') is False:
            return False
        health = attacker.get('health')
        return not (isinstance(health, (int, float)) and health <= 0)
    return False


def rule_action_resources(command: Dict, empire_state: Dict):
    """Refuse a voluntary action when any required resource is short (all requirements checked, none spent).

    Costs come from the Test Bench configuration or approved production values; with neither, nothing applies.
    """
    if not _is_attack_command(command) or 'entities' not in empire_state:
        return True
    from . import gameplay_balance as gb
    action_id = command.get("action_id") or gb.DEFAULT_ACTION_FOR_DAMAGE
    reasons, _ = gb.check_action(empire_state, command.get("attacker"), action_id)
    return "; ".join(reasons) if reasons else True


TESTBENCH_COMMANDS = ("testbench/apply", "testbench/clear")
TESTBENCH_MIN_TIER = 2


def rule_testbench_requires_operator(command: Dict, empire_state: Dict):
    """Only a human operator (Tier 2+) may change Test Bench values in a running simulation."""
    name = str(command.get("command") or command.get("action") or "").strip().lower()
    if name not in TESTBENCH_COMMANDS:
        return True
    try:
        tier = int(command.get("actor_authority_tier"))
    except (TypeError, ValueError):
        tier = -1
    return True if tier >= TESTBENCH_MIN_TIER else (
        f"{name} needs authority tier {TESTBENCH_MIN_TIER} or higher (have {command.get('actor_authority_tier')})")


def rule_attack_is_intent_only(command: Dict, empire_state: Dict):
    """A combat request names an action; EngAIn resolves the damage. A client-supplied amount is refused, never
    silently ignored. Only the client combat route is checked: trusted internal damage events are not requests."""
    if command.get("attack_route") != "combat/damage":
        return True
    sent = [k for k in ("damage", "amount") if k in command]
    return True if not sent else (
        f"client may not set {', '.join(sent)}: send source, target and action_id; EngAIn resolves the damage")


def rule_cannot_attack_self(command: Dict, empire_state: Dict) -> bool:
    """
    Cannot attack yourself.
    
    Returns True if valid, False if invalid.
    """
    if not _is_attack_command(command):
        return True
    
    attacker = command.get("attacker")
    target = command.get("target")
    
    return attacker != target


def _is_attack_command(command: Dict) -> bool:
    """Helper: Check if command is an attack"""
    # Check if command has attack semantics
    action = command.get("action", "")
    if action == "attack":
        return True
    
    # Check for damage events
    if "attacker" in command and "target" in command and "amount" in command:
        return True
    
    return False


# ================================================================
# GLOBAL REGISTRY
# ================================================================

_global_registry = ComplexAPRuleRegistry()

# Register built-in rules
_global_registry.register(ComplexAPRule(
    rule_id="rule_attack_is_intent_only",
    description="A combat request is intent only; EngAIn resolves damage",
    check_fn=rule_attack_is_intent_only,
    severity="error"
))

_global_registry.register(ComplexAPRule(
    rule_id="rule_actor_must_be_alive",
    description="A dead actor cannot act",
    check_fn=rule_actor_must_be_alive,
    severity="error"
))

_global_registry.register(ComplexAPRule(
    rule_id="rule_action_resources",
    description="Every resource the action requires must be available",
    check_fn=rule_action_resources,
    severity="error"
))

_global_registry.register(ComplexAPRule(
    rule_id="rule_testbench_requires_operator",
    description="Test Bench changes need a human operator (Tier 2+)",
    check_fn=rule_testbench_requires_operator,
    severity="error"
))

_global_registry.register(ComplexAPRule(
    rule_id="rule_cannot_attack_self",
    description="Cannot attack yourself",
    check_fn=rule_cannot_attack_self,
    severity="error"
))


def check_complex_rules(command: Dict, empire_state: Dict) -> list[Violation]:
    """Check all complex rules (convenience function)"""
    return _global_registry.check_all(command, empire_state)


def register_complex_rule(rule: ComplexAPRule):
    """Register a new complex rule"""
    _global_registry.register(rule)
