"""Corrige une commande introuvable en cherchant la plus proche dans $PATH."""
import difflib
import os

priority = 9999


def _all_executables():
    names = set()
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        try:
            for entry in os.scandir(directory):
                if entry.is_file() and os.access(entry.path, os.X_OK):
                    names.add(entry.name)
        except OSError:
            continue
    return names


def match(command):
    output = (command.stderr or "").lower()
    return "command not found" in output or "commande introuvable" in output


def get_new_command(command):
    parts = list(command.script_parts)
    if not parts:
        return None
    typo = parts[0]
    candidates = _all_executables()
    matches = difflib.get_close_matches(typo, candidates, n=1)
    if not matches:
        return None
    parts[0] = matches[0]
    return " ".join(parts)
