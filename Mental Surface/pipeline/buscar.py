"""Busca textual (bm25) no banco criado por indexar_busca.py.

Uso:
    python pipeline/buscar.py "consulta" [--corpo C] [--de AAAA[-MM[-DD]]] [--ate AAAA[-MM[-DD]]]
                              [--titulo TEXTO] [--historico] [--max N] [--json] [--banco ARQ] [--trigram]

Consulta: palavras (AND implícito; OR, AND, NOT em maiúsculas), "frases entre aspas" e prefixos com *.
Acentos e caixa são ignorados. Resultado agrupado por conversa, melhor trecho primeiro.
"""
import argparse
import json
import re
import sqlite3
import sys
import unicodedata

from comum import CORPOS_FONTE, VIZ_DATA

BANCO_PADRAO = VIZ_DATA / "busca.sqlite"
OPERADORES = {"AND", "OR", "NOT"}
RE_TERMO = re.compile(r'"([^"]*)"(\*)?|(\S+)')
RE_DATA = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
MARCA_INI, MARCA_FIM = "«", "»"


def sem_acento(texto):
    base = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in base if not unicodedata.combining(c)).lower()


def montar_consulta(consulta, trigram=False):
    """Converte a consulta do usuário em expressão FTS5 segura. Levanta ValueError se vazia."""
    partes = []
    for m in RE_TERMO.finditer(consulta):
        frase, estrela_frase, palavra = m.groups()
        if frase is not None:
            texto, estrela = frase.strip(), bool(estrela_frase)
        elif palavra in OPERADORES and partes:
            partes.append(palavra)
            continue
        else:
            estrela = palavra.endswith("*")
            texto = palavra.rstrip("*").replace('"', "")
        if not re.search(r"\w", texto):
            continue
        termo = '"%s"' % texto.replace('"', '""')
        partes.append(termo + ("*" if estrela and not trigram else ""))
    while partes and partes[-1] in OPERADORES:
        partes.pop()
    if not partes or partes[0] in OPERADORES and len(partes) == 1:
        raise ValueError("consulta vazia")
    return " ".join(partes)


def _limite_superior(ate):
    """'2024' -> '2024-12-31'; '2024-05' -> '2024-05-31' (comparação lexicográfica de datas)."""
    return ate + {4: "-12-31", 7: "-31"}.get(len(ate), "")


def _filtros(corpo, de, ate, titulo, historico):
    sql, params = [], []
    if not historico:
        sql.append("t.historico = 0")
    if corpo:
        sql.append("t.corpo = ?")
        params.append(corpo)
    if de:
        sql.append("t.data IS NOT NULL AND t.data >= ?")
        params.append(de)
    if ate:
        sql.append("t.data IS NOT NULL AND t.data <= ?")
        params.append(_limite_superior(ate))
    if titulo:
        sql.append("instr(sem_acento(t.titulo), sem_acento(?)) > 0")
        params.append(titulo)
    return sql, params


def buscar(banco, consulta, corpo=None, de=None, ate=None, titulo=None, historico=False,
           maximo=10, trigram=False):
    """-> lista de conversas [{corpo, arquivo, titulo, data, historico, trechos, papel, ordem, score, snippet}],
    melhor primeiro (bm25: menor é melhor)."""
    for nome, valor in (("de", de), ("ate", ate)):
        if valor and not RE_DATA.match(valor):
            raise ValueError(f"--{nome} deve ser AAAA, AAAA-MM ou AAAA-MM-DD (recebido: {valor!r})")
    if corpo and corpo not in CORPOS_FONTE:
        raise ValueError(f"--corpo deve ser um de {', '.join(CORPOS_FONTE)}")

    con = sqlite3.connect(f"file:{banco}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    con.create_function("sem_acento", 1, sem_acento, deterministic=True)
    try:
        tabela, pesos = "trechos_fts", "1.0, 2.0"
        if trigram:
            if con.execute("SELECT valor FROM info WHERE chave='trigram'").fetchone()[0] != "1":
                raise ValueError("banco sem índice trigram; reindexe com --trigram")
            tabela, pesos = "trechos_tri", "1.0"
        expr = montar_consulta(consulta, trigram)
        filtros, params = _filtros(corpo, de, ate, titulo, historico)
        onde = "".join(f" AND {f}" for f in filtros)
        linhas = con.execute(
            f"SELECT t.id, t.corpo, t.arquivo, t.titulo, t.data, t.historico, t.papel, t.ordem, "
            f"bm25({tabela}, {pesos}) AS score FROM {tabela} JOIN trechos t ON t.id = {tabela}.rowid "
            f"WHERE {tabela} MATCH ?{onde} ORDER BY score, t.id",
            [expr, *params],
        ).fetchall()

        conversas = {}
        for r in linhas:  # já ordenado: a primeira linha de cada conversa é o melhor trecho
            chave = (r["corpo"], r["arquivo"], r["historico"])
            if chave in conversas:
                conversas[chave]["trechos"] += 1
            else:
                conversas[chave] = {**{k: r[k] for k in r.keys() if k != "id"}, "trechos": 1, "_id": r["id"]}

        saida = list(conversas.values())[: max(maximo, 0)]
        for c in saida:
            c["historico"] = bool(c["historico"])
            c["snippet"] = con.execute(
                f"SELECT snippet({tabela}, 0, ?, ?, '…', 24) FROM {tabela} WHERE {tabela} MATCH ? AND rowid = ?",
                [MARCA_INI, MARCA_FIM, expr, c.pop("_id")],
            ).fetchone()[0].replace("\n", " ")
        return saida
    finally:
        con.close()


def formatar(resultados):
    if not resultados:
        return "nenhum resultado"
    blocos = []
    for i, r in enumerate(resultados, 1):
        marca = " [histórico]" if r["historico"] else ""
        papel = f" · {r['papel']}" if r["papel"] else ""
        plural = "trecho" if r["trechos"] == 1 else "trechos"
        blocos.append(
            f"{i}. {r['titulo']}  ({r['data'] or 's/ data'})  [{r['corpo']}]{marca}\n"
            f"   {r['arquivo']} · {r['trechos']} {plural}{papel}\n"
            f"   {r['snippet']}"
        )
    return "\n\n".join(blocos)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Busca bm25 no corpus indexado.")
    ap.add_argument("consulta", help='palavras, "frase exata", prefixo*')
    ap.add_argument("--corpo", choices=CORPOS_FONTE)
    ap.add_argument("--de", help="data mínima: AAAA, AAAA-MM ou AAAA-MM-DD")
    ap.add_argument("--ate", help="data máxima: AAAA, AAAA-MM ou AAAA-MM-DD")
    ap.add_argument("--titulo", help="filtra por trecho do título (sem acento, sem caixa)")
    ap.add_argument("--historico", action="store_true", help="inclui versões antigas (_historico)")
    ap.add_argument("--max", type=int, default=10, help="máximo de conversas (padrão 10)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--banco", default=str(BANCO_PADRAO))
    ap.add_argument("--trigram", action="store_true", help="usa o índice trigram (substring)")
    args = ap.parse_args(argv)

    try:
        res = buscar(args.banco, args.consulta, args.corpo, args.de, args.ate, args.titulo,
                     args.historico, args.max, args.trigram)
    except sqlite3.OperationalError as e:
        print(f"erro: banco ilegível ou consulta inválida ({e}). Rode: python pipeline/indexar_busca.py", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2

    print(json.dumps(res, ensure_ascii=False, indent=2) if args.json else formatar(res))
    return 0


if __name__ == "__main__":
    sys.exit(main())
