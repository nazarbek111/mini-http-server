import re
from dataclasses import dataclass

_status_text = {
    200: "OK",
    400: "Bad Request",
    404: "Not Found",
    405: "Method Not Allowed",
    500: "Internal Server Error",
}

@dataclass
class Request:
    method: str
    path: str
    version: str
    headers: dict
    body: bytes

class HTTPError(Exception):
    def __init__(self, status, message=None):
        self.status = int(status)
        self.message = message or _status_text.get(self.status, "")
        super().__init__(self.message)

def _recv_until(conn, marker, max_bytes=1024*1024):
    data = b""
    while marker not in data:
        chunk = conn.recv(4096)
        if not chunk:
            break
        data += chunk
        if len(data) > max_bytes:
            raise HTTPError(400, "Bad Request")
    return data

def parse_request(conn):
    raw = _recv_until(conn, b"\r\n\r\n")
    if b"\r\n\r\n" not in raw:
        raise HTTPError(400, "Bad Request")
    head, rest = raw.split(b"\r\n\r\n", 1)
    try:
        lines = head.decode("iso-8859-1").split("\r\n")
    except Exception:
        raise HTTPError(400, "Bad Request")
    if not lines or not lines[0].strip():
        raise HTTPError(400, "Bad Request")
    parts = lines[0].split()
    if len(parts) != 3:
        raise HTTPError(400, "Bad Request")
    method, path, version = parts[0].upper(), parts[1], parts[2]
    if not version.startswith("HTTP/"):
        raise HTTPError(400, "Bad Request")
    headers = {}
    for line in lines[1:]:
        if not line:
            continue
        if ":" not in line:
            raise HTTPError(400, "Bad Request")
        k, v = line.split(":", 1)
        headers[k.strip().lower()] = v.strip()
    body = b""
    if method in ("POST", "PUT", "PATCH"):
        cl = headers.get("content-length")
        if cl is not None:
            try:
                length = int(cl)
            except Exception:
                raise HTTPError(400, "Bad Request")
            body = rest
            while len(body) < length:
                chunk = conn.recv(min(4096, length - len(body)))
                if not chunk:
                    break
                body += chunk
            body = body[:length]
        else:
            body = rest
    return Request(method=method, path=path, version=version, headers=headers, body=body)

def build_response(status, headers, body):
    status = int(status)
    reason = _status_text.get(status, "OK")
    if body is None:
        body = b""
    if isinstance(body, str):
        body = body.encode("utf-8")
    hdrs = {k: v for k, v in (headers or {}).items()}
    hdrs.setdefault("Content-Length", str(len(body)))
    hdrs.setdefault("Connection", "close")
    head_lines = [f"HTTP/1.1 {status} {reason}"]
    for k, v in hdrs.items():
        head_lines.append(f"{k}: {v}")
    head = ("\r\n".join(head_lines) + "\r\n\r\n").encode("iso-8859-1")
    return head + body

def guess_mime(path):
    import mimetypes
    ctype, _ = mimetypes.guess_type(path)
    return ctype

def safe_join(root, rel):
    import os
    rel = rel.lstrip("/").replace("\\", "/")
    if ".." in rel.split("/"):
        return None
    full = os.path.normpath(os.path.join(root, rel))
    if not full.startswith(os.path.normpath(root) + os.sep) and os.path.normpath(full) != os.path.normpath(root):
        return None
    return full

def read_file_bytes(path):
    try:
        with open(path, "rb") as f:
            return f.read()
    except Exception:
        return None
