"""Corrige une faute de frappe dans le nom d'un script npm/yarn en le
comparant à ceux déclarés dans package.json."""
import difflib
import json
from pathlib import Path


def match(command):
    parts = command.script_parts
    output = ((command.stderr or "") + (command.stdout or "")).lower()
    return (
        len(parts) >= 3
        and parts[0] in ("npm", "yarn")
        and parts[1] == "run"
        and ("missing script" in output or "command not found" in output)
    )


def get_new_command(command):
    parts = list(command.script_parts)
    typo = parts[2]

    pkg_file = Path("package.json")
    if not pkg_file.exists():
        return None
    try:
        data = json.loads(pkg_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None

    scripts = list((data.get("scripts") or {}).keys())
    matches = difflib.get_close_matches(typo, scripts, n=1)
    if not matches:
        return None

    parts[2] = matches[0]
    return " ".join(parts)
