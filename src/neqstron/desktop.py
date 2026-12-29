from __future__ import annotations

import sys
import threading

from neqstron.api import create_server, frontend_dist_path


def launch() -> int:
    try:
        import webview
    except ImportError as exc:
        print(
            'The desktop UI requires pywebview. Reinstall with the "desktop" extra.',
            file=sys.stderr,
        )
        return 1

    web_root = frontend_dist_path()
    if not (web_root / "index.html").is_file():
        print("The bundled UI is missing. Build the frontend before packaging Neqstron.", file=sys.stderr)
        return 1

    server = create_server(port=0, web_root=web_root)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    address, port = server.server_address[:2]
    try:
        webview.create_window(
            "Neqstron",
            f"http://{address}:{port}/",
            width=1440,
            height=940,
            min_size=(960, 680),
        )
        webview.start(gui="edgechromium")
    finally:
        server.shutdown()
        server.server_close()
    return 0
