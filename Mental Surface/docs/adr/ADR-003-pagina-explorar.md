# ADR-003: Página Explorar para leitura expandida de conversas e textos

**Status:** Aceito
**Data:** 2026-11-30 · revisado em 2026-12-02
**Decisor:** Túlio
**Relaciona-se com:** ADR-002 (busca por trechos com FTS5)

## Contexto

O painel lateral da superfície 3D exibe o conteúdo de um nó como bloco único de texto, adequado para reconhecimento rápido e insuficiente para leitura longa. Conversas de duas horas, com mudanças de assunto no meio, pedem um ambiente próprio: coluna de leitura, separação visível entre quem fala, navegação por turnos e pontos de entrada estáveis para trechos específicos.

O material de entrada chega hoje em três formas. As conversas do Claude existem em `exports/claude-AAAA-MM-DD.json`, com `chat_messages` já separados por `sender`, e em `.md` com nome `AAAA-MM-DD_uuid8_slug.md`. As conversas do ChatGPT existem no `conversations.json`, cuja árvore `mapping` exige reconstrução linear, e em `.md` no `brain_with_others`. Os textos do Personal Brain são documentos de autoria única, sem turnos.

Os `.md` de conversa convivem com pelo menos duas convenções de marcação de turno no código já escrito: `**Túlio**` / `**Claude**` separados por `---` no `Converter_json_para_md.py` e `## User` / `## Assistant` nos scripts de quebra temática. Qualquer leitor que dependa dessas marcas herda essa instabilidade.

O escopo desta decisão abrange três origens: conversas do Claude, conversas do ChatGPT e textos do Personal Brain. O PsiConnections entra por herança, porque seus nós apontam para documentos dessas mesmas origens.

## Decisão

1. Um botão **Explorar** no cabeçalho do painel lateral abre `viz/explorar.html?corpo=<corpo>&id=<id>` numa aba nova, mantendo intacto o estado da cena 3D.
2. A página Explorar tem HTML, CSS e JS próprios (`explorar.html`, `explorar.css`, `explorar.js`), sem herdar estilos do `index.html`.
3. A pipeline ganha o script `pipeline/gerar_explorar.py`, que produz um arquivo normalizado por documento em `viz/data/explorar/<corpo>/<id>.json`, lido sob demanda pela página. O `nodes.json` permanece leve.
4. As conversas do Claude e do ChatGPT são normalizadas a partir dos exports JSON, que são a fonte de verdade dos turnos. Os textos do Personal Brain são lidos dos `.md`, com seções derivadas dos cabeçalhos.
5. Um único formato atende às três origens: todo documento é uma sequência de turnos. O texto do Personal Brain é um documento com um turno de papel `autor`.
6. Cada parágrafo recebe âncora estável no formato `#t03-p02`, exibida como `§T03.P02`. Essa âncora é o ponto de encontro com a busca do ADR-002: um resultado de busca abre o Explorar já no trecho. A segmentação que produz essa âncora vive num único módulo Python, compartilhado pela busca e pelo Explorar (ver "Regra de segmentação"). O navegador nunca segmenta: recebe os parágrafos prontos.
7. O layout segue a referência visual das páginas de conversa do Claude: fundo creme quente, coluna central de leitura, mensagens do usuário em bloco arredondado, respostas sem moldura em tipografia serifada, menu flutuante recolhível à esquerda. A identidade é própria do Mental Surface, com tokens próprios e fontes abertas, sem logotipo nem marca de terceiros.
8. As funções do menu lateral ficam fora desta decisão e serão definidas em ADR posterior. O mockup reserva os espaços.

### Contrato de dados `ms.explorar/1`

```json
{
  "schema": "ms.explorar/1",
  "id": "ab12cd34",
  "corpo": "brain_with_claude",
  "origem": "claude",
  "tipo": "conversa",
  "titulo": "Título da conversa",
  "arquivo_md": "2026-11-23_ab12cd34_slug.md",
  "criado_em": "2026-11-23T14:02:00Z",
  "atualizado_em": "2026-11-23T16:40:00Z",
  "segmentacao_versao": 1,
  "ramo_principal": "mais_recente",
  "turnos": [
    {
      "id": "t01",
      "uuid": "3f2a9c10-…",
      "papel": "usuario",
      "autor": "Túlio",
      "quando": "2026-11-23T14:02:00Z",
      "paragrafos": [
        { "n": 1, "h": "a91c03fe", "md": "Primeiro parágrafo em markdown." },
        { "n": 2, "h": "07bd52e1", "md": "Segundo parágrafo." }
      ]
    },
    {
      "id": "t02",
      "uuid": "8b77e4d2-…",
      "papel": "assistente",
      "autor": "Claude",
      "quando": "2026-11-23T14:02:40Z",
      "paragrafos": [
        { "n": 1, "h": "c4e8a2b9", "md": "Resposta em markdown." }
      ]
    }
  ],
  "vizinhos": [
    { "corpo": "brain_with_claude", "id": "9f8e7d6c", "titulo": "Outra conversa", "similaridade": 0.74 }
  ]
}
```

Valores admitidos: `origem` ∈ {`claude`, `chatgpt`, `personal`}; `tipo` ∈ {`conversa`, `documento`}; `papel` ∈ {`usuario`, `assistente`, `autor`}. `ramo_principal` ∈ {`ativo`, `mais_recente`, `unico`}, com `unico` para conversas sem ramificação e para documentos do Personal Brain. O campo `vizinhos` é opcional e reaproveita as arestas já calculadas pela pipeline. O campo `ramos_alternativos` é opcional e só existe em conversas ramificadas:

```json
"ramos_alternativos": [
  {
    "id": "r1",
    "diverge_de": "3f2a9c10-…",
    "ponta": "e51d07aa-…",
    "turnos": [
      { "id": "r1.t03", "uuid": "…", "papel": "usuario", "autor": "Túlio", "quando": "…", "paragrafos": [] }
    ]
  }
]
```

Identificadores: Claude usa o `uuid8` do nome de arquivo; ChatGPT usa os oito primeiros caracteres do UUID registrado no frontmatter; Personal Brain, e qualquer arquivo legado sem UUID, usa os oito primeiros caracteres do SHA-1 do caminho relativo do `.md` dentro do corpo, com `"id_origem": "caminho"` no JSON para marcar o fallback. O `id` posicional dos nós no mapa nunca identifica documento.

### Regra de segmentação (versão 1)

Um único módulo, `pipeline/segmentacao.py`, transforma o markdown de cada turno em parágrafos. O `gerar_explorar.py` e o indexador da busca importam o mesmo módulo, e os dois gravam `segmentacao_versao`. Versões divergentes entre os JSON do Explorar e o banco da busca obrigam a regenerar ambos.

1. Normalização: `\r\n` vira `\n`, espaços no fim da linha saem, três ou mais linhas em branco viram uma.
2. A unidade é o bloco separado por linha em branco, fora de blocos de código.
3. Bloco de código cercado (```` ``` ````), tabela e lista contígua contam, cada um, como um parágrafo inteiro.
4. Cabeçalho (`#`, `##` …) é parágrafo próprio.
5. Turnos vazios, sem texto depois da extração, são descartados antes da numeração, pela mesma regra nos dois consumidores.
6. `h` é o SHA-1 do texto normalizado do parágrafo, em oito caracteres.

### Endereço e resolução

O rótulo `§T03.P02` e o fragmento `#t03-p02` são a forma legível. A busca grava, para cada trecho, o trio completo: `uuid` do turno, `n` do parágrafo e `h`. A URL produzida pela busca carrega `#t03-p02&h=07bd52e1`. Ao abrir, o Explorar resolve nesta ordem: o parágrafo `n` do turno cujo `uuid` corresponde e cujo `h` confere; senão, o parágrafo com o mesmo `h` em qualquer turno da conversa; senão, o início do turno `t03`, com aviso discreto de que o trecho mudou.

### Conversas editadas

Os dois exports guardam ramos (verificado em 02/12/2026). O ChatGPT declara o ramo ativo; o Claude permite reconstruir os ramos sem marcar qual estava ativo. O contrato registra essa diferença no campo `ramo_principal` do documento: `"ativo"` no ChatGPT, `"mais_recente"` no Claude.

**ChatGPT.** O ramo principal é o caminho de `current_node` até a raiz, seguido pelo campo `parent` e depois invertido. A lista `children` está ausente nos nós do backup atual e nunca é usada; os filhos, quando necessários, são reconstruídos a partir de `parent`. A data das pontas não decide o ramo: em 3 das 74 conversas ramificadas, o ramo ativo termina numa ponta mais antiga que a de outro ramo.

**Claude.** O ramo principal é o caminho que sobe por `parent_message_uuid` a partir da ponta mais recente por `created_at`, até a raiz. A raiz é a mensagem cujo pai é `null` ou o sentinela `00000000-0000-4000-8000-000000000000`. A ordem do array `chat_messages` nunca é usada como sequência: nas 78 conversas ramificadas, o array mistura mensagens de ramos diferentes. A seleção é rotulada como ramo mais recente, sem atribuir a ela o estado de ramo ativo.

**Ramos alternativos.** Os ramos fora do principal são guardados no campo opcional `ramos_alternativos`, cada um com o `uuid` da mensagem onde diverge, o `uuid` da sua ponta e somente os turnos que não compartilha com o ramo principal. Esses turnos recebem identificadores próprios (`r1.t03`, `r1.t04` …) e ficam fora da numeração principal, de modo que a existência de um ramo nunca desloca os endereços `§Txx.Pyy` do ramo principal. Na raiz, uma divisão sob o sentinela (primeira mensagem editada) gera ramo alternativo desde `t01`.

**Identidade.** Cada turno guarda o `uuid` da mensagem de origem nos dois sistemas. A busca resolve primeiro pelo `uuid` e pelo `h`, e só então pela posição; uma renumeração visual nunca faz a busca abrir outro trecho.

Quando uma conversa é reingerida e a versão anterior vai para `_historico/`, os endereços antigos continuam resolvíveis pelo `h` sempre que o parágrafo sobreviveu à edição.

## Opções consideradas

### Opção A: ler e interpretar os `.md` no navegador

| Dimensão | Avaliação |
|---|---|
| Complexidade | Baixa no início, crescente com cada convenção de marcação |
| Custo | Nenhum passo novo na pipeline |
| Escalabilidade | Limitada pela fragilidade do parser |
| Familiaridade | Alta |

**Prós:** sem script novo; os `.md` já estão servidos pelo servidor local.
**Contras:** duas convenções de turno coexistem; datas por mensagem se perdem; o parser vive no JS do cliente e cada mudança de formato quebra a leitura.

### Opção B: arquivo normalizado por documento, gerado pela pipeline (escolhida)

| Dimensão | Avaliação |
|---|---|
| Complexidade | Média: um script Python novo, reaproveitando os extratores existentes |
| Custo | Um passo a mais no ciclo de regeneração |
| Escalabilidade | Boa: carga sob demanda, um arquivo por documento |
| Familiaridade | Alta: mesma lógica dos conversores atuais |

**Prós:** turnos e datas fiéis à fonte; um único renderizador para as três origens; contrato versionado; compatível com hospedagem estática.
**Contras:** duplica conteúdo em disco; exige rodar o script após cada ingestão.

### Opção C: ler direto do banco SQLite da busca (ADR-002) via sql.js

| Dimensão | Avaliação |
|---|---|
| Complexidade | Alta: WASM no navegador e esquema ainda em proposta |
| Custo | Dependência de um componente que ainda não existe |
| Escalabilidade | Boa a longo prazo |
| Familiaridade | Baixa |

**Prós:** fonte única para busca e leitura.
**Contras:** acopla o Explorar a uma decisão ainda proposta; atrasa a entrega.

## Análise das trocas

A Opção B isola a instabilidade dos formatos de origem dentro da pipeline, onde os conversores já vivem e onde Python tem acesso direto aos exports. O navegador recebe estrutura pronta e se ocupa apenas de apresentar. A duplicação em disco tem custo irrelevante na escala atual, perto de mil documentos. A Opção C permanece como horizonte de convergência: quando o banco do ADR-002 existir, `gerar_explorar.py` pode passar a ler dele, mantido o contrato `ms.explorar/1`, sem alteração na página.

A abertura em aba nova preserva a cena 3D, cuja reconstrução já mostrou fragilidade de inicialização (`setTimeout` em `loadSessionFromStorage`). É decisão reversível.

## Consequências

- A leitura longa ganha ambiente próprio, e o painel lateral volta à função de reconhecimento rápido.
- As âncoras `§Txx.Pyy` tornam qualquer trecho endereçável por URL, base para a busca, para citações entre conversas e para o método de escrita por vizinhança.
- O ciclo de regeneração passa a incluir `gerar_explorar.py`.
- Os arquivos em `viz/data/explorar/` carregam o conteúdo integral do corpus. Na publicação na Vercel, essa pasta precisa ficar atrás da autenticação prevista.
- A numeração de parágrafos depende da segmentação do markdown, agora fixada no módulo compartilhado e versionada.
- O `nodes.json` atual carrega conteúdo textual. O Explorar nada acrescenta a esse peso; o emagrecimento do `nodes.json` é decisão separada, fora deste ADR.

## Verificado em 02/12/2026 (leitura do DOTS)

- ChatGPT: 1.095 dos 1.096 `.md` trazem o UUID completo no frontmatter e correspondem ao export. Um arquivo legado está sem UUID e segue a regra de fallback por caminho.
- Claude: os 1.015 `.md` atuais têm correspondência no export mais recente.
- Formato do ChatGPT: o backup oficial é fragmentado, de `conversations-000.json` a `conversations-010.json`. O extrator lê o conjunto por padrão `conversations-*.json`. O `exports/conversations.json` do projeto é cópia idêntica do export do Claude de 29/11 e não serve como fonte do ChatGPT.
- Ramos no Claude (`exports/claude-2026-11-29.json`): 1.583 conversas, 6 vazias, 21.553 mensagens, todas com `parent_message_uuid` presente; 78 conversas ramificadas (64 sob mensagem real, 13 sob o sentinela, 1 nos dois níveis); nenhum campo de ramo ativo.
- Ramos no ChatGPT: 1.100 conversas, todas com `current_node` válido apontando para uma ponta; 74 ramificadas, reconstruídas pelo campo `parent`.
- PsiConnections: os nós registram `source` e `arquivo`. O botão Explorar resolve o corpo de origem pelo `source` e o `id` pelo frontmatter ou nome do arquivo apontado.

## Divergências registradas, fora do escopo deste ADR

- A busca e o PsiConnections enxergam 222 arquivos do ChatGPT; o mapa Brain with Others tem 1.096 nós. O Explorar é gerado a partir das fontes de cada corpo e cobre os 1.096; a atualização da busca e do PsiConnections segue decisão própria.
- Duplicata `exports/conversations.json`: renomeada para `exports/claude-2026-11-29.json` em 02/12/2026.

## Itens de ação

1. [ ] Validar o mockup do layout: https://claude.ai/artifact/1bJsUEMuoAYGNbFtWTJVrh
2. [ ] Escrever `pipeline/segmentacao.py` com testes sobre casos reais (código, lista, tabela, conversa editada).
3. [ ] Escrever `pipeline/gerar_explorar.py` com os três extratores e o contrato `ms.explorar/1`, importando a segmentação.
4. [ ] Criar `viz/explorar.html`, `explorar.css` e `explorar.js` com renderização via `marked` + `DOMPurify` e realce de código via `highlight.js`.
5. [ ] Adicionar o botão Explorar no painel do `main.js`.
6. [ ] Registrar o novo passo no manual de atualização e no CHANGELOG.
7. [ ] Abrir ADR posterior para as funções do menu lateral.
