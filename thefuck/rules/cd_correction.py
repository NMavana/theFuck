"""Corrige une faute de frappe dans un nom de dossier pour cd."""
import difflib
from pathlib import Path

priority = 850


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return len(parts) >= 2 and parts[0] == "cd" and (
        "no such file or directory" in output or "can't cd to" in output
    )


def get_new_command(command):
    target = command.script_parts[1]
    has_slash = "/" in target
    parent = Path(target).parent if has_slash else Path(".")
    base = Path(target).name

    try:
        candidates = [p.name for p in parent.iterdir() if p.is_dir()]
    except OSError:
        candidates = []

    matches = difflib.get_close_matches(base, candidates, n=1)
    if not matches:
        return None

    corrected = str(parent / matches[0]) if has_slash else matches[0]
    return f"cd {corrected}"
