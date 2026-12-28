"""Rafraîchit les index des gestionnaires de paquets Linux avant de réessayer."""
import os
import shutil


priority = 400

_NOT_FOUND_PATTERNS = {
    "dnf": "no match for argument",
    "yum": "no package",
    "pacman": "target not found",
    "zypper": "not found in package names",
    "apk": "no such package",
    "xbps-install": "not found in repository pool",
}

_REFRESH_CMD = {
    "dnf": "dnf makecache",
    "yum": "yum makecache",
    "pacman": "pacman -Sy",
    "zypper": "zypper refresh",
    "apk": "apk update",
    "xbps-install": "xbps-install -S",
}

_PRIVILEGE_COMMANDS = ("sudo", "doas")


def _get_manager(parts):
    offset = 1 if parts and parts[0] in _PRIVILEGE_COMMANDS else 0
    if len(parts) <= offset:
        return None
    manager = parts[offset]
    if manager not in _REFRESH_CMD:
        return None
    return manager, offset


def _get_privilege_command():
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        return ""
    if shutil.which("sudo"):
        return "sudo"
    if shutil.which("doas"):
        return "doas"
    return "sudo"


def match(command):
    parts = command.script_parts
    manager_info = _get_manager(parts)
    if manager_info is None or len(parts) < manager_info[1] + 2:
        return False
    output = (command.stderr or "").lower()
    manager, _ = manager_info
    return _NOT_FOUND_PATTERNS[manager] in output


def get_new_command(command):
    parts = command.script_parts
    manager_info = _get_manager(parts)
    if manager_info is None:
        return None
    manager, offset = manager_info
    privilege = parts[0] if offset else _get_privilege_command()
    refresh_command = " ".join(filter(None, (privilege, _REFRESH_CMD[manager])))
    return f"{refresh_command} && {command.script}"
