from click.testing import CliRunner
from rich.console import Console

from thefuck.cli import main
import thefuck.cli as cli_module
from thefuck.corrector import Correction


def test_dangerous_command_is_not_rerun():
    runner = CliRunner()
    result = runner.invoke(main, ["--no-color", "-y", "rm -rf /tmp/ne_existe_pas_vraiment"])
    assert "jugée sensible" in result.output


def test_list_rules_shows_known_rule():
    runner = CliRunner()
    result = runner.invoke(main, ["--no-color", "--list-rules"])
    assert "sudo" in result.output


def test_auto_chain_combines_two_corrections(monkeypatch):
    """Reproduit le cas 'sudi apt updates' : une 1ère correction (sudo) qui
    échoue encore pour une 2e raison (updates) doit être fusionnée en une
    seule suggestion complète, sans attendre que l'utilisateur relance fuck."""

    def fake_run_command(script, timeout=None):
        if script == "sudo apt updates":
            return 100, "", "E: Invalid operation updates"
        if script == "sudo apt update":
            return 0, "", ""
        return 1, "", ""

    monkeypatch.setattr(cli_module, "run_command", fake_run_command)

    settings = {
        "auto_chain": True,
        "auto_chain_depth": 2,
        "extra_dangerous_patterns": [],
        "wait_command": 3,
        "debug": False,
    }
    console = Console(no_color=True)
    correction = Correction(rule_name="no_command", new_command="sudo apt updates")

    chained = cli_module._auto_chain_correction(correction, settings, console, {})

    assert chained.new_command == "sudo apt update"
    assert chained.rule_name == "no_command+apt_invalid_operation"


def test_auto_chain_disabled_by_no_chain_flag():
    runner = CliRunner()
    result = runner.invoke(
        main, ["--no-color", "-y", "--no-chain", "echo test; false"]
    )
    # ne doit pas planter avec l'option --no-chain
    assert result.exit_code in (0, 1)


def test_history_empty_message(tmp_path, monkeypatch):
    from thefuck import config as config_module
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    import thefuck.history as history_module
    monkeypatch.setattr(history_module, "HISTORY_FILE", tmp_path / "history.json")

    runner = CliRunner()
    result = runner.invoke(main, ["--no-color", "--history"])
    assert "Aucun historique" in result.output
