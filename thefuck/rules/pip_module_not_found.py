"""Suggère `pip install <module>` quand un script Python échoue avec
ModuleNotFoundError / ImportError."""
import re

priority = 300

_PATTERN = re.compile(r"(?:ModuleNotFoundError|ImportError): No module named '?([\w.\-]+)'?")


def match(command):
    return bool(_PATTERN.search(command.stderr or ""))


def get_new_command(command):
    m = _PATTERN.search(command.stderr or "")
    if not m:
        return None
    module = m.group(1).split(".")[0]
    return f"pip install {module} && {command.script}"
