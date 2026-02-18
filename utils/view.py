import os

VIEWS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "views")

def _read(name):
    path = os.path.join(VIEWS_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def render_template(name, context):
    tpl = _read(name)
    for k, v in (context or {}).items():
        tpl = tpl.replace("{{" + k + "}}", str(v))
    return tpl

def render_page(title, template_name, context):
    content = render_template(template_name, context or {})
    base = render_template("base.html", {"title": title, "content": content})
    return base
