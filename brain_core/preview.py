"""Serve an exported workspace on the loopback interface."""

from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class PreviewHandler(SimpleHTTPRequestHandler):
    """Serve the published files and use the themed error page for misses."""

    def list_directory(self, path):
        self.send_error(HTTPStatus.NOT_FOUND)
        return None

    def send_head(self):
        target = Path(self.translate_path(self.path))
        if not target.resolve().is_relative_to(Path(self.directory).resolve()):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code != HTTPStatus.NOT_FOUND:
            return super().send_error(code, message, explain)
        try:
            page = (Path(self.directory) / "404.html").read_bytes()
        except OSError:
            return super().send_error(code, message, explain)
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(page)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(page)


def serve(directory: Path, port: int) -> None:
    """Run a local preview until interrupted. Require a built site."""
    required = ("index.html", "search-index.json")
    if not all((directory / name).is_file() for name in required):
        raise ValueError(
            f"No exported workspace in {directory}. Run brain export first.")
    handler = partial(PreviewHandler, directory=str(directory.resolve()))
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Serving {directory} at {url}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
