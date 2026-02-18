import socket
import time
from concurrent.futures import ThreadPoolExecutor
from utils.http import parse_request, build_response, HTTPError
from utils.logger import log_request, log_connection
from router import Router
from controllers import home, about, get_time, echo, static_file

class HTTPServer:
    def __init__(self, host="0.0.0.0", port=8080, workers=32, backlog=256):
        self.host = host
        self.port = port
        self.workers = workers
        self.backlog = backlog
        self.router = Router()
        self._register_routes()
        self._sock = None
        self._pool = None

    def _register_routes(self):
        self.router.add("GET", "/", home)
        self.router.add("GET", "/about", about)
        self.router.add("GET", "/api/time", get_time)
        self.router.add("POST", "/echo", echo)
        self.router.set_static_handler(static_file)

    def serve_forever(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(self.backlog)
        self._pool = ThreadPoolExecutor(max_workers=self.workers)
        print(f"Listening on http://{self.host}:{self.port} (workers={self.workers})")
        try:
            while True:
                conn, addr = self._sock.accept()
                log_connection(addr)
                self._pool.submit(self._handle_client, conn, addr)
        finally:
            try:
                self._sock.close()
            except Exception:
                pass
            if self._pool:
                self._pool.shutdown(wait=False)

    def _handle_client(self, conn, addr):
        start = time.perf_counter()
        status = 500
        method = "-"
        path = "-"
        try:
            conn.settimeout(5)
            req = parse_request(conn)
            method, path = req.method, req.path
            handler = self.router.match(req.method, req.path)
            if handler is None:
                raise HTTPError(404, "Not Found")
            status, headers, body = handler(req)
            raw = build_response(status, headers, body)
            conn.sendall(raw)
        except HTTPError as e:
            status = e.status
            raw = build_response(e.status, {"Content-Type": "text/plain; charset=utf-8"}, (e.message or "").encode("utf-8"))
            try:
                conn.sendall(raw)
            except Exception:
                pass
        except Exception:
            status = 400
            raw = build_response(400, {"Content-Type": "text/plain; charset=utf-8"}, b"Bad Request")
            try:
                conn.sendall(raw)
            except Exception:
                pass
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            log_request(addr, method, path, status, elapsed_ms)
            try:
                conn.close()
            except Exception:
                pass

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--workers", type=int, default=32)
    args = parser.parse_args()
    HTTPServer(host=args.host, port=args.port, workers=args.workers).serve_forever()

if __name__ == "__main__":
    main()
