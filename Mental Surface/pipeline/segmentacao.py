"""Regra de segmentação (versão 1) do ADR-003: markdown de um turno -> parágrafos.

Único segmentador do projeto: gerar_explorar.py e o indexador da busca importam daqui e gravam
SEGMENTACAO_VERSAO. Qualquer mudança que altere os parágrafos exige subir a versão.

Unidade: bloco separado por linha em branco. Bloco de código cercado, tabela e lista contam,
cada um, como um parágrafo inteiro; cabeçalho ATX é parágrafo próprio. Uma lista com linhas em
branco entre os itens (ou conteúdo recuado dentro de um item) continua sendo um parágrafo só.
"""
import hashlib
import re

SEGMENTACAO_VERSAO = 1

_CERCA = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
_CABECALHO = re.compile(r"^ {0,3}#{1,6}(\s|$)")
_ITEM = re.compile(r"^ {0,3}(?:([-*+])|(\d{1,9})[.)])(?:[ \t]|$)")
_DIVISORIA = re.compile(r"^ {0,3}([-*_])(?:[ \t]*\1){2,}$")
_SEPARADOR_TABELA = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")


def normalizar(texto):
    """CRLF -> LF, sem espaços no fim da linha, 3+ linhas em branco -> 1, sem brancos nas pontas."""
    linhas = [l.rstrip() for l in (texto or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    return re.sub(r"\n{4,}", "\n\n", "\n".join(linhas)).strip("\n")


def _abre_cerca(linha):
    """-> a sequência que abre um bloco cercado, ou None."""
    m = _CERCA.match(linha)
    if not m or (m[1][0] == "`" and "`" in m[2]):  # ```x``` em linha é código inline, não cerca
        return None
    return m[1]


def _fim_da_cerca(linhas, i):
    """Índice seguinte ao fechamento da cerca aberta em linhas[i]; sem fechamento, o fim do texto."""
    cerca = _abre_cerca(linhas[i])
    fecha = re.compile(rf"^\s*{cerca[0]}{{{len(cerca)},}}$")
    for j in range(i + 1, len(linhas)):
        if fecha.match(linhas[j]):
            return j + 1
    return len(linhas)


def _item(linha):
    """-> match de item de lista, ou None (linha divisória '* * *' não é item)."""
    return None if _DIVISORIA.match(linha) else _ITEM.match(linha)


def _interrompe_paragrafo(linha):
    """Lista só interrompe um parágrafo com marcador ou com '1.' (como no CommonMark)."""
    m = _item(linha)
    return bool(m) and (m[1] is not None or m[2] == "1")


def _abre_tabela(linhas, i):
    if linhas[i].lstrip().startswith("|"):
        return True
    seguinte = linhas[i + 1] if i + 1 < len(linhas) else ""
    return "|" in linhas[i] and "|" in seguinte and bool(_SEPARADOR_TABELA.match(seguinte))


def _abre_bloco_especial(linhas, i):
    """A linha interrompe um texto ou item em andamento, mesmo sem linha em branco antes."""
    return bool(_abre_cerca(linhas[i]) or _CABECALHO.match(linhas[i]) or _DIVISORIA.match(linhas[i])
                or _abre_tabela(linhas, i))


def _fim_da_tabela(linhas, i):
    j = i + 1
    while j < len(linhas) and "|" in linhas[j]:
        j += 1
    return j


def _fim_da_lista(linhas, i):
    ordenada = _item(linhas[i])[1] is None
    j = i + 1
    while j < len(linhas):
        linha = linhas[j]
        if not linha:
            k = j
            while k < len(linhas) and not linhas[k]:
                k += 1
            if k == len(linhas):
                break
            item = _item(linhas[k])
            recuada = linhas[k].startswith(("  ", "\t"))
            if not (recuada or (item and (item[1] is None) == ordenada)):
                break
            j = k
        elif linha.startswith((" ", "\t")) and _abre_cerca(linha):
            j = _fim_da_cerca(linhas, j)
        elif _item(linha) or linha.startswith((" ", "\t")):
            j += 1
        elif linhas[j - 1] and not _abre_bloco_especial(linhas, j):
            j += 1  # continuação preguiçosa
        else:
            break
    return j


def _fim_do_texto(linhas, i):
    j = i + 1
    while j < len(linhas) and linhas[j] and not (_abre_bloco_especial(linhas, j) or _interrompe_paragrafo(linhas[j])):
        j += 1
    return j


def segmentar(texto):
    """-> lista de parágrafos (str), já normalizados."""
    linhas = normalizar(texto).split("\n")
    paragrafos, i = [], 0
    while i < len(linhas):
        if not linhas[i]:
            i += 1
            continue
        if _abre_cerca(linhas[i]):
            fim = _fim_da_cerca(linhas, i)
        elif _CABECALHO.match(linhas[i]) or _DIVISORIA.match(linhas[i]):
            fim = i + 1
        elif _abre_tabela(linhas, i):
            fim = _fim_da_tabela(linhas, i)
        elif _item(linhas[i]):
            fim = _fim_da_lista(linhas, i)
        else:
            fim = _fim_do_texto(linhas, i)
        paragrafos.append("\n".join(linhas[i:fim]).rstrip("\n"))
        i = fim
    return paragrafos


def hash_paragrafo(paragrafo):
    return hashlib.sha1(paragrafo.encode("utf-8")).hexdigest()[:8]


def numerar_turnos(turnos, inicio=1, prefixo=""):
    """Recebe dicts com a chave 'texto' e devolve cópias com 'id' e 'paragrafos' no lugar dela.
    Turno sem parágrafos é descartado antes da numeração."""
    saida = []
    for turno in turnos:
        paragrafos = segmentar(turno.get("texto"))
        if not paragrafos:
            continue
        novo = {"id": f"{prefixo}t{inicio + len(saida):02d}"}
        novo.update((k, v) for k, v in turno.items() if k != "texto")
        novo["paragrafos"] = [{"n": n, "h": hash_paragrafo(p), "md": p} for n, p in enumerate(paragrafos, 1)]
        saida.append(novo)
    return saida
