"""Ajoute -d <dossier> à unzip pour éviter d'étaler les fichiers en vrac."""


def match(command):
    parts = command.script_parts
    return len(parts) >= 2 and parts[0] == "unzip" and "-d" not in parts


def get_new_command(command):
    parts = command.script_parts
    archive = parts[1]
    folder = archive.rsplit(".", 1)[0]
    return " ".join(["unzip", archive, "-d", folder])
