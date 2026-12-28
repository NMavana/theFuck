"""Équivalent de apt_no_package pour les autres gestionnaires de paquets
(dnf, yum, pacman, zypper) : rafraîchit le cache avant de réessayer."""
priority = 400

_NOT_FOUND_PATTERNS = {
    "dnf": "no match for argument",
    "yum": "no package",
    "pacman": "target not found",
    "zypper": "not found in package names",
}

_REFRESH_CMD = {
    "dnf": "sudo dnf makecache",
    "yum": "sudo yum makecache",
    "pacman": "sudo pacman -Sy",
    "zypper": "sudo zypper refresh",
}


def match(command):
    parts = command.script_parts
    if len(parts) < 2 or parts[0] not in _REFRESH_CMD:
        return False
    output = (command.stderr or "").lower()
    return _NOT_FOUND_PATTERNS[parts[0]] in output


def get_new_command(command):
    manager = command.script_parts[0]
    return f"{_REFRESH_CMD[manager]} && {command.script}"
