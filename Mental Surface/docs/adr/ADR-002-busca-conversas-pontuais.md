# ADR-002: Busca de conversas e trechos pontuais

**Status:** Proposto
**Data:** 2026-11-25
**Decisor:** Túlio

Nenhum código nasce deste ADR antes de Túlio marcá-lo aceito. A etapa de desenho termina aqui.

## Contexto

A prioridade de Túlio é localizar conversas e trechos específicos nos corpos `brain_with_claude`, `brain_with_others` e `personal_brain`.

### Estado verificado em 2026-11-25

A busca textual existe desde o commit `cabb7b6` e já alimenta a caixa de busca do mapa (`af18a80`).

- `pipeline/indexar_busca.py` reconstrói do zero `viz/data/busca.sqlite`: 65 MB, 32.801 trechos, um arquivo único para os três corpos.
- Um trecho por turno de conversa, com até 1.200 caracteres (média de 652). `personal_brain` rende um trecho por parágrafo.
- Distribuição: 23.006 trechos em `brain_with_claude` (759 arquivos), 4.248 em `brain_with_others` (222) e 4.246 em `_historico` do mesmo corpo (221), e 1.301 em `personal_brain` (64). Há 5.549 trechos sem data.
- Índice FTS5 com `unicode61 remove_diacritics 2`, prefixos 2, 3 e 4, sem porter. O índice trigram existe no código e está desligado no banco atual (`info.trigram = 0`).
- `pipeline/buscar.py` ordena por bm25 (título com peso 2), agrupa por conversa, devolve o melhor trecho com snippet de 24 tokens e filtra por corpo, intervalo de datas, título e histórico.
- `pipeline/servir.py` expõe `GET /api/buscar` em 127.0.0.1, abre o banco somente leitura e responde 404 a qualquer arquivo `.sqlite`.
- 22 testes em `pipeline/tests_busca/` usam fixtures sintéticas.
- O venv tem `sentence_transformers` 5.4.0 e `numpy`. Não tem `sqlite-vec` nem `lancedb`.

### Falhas que Túlio relata

Túlio marcou quatro situações: lembrar o sentido e perder as palavras; lembrar a palavra e não vê-la nos resultados; achar a conversa e faltar o ponto exato; ainda não ter testado com consultas reais. A quarta determina a ordem do trabalho: a medição precede a escolha do motor.

### Restrições vigentes

- Doutrina: o corpus é intocável, os corpos ficam separados por origem, nenhuma categoria é imposta.
- Os corpos nunca se mesclam num único espaço vetorial. A busca lexical pode compartilhar um arquivo. O espaço vetorial segue um corpo por vez.
- Privacidade: nenhum trecho de corpus em docs, commits ou logs.
- Execução local. A decisão da auditoria de novembro de 2026 diz "sem novos LLMs nem nuvem". Túlio indicou que um modelo de embedding local novo é admissível com revisão da regra. Este ADR propõe que a revisão valha para o índice de busca e que o embedding da geometria (MiniLM, UMAP `random_state=42`) permaneça como está até decisão própria. Túlio confirma ou ajusta esse escopo.

### Ajuste de escala em relação ao documento de pesquisa

O documento "Mental Surface: o que adotar do ecossistema open source em novembro de 2026" dimensiona a busca para cerca de mil documentos. O índice de trechos tem 32.801 linhas. Com vetores de 384 dimensões (MiniLM) em float32, isso ocupa cerca de 50 MB (32.801 × 384 × 4 bytes). Um modelo de 1024 dimensões ocuparia cerca de 134 MB, e a dimensão de cada candidato fica para conferência no model card. Um produto matricial exato em numpy cobre essas escalas. Segundo o mesmo documento, o `sqlite-vec` estável (0.1.9) também faz só força bruta, e os índices aproximados vivem na série alpha.

## Opções consideradas

### Opção A: FTS5 puro, com trigram ativo e contexto do turno

Liga o índice trigram, separa um arquivo por corpo, devolve o turno completo e permite navegar até ele.

| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa: reaproveita `indexar_busca.py` e `buscar.py` |
| Custo | Reindexação em segundos a minutos; tamanho do trigram a medir |
| Aderência à doutrina | Alta: sem modelo, sem categoria |
| Falha "sentido sem palavras" | Sem cobertura |
| Falha "palavra que não aparece" | Coberta por trigram (substring, compostos alemães, grafia) |
| Falha "ponto exato" | Coberta pelo turno completo e pelo agrupamento por conversa |

### Opção B: FTS5 com busca vetorial e fusão RRF

Soma à opção A um vetor por trecho, consulta BM25 e vizinhos em paralelo, funde por Reciprocal Rank Fusion (k=60, valor da proposta) e agrega por conversa.

Variante B1: vetores em tabela SQLite (BLOB) e produto matricial exato em numpy. Variante B2: extensão `sqlite-vec` (pré-v1, exige `enable_load_extension` no Python do Windows).

| Dimensão | Avaliação |
|---|---|
| Complexidade | Média: modelo, cache por hash, fusão, um vetor por corpo |
| Custo | Embedding de 32.801 trechos (tempo a medir na máquina de Túlio) e 50 a 134 MB de vetores |
| Aderência à doutrina | Média a alta: vetor separado por corpo; exige revisão da regra de modelos |
| Falha "sentido sem palavras" | Coberta, com qualidade dependente do modelo |
| Falha "palavra que não aparece" | Coberta pelo trigram herdado da opção A |
| Falha "ponto exato" | Coberta, com o trecho exato devolvido |

A variante B1 evita a dependência alpha e permite trocar de modelo sem trocar de motor.

### Opção C: LanceDB

Banco vetorial embarcado com índice full-text e busca híbrida nativa, `RRFReranker(K=60)` como padrão segundo o documento de pesquisa.

| Dimensão | Avaliação |
|---|---|
| Complexidade | Média: segundo motor de dados ao lado do SQLite |
| Custo | Dependência nova, migração dos 32.801 trechos, testes novos |
| Aderência à doutrina | Média: o ATTACH somente leitura do PsiConnections não existe nesse motor |
| Falhas | As três cobertas em tese; tokenização full-text em português e alemão não verificada aqui |

## Análise de trade-offs

A opção A cobre duas das três falhas com o menor código e é a base das outras duas. A opção B1 acrescenta a única cobertura que A não alcança, ao custo de um modelo novo e de um cache. A opção C troca o motor sem cobrir nada que B1 deixe de cobrir, e acrescenta um segundo armazenamento a uma base que já usa SQLite.

## Decisão proposta

Executar em três etapas, cada uma com portão medido nas 30 consultas.

1. **Etapa 0, medição.** Montar o conjunto de 30 consultas e medir a busca atual sem reindexar. Esse resultado é a linha de base.
2. **Etapa 1, opção A.** Ligar o trigram, migrar os bancos para `indice/` com um arquivo por corpo, devolver o turno completo. Medir de novo.
3. **Etapa 2, opção B1, condicionada ao portão.** Entrar só se a classe "sentido sem palavras" ficar abaixo do limiar depois da etapa 1. Comparar MiniLM e pelo menos um modelo novo nas mesmas 30 consultas. A opção C fica registrada como alternativa e volta à mesa se B1 falhar em desempenho ou manutenção.

## Critérios de teste: 30 consultas

**Autoria.** Túlio escreve as consultas. O agente propõe os alvos rodando a busca atual em modo leitura, lista candidatos por consulta e Túlio confirma ou corrige.

**Composição sugerida.** Oito consultas de sentido sem palavras, oito de palavra ou grafia que não aparece (substring, composto alemão, nome próprio, acentuação variante), oito de ponto exato dentro de conversa longa ou que muda de assunto, e seis mistas ou livres. Túlio ajusta a distribuição.

**Registro por consulta.** Classe, corpo esperado, conversa-alvo e, quando existir, o turno-alvo.

**Métricas.**

- Conversa-alvo entre as 10 primeiras (recall@10), por classe.
- Posição da primeira conversa correta (MRR).
- Turno-alvo entre os 3 primeiros trechos da conversa correta.
- Latência p95 por consulta, tempo de reconstrução e tamanho em disco.

**Portões propostos, a ajustar por Túlio antes da execução.**

- Etapa 1 aceita se a classe lexical atingir pelo menos 7 de 8 em recall@10 e nenhuma classe regredir em relação à linha de base.
- Etapa 2 abre se a classe de sentido sem palavras ficar abaixo de 5 de 8 após a etapa 1. O vetor entra se subir essa classe em pelo menos 3 consultas sem reduzir o resultado da classe lexical.

Esses limiares são estimativas de desenho. Nenhum deriva de medição prévia.

**Escolha de modelo.** A escolha segue o resultado nas 30 consultas. O ranking publicado em benchmarks serve de hipótese inicial: o documento de pesquisa cita EmbeddingGemma e Qwen3-Embedding-0.6B como candidatos para português e alemão.

**Privacidade do teste.** Consultas, alvos e resultados ficam em `rascunhos/` (fora do Git). O CHANGELOG registra contagens e métricas agregadas, sem consulta, título ou trecho.

## Local dos arquivos

```
indice/                      (raiz do repositório, fora do Git, fora de viz/)
  personal_brain/busca.sqlite
  brain_with_claude/busca.sqlite
  brain_with_others/busca.sqlite
  <corpo>/cache_embeddings.sqlite     (etapa 2)
```

- `psi_connections` não tem arquivo próprio. A consulta abre os três bancos com `ATTACH` somente leitura.
- O cache de embeddings fica em arquivo separado, indexado por `sha256(texto)` e modelo, e sobrevive à reconstrução do índice. Apagar o cache custa tempo e nada mais.
- O `.gitignore` ganha a regra `indice/`. A regra atual `viz/data/busca.sqlite*` permanece até a migração terminar.
- Sair de `viz/` tira os bancos do diretório servido ao navegador. O 404 para `.sqlite` em `servir.py` continua como segunda barreira.
- O banco antigo `viz/data/busca.sqlite` só é removido por pedido explícito de Túlio.

## Como o AGENTS.md rege a escrita nessas bases

Texto proposto para uma seção "Índice de busca", a entrar no `AGENTS.md` junto com a implementação da etapa 1:

1. Os arquivos em `indice/` são derivados. A única fonte permanece `corpus/`.
2. O indexador lê `corpus/` e escreve apenas em `indice/`. O script recusa `--saida` fora dessa pasta.
3. A reconstrução grava num arquivo temporário da mesma pasta e troca o definitivo ao final. Se falhar, o índice anterior permanece.
4. Reindexar a mesma entrada produz o mesmo conteúdo lógico: mesmos trechos, mesma ordem, mesmos vetores para o mesmo hash e modelo.
5. Toda consulta abre o banco com `mode=ro`. A API local não escreve.
6. Trocar de modelo de embedding e reindexar exige pedido explícito de Túlio na conversa atual e entrada no CHANGELOG com modelo, versão, dimensão, número de trechos e data.
7. Nenhum texto de trecho aparece em log, commit ou documento. Os testes usam fixtures sintéticas.
8. Vetores e cache derivam de dados pessoais e recebem o tratamento do corpus: fora do Git, fora de canais externos.
9. O modelo de embedding da busca e o da geometria são parâmetros distintos. A calibração da geometria permanece estável.

## Consequências

- A busca ganha cobertura gradual, cada etapa com medição própria.
- O corpus permanece intocado. O índice pode ser apagado e refeito sem perda de informação.
- A etapa 2 introduz um modelo novo, o que exige a revisão registrada da regra "sem novos LLMs" e uma entrada de modelo no CHANGELOG.
- O ADR-001 previa "SQLite por corpo com FTS5". Este ADR concretiza essa previsão, e a reavaliação do ADR-001 (ação 4) passa a depender da etapa 1.
- A Diretriz v2.1 deve incorporar a decisão sobre modelos e sobre o formato do índice.

## Questões abertas

- Versão do SQLite embutida no Python do Windows de Túlio. O trigram exige 3.34 ou superior, e `remove_diacritics` no trigram exige 3.45 ou superior. O código já tenta as duas formas. A conferência é `python -c "import sqlite3; print(sqlite3.sqlite_version)"` dentro do venv.
- Hardware disponível para o embedding (CPU ou GPU), que determina o tempo de indexação de 32.801 trechos. Sem estimativa neste ADR.
- Os 4.246 trechos de `_historico` entram no índice vetorial? Proposta: ficam só no FTS, como hoje.
- O trecho de embedding coincide com o trecho do FTS (até 1.200 caracteres) ou usa janela maior, o que o modelo de 8K ou 32K de contexto permitiria?
- Redação final da revisão da regra de modelos e a data de entrada na Diretriz.
- Nome e posição definitivos de `indice/`.

## Ações

1. [ ] Túlio aprovar, ajustar ou recusar este ADR e marcar o status.
2. [ ] Túlio escrever as 30 consultas em `rascunhos/` (fora do Git).
3. [ ] O agente propõe os alvos em modo leitura e Túlio confirma.
4. [ ] Medir a linha de base com a busca atual, sem reindexar.
5. [ ] Conferir a versão do SQLite do Python do Windows.
6. [ ] Com o ADR aceito, implementar a etapa 1 e atualizar `AGENTS.md`, `INDEX.md` e `CHANGELOG.md` no mesmo ato.
7. [ ] Avaliar o portão da etapa 2 com as medições.

## Fontes

- Código e banco do repositório, conferidos em 2026-11-25: `pipeline/indexar_busca.py`, `pipeline/buscar.py`, `pipeline/servir.py`, `viz/js/busca.js`, esquema e contagens de `viz/data/busca.sqlite` (sem leitura de texto de trechos).
- Documento do projeto "Mental Surface: o que adotar do ecossistema open source em novembro de 2026". As afirmações marcadas [V] nele não foram reverificadas aqui.
