"""Ingestão idempotente de exports (Claude ou ChatGPT) para corpus/<corpo>.

Identidade da conversa = uuid. O nome do arquivo é cunhado uma vez
(AAAA-MM-DD_uuid8_slug.md) e nunca mais muda. Nada é apagado.

Ações por conversa do export:
  uuid conhecido, updated igual ou mais antigo (segundos) -> igual (nada a fazer)
  uuid conhecido, updated mais novo e corpo não menor     -> atualizar (versão anterior vai para _historico/)
  uuid conhecido, updated mais novo e corpo menor         -> suspeito (não escreve)
  uuid conhecido, export sem conteúdo montável            -> protegido (não escreve, não move)
  sem uuid, legado casado         -> migrar (arquivo legado é movido para _historico/)
    (a) sufixo _xxxxxxxx do nome do legado == 8 primeiros caracteres do uuid; senão
    (b) corpo idêntico (hash normalizado)
  demais                          -> novo
  uuid no corpus, ausente do export -> ausente (permanece; status no índice)

updated_at é comparado como datetime, truncado em segundos. Ausência de --gravar é a simulação.

O "corpo idêntico" ignora espaços, marcadores de turno ("## User", "## Assistant",
"**Túlio**", "**Claude**", "**ChatGPT**") e linhas "---".

Adaptadores:
  claude   -> corpus/brain_with_claude  (export: lista com 'uuid', 'chat_messages')
  chatgpt  -> corpus/brain_with_others  (export: lista/objeto com 'id'|'conversation_id', 'mapping')

Entrada do chatgpt: arquivo único, fragmentos conversations-NNN.json (todos os irmãos são lidos
como um export só) ou pasta com um JSON por conversa. Vários caminhos podem ser passados.

Uso:
  py ingerir_export.py <claude|chatgpt> <export.json|pasta>      (simulação)
  py ingerir_export.py <claude|chatgpt> <export.json|pasta> --gravar
  py ingerir_export.py claude <export> --gravar --cores colors.json   (aplica cores exportadas da viz)

No chatgpt, --gravar também reescreve os prefixos de seeds_config.json cujo arquivo foi
renomeado (backup .bak antes, conferência depois). A simulação lista os prefixos afetados.
"""
import csv
import filecmp
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from comum import CORPUS, VIZ_DATA, TAMANHO_MINIMO, extrair_texto, nome_seguro, pastas_do_corpo

SEEDS = Path(__file__).resolve().parent / "seeds_config.json"

# Normalização do hash de corpo (casar legado x export). Diferenças sistemáticas conhecidas entre os
# .md legados do ChatGPT e o JSON: CRLF; partes não-texto (imagens/anexos como links `../files/...`,
# áudio como linha JSON); marcadores de citação 【n†source】; ramos alternativos da conversa em ordem
# própria (por isso o hash compara os turnos como conjunto ordenado, não em sequência).
TURNO = re.compile(r"^(?:## (?:User|Assistant)|\*\*(?:Túlio|Claude|ChatGPT)\*\*)[ \t\r]*$", re.M)
SEPARADOR = re.compile(r"^---[ \t\r]*$", re.M)
IMAGEM = re.compile(r"(?:!|📎[ \t]*)\[[^\]]*\]\(\.\./files/[^\n]*?\.\w{2,5}\)")
JSON_LINHA = re.compile(r'^[ \t]*\{"[A-Za-z_]+":.*\}[ \t\r]*$', re.M)
CITACAO = re.compile(r"【[^】]*】")


# ── Utilidades ───────────────────────────────────────────────────
def slug(t):
    s = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:60].strip("-") or "sem-titulo"

def normalizar(t):
    for rx in (SEPARADOR, JSON_LINHA, IMAGEM, CITACAO):
        t = rx.sub("", t)
    return re.sub(r"\s+", "", t)

def sha(t):
    """Hash do corpo: turnos normalizados, sem vazios, em ordem alfabética (imune a formato, espaços,
    partes não-texto, citações e à ordem dos ramos)."""
    turnos = sorted(n for n in map(normalizar, TURNO.split(t)) if n)
    return hashlib.sha1("\0".join(turnos).encode("utf-8")).hexdigest()

def frontmatter(txt):
    if txt.startswith("---"):
        fim = txt.find("---", 3)
        if fim != -1:
            return txt[3:fim]
    return ""

def campo(fm, chave):
    m = re.search(rf'^{chave}:\s*"?([^"\n]*)"?', fm, re.M)
    return m.group(1).strip() if m else ""

def corpo_de(txt):
    """Corpo de um .md sem frontmatter, sem a linha '# título' e sem a linha '*data*'."""
    if txt.startswith("---"):
        fim = txt.find("---", 3)
        if fim != -1:
            txt = txt[fim + 3:]
    txt = txt.strip()
    if txt.startswith("# "):
        txt = txt.split("\n", 1)[1] if "\n" in txt else ""
    txt = txt.strip()
    if re.match(r"\*[^\n]*\*[ \t]*(\n|$)", txt):
        txt = txt.split("\n", 1)[1] if "\n" in txt else ""
    return txt.strip()

def iso(ts):
    try:
        return datetime.fromtimestamp(float(ts), tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OSError):
        return ""


def instante_seg(valor):
    """Instante UTC sem fração de segundo. None se o carimbo não for ISO."""
    if not isinstance(valor, str) or not valor.strip():
        return None
    try:
        dt = datetime.fromisoformat(valor.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).replace(microsecond=0)


def mais_novo(export_upd, corpus_upd):
    """True só quando o export é estritamente posterior, truncado em segundos."""
    novo, velho = instante_seg(export_upd), instante_seg(corpus_upd)
    return bool(novo and velho and novo > velho)


ROTULOS = {
    "novo": "novos",
    "atualizar": "atualizados",
    "igual": "intactos",
    "protegido": "protegidos",
    "suspeito": "suspeitos",
}
CATEGORIAS = ("novos", "atualizados", "intactos", "ausentes_do_export", "protegidos", "suspeitos", "ignorados")


# ── Adaptadores: export -> lista de conversas -> registro ────────
class Adaptador:
    nome = corpo = source = ""

    @property
    def pasta(self):
        return CORPUS / self.corpo

    @property
    def historico(self):
        return self.pasta / "_historico"

    @property
    def indice(self):
        return CORPUS / f"indice_{self.nome}.csv"

    @property
    def renomeacao(self):
        return CORPUS / f"renomeacao_{self.nome}.csv"

    def carregar(self, caminhos):
        """Lê o(s) arquivo(s) de export e devolve a lista de conversas."""
        with open(caminhos[0], encoding="utf-8") as f:
            return self.conversas(json.load(f))

    def conversas(self, export):
        raise NotImplementedError

    def montar(self, c):
        raise NotImplementedError

    def registro(self, uuid, titulo, data, updated, blocos):
        conteudo = "\n\n---\n\n".join(blocos)
        if len(conteudo) < TAMANHO_MINIMO:
            return None
        data = data or "desconhecida"
        return {
            "uuid": uuid, "titulo": titulo, "data": data, "updated": updated,
            "conteudo": conteudo,
            "nome": f"{data}_{uuid[:8]}_{slug(titulo)}.md",
        }


class Claude(Adaptador):
    nome, corpo, source = "claude", "brain_with_claude", "claude"

    def conversas(self, export):
        return export

    def montar(self, c):
        blocos = []
        for m in c.get("chat_messages", c.get("messages", [])):
            t = extrair_texto(m)
            if t:
                prefixo = "**Túlio**" if m.get("sender") == "human" else "**Claude**"
                blocos.append(f"{prefixo}\n\n{t}")
        if not blocos or len("\n\n---\n\n".join(blocos)) < TAMANHO_MINIMO:
            return None
        base = c.get("summary") or blocos[0].split("\n\n", 1)[1]
        titulo = nome_seguro(c.get("name")) or nome_seguro(base.replace("\n", " ")[:70]) or "sem titulo"
        return self.registro(c["uuid"], titulo, (c.get("created_at") or "")[:10],
                             c.get("updated_at") or "", blocos)


class ChatGPT(Adaptador):
    nome, corpo, source = "chatgpt", "brain_with_others", "chatgpt"

    def conversas(self, export):
        return export if isinstance(export, list) else [export]

    def carregar(self, caminhos):
        arquivos = []
        for c in map(Path, caminhos):
            if c.is_dir():
                arquivos += sorted(c.glob("*.json"))
            elif re.fullmatch(r"conversations-\d+\.json", c.name):
                arquivos += sorted(c.parent.glob("conversations-*.json"))
            else:
                arquivos.append(c)
        por_id = {}
        for a in dict.fromkeys(arquivos):
            with open(a, encoding="utf-8") as f:
                for conv in self.conversas(json.load(f)):
                    if not isinstance(conv, dict) or "mapping" not in conv:
                        continue
                    k = conv.get("id") or conv.get("conversation_id") or id(conv)
                    if k not in por_id or (conv.get("update_time") or 0) > (por_id[k].get("update_time") or 0):
                        por_id[k] = conv
        return list(por_id.values())

    def montar(self, c):
        """Corpo no formato do markdown legado do ChatGPT: todos os ramos do mapping, na ordem do mapping;
        imagens/anexos como links ../files/<título>_<id8>/<arquivo>; áudio como linha JSON; sem marcas de citação."""
        uuid = c.get("id") or c.get("conversation_id")
        if not uuid:
            return None
        titulo = re.sub(r'["\r\n]', "", c.get("title") or "").strip()  # título como no markdown legado
        pasta = f"{nome_seguro(titulo)}_{uuid[:8]}"
        usados, nomes = set(), {}  # nome de arquivo salvo por id de anexo (repetidos ganham _1, _2…)
        blocos = []
        for no in (c.get("mapping") or {}).values():
            msg = no.get("message")
            papel = ((msg or {}).get("author") or {}).get("role")
            if papel not in ("user", "assistant"):
                continue
            anexos = [a for a in (msg.get("metadata") or {}).get("attachments") or []
                      if (a.get("mime_type") or "").startswith("image/")]  # o legado só baixa/cita imagens
            for a in anexos:
                if a.get("id") not in nomes:
                    base, ext = os.path.splitext(a.get("name") or a.get("id") or "arquivo")
                    n, i = base + ext, 0
                    while n in usados:
                        i += 1
                        n = f"{base}_{i}{ext}"
                    usados.add(n)
                    nomes[a.get("id")] = n
            linhas = []
            for p in (msg.get("content") or {}).get("parts") or []:
                if isinstance(p, str):
                    p = CITACAO.sub("", p).strip()
                    if p:
                        linhas.append(p)
                elif p.get("content_type") == "image_asset_pointer":
                    fid = re.sub(r"^[a-z-]+://", "", p.get("asset_pointer") or "")
                    if fid in nomes:
                        linhas.append(f"![image](../files/{pasta}/{nomes[fid]})")
                elif papel == "user":  # áudio do usuário; o legado omite as partes de áudio do assistente
                    linhas.append(json.dumps(p, ensure_ascii=False, separators=(",", ":")))
            corpo = "\n".join(linhas)
            refs = [f"📎 [{a.get('name')}](../files/{pasta}/{nomes[a.get('id')]})" for a in anexos]
            texto = "\n\n".join(x for x in (corpo, *refs) if x)
            if texto:
                blocos.append(f"{'**Túlio**' if papel == 'user' else '**ChatGPT**'}\n\n{texto}")
        if not blocos:
            return None
        titulo = titulo or nome_seguro(blocos[0].split("\n\n", 1)[1].replace("\n", " ")[:70]) or "sem titulo"
        return self.registro(uuid, titulo, iso(c.get("create_time"))[:10],
                             iso(c.get("update_time") or c.get("create_time")), blocos)


ADAPTADORES = {"claude": Claude(), "chatgpt": ChatGPT()}


# ── Escrita ──────────────────────────────────────────────────────
def escrever(ad, r, nome):
    t, d, u, up = r["titulo"], r["data"], r["uuid"], r["updated"]
    with open(ad.pasta / nome, "w", encoding="utf-8") as f:
        f.write(f'---\ntitle: "{t}"\ndate: "{d}"\nsource: "{ad.source}"\n'
                f'uuid: "{u}"\nupdated: "{up}"\n---\n\n# {t}\n\n{r["conteudo"]}')

def frontmatter_de(ad, r):
    return (f'---\ntitle: "{r["titulo"]}"\ndate: "{r["data"]}"\nsource: "{ad.source}"\n'
            f'uuid: "{r["uuid"]}"\nupdated: "{r["updated"]}"\n---\n\n').encode("utf-8")

def texto_migrado(ad, r, legado):
    """Arquivo migrado = frontmatter + bytes do legado, intactos (só renomeia e acrescenta frontmatter)."""
    return frontmatter_de(ad, r) + legado

def ler(ad, f):
    with open(ad.pasta / f, encoding="utf-8") as fh:
        return fh.read()


# ── Estado atual do corpus ───────────────────────────────────────
def indexar(ad):
    por_uuid, legados = {}, {}
    for f in sorted(os.listdir(ad.pasta)):
        if not f.endswith(".md"):
            continue
        txt = ler(ad, f)
        fm = frontmatter(txt)
        u = campo(fm, "uuid")
        if u:
            por_uuid[u] = (f, campo(fm, "updated"))
        else:
            legados.setdefault(sha(corpo_de(txt)), []).append(f)
    return por_uuid, legados


# ── Plano ────────────────────────────────────────────────────────
def sufixo(nome):
    m = re.search(r"_([0-9a-f]{8})\.md$", nome)
    return m.group(1) if m else None

def planejar(ad, conversas, por_uuid, legados):
    acoes, nomes, ignoradas = [], set(), 0
    por_sufixo = {sufixo(f): (h, f) for h, fs in legados.items() for f in fs if sufixo(f)}
    for c in conversas:
        uuid = c.get("uuid") or c.get("id") or c.get("conversation_id")
        r = ad.montar(c)
        if not r:
            ignoradas += 1
            if uuid and uuid in por_uuid:
                atual, upd = por_uuid[uuid]
                titulo = (c.get("name") or c.get("title") or "").strip()
                titulo = titulo or campo(frontmatter(ler(ad, atual)), "title") or atual
                acoes.append(("protegido", {
                    "uuid": uuid, "titulo": titulo, "updated": "", "antigo_upd": upd, "conteudo": "",
                }, atual, atual))
            continue
        if r["uuid"] in por_uuid:
            atual, upd = por_uuid[r["uuid"]]
            r["antigo_upd"] = upd
            if not mais_novo(r["updated"], upd):
                acao = "igual"
            elif len(r["conteudo"]) < len(corpo_de(ler(ad, atual))):
                acao = "suspeito"
            else:
                acao = "atualizar"
            acoes.append((acao, r, atual, atual))
            continue
        h = sha(r["conteudo"])
        par =por_sufixo.pop(r["uuid"][:8], None)
        if par and par[1] in legados.get(par[0], []):          # (a) sufixo do nome == uuid[:8]
            legados[par[0]].remove(par[1])
            antigo, acao, r["via"] = par[1], "migrar", "sufixo"
        elif legados.get(h):                                    # (b) corpo idêntico
            antigo, acao, r["via"] = legados[h].pop(0), "migrar", "hash"
            por_sufixo.pop(sufixo(antigo), None)
        else:
            antigo, acao = None, "novo"
        if r["nome"] in nomes:
            sys.exit(f"Colisão de nome improvável: {r['nome']} (aumente uuid[:8])")
        nomes.add(r["nome"])
        acoes.append((acao, r, antigo, r["nome"]))
    return acoes, ignoradas


# ── Gravação ─────────────────────────────────────────────────────
def gravar(ad, acoes):
    os.makedirs(ad.historico, exist_ok=True)
    mapa = []
    for acao, r, antigo, nome in acoes:
        if acao in ("igual", "protegido", "suspeito"):
            continue
        if acao == "atualizar":
            versao = r["antigo_upd"].replace(":", "-") or "sem-data"
            shutil.move(ad.pasta / antigo, ad.historico / f"{antigo[:-3]}__{versao}.md")
        elif acao == "migrar":
            legado = (ad.pasta / antigo).read_bytes()
            shutil.move(ad.pasta / antigo, ad.historico / f"{antigo[:-3]}__legado.md")
            (ad.pasta / nome).write_bytes(texto_migrado(ad, r, legado))
            mapa.append((antigo, nome))
            continue
        escrever(ad, r, nome)
    if mapa:
        novo = not ad.renomeacao.exists()
        with open(ad.renomeacao, "a", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            if novo:
                w.writerow(["antigo", "novo"])
            w.writerows(mapa)
    return mapa

def remapear_nodes(mapa, cores_path):
    """Reescreve a chave 'arquivo' nos nodes.json (preserva cores) e aplica colors.json."""
    m = dict(mapa)
    cores = {}
    if cores_path:
        with open(cores_path, encoding="utf-8") as f:
            for e in json.load(f):
                cores[m.get(e["arquivo"], e["arquivo"])] = e.get("cor", "default")
    for p in glob.glob(os.path.join(VIZ_DATA, "*", "nodes.json")):
        with open(p, encoding="utf-8") as f:
            nos = json.load(f)
        mudou = 0
        for n in nos:
            if n.get("arquivo") in m:
                n["arquivo"] = m[n["arquivo"]]
                mudou += 1
            c = cores.get(n.get("arquivo"))
            if c and c != "default" and n.get("cor") != c:
                n["cor"] = c
                mudou += 1
        if mudou:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(nos, f, ensure_ascii=False, indent=2)
            print(f"  nodes.json atualizado: {p} ({mudou} ajustes)")

def escrever_indice(ad, uuids_export, protegidos=()):
    protegidos = set(protegidos)
    linhas = []
    for f in sorted(os.listdir(ad.pasta)):
        if not f.endswith(".md"):
            continue
        txt = ler(ad, f)
        fm = frontmatter(txt)
        u = campo(fm, "uuid")
        if not u:
            status = "legado"
        elif u in protegidos:
            status = "protegido"
        elif u in uuids_export:
            status = "ativo"
        else:
            status = "ausente"
        linhas.append([u, f, campo(fm, "title"), campo(fm, "date"),
                       campo(fm, "updated"), len(txt), status])
    with open(ad.indice, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["uuid", "arquivo", "titulo", "criado", "atualizado", "caracteres", "status"])
        w.writerows(linhas)
    return len(linhas)


# ── Seeds de identificar_pares (prefixos de nome de arquivo) ─────
def arquivos_psi():
    return sorted(f for d in pastas_do_corpo("psi_connections") for f in Path(d).glob("*.md"))

def prefixos_afetados(mapa):
    """(grupo, prefixo, arquivo antigo, arquivo novo) dos seeds cujo 1º arquivo casado será renomeado."""
    if not SEEDS.exists():
        return []
    m, arquivos = dict(mapa), arquivos_psi()
    with open(SEEDS, encoding="utf-8") as f:
        cfg = json.load(f)
    afetados = []
    for grupo in ("operacional", "denso"):
        for pref in cfg.get(grupo, []):
            achado = next((a for a in arquivos if a.name.startswith(pref)), None)
            if achado and achado.name in m:
                afetados.append((grupo, pref, achado.name, m[achado.name]))
    return afetados

def reescrever_seeds(afetados):
    """Troca cada prefixo afetado pelo nome completo novo. Backup antes, conferência depois."""
    if not afetados:
        return
    bak = SEEDS.with_suffix(".json.bak")
    n = 1
    while bak.exists():
        bak = SEEDS.with_suffix(f".json.bak{n}")
        n += 1
    shutil.copy2(SEEDS, bak)
    if not filecmp.cmp(SEEDS, bak, shallow=False):
        sys.exit(f"Backup de seeds divergente: {bak}")
    with open(SEEDS, encoding="utf-8") as f:
        cfg = json.load(f)
    for grupo, pref, _, novo in afetados:
        cfg[grupo] = [novo if p == pref else p for p in cfg[grupo]]
    with open(SEEDS, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
    nomes = [a.name for a in arquivos_psi()]
    with open(SEEDS, encoding="utf-8") as f:
        depois = json.load(f)
    for grupo, _, _, novo in afetados:
        if novo not in depois[grupo] or not any(a.startswith(novo) for a in nomes):
            shutil.copy2(bak, SEEDS)
            sys.exit(f"Seed {novo!r} não confere; seeds_config.json restaurado de {bak}")
    print(f"  seeds_config.json: {len(afetados)} prefixo(s) reescrito(s); backup em {bak}")


# ── Backup, contagem e log ───────────────────────────────────────
def contar_md(pasta):
    """Arquivos .md no primeiro nível. _historico/ fica de fora."""
    return sum(1 for p in Path(pasta).glob("*.md") if p.is_file())


def fazer_backup(ad):
    """Zip de brain_with_claude/ (com _historico/) e do índice. Falha aborta, sem escrita."""
    pasta_backup = CORPUS.parent / "backups"
    pasta_backup.mkdir(parents=True, exist_ok=True)
    destino = pasta_backup / f"brain_with_claude_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    try:
        with zipfile.ZipFile(destino, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for caminho in sorted(ad.pasta.rglob("*")):
                if caminho.is_file():
                    zf.write(caminho, Path(ad.corpo) / caminho.relative_to(ad.pasta))
            if ad.indice.exists():
                zf.write(ad.indice, ad.indice.name)
        if not destino.is_file() or destino.stat().st_size <= 22:
            raise OSError(f"zip vazio ou ausente: {destino}")
    except Exception as exc:
        sys.exit(f"Backup falhou; nenhuma escrita foi feita: {exc}")
    return destino


def contagens_de(acoes, ignoradas, ausentes):
    cont = {k: 0 for k in CATEGORIAS}
    cont["ignorados"] = ignoradas
    cont["ausentes_do_export"] = len(ausentes)
    for acao, *_resto in acoes:
        chave = ROTULOS.get(acao)
        if chave:
            cont[chave] += 1
    return cont


def registrar_ingestao(ad, origem, cont):
    caminho = CORPUS.parent / "docs" / "CHANGELOG.md"
    caminho.parent.mkdir(parents=True, exist_ok=True)
    quando = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S")
    nums = ", ".join(f"{k}={cont[k]}" for k in CATEGORIAS)
    entrada = (
        f"## {quando} — Ingestão {ad.nome}\n\n"
        f"- Fonte: `{origem}`\n"
        f"- Tipo: ingestão\n"
        f"- Descrição: contagens por categoria: {nums}.\n\n"
    )
    texto = caminho.read_text(encoding="utf-8") if caminho.exists() else "# Changelog de dados — Mental Surface\n\n---\n\n"
    marca = "---\n\n"
    texto = texto.replace(marca, marca + entrada, 1) if marca in texto else texto.rstrip() + "\n\n" + entrada
    caminho.write_text(texto, encoding="utf-8")


def relatar(ad, conversas, acoes, cont, ausentes, sem_par, efetivar):
    print(f"── {'GRAVAÇÃO' if efetivar else 'SIMULAÇÃO'} [{ad.nome}] ── {len(conversas)} conversas no export")
    for k in CATEGORIAS:
        print(f"  {k}: {cont[k]}")
    migrar_n = sum(1 for a in acoes if a[0] == "migrar")
    print(f"  migrar: {migrar_n}")
    vias = {v: sum(1 for a in acoes if a[0] == "migrar" and a[1].get("via") == v) for v in ("sufixo", "hash")}
    print(f"    migrar por sufixo: {vias['sufixo']} | por hash: {vias['hash']}")
    print(f"  legados sem correspondência    : {len(sem_par)}")
    for f in sem_par[:10]:
        print(f"      {f}")
    for acao, r, antigo, _nome in acoes:
        if acao == "protegido":
            print(f"  protegido: {r['uuid'][:8]} | {r['titulo']}")
        elif acao == "suspeito":
            atual_chars = len(corpo_de(ler(ad, antigo)))
            print(f"  suspeito: {r['uuid'][:8]} | {r['titulo']} | antigo={atual_chars} novo={len(r['conteudo'])}")
        elif acao == "atualizar":
            print(f"  atualizado: {r['uuid'][:8]} | {r['titulo']} | {r.get('antigo_upd')} -> {r['updated']}")
    escritas = {r["uuid"] for acao, r, _, _ in acoes if acao in ("novo", "atualizar", "migrar")}
    movimentos = {r["uuid"] for acao, r, _, _ in acoes if acao in ("atualizar", "migrar")}
    bloqueados = {r["uuid"] for acao, r, _, _ in acoes if acao in ("protegido", "suspeito")}
    print(f"  intersecao_escrita: {len(bloqueados & escritas)}")
    print(f"  intersecao_movimento: {len(bloqueados & movimentos)}")
    print(f"  ausentes_listados: {len(ausentes)}")


def executar(ad, caminhos, efetivar, cores=None):
    conversas = ad.carregar(caminhos)
    uuids_export = {u for u in (c.get("uuid") or c.get("id") or c.get("conversation_id") for c in conversas) if u}
    por_uuid, legados = indexar(ad)
    acoes, ignoradas = planejar(ad, conversas, por_uuid, legados)
    ausentes = [u for u in por_uuid if u not in uuids_export]
    sem_par = [f for lst in legados.values() for f in lst]
    cont = contagens_de(acoes, ignoradas, ausentes)
    relatar(ad, conversas, acoes, cont, ausentes, sem_par, efetivar)

    migrar = [(r, antigo) for acao, r, antigo, _ in acoes if acao == "migrar"]
    if migrar:
        bytes_ok = hash_ok = 0
        for r, antigo in migrar:
            legado = (ad.pasta / antigo).read_bytes()
            novo = texto_migrado(ad, r, legado)
            bytes_ok += novo[len(frontmatter_de(ad, r)):] == legado
            hash_ok += sha(corpo_de(novo.decode("utf-8"))) == sha(corpo_de(legado.decode("utf-8")))
        print(f"  migrar preserva o corpo: bytes idênticos {bytes_ok}/{len(migrar)} | hash do corpo igual {hash_ok}/{len(migrar)}")

    mapa_migrar = [(antigo, nome) for acao, _, antigo, nome in acoes if acao == "migrar"]
    afetados = prefixos_afetados(mapa_migrar) if ad.nome == "chatgpt" else []
    if ad.nome == "chatgpt":
        print(f"  seeds_config.json: {len(afetados)} prefixo(s) afetado(s) pela migração")
        for grupo, pref, antigo, novo in afetados:
            print(f"      [{grupo}] {pref!r}  ({antigo})  ->  {novo!r}")

    if not efetivar:
        print("\nNada foi alterado. Use --gravar para efetivar.")
        return cont

    antes = contar_md(ad.pasta) if ad.nome == "claude" else None
    backup = fazer_backup(ad) if ad.nome == "claude" else None
    mapa = gravar(ad, acoes)
    remapear_nodes(mapa, cores)
    if ad.nome == "chatgpt":
        reescrever_seeds(afetados)
    protegidos = {r["uuid"] for acao, r, _, _ in acoes if acao == "protegido"}
    n = escrever_indice(ad, uuids_export, protegidos)
    if ad.nome == "claude":
        depois = contar_md(ad.pasta)
        if depois < antes:
            print("\n" + "!" * 60)
            print(f"ERRO  o corpus ficou menor ({depois} < {antes}). Nada foi restaurado.")
            print(f"ERRO  backup: {backup}")
            print("!" * 60)
            sys.exit(1)
        print(f"  md_antes: {antes}")
        print(f"  md_depois: {depois}")
        print(f"  backup: {backup}")
    registrar_ingestao(ad, caminhos[0], cont)
    print(f"\n✓ {len(mapa)} arquivos migrados, índice com {n} linhas em {ad.indice}")
    print(f"Próximo passo: py gerar_corpus.py {ad.corpo}  (e psi_connections)")
    return cont


# ── Execução ─────────────────────────────────────────────────────
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--cores" in sys.argv:
        args = [a for a in args if a != sys.argv[sys.argv.index("--cores") + 1]]
    if len(args) < 2 or args[0] not in ADAPTADORES or not all(os.path.exists(a) for a in args[1:]):
        sys.exit(__doc__)
    ad = ADAPTADORES[args[0]]
    efetivar = "--gravar" in sys.argv
    cores = sys.argv[sys.argv.index("--cores") + 1] if "--cores" in sys.argv else None
    executar(ad, args[1:], efetivar, cores)
