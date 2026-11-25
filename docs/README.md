# Governança documental — Mental Surface

Camada em Markdown para agentes e para o histórico que o Git não cobre. O código e o modo de rodar o pipeline continuam no [README.md](../README.md) da raiz. As regras de conduta estão em [AGENTS.md](../AGENTS.md).

Esta camada adapta o padrão Aruanda Memory (regras, índice, histórico, conflitos) à doutrina do Mental Surface: a fonte em `corpus/` permanece intocável, os corpos ficam separados por origem, e o índice não descreve documentos do corpus. A decisão está em [adr/ADR-001-governanca-documental.md](adr/ADR-001-governanca-documental.md), status proposto.

## Arquivos

| Arquivo | Função |
|---|---|
| [../AGENTS.md](../AGENTS.md) | Ponto de entrada único para agentes |
| [INDEX.md](INDEX.md) | Mapa de código, dados e documentos de projeto |
| [CHANGELOG.md](CHANGELOG.md) | Eventos de dados: ingestão, regeneração, parâmetro, modelo |
| [DIVERGENCIAS.md](DIVERGENCIAS.md) | Conflitos entre fontes e entre documentação e disco |
| [adr/ADR-001-governanca-documental.md](adr/ADR-001-governanca-documental.md) | Decisão que criou esta camada |

`PROGRESSO.md`, `RETOMAR.md` e `PARAMETROS.md` continuam na skill `.cursor/skills/escrutinio-mental/`. Eles acompanham o escrutínio. Não substituem o CHANGELOG.

## O que fica de fora

A memória pessoal é pasta irmã, `../claude-memory-2026-11-23/`, com governança própria. Este repositório a referencia por caminho relativo e não a copia para `corpus/` nem para o Git.

A busca por conversas pontuais continua no plano de evolução: SQLite por corpo com FTS5, quando existir, passa a ser o índice do corpus. Até lá, `pipeline/indexar_busca.py` produz `viz/data/busca.sqlite` para a busca do mapa. Este INDEX não tenta ocupar esse lugar.

## Atualização

- Evento de dados: nova entrada no topo de [CHANGELOG.md](CHANGELOG.md), no mesmo ato da ingestão, regeneração ou mudança de parâmetro ou de modelo.
- Documento novo de projeto, script novo ou pasta nova de dados: linha em [INDEX.md](INDEX.md), sem descrever conteúdo de `corpus/`.
- Conflito que a leitura não resolve: ficha nova em [DIVERGENCIAS.md](DIVERGENCIAS.md), estado `aberta`, sem escolher lado.
- A memória externa, se for um dia mapeada como superfície, entra por cópia datada num corpo novo, com a pasta de origem intacta, e exige ADR próprio.
