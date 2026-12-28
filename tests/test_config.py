import importlib

from thefuck import config as config_module


def test_defaults_include_new_settings():
    settings = config_module.load_settings()
    assert settings["max_suggestions"] == 5
    assert settings["repeat_limit"] == 5
    assert settings["extra_dangerous_patterns"] == []


def test_toml_settings_are_loaded(tmp_path, monkeypatch):
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config_module, "SETTINGS_FILE", tmp_path / "settings.py")
    monkeypatch.setattr(config_module, "SETTINGS_TOML_FILE", tmp_path / "settings.toml")
    (tmp_path / "settings.toml").write_text(
        'max_suggestions = 3\nrequire_confirmation = false\n'
    )
    settings = config_module.load_settings()
    assert settings["max_suggestions"] == 3
    assert settings["require_confirmation"] is False


def test_python_settings_override_toml(tmp_path, monkeypatch):
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config_module, "SETTINGS_FILE", tmp_path / "settings.py")
    monkeypatch.setattr(config_module, "SETTINGS_TOML_FILE", tmp_path / "settings.toml")
    (tmp_path / "settings.toml").write_text("max_suggestions = 3\n")
    (tmp_path / "settings.py").write_text("max_suggestions = 7\n")
    settings = config_module.load_settings()
    assert settings["max_suggestions"] == 7


def test_env_overrides_everything(tmp_path, monkeypatch):
    monkeypatch.setattr(config_module, "CONFIG_DIR", tmp_path)
    monkeypatch.setattr(config_module, "SETTINGS_FILE", tmp_path / "settings.py")
    monkeypatch.setattr(config_module, "SETTINGS_TOML_FILE", tmp_path / "settings.toml")
    (tmp_path / "settings.py").write_text("max_suggestions = 7\n")
    monkeypatch.setenv("THEFUCK_MAX_SUGGESTIONS", "9")
    settings = config_module.load_settings()
    assert settings["max_suggestions"] == 9
