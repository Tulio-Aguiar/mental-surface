"""Indexa o corpus em SQLite + FTS5 para busca textual (sem modelos de IA, sem navegador).

Uso:
    python pipeline/indexar_busca.py [--raiz corpus] [--saida viz/data/busca.sqlite] [--trigram]

Reconstrói o banco do zero a cada execução. Um trecho por turno de conversa; turnos acima de
LIMITE caracteres são divididos por parágrafo. personal_brain não tem turnos: um trecho por parágrafo.
"""
import argparse
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

from comum import CORPOS_FONTE, CORPUS, VIZ_DATA, separar_frontmatter

SAIDA_PADRAO = VIZ_DATA / "busca.sqlite"
LIMITE = 1200  # caracteres por trecho (aproximado)
TOKENIZADOR = 'unicode61 remove_diacritics 2'

# Marcadores de turno: linha inteira. Negrito no meio de frases não casa.
RE_CLAUDE = re.compile(r"^\*\*(Túlio|Claude)\*\*\s*$")
RE_CHATGPT = re.compile(r"^##\s+(User|Assistant)\s*$")
PAPEIS = {"Túlio": "usuario", "Claude": "assistente", "User": "usuario", "Assistant": "assistente"}
RE_DATA = re.compile(r"\d{4}-\d{2}-\d{2}")

ESQUEMA = """
CREATE TABLE trechos (
    id INTEGER PRIMARY KEY,
    corpo TEXT NOT NULL,
    arquivo TEXT NOT NULL,
    titulo TEXT,
    data TEXT,
    papel TEXT,
    ordem INTEGER NOT NULL,
    historico INTEGER NOT NULL DEFAULT 0,
    texto TEXT NOT NULL
);
CREATE INDEX trechos_conversa ON trechos (corpo, arquivo, historico);
CREATE TABLE info (chave TEXT PRIMARY KEY, valor TEXT);
CREATE VIRTUAL TABLE trechos_fts USING fts5(
    texto, titulo, content='trechos', content_rowid='id',
    tokenize="%s", prefix='2 3 4'
);
""" % TOKENIZADOR


# ---------------------------------------------------------------- divisão em trechos

def _empacotar(pedacos, limite, sep):
    atual = ""
    for p in pedacos:
        if atual and len(atual) + len(sep) + len(p) > limite:
            yield atual
            atual = p
        else:
            atual = f"{atual}{sep}{p}" if atual else p
    if atual:
        yield atual


def _cortar_duro(texto, limite):
    while len(texto) > limite:
        corte = texto.rfind(" ", 0, limite)
        corte = corte if corte > 0 else limite
        yield texto[:corte].strip()
        texto = texto[corte:].strip()
    if texto:
        yield texto


def dividir(texto, limite=LIMITE):
    """Texto curto fica inteiro; longo é dividido por parágrafo (e, se preciso, por frase)."""
    texto = texto.strip()
    if len(texto) <= limite:
        return [texto] if texto else []
    saida = []
    paragrafos = [p.strip() for p in re.split(r"\n\s*\n", texto) if p.strip()]
    for bloco in _empacotar(paragrafos, limite, "\n\n"):
        if len(bloco) <= limite:
            saida.append(bloco)
            continue
        frases = re.split(r"(?<=[.!?])\s+", bloco)
        for pacote in _empacotar(frases, limite, " "):
            saida.extend(_cortar_duro(pacote, limite))
    return saida


def paragrafos(texto):
    """Um trecho por parágrafo (personal_brain); parágrafos longos são subdivididos."""
    saida = []
    for p in re.split(r"\n\s*\n", texto):
        saida.extend(dividir(p))
    return saida


def turnos(texto, marcador):
    """-> [(papel, texto)]. O que vem antes do primeiro marcador (o '# título') é descartado."""
    saida, papel, linhas = [], None, []

    def fechar():
        corpo = "\n".join(linhas).strip()
        if papel and corpo:
            saida.append((papel, corpo))

    for linha in texto.splitlines():
        m = marcador.match(linha)
        if m:
            fechar()
            papel, linhas = PAPEIS[m.group(1)], []
        else:
            linhas.append(linha)
    fechar()
    return saida


# ---------------------------------------------------------------- leitura dos arquivos

def _formato(meta, corpo_nome, texto):
    fonte = meta.get("source", "")
    if fonte == "personal_brain" or (not fonte and corpo_nome == "personal_brain"):
        return "brain"
    if fonte == "claude":
        return "claude"
    if fonte == "chatgpt":
        return "chatgpt"
    for formato, rx in (("claude", RE_CLAUDE), ("chatgpt", RE_CHATGPT)):
        if any(rx.match(l) for l in texto.splitlines()):
            return formato
    return "brain"


def _data(meta, nome):
    for candidato in (meta.get("date", ""), nome):
        m = RE_DATA.match(candidato.strip())
        if m:
            return m.group(0)
    return None


def _titulo(meta, texto, nome):
    if meta.get("title"):
        return meta["title"]
    for linha in texto.splitlines():
        if linha.startswith("# "):
            return linha[2:].strip()
    partes = Path(nome).stem.split("_", 2)
    return partes[2].replace("-", " ") if len(partes) == 3 else Path(nome).stem


def trechos_do_arquivo(caminho, corpo, historico):
    """Gera tuplas (corpo, arquivo, titulo, data, papel, ordem, historico, texto)."""
    bruto = unicodedata.normalize("NFC", caminho.read_text(encoding="utf-8"))
    meta, resto = separar_frontmatter(bruto)
    formato = _formato(meta, corpo, resto)
    titulo, data = _titulo(meta, resto, caminho.name), _data(meta, caminho.name)

    if formato == "brain":
        linhas = resto.lstrip().splitlines()
        if linhas and linhas[0].startswith("# "):
            resto = "\n".join(linhas[1:])
        pares = [(None, p) for p in paragrafos(resto)]
    else:
        marcador = RE_CLAUDE if formato == "claude" else RE_CHATGPT
        pares = [(papel, p) for papel, t in turnos(resto, marcador) for p in dividir(t)]

    for ordem, (papel, texto) in enumerate(pares):
        yield (corpo, caminho.name, titulo, data, papel, ordem, int(historico), texto)


def arquivos_do_corpus(raiz):
    for corpo in CORPOS_FONTE:
        pasta = Path(raiz) / corpo
        if not pasta.is_dir():
            continue
        for caminho in sorted(pasta.rglob("*.md")):
            historico = "_historico" in caminho.relative_to(pasta).parts
            yield caminho, corpo, historico


# ---------------------------------------------------------------- banco

def indexar(raiz=CORPUS, saida=SAIDA_PADRAO, trigram=False):
    """Reconstrói o banco do zero. -> número de trechos indexados."""
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    for sufixo in ("", "-wal", "-shm", "-journal"):
        Path(str(saida) + sufixo).unlink(missing_ok=True)

    con = sqlite3.connect(saida)
    try:
        con.executescript(ESQUEMA)
        for caminho, corpo, historico in arquivos_do_corpus(raiz):
            con.executemany(
                "INSERT INTO trechos (corpo, arquivo, titulo, data, papel, ordem, historico, texto) "
                "VALUES (?,?,?,?,?,?,?,?)",
                trechos_do_arquivo(caminho, corpo, historico),
            )
        con.execute("INSERT INTO trechos_fts (rowid, texto, titulo) SELECT id, texto, titulo FROM trechos")
        tem_trigram = trigram and _criar_trigram(con)
        con.execute("INSERT INTO info VALUES ('trigram', ?)", ("1" if tem_trigram else "0",))
        con.commit()
        return con.execute("SELECT COUNT(*) FROM trechos").fetchone()[0]
    finally:
        con.close()


def _criar_trigram(con):
    for tok in ("trigram remove_diacritics 1", "trigram"):  # remove_diacritics exige SQLite >= 3.45
        try:
            con.execute(f"CREATE VIRTUAL TABLE trechos_tri USING fts5(texto, content='trechos', "
                        f"content_rowid='id', tokenize=\"{tok}\")")
            con.execute("INSERT INTO trechos_tri (rowid, texto) SELECT id, texto FROM trechos")
            return True
        except sqlite3.OperationalError:
            continue
    print("aviso: FTS5 trigram indisponível nesta versão do SQLite; índice trigram não criado.", file=sys.stderr)
    return False


def main(argv=None):
    ap = argparse.ArgumentParser(description="Indexa o corpus em SQLite FTS5.")
    ap.add_argument("--raiz", default=str(CORPUS), help="pasta com brain_with_claude, brain_with_others, personal_brain")
    ap.add_argument("--saida", default=str(SAIDA_PADRAO), help="arquivo .sqlite de saída")
    ap.add_argument("--trigram", action="store_true", help="cria também índice trigram (busca por trecho de palavra)")
    args = ap.parse_args(argv)
    n = indexar(args.raiz, args.saida, args.trigram)
    print(f"{n} trechos indexados em {args.saida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
