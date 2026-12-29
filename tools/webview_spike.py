"""Open the local API health endpoint in a pywebview window for a Windows smoke test."""
import threading

from neqstron.api import create_server

try:
    import webview
except ImportError as exc:
    raise SystemExit('Install the desktop extra first: pip install -e ".[desktop]"') from exc


def main() -> None:
    server = create_server()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    address, port = server.server_address[:2]
    try:
        webview.create_window(
            "Neqstron - pywebview spike",
            f"http://{address}:{port}/api/health",
            width=900,
            height=600,
        )
        webview.start(gui="edgechromium")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
