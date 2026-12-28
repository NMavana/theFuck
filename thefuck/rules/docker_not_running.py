"""Démarre le service Docker si le démon n'est pas lancé."""


def match(command):
    parts = command.script_parts
    output = (command.stderr or "").lower()
    return (
        len(parts) >= 1
        and parts[0] == "docker"
        and ("cannot connect to the docker daemon" in output
             or "is the docker daemon running" in output)
    )


def get_new_command(command):
    return f"sudo systemctl start docker && {command.script}"
