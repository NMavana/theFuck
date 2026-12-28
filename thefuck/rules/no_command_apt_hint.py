"""Sur Ubuntu/Debian, bash intègre `command-not-found` qui suggère déjà le
bon exécutable dans son message d'erreur, ex :

    Command 'sudi' not found, did you mean:
      command 'sudo' from deb sudo (1.9.15p5-3ubuntu5.24.04.2)
      command 'sudo' from deb sudo-ldap (1.9.15p5-3ubuntu5.24.04.2)
    Try: sudo apt install <deb name>

C'est plus fiable que de deviner via le $PATH local (no_command) : on
utilise cet indice en priorité quand il est présent."""
import re

priority = 50  # avant no_command (9999) : on fait confiance à l'indice natif

_HINT_PATTERN = re.compile(r"command '([\w.\-]+)' from (?:deb|package)", re.IGNORECASE)


def match(command):
    output = command.stderr or ""
    return "did you mean" in output.lower() and bool(_HINT_PATTERN.search(output))


def get_new_command(command):
    parts = list(command.script_parts)
    if not parts:
        return None
    m = _HINT_PATTERN.search(command.stderr or "")
    if not m:
        return None
    parts[0] = m.group(1)
    return " ".join(parts)
