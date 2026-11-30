# Divergências — Mental Surface

Registro permanente. Uma ficha permanece quando o estado muda. O agente não escolhe o vencedor. A decisão é de Túlio e entra no campo correspondente, com data.

Estados: `aberta`, `em análise`, `resolvida`, `desatualizada`.

A cópia literal está em [diretriz-v2.0.md](diretriz-v2.0.md), conferida em 2026-11-25. A contagem de corpos, a regra de não mesclar e o `psi_connections` já são DIV-001; a curadoria manual contra a ingestão por uuid já é DIV-003. Essas duas fichas passam a citar a seção da Diretriz e não ganham ID novo. As fichas novas, a partir de DIV-007, são só o que ainda não estava registrado.

---

## DIV-001 — Quantos corpos o sistema tem

- Tema: corpora e mescla num espaço vetorial
- Informação da primeira fonte: o Relatório de 11/04/2026, seção 2.1, descreve dois corpos, `personal_brain` e `brain_with_claude`, que nunca são mesclados num único espaço vetorial. A seção 2.2 mostra `brain_with_claude` vazio. A Diretriz v2.0, seções "Os dois corpos" e "Interface de acesso", descreve os mesmos dois corpos. A seção "Princípios de design" diz que os dois corpos permanecem separados e nunca são mesclados num único espaço vetorial.
- Informação da segunda fonte: em 2026-11-25 o disco tem `personal_brain` (64 `.md`), `brain_with_claude` (759 `.md`) e `brain_with_others` (222 `.md` no primeiro nível). [README.md](../README.md) e `CORPOS_VALIDOS` em [pipeline/comum.py](../pipeline/comum.py) nomeiam quatro corpora: os três de fonte mais `psi_connections`. Não há pasta `corpus/psi_connections/`. `pastas_do_corpo("psi_connections")` devolve as três pastas de fonte, e [pipeline/gerar_corpus.py](../pipeline/gerar_corpus.py) reduz essa lista a um único `viz/data/psi_connections/nodes.json`. Em 2026-11-25, `viz/data/` tem os quatro diretórios, cada um com `nodes.json` e `edges.json`.
- Datas das fontes: relatório 2026-04-11; README e listagem 2026-11-19 a 2026-11-25
- Documentos relacionados: [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>), [diretriz-v2.0.md](diretriz-v2.0.md), [../README.md](../README.md), [../pipeline/comum.py](../pipeline/comum.py), [../pipeline/gerar_corpus.py](../pipeline/gerar_corpus.py)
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
- Informação da primeira fonte: o Relatório, seção 2.1, diz que as conversas com Claude são escolhidas por relevância, exportadas como `.md` e adicionadas à mão, com status "em construção". A Diretriz, seções "Os dois corpos" e "Corpus de origem", diz o mesmo: o usuário seleciona por relevância ou importância, exporta como `.md` e adiciona à pasta.
- Informação da segunda fonte: [pipeline/ingerir_export.py](../pipeline/ingerir_export.py) percorre o export e identifica cada conversa pelo uuid. O nome do arquivo é `AAAA-MM-DD_uuid8_slug.md`. Conversas cujo corpo fica abaixo de 200 caracteres (`TAMANHO_MINIMO` em [pipeline/comum.py](../pipeline/comum.py)) não viram arquivo. O script não escolhe por relevância. A listagem de 2026-11-25 tem 759 `.md` em `corpus/brain_with_claude`.
- Datas das fontes: relatório 2026-04-11; script e listagem 2026-11-25
- Documentos relacionados: [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>), [diretriz-v2.0.md](diretriz-v2.0.md), [../pipeline/ingerir_export.py](../pipeline/ingerir_export.py), [../pipeline/comum.py](../pipeline/comum.py)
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
- Estado: resolvida
- Prioridade: média
- Informação necessária para resolução: já decidida
- Decisão do titular: caminhos relativos
- Resolução: em 2026-11-25, as cinco ocorrências em [instruçõesDeUso.md](instruçõesDeUso.md) (linhas 5, 27, 135, 167 e 204) passaram a apontar para `.`, a raiz do repositório. Os comandos da seção 7 do Relatório e os caminhos absolutos do mesmo prefixo nas três transcrições de `docs/` foram substituídos pela referência relativa à raiz. Ficaram intactos os caminhos dentro de `viz/data/`, `rascunhos/` e `_arquivo_auditoria/`, porque estão em dado gerado, em export de conversa ou em log arquivado.
- Data da resolução: 2026-11-25

## DIV-006 — 221 arquivos migrados e 222 no primeiro nível

- Tema: contagem de `corpus/brain_with_others` depois da ingestão de 19/11/2026
- Informação da primeira fonte: [limpeza_2026-11-19.md](limpeza_2026-11-19.md) registra 221 arquivos migrados.
- Informação da segunda fonte: listagem de 2026-11-25 encontra 222 `.md` no primeiro nível e 221 `.md` em `_historico/`.
- Datas das fontes: limpeza 2026-11-19; listagem 2026-11-25
- Documentos relacionados: [limpeza_2026-11-19.md](limpeza_2026-11-19.md), [CHANGELOG.md](CHANGELOG.md)
- Estado: aberta
- Prioridade: baixa
- Conferência somente leitura em 2026-11-25: `docs/limpeza_2026-11-19.md` não lista nomes. O mapa que ele cita, `corpus/renomeacao_chatgpt.csv`, tem 221 linhas de dados (`antigo`, `novo`) e os 221 nomes novos estão no primeiro nível. O arquivo fora desse mapa não tem data nem uuid8 no nome. Tamanho 198 bytes. Modificação 2026-05-09 11:49:51. Frontmatter ausente. Em `corpus/indice_chatgpt.csv` a linha correspondente tem status `legado`, uuid vazio, campos de data vazios e 195 caracteres. Há cópia homônima em `corpus/_arquivo_auditoria/2026-11-19/psi_connections/` com os mesmos 198 bytes e a mesma data de modificação, e outra em `corpus/_arquivo_auditoria/2026-11-19/brain_with_others_chunked/` com 209 bytes e modificação 2026-05-10 09:42:07.
- Hipótese "ingerido depois da limpeza": não verificada. A modificação é 2026-05-09, anterior ao registro de 2026-11-19 13:23:56.
- Hipótese "criado por `ingerir_export.py` após a migração": não verificada. O nome não segue `AAAA-MM-DD_uuid8_`, o uuid no índice está vazio e o status é `legado`.
- Hipótese "colisão de nome": não verificada. O nome não está na coluna `antigo` e não há uuid8 duplicado no primeiro nível.
- Hipótese "arquivo de auditoria deslocado": não verificada. O arquivo continua no primeiro nível e as cópias do arquivo de auditoria também estão lá. Nada foi movido nesta conferência.
- Informação necessária para resolução: o que Túlio decide fazer com o arquivo de status `legado`
- Decisão do titular: pendente
- Data da resolução: —

## DIV-007 — WhatsApp como fonte do Personal Brain

- Tema: a Diretriz lista o WhatsApp como fonte; o Relatório registra a extração como bloqueada
- Informação da primeira fonte: a Diretriz, seção "Corpus de origem", inclui a lista de distribuição WhatsApp entre as quatro fontes do Personal Brain, convertida de `.txt` para `.md` por script Python. A seção "Os dois corpos" repete essa fonte. A etapa 01 de "Pipeline técnica" prevê o script de extração. A seção "Estado atual" põe a extração e a limpeza desse export como próximo passo.
- Informação da segunda fonte: o Relatório de 11/04/2026, seção 4.1, registra três tentativas sem sucesso e a decisão de a v1.0 seguir sem o material do WhatsApp. Em 2026-11-25 não há script com esse nome em `pipeline/`. A busca por nome não achou arquivo com "whatsapp" em `corpus/personal_brain/`. Os nomes que mencionam WhatsApp estão em `brain_with_claude/` e `brain_with_others/`, que são corpos de diálogo, não a lista de distribuição.
- Datas das fontes: Diretriz sem data no arquivo; relatório 2026-04-11; busca por nome 2026-11-25
- Documentos relacionados: [diretriz-v2.0.md](diretriz-v2.0.md), [Relatório de Construção Mental Surface.md](<Relatório de Construção Mental Surface.md>)
- Estado: aberta
- Prioridade: alta
- Informação necessária para resolução: se a extração continua bloqueada, se o hábito de gravar o aforismo em `.md` antes do envio substitui a fonte, ou se o material entrou no Personal Brain por outro caminho
- Decisão do titular: pendente
- Data da resolução: —

## DIV-008 — Seção "Os dois corpos" repetida na Diretriz

- Tema: o mesmo bloco aparece duas vezes na cópia literal
- Informação da primeira fonte: em [diretriz-v2.0.md](diretriz-v2.0.md), o título "OS DOIS CORPOS" abre o bloco das linhas 10 a 18.
- Informação da segunda fonte: o mesmo título e os mesmos três parágrafos reaparecem nas linhas 22 a 30, antes de "CORPUS DE ORIGEM". O arquivo não foi editado nesta conferência.
- Datas das fontes: cópia conferida em 2026-11-25
- Documentos relacionados: [diretriz-v2.0.md](diretriz-v2.0.md)
- Estado: aberta
- Prioridade: baixa
- Informação necessária para resolução: se a repetição faz parte da cópia literal de propósito ou se a fonte original tem o bloco uma vez só
- Decisão do titular: pendente
- Data da resolução: —

## DIV-009 — CSV de nós e arestas ou JSON

- Tema: formato da saída da redução dimensional
- Informação da primeira fonte: a Diretriz, seção "Pipeline técnica", etapa 03, diz que a redução por UMAP sai em CSV de nós (coordenadas, rótulo, cluster) e arestas (pares por similaridade).
- Informação da segunda fonte: [pipeline/gerar_corpus.py](../pipeline/gerar_corpus.py), função `exportar`, grava `nodes.json` e `edges.json`. Em 2026-11-25 esses dois arquivos estão em `viz/data/personal_brain/`, `viz/data/brain_with_claude/`, `viz/data/brain_with_others/` e `viz/data/psi_connections/`. A listagem desse diretório não mostrou CSV de nós ou arestas. DIV-002 trata de outro conflito: o Relatório já fala em JSON e diverge na árvore de `viz/`.
- Datas das fontes: Diretriz sem data no arquivo; script e listagem 2026-11-25
- Documentos relacionados: [diretriz-v2.0.md](diretriz-v2.0.md), [../pipeline/gerar_corpus.py](../pipeline/gerar_corpus.py), [INDEX.md](INDEX.md)
- Estado: aberta
- Prioridade: média
- Informação necessária para resolução: se o CSV ficou como especificação abandonada ou se ainda é uma saída exigida
- Decisão do titular: pendente
- Data da resolução: —
