# Divergências — Mental Surface

Registro permanente. Uma ficha permanece quando o estado muda. O agente não escolhe o vencedor. A decisão é de Túlio e entra no campo correspondente, com data.

Estados: `aberta`, `em análise`, `resolvida`, `desatualizada`.

A Diretriz v2.0, citada no ADR-001 como divergente do estado operacional, não está neste repositório nem sob esse nome na pasta-mãe `Mentalist/` (busca por "Diretriz" em 2026-11-25). Sem o arquivo, não há ficha de conteúdo da Diretriz. Quando Túlio indicar o caminho, as fichas de conteúdo entram aqui.

---

## DIV-001 — Quantos corpos o sistema tem

- Tema: corpora e mescla num espaço vetorial
- Informação da primeira fonte: o Relatório de 11/04/2026, seção 2.1, descreve dois corpos, `personal_brain` e `brain_with_claude`, que nunca são mesclados num único espaço vetorial. A seção 2.2 mostra `brain_with_claude` vazio.
- Informação da segunda fonte: em 2026-11-25 o disco tem `personal_brain` (64 `.md`), `brain_with_claude` (759 `.md`) e `brain_with_others` (222 `.md` no primeiro nível). [README.md](../README.md) define `psi_connections` como a união das três, lida por `gerar_corpus.py`, sem quarta pasta de fonte.
- Datas das fontes: relatório 2026-04-11; README e listagem 2026-11-19 a 2026-11-25
- Documentos relacionados: [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>), [../README.md](../README.md), [../pipeline/comum.py](../pipeline/comum.py)
- Estado: aberta
- Prioridade: alta
- Informação necessária para resolução: se o relatório permanece como registro histórico da v1.0 ou se será reescrito
- Decisão do titular: pendente
- Data da resolução: —

## DIV-002 — Onde ficam o mapa e os arquivos gerados

- Tema: árvore de `viz/`
- Informação da primeira fonte: o Relatório, seção 2.2, coloca `nodes.json`, `edges.json`, `style.css`, `main.js` e `colors.json` direto em `viz/data/`, com 64 nós e 1934 arestas.
- Informação da segunda fonte: CSS está em `viz/css/`, JavaScript em `viz/js/`, e cada corpo tem a própria pasta em `viz/data/<corpo>/` com `nodes.json` e `edges.json`.
- Datas das fontes: relatório 2026-04-11; árvore 2026-11-25
- Documentos relacionados: [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>), [INDEX.md](INDEX.md)
- Estado: aberta
- Prioridade: média
- Informação necessária para resolução: a mesma de DIV-001
- Decisão do titular: pendente
- Data da resolução: —

## DIV-003 — Como o Brain with Claude entra no corpus

- Tema: curadoria manual ou ingestão por uuid
- Informação da primeira fonte: o Relatório, seção 2.1, diz que as conversas com Claude são escolhidas por relevância, exportadas como `.md` e adicionadas à mão, com status "em construção".
- Informação da segunda fonte: [pipeline/ingerir_export.py](../pipeline/ingerir_export.py) ingere o export do Claude em `corpus/brain_with_claude` com identidade por uuid. A listagem de 2026-11-25 tem 759 `.md` nesse corpo.
- Datas das fontes: relatório 2026-04-11; script e listagem 2026-11-25
- Documentos relacionados: [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>), [../pipeline/ingerir_export.py](../pipeline/ingerir_export.py)
- Estado: aberta
- Prioridade: alta
- Informação necessária para resolução: a mesma de DIV-001
- Decisão do titular: pendente
- Data da resolução: —

## DIV-004 — Qual processo serve o mapa

- Tema: servidor estático ou `servir.py`
- Informação da primeira fonte: o Relatório, seção 3.1, e o [README.md](../README.md) mandam `cd viz && python -m http.server 8000`.
- Informação da segunda fonte: [pipeline/servir.py](../pipeline/servir.py) serve `viz/` só em `127.0.0.1` e expõe `GET /api/buscar`. [instruçõesDeUso.md](instruçõesDeUso.md), seção 4, usa esse script. Sem ele, a busca textual do mapa não tem API.
- Datas das fontes: relatório 2026-04-11; README no commit de 2026-11-19; instruções 2026-11-20; `servir.py` presente em 2026-11-25
- Documentos relacionados: [../README.md](../README.md), [instruçõesDeUso.md](instruçõesDeUso.md), [../pipeline/servir.py](../pipeline/servir.py)
- Estado: aberta
- Prioridade: alta
- Informação necessária para resolução: qual instrução de servidor o README deve mostrar
- Decisão do titular: pendente
- Data da resolução: —

## DIV-005 — Caminho da pasta do projeto nas instruções

- Tema: onde o repositório está neste computador
- Informação da primeira fonte: [instruçõesDeUso.md](instruçõesDeUso.md) usa `C:\Users\tulio.aguiar\Documents\projetos\Mental Surface` e o atalho `ms` aponta para o mesmo caminho.
- Informação da segunda fonte: este repositório está em `C:\Users\tulio.aguiar\Documents\projetos\Mentalist\Mental Surface`. O caminho citado nas instruções não existe nesta máquina (conferido em 2026-11-25). O remoto é `git@github.com:Tulio-Aguiar/mental-surface.git`.
- Datas das fontes: instruções 2026-11-20; caminho conferido 2026-11-25
- Documentos relacionados: [instruçõesDeUso.md](instruçõesDeUso.md)
- Estado: aberta
- Prioridade: média
- Informação necessária para resolução: se as instruções passam a usar o caminho dentro de `Mentalist` ou se existe outra cópia que Túlio considera a pasta de trabalho
- Decisão do titular: pendente
- Data da resolução: —

## DIV-006 — 221 arquivos migrados e 222 no primeiro nível

- Tema: contagem de `corpus/brain_with_others` depois da ingestão de 19/11/2026
- Informação da primeira fonte: [limpeza_2026-11-19.md](limpeza_2026-11-19.md) registra 221 arquivos migrados.
- Informação da segunda fonte: listagem de 2026-11-25 encontra 222 `.md` no primeiro nível e 221 `.md` em `_historico/`.
- Datas das fontes: limpeza 2026-11-19; listagem 2026-11-25
- Documentos relacionados: [limpeza_2026-11-19.md](limpeza_2026-11-19.md), [CHANGELOG.md](CHANGELOG.md)
- Estado: aberta
- Prioridade: baixa
- Informação necessária para resolução: se um arquivo entrou depois da limpeza, se a contagem de 19/11 usou outro critério, ou se um nome não é conversa migrada
- Decisão do titular: pendente
- Data da resolução: —
