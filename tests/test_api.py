import json
import threading
import urllib.error
import urllib.request

import pytest

from neqstron import api
from neqstron.core.models import CheckResult, Status
from neqstron.cli import main


@pytest.fixture
def api_server(monkeypatch):
    result = CheckResult(name="Memory", status=Status.OK, summary="40% in use", data={"percent": 40.0})
    monkeypatch.setattr(api.runner, "collect", lambda group=None: [result])
    server = api.create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    thread.join()
    server.server_close()


def _request(url, method="GET", headers=None):
    request = urllib.request.Request(url, method=method, headers=headers or {})
    with urllib.request.urlopen(request) as response:
        return response.status, json.loads(response.read())


def test_api_health_and_groups(api_server):
    status, health = _request(f"{api_server}/api/health")
    assert status == 200
    assert health == {"status": "ok"}

    _, groups = _request(f"{api_server}/api/groups")
    assert "health" in groups["groups"]


def test_post_run_saves_and_exposes_history_and_metrics(api_server):
    status, run = _request(f"{api_server}/api/runs?group=health", method="POST")
    assert status == 201
    assert run["overall"] == "ok"
    assert run["results"][0]["data"]["percent"] == 40.0

    _, runs = _request(f"{api_server}/api/runs")
    assert runs["runs"][0]["id"] == run["id"]
    _, metric_keys = _request(f"{api_server}/api/metrics")
    assert "memory.used_percent" in metric_keys["metrics"]
    _, series = _request(f"{api_server}/api/metrics/memory.used_percent")
    assert series["series"][0]["value"] == 40.0


def test_api_rejects_unknown_run_group(api_server):
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        _request(f"{api_server}/api/runs?group=unknown", method="POST")
    assert exc_info.value.code == 400
    assert "group must be one of" in exc_info.value.read().decode()


def test_api_rejects_cross_origin_run_requests(api_server):
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        _request(
            f"{api_server}/api/runs",
            method="POST",
            headers={"Origin": "https://attacker.example"},
        )
    assert exc_info.value.code == 403
    _, runs = _request(f"{api_server}/api/runs")
    assert runs["runs"] == []


def test_api_returns_not_found_for_missing_run(api_server):
    with pytest.raises(urllib.error.HTTPError) as exc_info:
        _request(f"{api_server}/api/runs/999")
    assert exc_info.value.code == 404


def test_api_serves_frontend_assets_and_history_route(tmp_path):
    web_root = tmp_path / "dist"
    assets = web_root / "assets"
    assets.mkdir(parents=True)
    (web_root / "index.html").write_text("<main>Neqstron</main>", encoding="utf-8")
    (assets / "app.js").write_text("console.log('ready')", encoding="utf-8")
    server = api.create_server(web_root=web_root)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with urllib.request.urlopen(f"{base_url}/") as response:
            assert response.headers["Content-Type"].startswith("text/html")
            assert response.read().decode() == "<main>Neqstron</main>"
        with urllib.request.urlopen(f"{base_url}/runs/42") as response:
            assert response.read().decode() == "<main>Neqstron</main>"
        with urllib.request.urlopen(f"{base_url}/assets/app.js") as response:
            assert response.headers["Content-Type"].startswith(("text/javascript", "application/javascript"))
            assert "ready" in response.read().decode()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_api_binds_only_to_loopback():
    with pytest.raises(ValueError, match="loopback"):
        api.create_server(host="0.0.0.0")


def test_cli_api_option_starts_server(monkeypatch):
    started = []
    monkeypatch.setattr(api, "serve", lambda **options: started.append(options))

    assert main(["--api"]) == 0
    assert started == [{"port": 8765}]
