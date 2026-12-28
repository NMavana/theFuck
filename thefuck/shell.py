"""Représentation d'une commande shell et intégration bash/zsh/fish."""
import re
import shlex
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class Command:
    script: str
    stdout: str = ""
    stderr: str = ""

    @property
    def script_parts(self):
        try:
            return shlex.split(self.script)
        except ValueError:
            return self.script.split()


# Motifs de commandes à ne jamais ré-exécuter automatiquement : pour trouver
# une correction, on relance la commande échouée afin d'en capturer la
# sortie, mais pour une commande destructive/non-idempotente la rejouer une
# 2e fois peut avoir de vraies conséquences (suppression, requête réseau qui
# écrit des données, redémarrage...). Dans ces cas on ne rejoue pas : on
# tente quand même de trouver une correction, mais sans sortie capturée.
DEFAULT_DANGEROUS_PATTERNS = [
    r"\brm\s+(-\w*r\w*f\w*|-\w*f\w*r\w*)\b",   # rm -rf / rm -fr (et variantes)
    r"\bdd\s+if=",
    r"\bmkfs(\.\w+)?\b",
    r"\bgit\s+push\b[^\n]*(--force\b|-f\b)",
    r"\bgit\s+reset\s+--hard\b",
    r"\b(docker\s+(rm|rmi)|kubectl\s+delete)\b[^\n]*(-f\b|--force\b)",
    r"\bkubectl\s+delete\b",
    r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:",   # bombe à fourche
    r"\b(shutdown|reboot|poweroff|halt)\b",
    r"\bchmod\s+-R\s+777\s+/",
    r"\bchown\s+-R\b[^\n]*\s/\s*$",
    r">\s*/dev/sd[a-z]\b",
    r"\btruncate\s+-s\s*0\b",
    r"\bcurl\b[^\n]*-X\s*(POST|PUT|DELETE|PATCH)",
    r"\bwget\b[^\n]*--post-(data|file)",
    r"\bnpm\s+publish\b",
    r"\bdrop\s+(table|database)\b",
]


def is_dangerous(script, extra_patterns=None):
    """Indique si une commande correspond à un motif jugé destructif ou non
    idempotent, et ne doit donc pas être ré-exécutée automatiquement."""
    patterns = list(DEFAULT_DANGEROUS_PATTERNS) + list(extra_patterns or [])
    return any(re.search(p, script, re.IGNORECASE) for p in patterns)


def _get_shell_executable():
    """Préfère bash, mais accepte sh sur les systèmes qui ne l'installent pas."""
    for shell_name in ("bash", "sh"):
        executable = shutil.which(shell_name)
        if executable:
            return executable
    raise FileNotFoundError("Aucun shell compatible trouvé (bash ou sh requis).")


def run_command(script, timeout=None):
    """Relance une commande et capture stdout/stderr/code de retour.
    Préfère bash pour conserver les messages d'erreur habituels, avec un
    repli sur sh pour les systèmes qui ne fournissent pas bash.

    Si `timeout` (secondes) est fourni et dépassé (ex: la commande attend une
    entrée utilisateur), retourne (None, stdout_partiel, stderr_partiel) au
    lieu de bloquer indéfiniment."""
    try:
        proc = subprocess.run(
            script,
            shell=True,
            executable=_get_shell_executable(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
        )
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout or ""
        stderr = exc.stderr or ""
        return None, stdout, stderr


_BASH_ALIAS = """\
thefuck_fn() {{
    local TF_PY TF_CMD
    if command -v thefuck >/dev/null 2>&1; then TF_PY=thefuck; else TF_PY="python3 -m thefuck"; fi
    TF_CMD=$(
        PYTHONIOENCODING=utf-8 $TF_PY "$(fc -ln -1)"
    )
    if [ -n "$TF_CMD" ]; then
        eval "$TF_CMD"
        history -s "$TF_CMD"
    fi
}}
alias {alias}=thefuck_fn
"""

_ZSH_ALIAS = """\
thefuck_fn() {{
    local TF_PY TF_CMD
    if command -v thefuck >/dev/null 2>&1; then TF_PY=thefuck; else TF_PY="python3 -m thefuck"; fi
    TF_CMD=$(
        PYTHONIOENCODING=utf-8 $TF_PY "$(fc -ln -1)"
    )
    if [ -n "$TF_CMD" ]; then
        eval "$TF_CMD"
        print -s "$TF_CMD"
    fi
}}
alias {alias}=thefuck_fn
"""

_FISH_ALIAS = """\
function thefuck_fn
    if command -v thefuck >/dev/null 2>&1
        set -l TF_CMD (PYTHONIOENCODING=utf-8 thefuck $history[1])
    else
        set -l TF_CMD (PYTHONIOENCODING=utf-8 python3 -m thefuck $history[1])
    end
    if test -n "$TF_CMD"
        eval $TF_CMD
        builtin history append -- "$TF_CMD"
    end
end
abbr -a {alias} thefuck_fn
"""

ALIAS_TEMPLATES = {"bash": _BASH_ALIAS, "zsh": _ZSH_ALIAS, "fish": _FISH_ALIAS}


def get_alias_script(shell_name, alias):
    template = ALIAS_TEMPLATES.get(shell_name, _BASH_ALIAS)
    return template.format(alias=alias)
