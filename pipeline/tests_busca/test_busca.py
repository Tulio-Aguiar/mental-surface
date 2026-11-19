"""Testes da busca textual. Usam apenas as fixtures fictícias de ./fixtures."""
import json
import sqlite3
from pathlib import Path

import pytest

import buscar as B
import indexar_busca as I

FIXTURES = Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(scope="module")
def banco(tmp_path_factory):
    caminho = tmp_path_factory.mktemp("busca") / "busca.sqlite"
    I.indexar(FIXTURES, caminho, trigram=True)
    return caminho


def arquivos(res):
    return {r["arquivo"] for r in res}


def test_acento_debito_acha_debito(banco):
    res = B.buscar(banco, "debito")
    assert "2024-03-12_a1b2c3d4_planejamento-financeiro.md" in arquivos(res)
    assert "«débito»" in res[0]["snippet"]


def test_acento_inverso_e_caixa(banco):
    assert arquivos(B.buscar(banco, "DÉBITO")) == arquivos(B.buscar(banco, "debito"))


def test_frase_exata(banco):
    assert len(B.buscar(banco, '"débito automático"')) == 1
    assert B.buscar(banco, '"automático débito"') == []


def test_prefixo(banco):
    res = B.buscar(banco, "sazon*")
    assert arquivos(res) == {"2024-03-12_a1b2c3d4_planejamento-financeiro.md"}
    assert B.buscar(banco, "sazon") == []  # sem * exige a palavra inteira


def test_filtro_corpo(banco):
    assert {r["corpo"] for r in B.buscar(banco, "aluguel")} == {"brain_with_others"}
    assert B.buscar(banco, "aluguel", corpo="personal_brain") == []
    assert {r["corpo"] for r in B.buscar(banco, "escada", corpo="personal_brain")} == {"personal_brain"}


def test_filtro_de_ate(banco):
    assert arquivos(B.buscar(banco, "reserva OR fermento OR roteiro", de="2024-07-01")) == {
        "2024-07-03_e5f6a7b8_receita-de-pao.md", "2025-01-20_c9d0e1f2_viagem-para-lisboa.md"}
    assert arquivos(B.buscar(banco, "reserva OR fermento OR roteiro", ate="2024-07-03")) == {
        "2024-03-12_a1b2c3d4_planejamento-financeiro.md", "2024-07-03_e5f6a7b8_receita-de-pao.md"}
    # ano e mês parciais: --ate 2024 inclui o ano inteiro
    assert "2024-07-03_e5f6a7b8_receita-de-pao.md" in arquivos(B.buscar(banco, "fermento", ate="2024"))
    assert B.buscar(banco, "fermento", ate="2024-06") == []


def test_filtro_de_ate_exclui_sem_data(banco):
    assert B.buscar(banco, "escada")  # personal_brain acha sem filtro de data
    assert B.buscar(banco, "escada", de="2000-01-01") == []


def test_data_invalida(banco):
    with pytest.raises(ValueError):
        B.buscar(banco, "escada", de="ontem")


def test_filtro_titulo(banco):
    res = B.buscar(banco, "mes OR contas OR reserva", titulo="PLANEJAMENTO")
    assert arquivos(res) == {"2024-03-12_a1b2c3d4_planejamento-financeiro.md"}
    assert B.buscar(banco, "estrelas", titulo="jardinagem") == []
    assert arquivos(B.buscar(banco, "estrelas", titulo="astronomia")) == {"2025-02-09_55ee66ff_estudo-de-astronomia.md"}
    assert B.buscar(banco, "samambaias", titulo="duvidas")  # sem acento acha "Dúvidas"


def test_historico_excluido_por_padrao(banco):
    assert B.buscar(banco, "obsoletaxyz") == []
    res = B.buscar(banco, "obsoletaxyz", historico=True)
    assert len(res) == 1 and res[0]["historico"] is True


def test_historico_nao_mistura_com_a_versao_atual(banco):
    res = B.buscar(banco, "planejamento", historico=True)
    assert sorted(r["historico"] for r in res) == [False, True]


def test_marcadores_nao_confundidos_com_negrito(banco):
    con = sqlite3.connect(banco)
    linhas = con.execute("SELECT papel, texto FROM trechos WHERE arquivo=? AND historico=0 ORDER BY ordem",
                         ("2024-03-12_a1b2c3d4_planejamento-financeiro.md",)).fetchall()
    papeis = [p for p, _ in linhas]
    assert papeis == ["usuario", "assistente", "assistente", "usuario"]  # turno longo dividido em 2
    assert all(len(t) <= I.LIMITE for _, t in linhas)
    # o parágrafo com **Claude** no meio da frase continua dentro do mesmo turno do assistente
    trecho = next(t for p, t in linhas if "negrito no meio" in t)
    assert "**Claude**" in trecho
    con.close()


def test_turnos_so_com_linha_exata():
    texto = "**Túlio**\nolá, **Claude** disse\n\n**Claude**\nresposta\n**Túlio** no meio da linha"
    assert I.turnos(texto, I.RE_CLAUDE) == [
        ("usuario", "olá, **Claude** disse"), ("assistente", "resposta\n**Túlio** no meio da linha")]


def test_turnos_chatgpt(banco):
    con = sqlite3.connect(banco)
    papeis = [r[0] for r in con.execute("SELECT papel FROM trechos WHERE arquivo=? ORDER BY ordem",
                                        ("2023-11-05_11aa22bb_duvidas-de-jardinagem.md",))]
    assert papeis == ["usuario", "assistente", "usuario"]
    data = con.execute("SELECT DISTINCT data FROM trechos WHERE arquivo=?", ("2023-11-05_11aa22bb_duvidas-de-jardinagem.md",)).fetchall()
    assert data == [("2023-11-05",)]
    con.close()


def test_personal_brain_sem_data_e_por_paragrafo(banco):
    con = sqlite3.connect(banco)
    linhas = con.execute("SELECT data, papel, texto FROM trechos WHERE corpo='personal_brain' "
                         "AND arquivo='ideias-sobre-memoria.md' ORDER BY ordem").fetchall()
    assert len(linhas) == 2
    assert all(d is None and p is None for d, p, _ in linhas)
    assert not any(t.startswith("#") for _, _, t in linhas)
    con.close()
    res = B.buscar(banco, "esquecimento")
    assert res[0]["data"] is None and res[0]["papel"] is None


def test_divisao_de_turno_longo():
    paragrafos = ["palavra " * 80 for _ in range(4)]  # ~640 caracteres cada
    partes = I.dividir("\n\n".join(paragrafos))
    assert len(partes) > 1
    assert all(len(p) <= I.LIMITE for p in partes)
    assert I.dividir("curto") == ["curto"]


def test_agrupado_por_conversa_e_max(banco):
    res = B.buscar(banco, "reserva")
    assert len(res) == len({(r["corpo"], r["arquivo"]) for r in res})
    assert res[0]["trechos"] >= 2  # "reserva" aparece em mais de um trecho da mesma conversa
    assert len(B.buscar(banco, "a* OR e* OR o*", maximo=2)) == 2


def test_consulta_com_caracteres_especiais_nao_quebra(banco):
    assert B.buscar(banco, 'débito (automático) "') is not None
    with pytest.raises(ValueError):
        B.buscar(banco, '*** ""')


def test_trigram_acha_trecho_de_palavra(banco):
    assert arquivos(B.buscar(banco, "bito autom", trigram=True)) == {"2024-03-12_a1b2c3d4_planejamento-financeiro.md"}


def test_cli_json(banco, capsys):
    assert B.main(["debito", "--banco", str(banco), "--json", "--max", "1"]) == 0
    dados = json.loads(capsys.readouterr().out)
    assert len(dados) == 1 and dados[0]["titulo"] == "Planejamento financeiro"


def test_cli_texto_e_erros(banco, capsys, tmp_path):
    assert B.main(["escada", "--banco", str(banco), "--corpo", "personal_brain"]) == 0
    saida = capsys.readouterr().out
    assert "s/ data" in saida and "«escada»" in saida
    assert B.main(["escada", "--banco", str(tmp_path / "nao_existe.sqlite")]) == 2


def test_reindexar_reconstroi_do_zero(tmp_path):
    saida = tmp_path / "b.sqlite"
    n1 = I.indexar(FIXTURES, saida)
    n2 = I.indexar(FIXTURES, saida)
    assert n1 == n2
    assert sqlite3.connect(saida).execute("SELECT valor FROM info WHERE chave='trigram'").fetchone()[0] == "0"
