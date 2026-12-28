"""Moteur de correction : applique les règles à une commande échouée."""
from dataclasses import dataclass
from typing import List

from .rules import get_all_rules
from .shell import Command


@dataclass
class Correction:
    rule_name: str
    new_command: str


def _normalize(result):
    if isinstance(result, list):
        return [r for r in result if r]
    if result:
        return [result]
    return []


def get_corrections(command: Command, settings) -> List[Correction]:
    corrections = []
    seen = set()
    for rule in get_all_rules(settings):
        try:
            if not rule.match(command):
                continue
            new_commands = _normalize(rule.get_new_command(command))
        except Exception:
            if settings.get("debug"):
                raise
            continue
        for new_command in new_commands:
            cleaned = new_command.strip()
            if cleaned and cleaned != command.script.strip() and cleaned not in seen:
                seen.add(cleaned)
                corrections.append(Correction(rule.name, cleaned))
    return corrections
