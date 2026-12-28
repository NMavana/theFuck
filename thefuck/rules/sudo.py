"""Ajoute sudo quand la commande échoue par manque de permission."""
priority = 100

_PATTERNS = (
    "permission denied",
    "eacces",
    "you don't have permission",
    "operation not permitted",
    "root privilege",
)


def match(command):
    if command.script.strip().startswith("sudo "):
        return False
    output = ((command.stderr or "") + (command.stdout or "")).lower()
    return any(p in output for p in _PATTERNS)


def get_new_command(command):
    return f"sudo {command.script}"
