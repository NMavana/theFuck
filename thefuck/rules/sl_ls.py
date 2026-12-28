"""Corrige la faute de frappe classique 'sl' en 'ls'."""


def match(command):
    script = command.script.strip()
    return script == "sl" or script.startswith("sl ")


def get_new_command(command):
    return "ls" + command.script.strip()[2:]
