from contextlib import contextmanager
from http.client import HTTPConnection
from threading import Thread

from local_http import server


@contextmanager
def running(resource):
    with server(resource) as http:
        worker = Thread(target=http.serve_forever, args=(0.02,))
        worker.start()

        def get(path, span=None, data=None):
            conn = HTTPConnection(*http.server_address, timeout=3)
            try:
                headers = {"Range": span} if span else {}
                if data is not None:
                    headers["Content-Type"] = "application/json"
                conn.request("POST" if data is not None else "GET", path, data, headers)
                response = conn.getresponse()
                return response.status, response.read(), response.getheader("Content-Range")
            finally:
                conn.close()

        try:
            yield get
        finally:
            http.shutdown()
            worker.join()


def check_http(case, get, path):
    status, body, _ = get(path)
    case.assertEqual(status, 200)
    case.assertEqual(get(path, "bytes=0-2"), (206, body[:3], f"bytes 0-2/{len(body)}"))
    case.assertEqual(get(path, "bytes=-2")[:2], (206, body[-2:]))
    case.assertEqual(get(path, "bytes=9-2")[0], 416)
    case.assertEqual(get("/missing")[0], 404)
