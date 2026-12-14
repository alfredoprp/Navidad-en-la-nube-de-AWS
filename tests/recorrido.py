"""Ejercicio local de la interfaz y handlers reales. Ningún cliente sale a AWS."""
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit
from pathlib import Path
from unittest.mock import patch

import test_app as app

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "frontend"
STATIC = {"index.html": "text/html", "styles.css": "text/css", "app.js": "text/javascript",
          "village.svg": "image/svg+xml", "config.js": "text/javascript",
          "recorrido.js": "text/javascript"}


class Local(app.Christmas):
    """Genera el evento de Stream tras cada cambio en la tabla en memoria."""

    def setUp(self):
        super().setUp()
        self.seq = 0
        self.enterContext(patch.dict(os.environ, THRESHOLD="5"))
        self.enterContext(patch.object(app.common.table, "delete_item", self.delete))

    def reset(self):
        for collection in (self.current, self.events, self.files, self.writes):
            collection.clear()
        self.seq = 0
        self.sns.reset_mock()

    def emit(self, old, new):
        self.seq += 1
        app.stream.handler({"Records": [app.record(self.seq, old, new)]}, None)

    def write(self, Item, ConditionExpression=None, **kwargs):
        old = self.current.get(Item["id_solicitud"])
        if old and ConditionExpression == "attribute_not_exists(id_solicitud)":
            raise app.ClientError({"Error": {"Code": "ConditionalCheckFailedException"}}, "PutItem")
        super().write(Item)
        if old != Item:
            self.emit(old, Item)

    def delete(self, Key, **kwargs):
        old = self.current.pop(Key["id_solicitud"], None)
        if old:
            self.emit(old, None)
        return {"Attributes": old}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, body, kind="application/json"):
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; connect-src 'self'; "
                         "form-action 'none'; frame-ancestors 'none'")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        name = urlsplit(self.path).path.lstrip("/") or "index.html"
        if name.startswith("api/"):
            return self.route()
        if name not in STATIC:
            return self.send_error(404)
        if name == "config.js":
            # Sustituir únicamente el inicio de sesión en el servidor de pruebas.
            body = """const CONFIG={api:'/api',region:'local'};
const localFetch=window.fetch.bind(window);
window.fetch=(url,opts)=>url.startsWith('https://cognito-idp.local.')
  ? Promise.resolve(Response.json({AuthenticationResult:{IdToken:'local'}}))
  : localFetch(url,opts);"""
        elif name == "recorrido.js":
            body = (HERE / name).read_text(encoding="utf-8")
        else:
            body = (WEB / name).read_text(encoding="utf-8")
            if name == "index.html":
                self.server.demo.reset()
                body = body.replace("</head>", '<script defer src="recorrido.js"></script></head>')
        self.reply(200, body, STATIC[name])

    def route(self):
        url = urlsplit(self.path)
        if not url.path.startswith("/api/"):
            return self.send_error(404)
        path = url.path[5:].split("/")
        key = path[1] if len(path) == 2 else None
        route = self.command + " /" + path[0] + ("/{id}" if key else "")
        handlers = {"solicitudes": app.crud, "historial": app.reports,
                    "integridad": app.reports, "incidentes": app.reports, "restaurar": app.recovery}
        if path[0] not in handlers:
            return self.send_error(404)
        event = {"routeKey": route, "pathParameters": {"id": key},
                 "queryStringParameters": dict(parse_qsl(url.query)),
                 "body": self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()}
        result = handlers[path[0]].handler(event, None)
        self.reply(result["statusCode"], result["body"])

    do_POST = do_DELETE = do_PUT = route


if __name__ == "__main__":
    demo = Local()
    try:
        demo.setUp()
        with ThreadingHTTPServer(("127.0.0.1", 8741), Handler) as server:
            server.demo = demo
            print("Prueba aislada en http://127.0.0.1:8741/ · Ctrl+C para cerrar", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        demo.doCleanups()
