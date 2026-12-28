import importlib

from thefuck import config as config_module
from thefuck.corrector import Correction


def _fresh_history(tmp_path, monkeypatch):
    """Isole l'historique dans un dossier temporaire pour chaque test."""
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    import thefuck.history as history_module
    importlib.reload(history_module)
    monkeypatch.setattr(history_module, "HISTORY_FILE", tmp_path / "history.json")
    return history_module


def test_record_and_recent(tmp_path, monkeypatch):
    history = _fresh_history(tmp_path, monkeypatch)
    history.record("apt-get install vim", "sudo apt-get install vim", "sudo")
    history.record("cd..", "cd ..", "cd_parent")

    entries = history.recent(10)
    assert len(entries) == 2
    assert entries[0]["rule"] == "cd_parent"  # le plus récent en premier
    assert entries[1]["rule"] == "sudo"


def test_rule_usage_counts(tmp_path, monkeypatch):
    history = _fresh_history(tmp_path, monkeypatch)
    history.record("a", "sudo a", "sudo")
    history.record("b", "sudo b", "sudo")
    history.record("cd..", "cd ..", "cd_parent")

    counts = history.rule_usage_counts()
    assert counts["sudo"] == 2
    assert counts["cd_parent"] == 1


def test_rank_by_usage_promotes_frequent_rule():
    from thefuck.cli import _rank_by_usage

    corrections = [
        Correction("no_command", "ls"),
        Correction("sudo", "sudo ls"),
    ]
    ranked = _rank_by_usage(corrections, {"sudo": 5})
    assert ranked[0].rule_name == "sudo"
