"""Testes do gerador ms.explorar/1 com um corpus e exports fictícios."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gerar_explorar as G  # noqa: E402

SENT = "00000000-0000-4000-8000-000000000000"
CL, GPT = "aaaaaaaa-1111", "bbbbbbbb-2222"


def msg(uuid, pai, quem, texto, hora):
    return {"uuid": uuid, "parent_message_uuid": pai, "sender": quem, "created_at": f"2026-01-01T{hora}:00Z",
            "text": "This block is not supported", "content": [{"type": "text", "text": texto}]}


def conversa_claude(mensagens, uuid=CL):
    return {"uuid": uuid, "name": "x", "created_at": "2026-01-01T10:00:00Z",
            "updated_at": "2026-01-01T12:00:00Z", "chat_messages": mensagens}


def no(chave, pai, papel=None, partes=(), tipo="text", t=0):
    m = papel and {"id": chave, "author": {"role": papel}, "create_time": 1767261600 + t,
                   "content": {"content_type": tipo, "parts": list(partes)}, "metadata": {}}
    return chave, {"id": chave, "parent": pai, "message": m}


class Gerador(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.saida = self.base / "saida"
        self.backup = self.base / "backup"
        for d in ("corpus/personal_brain", "corpus/brain_with_claude", "corpus/brain_with_others",
                  "exports", "backup"):
            (self.base / d).mkdir(parents=True)

    def md(self, corpo, nome, uuid=None, resto="texto"):
        linhas = ['title: "Título"'] + ([f'uuid: "{uuid}"'] if uuid else [])
        (self.base / "corpus" / corpo / nome).write_text(
            "---\n" + "\n".join(linhas) + f"\n---\n\n{resto}", encoding="utf-8")

    def gerar(self, claude=(), chatgpt=()):
        (self.base / "exports" / "claude-2026-01-01.json").write_text(json.dumps(list(claude)), encoding="utf-8")
        (self.backup / "conversations-000.json").write_text(json.dumps(list(chatgpt)), encoding="utf-8")
        return G.gerar(self.base, self.saida, self.backup)

    def ler(self, corpo, ident):
        return json.loads((self.saida / corpo / f"{ident}.json").read_text(encoding="utf-8"))

    def test_claude_conversa_linear(self):
        self.md("brain_with_claude", "2026-01-01_aaaaaaaa_t.md", CL)
        self.gerar(claude=[conversa_claude([
            msg("m1", SENT, "human", "um\n\ndois", "10:00"),
            msg("m2", "m1", "assistant", "  ", "10:01"),
            msg("m3", "m2", "assistant", "três", "10:02")])])
        d = self.ler("brain_with_claude", "aaaaaaaa")
        self.assertEqual((d["schema"], d["origem"], d["tipo"], d["ramo_principal"], d["segmentacao_versao"]),
                         ("ms.explorar/1", "claude", "conversa", "unico", 1))
        self.assertEqual(d["arquivo_md"], "2026-01-01_aaaaaaaa_t.md")
        self.assertEqual([(t["id"], t["uuid"], t["papel"], t["autor"]) for t in d["turnos"]],
                         [("t01", "m1", "usuario", "Túlio"), ("t02", "m3", "assistente", "Claude")])
        self.assertEqual([p["md"] for p in d["turnos"][0]["paragrafos"]], ["um", "dois"])
        self.assertNotIn("ramos_alternativos", d)

    def test_claude_ramo_principal_e_a_ponta_mais_recente(self):
        self.md("brain_with_claude", "2026-01-01_aaaaaaaa_t.md", CL)
        self.gerar(claude=[conversa_claude([  # ordem do array embaralhada de propósito
            msg("velho", "m1", "assistant", "resposta antiga", "10:01"),
            msg("m1", SENT, "human", "pergunta", "10:00"),
            msg("novo", "m1", "assistant", "resposta nova", "10:05")])])
        d = self.ler("brain_with_claude", "aaaaaaaa")
        self.assertEqual(d["ramo_principal"], "mais_recente")
        self.assertEqual([t["uuid"] for t in d["turnos"]], ["m1", "novo"])
        r = d["ramos_alternativos"][0]
        self.assertEqual((r["id"], r["diverge_de"], r["ponta"]), ("r1", "m1", "velho"))
        self.assertEqual([(t["id"], t["uuid"]) for t in r["turnos"]], [("r1.t02", "velho")])

    def test_claude_primeira_mensagem_editada_diverge_na_raiz(self):
        self.md("brain_with_claude", "2026-01-01_aaaaaaaa_t.md", CL)
        self.gerar(claude=[conversa_claude([
            msg("a", SENT, "human", "v1", "10:00"),
            msg("b", SENT, "human", "v2", "10:05")])])
        r = self.ler("brain_with_claude", "aaaaaaaa")["ramos_alternativos"][0]
        self.assertEqual((r["diverge_de"], r["turnos"][0]["id"]), (None, "r1.t01"))

    def test_chatgpt_ramo_ativo_vem_de_current_node_e_parent(self):
        self.md("brain_with_others", "2026-01-01_bbbbbbbb_t.md", GPT)
        mapa = dict([
            no("raiz", None),
            no("u", "raiz", "user", [{"content_type": "audio_transcription", "text": "falado"},
                                      {"content_type": "image_asset_pointer", "asset_pointer": "x://y"}],
               "multimodal_text", 1),
            no("pensa", "u", "assistant", [], "thoughts", 2),
            no("ativo", "pensa", "assistant",
               ['olá \ue200cite\ue202turn0search0\ue201 \ue200entity\ue202["people","Ana","x"]\ue201'], t=3),
            no("outro", "u", "assistant", ["mais novo, mas inativo"], t=9),
        ])
        self.gerar(chatgpt=[{"id": GPT, "title": "t", "create_time": 1767261600, "update_time": 1767261700,
                             "current_node": "ativo", "mapping": mapa}])
        d = self.ler("brain_with_others", "bbbbbbbb")
        self.assertEqual((d["origem"], d["ramo_principal"]), ("chatgpt", "ativo"))
        self.assertEqual([t["uuid"] for t in d["turnos"]], ["u", "ativo"])
        self.assertEqual(d["turnos"][0]["paragrafos"][0]["md"], "falado")
        self.assertEqual(d["turnos"][1]["paragrafos"][0]["md"], "olá  Ana")
        self.assertEqual(d["turnos"][1]["autor"], "ChatGPT")
        self.assertEqual([t["uuid"] for t in d["ramos_alternativos"][0]["turnos"]], ["outro"])

    def test_chatgpt_canal_de_analise_e_chamada_de_ferramenta_ficam_de_fora(self):
        def m(**extra):
            return {"content": {"content_type": "text", "parts": ["x"]}, **extra}
        for escondida in (m(channel="analysis"), m(recipient="python"), m(metadata={"channel": "analysis"})):
            self.assertEqual(G.texto_chatgpt(escondida), "")
        for visivel in (m(), m(channel="final", recipient="all"), m(channel="commentary", recipient="all")):
            self.assertEqual(G.texto_chatgpt(visivel), "x")

    def test_personal_brain_e_um_turno_de_autor_com_id_por_caminho(self):
        self.md("personal_brain", "ensaio.md", resto="# Seção\n\ncorpo")
        self.gerar()
        ident = hashlib.sha1(b"ensaio.md").hexdigest()[:8]
        d = self.ler("personal_brain", ident)
        self.assertEqual((d["origem"], d["tipo"], d["id_origem"], d["ramo_principal"]),
                         ("personal", "documento", "caminho", "unico"))
        self.assertEqual([(t["id"], t["papel"]) for t in d["turnos"]], [("t01", "autor")])
        self.assertEqual([p["md"] for p in d["turnos"][0]["paragrafos"]], ["# Seção", "corpo"])

    def test_chatgpt_legado_sem_uuid_usa_marcadores_do_md(self):
        self.md("brain_with_others", "2025-01-01_velho_cccccccc.md", resto="## User\n\noi\n\n## Assistant\n\nolá")
        self.gerar()
        d = self.ler("brain_with_others", hashlib.sha1(b"2025-01-01_velho_cccccccc.md").hexdigest()[:8])
        self.assertEqual((d["id_origem"], d["tipo"]), ("caminho", "conversa"))
        self.assertEqual([(t["papel"], t["uuid"]) for t in d["turnos"]], [("usuario", None), ("assistente", None)])

    def test_mensagem_esvaziada_no_export_novo_vem_de_export_anterior(self):
        self.md("brain_with_claude", "2026-01-01_aaaaaaaa_t.md", CL)
        cheia = conversa_claude([msg("m1", SENT, "human", "guardada", "10:00")])
        vazia = conversa_claude([{**msg("m1", SENT, "human", "", "10:00"), "text": "", "content": []}])
        (self.base / "exports" / "claude-2025-01-01.json").write_text(json.dumps([cheia]), encoding="utf-8")
        r = self.gerar(claude=[vazia])
        d = self.ler("brain_with_claude", "aaaaaaaa")
        self.assertEqual(d["turnos"][0]["paragrafos"][0]["md"], "guardada")
        self.assertEqual(r["brain_with_claude"]["recuperadas_de_export_anterior"], 1)

    def test_indice_vizinhos_e_limpeza_de_sobras(self):
        self.md("personal_brain", "a.md")
        self.md("personal_brain", "b.md")
        dados = self.base / "viz" / "data" / "personal_brain"
        dados.mkdir(parents=True)
        (dados / "nodes.json").write_text(json.dumps(
            [{"id": 0, "arquivo": "a.md"}, {"id": 1, "arquivo": "b.md"}]), encoding="utf-8")
        (dados / "edges.json").write_text(json.dumps([{"source": 0, "target": 1, "weight": 0.5}]), encoding="utf-8")
        (self.saida / "personal_brain").mkdir(parents=True)
        (self.saida / "personal_brain" / "00000000.json").write_text("{}", encoding="utf-8")
        self.gerar()
        a, b = (hashlib.sha1(n).hexdigest()[:8] for n in (b"a.md", b"b.md"))
        self.assertEqual(self.ler("personal_brain", "index"), {"a.md": a, "b.md": b})
        self.assertEqual(self.ler("personal_brain", a)["vizinhos"],
                         [{"corpo": "personal_brain", "id": b, "titulo": "Título", "similaridade": 0.5}])
        self.assertFalse((self.saida / "personal_brain" / "00000000.json").exists())


if __name__ == "__main__":
    unittest.main()
