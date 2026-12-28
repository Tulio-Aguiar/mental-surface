"""Testes locais sobre os exports reais. Pulados quando os arquivos não existem.

Claude:  MS_EXPORTS_CLAUDE (arquivo) ou exports/claude-2026-11-29.json
ChatGPT: MS_BACKUP_CHATGPT (pasta com conversations-*.json)

As falhas informam só IDs e contagens, nunca o texto das mensagens.
"""
import json
import os
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "pipeline"))

import segmentacao as S  # noqa: E402
from comum import extrair_texto  # noqa: E402

CLAUDE = Path(os.environ.get("MS_EXPORTS_CLAUDE") or RAIZ / "exports" / "claude-2026-11-29.json")
CHATGPT = os.environ.get("MS_BACKUP_CHATGPT")


def turnos_claude():
    """-> (id curto, texto) de cada mensagem."""
    for c in json.loads(CLAUDE.read_text(encoding="utf-8")):
        for m in c.get("chat_messages", []):
            yield f"{c['uuid'][:8]}/{m['uuid'][:8]}", extrair_texto(m)


def turnos_chatgpt():
    for arquivo in sorted(Path(CHATGPT).glob("conversations-*.json")):
        for c in json.loads(arquivo.read_text(encoding="utf-8")):
            for chave, no in c["mapping"].items():
                msg = no.get("message") or {}
                partes = (msg.get("content") or {}).get("parts") or []
                yield f"{c.get('id', '')[:8]}/{chave[:8]}", "\n\n".join(p for p in partes if isinstance(p, str))


def linhas_cheias(texto):
    return [l for l in texto.split("\n") if l]


class Propriedades:
    """Mistura para as duas origens; `fonte` devolve os turnos."""

    @classmethod
    def setUpClass(cls):
        cls.turnos = [(i, t, S.segmentar(t)) for i, t in cls.fonte()]
        assert cls.turnos, "export sem turnos"

    def conferir(self, falhou):
        ruins = [i for i, texto, ps in self.turnos if falhou(texto, ps)]
        self.assertEqual(len(ruins), 0, f"{len(ruins)} de {len(self.turnos)} turnos, ex.: {ruins[:5]}")

    def test_determinismo(self):
        self.conferir(lambda texto, ps: S.segmentar(texto) != ps
                      or S.segmentar(texto.replace("\r\n", "\n").replace("\n", "\r\n")) != ps)

    def test_integridade_do_texto(self):
        """Nenhuma linha se perde, se duplica ou muda de ordem."""
        self.conferir(lambda texto, ps: linhas_cheias("\n".join(ps)) != linhas_cheias(S.normalizar(texto)))

    def test_numeracao_estavel(self):
        """Ressegmentar o resultado, inteiro ou parágrafo a parágrafo, não muda a divisão."""
        self.conferir(lambda texto, ps: S.segmentar("\n\n".join(ps)) != ps
                      or any(S.segmentar(p) != [p] for p in ps))


@unittest.skipUnless(CLAUDE.is_file(), "export do Claude ausente")
class ExportClaude(Propriedades, unittest.TestCase):
    fonte = staticmethod(turnos_claude)


@unittest.skipUnless(CHATGPT and list(Path(CHATGPT).glob("conversations-*.json")), "backup do ChatGPT ausente")
class ExportChatGPT(Propriedades, unittest.TestCase):
    fonte = staticmethod(turnos_chatgpt)


if __name__ == "__main__":
    unittest.main()
