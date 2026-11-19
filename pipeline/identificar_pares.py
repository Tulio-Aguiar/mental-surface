"""
identificar_pares.py — Mental Surface / PsiConnections
Detecção de pares genuínos com subespaço de penalização por centróide.

Arquitetura:
  - Camada 1: exclusão por padrão de título (regex, peso total)
  - Camada 2: penalização por distância ao centróide OPERACIONAL
              e bonificação por proximidade ao centróide DENSO
  - Saída: pares.json com score ajustado e flag de auditoria

Seeds configuráveis em seeds_config.json (gerado automaticamente
na primeira execução, editável sem tocar neste script).
"""

import json
import re
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

from comum import VIZ_DATA, pastas_do_corpo, cosine_similarity, matriz_cosseno

# ─────────────────────────────────────────────
# CAMINHOS — ajuste se a estrutura mudar
# ─────────────────────────────────────────────
CORPUS_DIR      = pastas_do_corpo("psi_connections")
EMBEDDINGS_DIR  = VIZ_DATA / "psi_connections"
CONFIG_PATH     = Path(__file__).parent / "seeds_config.json"
OUTPUT_PATH     = EMBEDDINGS_DIR / "pares.json"

EMBEDDINGS_NPY  = EMBEDDINGS_DIR / "embeddings.npy"
METADATA_JSON   = EMBEDDINGS_DIR / "nodes.json"   # gerado pelo gerar_corpus.py

# ─────────────────────────────────────────────
# PARÂMETROS
# ─────────────────────────────────────────────
SIMILARITY_THRESHOLD   = 0.70   # score coseno mínimo para considerar par
PENALTY_WEIGHT         = 0.10   # quanto o score cai por proximidade ao polo OPERACIONAL
BONUS_WEIGHT           = 0.05   # quanto o score sobe por proximidade ao polo DENSO
PENALIZED_FLAG_CUTOFF  = 0.05   # diferença mínima de penalização para ativar flag
MODEL_NAME             = "sentence-transformers/all-MiniLM-L6-v2"

# ─────────────────────────────────────────────
# PADRÕES DE EXCLUSÃO POR TÍTULO (camada 1)
# Cada padrão que casar no título de QUALQUER um dos dois arquivos
# do par descarta o par completamente.
# ─────────────────────────────────────────────
EXCLUSION_PATTERNS = [
    r"\+\d{2}\s?\d{2,}",           # números de telefone (+49 89...)
    r"busca\s+n[uú]mero",
    r"verifica[cç][aã]o\s+de\s+n[uú]mero",
    r"ortogr[aá]fi[ca]",
    r"correç[aã]o\s+ortogr",
    r"adicionar\s+css",
    r"adicionar\s+html",
    r"adaptaç[aã]o\s+de\s+prompt\s+sora",
    r"ajuda\s+para\s+encontrar\s+documento",
    r"análise\s+de\s+mensagem\s+suspeita",
    r"^ouvir em portugu",
    r"^sauda[cç][aã]o e resposta",
    r"^leitura de mensagem",
    r"^ocultar pa",
    r"^remover conta",
    r"^prompt para",
    r"^problemas telekom",
    r"^telefone reclama",
    r"^problema exporta",
    r"^tempo de exporta",
    r"^adicionar novo prompt",
    r"^protocolos ativos",
    r"^corre[cç][aã]o de texto",
    r"^corre[cç][aã]o ortogr",
    r"^corre[cç][aã]o de tsconfig",

]

# ─────────────────────────────────────────────────────────────────
# UTILITÁRIOS
# ─────────────────────────────────────────────────────────────────

def load_config() -> dict:
    if not CONFIG_PATH.exists():
        raise SystemExit(f"  ✗ {CONFIG_PATH} não encontrado (defina os seeds 'operacional' e 'denso').")
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)
    print(f"  ✓ seeds_config.json carregado ({len(config['operacional'])} operacional, "
          f"{len(config['denso'])} denso)")
    return config


def resolve_seed_embeddings(
    seed_prefixes: list[str],
    corpus_files: list[Path],
    model: SentenceTransformer
) -> list[np.ndarray]:
    """
    Para cada prefixo de seed, localiza o arquivo correspondente no corpus
    e retorna seu embedding. Seeds não encontrados são ignorados com aviso.
    """
    embeddings = []
    for prefix in seed_prefixes:
        matches = [f for f in corpus_files if f.name.startswith(prefix)]
        if not matches:
            print(f"  ⚠ seed não encontrado no corpus: '{prefix}' — ignorado")
            continue
        path = matches[0]
        text = path.read_text(encoding="utf-8", errors="ignore")
        emb = model.encode(text, normalize_embeddings=True)
        embeddings.append(emb)
        print(f"  ✓ seed carregado: {path.name}")
    return embeddings


def compute_centroid(embeddings: list[np.ndarray]) -> np.ndarray | None:
    if not embeddings:
        return None
    centroid = np.mean(np.stack(embeddings), axis=0)
    norm = np.linalg.norm(centroid)
    return centroid / norm if norm > 0 else centroid


def title_is_excluded(title: str) -> bool:
    return any(re.search(p, title, re.IGNORECASE) for p in EXCLUSION_PATTERNS)


def adjust_score(
    raw_score: float,
    emb_a: np.ndarray,
    emb_b: np.ndarray,
    centroid_op: np.ndarray | None,
    centroid_dn: np.ndarray | None,
) -> tuple[float, float, bool]:
    """
    Retorna (score_ajustado, delta_penalizacao, penalized_flag).
    delta_penalizacao é negativo quando penalizado, positivo quando bonificado.
    """
    delta = 0.0

    if centroid_op is not None:
        sim_op_a = cosine_similarity(emb_a, centroid_op)
        sim_op_b = cosine_similarity(emb_b, centroid_op)
        proximity_op = (sim_op_a + sim_op_b) / 2
        delta -= PENALTY_WEIGHT * proximity_op

    if centroid_dn is not None:
        sim_dn_a = cosine_similarity(emb_a, centroid_dn)
        sim_dn_b = cosine_similarity(emb_b, centroid_dn)
        proximity_dn = (sim_dn_a + sim_dn_b) / 2
        delta += BONUS_WEIGHT * proximity_dn

    adjusted = raw_score + delta
    penalized = delta < -PENALIZED_FLAG_CUTOFF
    return adjusted, delta, penalized


# ─────────────────────────────────────────────────────────────────
# PIPELINE PRINCIPAL
# ─────────────────────────────────────────────────────────────────

def main():
    print("\n── Mental Surface / PsiConnections — identificar_pares.py ──\n")

    # 1. Verificar corpus
    dirs = CORPUS_DIR if isinstance(CORPUS_DIR, list) else [CORPUS_DIR]
    corpus_files = sorted(f for d in dirs for f in Path(d).glob("*.md"))
    if not corpus_files:
        print(f"  ✗ Nenhum .md encontrado em: {CORPUS_DIR}")
        return
    print(f"  ✓ {len(corpus_files)} arquivos no corpus chatgpt")

    # 2. Carregar embeddings pré-gerados (gerar_corpus.py deve ter rodado antes)
    if not EMBEDDINGS_NPY.exists():
        print(f"  ✗ embeddings.npy não encontrado em: {EMBEDDINGS_NPY}")
        print("    Rode gerar_corpus.py antes de identificar_pares.py.")
        return

    embeddings_matrix = np.load(str(EMBEDDINGS_NPY))
    with open(METADATA_JSON, "r", encoding="utf-8") as f:
        metadata = json.load(f)

    # Filtra apenas entradas do chatgpt
    indices_bwo = [
        i for i, node in enumerate(metadata)
        if node.get("source") in ("chatgpt", "personal_brain", "brain_with_claude", "")
    ]

    nodes_bwo = [metadata[i] for i in indices_bwo]
    embeddings_bwo = embeddings_matrix[indices_bwo]

    print(f"  ✓ {len(nodes_bwo)} nós carregados do chatgpt")

    # 3. Carregar configuração de seeds
    print("\n[seeds]")
    config = load_config()

    # 4. Modelo de embedding (para os seeds — corpus já está embutido)
    print("\n[modelo]")
    print(f"  Carregando {MODEL_NAME}...")
    model = SentenceTransformer(MODEL_NAME)
    print("  ✓ modelo pronto")

    # 5. Computar centróides
    print("\n[centróides]")
    embs_op = resolve_seed_embeddings(config["operacional"], corpus_files, model)
    embs_dn = resolve_seed_embeddings(config["denso"], corpus_files, model)

    centroid_op = compute_centroid(embs_op)
    centroid_dn = compute_centroid(embs_dn)

    if centroid_op is not None:
        print(f"  ✓ centróide OPERACIONAL construído a partir de {len(embs_op)} seed(s)")
    else:
        print("  ⚠ centróide OPERACIONAL indisponível — penalização desativada")

    if centroid_dn is not None:
        print(f"  ✓ centróide DENSO construído a partir de {len(embs_dn)} seed(s)")
    else:
        print("  ⚠ centróide DENSO indisponível — bonificação desativada")

    # 6. Detecção de pares
    print("\n[detecção de pares]")
    pares = []
    penalizados = []
    titulos = [nd.get("titulo", nd.get("title", nd.get("label", ""))) for nd in nodes_bwo]
    excluido = [title_is_excluded(t) for t in titulos]
    n = len(nodes_bwo)
    validos = n - sum(excluido)
    excluidos_titulo = n * (n - 1) // 2 - validos * (validos - 1) // 2  # pares com algum título excluído

    # Pré-seleção vetorizada (com folga); o corte exato continua sendo o cosseno por par.
    candidatos = np.argwhere(np.triu(matriz_cosseno(embeddings_bwo) >= SIMILARITY_THRESHOLD - 1e-4, 1))
    for i, j in candidatos:
        if excluido[i] or excluido[j]:
            continue
        raw = cosine_similarity(embeddings_bwo[i], embeddings_bwo[j])
        if raw < SIMILARITY_THRESHOLD:
            continue

        adjusted, delta, penalized = adjust_score(
            raw, embeddings_bwo[i], embeddings_bwo[j], centroid_op, centroid_dn
        )

        par = {
            "doc_a": titulos[i],
            "doc_b": titulos[j],
            "score_raw": round(raw, 4),
            "score_adjusted": round(adjusted, 4),
            "delta": round(delta, 4),
            "penalized": penalized,
        }
        (penalizados if penalized else pares).append(par)

    # Ordenação por score ajustado (decrescente)
    pares.sort(key=lambda x: x["score_adjusted"], reverse=True)
    penalizados.sort(key=lambda x: x["score_adjusted"], reverse=True)

    # 7. Exportar
    EMBEDDINGS_DIR.mkdir(parents=True, exist_ok=True)
    output = {
        "threshold": SIMILARITY_THRESHOLD,
        "penalty_weight": PENALTY_WEIGHT,
        "bonus_weight": BONUS_WEIGHT,
        "total_pares_genuinos": len(pares),
        "total_penalizados": len(penalizados),
        "total_excluidos_por_titulo": excluidos_titulo,
        "pares": pares,
        "penalizados": penalizados,
    }

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # 8. Relatório
    print("\n── Resultado ──────────────────────────────────────────────")
    print(f"  Pares genuínos:           {len(pares)}")
    print(f"  Pares penalizados (flag): {len(penalizados)}")
    print(f"  Pares excluídos (título): {excluidos_titulo}")
    print(f"  Output:                   {OUTPUT_PATH}\n")

    if pares:
        print("  Top 5 pares genuínos:")
        for p in pares[:5]:
            print(f"    [{p['score_adjusted']:.4f}] {p['doc_a']} ↔ {p['doc_b']}")

    if penalizados:
        print("\n  Top 5 pares penalizados (para revisão manual):")
        for p in penalizados[:5]:
            print(f"    [{p['score_adjusted']:.4f} | Δ{p['delta']:+.4f}] "
                  f"{p['doc_a']} ↔ {p['doc_b']}")

    print("\n── Concluído ──────────────────────────────────────────────\n")


if __name__ == "__main__":
    main()
