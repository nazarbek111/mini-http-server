class Router:
    def __init__(self):
        self._routes = {}
        self._static_handler = None

    def add(self, method, path, handler):
        self._routes[(method.upper(), path)] = handler

    def match(self, method, path):
        key = (method.upper(), path)
        if key in self._routes:
            return self._routes[key]
        if self._static_handler and method.upper() == "GET" and path.startswith("/static/"):
            return self._static_handler
        return None

    def set_static_handler(self, handler):
        self._static_handler = handler
