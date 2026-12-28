# Changelog de dados — Mental Surface

Eventos que o Git não cobre: ingestão, regeneração de `viz/data`, mudança de parâmetro e mudança de modelo. Commits de código ficam no Git.

As entradas anteriores a 2026-11-25 foram reconstituídas a partir de documentos já existentes. Onde o documento não registra um fato, a entrada não o inventa. Histórico anterior a 2026-11-19 não foi reconstruído: o relatório de 11/04/2026 descreve um estado, e esse estado está confrontado em [DIVERGENCIAS.md](DIVERGENCIAS.md).

---

## 2026-12-28 22:36 — Primeira geração de viz/data/explorar (ADR-003)

- Agente responsável: Claude (implementação, geração e testes); Túlio aprovou o ADR-003 e o mockup nesta sessão
- Fonte: saídas de `pipeline/gerar_explorar.py` e dos testes em `pipeline/tests_explorar/`
- Tipo: geração de dados derivados e passo novo na pipeline
- Descrição: novos `pipeline/segmentacao.py` (regra de segmentação, versão 1), `pipeline/gerar_explorar.py`, página `viz/explorar.html` e botão Explorar no painel. Bibliotecas em `viz/vendor/`: marked 18.4.4, DOMPurify 3.5.2, highlight.js 11.13.0, obtidas do npm. Geração a partir de `exports/claude-2026-11-29.json` e do backup do ChatGPT de dezembro: 64 documentos do Personal Brain, 1.015 do Claude e 1.096 do ChatGPT. 221 mensagens sem texto no export de 29/11 foram preenchidas a partir de `claude-2026-09-09.json`. Uma lista com linhas em branco entre os itens conta como um parágrafo
- Dados afetados: criada a pasta `viz/data/explorar/` (na worktree em que a geração rodou). `corpus/` e `exports/` só foram lidos
- Documentos afetados: [CHANGELOG.md](CHANGELOG.md), [adr/ADR-003-pagina-explorar.md](adr/ADR-003-pagina-explorar.md), [../README.md](../README.md)
- Pendente: copiar o passo novo para `docs/instruçõesDeUso.md`; gerar os dados no checkout principal depois de integrar o código

## 2026-11-30 15:01 — Raiz do repositório movida de Mental Surface para Mentalist

- Agente responsável: Claude (plano, conferências e relatório); Túlio executou os comandos no Git Bash
- Fonte: pedido de Túlio nesta sessão (opção B: `Mentalist` como raiz, `Mental Surface/` como subpasta); saídas dos comandos coladas por Túlio
- Tipo: mudança de estrutura do repositório
- Descrição: até esta data a raiz do repositório era `Mental Surface/`, e o remoto `git@github.com:Tulio-Aguiar/mental-surface.git` tinha `docs/`, `pipeline/` e `viz/` na raiz. O `.git` foi movido para `Mentalist/`, que passa a ser a raiz, com `Mental Surface/` como subpasta. Sequência: backup do `.git` em `../mental-surface-git-backup` (fora do repositório); commit `dd4ecdf` com as modificações pendentes (8 arquivos, 447 inserções, 88 remoções); `mv "Mental Surface/.git" .git`; `git add -A`; commit `d13ae30` (42 arquivos, 382 inserções, tudo registrado como renomeação a 100%, exceto `.gitignore` a 94%; três arquivos novos: `.prettierignore`, `docs/adr/ADR-002-busca-conversas-pontuais.md` e `viz/css/_LogCss.md`); push de `f897a6d` para `d13ae30` em `main`, sem `--force`. O histórico anterior permanece consultável com `git log --follow`. Fora do versionamento: `venv/` e `corpus/` (regras já existentes), `backups/`, `tmp_conferencia/` e `tmp_teste/` (regras acrescentadas a `Mental Surface/.gitignore`) e `claude-memory-2026-11-23/` (`.git/info/exclude`, regra local, não versionada). `viz/data/` segue sem versionamento (`git ls-files viz/data` vazio, nenhum caminho dessa pasta no commit)
- Dados afetados: nenhum. `corpus/`, `viz/data/` e `backups/` não foram alterados
- Documentos afetados: [CHANGELOG.md](CHANGELOG.md), que passa de `docs/CHANGELOG.md` para `Mental Surface/docs/CHANGELOG.md` na raiz do repositório
- Divergências identificadas: (1) o remoto continua com o nome `mental-surface`, embora a raiz agora seja `Mentalist`; renomear no GitHub é opcional e exige `git remote set-url origin` depois. (2) Caminhos citados em documentos e comandos como `docs/...` ou `pipeline/...` continuam válidos a partir de `Mental Surface/`, mas na raiz do repositório passam a ter o prefixo `Mental Surface/`; não foram revisados nesta entrega. (3) Confirmar no GitHub que o repositório é privado,

## 2026-11-30 14:46 — Cabeçalho Cache-Control nos arquivos estáticos do servidor local

- Agente responsável: Claude (diagnóstico em modo leitura e proposta do diff); Túlio aplicou a edição em `pipeline/servir.py` e executou os comandos de verificação
- Fonte: pedido de Túlio nesta sessão; saídas do curl, do Console do navegador e do terminal do servidor coladas por Túlio; `viz/data/psi_connections/` conferido em modo leitura
- Tipo: mudança de código (servidor local)
- Descrição: depois da regeneração de 2026-11-29 22:29, o PsiConnections abria em branco no painel de navegador do Cursor, com o contador em nós 1045 e arestas 295244. O `nodes.json` anterior (1045 nós) ficou guardado no cache HTTP do painel, e o `edges.json` novo (295.244 arestas, extremidades até o índice 1300) foi baixado. O `buildScene` falhava em `main.js:410` (`Cannot read properties of undefined (reading 'push')`) por aresta apontando para nó inexistente. Causa: `pipeline/servir.py` enviava `Cache-Control: no-store` só em `/api/*`; os arquivos estáticos saíam com `Last-Modified` e sem `Cache-Control`, o que permite ao navegador reutilizar a cópia por heurística. Correção: método `Handler.end_headers` que acrescenta `Cache-Control: no-cache` a toda resposta fora de `/api/`, obrigando a revalidação com `Last-Modified` (304 quando o arquivo não mudou). `viz/js/main.js` (linhas 68-69) permanece como estava. Verificação: `curl -sI` no `nodes.json` do psi mostra `Cache-Control: no-cache` e `Content-Length: 24929859`; validação dos JSON em disco com 1301 nós, 295244 arestas, 0 extremidades fora dos ids, 0 fora de 0..1300 e 0 nós sem x,y,z numéricos; Chrome mostra nós 1301, arestas 295244 e o mapa desenhado. No painel do Cursor, o cache anterior resistiu ao reload e ao "Clear site data"; foi sobrescrito com `fetch(..., {cache: 'reload'})` para `nodes.json` e `edges.json` no Console (1301 e 295244), e depois o mapa abriu.
- Dados afetados: nenhum. Não houve regeneração nem escrita em `corpus/`, `viz/data/` ou `backups/`, e nenhum parâmetro (modelo, UMAP, limiar, k) foi alterado
- Documentos afetados: [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: nenhuma nova. Observação de desempenho: com 295.244 arestas no modo `limiar`, o PsiConnections renderiza devagar, no Chrome e no Cursor. Opções só de desenho (opacidade, filtro de exibição por peso, agrupamento em um único objeto) ficam como proposta, sem decisão nem edição em `viz/js/*`.

## 2026-11-29 22:29 — Regeneração do psi_connections após a ingestão Claude

- Agente responsável: Claude (backup, conferência e relatório); Túlio executou os comandos no PowerShell
- Fonte: pedido de Túlio nesta sessão; saídas dos três comandos coladas por Túlio; arquivos conferidos em modo leitura
- Tipo: regeneração
- Descrição: depois da ingestão de 21:28:14, `psi_connections` foi regenerado com `gerar_corpus.py psi_connections --modo limiar`, `identificar_pares.py` e de novo `gerar_corpus.py psi_connections --modo limiar`, a partir de `pipeline/` com o venv ativo. Modo `limiar` conforme decisão de Túlio; o disco já mostrava esse modo (peso mínimo 0,4500 e 181.178 arestas, igual ao número de pares com cosseno >= 0,45). Resultado: 1301 nós (1015 claude, 222 chatgpt, 64 personal_brain), 262 embeddings recalculados (256 novos e 6 atualizados) e 1039 reaproveitados, 295.244 arestas, 256 curadas. Os 1045 nós anteriores permanecem, com deslocamento médio de 0,19 e máximo de 0,59, e as cores intactas. `pares.json`: 256 pares genuínos, 0 penalizados, 7344 excluídos por título, idêntico ao anterior à rodada; os 512 endpoints são 456 personal_brain e 56 chatgpt, nenhum Claude. Decisão de Túlio: manter o filtro de fonte de `identificar_pares.py` como está, por ora. `brain_with_claude` não foi regenerado: 1015 nós, 0 arestas curadas, tanto antes quanto depois. `corpus/` não foi alterado.
- Dados afetados: `viz/data/psi_connections/` (`nodes.json`, `edges.json`, `embeddings.npy`, `embeddings_cache.npz`, `pares.json`). Backup do estado anterior, com `manifest.sha256`, em `backups/antes_psi_20261129_212350/`
- Documentos afetados: [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: (1) [instruçõesDeUso.md](instruçõesDeUso.md), seção 3, manda `gerar_corpus.py psi_connections` sem `--modo`, o que geraria arestas `knn`; o estado em disco é `limiar`. (2) `pipeline/identificar_pares.py`, linha 184, filtra `source` em `"brain_with_claude"`, mas os nós Claude têm `source = "claude"`; por isso nenhuma conversa Claude entra nos pares. Estado vigente por decisão de Túlio. (3) O `pares.json` guardado no backup de 2026-11-29 (data de modificação 13/09) difere do atual em 12 pares e 243 scores ajustados; a causa não foi verificada. Fichas em DIVERGENCIAS.md a abrir por Túlio ou por agente autorizado.

## 2026-11-29 21:28:14 — Ingestão claude

- Fonte: `exports/claude-2026-11-29.json`
- Tipo: ingestão
- Descrição: contagens por categoria: novos=256, atualizados=6, intactos=732, ausentes_do_export=0, protegidos=21, suspeitos=0, ignorados=589.

## 2026-11-25 — ADR-002: busca de conversas e trechos pontuais

- Agente responsável: Claude
- Fonte: pedido de Túlio nesta sessão; estado da busca conferido em modo leitura (esquema e contagens de `viz/data/busca.sqlite`, sem leitura de trechos)
- Tipo: governança
- Descrição: criado o [ADR-002](adr/ADR-002-busca-conversas-pontuais.md), status proposto, com as opções FTS5 puro, FTS5 com vetorial e LanceDB, o plano de 30 consultas, o local dos bancos em `indice/` e as regras de escrita para o `AGENTS.md`. Nenhum código, banco ou parâmetro mudou.
- Documentos afetados: [adr/ADR-002-busca-conversas-pontuais.md](adr/ADR-002-busca-conversas-pontuais.md), [INDEX.md](INDEX.md), [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: nenhuma nova

## 2026-11-25 — Literalidade da cópia da Diretriz v2.0

- Agente responsável: Cursor
- Fonte: pedido de Túlio nesta sessão; SHA-256 conferido depois da edição
- Tipo: governança
- Descrição: os sete separadores de [diretriz-v2.0.md](diretriz-v2.0.md) (linhas 8, 20, 32, 47, 62, 73 e 83) voltaram de `---` para `-----`. Nenhuma outra linha desse arquivo foi alterada. Causa provável: formatação automática ao salvar. `.prettierignore` na raiz passa a excluir `docs/diretriz-v2.0.md`. O hash conferido é `48e24fa68944befc6761b91502570c9f5339f5c67032fe6720fa80d81e18c9f5`.
- Documentos afetados: [diretriz-v2.0.md](diretriz-v2.0.md), [../.prettierignore](../.prettierignore), [CHANGELOG.md](CHANGELOG.md)
- Divergências identificadas: nenhuma nova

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
