"""Ajoute le bit d'exécution quand un script local n'a pas la permission."""


def match(command):
    script = command.script.strip()
    output = (command.stderr or "").lower()
    return script.startswith("./") and "permission denied" in output


def get_new_command(command):
    target = command.script_parts[0]
    return f"chmod +x {target} && {command.script}"
