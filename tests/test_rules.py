from thefuck.shell import Command
from thefuck.rules import (
    cd_parent, cd_mkdir, mkdir_p, sudo, git_push, dirty_unzip,
    pip_module_not_found, apt_no_package,
    docker_not_running, ssh_host_key_changed, npm_missing_script,
    tar_wrong_compression, pkg_manager_refresh, sl_ls,
    apt_invalid_operation, no_command_apt_hint,
)
from thefuck.corrector import get_corrections
from thefuck.config import load_settings


def test_cd_parent():
    cmd = Command(script="cd..")
    assert cd_parent.match(cmd)
    assert cd_parent.get_new_command(cmd) == "cd .."


def test_mkdir_p():
    cmd = Command(
        script="mkdir a/b/c",
        stderr="mkdir: cannot create directory 'a/b/c': No such file or directory",
    )
    assert mkdir_p.match(cmd)
    assert mkdir_p.get_new_command(cmd) == "mkdir -p a/b/c"


def test_cd_mkdir():
    cmd = Command(script="cd nouveau_dossier", stderr="cd: no such file or directory: nouveau_dossier")
    assert cd_mkdir.match(cmd)
    assert cd_mkdir.get_new_command(cmd) == "mkdir -p nouveau_dossier && cd nouveau_dossier"


def test_sudo():
    cmd = Command(script="apt-get install vim", stderr="E: Permission denied")
    assert sudo.match(cmd)
    assert sudo.get_new_command(cmd) == "sudo apt-get install vim"


def test_sudo_not_reapplied():
    cmd = Command(script="sudo apt-get install vim", stderr="Permission denied")
    assert not sudo.match(cmd)


def test_git_push_set_upstream():
    cmd = Command(
        script="git push",
        stderr="fatal: The current branch master has no upstream branch.\n"
               "To push the current branch and set the remote as upstream, use\n\n"
               "    git push --set-upstream origin master\n",
    )
    assert git_push.match(cmd)
    assert git_push.get_new_command(cmd) == "git push --set-upstream origin master"


def test_dirty_unzip():
    cmd = Command(script="unzip archive.zip")
    assert dirty_unzip.match(cmd)
    assert dirty_unzip.get_new_command(cmd) == "unzip archive.zip -d archive"


def test_pip_module_not_found():
    cmd = Command(
        script="python3 app.py",
        stderr="Traceback (most recent call last):\n"
               "ModuleNotFoundError: No module named 'requests'\n",
    )
    assert pip_module_not_found.match(cmd)
    assert pip_module_not_found.get_new_command(cmd) == "pip install requests && python3 app.py"


def test_apt_no_package():
    cmd = Command(script="apt-get install libfoo-dev", stderr="E: Unable to locate package libfoo-dev")
    assert apt_no_package.match(cmd)
    assert apt_no_package.get_new_command(cmd) == "sudo apt-get update && apt-get install libfoo-dev"


def test_docker_not_running():
    cmd = Command(
        script="docker ps",
        stderr="Cannot connect to the Docker daemon at unix:///var/run/docker.sock. "
               "Is the docker daemon running?",
    )
    assert docker_not_running.match(cmd)
    assert docker_not_running.get_new_command(cmd) == "sudo systemctl start docker && docker ps"


def test_ssh_host_key_changed():
    cmd = Command(
        script="ssh user@example.com",
        stderr="@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@\n"
               "REMOTE HOST IDENTIFICATION HAS CHANGED!\n"
               "Offending ECDSA key in /home/user/.ssh/known_hosts:42\n",
    )
    assert ssh_host_key_changed.match(cmd)
    assert ssh_host_key_changed.get_new_command(cmd) == (
        "sed -i '42d' /home/user/.ssh/known_hosts && ssh user@example.com"
    )


def test_npm_missing_script(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "package.json").write_text('{"scripts": {"build": "webpack", "start": "node ."}}')
    cmd = Command(script="npm run biuld", stderr="npm ERR! missing script: biuld")
    assert npm_missing_script.match(cmd)
    assert npm_missing_script.get_new_command(cmd) == "npm run build"


def test_tar_wrong_compression():
    cmd = Command(
        script="tar -xzf archive.tar.bz2",
        stderr="gzip: stdin: not in gzip format\ntar: Child returned status 1",
    )
    assert tar_wrong_compression.match(cmd)
    assert tar_wrong_compression.get_new_command(cmd) == "tar -xf archive.tar.bz2"


def _mock_unprivileged_user(monkeypatch):
    from thefuck.rules import pkg_manager_refresh

    monkeypatch.setattr(pkg_manager_refresh.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(
        pkg_manager_refresh.shutil, "which",
        lambda command: "/usr/bin/sudo" if command == "sudo" else None,
    )


def test_pkg_manager_refresh_dnf(monkeypatch):
    _mock_unprivileged_user(monkeypatch)
    cmd = Command(script="dnf install libfoo", stderr="Error: No match for argument: libfoo")
    assert pkg_manager_refresh.match(cmd)
    assert pkg_manager_refresh.get_new_command(cmd) == "sudo dnf makecache && dnf install libfoo"


def test_pkg_manager_refresh_sudo_dnf():
    cmd = Command(
        script="sudo dnf install libfoo",
        stderr="Error: No match for argument: libfoo",
    )
    assert pkg_manager_refresh.match(cmd)
    assert pkg_manager_refresh.get_new_command(cmd) == (
        "sudo dnf makecache && sudo dnf install libfoo"
    )


def test_pkg_manager_refresh_apk(monkeypatch):
    _mock_unprivileged_user(monkeypatch)
    cmd = Command(
        script="apk add libfoo",
        stderr="ERROR: unable to select packages: libfoo (no such package)",
    )
    assert pkg_manager_refresh.match(cmd)
    assert pkg_manager_refresh.get_new_command(cmd) == "sudo apk update && apk add libfoo"


def test_pkg_manager_refresh_xbps(monkeypatch):
    _mock_unprivileged_user(monkeypatch)
    cmd = Command(
        script="doas xbps-install libfoo",
        stderr="Package `libfoo' not found in repository pool.",
    )
    assert pkg_manager_refresh.match(cmd)
    assert pkg_manager_refresh.get_new_command(cmd) == (
        "doas xbps-install -S && doas xbps-install libfoo"
    )


def test_pkg_manager_refresh_does_not_add_privilege_as_root(monkeypatch):
    from thefuck.rules import pkg_manager_refresh

    monkeypatch.setattr(pkg_manager_refresh.os, "geteuid", lambda: 0)
    cmd = Command(
        script="apk add libfoo",
        stderr="ERROR: unable to select packages: libfoo (no such package)",
    )
    assert pkg_manager_refresh.get_new_command(cmd) == "apk update && apk add libfoo"


def test_pkg_manager_refresh_uses_doas_when_sudo_is_unavailable(monkeypatch):
    from thefuck.rules import pkg_manager_refresh

    monkeypatch.setattr(pkg_manager_refresh.os, "geteuid", lambda: 1000)
    monkeypatch.setattr(
        pkg_manager_refresh.shutil, "which",
        lambda command: "/usr/bin/doas" if command == "doas" else None,
    )
    cmd = Command(
        script="xbps-install libfoo",
        stderr="Package `libfoo' not found in repository pool.",
    )
    assert pkg_manager_refresh.get_new_command(cmd) == (
        "doas xbps-install -S && xbps-install libfoo"
    )


def test_sl_ls():
    cmd = Command(script="sl -la")
    assert sl_ls.match(cmd)
    assert sl_ls.get_new_command(cmd) == "ls -la"


def test_apt_invalid_operation():
    cmd = Command(script="sudo apt updates", stderr="E: Invalid operation updates")
    assert apt_invalid_operation.match(cmd)
    assert apt_invalid_operation.get_new_command(cmd) == "sudo apt update"


def test_apt_invalid_operation_without_sudo():
    cmd = Command(script="apt instal vim", stderr="E: Invalid operation instal")
    assert apt_invalid_operation.match(cmd)
    assert apt_invalid_operation.get_new_command(cmd) == "apt install vim"


def test_no_command_apt_hint():
    cmd = Command(
        script="sudi apt updates",
        stderr="Command 'sudi' not found, did you mean:\n"
               "  command 'sudo' from deb sudo (1.9.15p5-3ubuntu5.24.04.2)\n"
               "  command 'sudo' from deb sudo-ldap (1.9.15p5-3ubuntu5.24.04.2)\n"
               "Try: sudo apt install <deb name>\n",
    )
    assert no_command_apt_hint.match(cmd)
    assert no_command_apt_hint.get_new_command(cmd) == "sudo apt updates"


def test_get_corrections_end_to_end():
    settings = load_settings()
    cmd = Command(script="apt-get install vim", stderr="Permission denied")
    corrections = get_corrections(cmd, settings)
    assert any(c.new_command == "sudo apt-get install vim" for c in corrections)
