"""Corrige cd.. en cd .."""


def match(command):
    return command.script.strip() == "cd.."


def get_new_command(command):
    return "cd .."
