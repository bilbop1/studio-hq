"""Small loopback transport. Resources return seekable byte streams."""

import io
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicate field")
    return data


def read_config(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def document(data):
    return "application/json", io.BytesIO(json.dumps(data).encode())


def server(resource, port=0):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            if self.path != "/api/hq/sync":
                return self.send_error(404)
            if self.headers.get("Origin") or self.headers.get("Content-Type") != "application/json":
                return self.send_error(403)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024:
                    raise ValueError
                self.connection.settimeout(4)
                update = json.loads(self.rfile.read(length), object_pairs_hook=unique)
                self.reply(*resource(self.path, update))
            except (ValueError, TypeError, OSError):
                self.send_error(400)

        def do_GET(self):
            try:
                mime, body = resource(self.path)
            except KeyError:
                return self.send_error(404)
            except (ValueError, OSError, TypeError):
                return self.send_error(503)
            self.reply(mime, body)

        def reply(self, mime, body):
            with body:
                size = body.seek(0, 2)
                start, end = 0, size - 1
                requested = self.headers.get("Range")
                if requested is not None:
                    match = re.fullmatch(r"bytes=([0-9]{0,18})-([0-9]{0,18})", requested)
                    if match:
                        left, right = match.groups()
                        if left:
                            start = int(left)
                            if right:
                                end = min(end, int(right))
                        else:
                            start = max(0, size - int(right or 0))
                    if not match or start > end:
                        self.send_response(416)
                        self.send_header("Content-Range", f"bytes */{size}")
                        self.send_header("Content-Length", "0")
                        return self.end_headers()
                body.seek(start)
                remaining = end - start + 1
                self.send_response(206 if requested else 200)
                if requested:
                    self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(remaining))
                self.end_headers()
                while remaining:
                    block = body.read(min(65536, remaining))
                    if not block:
                        break
                    self.wfile.write(block)
                    remaining -= len(block)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(resource, port):
    with server(resource, port) as http:
        print(f"http://127.0.0.1:{http.server_port}", flush=True)
        http.serve_forever()
