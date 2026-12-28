"""Gera os documentos ms.explorar/1 (ADR-003) em viz/data/explorar/<corpo>/<id>.json.

Um documento por .md do corpus. Os turnos de Claude e ChatGPT vêm dos exports JSON; o Personal Brain
(e um .md sem uuid) é lido do próprio .md.
Mensagem do Claude sem texto nem blocos no export vigente é preenchida, pelo uuid, a partir dos
exports claude-*.json anteriores. Só lê corpus/, exports/ e viz/data/; escreve apenas na saída,
que contém o texto integral do corpus e fica fora do Git.

Cada pasta de saída leva um index.json (arquivo .md -> id), usado pelo botão Explorar.
O console mostra apenas contagens e IDs.

Uso:
  py gerar_explorar.py --backup-chatgpt <pasta com conversations-*.json>
                       [--export-claude <arquivo>] [--base <Mental Surface>] [--saida <pasta>]
  Sem --backup-chatgpt vale a variável MS_BACKUP_CHATGPT. Sem --export-claude, o exports/claude-*.json
  de nome mais recente.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import ingerir_export as I
from comum import CORPOS_FONTE, limpar_texto, separar_frontmatter
from segmentacao import SEGMENTACAO_VERSAO, numerar_turnos

MAX_VIZINHOS = 8
SENTINELA = "00000000-0000-4000-8000-000000000000"
_MARCA = re.compile("\ue200(.*?)\ue201", re.S)  # marcas de citação/entidade do ChatGPT
_PUA = re.compile("[\ue000-\uf8ff]")


# ── Árvore de mensagens ──────────────────────────────────────────
def caminho(pais, ponta):
    """Da raiz até a ponta, subindo pelo pai."""
    saida, vistos = [], set()
    while ponta in pais and ponta not in vistos:
        vistos.add(ponta)
        saida.append(ponta)
        ponta = pais[ponta]
    return saida[::-1]


def ramificada(pais):
    """True se algum pai (ou a raiz) tem dois filhos ou mais."""
    filhos = collections.Counter(p if p in pais else None for p in pais.values())
    return any(n > 1 for n in filhos.values())


def montar_ramos(pais, turno_de, ponta, quando):
    """-> (turnos do ramo principal, ramos alternativos). Cada alternativo leva só o que não compartilha."""
    def numerar(ids, inicio=1, prefixo=""):
        return numerar_turnos([turno_de[i] for i in ids if turno_de.get(i)], inicio, prefixo)

    principal = caminho(pais, ponta)
    no_principal = set(principal)
    com_filhos = set(pais.values())
    alternativos = []
    for folha in sorted((i for i in pais if i not in com_filhos and i != ponta), key=lambda i: (quando(i), i)):
        ramo = caminho(pais, folha)
        comum = next((n for n, i in enumerate(ramo) if i not in no_principal), len(ramo))
        partilhados = numerar(ramo[:comum])
        nome = f"r{len(alternativos) + 1}"
        turnos = numerar(ramo[comum:], inicio=len(partilhados) + 1, prefixo=f"{nome}.")
        if turnos:
            alternativos.append({"id": nome, "diverge_de": partilhados[-1]["uuid"] if partilhados else None,
                                 "ponta": folha, "turnos": turnos})
    return numerar(principal), alternativos


# ── Extratores ───────────────────────────────────────────────────
def texto_claude(m):
    """Só os blocos de texto: o campo 'text' do export traz avisos no lugar de ferramentas."""
    blocos = m.get("content")
    if not blocos:
        return m.get("text") or ""
    return "\n\n".join(b["text"].strip() for b in blocos if b.get("type") == "text" and (b.get("text") or "").strip())


def arvore_claude(c):
    ms = {m["uuid"]: m for m in c.get("chat_messages", [])}
    pais = {u: (None if m.get("parent_message_uuid") == SENTINELA else m.get("parent_message_uuid"))
            for u, m in ms.items()}
    turno_de = {}
    for u, m in ms.items():
        humano = m.get("sender") == "human"
        turno_de[u] = {"uuid": u, "papel": "usuario" if humano else "assistente",
                       "autor": "Túlio" if humano else "Claude", "quando": m.get("created_at"),
                       "texto": texto_claude(m)}
    quando = lambda u: ms[u].get("created_at") or ""  # noqa: E731
    com_filhos = set(pais.values())
    pontas = [u for u in pais if u not in com_filhos]
    ponta = max(pontas, key=lambda u: (quando(u), u)) if pontas else None
    return pais, turno_de, ponta, quando


def _marca(m):
    """Entidade vira o nome citado; citação some."""
    tipo, _, dados = m[1].partition("\ue202")
    if tipo == "entity":
        try:
            return str(json.loads(dados)[1])
        except (ValueError, IndexError, KeyError, TypeError):
            return ""
    return ""


def texto_chatgpt(msg):
    conteudo = msg.get("content") or {}
    if conteudo.get("content_type") not in ("text", "multimodal_text"):
        return ""  # raciocínio interno e afins
    meta = msg.get("metadata") or {}
    if meta.get("is_visually_hidden_from_conversation"):
        return ""
    if (msg.get("channel") or meta.get("channel")) == "analysis":
        return ""
    if (msg.get("recipient") or meta.get("recipient") or "all") != "all":
        return ""  # chamada de ferramenta
    linhas = []
    for p in conteudo.get("parts") or []:
        if isinstance(p, dict):
            p = p.get("text") if p.get("content_type") == "audio_transcription" else None
        if p:
            linhas.append(_PUA.sub("", I.CITACAO.sub("", _MARCA.sub(_marca, p))))
    return "\n\n".join(linhas)


def arvore_chatgpt(c):
    mapa = c.get("mapping") or {}
    pais = {k: v.get("parent") for k, v in mapa.items()}
    turno_de = {}
    for k, v in mapa.items():
        msg = v.get("message") or {}
        papel = (msg.get("author") or {}).get("role")
        if papel not in ("user", "assistant"):
            continue
        turno_de[k] = {"uuid": msg.get("id") or k, "papel": "usuario" if papel == "user" else "assistente",
                       "autor": "Túlio" if papel == "user" else "ChatGPT",
                       "quando": I.iso(msg.get("create_time")) or None, "texto": texto_chatgpt(msg)}
    quando = lambda k: (mapa[k].get("message") or {}).get("create_time") or 0  # noqa: E731
    return pais, turno_de, c.get("current_node"), quando


def turnos_do_md(corpo_md):
    """.md de conversa sem uuid: turnos pelos marcadores '## User' / '**Túlio**' e afins."""
    marcas = list(I.TURNO.finditer(corpo_md))
    turnos = []
    for m, seguinte in zip(marcas, marcas[1:] + [None]):
        usuario = "User" in m[0] or "Túlio" in m[0]
        autor = "Túlio" if usuario else ("Claude" if "Claude" in m[0] else "ChatGPT")
        texto = corpo_md[m.end():seguinte.start() if seguinte else len(corpo_md)]
        turnos.append({"uuid": None, "papel": "usuario" if usuario else "assistente", "autor": autor,
                       "quando": None, "texto": I.SEPARADOR.sub("", texto)})
    return numerar_turnos(turnos)


# ── Documentos ───────────────────────────────────────────────────
ORIGEM = {"personal_brain": "personal", "brain_with_claude": "claude", "brain_with_others": "chatgpt"}
RAMO = {"claude": "mais_recente", "chatgpt": "ativo"}


def documento(corpo, arquivo, exports):
    """-> (documento, conversa do export tem ramificação)."""
    meta, corpo_md = separar_frontmatter(arquivo.read_text(encoding="utf-8"))
    origem = ORIGEM[corpo]
    uuid = meta.get("uuid")
    conversa = exports.get(origem, {}).get(uuid)
    if origem != "personal" and uuid and conversa is None:
        raise KeyError(uuid)
    ident = uuid[:8] if conversa else hashlib.sha1(arquivo.name.encode("utf-8")).hexdigest()[:8]
    if conversa and origem == "claude":
        ident = re.match(r"\d{4}-\d{2}-\d{2}_([0-9a-f]{8})_", arquivo.name)
        ident = ident[1] if ident else uuid[:8]
    d = {"schema": "ms.explorar/1", "id": ident, "corpo": corpo, "origem": origem,
         "tipo": "documento" if origem == "personal" else "conversa",
         "titulo": meta.get("title") or arquivo.stem.replace("_", " "), "arquivo_md": arquivo.name,
         "criado_em": meta.get("date") or None, "atualizado_em": meta.get("updated") or None,
         "segmentacao_versao": SEGMENTACAO_VERSAO, "ramo_principal": "unico", "turnos": []}
    if not conversa:
        d["id_origem"] = "caminho"
    if origem == "personal":
        d["turnos"] = numerar_turnos([{"uuid": None, "papel": "autor", "autor": "Túlio", "quando": None,
                                       "texto": limpar_texto(corpo_md)}])
        return d, False
    if not conversa:
        d["turnos"] = turnos_do_md(corpo_md)
        return d, False
    if origem == "claude":
        arvore = arvore_claude(conversa)
        d["criado_em"], d["atualizado_em"] = conversa.get("created_at"), conversa.get("updated_at")
    else:
        arvore = arvore_chatgpt(conversa)
        d["criado_em"] = I.iso(conversa.get("create_time")) or None
        d["atualizado_em"] = I.iso(conversa.get("update_time")) or None
    d["turnos"], alternativos = montar_ramos(*arvore)
    tem_ramos = ramificada(arvore[0])
    if tem_ramos:
        d["ramo_principal"] = RAMO[origem]
    if alternativos:
        d["ramos_alternativos"] = alternativos
    return d, tem_ramos


def vizinhos(pasta_dados, docs):
    """Arestas já calculadas pela pipeline -> {arquivo: [vizinhos]}, os mais similares primeiro."""
    try:
        nos = json.loads((pasta_dados / "nodes.json").read_text(encoding="utf-8"))
        arestas = json.loads((pasta_dados / "edges.json").read_text(encoding="utf-8"))
    except OSError:
        return {}
    arquivo_de = {n["id"]: n["arquivo"] for n in nos}
    ligados = collections.defaultdict(list)
    for a in arestas:
        x, y = arquivo_de.get(a["source"]), arquivo_de.get(a["target"])
        if x in docs and y in docs:
            ligados[x].append((a["weight"], y))
            ligados[y].append((a["weight"], x))
    return {x: [{"corpo": docs[y]["corpo"], "id": docs[y]["id"], "titulo": docs[y]["titulo"], "similaridade": w}
                for w, y in sorted(lista, key=lambda p: (-p[0], p[1]))[:MAX_VIZINHOS]]
            for x, lista in ligados.items()}


def gravar_json(destino, dados):
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    os.replace(temporario, destino)


def esvaziada(m):
    return not (m.get("text") or "").strip() and not m.get("content")


def completar_claude(claude, anteriores):
    """Preenche mensagens esvaziadas com o conteúdo de exports anteriores (do mais novo ao mais antigo).
    A árvore continua a do export vigente. -> quantas mensagens foram recuperadas, por conversa."""
    faltam = {m["uuid"]: (c["uuid"], m) for c in claude for m in c.get("chat_messages", []) if esvaziada(m)}
    recuperadas = collections.Counter()
    for arquivo in anteriores:
        if not faltam:
            break
        for c in json.loads(arquivo.read_text(encoding="utf-8")):
            for velha in c.get("chat_messages", []):
                if velha.get("uuid") in faltam and not esvaziada(velha):
                    conversa, atual = faltam.pop(velha["uuid"])
                    atual["text"], atual["content"] = velha.get("text"), velha.get("content")
                    recuperadas[conversa] += 1
    return recuperadas


def carregar_exports(export_claude, backup_chatgpt):
    claude = json.loads(export_claude.read_text(encoding="utf-8"))
    recuperadas = completar_claude(claude, sorted(
        (a for a in export_claude.parent.glob("claude-*.json") if a.name < export_claude.name), reverse=True))
    fragmentos = sorted(backup_chatgpt.glob("conversations-*.json"))
    if not fragmentos:
        raise FileNotFoundError(f"sem conversations-*.json em {backup_chatgpt}")
    chatgpt = I.ADAPTADORES["chatgpt"].carregar(fragmentos)
    return {"recuperadas": recuperadas,
            "claude": {c["uuid"]: c for c in claude},
            "chatgpt": {c.get("id") or c.get("conversation_id"): c for c in chatgpt}}


def gerar(base, saida, backup_chatgpt, export_claude=None):
    """-> relatório {corpo: contagens}."""
    base, saida = Path(base), Path(saida)
    export_claude = Path(export_claude) if export_claude else max((base / "exports").glob("claude-*.json"))
    exports = carregar_exports(export_claude, Path(backup_chatgpt))
    relatorio = {}
    for corpo in CORPOS_FONTE:
        docs, ramos, sem_export, ids, recuperadas = {}, collections.Counter(), [], {}, 0
        for arquivo in sorted((base / "corpus" / corpo).glob("*.md")):
            try:
                d, tem_ramos = documento(corpo, arquivo, exports)
            except KeyError as falta:
                sem_export.append(str(falta.args[0])[:8])
                continue
            if d["id"] in ids:
                sys.exit(f"id repetido em {corpo}: {d['id']}")
            ids[d["id"]] = arquivo.name
            meta = separar_frontmatter(arquivo.read_text(encoding="utf-8"))[0]
            recuperadas += exports["recuperadas"].get(meta.get("uuid"), 0)
            docs[arquivo.name] = d
            ramos["ramificadas"] += tem_ramos
            ramos["com_alternativos"] += "ramos_alternativos" in d
        perto = vizinhos(base / "viz" / "data" / corpo, docs)
        pasta = saida / corpo
        pasta.mkdir(parents=True, exist_ok=True)
        for nome, d in docs.items():
            if perto.get(nome):
                d["vizinhos"] = perto[nome]
            gravar_json(pasta / f"{d['id']}.json", d)
        gravar_json(pasta / "index.json", {nome: d["id"] for nome, d in docs.items()})
        for sobra in pasta.glob("*.json"):
            if sobra.stem != "index" and sobra.stem not in ids:
                sobra.unlink()
        relatorio[corpo] = {
            "documentos": len(docs), "ramificadas": ramos["ramificadas"],
            "com_alternativos": ramos["com_alternativos"],
            "sem_turnos": [d["id"] for d in docs.values() if not d["turnos"]],
            "fallback_por_caminho": sum(d.get("id_origem") == "caminho" for d in docs.values()),
            "sem_export": sem_export,
            "recuperadas_de_export_anterior": recuperadas,
        }
    return relatorio


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Gera viz/data/explorar/ (ms.explorar/1)")
    ap.add_argument("--base", default=Path(__file__).resolve().parent.parent, type=Path)
    ap.add_argument("--saida", type=Path)
    ap.add_argument("--export-claude", type=Path)
    ap.add_argument("--backup-chatgpt", type=Path, default=os.environ.get("MS_BACKUP_CHATGPT"))
    a = ap.parse_args()
    if not a.backup_chatgpt:
        ap.error("informe --backup-chatgpt ou a variável MS_BACKUP_CHATGPT")
    saida = a.saida or a.base / "viz" / "data" / "explorar"
    for corpo, r in gerar(a.base, saida, a.backup_chatgpt, a.export_claude).items():
        print(f"{corpo}: " + " | ".join(
            f"{k}={len(v)}{' ' + str(v[:10]) if v else ''}" if isinstance(v, list) else f"{k}={v}"
            for k, v in r.items()))
    print(f"Saída: {saida}")
