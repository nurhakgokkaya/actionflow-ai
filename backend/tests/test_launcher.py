from pathlib import Path

from app.main import _resolve_frontend_dist
from desktop_launcher import default_db_path, pick_free_port


def test_default_db_path_uses_localappdata(monkeypatch, tmp_path: Path):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    db_path = default_db_path()
    assert db_path == tmp_path / "ActionFlowAI" / "actionflow.db"
    assert db_path.parent.is_dir()


def test_pick_free_port_honors_env(monkeypatch):
    monkeypatch.setenv("ACTIONFLOW_PORT", "9345")
    assert pick_free_port() == 9345


def test_pick_free_port_finds_open_port(monkeypatch):
    monkeypatch.delenv("ACTIONFLOW_PORT", raising=False)
    port = pick_free_port(preferred=8970, max_tries=10)
    assert isinstance(port, int)
    assert 1 <= port <= 65535


def test_resolve_frontend_dist_returns_path():
    dist = _resolve_frontend_dist()
    assert isinstance(dist, Path)
    assert dist.name == "dist"
