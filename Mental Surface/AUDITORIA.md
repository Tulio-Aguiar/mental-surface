# AUDITORIA — Mental Surface

Data: 2026-11-19 · Branch: `auditoria` (commit base `0b40c08 baseline antes da auditoria`) · Modo: somente leitura.
Única escrita no projeto: este arquivo. Nada em `corpus/`, `exports/` ou `viz/data/<corpo>/` foi alterado (`git status` limpo após todos os testes, ver C9).

**Convenção de evidência.** Cada afirmação leva uma marca:
**[V]** = VERIFICADA (comando ou leitura de linha indicada) · **[I]** = INFERIDA (dedução; não há prova direta).
Os comandos estão na tabela C (seção 2.1) e são citados como C1, C2…

---

## 1. Resumo em 10 linhas

1. O núcleo vivo é pequeno: `gerar_corpus.py`, `ingerir_export.py`, `identificar_pares.py`, `seeds_config.json`, `viz/index.html`, `main.js`, `style.css` e os 3 `hand-*.js` (carregados em `index.html:162-164`) **[V C2]**.
2. `gerar_corpus.py` roda de ponta a ponta numa cópia temporária com 12 arquivos (12 nós, 60 arestas) **[V C9]**; `ingerir_export.py` em simulação contra o export real reporta 759 "igual", 0 novo/migrar/atualizar **[V C8]**: o corpus do Claude está em sincronia com `exports/claude-2026-09-09.json`.
3. Cinco scripts do pipeline são histórico, não ferramenta: `converter_brain_with_others.py`, `chunkar_conversas.py`, `consolidar_corpus.py`, `injetar_source.py`, `snapshot_codigo.py` (seção 2, linhas P4-P8).
4. `converter_brain_with_others.py` (349 linhas) não tem entrada (0 `.json` em `corpus/brain_with_others`) e não produziu os 222 `.md` atuais (nenhum tem `source:` no frontmatter, e o script sempre o escreve) **[V C7, C11]**.
5. `chunkar_conversas.py` nunca grava nada: o `__main__` processa um arquivo fixo (`*68dcfe15*`) e descarta o resultado. `corpus/brain_with_others_chunked` tem 222 arquivos e **0** com a marca `quebra-tematica`; nenhum código lê essa pasta **[V C2, C6]**.
6. **Achado mais grave (privacidade):** `rascunhos/` está versionado no commit base: `conversations.json` (110 MB), `memories.json`, `users.json`, 19 `projects/*.json` e um `.zip` de 31 MB. O `.git` pesa 68 MB. Não há remote (`git remote -v` vazio), então nada vazou, mas um `git push` futuro publicaria tudo **[V C1]**.
7. `colisoes.txt` e `ignorados.txt` da raiz contêm só mensagens `can't open file` (resíduo de rodar o script na pasta errada) **[V C10]**.
8. `viz/data/<corpo>/` (incluindo o `pares.json` curado) e `corpus/` estão no `.gitignore`: dados insubstituíveis sem nenhuma versão. Os scripts de `corpus/brain_with_claude/` também não estão versionados **[V C1]**.
9. Código morto real é pouco e concentrado: `Converter_json_para_md.py` (≈110 de 125 linhas inalcançáveis ou sem chamador), `dataPath` e `wheelTimeout` no `main.js`, 4 seletores + 1 keyframe no CSS, `DEFAULT_SEEDS` e o import `os` em `identificar_pares.py` **[V C3-C5]**. Há ≈120 linhas de lógica duplicada entre scripts (seção 4).
10. Proposta: `pipeline/comum.py` (≈60 linhas) + mover JS/CSS para `viz/js` e `viz/css` (3 caminhos no `index.html`, nenhum no pipeline) + `.gitignore` ampliado. Estimativa líquida: −1.000 linhas de código ativo/histórico removidas do caminho de execução, sem apagar nada (tudo vai para `_arquivo_auditoria/`).

---

## 2. Inventário e classificação

### 2.1 Comandos de evidência

| Id | Comando / método |
|---|---|
| C1 | `git ls-files`; `git status --ignored --short`; `git remote -v` (vazio); `git count-objects -vH`; `du -sh .git` (68M); `cat .gitignore` |
| C2 | `grep -rIl --exclude-dir={venv,.git,corpus,exports,__pycache__,projects} -E "<nome>" .` (nas extensões py/js/html/css/md/json/txt). Ruído conhecido: `rascunhos/conversations.json` e `viz/data/*/nodes.json` aparecem em quase toda busca porque contêm o *texto* das conversas; foram descartados como referência |
| C3 | `vulture <arquivo>` (v2.16) por arquivo (rodando em conjunto, um módulo "usa" o nome do outro e esconde achados) |
| C4 | `ruff check --isolated --select F,E9,ARG,B,PLW,SIM` (v0.17.5) e `npx eslint@9` com config temporária (`no-unused-vars`, `no-undef`, `no-unreachable`), `sourceType` script e module |
| C5 | Script temporário `css_audit.py`: seletores de `style.css` × classes/ids em `index.html` e nos 4 JS |
| C6 | `cmp` arquivo a arquivo `corpus/brain_with_others` × `brain_with_others_chunked` (0 idênticos) + `grep -l 'quebra-tematica'` (0) |
| C7 | `find corpus/brain_with_others -name '*.json' \| wc -l` → 0 |
| C8 | `cd pipeline; PYTHONDONTWRITEBYTECODE=1 python ingerir_export.py ../exports/claude-2026-09-09.json` (sem `--gravar`) |
| C9 | Cópia de `pipeline/*.py` + 12 `.md` de `personal_brain` para o scratchpad; `HF_HUB_OFFLINE=1 pipeline/venv/Scripts/python gerar_corpus.py personal_brain` → 12 nós, 60 arestas. `git status` limpo depois |
| C10 | Leitura direta com número de linha (Read) e `head`/`wc -l`/`stat` |
| C11 | `grep -L -m1 '^source:' corpus/<corpo>/*.md`: personal_brain 0 de 64 sem source; brain_with_claude 0 de 759; **brain_with_others 222 de 222 sem source** |
| C12 | venv temporário fora do projeto (`scratchpad/audit_venv`, vulture+ruff; eslint via `npx`). Rede só para instalar essas ferramentas |

### 2.2 Tabela de arquivos

Legenda de classes: ATIVO · COMPARTILHÁVEL (lógica duplicada) · OBSOLETO · GERADO · RESÍDUO · DOCUMENTAÇÃO.
Ação: manter / mover para `_arquivo_auditoria/` / consolidar / remover (nenhuma "remover" é proposta: a regra é nunca apagar). Datas AAAA-MM-DD.

**Raiz**

| # | Arquivo | Linhas | Modif. | Referenciado por | Classe | Ação | Risco | Evidência |
|---|---|---|---|---|---|---|---|---|
| R1 | `.gitignore` | 7 | 2026-11-19 | git | config | manter e ampliar (seção 6) | baixo | C1 |
| R2 | `colisoes.txt` | 1 | 2026-09-13 | ninguém | RESÍDUO | mover | baixo | Conteúdo: `python.exe: can't open file '...\Mental Surface\identificar_colisoes.py'` [V C10]. O script real está em `corpus/brain_with_claude/` |
| R3 | `ignorados.txt` | 1 | 2026-09-09 | ninguém | RESÍDUO | mover | baixo | Idem, para `inspecionar_ignorados.py` [V C10] |
| R4 | `snapshot_codigo_20260510_1024.md` | 2.719 | 2026-05-10 | gerado por `snapshot_codigo.py:21`; citado em docs | GERADO | mover | baixo | 8 seções (5 .py + index/css/js) [V C10]. Antes do commit base, é o único registro dessas versões [I] — por isso mover, não apagar |
| R5 | `snapshot_codigo_20260602_2001.md` | 2.993 | 2026-06-02 | idem | GERADO | mover | baixo | idem |
| R6 | `OrientacaodeUsoRetomar.md` | 22 | 2026-05-10 | nenhum | DOCUMENTAÇÃO (quase duplicata) | mover | baixo | `diff` contra `.cursor/.../RETOMAR.md`: só 2 linhas diferentes (`## prompt abaixo:`) [V] |
| R7 | `Dicionário_de_exclusão_para_detecção_de_pares_genuínos.md` | 1.398 | 2026-05-10 | citado por 2 docs de ArquivosMd… | DOCUMENTAÇÃO (transcrição de chat, não dicionário) | mover (ou manter se for usado como contexto em novas conversas) | baixo | `head`: começa com "Projeto Mental Surface / Claude terminou a resposta" [V C10]. As regex reais estão em `identificar_pares.py:53-80` |

**pipeline/**

| # | Arquivo | Linhas | Modif. | Referenciado por | Classe | Ação | Risco | Evidência |
|---|---|---|---|---|---|---|---|---|
| P1 | `gerar_corpus.py` | 259 | 2026-05-10 | `identificar_pares.py:37`, `ingerir_export.py:249` (mensagem), docs | ATIVO | manter; usar `comum.py` | médio (gera dados reais) | Executa em cópia temporária [V C9]. Lê as 3 pastas p/ `psi_connections` (`:21-26`) [V C10] |
| P2 | `ingerir_export.py` | 251 | 2026-11-09 | importa `Converter_json_para_md`; escreve `indice_claude.csv`, `renomeacao_claude.csv` | ATIVO | manter; usar `comum.py` | médio (`--gravar` escreve corpus e nodes.json) | Simulação OK, 759 "igual" [V C8]. Único código com identidade por uuid |
| P3 | `Converter_json_para_md.py` | 125 | 2026-11-09 | `ingerir_export.py:29` (só `extrair_texto`, `TAMANHO_MINIMO`), `snapshot_codigo.py:11` | COMPARTILHÁVEL | consolidar em `comum.py` | baixo | `:81` `sys.exit(...)` torna `:83-126` inalcançável; `converter_conversa` (`:26-76`) só é chamada dali [V C10]. Úteis: `:8` e `:11-23` (≈14 linhas) |
| P4 | `converter_brain_with_others.py` | 349 | 2026-05-03 | `snapshot_codigo.py:10`; 2 docs | OBSOLETO | mover (ver pergunta Q1) | baixo | Entrada = saída = `corpus/brain_with_others` (`:8-9`) e lá há 0 `.json` [V C7]; seus `.md` sempre têm `source:` (`:229`) e os 222 atuais não têm [V C11] → não foi ele que os gerou. Nomeia por título (`:222`) → mesma colisão que motivou `ingerir_export.py` [V C10]. Lógica ChatGPT/Gemini (`:85-175`) é a única do tipo no projeto |
| P5 | `chunkar_conversas.py` | 158 | 2026-05-10 | `snapshot_codigo.py:7`; `log_modificacoes_chunkar_conversas.md` | OBSOLETO | mover | baixo | `__main__` (`:151-158`) processa só `*68dcfe15*`, ignora o retorno, nunca abre arquivo para escrita; `PASTA_SAIDA` (`:15`) nunca é usada. Comentário diz threshold 0.35 e o valor é 0.55 (`:17-22`) [V C10]. Saída `…_chunked`: 0/222 com marca [V C6] |
| P6 | `consolidar_corpus.py` | 136 | 2026-05-10 | só docs e `.cursor/.../escrutinio_seed.md` | OBSOLETO (processo concluído) | mover | baixo | Lê `corpus/psi_connections` (549 arquivos, defasada: ver C-corpus) e gerou `psi_connections_consolidado.md`, consumido pelo escrutínio que terminou em "[549], lote 19 de 19" (`PROGRESSO.md`) [V C10]. Sem guard `__main__` (executa ao importar) [V] |
| P7 | `injetar_source.py` | 77 | 2026-05-09 | só docs | OBSOLETO (one-shot) | mover | baixo | Todos os `.md` de `personal_brain` (64) e `brain_with_claude` (759) já têm `source:` [V C11]; `ingerir_export.py:101` já grava. Se rodado, **reescreve arquivos do corpus** — remove o risco ao arquivar |
| P8 | `snapshot_codigo.py` | 77 | 2026-05-10 | só docs | OBSOLETO | mover | baixo | Lista só 5 scripts (`:6-12`); omite `ingerir_export`, `consolidar`, `injetar`, `comum`. Git substitui a função [I] |
| P9 | `identificar_pares.py` | 351 | 2026-05-10 | `log_pares.txt`, docs; produz `viz/data/psi_connections/pares.json` lido por `gerar_corpus.py:152-158` | ATIVO | manter; usar `comum.py` | médio | Log de 2026-09-13 mostra execução com `seeds_config.json` (3 op., 6 denso) [V C10] |
| P10 | `seeds_config.json` | 11 | 2026-05-10 | `identificar_pares.py:33` | ATIVO (dados) | manter | alto se renomear arquivos | Prefixos com mojibake (`An+ílise…`) casam com nomes de arquivo com mojibake: 116 em `brain_with_others` e 116 em `psi_connections` [V C10]. **Não renomear arquivos do corpus** sem migrar isto e o `arquivo` dos nodes |
| P11 | `log_conversao.txt` | 768 | 2026-09-09 | ninguém | GERADO | mover | baixo | 1040 conversas, 759 convertidas; saída do `Converter` antigo [V C10] |
| P12 | `log_conversao2.txt` | 768 | 2026-09-13 | ninguém | GERADO | mover | baixo | Difere do anterior em 6 nomes (sufixo `__uuid8` de desambiguação) [V `diff`] |
| P13 | `log_corpus.txt` | 20 | 2026-09-13 | ninguém | GERADO | mover | baixo | Saída de `gerar_corpus.py brain_with_claude` (759 docs) |
| P14 | `log_pares.txt` | 45 | 2026-09-13 | ninguém | GERADO | mover | baixo | Registra os seeds efetivos (útil como prova, não como arquivo vivo) |
| P15 | `log_psi.txt` | 20 | 2026-09-13 | ninguém | GERADO | mover | baixo | `gerar_corpus.py psi_connections`: 1045 docs |
| P16 | `__pycache__/`, `venv/` | — | — | — | GERADO (ignorado) | manter fora do git | — | `.gitignore` os cobre [V C1] |

**viz/**

| # | Arquivo | Linhas | Modif. | Referenciado por | Classe | Ação | Risco | Evidência |
|---|---|---|---|---|---|---|---|---|
| V1 | `viz/index.html` | 166 | 2026-05-09 | ponto de entrada | ATIVO | manter; editar caminhos (seção 5) | médio | `:7` css, `:154` main.js, `:162-164` hand-*.js [V C10] |
| V2 | `viz/data/main.js` | 844 | 2026-05-10 | `index.html:154`; `main-hand-patch.js` usa 10 globais dele | ATIVO | manter; enxugar (seção 3) | médio | eslint `no-undef` no patch: `resizingPanel, raycaster, camera, nodesMesh, hoveredNode, openPanel, closePanel, panelOpen, targetSpherical, mouse` [V C4] |
| V3 | `viz/data/style.css` | 715 | 2026-05-10 | `index.html:7` | ATIVO | manter; podar seletores | baixo | C5 |
| V4 | `viz/data/hand-tracker.js` | 194 | 2026-05-08 | `index.html:162` | ATIVO | manter | baixo | eslint sem avisos próprios [V C4] |
| V5 | `viz/data/hand-overlay.js` | 183 | 2026-05-08 | `index.html:163` | ATIVO | manter | baixo | idem |
| V6 | `viz/data/main-hand-patch.js` | 113 | 2026-05-08 | `index.html:164`; `hand-controls.md` | ATIVO | manter | baixo | O comentário `:2` ("Adicionar ao FINAL do main.js") está desatualizado: é carregado como arquivo separado [V C10] |

**Fora do inventário A, tratados em E (dentro de `corpus/`; hoje intocados)**

| # | Item | Tamanho | Modif. | Referenciado por | Classe | Ação | Risco | Evidência |
|---|---|---|---|---|---|---|---|---|
| K1 | `corpus/brain_with_others_chunked/` | 222 `.md`, 3,8 MB | 2026-05-10 | ninguém (nenhum script nem JS lê) | OBSOLETO / RESÍDUO | mover (exige autorização: regra 1) | baixo | 0 matches de leitura em código [V C2]; 0 marcas de quebra [V C6] |
| K2 | `corpus/psi_connections/` | 549 `.md`, 12 MB | 2026-05-09 | só `consolidar_corpus.py:14` | OBSOLETO (cópia defasada) | mover (idem) | baixo | `gerar_corpus.py:21-26` lê as 3 pastas de origem (1045 docs, `log_psi.txt`). Nomes: 286 coincidem com as fontes, 263 não (mojibake/renomeados) [V C10]. É a "foto" que o escrutínio usou [I] |
| K3 | `corpus/psi_connections_consolidado.md` | 10,5 MB | 2026-05-24 | `.cursor/.../escrutinio_seed.md`, `PROGRESSO.md` | GERADO (entrada de processo concluído) | manter até Q4; depois mover | baixo | Escrutínio encerrado em [549] [V C10] |
| K4 | `corpus/brain_with_claude/identificar_colisoes.py` | 60 | 2026-09-13 | `colisoes.txt` (raiz, só erro) | OBSOLETO | mover | baixo | Lê `conversations.json` do cwd e usa a regra de nome por título, abandonada por `ingerir_export` (uuid). Não versionado (`corpus/` ignorado) [V C1] |
| K5 | `corpus/brain_with_claude/inspecionar_ignorados.py` | 35 | 2026-09-09 | `ignorados.txt` (erro) | OBSOLETO | mover | baixo | Idem. `TAMANHO_MINIMO` copiado (3ª cópia) |
| K6 | `corpus/brain_with_claude/colisoes.txt`, `ignorados.txt` | 27 e 284 | 2026-09 | ninguém | GERADO | mover | baixo | Saídas reais dos dois scripts acima [V C10] |
| K7 | `corpus/indice_claude.csv`, `renomeacao_claude.csv` | 760 linhas cada | 2026-11-09 | `ingerir_export.py:34-35` | GERADO (ativo) | manter | — | Escritos por `escrever_indice`/`gravar` |

**Documentação e rascunhos**

| # | Arquivo | Linhas | Modif. | Referenciado por | Classe | Ação | Risco | Evidência |
|---|---|---|---|---|---|---|---|---|
| D1 | `ArquivosMdOrientacaoDoProjeto/hand-controls.md` | 151 | 2026-05-08 | — | DOCUMENTAÇÃO | manter | baixo | Instruções batem com `index.html:162-164` |
| D2 | `…/instruçõesDeUso.md` | 147 | 2026-09-30 | — | DOCUMENTAÇÃO desatualizada | manter e reescrever (o README que falta) | baixo | Árvore descreve só `personal_brain` e "instrucoes.md" [V C10] |
| D3 | `…/Relatório de Construção Mental Surface.md` | 262 | 2026-04-11 | — | DOCUMENTAÇÃO histórica | manter | baixo | "Versão 1.0 — Personal Brain" |
| D4 | `…/DocumentoParaEfeitosGraficos.md` | 1.676 | 2026-05-08 | — | DOCUMENTAÇÃO (despejo de código + conversa) | mover | baixo | Começa com `## Main.js` + código [V C10] |
| D5 | `…/copiaArquivosCompletos.md` | 1.965 | 2026-05-03 | — | OBSOLETO (cópia de código) | mover | baixo | Começa com `index.html` de "Personal Brain"; duplicata inferior dos snapshots |
| D6 | `…/LeituraDeDocumentosParaConstruçãoDoProjeto.md` | 1.528 | 2026-05-27 | — | DOCUMENTAÇÃO (transcrição) | mover (ou manter p/ contexto, Q5) | baixo | `head` [V] |
| D7 | `…/MentalSurfaceeRecuperabilidadeDeConversas.md` | 1.193 | 2026-05-09 | — | DOCUMENTAÇÃO (transcrição/ensaio) | idem | baixo | `head` [V] |
| D8 | `…/log_modificacoes_chunkar_conversas.md` | 144 | 2026-05-10 | — | DOCUMENTAÇÃO de script obsoleto | mover junto com P5 | baixo | — |
| D9 | `…/ResumoIntegralMentalSurface.md` | **0 bytes** | 2026-04-21 | — | RESÍDUO | mover | baixo | `wc -c` = 0 [V] |
| D10 | `.cursor/skills/escrutinio-mental/SKILL (8).md` | 142 | 2026-05-10 | `/escrutinio-mental` | ATIVO-dormente | manter (renomear fica para a limpeza) | baixo | Nome com " (8)" = cópia baixada [I]; frontmatter `name: escrutinio-mental` [V] |
| D11 | `.cursor/.../references/PARAMETROS.md` | 95 | 2026-05-10 | skill | ATIVO-dormente | manter | baixo | Critérios do escrutínio |
| D12 | `.cursor/.../references/PROGRESSO.md` | 71 | 2026-05-10 | skill | **DADOS** (único resultado da classificação dos 549 docs) | manter | alto se perdido | "Último documento processado: [549]" [V C10] |
| D13 | `.cursor/.../RETOMAR.md` | 20 | 2026-05-10 | skill | DOCUMENTAÇÃO | manter | baixo | Duplicada por R6 |
| D14 | `.cursor/.../escrutinio_seed.md` | 3.778 | 2026-05-10 | — | GERADO (log da sessão do Cursor) | mover | baixo | Contém o prompt "/escrutinio-mental … lote" e as respostas [V C10] |
| X1 | `rascunhos/conversations.json` | 1 linha, 110 MB | 1980-01-01 (extraído de zip) | `inspecionar*.py` (cwd) | GERADO (export Claude de 2026-06-29, 740 conversas) | **tirar do git** + mover para `exports/` (ignorado) | **alto (privacidade)** | `output.txt:2-3`: "total: 740"; versionado [V C1]. O export atual tem 1040 [V C8]. Se há conversas só aqui, ver Q3 |
| X2 | `rascunhos/memories.json`, `users.json` | 130 KB, 148 B | 1980-01-01 | — | GERADO (dados pessoais) | idem | alto | Versionados [V C1] |
| X3 | `rascunhos/projects/*.json` (19) | ≈20 MB | 1980-01-01 | — | GERADO (dados pessoais) | idem | alto | idem |
| X4 | `rascunhos/data-6a516cff-…-batch-0000.zip` | 31 MB | 2026-06-29 | — | GERADO (zip do mesmo export: 22 entradas, `users.json`, `projects/…`) | idem | alto | `zipfile.namelist()` [V] |
| X5 | `rascunhos/inspecionar.py` (32), `inspecionar_ignorados.py` (34), `inspecionar_zero.py` (28) | 94 | 2026-06-29 | — | OBSOLETO (diagnóstico pontual) | mover | baixo | Leem `conversations.json` do cwd; `inspecionar_ignorados` duplica K5 |
| X6 | `rascunhos/output.txt`, `zero.txt`, `ignorados.txt`, `TítulosParaClaude.md` (0 B) | 12, 6, 158, 0 | 2026-05/06 | — | RESÍDUO/GERADO | mover | baixo | `wc` [V] |

---

## 3. Código morto por arquivo

Ferramentas: vulture, ruff, eslint, `css_audit.py` (C3-C5) + leitura. **Falsos negativos importantes:** vulture e eslint não enxergam código depois de `sys.exit()` nem funções só chamadas de dentro de código inalcançável; eslint em modo `script` não analisa variáveis globais de topo (repeti em modo `module`: mesmo resultado).

### Python

| Arquivo | Achados | Marca |
|---|---|---|
| `Converter_json_para_md.py` | `:83-126` inalcançável (após `sys.exit` em `:81`); `converter_conversa` (`:26-76`), `PASTA_SAIDA` (`:7`) e os imports `os`, `json`, `re`, `sys` (exceto o `sys.exit`) existem só para esse trecho. Vulture/ruff **não** detectam (só `F541` `:122`). Ficam `:8` e `:11-23` | V (leitura) |
| `chunkar_conversas.py` | `import os` (ruff F401, vulture 90%); `PASTA_ENTRADA`/`PASTA_SAIDA` (vulture 60%): nunca lidas; `reconstruir_arquivo`, `agrupar_pares`, `dividir_em_turnos` só rodam via `processar_arquivo`, cujo retorno é descartado em `:156`. Comentário `THRESHOLD` incoerente (`:17-22`) | V C3 |
| `consolidar_corpus.py` | ruff PLW2901 `:37`, F541 `:63`; sem guard `__main__`. `extrair_frontmatter` e `limpar_texto` duplicam `gerar_corpus.py` | V C4 |
| `converter_brain_with_others.py` | ruff F541 `:340,:344`, SIM102 `:67`. Vulture limpo, mas o arquivo inteiro é inalcançável na prática (0 entradas). Ramos Gemini/ChatGPT-single sem nenhum dado de teste no projeto | V C3-C4 / I (ramos) |
| `gerar_corpus.py` | Nada morto. Observações: argv e prints executam no nível do módulo (`:16-35`), impedindo `import`; `gerar_arestas` (`:136-149`) usa laço O(n²) em Python com `cosine_similarity` (`:133`) — 1045 docs ≈ 545 mil chamadas; versão matricial teria ≈4 linhas; PLW2901 `:79` | V C4 / I (desempenho) |
| `identificar_pares.py` | `import os` (`:15`); `DEFAULT_SEEDS` (`:86-99`) usa a numeração `[011]…[539]` do consolidado e só é lida se `seeds_config.json` não existir (`:113`); o `if not indices_bwo:` (`:227-231`) repete o filtro anterior sem `""`; fallbacks `title`/`label` (`:274-275`): os nodes só têm `titulo`; `title.lower()` + `re.IGNORECASE` redundante (`:159-161`); SIM110 `:160`; F541 `:330`; mensagens dizem "chatgpt" mas o filtro inclui claude/personal | V C3-C4, V (leitura) |
| `ingerir_export.py` | Só B007 `:241` (`r` não usado). Limpo | V C4 |
| `injetar_source.py` | F541 `:72`; sem guard; inteiro sem efeito hoje (C11) | V |
| `snapshot_codigo.py` | F541 `:45`; sem guard; lista `ARQUIVOS` defasada | V |
| `corpus/brain_with_claude/*.py`, `rascunhos/*.py` | Sem avisos; `TAMANHO_MINIMO` e `extrair_texto` copiados (3ª e 4ª cópias) | V C3 |

**Falsos positivos prováveis:** `PASTA_ENTRADA/PASTA_SAIDA` em `chunkar` (vulture 60%) são mesmo mortas, mas se o script for reescrito deixam de ser. `seeds_config.json`/`DEFAULT_SEEDS`: se o config for apagado, `DEFAULT_SEEDS` volta a ser usado (I).

### JavaScript (`main.js` e `hand-*.js`)

| Item | Local | Achado | Marca |
|---|---|---|---|
| `dataPath()` | `main.js:20-22` | Nunca chamada (eslint `no-unused-vars`; `grep` só acha a definição) | V C4 |
| `activeBody` | `:18`, `:21`, `:25` | **Nunca reatribuída** (`grep activeBody` = 1 atribuição). `storageKey` (`:24-26`) vira sempre `ms_personal_brain_colors`: a classificação por cor é gravada na mesma chave para os 4 corpos e reaplicada por `arquivo` (`:96-104`). Pode ser acidente útil (cores se propagam para `psi_connections`) ou bug. Comentário `:15-17` desatualizado | V (grep) / I (efeito) |
| `wheelTimeout` | `:199-211` | Escrito e lido só para retornar cedo; não altera o zoom (que já foi aplicado antes do `return`). 6 linhas sem efeito | V (leitura) |
| `synNodes` / `synEdges` | `:135-157` | **Não são mortas**: chamadas em `:86-87` dentro do `catch`. Mas mascaram falhas: se `nodes.json` não carregar (ex.: abrir por `file://`), o usuário vê 64 nós aleatórios "nota N" sem aviso. Candidatas a remover (−23 linhas) trocando por mensagem de erro | V |
| `catch (e)` | `:85` | `e` não usado | V C4 |
| `openBody` | — | **Não existe** em nenhum JS (`grep` só acha em docs/transcrições). O resto vestigial dessa fase é `activeBody`/`dataPath` | V |
| Duplicação interna | `:340-367` × `:563-594`; `:299-304` × `:597-603` | `highlightNeighbors` reconstrói o `LineSegments` de arestas copiando `rebuildEdges`; `connCount/maxConn` calculado 2× (e `clearHighlight` repete) → ≈45 linhas redundantes | V (leitura) |
| `edgesLineCurada` | `:621-640` | Fica em `window.edgesLineCurada` enquanto `edgesLine` é variável de módulo: inconsistente | V |
| IIFE `async` | `:840-844` | `async` sem `await`; comentário `// ── Boot` repetido (`:838-839`) | V |
| Contadores | `index.html:25,32,39,46` | `node-count-*` e `data-corpus` (`:20,27,34,41`) nunca são lidos/escritos pelo JS: os cartões mostram "— nós" para sempre | V (`grep` em `viz/data/*.js` = vazio) |
| `main-hand-patch.js` | — | 26 `no-undef` são **falsos positivos**: depende dos globais de `main.js` por design (scripts clássicos). Qualquer migração para módulos ES precisa torná-los explícitos | V C4 |

### CSS (`style.css`)

| Seletor | Linha | Achado |
|---|---|---|
| `.body-card.disabled` e `:hover` | `157`, `161` | Nenhum HTML/JS usa `disabled` nos cartões (`css_audit`) |
| `.body-card.coming-soon` | `690` | Idem (resto da fase "psi em construção") |
| `#panel.resizing` | `423` | JS usa `.dragging` em `#panel-resize` (`main.js:722`), nunca `resizing` |
| `@keyframes pulse` | `707` | Só `dotpulse` é referenciada (`:675`) |
| `googleapis` | `1` | **Falso positivo** do script: é a URL do `@import` de fontes |

Variáveis CSS: todas as `--*` definidas são usadas (V C5). Total de classes distintas: 56; ids: 7.

---

## 4. Duplicação e proposta de `pipeline/comum.py`

### 4.1 Duplicações (V por leitura de código)

| Lógica | Onde | Observação |
|---|---|---|
| Parse de frontmatter | `gerar_corpus.py:38-54`; `consolidar_corpus.py:19-31`; `ingerir_export.py:54-74` (`frontmatter`, `campo`, `corpo_de`); `injetar_source.py:41-52` (inline) | 4 implementações; 2 retornam dict, 1 regex por campo, 1 inline. Todas com o mesmo `find("---", 3)` frágil (um `---` dentro de um valor quebra) |
| Fallback de metadados ChatGPT (título pelo `#`, data por `\*AAAA-MM-DD`) | `gerar_corpus.py:76-91`; `consolidar_corpus.py:33-48, 79-80` | Cópia literal. É o que dá `source=chatgpt` aos 222 de `brain_with_others` (C11) |
| `limpar_texto` | `gerar_corpus.py:57-61`; `consolidar_corpus.py:50-54` | Idêntica |
| Leitura de um corpo (`listdir` + `.endswith(".md")` + `open`) | `gerar_corpus.py:63-109`; `consolidar_corpus.py:58-96`; `identificar_pares.py:205` (glob); `injetar_source.py:31`; `ingerir_export.py:108, 196`; `chunkar_conversas.py` | 7 laços |
| `cosine_similarity` | `gerar_corpus.py:133` (sem guarda de zero); `chunkar_conversas.py:27` (zero→1.0); `identificar_pares.py:105` (zero→0.0) | 3 semânticas diferentes para o mesmo nome |
| Caminhos fixos `../corpus/…`, `../viz/data/…` | 8 scripts | Dependem do diretório de execução. Só `identificar_pares.py:26` usa `Path(__file__)` |
| Lista de corpos | `gerar_corpus.py:14,21-26`; `injetar_source.py:9-12`; `identificar_pares.py:27-31`; `main.js:788-793`; `index.html` | 5 lugares |
| `TAMANHO_MINIMO = 200` | `Converter:8`; `converter_brain_with_others.py:10`; 2 scripts em `corpus/brain_with_claude`; `ingerir_export` importa | 4-5 cópias |
| Sanitização de nome `[<>:"/\\|?*\n\r]` | `Converter:49`; `converter_brain_with_others.py:219`; `ingerir_export.py:40` | 3 cópias |
| Escrita de frontmatter (f-string) | `Converter:62-68`; `converter_brain_with_others.py:225-231`; `ingerir_export.py:101`; `injetar_source.py:61` | 4 cópias |
| `extrair_claude` × `montar` | `converter_brain_with_others.py:179-209` × `ingerir_export.py:78-96` | Mesma tarefa, versões diferentes (a nova usa `Converter.extrair_texto`) |
| Execução no nível do módulo (sem `__main__`) | `gerar_corpus.py:16-35` (parte), `consolidar_corpus.py`, `injetar_source.py`, `snapshot_codigo.py` | Impede reutilizar funções por `import` (e importaria `torch` à toa) |

### 4.2 Proposta: `pipeline/comum.py` (≈60 linhas, só stdlib + numpy)

```python
"""Utilitários compartilhados do pipeline. Sem ML aqui (import leve)."""
from pathlib import Path
import re
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent          # independe do cwd
CORPUS, VIZ_DATA = RAIZ / "corpus", RAIZ / "viz" / "data"
CORPOS = ["personal_brain", "brain_with_claude", "brain_with_others"]
CORPOS_VALIDOS = CORPOS + ["psi_connections"]
TAMANHO_MINIMO = 200

def pastas_do_corpo(corpo):                             # psi = união das 3 fontes
    return [CORPUS / c for c in (CORPOS if corpo == "psi_connections" else [corpo])]

def separar_frontmatter(txt):                           # -> (dict, corpo)
    ...                                                 # uma só implementação, regex ancorada em ^---$
def meta_de_cabecalho(txt):                             # fallback ChatGPT: '# título' + '*AAAA-MM-DD'
    ...
def limpar_texto(t): ...                                # a de gerar_corpus.py:57-61
def listar_md(pasta): ...                               # sorted(Path.glob("*.md"))
def ler_corpo(pasta): ...                               # gera (arquivo, meta, texto) já limpo
def nome_seguro(t): ...                                 # sanitização de nome de arquivo
def cosine_matrix(emb):                                 # normaliza e faz emb @ emb.T; zero-safe
    n = np.linalg.norm(emb, axis=1, keepdims=True); n[n == 0] = 1
    e = emb / n
    return e @ e.T
def extrair_texto(msg): ...                             # vinda de Converter_json_para_md.py
```

Efeito esperado [I]: `gerar_corpus.py` 259 → ≈190; `identificar_pares.py` 351 → ≈300 (o laço de pares vira `np.argwhere(np.triu(sim, 1) >= limiar)`); `ingerir_export.py` 251 → ≈225; `Converter_json_para_md.py` (125) e `consolidar_corpus.py` (136) saem do caminho ativo. A matriz `cosine_matrix` mantém os mesmos valores (float) — **antes de trocar, validar contra `edges.json` atual numa cópia temporária** (as arestas `weight` arredondadas a 4 casas devem coincidir).

Ordem sugerida de refatoração (cada passo com teste de equivalência numa cópia): (1) criar `comum.py` sem tocar nos scripts; (2) `ingerir_export.py` passa a importar dele; (3) `gerar_corpus.py`; (4) `identificar_pares.py`.

---

## 5. Árvore-alvo e mudanças de caminho

### 5.1 Árvore

```
Mental Surface/
├── AUDITORIA.md              (removido/arquivado após a limpeza)
├── README.md                 ← reescrita de instruçõesDeUso.md (estrutura + 4 comandos)
├── .gitignore
├── corpus/                   (intacto)
├── exports/                  (intacto; recebe os dumps de rascunhos/ se aprovado)
├── pipeline/
│   ├── comum.py              ← novo
│   ├── gerar_corpus.py
│   ├── ingerir_export.py
│   ├── identificar_pares.py
│   ├── seeds_config.json
│   └── venv/                 (ignorado)
├── viz/
│   ├── index.html
│   ├── css/style.css
│   ├── js/main.js
│   ├── js/hand/hand-tracker.js, hand-overlay.js, main-hand-patch.js
│   └── data/<corpo>/         ← só dados (nodes/edges/embeddings/pares)
├── docs/                     ← hand-controls.md, instruções, Relatório (o que for mantido)
├── .cursor/skills/escrutinio-mental/{SKILL (8).md→SKILL.md, PARAMETROS.md, PROGRESSO.md, RETOMAR.md}
└── _arquivo_auditoria/AAAA-MM-DD/   (caminhos originais preservados)
```

### 5.2 Mudanças de caminho (levantadas por `grep` dos caminhos em strings, V C2/C10)

| Arquivo | Linha | De | Para |
|---|---|---|---|
| `viz/index.html` | 7 | `data/style.css` | `css/style.css` |
| `viz/index.html` | 154 | `data/main.js` | `js/main.js` |
| `viz/index.html` | 162-164 | `data/hand-tracker.js`, `hand-overlay.js`, `main-hand-patch.js` | `js/hand/…` |
| `viz/data/main.js` | 21, 77 | `data/${…}` (fetch relativo ao HTML) | **sem mudança**: continua `data/<corpo>/…`, o HTML não saiu de `viz/` |
| `pipeline/*.py` | — | `../viz/data/<corpo>` | **sem mudança** (dados não se movem) |
| `pipeline/snapshot_codigo.py` | 15-19 | `../viz/data/style.css`, `main.js` | só importa se o script ficar; recomendo arquivá-lo |
| `ArquivosMd…/hand-controls.md` | 12-30 | instrui copiar para `viz/data/` | atualizar texto |

Ou seja: **3 trechos do `index.html` e nenhum caminho de script Python**. Risco baixo: o servidor local precisa servir `viz/` como raiz (Q6).

---

## 6. `.gitignore` e o que o repositório versiona

Conteúdo atual: `venv/`, `__pycache__/`, `*.pyc`, `corpus/`, `exports/`, `viz/data/*/`, `*.npy` **[V C1]**.
Versionados no commit base: 72 arquivos, 68 MB de `.git` **[V C1]**.

| Problema | Evidência | Ação proposta |
|---|---|---|
| `rascunhos/` versionado: export bruto do Claude, `memories.json`, `users.json`, 19 projetos, zip. ≈155 MB | `git ls-files` | Adicionar `rascunhos/` ao `.gitignore`; `git rm -r --cached rascunhos/` (mantém os arquivos no disco). Como só há 1 commit e nenhum remote, também é possível refazer o commit base sem esses blobs (Q2). Enquanto o histórico os contiver, **nunca fazer push** |
| Dados que o projeto não reconstrói sem custo ficam fora do git **e sem backup conhecido**: `viz/data/*/nodes.json` (guarda as cores classificadas), `psi_connections/pares.json` (curadoria), `corpus/` | `.gitignore` | Não versionar (dados pessoais), mas ter um backup fora do repositório (Q7). `pares.json` e `colors.json` são pequenos |
| Scripts úteis dentro de `corpus/` não estão no git | `corpus/brain_with_claude/*.py` | Mover (ou copiar) para `pipeline/` se ainda servirem; hoje são só obsoletos |
| `snapshot_codigo_*.md`, `pipeline/log_*.txt`, `*.log` poderiam voltar | — | Adicionar `snapshot_codigo_*.md`, `pipeline/log_*.txt`, `*.log` |
| `*.zip`, `*.csv` de índices, `.DS_Store`, `Thumbs.db`, `node_modules/`, `.idea/`, `.vscode/` | — | Adicionar `*.zip`, `Thumbs.db`, `.DS_Store`, `node_modules/`, `.vscode/` (preventivo) |
| `_arquivo_auditoria/` | — | **Decidir** (Q8): ignorado (se contém dados pessoais, como `rascunhos`) ou versionado (se for só código). Recomendo ignorar |
| `venv/` sem barra inicial | — | Está certo: casa `pipeline/venv` (confirmado por `git ls-files pipeline/venv` = 0) |
| `.cursor/` versionado (5 arquivos) | `git ls-files` | OK; `PROGRESSO.md` é dado valioso |

---

## 7. Perguntas ao Túlio (o que a evidência não resolve)

- **Q1.** `converter_brain_with_others.py`: ainda pretende importar novos exports do **ChatGPT/Gemini**? Se sim, ele é a única base de parsing desses formatos e eu proporia reescrevê-lo no molde de `ingerir_export.py` (identidade por id do export, nome cunhado uma vez, nada sobrescrito); se não, vai para `_arquivo_auditoria/`. Que ferramenta gerou os 222 `.md` atuais de `brain_with_others` (têm cabeçalho `## User`, sem frontmatter)?
- **Q2.** `rascunhos/` no histórico git: posso, **após sua aprovação por escrito**, tirar do índice (`git rm --cached`) e **refazer o commit base** sem esses blobs (só 1 commit, sem remote), ou prefere manter o histórico como está e apenas parar de versionar?
- **Q3.** `rascunhos/conversations.json` (740 conversas, 2026-06-29) e o `.zip`: tudo está contido em `exports/claude-2026-09-09.json` (1040)? Só consigo afirmar isso comparando uuids — posso comparar *apenas uuids* (leitura) se você autorizar. Até lá, tratar como insubstituível.
- **Q4.** `corpus/psi_connections_consolidado.md` (10,5 MB) e `corpus/psi_connections/` (549 arquivos): o escrutínio terminou em [549]; quer **manter** essa "foto" como lastro dos números de `PROGRESSO.md` (os índices [NNN] só fazem sentido com ela) ou posso arquivar? **Atenção:** arquivar qualquer coisa dentro de `corpus/` contraria a regra 1; preciso de autorização explícita para K1-K6.
- **Q5.** As transcrições em `ArquivosMdOrientacaoDoProjeto/` e o "Dicionário…" na raiz servem como **contexto para colar em novas conversas** (o padrão "Leia o arquivo X para continuarmos")? Se sim, fico com elas fora do arquivo (talvez em `docs/`).
- **Q6.** Como abre a visualização: `file://` ou servidor local (qual comando e qual raiz)? `fetch` de `nodes.json` falha em `file://` e cai nos dados sintéticos sem aviso (`main.js:85-88`).
- **Q7.** Existe backup de `viz/data/*/nodes.json` (cores), `pares.json` e `corpus/` fora desta pasta? Nenhum está no git.
- **Q8.** `_arquivo_auditoria/` deve ser ignorado pelo git (recomendado) ou versionado?
- **Q9.** As cores (`localStorage`) hoje são compartilhadas entre os 4 corpos por causa de `activeBody` fixo em `main.js:18`. É intencional (cores de `personal/claude/others` aparecem em `psi_connections`) ou devo tratá-lo como bug na fase de limpeza?
- **Q10.** Os cartões de entrada mostram "— nós" porque `node-count-*` nunca é preenchido. Quer implementar (≈6 linhas) ou remover o markup?
- **Q11.** `seeds_config.json` depende de **nomes de arquivo com mojibake** (116 em `brain_with_others`). Quer corrigir os nomes algum dia? Se sim, é uma migração à parte (seeds, `arquivo` dos nodes, `localStorage`, `colors.json`), fora desta limpeza.

---

## 8. Plano de limpeza proposto (nada executado)

Só começa com aprovação escrita. Regra: mover para `_arquivo_auditoria/AAAA-MM-DD/` preservando caminhos, **um commit por categoria**, nunca apagar.

| Commit | Categoria | Itens |
|---|---|---|
| 1 | Resíduos | R2, R3, D9, X6 |
| 2 | Logs e snapshots gerados | R4, R5, P11-P15 |
| 3 | Scripts obsoletos do pipeline | P4, P5, P6, P7, P8, D8 (+ X5) |
| 4 | Documentos duplicados/históricos | R6, R7*, D4, D5, D14 (*conforme Q5) |
| 5 | `rascunhos/` fora do git | X1-X4 (`git rm --cached` + `.gitignore`; Q2/Q3) |
| 6 | Corpus histórico (precisa autorização, regra 1) | K1, K2, K4-K6 (K3 conforme Q4) |
| 7 | Reestrutura de `viz/` | V2-V6 → `viz/js`, V3 → `viz/css`, 3 linhas do `index.html`; testar no navegador |
| 8 | `comum.py` e enxugamento | seção 4, validando `edges.json` equivalente numa cópia |
| 9 | Código morto JS/CSS | `dataPath`, `wheelTimeout`, sintéticos, 4 seletores + keyframe |
| 10 | `.gitignore` e README | seção 6 |

Fim da auditoria. Parei aqui.
