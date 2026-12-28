"""Ajoute -p à mkdir quand un dossier parent n'existe pas encore."""


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 2
        and parts[0] == "mkdir"
        and "-p" not in parts
        and "no such file or directory" in output
    )


def get_new_command(command):
    parts = command.script_parts
    return " ".join(["mkdir", "-p"] + parts[1:])
