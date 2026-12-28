# Mental Surface

Transforma corpus de texto em superfícies 3D no navegador.

Regras para agentes: [AGENTS.md](AGENTS.md). Mapa de código, dados e documentos, histórico de dados e divergências: [docs/README.md](docs/README.md).

```
corpus/<corpo>/*.md            texto de origem (não versionado)
exports/                       exports brutos do Claude/ChatGPT (não versionado)
pipeline/                      Python 3.12 (sentence-transformers all-MiniLM-L6-v2 + UMAP)
  comum.py                     caminhos, frontmatter, limpeza, cosseno (compartilhado)
  ingerir_export.py            exports do Claude e do ChatGPT -> corpus/<corpo> (identidade por uuid; adaptadores)
  gerar_corpus.py              corpo -> viz/data/<corpo>/{nodes,edges}.json + embeddings.npy
  identificar_pares.py         pares genuínos de psi_connections -> pares.json (seeds_config.json)
  segmentacao.py               markdown de um turno -> parágrafos (regra versionada do ADR-003)
  gerar_explorar.py            corpus + exports -> viz/data/explorar/ (contrato ms.explorar/1)
viz/index.html, css/, js/      visualização Three.js (js/hand/: controle por mãos)
viz/explorar.{html,css,js}     página de leitura de um documento (bibliotecas em viz/vendor/)
viz/data/<corpo>/              só dados gerados (não versionado)
docs/                          documentação e transcrições históricas
_arquivo_auditoria/            material arquivado na limpeza (não versionado; ver docs/limpeza_2026-11-19.md)
```

Corpos: `personal_brain`, `brain_with_claude`, `brain_with_others`, `psi_connections` (união dos três).

## Uso (a partir de `pipeline/`, com o venv ativo)

```bash
python ingerir_export.py claude  ../exports/claude-AAAA-MM-DD.json            # simulação (seguro)
python ingerir_export.py claude  ../exports/claude-AAAA-MM-DD.json --gravar   # grava corpus e índices
python ingerir_export.py chatgpt ../exports/chatgpt-AAAA-MM-DD.json           # simulação; aceita arquivo, conversations-NNN.json ou pasta de JSONs
python gerar_corpus.py <corpo>                                        # sobrescreve viz/data/<corpo>/
python identificar_pares.py                                           # sobrescreve pares.json
```

Visualização: `cd viz && python -m http.server 8000` e abrir http://localhost:8000.

Atenção: `gerar_corpus.py` e `--gravar` sobrescrevem dados pessoais; faça backup antes.
Não renomeie arquivos de `corpus/` com caracteres estranhos (mojibake): `seeds_config.json` e o campo `arquivo` dos nodes dependem desses nomes.

### Dados da página Explorar (ADR-003)

Depois de ingerir um export ou de regenerar um corpo, rode também (a partir de `Mental Surface/`):

```bash
python pipeline/gerar_explorar.py --backup-chatgpt "<pasta com conversations-000.json e seguintes>"
```

O script lê `corpus/`, o `exports/claude-*.json` de nome mais recente, o backup do ChatGPT e as arestas de
`viz/data/`. Escreve só em `viz/data/explorar/`, que contém o texto integral do corpus e fica fora do Git.
No lugar de `--backup-chatgpt`, pode-se definir `MS_BACKUP_CHATGPT`. Sem esse passo, o botão Explorar não
aparece nos documentos novos. Mensagem do Claude sem texto no export mais recente é preenchida a partir dos
`claude-*.json` anteriores: não apague os exports antigos de `exports/`.

## Ambiente que afeta os números

Regenerações em ambientes diferentes podem mudar casas decimais (ex.: um par de `pares.json` com
`score_raw` 0.7049 num ambiente e 0.705 noutro, por ruído de ~5e-8 num valor próximo de 0.70495).
Ambiente de referência (2026-11-19, Windows 11, CPU, `pipeline/venv`):

| Componente | Versão |
|---|---|
| Python | 3.12.8 |
| numpy | 2.4.4 |
| scikit-learn | 1.8.0 |
| torch | 2.11.0 |
| sentence-transformers | 5.4.0 |
| umap-learn | 0.5.12 |
| transformers / scipy / numba | 5.5.3 / 1.17.1 / 0.65.0 |
| Modelo | `sentence-transformers/all-MiniLM-L6-v2`, revisão `1110a243fdf4706b3f48f1d95db1a4f5529b4d41` |
| SHA-256 de `model.safetensors` | `53aa51172d142c89d9012cce15ae4d6cc0ca6895895114379cacb4fab128d9db` (idêntico na revisão `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, em cache desde 2026-04) |
| UMAP | `random_state=42`, `n_components=3`, `n_neighbors=10`, `min_dist=0.1` |

Nesse ambiente, `gerar_corpus.py` reproduz bit a bit `nodes.json`, `edges.json` e `embeddings.npy` de
`brain_with_claude` e `psi_connections`. Para registrar o ambiente: `pip freeze` dentro do venv.
