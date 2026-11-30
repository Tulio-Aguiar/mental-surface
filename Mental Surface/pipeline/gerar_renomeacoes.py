"""Gera viz/data/renomeacoes.json (mapa nome antigo -> nome novo) a partir de corpus/renomeacao_*.csv.

A visualização usa o mapa para traduzir cores salvas no navegador (localStorage) após migrações de nome.
Cadeias de renomeação (A->B, B->C) são resolvidas para o nome final. Rode de novo após cada ingestão com migração.

Uso: python gerar_renomeacoes.py
"""
import csv
import json
from comum import CORPUS, VIZ_DATA

SAIDA = VIZ_DATA / "renomeacoes.json"

mapa = {}
for csv_path in sorted(CORPUS.glob("renomeacao_*.csv")):
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        for antigo, novo in list(csv.reader(f))[1:]:
            mapa[antigo] = novo

for antigo in mapa:  # resolve cadeias
    destino, visto = mapa[antigo], {antigo}
    while destino in mapa and destino not in visto:
        visto.add(destino)
        destino = mapa[destino]
    mapa[antigo] = destino

with open(SAIDA, "w", encoding="utf-8") as f:
    json.dump(mapa, f, ensure_ascii=False, indent=0)
print(f"✓ {len(mapa)} renomeações em {SAIDA}")
