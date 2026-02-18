import json
from datetime import datetime, timezone
from utils.view import render_page
from utils.http import HTTPError, guess_mime, safe_join, read_file_bytes

def home(req):
    html = render_page("Home", "home.html", {"title": "Mini HTTP Server", "content": "It works. Try /about, /api/time, POST /echo."})
    return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

def about(req):
    html = render_page("About", "about.html", {"title": "About", "content": "Raw sockets, routing, controllers, templates, logging, concurrency."})
    return 200, {"Content-Type": "text/html; charset=utf-8"}, html.encode("utf-8")

def get_time(req):
    payload = {"utc": datetime.now(timezone.utc).isoformat()}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return 200, {"Content-Type": "application/json; charset=utf-8"}, body

def echo(req):
    text = (req.body or b"").decode("utf-8", errors="replace")
    payload = {"echo": text}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return 200, {"Content-Type": "application/json; charset=utf-8"}, body

def static_file(req):
    rel = req.path[len("/static/"):]
    full = safe_join("static", rel)
    if full is None:
        raise HTTPError(404, "Not Found")
    data = read_file_bytes(full)
    if data is None:
        raise HTTPError(404, "Not Found")
    ctype = guess_mime(full) or "application/octet-stream"
    return 200, {"Content-Type": ctype}, data
