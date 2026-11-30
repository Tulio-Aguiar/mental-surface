"""Servidor local: serve viz/ e expõe GET /api/buscar (somente leitura, só 127.0.0.1).

Uso: python pipeline/servir.py [--porta 8000] [--banco ARQ]
API: /api/buscar?q=...&corpo=...&de=...&ate=...&titulo=...&max=...
"""
import argparse
import json
import sqlite3
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from buscar import BANCO_PADRAO, buscar
from comum import RAIZ

PASTA_VIZ = RAIZ / "viz"
config = {"banco": BANCO_PADRAO}


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # no Windows, True permitiria vários servidores na mesma porta


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(PASTA_VIZ), **kw)

    def _json(self, status, corpo):
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(dados)

    def end_headers(self):
        if not self.path.startswith("/api/"):
            self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/buscar":
            return self._buscar(parse_qs(url.query))
        if url.path.lower().endswith(".sqlite"):
            return self.send_error(404)
        return super().do_GET()

    def _buscar(self, qs):
        def p(nome):
            return (qs.get(nome, [""])[0]).strip() or None

        banco = config["banco"]
        if not Path(banco).is_file():
            return self._json(503, {"erro": "índice de busca ausente; rode: python pipeline/indexar_busca.py"})
        consulta = p("q")
        if not consulta:
            return self._json(400, {"erro": "parâmetro q é obrigatório"})
        try:
            maximo = int(p("max") or 10)
        except ValueError:
            return self._json(400, {"erro": "max deve ser inteiro"})
        try:
            res = buscar(banco, consulta, corpo=p("corpo"), de=p("de"), ate=p("ate"),
                         titulo=p("titulo"), maximo=min(max(maximo, 1), 100))
        except ValueError as e:
            return self._json(400, {"erro": str(e)})
        except sqlite3.Error as e:
            return self._json(503, {"erro": f"índice de busca ilegível ({e}); reindexe com indexar_busca.py"})
        return self._json(200, res)

    def log_message(self, fmt, *args):
        sys.stderr.write("%s\n" % (fmt % args))


def main():
    ap = argparse.ArgumentParser(description="Servidor local do Mental Surface (127.0.0.1).")
    ap.add_argument("--porta", type=int, default=8000)
    ap.add_argument("--banco", default=str(BANCO_PADRAO))
    args = ap.parse_args()
    config["banco"] = Path(args.banco)
    srv = Servidor(("127.0.0.1", args.porta), Handler)
    print(f"http://127.0.0.1:{args.porta}/  (Ctrl+C para sair)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
