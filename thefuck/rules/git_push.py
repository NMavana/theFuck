"""Ajoute --set-upstream quand git push échoue faute de branche amont."""
import re


def match(command):
    parts = command.script_parts
    output = command.stderr or ""
    return (
        len(parts) >= 2
        and parts[0] == "git"
        and parts[1] == "push"
        and "set-upstream" in output
    )


def get_new_command(command):
    m = re.search(r"git push --set-upstream [^\n]+", command.stderr or "")
    if m:
        return m.group(0).strip()
    return f"{command.script} --set-upstream origin HEAD"
