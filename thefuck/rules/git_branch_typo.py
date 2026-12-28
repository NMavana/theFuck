"""Corrige une sous-commande git mal orthographiée (ex: 'brnch' -> 'branch')."""
import difflib

GIT_COMMANDS = [
    "add", "branch", "checkout", "clone", "commit", "diff", "fetch",
    "init", "log", "merge", "pull", "push", "rebase", "remote", "reset",
    "status", "stash", "tag", "rm", "mv", "show",
]


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 2
        and parts[0] == "git"
        and ("is not a git command" in output or "git: '" in output)
    )


def get_new_command(command):
    parts = list(command.script_parts)
    typo = parts[1]
    matches = difflib.get_close_matches(typo, GIT_COMMANDS, n=1)
    if not matches:
        return None
    parts[1] = matches[0]
    return " ".join(parts)
