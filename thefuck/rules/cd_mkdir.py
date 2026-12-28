"""Crée le dossier avant d'y aller quand cd échoue car il n'existe pas."""
priority = 900


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 2
        and parts[0] == "cd"
        and (
            "no such file or directory" in output
            or "not a directory" in output
            or "can't cd to" in output
        )
    )


def get_new_command(command):
    path = command.script_parts[1]
    return f"mkdir -p {path} && cd {path}"
