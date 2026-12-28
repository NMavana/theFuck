from thefuck.shell import is_dangerous, run_command


def test_is_dangerous_rm_rf():
    assert is_dangerous("rm -rf /tmp/projet")


def test_is_dangerous_git_push_force():
    assert is_dangerous("git push --force origin main")


def test_is_dangerous_shutdown():
    assert is_dangerous("sudo shutdown now")


def test_is_dangerous_false_for_normal_command():
    assert not is_dangerous("apt-get install vim")
    assert not is_dangerous("cd some/folder")


def test_is_dangerous_extra_patterns():
    assert not is_dangerous("monoutil --reset-tout")
    assert is_dangerous("monoutil --reset-tout", extra_patterns=[r"--reset-tout"])


def test_run_command_timeout():
    returncode, stdout, stderr = run_command("sleep 2", timeout=0.2)
    assert returncode is None


def test_run_command_normal():
    returncode, stdout, stderr = run_command("echo bonjour", timeout=5)
    assert returncode == 0
    assert "bonjour" in stdout
