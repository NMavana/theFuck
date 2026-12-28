"""Retire l'option de compression (-z/-j/-J) erronée d'une commande tar pour
laisser GNU tar détecter automatiquement le format de l'archive."""


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 2
        and parts[0] == "tar"
        and (
            "not in gzip format" in output
            or "unexpected end of file" in output
            or "does not look like a tar archive" in output
        )
    )


def get_new_command(command):
    parts = command.script_parts
    new_parts = []
    for part in parts:
        if part.startswith("-") and not part.startswith("--"):
            cleaned = "".join(c for c in part if c not in "zjJ")
            if cleaned == "-":
                continue
            new_parts.append(cleaned)
        else:
            new_parts.append(part)
    result = " ".join(new_parts)
    return result if result != command.script.strip() else None
