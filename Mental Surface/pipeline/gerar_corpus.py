import hashlib
import os
import json
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sentence_transformers import SentenceTransformer
import umap

from comum import (CORPOS_VALIDOS, VIZ_DATA, pastas_do_corpo, separar_frontmatter,
                   meta_de_cabecalho, limpar_texto, matriz_cosseno)

# ── Corpo ────────────────────────────────────────────────────────
# Uso: python gerar_corpus.py <personal_brain|brain_with_claude|brain_with_others|psi_connections> [--k N] [--modo knn|limiar]
# (psi_connections lê as três pastas de origem)
SIMILARITY_THRESHOLD = 0.45  # só no modo 'limiar'
K_ARESTAS = 10               # vizinhos por nó no modo 'knn' (padrão)


def carregar_corpus(pastas):
    documentos = []
    for p in pastas:
        for arquivo in sorted(os.listdir(p)):
            if not arquivo.endswith(".md"):
                continue
            with open(os.path.join(p, arquivo), "r", encoding="utf-8") as f:
                conteudo = f.read()

            meta, corpo = separar_frontmatter(conteudo)
            if not meta:
                meta, corpo = meta_de_cabecalho(conteudo)

            titulo = meta.get("title") or arquivo.replace(".md", "").replace("_", " ")

            texto_limpo = limpar_texto(corpo)
            if len(texto_limpo) < 20:
                continue

            documentos.append({
                "titulo":  titulo,
                "texto":   texto_limpo,
                "arquivo": arquivo,
                "date":    meta.get("date", ""),
                "source":  meta.get("source", ""),
            })
    return documentos

# ── Embedding ────────────────────────────────────────────────────
MODELO = "sentence-transformers/all-MiniLM-L6-v2"

def revisao_modelo():
    """Revisão (hash do commit no Hugging Face) do modelo em cache local; sem rede."""
    try:
        from huggingface_hub import snapshot_download
        return os.path.basename(snapshot_download(MODELO, local_files_only=True))
    except Exception:
        return "desconhecida"

def gerar_embeddings(documentos, pasta_saida):
    """Vetor por documento, com cache em <pasta_saida>/embeddings_cache.npz.
    Chave = SHA-256(modelo, revisão, texto de entrada); só o que mudou é recalculado."""
    revisao = revisao_modelo()
    caminho = os.path.join(pasta_saida, "embeddings_cache.npz")
    cache = {}
    if os.path.exists(caminho):
        with np.load(caminho) as z:
            cache = dict(zip(z["chaves"].tolist(), z["vetores"], strict=True))
    chaves = [hashlib.sha256(f"{MODELO}\0{revisao}\0{d['texto']}".encode("utf-8")).hexdigest()
              for d in documentos]
    faltam = {}  # chave -> texto, sem repetir textos iguais
    for k, d in zip(chaves, documentos, strict=True):
        if k not in cache:
            faltam.setdefault(k, d["texto"])
    reaproveitados = sum(k in cache for k in chaves)
    if faltam:
        print("Carregando modelo de embedding...")
        modelo = SentenceTransformer(MODELO)
        print(f"Gerando embeddings para {len(faltam)} documentos novos ou alterados...")
        cache.update(zip(faltam, modelo.encode(list(faltam.values()), show_progress_bar=True), strict=True))
    print(f"Embeddings: {reaproveitados} de {len(documentos)} reaproveitados do cache, {len(documentos) - reaproveitados} recalculados")
    embeddings = np.stack([cache[k] for k in chaves])
    os.makedirs(pasta_saida, exist_ok=True)
    atuais = list(dict.fromkeys(chaves))  # o cache guarda só o que o corpo usa hoje
    np.savez(caminho, chaves=np.array(atuais), vetores=np.stack([cache[k] for k in atuais]))
    return embeddings

# ── UMAP ─────────────────────────────────────────────────────────
UMAP_VERSAO = "0.5.12"   # pinada em requirements.txt: outra versão muda o layout
K_VIZINHOS = 5           # vizinhos usados para posicionar documentos novos
MIN_ANTERIORES = 10      # abaixo disso não há mapa anterior que valha a pena preservar
# Refinamento a partir do mapa anterior: poucas épocas e passo pequeno (medidos em brain_with_others e psi_connections;
# com n_epochs/learning_rate padrão o layout é reotimizado e se desloca ~0,4 unidades em média).
EPOCAS_ESTAVEL = 40
LR_ESTAVEL = 0.02

def coords_anteriores(pasta_saida):
    """arquivo -> (x, y, z) do nodes.json anterior; {} se não existir ou estiver ilegível."""
    try:
        with open(os.path.join(pasta_saida, "nodes.json"), "r", encoding="utf-8") as f:
            return {n["arquivo"]: (n["x"], n["y"], n["z"]) for n in json.load(f)}
    except (OSError, ValueError, KeyError, TypeError):
        return {}

def init_estavel(embeddings, documentos, anteriores):
    """Posição inicial do UMAP: coordenadas anteriores dos documentos existentes; para os novos, a média das
    coordenadas anteriores dos K_VIZINHOS existentes mais próximos no espaço de embedding (cosseno)."""
    existe = np.array([d["arquivo"] in anteriores for d in documentos])
    velhos, novos = np.flatnonzero(existe), np.flatnonzero(~existe)
    init = np.zeros((len(documentos), 3))
    init[velhos] = [anteriores[documentos[i]["arquivo"]] for i in velhos]
    if len(novos):
        sim = matriz_cosseno(embeddings)[np.ix_(novos, velhos)]
        proximos = np.argsort(-sim, axis=1)[:, :K_VIZINHOS]
        init[novos] = init[velhos][proximos].mean(axis=1)
    return init

def alinhar_procrustes(coords, documentos, anteriores):
    """Rotação/reflexão ortogonal (sem escala) + translação que levam o resultado às coordenadas anteriores,
    ajustada só nos documentos pré-existentes."""
    idx = [i for i, d in enumerate(documentos) if d["arquivo"] in anteriores]
    X = np.array([anteriores[documentos[i]["arquivo"]] for i in idx])
    Y = coords[idx]
    mx, my = X.mean(axis=0), Y.mean(axis=0)
    u, _, vt = np.linalg.svd((Y - my).T @ (X - mx))
    return (coords - my) @ (u @ vt) + mx

def mapa_inalterado(documentos, embeddings, pasta_saida):
    """True se o corpo tem os mesmos arquivos e os mesmos vetores do run anterior (nodes.json + embeddings.npy)."""
    try:
        with open(os.path.join(pasta_saida, "nodes.json"), "r", encoding="utf-8") as f:
            antes = [n["arquivo"] for n in json.load(f)]
        anteriores = np.load(os.path.join(pasta_saida, "embeddings.npy"))
    except (OSError, ValueError, KeyError, TypeError):
        return False
    atuais = [d["arquivo"] for d in documentos]
    if sorted(antes) != sorted(atuais) or len(anteriores) != len(antes):
        return False
    por_arquivo = dict(zip(antes, anteriores, strict=True))
    # tolerância: recalcular o mesmo texto pode variar ~1e-7 (threads/lotes do torch); só mudança de conteúdo passa de 1e-5
    return all(np.allclose(por_arquivo[a], v, rtol=0, atol=1e-5) for a, v in zip(atuais, embeddings, strict=True))

def reduzir_dimensoes(embeddings, documentos, anteriores, inalterado=False):
    if inalterado:
        print("Mapa inalterado (mesmos arquivos e vetores): coordenadas anteriores mantidas")
        return np.array([anteriores[d["arquivo"]] for d in documentos])
    if umap.__version__ != UMAP_VERSAO:
        print(f"⚠ umap-learn {umap.__version__} (esperado {UMAP_VERSAO}): o layout pode mudar")
    estavel = sum(d["arquivo"] in anteriores for d in documentos) >= MIN_ANTERIORES
    print("Reduzindo para 3D com UMAP" + (" (estável: init pelas coordenadas anteriores)..." if estavel else "..."))
    parametros = dict(n_components=3, n_neighbors=10, min_dist=0.1, random_state=42)
    if not estavel:
        return umap.UMAP(init="spectral", **parametros).fit_transform(embeddings)
    # O UMAP reescala o init para [0, 10] por eixo antes de otimizar; passamos o init já nessa escala e
    # desfazemos a mesma transformação na saída, para o resultado ficar no espaço das coordenadas anteriores.
    init = init_estavel(embeddings, documentos, anteriores)
    lo, hi = init.min(axis=0), init.max(axis=0)
    coords = umap.UMAP(init=10.0 * (init - lo) / (hi - lo), n_epochs=EPOCAS_ESTAVEL,
                       learning_rate=LR_ESTAVEL, **parametros).fit_transform(embeddings)
    return alinhar_procrustes(coords * (hi - lo) / 10.0 + lo, documentos, anteriores)

# ── Similaridade e arestas ───────────────────────────────────────
def gerar_arestas(embeddings, modo="knn", k=K_ARESTAS, limiar=SIMILARITY_THRESHOLD):
    """modo 'knn': kNN mútuo em cosseno (aresta i-j só se cada um está entre os k vizinhos do outro), mais o
    vizinho mais próximo de cada nó (ninguém fica isolado). modo 'uniao': aresta se i está entre os k vizinhos de
    j OU j entre os de i (mais densa). modo 'limiar': todos os pares com cosseno >= limiar."""
    sim = matriz_cosseno(embeddings)
    n = len(sim)
    np.fill_diagonal(sim, -np.inf)
    if modo == "limiar":
        adj = sim >= limiar
    else:
        k = max(1, min(k, n - 1))
        linhas = np.arange(n)[:, None]
        vizinhos = np.zeros((n, n), dtype=bool)
        vizinhos[linhas, np.argpartition(-sim, k - 1, axis=1)[:, :k]] = True
        adj = vizinhos | vizinhos.T if modo == "uniao" else vizinhos & vizinhos.T
        adj[np.arange(n), sim.argmax(axis=1)] = True
        adj |= adj.T
    i, j = np.nonzero(np.triu(adj, 1))
    return [{"source": int(a), "target": int(b), "weight": round(float(sim[a, b]), 4), "curado": False}
            for a, b in zip(i, j, strict=True)]

def resumo_grafo(arestas, n):
    """Arestas, componentes conexos e grau mínimo, para conferir a conectividade do grafo."""
    graus = np.zeros(n, dtype=int)
    for a in arestas:
        graus[a["source"]] += 1
        graus[a["target"]] += 1
    grafo = coo_matrix(([1] * len(arestas), ([a["source"] for a in arestas], [a["target"] for a in arestas])), shape=(n, n))
    componentes, rotulos = connected_components(grafo, directed=False)
    maior = np.bincount(rotulos).max()
    print(f"  grafo: {len(arestas)} arestas | grau médio {graus.mean():.1f} | grau mínimo {graus.min()} "
          f"({int((graus == graus.min()).sum())} nós) | {componentes} componente(s) conexo(s), o maior com {maior} nós")

# ── Injeção de pares curados ─────────────────────────────────────
def injetar_pares_curados(arestas, documentos, pasta_saida):
    pares_path = os.path.join(pasta_saida, "pares.json")
    if not os.path.exists(pares_path):
        print("  (pares.json não encontrado — arestas curadas não injetadas)")
        return arestas

    with open(pares_path, "r", encoding="utf-8") as f:
        dados = json.load(f)

    pares = dados.get("pares", [])
    if not pares:
        print("  (pares.json sem pares genuínos registrados)")
        return arestas

    # Índice de título para id de nó
    titulo_para_id = {doc["titulo"]: i for i, doc in enumerate(documentos)}

    # Índice de pares automáticos existentes para evitar duplicatas
    pares_existentes = {(a["source"], a["target"]) for a in arestas}

    injetados = 0
    for par in pares:
        id_a = titulo_para_id.get(par.get("doc_a"))
        id_b = titulo_para_id.get(par.get("doc_b"))

        if id_a is None or id_b is None:
            continue

        chave = (min(id_a, id_b), max(id_a, id_b))
        if chave in pares_existentes:
            # Atualiza a aresta existente para marcar como curada
            for aresta in arestas:
                if (aresta["source"], aresta["target"]) == chave:
                    aresta["curado"] = True
                    break
        else:
            arestas.append({
                "source": chave[0],
                "target": chave[1],
                "weight": round(float(par.get("score_adjusted", par.get("score_raw", 0))), 4),
                "curado": True,
            })
            pares_existentes.add(chave)
            injetados += 1

    print(f"✓ {injetados} arestas curadas injetadas ({len(pares)} pares no arquivo)")
    return arestas

# ── Exportação ───────────────────────────────────────────────────
def exportar(documentos, coords, arestas, pasta_saida, embeddings):
    os.makedirs(pasta_saida, exist_ok=True)

    nos = []
    for i, doc in enumerate(documentos):
        no = {
            "id":       i,
            "titulo":   doc["titulo"],
            "conteudo": doc["texto"],
            "arquivo":  doc["arquivo"],
            "cor":      "default",
            "x":        round(float(coords[i][0]), 4),
            "y":        round(float(coords[i][1]), 4),
            "z":        round(float(coords[i][2]), 4),
        }
        if doc.get("date"):
            no["date"] = doc["date"]
        if doc.get("source"):
            no["source"] = doc["source"]
        nos.append(no)

    # Preserva cores existentes se nodes.json já existir
    nodes_path = os.path.join(pasta_saida, "nodes.json")
    if os.path.exists(nodes_path):
        with open(nodes_path, "r", encoding="utf-8") as f:
            nos_antigos = json.load(f)
        cores_salvas = {
            n["arquivo"]: n.get("cor", "default")
            for n in nos_antigos
            if "arquivo" in n
        }
        for no in nos:
            if no["arquivo"] in cores_salvas:
                no["cor"] = cores_salvas[no["arquivo"]]
        print("✓ Cores anteriores preservadas")

    with open(nodes_path, "w", encoding="utf-8") as f:
        json.dump(nos, f, ensure_ascii=False, indent=2)

    with open(os.path.join(pasta_saida, "edges.json"), "w", encoding="utf-8") as f:
        json.dump(arestas, f, ensure_ascii=False, indent=2)

    np.save(os.path.join(pasta_saida, "embeddings.npy"), embeddings)

    curadas = sum(1 for a in arestas if a.get("curado"))
    print(f"\n✓ {len(nos)} nós exportados")
    print(f"✓ {len(arestas)} arestas exportadas ({curadas} curadas)")
    print(f"✓ Arquivos em: {pasta_saida}")

# ── Execução ─────────────────────────────────────────────────────
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gera nodes/edges/embeddings de um corpo em viz/data/<corpo>/")
    ap.add_argument("corpo", choices=CORPOS_VALIDOS)
    ap.add_argument("--k", type=int, default=K_ARESTAS, help=f"vizinhos por nó no modo knn (padrão {K_ARESTAS})")
    ap.add_argument("--modo", choices=["knn", "uniao", "limiar"], default="knn",
                    help="knn: kNN mútuo (padrão); uniao: kNN em qualquer sentido; limiar: cosseno >= %.2f" % SIMILARITY_THRESHOLD)
    args = ap.parse_args()
    corpo = args.corpo
    pastas = pastas_do_corpo(corpo)
    saida = str(VIZ_DATA / corpo)
    print(f"\n── Processando corpo: {corpo} ──")
    print(f"   Entrada : {[str(p) for p in pastas]}")
    print(f"   Saída   : {saida}\n")

    documentos = carregar_corpus(pastas)
    print(f"Corpus carregado: {len(documentos)} documentos")

    embeddings = gerar_embeddings(documentos, saida)
    coords = reduzir_dimensoes(embeddings, documentos, coords_anteriores(saida),
                               mapa_inalterado(documentos, embeddings, saida))
    arestas = gerar_arestas(embeddings, args.modo, args.k)
    print(f"Arestas (modo {args.modo}" + (f", k={args.k}" if args.modo != "limiar" else "") + ")")
    arestas = injetar_pares_curados(arestas, documentos, saida)
    resumo_grafo(arestas, len(documentos))

    exportar(documentos, coords, arestas, saida, embeddings)
