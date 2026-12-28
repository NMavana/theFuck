"""Découverte et chargement des règles internes et de celles de l'utilisateur
(~/.config/thefuck/rules/*.py)."""
import importlib
import importlib.util
import pkgutil
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .. import config

_INTERNAL_RULES_DIR = Path(__file__).parent


@dataclass
class Rule:
    name: str
    match: Callable
    get_new_command: Callable
    priority: int = 1000


def _load_rule_from_module(modname, module):
    match = getattr(module, "match", None)
    get_new_command = getattr(module, "get_new_command", None)
    if match is None or get_new_command is None:
        return None
    priority = getattr(module, "priority", 1000)
    return Rule(modname, match, get_new_command, priority)


def load_internal_rules():
    rules = []
    for _, modname, _ in pkgutil.iter_modules([str(_INTERNAL_RULES_DIR)]):
        if modname == "__init__":
            continue
        module = importlib.import_module(f"thefuck.rules.{modname}")
        rule = _load_rule_from_module(modname, module)
        if rule:
            rules.append(rule)
    return rules


def load_user_rules():
    rules = []
    rules_dir = config.RULES_DIR
    if not rules_dir.exists():
        return rules
    sys.path.insert(0, str(rules_dir))
    try:
        for py_file in sorted(rules_dir.glob("*.py")):
            modname = py_file.stem
            spec = importlib.util.spec_from_file_location(modname, py_file)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            rule = _load_rule_from_module(modname, module)
            if rule:
                rules.append(rule)
    finally:
        sys.path.pop(0)
    return rules


def get_all_rules(settings):
    rules = load_internal_rules() + load_user_rules()

    enabled = settings.get("rules")
    excluded = set(settings.get("exclude_rules") or [])

    if enabled:
        rules = [r for r in rules if r.name in enabled]
    if excluded:
        rules = [r for r in rules if r.name not in excluded]

    priorities = settings.get("priority") or {}
    for rule in rules:
        rule.priority = priorities.get(rule.name, rule.priority)

    rules.sort(key=lambda r: r.priority)
    return rules
