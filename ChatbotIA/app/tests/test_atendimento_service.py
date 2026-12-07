import unittest
from uuid import uuid4

from app.services.atendimento_service import AtendimentoService


class OllamaFake:
    def __init__(self, resultado=None):
        self.chamadas = 0
        self.resultado = resultado or {
            "resposta": "O plano trimestral custa R$ 349,90.",
            "transferencia_humana": False,
            "motivo_transferencia": "",
            "resumo_para_humano": "",
        }

    def responder(self, historico):
        self.chamadas += 1
        return self.resultado


class AtendimentoServiceTests(unittest.TestCase):
    def test_mensagem_comercial_chama_ollama(self):
        modelo = OllamaFake()
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(uuid4(), "Quanto custa o plano trimestral?")

        self.assertEqual(modelo.chamadas, 1)
        self.assertEqual(resultado["status_atendimento"], "BOT")
        self.assertFalse(resultado["transferencia_humana"])

    def test_pedido_humano_bloqueia_ollama_e_sinaliza_sessao(self):
        modelo = OllamaFake()
        servico = AtendimentoService(modelo)
        sessao_id = uuid4()

        primeiro = servico.processar_mensagem(sessao_id, "Quero falar com o Wilson")
        segundo = servico.processar_mensagem(sessao_id, "Ainda estou aguardando")

        self.assertEqual(modelo.chamadas, 0)
        self.assertTrue(primeiro["transferencia_humana"])
        self.assertEqual(primeiro["status_atendimento"], "AGUARDANDO_HUMANO")
        self.assertEqual(segundo["status_atendimento"], "AGUARDANDO_HUMANO")

    def test_ia_pode_sinalizar_transferencia(self):
        modelo = OllamaFake({
            "resposta": "A equipe precisa avaliar essa situação.",
            "transferencia_humana": True,
            "motivo_transferencia": "Questão de saúde",
            "resumo_para_humano": "Cliente relatou uma condição que exige avaliação.",
        })
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(uuid4(), "Tenho uma condição de saúde e preciso de orientação.")

        self.assertTrue(resultado["transferencia_humana"])
        self.assertEqual(resultado["status_atendimento"], "AGUARDANDO_HUMANO")


from uuid import uuid4

from app.services.atendimento_service import AtendimentoService


class OllamaContador:
    def __init__(self):
        self.chamadas = 0

    def responder(self, historico):
        self.chamadas += 1
        return {
            "resposta": "Resposta de teste.",
            "transferencia_humana": False,
            "motivo_transferencia": "",
            "resumo_para_humano": "",
        }


class AtendimentoTransferenciasAdicionaisTests(unittest.TestCase):

    def test_situacoes_obrigatorias_bloqueiam_ollama(self):
        mensagens = [
            "Quero falar com o Wilson.",
            "Quero cancelar minha consultoria.",
            "Quero solicitar reembolso.",
            "Meu pagamento foi recusado.",
            "Quero reclamar do atendimento.",
        ]

        for mensagem in mensagens:
            with self.subTest(mensagem=mensagem):
                modelo = OllamaContador()
                atendimento = AtendimentoService(modelo)
                session_id = uuid4()

                resultado = atendimento.processar_mensagem(session_id, mensagem)

                self.assertTrue(resultado["transferencia_humana"])
                self.assertEqual(resultado["status_atendimento"], "AGUARDANDO_HUMANO")
                self.assertEqual(modelo.chamadas, 0)

                segunda_resposta = atendimento.processar_mensagem(
                    session_id, "Gostaria de continuar a conversa."
                )

                self.assertTrue(segunda_resposta["transferencia_humana"])
                self.assertEqual(
                    segunda_resposta["status_atendimento"], "AGUARDANDO_HUMANO"
                )
                self.assertEqual(modelo.chamadas, 0)


if __name__ == "__main__":
    unittest.main()


from uuid import uuid4

from app.services.atendimento_service import AtendimentoService


class OllamaContador:
    def __init__(self):
        self.chamadas = 0

    def responder(self, historico):
        self.chamadas += 1
        return {
            "resposta": "Resposta de teste.",
            "transferencia_humana": False,
            "motivo_transferencia": "",
            "resumo_para_humano": "",
        }


class AtendimentoTransferenciasAdicionaisTests(unittest.TestCase):

    def test_situacoes_obrigatorias_bloqueiam_ollama(self):
        mensagens = [
            "Quero falar com o Wilson.",
            "Quero cancelar minha consultoria.",
            "Quero solicitar reembolso.",
            "Meu pagamento foi recusado.",
            "Quero reclamar do atendimento.",
        ]

        for mensagem in mensagens:
            with self.subTest(mensagem=mensagem):
                modelo = OllamaContador()
                atendimento = AtendimentoService(modelo)
                session_id = uuid4()

                resultado = atendimento.processar_mensagem(session_id, mensagem)

                self.assertTrue(resultado["transferencia_humana"])
                self.assertEqual(resultado["status_atendimento"], "AGUARDANDO_HUMANO")
                self.assertEqual(modelo.chamadas, 0)

                segunda_resposta = atendimento.processar_mensagem(
                    session_id, "Gostaria de continuar a conversa."
                )

                self.assertTrue(segunda_resposta["transferencia_humana"])
                self.assertEqual(
                    segunda_resposta["status_atendimento"], "AGUARDANDO_HUMANO"
                )
                self.assertEqual(modelo.chamadas, 0)
