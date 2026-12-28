"""Historique des corrections appliquées et statistiques d'utilisation par
règle. Sert à la fois à 'fuck --history' / 'fuck --stats' et à trier les
suggestions en mettant en avant les règles que l'utilisateur choisit le plus
souvent (petit apprentissage local, aucune donnée envoyée nulle part)."""
import json
import time
from pathlib import Path

from . import config as config_module

HISTORY_FILE = config_module.CONFIG_DIR / "history.json"
MAX_ENTRIES = 500


def _load_raw():
    if not HISTORY_FILE.exists():
        return []
    try:
        return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save_raw(entries):
    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(
            json.dumps(entries[-MAX_ENTRIES:], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass  # l'historique est un bonus, jamais bloquant


def record(old_command, new_command, rule_name):
    entries = _load_raw()
    entries.append({
        "time": time.time(),
        "old": old_command,
        "new": new_command,
        "rule": rule_name,
    })
    _save_raw(entries)


def recent(n=10):
    """Les n entrées les plus récentes, les plus récentes en premier."""
    return list(reversed(_load_raw()[-n:]))


def rule_usage_counts():
    counts = {}
    for entry in _load_raw():
        counts[entry["rule"]] = counts.get(entry["rule"], 0) + 1
    return counts
