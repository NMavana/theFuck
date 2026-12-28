"""Chargement de la configuration, par ordre de priorité croissante :
~/.config/thefuck/settings.toml  (simple, sans code exécutable)
~/.config/thefuck/settings.py    (plus flexible, peut contenir de la logique)
variables d'environnement        (toujours gagnantes, pour un override ponctuel)
"""
import importlib.util
import os
import sys
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "thefuck"
SETTINGS_FILE = CONFIG_DIR / "settings.py"
SETTINGS_TOML_FILE = CONFIG_DIR / "settings.toml"
RULES_DIR = CONFIG_DIR / "rules"

DEFAULTS = {
    "priority": {"sudo": 100, "no_command": 9999},
    "debug": False,
    "require_confirmation": True,
    "wait_command": 3,
    "rules": None,        # None = toutes les règles internes activées
    "exclude_rules": [],
    "no_color": False,
    "max_suggestions": 5,         # nombre maximum de corrections affichées
    "repeat_limit": 5,            # nombre maximum de tentatives avec -r
    "extra_dangerous_patterns": [],  # motifs additionnels à ne jamais rejouer
    "auto_chain": True,           # fusionne automatiquement les corrections
                                   # en cascade (ex: "sudi apt updates" ->
                                   # "sudo apt updates" -> "sudo apt update")
                                   # avant même d'afficher la suggestion
    "auto_chain_depth": 2,        # nombre de niveaux de cascade résolus
}


class Settings(dict):
    """dict qui autorise aussi l'accès par attribut : settings.debug"""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as e:
            raise AttributeError(name) from e


def _load_toml_settings():
    if not SETTINGS_TOML_FILE.exists():
        return {}
    try:
        if sys.version_info >= (3, 11):
            import tomllib
        else:
            import tomli as tomllib
    except ImportError:
        return {}
    try:
        with open(SETTINGS_TOML_FILE, "rb") as f:
            raw = tomllib.load(f)
    except (OSError, ValueError):
        return {}
    return {key: raw[key] for key in DEFAULTS if key in raw}


def _load_settings_file():
    data = {}
    if SETTINGS_FILE.exists():
        spec = importlib.util.spec_from_file_location("user_settings", SETTINGS_FILE)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for key in DEFAULTS:
            if hasattr(module, key):
                data[key] = getattr(module, key)
    return data


def _load_env_overrides():
    data = {}
    env_map = {
        "THEFUCK_RULES": "rules",
        "THEFUCK_EXCLUDE_RULES": "exclude_rules",
        "THEFUCK_REQUIRE_CONFIRMATION": "require_confirmation",
        "THEFUCK_WAIT_COMMAND": "wait_command",
        "THEFUCK_NO_COLOR": "no_color",
        "THEFUCK_MAX_SUGGESTIONS": "max_suggestions",
        "THEFUCK_REPEAT_LIMIT": "repeat_limit",
        "THEFUCK_AUTO_CHAIN": "auto_chain",
        "THEFUCK_AUTO_CHAIN_DEPTH": "auto_chain_depth",
    }
    for env_key, setting_key in env_map.items():
        if env_key not in os.environ:
            continue
        raw = os.environ[env_key]
        if setting_key in ("require_confirmation", "no_color", "auto_chain"):
            data[setting_key] = raw.strip().lower() in ("1", "true", "yes", "on")
        elif setting_key in ("rules", "exclude_rules"):
            data[setting_key] = [r.strip() for r in raw.split(":") if r.strip()]
        elif setting_key == "wait_command":
            data[setting_key] = float(raw)
        elif setting_key in ("max_suggestions", "repeat_limit", "auto_chain_depth"):
            data[setting_key] = int(raw)
        else:
            data[setting_key] = raw
    return data


def load_settings():
    settings = dict(DEFAULTS)
    settings.update(_load_toml_settings())
    settings.update(_load_settings_file())
    settings.update(_load_env_overrides())
    if os.environ.get("NO_COLOR"):
        settings["no_color"] = True
    return Settings(settings)
