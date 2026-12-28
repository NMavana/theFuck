"""Supprime l'entrée obsolète de known_hosts quand SSH refuse une connexion
car la clé de l'hôte distant a changé."""
import re

priority = 200


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").upper()
    return (
        len(parts) >= 1
        and parts[0] in ("ssh", "scp", "sftp")
        and "REMOTE HOST IDENTIFICATION HAS CHANGED" in output
    )


def get_new_command(command):
    m = re.search(r"Offending \S+ key in ([^\s:]+):(\d+)", command.stderr or "")
    if not m:
        return None
    known_hosts_file, line_no = m.group(1), m.group(2)
    return f"sed -i '{line_no}d' {known_hosts_file} && {command.script}"
