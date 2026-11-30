MENTAL SURFACE — DIRETRIZ DE PROJETO v2.0

INTENÇÃO CENTRAL
Mental Surface é um sistema pessoal de cartografia do pensamento. O objetivo é transformar dois corpus distintos — pensamentos pessoais e conversas com Claude — em superfícies navegáveis em 3D, onde a distância entre os nós codifica proximidade semântica real, detectada por modelo de linguagem, sem categorização manual prévia.

O projeto parte de uma premissa simples: o pensamento tem geometria. Essa geometria existe antes de qualquer organização consciente. Mental Surface a torna visível — em duas superfícies separadas, cada uma com sua própria textura e arquitetura interna.

-----

OS DOIS CORPOS

Personal Brain
Material de autoria própria produzido sem interlocutor: notas, poesias, textos filosóficos, aforismos, fragmentos, análises, vivências. Pensamento solitário, emocional, não linear. Fontes: Obsidian (.md), Notion (.md exportado), Word (.docx convertido), lista de distribuição WhatsApp (.txt extraído e convertido para .md).

Brain with Claude
Conversas selecionadas com Claude, escolhidas por relevância e densidade intelectual. Pensamento em diálogo — mais articulado, produzido sob pressão de interlocução. Entrada por curadoria manual: o usuário seleciona quais conversas integram o corpus, exporta como .md e adiciona à pasta correspondente.

A separação preserva a natureza distinta de cada material e permite comparação entre as duas superfícies: quais ideias aparecem nos dois corpos, quais existem apenas num deles, onde as geometrias convergem e onde divergem.

-----

OS DOIS CORPOS

Personal Brain
Material de autoria própria produzido sem interlocutor: notas, poesias, textos filosóficos, aforismos, fragmentos, análises, vivências. Pensamento solitário, emocional, não linear. Fontes: Obsidian (.md), Notion (.md exportado), Word (.docx convertido), lista de distribuição WhatsApp (.txt extraído e convertido para .md).

Brain with Claude
Conversas selecionadas com Claude, escolhidas por relevância e densidade intelectual. Pensamento em diálogo — mais articulado, produzido sob pressão de interlocução. Entrada por curadoria manual: o usuário seleciona quais conversas integram o corpus, exporta como .md e adiciona à pasta correspondente.

A separação preserva a natureza distinta de cada material e permite comparação entre as duas superfícies: quais ideias aparecem nos dois corpos, quais existem apenas num deles, onde as geometrias convergem e onde divergem.

-----

CORPUS DE ORIGEM

Personal Brain — quatro fontes:
— Obsidian: notas em .md, estrutura de arquivos local
— Notion: notas em .md exportadas por página
— Word: poesias e textos filosóficos em .docx, a converter para .md
— WhatsApp: lista de distribuição de aforismos de autoria própria, exportada como .txt e convertida para .md via script Python

Brain with Claude — uma fonte:
— Conversas exportadas manualmente do projeto Mental Surface no Claude, selecionadas por importância, convertidas para .md

Todo o corpus é unificado por corpo antes de qualquer processamento. Nenhum material é editado ou curado semanticamente antes da pipeline — a geometria resultante deve refletir o pensamento como foi produzido.

-----

PIPELINE TÉCNICA
(aplicada independentemente a cada corpo)

01 — Coleta e normalização: todos os arquivos convertidos para .md limpo numa pasta única por corpo. Script Python para extrair mensagens de autoria própria do export do WhatsApp.

02 — Embedding: cada nota convertida em vetor de alta dimensão via modelo de linguagem (sentence-transformers local ou API compatível). A escolha do modelo afeta a geometria resultante.

03 — Redução dimensional: vetores projetados em 3D via UMAP, preservando estrutura local. Saída em CSV de nós (coordenadas, rótulo, cluster) e arestas (pares por similaridade).

04 — Visualização 3D: grafo renderizado no browser via Three.js. Três topologias navegáveis por corpo: centralizada (tudo orbita a ideia-núcleo), descentralizada (clusters temáticos em esfera de Fibonacci), distribuída (vizinhança pura sem hierarquia imposta).

05 — Interação: navegação por mouse e trackpad na versão base. Camada opcional de rastreamento de mãos via MediaPipe no browser como extensão futura.

-----

INTERFACE DE ACESSO

Uma tela de entrada unifica os dois corpos sob o nome Mental Surface. Dois acessos distintos:

— Personal Brain: superfície do pensamento solitário
— Brain with Claude: superfície do pensamento em diálogo

Cada acesso abre a visualização 3D do corpo correspondente, com alternância entre as três topologias disponível dentro de cada superfície.

-----

PRINCÍPIOS DE DESIGN

— A visualização não impõe categorias: ela revela as que já existem nos dados.
— O sistema roda inteiramente no browser, sem dependência de software proprietário ou instalação local além de Python para a pipeline de dados.
— Nenhum nó é editado ou removido por julgamento de valor. Fragmentos inacabados, aforismos breves e textos longos têm peso equivalente no espaço semântico.
— O projeto é incremental: o corpus cresce com o tempo, e a geometria é regenerada periodicamente para incorporar novas notas e conversas.
— Os dois corpos permanecem separados e nunca são mesclados num único espaço vetorial.

-----

ESTADO ATUAL
Projeto em fase de definição de arquitetura. Próximo passo imediato: extração e limpeza do export do WhatsApp, seguida de unificação do Personal Brain em pasta local.

Skills pertinentes deste projeto: código da pipeline, embeddings ou visualização Three.js ativa protocolo-aruanda-dev; decisão de arquitetura ativa engineering:architecture; exportação de conversas para o corpus Brain with Claude ativa encapsular-conversa; conversão de textos em Word ativa docx; erro ou stack trace ativa engineering:debug; demais tarefas seguem sem skill.
