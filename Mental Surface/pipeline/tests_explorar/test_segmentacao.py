"""Testes sintéticos da regra de segmentação (versão 1) do ADR-003. Só biblioteca padrão:

    py -3.12 -m unittest discover -s pipeline/tests_explorar -t pipeline/tests_explorar
"""
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import segmentacao as S  # noqa: E402


class Paragrafos(unittest.TestCase):
    def test_bloco_separado_por_linha_em_branco(self):
        self.assertEqual(S.segmentar("um\ncontinua\n\ndois"), ["um\ncontinua", "dois"])

    def test_bloco_de_codigo_com_linhas_em_branco_e_um_paragrafo(self):
        codigo = "```python\na = 1\n\n\nb = 2\n\n# não é cabeçalho\n- não é lista\n```"
        self.assertEqual(S.segmentar(f"antes\n\n{codigo}\n\ndepois"),
                         ["antes", codigo, "depois"])

    def test_codigo_colado_no_texto_vira_paragrafo_proprio(self):
        self.assertEqual(S.segmentar("veja:\n```\nx\n```\nfim"), ["veja:", "```\nx\n```", "fim"])

    def test_cerca_maior_contem_cerca_menor(self):
        codigo = "````md\n```\n\nx\n```\n````"
        self.assertEqual(S.segmentar(codigo), [codigo])

    def test_cerca_sem_fechamento_vai_ate_o_fim(self):
        self.assertEqual(S.segmentar("```\na\n\nb"), ["```\na\n\nb"])

    def test_lista(self):
        lista = "- a\n- b\ncontinuação preguiçosa\n- c"
        self.assertEqual(S.segmentar(f"Itens:\n{lista}\n\nfim"), ["Itens:", lista, "fim"])

    def test_lista_com_itens_espacados_e_um_paragrafo(self):
        lista = "1. a\n\n2. b\n\n3. c"
        self.assertEqual(S.segmentar(f"{lista}\n\nfim"), [lista, "fim"])

    def test_lista_aninhada_com_texto_e_codigo_dentro_do_item(self):
        lista = "- a\n  - a1\n\n    detalhe de a1\n\n  ```\n  x\n\n  y\n  ```\n- b"
        self.assertEqual(S.segmentar(f"{lista}\n\nfim"), [lista, "fim"])

    def test_listas_de_tipos_diferentes_separadas_por_branco(self):
        self.assertEqual(S.segmentar("1. a\n\n- b"), ["1. a", "- b"])

    def test_numero_no_meio_da_frase_nao_abre_lista(self):
        self.assertEqual(S.segmentar("Nasceu em\n1998. Depois mudou."), ["Nasceu em\n1998. Depois mudou."])

    def test_linha_divisoria_nao_e_lista(self):
        self.assertEqual(S.segmentar("a\n\n* * *\n\nb"), ["a", "* * *", "b"])

    def test_tabela(self):
        tabela = "| a | b |\n|---|---|\n| 1 | 2 |"
        self.assertEqual(S.segmentar(f"Tabela:\n{tabela}\nfim"), ["Tabela:", tabela, "fim"])

    def test_tabela_sem_barras_nas_bordas(self):
        tabela = "a | b\n--- | ---\n1 | 2"
        self.assertEqual(S.segmentar(f"{tabela}\n\nfim"), [tabela, "fim"])

    def test_cabecalho_e_paragrafo_proprio(self):
        self.assertEqual(S.segmentar("# Um\ntexto\n## Dois\nmais"), ["# Um", "texto", "## Dois", "mais"])

    def test_cerquilha_sem_espaco_nao_e_cabecalho(self):
        self.assertEqual(S.segmentar("a\n#tag"), ["a\n#tag"])


class Normalizacao(unittest.TestCase):
    def test_crlf_e_espacos_no_fim_da_linha(self):
        self.assertEqual(S.normalizar("a  \r\nb\t\r\n\r\n\r\n\r\n\r\nc\r\n"), "a\nb\n\nc")

    def test_crlf_gera_os_mesmos_paragrafos_e_hashes(self):
        lf = "# T\n\ntexto\n\n```\na\n\nb\n```"
        self.assertEqual(S.segmentar(lf.replace("\n", "\r\n")), S.segmentar(lf))

    def test_recuo_da_primeira_linha_preservado(self):
        self.assertEqual(S.segmentar("\n\n    codigo recuado\n"), ["    codigo recuado"])


class Turnos(unittest.TestCase):
    def test_turno_vazio_e_descartado_antes_da_numeracao(self):
        turnos = S.numerar_turnos([
            {"uuid": "a", "texto": "oi"},
            {"uuid": "b", "texto": " \r\n\n  "},
            {"uuid": "c", "texto": None},
            {"uuid": "d", "texto": "tchau\n\naté"},
        ])
        self.assertEqual([(t["id"], t["uuid"]) for t in turnos], [("t01", "a"), ("t02", "d")])
        self.assertEqual([p["n"] for p in turnos[1]["paragrafos"]], [1, 2])
        self.assertNotIn("texto", turnos[0])

    def test_hash_e_sha1_de_oito_caracteres(self):
        p = S.numerar_turnos([{"texto": "Olá  \r\n"}])[0]["paragrafos"][0]
        self.assertEqual(p, {"n": 1, "h": hashlib.sha1("Olá".encode("utf-8")).hexdigest()[:8], "md": "Olá"})

    def test_numeracao_de_ramo(self):
        turnos = S.numerar_turnos([{"texto": "x"}, {"texto": "y"}], inicio=3, prefixo="r1.")
        self.assertEqual([t["id"] for t in turnos], ["r1.t03", "r1.t04"])

    def test_versao(self):
        self.assertEqual(S.SEGMENTACAO_VERSAO, 1)


if __name__ == "__main__":
    unittest.main()
