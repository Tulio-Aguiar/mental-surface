# Índice — Mental Surface

Mapa de código, dados e documentos de projeto em 2026-11-25. Caminhos relativos à raiz do repositório. Contagens de `.md` são do primeiro nível da pasta, obtidas por listagem nesta data. Nenhuma linha descreve o conteúdo de um documento do corpus.

## Código

| Caminho | Função |
|---|---|
| [pipeline/comum.py](../pipeline/comum.py) | Raiz, corpos, frontmatter, cosseno |
| [pipeline/ingerir_export.py](../pipeline/ingerir_export.py) | Export Claude ou ChatGPT para `corpus/<corpo>`, identidade por uuid. Sem `--gravar`, simula |
| [pipeline/gerar_corpus.py](../pipeline/gerar_corpus.py) | Corpo para `viz/data/<corpo>/{nodes,edges}.json`, `embeddings.npy`, `embeddings_cache.npz` |
| [pipeline/identificar_pares.py](../pipeline/identificar_pares.py) | Pares de `psi_connections` para `viz/data/psi_connections/pares.json` |
| [pipeline/indexar_busca.py](../pipeline/indexar_busca.py) | Reconstrói `viz/data/busca.sqlite` (SQLite FTS5) a partir das três pastas de origem |
| [pipeline/buscar.py](../pipeline/buscar.py) | Consulta textual nesse banco |
| [pipeline/servir.py](../pipeline/servir.py) | Serve `viz/` em `127.0.0.1` e `GET /api/buscar` |
| [pipeline/gerar_renomeacoes.py](../pipeline/gerar_renomeacoes.py) | `corpus/renomeacao_*.csv` para `viz/data/renomeacoes.json` |
| [pipeline/requirements.txt](../pipeline/requirements.txt) | Trava `umap-learn==0.5.12`. O restante do ambiente de referência está no README |
| [pipeline/tests_busca/](../pipeline/tests_busca/) | Testes da busca, com fixtures sintéticas. Não faz parte do corpus |
| [viz/index.html](../viz/index.html) | Página do mapa |
| [viz/js/main.js](../viz/js/main.js) | Cena Three.js |
| [viz/js/busca.js](../viz/js/busca.js) | Caixa de busca textual |
| [viz/js/hand/](../viz/js/hand/) | Controle por mãos (`hand-tracker.js`, `hand-overlay.js`, `main-hand-patch.js`) |
| [viz/css/style.css](../viz/css/style.css) | Estilos do mapa |

## Dados

Fora do Git, salvo indicação. Contagem em 2026-11-25.

| Caminho | Papel | Contagem ou artefato |
|---|---|---|
| `corpus/personal_brain/` | Fonte, pensamento solitário | 64 `.md` |
| `corpus/brain_with_claude/` | Fonte, diálogo com Claude | 759 `.md` |
| `corpus/brain_with_others/` | Fonte, diálogo com outras IAs | 222 `.md` no primeiro nível; 221 em `_historico/` |
| `corpus/indice_claude.csv`, `corpus/indice_chatgpt.csv` | Índice escrito pela ingestão | gerado |
| `corpus/renomeacao_claude.csv`, `corpus/renomeacao_chatgpt.csv` | Mapa de nomes da migração | gerado |
| `corpus/_arquivo_auditoria/2026-11-19/` | Cópias retiradas do lugar na limpeza | ver [docs/limpeza_2026-11-19.md](limpeza_2026-11-19.md) |
| `exports/` | JSON bruto de export, antes da ingestão | não versionado |
| `viz/data/<corpo>/` | `nodes.json`, `edges.json`, `embeddings.npy`, `embeddings_cache.npz` | um diretório por corpo, inclusive `psi_connections` |
| `viz/data/psi_connections/pares.json` | Pares curados | gerado por `identificar_pares.py` |
| `viz/data/busca.sqlite` | Busca textual do mapa | gerado por `indexar_busca.py` |
| `viz/data/renomeacoes.json` | Nomes antigos para a cor salva no navegador | gerado |
| `pipeline/seeds_config.json` | Seeds do identificador de pares | fora do Git; existe `.bak` ao lado |
| `rascunhos/` | Material de trabalho, fora do Git | — |
| `_arquivo_auditoria/2026-11-19/` | Código e docs arquivados na limpeza, fora do Git | — |

`psi_connections` não tem pasta de fonte. A superfície lê a união das três pastas de origem.

## Documentos de projeto

| Caminho | Papel | Data do arquivo ou do registro |
|---|---|---|
| [README.md](../README.md) | Uso do pipeline e ambiente de referência | alinhado ao commit de 2026-11-19; o servidor descrito ali diverge de `servir.py`, ver DIV-004 |
| [AUDITORIA.md](../AUDITORIA.md) | Auditoria somente leitura de 2026-11-19 | anterior à limpeza do mesmo dia |
| [docs/limpeza_2026-11-19.md](limpeza_2026-11-19.md) | O que foi movido e a ingestão ChatGPT desse dia | 2026-11-19, versionado |
| [docs/instruçõesDeUso.md](instruçõesDeUso.md) | Guia de instalação até o mapa | 2026-11-20; caminhos relativos à raiz desde 2026-11-25, DIV-005 |
| [docs/hand-controls.md](hand-controls.md) | Controle por mãos | — |
| [docs/Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>) | Relatório técnico, versão 1.0 | 2026-04-11; diverge do estado atual, ver DIV-001 a DIV-003 |
| [docs/LeituraDeDocumentosParaConstruçãoDoProjeto.md](LeituraDeDocumentosParaConstruçãoDoProjeto.md) | Transcrição de construção | — |
| [docs/MentalSurfaceeRecuperabilidadeDeConversas.md](MentalSurfaceeRecuperabilidadeDeConversas.md) | Transcrição sobre recuperabilidade | — |
| [docs/Dicionário_de_exclusão_para_detecção_de_pares_genuínos.md](Dicionário_de_exclusão_para_detecção_de_pares_genuínos.md) | Transcrição; as regex vigentes estão em `identificar_pares.py` | — |
| `.cursor/skills/escrutinio-mental/` | Skill de escrutínio: `SKILL.md`, `RETOMAR.md`, `references/PARAMETROS.md`, `references/PROGRESSO.md` | fora do Git |

## Governança

| Caminho | Papel |
|---|---|
| [AGENTS.md](../AGENTS.md) | Regras para agentes |
| [docs/README.md](README.md) | Esta camada |
| [docs/INDEX.md](INDEX.md) | Este mapa |
| [docs/CHANGELOG.md](CHANGELOG.md) | Eventos de dados |
| [docs/DIVERGENCIAS.md](DIVERGENCIAS.md) | Conflitos abertos e resolvidos |
| [docs/adr/ADR-001-governanca-documental.md](adr/ADR-001-governanca-documental.md) | ADR da camada, status proposto |
| [docs/adr/ADR-002-busca-conversas-pontuais.md](adr/ADR-002-busca-conversas-pontuais.md) | ADR da busca de conversas e trechos, status proposto |
| [docs/diretriz-v2.0.md](diretriz-v2.0.md) | Cópia literal da Diretriz de Projeto v2.0, fonte citável das divergências |

## Fora do repositório

| Caminho | Papel |
|---|---|
| `../claude-memory-2026-11-23/` | Memória pessoal, governança própria. Leitura só com autorização de Túlio |
| `../Mental Surface_backups_2026-11-19/` | Backups citados em [limpeza_2026-11-19.md](limpeza_2026-11-19.md). Não conferido nesta indexação |
