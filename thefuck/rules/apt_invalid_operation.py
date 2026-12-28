"""Corrige une sous-commande apt/apt-get mal orthographiée
(ex: 'apt updates' -> 'apt update')."""
import difflib

priority = 350

APT_OPERATIONS = [
    "update", "upgrade", "full-upgrade", "install", "reinstall", "remove",
    "purge", "autoremove", "autoclean", "clean", "list", "search", "show",
    "depends", "rdepends", "policy", "source", "build-dep", "download",
    "changelog", "satisfy", "edit-sources", "moo",
]


def _apt_index(parts):
    """Position de 'apt'/'apt-get' dans la commande (gère un préfixe 'sudo')."""
    for i, part in enumerate(parts):
        if part in ("apt", "apt-get"):
            return i
        if part not in ("sudo",):
            return None
    return None


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return _apt_index(parts) is not None and "invalid operation" in output


def get_new_command(command):
    parts = list(command.script_parts)
    apt_idx = _apt_index(parts)
    if apt_idx is None:
        return None

    typo_index = next(
        (i for i in range(apt_idx + 1, len(parts)) if not parts[i].startswith("-")),
        None,
    )
    if typo_index is None:
        return None

    typo = parts[typo_index]
    matches = difflib.get_close_matches(typo, APT_OPERATIONS, n=1)
    if not matches:
        return None

    parts[typo_index] = matches[0]
    return " ".join(parts)
