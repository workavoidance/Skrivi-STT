import pytest

from whisper_dictate import runtime
from whisper_dictate.models import LocalModelManager, ModelNotInstalledError
from whisper_dictate.windows_startup import startup_manager_for_current_app


def mark_portable(tmp_path, monkeypatch):
    bundle = tmp_path / "USB ø folder"
    bundle.mkdir()
    (bundle / "portable.flag").touch()
    monkeypatch.setattr(runtime.sys, "frozen", True, raising=False)
    monkeypatch.setattr(runtime.sys, "executable", str(bundle / "Skrivi.exe"))
    return bundle


def test_portable_ignores_host_paths_and_disables_startup(tmp_path, monkeypatch):
    bundle = mark_portable(tmp_path, monkeypatch)
    host = tmp_path / "host"
    env = {"LOCALAPPDATA": str(host), "APPDATA": str(host)}
    assert runtime.model_cache_directory(environment=env) == bundle / "data/models"
    assert runtime.settings_directory(environment=env) == bundle / "data/settings"
    assert not host.exists()
    assert not startup_manager_for_current_app().available


def test_moved_bundle_resolves_from_new_executable(tmp_path, monkeypatch):
    bundle = mark_portable(tmp_path, monkeypatch)
    settings = runtime.settings_directory() / "settings.json"
    settings.write_text('{"sentinel": true}')
    moved = tmp_path / "another drive"
    bundle.rename(moved)
    monkeypatch.setattr(runtime.sys, "executable", str(moved / "Skrivi.exe"))
    assert (
        runtime.settings_directory() / settings.name
    ).read_text() == '{"sentinel": true}'


def test_missing_portable_model_never_downloads(tmp_path, monkeypatch):
    mark_portable(tmp_path, monkeypatch)
    manager = LocalModelManager(runtime.model_cache_directory())
    monkeypatch.setattr(
        manager, "install", lambda *a: pytest.fail("Unexpected download")
    )
    with pytest.raises(ModelNotInstalledError, match="portable speech model"):
        manager.resolve_startup_model("small")
