# Changelog de dados — Mental Surface

Eventos que o Git não cobre: ingestão, regeneração de `viz/data`, mudança de parâmetro e mudança de modelo. Commits de código ficam no Git.

As entradas anteriores a 2026-11-25 foram reconstituídas a partir de documentos já existentes. Onde o documento não registra um fato, a entrada não o inventa. Histórico anterior a 2026-11-19 não foi reconstruído: o relatório de 11/04/2026 descreve um estado, e esse estado está confrontado em [DIVERGENCIAS.md](DIVERGENCIAS.md).

---

## 2026-11-25 — Divergências da Diretriz v2.0

- Agente responsável: Cursor
- Fonte: [diretriz-v2.0.md](diretriz-v2.0.md), conferida no disco nesta sessão
- Tipo: governança
- Descrição: a cópia literal está em `docs/`. DIV-001 e DIV-003 passam a citar a seção da Diretriz, sem ID novo. DIV-007, DIV-008 e DIV-009 foram abertas. O arquivo da Diretriz não foi editado.
- Documentos afetados: [DIVERGENCIAS.md](DIVERGENCIAS.md), [INDEX.md](INDEX.md), [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: DIV-007, DIV-008 e DIV-009, estado aberta; DIV-001 e DIV-003 atualizadas e ainda abertas

## 2026-11-25 — Diretriz v2.0 como fonte citável

- Agente responsável: Cursor
- Fonte: pedido de Túlio nesta sessão; conferência do diretório `docs/`
- Tipo: governança
- Descrição: a exceção `!docs/diretriz-v2.0.md` foi acrescentada ao `.gitignore`. A cópia literal não estava em `docs/diretriz-v2.0.md` nesta execução, então o arquivo não foi criado nem editado. Nenhuma divergência nova cita seção da Diretriz. O [INDEX.md](INDEX.md) aponta o caminho previsto. DIV-001 a DIV-003 permanecem as fichas do Relatório e não foram duplicadas.
- Documentos afetados: [../.gitignore](../.gitignore), [INDEX.md](INDEX.md), [DIVERGENCIAS.md](DIVERGENCIAS.md), [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: nenhuma nova

## 2026-11-25 — Caminhos relativos à raiz do repositório

- Agente responsável: Cursor
- Fonte: decisão do titular, caminhos relativos; DIV-005
- Tipo: governança
- Descrição: o prefixo absoluto `Documents\projetos\Mental Surface` foi substituído por referência relativa à raiz nos arquivos abaixo. `viz/data/`, `rascunhos/` e `_arquivo_auditoria/` não foram alterados.
- Documentos afetados:
  - [instruçõesDeUso.md](instruçõesDeUso.md) (linhas 5, 27, 135, 167, 204)
  - [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>) (seção 7, dois comandos `cd`)
  - [Dicionário_de_exclusão_para_detecção_de_pares_genuínos.md](Dicionário_de_exclusão_para_detecção_de_pares_genuínos.md)
  - [LeituraDeDocumentosParaConstruçãoDoProjeto.md](LeituraDeDocumentosParaConstruçãoDoProjeto.md)
  - [MentalSurfaceeRecuperabilidadeDeConversas.md](MentalSurfaceeRecuperabilidadeDeConversas.md)
  - [DIVERGENCIAS.md](DIVERGENCIAS.md) (DIV-005 resolvida)
  - [INDEX.md](INDEX.md)
- Divergências identificadas: DIV-005, estado resolvida em 2026-11-25

## 2026-11-25 — Conferência de 221 e 222 em brain_with_others

- Agente responsável: Cursor
- Fonte: [limpeza_2026-11-19.md](limpeza_2026-11-19.md) e o mapa `corpus/renomeacao_chatgpt.csv`, somente leitura
- Tipo: governança
- Descrição: o arquivo fora das 221 linhas do mapa não tem data nem uuid8 no nome. Tamanho 198 bytes, modificação 2026-05-09 11:49:51, sem frontmatter, status `legado` no índice. Nenhuma ação corretiva. Detalhe em DIV-006.
- Dados afetados: nenhum arquivo de `corpus/` foi modificado
- Divergências identificadas: DIV-006, estado aberta

## 2026-11-25 — Camada de governança

- Agente responsável: Cursor
- Fonte: ADR-001 proposto por Túlio nesta sessão
- Tipo: governança
- Descrição: criação de `AGENTS.md` e de `docs/` README, INDEX, CHANGELOG, DIVERGENCIAS e ADR-001. Nenhum arquivo de `corpus/`, `exports/` ou `viz/data/` foi lido por dentro nem alterado. Contagens de `.md` saíram de listagem de nomes no primeiro nível.
- Documentos afetados: [../AGENTS.md](../AGENTS.md), [README.md](README.md), [INDEX.md](INDEX.md), [CHANGELOG.md](CHANGELOG.md), [DIVERGENCIAS.md](DIVERGENCIAS.md), [adr/ADR-001-governanca-documental.md](adr/ADR-001-governanca-documental.md), [../.gitignore](../.gitignore), [../README.md](../README.md)
- Divergências identificadas: DIV-001 a DIV-006

## 2026-11-19 — Ingestão ChatGPT e arquivamento de corpus

- Agente responsável: não identificado nesta entrada
- Fonte: [limpeza_2026-11-19.md](limpeza_2026-11-19.md)
- Tipo: ingestão
- Descrição: `ingerir_export.py chatgpt --gravar` migrou 221 arquivos de `corpus/brain_with_others` para o nome `AAAA-MM-DD_uuid8_slug.md`, com corpo legado preservado byte a byte. Cópias dos legados em `corpus/brain_with_others/_historico/*__legado.md`. Mapas em `corpus/renomeacao_chatgpt.csv` e `corpus/indice_chatgpt.csv`. Itens de corpus movidos para `corpus/_arquivo_auditoria/2026-11-19/`: `brain_with_others_chunked/` (222 `.md`), `psi_connections/` (549 `.md`), `psi_connections_consolidado.md`, e em `brain_with_claude/` os scripts `identificar_colisoes.py` e `inspecionar_ignorados.py` com `colisoes.txt` e `ignorados.txt`.
- Contagem posterior, 2026-11-25: 222 `.md` no primeiro nível de `brain_with_others` e 221 em `_historico/`. A diferença de um arquivo em relação aos 221 da limpeza não foi investigada. Ver DIV-006.
- Divergências identificadas: DIV-006

## 2026-11-19 — Ambiente de referência do modelo

- Agente responsável: não identificado nesta entrada
- Fonte: tabela "Ambiente que afeta os números" em [../README.md](../README.md)
- Tipo: modelo
- Descrição: ambiente em que `gerar_corpus.py` reproduz bit a bit `nodes.json`, `edges.json` e `embeddings.npy` de `brain_with_claude` e `psi_connections`. Python 3.12.8, numpy 2.4.4, scikit-learn 1.8.0, torch 2.11.0, sentence-transformers 5.4.0, umap-learn 0.5.12. Modelo `sentence-transformers/all-MiniLM-L6-v2`, revisão `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`, SHA-256 de `model.safetensors` `53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db`. UMAP `random_state=42`, `n_components=3`, `n_neighbors=10`, `min_dist=0.1`.
- Divergências identificadas: nenhuma nesta entrada

---

## Modelo para entradas futuras

```
## AAAA-MM-DD — Título curto

- Agente responsável:
- Fonte:
- Tipo: ingestão | regeneração | parâmetro | modelo | governança
- Descrição:
- Dados afetados:
- Documentos afetados:
- Divergências identificadas:
```
