"""Utilitários compartilhados do pipeline. Só stdlib + numpy (import leve, sem ML)."""
import re
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent  # independe do diretório de execução
CORPUS = RAIZ / "corpus"
VIZ_DATA = RAIZ / "viz" / "data"
CORPOS_FONTE = ["personal_brain", "brain_with_claude", "brain_with_others"]
CORPOS_VALIDOS = CORPOS_FONTE + ["psi_connections"]
TAMANHO_MINIMO = 200  # caracteres mínimos de uma conversa


def pastas_do_corpo(corpo):
    """psi_connections é a união das três fontes."""
    return [CORPUS / c for c in (CORPOS_FONTE if corpo == "psi_connections" else [corpo])]


def separar_frontmatter(conteudo):
    """-> (meta: dict, texto restante). Sem frontmatter: ({}, conteudo)."""
    if not conteudo.startswith("---"):
        return {}, conteudo
    fim = conteudo.find("---", 3)
    if fim == -1:
        return {}, conteudo
    meta = {}
    for linha in conteudo[3:fim].strip().splitlines():
        if ":" in linha:
            chave, _, valor = linha.partition(":")
            meta[chave.strip()] = valor.strip().strip('"')
    resto = conteudo[fim + 3:].strip()
    # .md legado do ChatGPT migrado: descarta '# título' + '*AAAA-MM-DD hh:mm UTC*' (já estão no frontmatter),
    # como meta_de_cabecalho faz no arquivo sem frontmatter. Arquivos do Claude (sem linha de data) ficam como estão.
    resto = _CABECALHO_LEGADO.sub("", resto, count=1).strip()
    return meta, resto


_CABECALHO_LEGADO = re.compile(r"\A#[^\n]*\n\s*\*\d{4}-\d{2}-\d{2}[^\n]*\*[ \t]*(?:\n|\Z)")


def meta_de_cabecalho(conteudo):
    """Fallback p/ .md de ChatGPT sem frontmatter: título pelo '#', data por '*AAAA-MM-DD'.
    -> (meta, corpo sem a linha de título e a de data)."""
    meta = {}
    linhas = conteudo.splitlines()
    for linha in linhas:
        linha = linha.strip()
        if linha.startswith("#"):
            meta["title"] = linha.lstrip("#").strip()
            break
    for linha in linhas:
        m = re.search(r"\*(\d{4}-\d{2}-\d{2})", linha)
        if m:
            meta["date"] = m.group(1)
            break
    if meta:
        meta["source"] = "chatgpt"
    corpo = re.sub(r"^#[^\n]*\n", "", conteudo, count=1).strip()
    corpo = re.sub(r"^\*[^\n]*\n", "", corpo, count=1).strip()
    return meta, corpo


def limpar_texto(texto):
    texto = re.sub(r"\\\n", "\n", texto)
    texto = re.sub(r"\\$", "", texto, flags=re.MULTILINE)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def nome_seguro(titulo):
    """Remove caracteres inválidos em nome de arquivo."""
    return re.sub(r'[<>:"/\\|?*\n\r]', "", titulo or "").strip()


def extrair_texto(mensagem):
    """Texto de uma mensagem de export do Claude (campo 'text' ou blocos 'content')."""
    direto = mensagem.get("text", "").strip()
    if direto:
        return direto
    blocos = (b.get("text", "").strip() for b in mensagem.get("content", []) if b.get("type") == "text")
    return "\n\n".join(t for t in blocos if t)


def cosine_similarity(a, b):
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def matriz_cosseno(emb):
    """Matriz n×n de similaridade de cosseno (linhas nulas -> 0)."""
    emb = np.asarray(emb, dtype=np.float64)
    norma = np.linalg.norm(emb, axis=1, keepdims=True)
    norma[norma == 0] = 1.0
    unit = emb / norma
    return unit @ unit.T
