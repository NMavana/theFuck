"""Quand apt/apt-get ne trouve pas un paquet, propose de rafraîchir la liste
des paquets avant de réessayer (cause fréquente sur une install fraîche)."""
priority = 400


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 2
        and parts[0] in ("apt", "apt-get")
        and parts[1] == "install"
        and "unable to locate package" in output
    )


def get_new_command(command):
    return f"sudo apt-get update && {command.script}"
