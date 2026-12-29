from __future__ import annotations

import ipaddress
import json
import sqlite3
import sys
from collections.abc import Callable
from contextlib import closing
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from neqstron import history, runner
from neqstron.core.models import CheckResult

_HISTORY_ERRORS = (OSError, sqlite3.Error, history.HistoryError)


class _Handler(BaseHTTPRequestHandler):
    server_version = "Neqstron"
    sys_version = ""

    def _expected_host(self) -> str:
        address, port = self.server.server_address[:2]
        host = f"[{address}]" if ":" in address else address
        return f"{host}:{port}"

    def _request_is_local(self) -> bool:
        expected_host = self._expected_host()
        if self.headers.get("Host", "").casefold() != expected_host.casefold():
            return False
        origin = self.headers.get("Origin")
        if origin is None:
            return True
        parsed_origin = urlsplit(origin)
        return (
            parsed_origin.scheme == "http"
            and parsed_origin.netloc.casefold() == expected_host.casefold()
            and parsed_origin.path in ("", "/")
            and not parsed_origin.query
            and not parsed_origin.fragment
        )

    def _send_json(self, status: HTTPStatus, body: object) -> None:
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(encoded)

    def _query_limit(self, query: dict[str, list[str]], default: int) -> int | None:
        values = query.get("limit", [])
        if not values:
            return default
        if len(values) != 1:
            return None
        try:
            limit = int(values[0])
        except ValueError:
            return None
        return limit if 1 <= limit <= 200 else None

    def _history_response(self, operation: Callable[[sqlite3.Connection], object]) -> None:
        try:
            with closing(history.connect()) as conn:
                body = operation(conn)
        except _HISTORY_ERRORS as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Could not access history: {exc}"})
            return
        self._send_json(HTTPStatus.OK, body)

    def do_GET(self) -> None:
        if not self._request_is_local():
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "requests must come from the local API origin"})
            return
        request = urlsplit(self.path)
        query = parse_qs(request.query, keep_blank_values=True)

        if request.path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok"})
            return
        if request.path == "/api/groups":
            self._send_json(HTTPStatus.OK, {"groups": list(runner.GROUPS)})
            return
        if request.path == "/api/runs":
            limit = self._query_limit(query, 20)
            if limit is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "limit must be an integer from 1 to 200"})
                return
            self._history_response(lambda conn: {"runs": history.list_runs(conn, limit)})
            return
        if request.path.startswith("/api/runs/"):
            run_id_text = request.path.removeprefix("/api/runs/")
            try:
                run_id = int(run_id_text)
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "run ID must be an integer"})
                return

            try:
                with closing(history.connect()) as conn:
                    run = history.get_run(conn, run_id)
            except _HISTORY_ERRORS as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Could not access history: {exc}"})
                return
            if run is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "run not found"})
                return
            self._send_json(HTTPStatus.OK, run)
            return
        if request.path == "/api/metrics":
            self._history_response(lambda conn: {"metrics": history.metric_keys(conn)})
            return
        if request.path.startswith("/api/metrics/"):
            key = unquote(request.path.removeprefix("/api/metrics/"))
            limit = self._query_limit(query, 200)
            if not key or limit is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "metric key is required and limit must be 1 to 200"})
                return
            self._history_response(lambda conn: {"key": key, "series": history.metric_series(conn, key, limit)})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

    def do_POST(self) -> None:
        if not self._request_is_local():
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "requests must come from the local API origin"})
            return
        request = urlsplit(self.path)
        if request.path != "/api/runs":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
            return

        query = parse_qs(request.query, keep_blank_values=True)
        groups = query.get("group", [])
        if len(groups) > 1 or (groups and groups[0] not in runner.GROUPS):
            self._send_json(
                HTTPStatus.BAD_REQUEST,
                {"error": f"group must be one of: {', '.join(runner.GROUPS)}"},
            )
            return

        results: list[CheckResult] = runner.collect(groups[0] if groups else None)
        try:
            with closing(history.connect()) as conn:
                run_id = history.save_run(conn, results)
                run = history.get_run(conn, run_id)
        except _HISTORY_ERRORS as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Could not save run to history: {exc}"})
            return
        if run is None:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "Saved run could not be read back"})
            return
        self._send_json(HTTPStatus.CREATED, run)


def create_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    try:
        is_loopback = ipaddress.ip_address(host).is_loopback
    except ValueError as exc:
        raise ValueError("The API host must be a loopback IP address.") from exc
    if not is_loopback:
        raise ValueError("The API may only listen on a loopback IP address.")
    return ThreadingHTTPServer((host, port), _Handler)


def serve(host: str = "127.0.0.1", port: int = 0) -> None:
    server = create_server(host, port)
    address, actual_port = server.server_address[:2]
    display_host = f"[{address}]" if ":" in address else address
    print(f"Neqstron API listening at http://{display_host}:{actual_port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Neqstron API.", file=sys.stderr)
    finally:
        server.server_close()
