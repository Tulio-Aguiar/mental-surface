# Instruções para agentes — Mental Surface

Estas regras valem para Claude, ChatGPT, Cursor, Codex e qualquer agente que leia ou altere este repositório. A governança documental está em [docs/README.md](docs/README.md). O uso operacional do pipeline está no [README.md](README.md).

## Doutrina do corpus

O corpus é registro. A geometria se revela a partir dos textos de origem. Um agente não edita, não apaga e não reescreve um arquivo em `corpus/` por juízo de valor, de qualidade ou de tema.

A separação por origem é estrutural:

| Corpo | Pasta | O que entra |
|---|---|---|
| Pensamento solitário | `corpus/personal_brain/` | Texto sem interlocutor de IA |
| Diálogo com Claude | `corpus/brain_with_claude/` | Export do Claude, identidade por uuid |
| Diálogo com outras IAs | `corpus/brain_with_others/` | Export do ChatGPT, identidade por uuid |
| União | `psi_connections` | Não é pasta. `gerar_corpus.py` lê as três pastas acima |

Conversa utilitária permanece no corpus. Ruído de pares se trata em `pipeline/identificar_pares.py` e em `pipeline/seeds_config.json`, sobre o resultado, sem retirar a fonte.

Nomes de arquivo do corpus ficam como estão, inclusive mojibake. `seeds_config.json` e o campo `arquivo` dos nós dependem desses nomes.

## Privacidade

`corpus/`, `exports/`, `viz/data/<corpo>/`, `viz/data/busca.sqlite` e `rascunhos/` estão fora do Git. São dados pessoais.

- Não publique, não faça push e não copie esses dados para outro serviço por iniciativa própria.
- Não cole trechos do corpus, de exports ou da memória externa em canais externos além do mínimo que Túlio pediu na conversa atual.
- Não traga a memória externa para dentro de `corpus/` nem para dentro deste repositório.
- `ingerir_export.py` sem `--gravar` só simula. `--gravar` e `gerar_corpus.py` sobrescrevem dados pessoais: exigem pedido explícito de Túlio na conversa atual e backup antes.

## Calibração

Parâmetros que mudam a geometria ou os pares ficam estáveis até Túlio decidir o contrário. Mudança de parâmetro ou de modelo entra no [docs/CHANGELOG.md](docs/CHANGELOG.md) no mesmo ato.

Referência vigente, registrada no [README.md](README.md) em 2026-11-19:

- Modelo `sentence-transformers/all-MiniLM-L6-v2`
- UMAP `random_state=42`, `n_components=3`, `n_neighbors=10`, `min_dist=0.1`
- Pares: limiar, penalidade e bônus no topo de `pipeline/identificar_pares.py`; seeds em `pipeline/seeds_config.json` (fora do Git)

O escrutínio qualitativo usa a skill `.cursor/skills/escrutinio-mental/`. Antes de um lote, leia `references/PARAMETROS.md`. O progresso se acrescenta ao fim de `references/PROGRESSO.md`. A retomada está em `RETOMAR.md`. A skill está fora do Git (`.cursor/` ignorado).

## O que registrar

O Git cobre o código. O [docs/CHANGELOG.md](docs/CHANGELOG.md) cobre o que o Git não alcança: ingestão, regeneração de `viz/data`, mudança de parâmetro e mudança de modelo.

Conflito entre fontes, ou entre um documento e o estado do disco, vai para [docs/DIVERGENCIAS.md](docs/DIVERGENCIAS.md) com estado `aberta`. O agente não escolhe o vencedor. ID de divergência é permanente.

O [docs/INDEX.md](docs/INDEX.md) mapeia código, dados e documentos de projeto. Não descreve documentos do corpus e não atribui tema, gênero ou categoria a uma conversa.

## Memória externa

A memória pessoal fica na pasta irmã, fora deste repositório:

`../claude-memory-2026-11-23/`

A governança dela é própria: `../claude-memory-2026-11-23/AGENTS.md` e `../claude-memory-2026-11-23/aruanda-memory/`.

Um agente aberto só em `Mental Surface/` não enxerga essa pasta. A leitura por caminho relativo depende de Túlio abrir as duas raízes ou autorizar o caminho nesta conversa. O nome `claude-memory-2026-11-23` aguarda decisão de Túlio (ADR-001, ação 5). Se o nome mudar, esta seção e o CHANGELOG mudam juntos.

## Ordem de leitura

| Situação | Primeiro | Depois |
|---|---|---|
| Qualquer tarefa neste repositório | este arquivo | [docs/INDEX.md](docs/INDEX.md) |
| Rodar pipeline ou abrir o mapa | [README.md](README.md) | [docs/instruçõesDeUso.md](docs/instruçõesDeUso.md) |
| Afirmar um fato de documentação | [docs/DIVERGENCIAS.md](docs/DIVERGENCIAS.md) | o documento citado na ficha |
| Ingerir, regenerar, mudar parâmetro ou modelo | [docs/CHANGELOG.md](docs/CHANGELOG.md) | o script em `pipeline/` |
| Escrutínio de um lote | `PARAMETROS.md` da skill | `PROGRESSO.md` da skill |
| Contexto pessoal fora do corpus | autorização de Túlio | `../claude-memory-2026-11-23/` |
