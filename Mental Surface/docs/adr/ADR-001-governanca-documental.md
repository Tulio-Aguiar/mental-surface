# ADR-001: Camada de governança documental em Markdown

**Status:** Proposto
**Data:** 2026-11-25
**Decisor:** Túlio

Ação 1 executada em 2026-11-25: a camada foi criada a partir deste texto. O status permanece proposto até Túlio marcá-lo aceito.

## Contexto

O Mental Surface acumulou quatro corpora, dezenas de scripts e três arquivos de acompanhamento (`PROGRESSO.md`, `RETOMAR.md`, `PARAMETROS.md`). O Git registra o código, e os eventos de dados (ingestões, regenerações, mudanças de parâmetro e de modelo) ficam sem registro cronológico. A documentação de projeto (Diretriz v2.0, Relatório de 11/04/2026) diverge do estado operacional em pontos verificáveis. Vários agentes de IA operam sobre o projeto sem um conjunto único de regras.

A ideia do Aruanda Memory (AGENTS, INDEX, CHANGELOG, DIVERGENCIAS) oferece um padrão para esse problema. O Mental Surface tem uma doutrina própria de intocabilidade da fonte e separação por origem, que o padrão original não prevê.

## Decisão

Adotar uma camada de governança em Markdown, adaptada: `AGENTS.md` na raiz e, em `docs/`, README, INDEX, CHANGELOG e DIVERGENCIAS. O INDEX mapeia código, dados e documentos, sem descrever documentos do corpus. O CHANGELOG cobre eventos de dados. DIVERGENCIAS registra conflitos entre fontes e entre documentação e estado real.

A memória pessoal (`claude-memory-2026-11-23/`) permanece como pasta irmã de `Mental Surface/` dentro da pasta-mãe `Mentalist/`, com governança própria. O Mental Surface a referencia por caminho relativo e a mantém fora de `corpus/` e fora do repositório.

## Opções consideradas

### Opção A: adotar o Aruanda Memory sem adaptação

| Dimensão | Avaliação |
|---|---|
| Complexidade | Média |
| Custo | Manutenção de índice com descrição e palavras-chave por documento |
| Aderência à doutrina | Baixa |

Vantagens: padrão pronto. Custos: o índice semântico por documento duplica o que a futura base SQLite oferece, exige descrição interpretativa de cada documento (categorização manual) e cresce a cada ingestão.

### Opção B: governança adaptada (escolhida)

| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa |
| Custo | Quatro documentos curtos mais um AGENTS.md |
| Aderência à doutrina | Alta |

Vantagens: preenche a lacuna de histórico de dados, centraliza regras para agentes, torna visíveis as divergências de documentação. Custos: exige disciplina de atualização do CHANGELOG.

### Opção C: manter apenas PROGRESSO, RETOMAR e PARAMETROS

| Dimensão | Avaliação |
|---|---|
| Complexidade | Nenhuma |
| Custo | Nenhum agora |
| Aderência à doutrina | Alta |

Vantagens: nenhuma mudança. Custos: segue sem histórico de dados, sem regras únicas para agentes e sem registro de divergências.

## Análise de trade-offs

A Opção B retém o que o padrão oferece de melhor (regras para agentes, histórico, registro de conflitos) e descarta o índice por documento, que contradiria o princípio de não impor categorias. O Git cobre o código e o CHANGELOG cobre o que o Git não alcança.

## Consequências

- Agentes passam a ter ponto de entrada único e regras explícitas sobre corpus, privacidade e calibração.
- As divergências entre Diretriz, Relatório e estado real ficam visíveis e aguardam decisão de Túlio. A Diretriz v2.0 provavelmente será revisada a partir delas.
- A busca por conversas pontuais, prioridade do projeto, permanece no plano de evolução (SQLite por corpo com FTS5) e ganha, quando existir, o papel de índice do corpus.
- A memória pessoal fica fisicamente fora do repositório, o que reduz o risco de exposição por erro de `.gitignore`. Agentes que abrem apenas `Mental Surface/` não enxergam a memória e, quando precisarem dela, Túlio abre as duas raízes (workspace multi-raiz) ou autoriza a leitura por caminho relativo.
- Mapear a memória como superfície fica como decisão futura, por cópia datada em um corpo novo, com a pasta de origem intacta, e exigiria ADR próprio.
- Será necessário revisitar este ADR quando a base SQLite existir.

## Ações

1. [x] Criar a camada de governança com o prompt de implementação. Executada em 2026-11-25. Arquivos: `AGENTS.md`, `docs/README.md`, `docs/INDEX.md`, `docs/CHANGELOG.md`, `docs/DIVERGENCIAS.md`, este ADR.
2. [ ] Túlio decidir cada divergência aberta e registrar a decisão em DIVERGENCIAS.md.
3. [ ] Atualizar a Diretriz do projeto conforme as decisões.
4. [ ] Reavaliar este ADR quando a base SQLite por corpo estiver implementada.
5. [ ] Túlio decidir se renomeia `claude-memory-2026-11-23` para um nome estável. Em caso afirmativo, atualizar a seção "Memória externa" do `AGENTS.md` e registrar no CHANGELOG.
