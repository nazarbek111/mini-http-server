import time

def _ts():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

def log_connection(addr):
    ip, port = addr[0], addr[1]
    print(f"[{_ts()}] CONNECT {ip}:{port}")

def log_request(addr, method, path, status, elapsed_ms):
    ip, port = addr[0], addr[1]
    ms = int(elapsed_ms)
    print(f"[{_ts()}] {ip}:{port} {method} {path} -> {status} ({ms}ms)")
