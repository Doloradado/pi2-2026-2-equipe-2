import unittest
from unittest.mock import Mock, patch
from uuid import uuid4

import app.services.atendimento_service as atendimento_module
from app.services.atendimento_service import AtendimentoService


class OllamaFake:
    def __init__(self, resultado=None):
        self.chamadas = 0
        self.chamadas_resumo = 0
        self.chamadas_resposta = 0
        self.ultimo_historico = None

        self.resultado = resultado or {
            "resposta": (
                "A consultoria online Método HOOK é voltada ao "
                "emagrecimento, com orientação de treinos e alimentação "
                "conforme o plano contratado."
            ),
            "transferencia_humana": False,
            "motivo_transferencia": "",
            "resumo_para_humano": "",
        }

    def responder(self, historico):
        self.chamadas += 1
        self.ultimo_historico = historico

        instrucoes = [
            item.get("content", "")
            for item in historico
            if item.get("role") == "system"
        ]

        if any(
            "Gere um resumo objetivo da conversa" in instrucao
            for instrucao in instrucoes
        ):
            self.chamadas_resumo += 1

            return {
                "resposta": "",
                "transferencia_humana": True,
                "motivo_transferencia": "",
                "resumo_para_humano": (
                    "Cliente solicitou atendimento humano. "
                    "A equipe precisa dar continuidade."
                ),
            }

        self.chamadas_resposta += 1
        return self.resultado


class BackendFake:
    def __init__(self):
        self.status_atendimento = "BOT"
        self.mensagens = []
        self.resumo = ""
        self.motivo = ""
        self.transferencias_registradas = 0

    def obter_contexto(self, *args, **kwargs):
        resposta = Mock()
        resposta.json.return_value = {
            "statusAtendimento": self.status_atendimento,
            "mensagens": self.mensagens,
            "resumoTags": self.resumo,
        }
        resposta.raise_for_status.return_value = None
        return resposta

    def registrar_transferencia(self, *args, **kwargs):
        dados = kwargs.get("json", {})

        self.status_atendimento = "AGUARDANDO_HUMANO"
        self.motivo = dados.get("motivo", "")
        self.resumo = dados.get("resumo", "")
        self.transferencias_registradas += 1

        resposta = Mock()
        resposta.raise_for_status.return_value = None
        return resposta


class BackendMockMixin:
    def setUp(self):
        self.backend = BackendFake()

        self.backend_get = patch.object(
            atendimento_module.requests,
            "get",
            side_effect=self.backend.obter_contexto,
        )
        self.backend_put = patch.object(
            atendimento_module.requests,
            "put",
            side_effect=self.backend.registrar_transferencia,
        )
        self.api_key = patch.object(
            atendimento_module,
            "BACKEND_API_KEY",
            "chave-de-teste",
        )

        self.backend_get.start()
        self.backend_put.start()
        self.api_key.start()

        self.addCleanup(self.backend_get.stop)
        self.addCleanup(self.backend_put.stop)
        self.addCleanup(self.api_key.stop)


class AtendimentoServiceTests(BackendMockMixin, unittest.TestCase):

    def test_mensagem_comercial_e_respondida_pelo_ollama(self):
        modelo = OllamaFake(
            {
                "resposta": (
                    "O plano trimestral custa R$ 349,90 e pode ser "
                    "parcelado em até 12 vezes no cartão."
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "Quanto custa o plano trimestral?",
        )

        self.assertIn("R$ 349,90", resultado["resposta"])
        self.assertIn("12 vezes", resultado["resposta"])
        self.assertFalse(resultado["transferencia_humana"])
        self.assertEqual(resultado["status_atendimento"], "BOT")

        self.assertEqual(modelo.chamadas, 1)
        self.assertEqual(modelo.chamadas_resposta, 1)
        self.assertEqual(modelo.chamadas_resumo, 0)

    def test_pedido_humano_gera_resumo_sem_chamar_ollama(self):
        modelo = OllamaFake()
        servico = AtendimentoService(modelo)
        sessao_id = uuid4()

        resultado = servico.processar_mensagem(
            sessao_id,
            "Quero falar com o Wilson.",
        )

        self.assertTrue(resultado["transferencia_humana"])
        self.assertEqual(
            resultado["status_atendimento"],
            "AGUARDANDO_HUMANO",
        )

        self.assertEqual(modelo.chamadas, 0)
        self.assertEqual(modelo.chamadas_resposta, 0)
        self.assertEqual(modelo.chamadas_resumo, 0)

        self.assertIn(
            "Quero falar com o Wilson.",
            resultado["resumo_para_humano"],
        )

        self.assertEqual(self.backend.transferencias_registradas, 1)
        self.assertEqual(
            self.backend.status_atendimento,
            "AGUARDANDO_HUMANO",
        )
        self.assertTrue(self.backend.resumo)

    def test_sessao_transferida_nao_chama_ollama_novamente(self):
        modelo = OllamaFake()
        servico = AtendimentoService(modelo)
        sessao_id = uuid4()

        primeira = servico.processar_mensagem(
            sessao_id,
            "Quero falar com o Wilson.",
        )

        chamadas_apos_transferencia = modelo.chamadas

        segunda = servico.processar_mensagem(
            sessao_id,
            "Ainda estou aguardando.",
        )

        self.assertTrue(primeira["transferencia_humana"])
        self.assertTrue(segunda["transferencia_humana"])

        self.assertEqual(
            segunda["status_atendimento"],
            "AGUARDANDO_HUMANO",
        )
        self.assertEqual(
            modelo.chamadas,
            chamadas_apos_transferencia,
        )
        self.assertEqual(self.backend.transferencias_registradas, 1)

    def test_ia_pode_sinalizar_transferencia_sem_resumo_ia(self):
        modelo = OllamaFake(
            {
                "resposta": "A equipe precisa avaliar essa situação.",
                "transferencia_humana": True,
                "motivo_transferencia": "Solicitação de avaliação pela equipe",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "Pode me explicar como funciona o acompanhamento?",
        )

        self.assertTrue(resultado["transferencia_humana"])
        self.assertEqual(
            resultado["status_atendimento"],
            "AGUARDANDO_HUMANO",
        )

        self.assertEqual(modelo.chamadas_resposta, 1)
        self.assertEqual(modelo.chamadas_resumo, 0)
        self.assertEqual(modelo.chamadas, 1)

        self.assertTrue(resultado["resumo_para_humano"])
        self.assertEqual(self.backend.transferencias_registradas, 1)

    def test_contexto_backend_preserva_historico(self):
        self.backend.mensagens = [
            {
                "remetente": "CLIENTE",
                "conteudo": "Quero conhecer a consultoria.",
            },
            {
                "remetente": "BOT",
                "conteudo": "Posso explicar como funciona.",
            },
        ]

        modelo = OllamaFake()
        servico = AtendimentoService(modelo)

        servico.processar_mensagem(
            uuid4(),
            "Quero conversar sobre minha rotina.",
        )

        self.assertEqual(modelo.chamadas_resposta, 1)

        mensagens_conversa = [
            item
            for item in modelo.ultimo_historico
            if item.get("role") in ("user", "assistant")
        ]

        self.assertEqual(
            mensagens_conversa,
            [
                {
                    "role": "user",
                    "content": "Quero conhecer a consultoria.",
                },
                {
                    "role": "assistant",
                    "content": "Posso explicar como funciona.",
                },
                {
                    "role": "user",
                    "content": "Quero conversar sobre minha rotina.",
                },
            ],
        )

    def test_preco_sem_modalidade_e_processado_pelo_ollama(self):
        modelo = OllamaFake(
            {
                "resposta": "Qual delas você deseja consultar?",
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "Quanto custa?",
        )

        self.assertIn(
            "Qual delas você deseja consultar?",
            resultado["resposta"],
        )
        self.assertFalse(resultado["transferencia_humana"])
        self.assertEqual(modelo.chamadas, 1)
        self.assertEqual(modelo.chamadas_resposta, 1)

    def test_recursos_semestral_sao_processados_pelo_ollama(self):
        modelo = OllamaFake(
            {
                "resposta": (
                    "Os detalhes dos recursos incluídos no plano "
                    "semestral precisam ser confirmados pela equipe."
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "O que está incluído no plano semestral?",
        )

        self.assertIn(
            "precisam ser confirmadas",
            resultado["resposta"],
        )
        self.assertFalse(resultado["transferencia_humana"])
        self.assertEqual(modelo.chamadas, 1)
        self.assertEqual(modelo.chamadas_resposta, 1)

    def test_parcelamento_preserva_modalidade_do_historico(self):
        self.backend.mensagens = [
            {
                "remetente": "CLIENTE",
                "conteudo": "Quanto custa o plano trimestral?",
            },
            {
                "remetente": "BOT",
                "conteudo": "O plano trimestral custa R$ 349,90.",
            },
            {
                "remetente": "CLIENTE",
                "conteudo": "O que está incluído no plano trimestral?",
            },
            {
                "remetente": "BOT",
                "conteudo": (
                    "O plano trimestral inclui 3 treinos personalizados "
                    "e 1 plano alimentar."
                ),
            },
        ]

        modelo = OllamaFake(
            {
                "resposta": (
                    "Sim, o plano trimestral pode ser parcelado em "
                    "até 12 vezes no cartão."
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "É possível parcelar?",
        )

        self.assertIn("12 vezes", resultado["resposta"])
        self.assertFalse(resultado["transferencia_humana"])
        self.assertEqual(modelo.chamadas, 1)

        mensagens_conversa = [
            item
            for item in modelo.ultimo_historico
            if item.get("role") in ("user", "assistant")
        ]

        self.assertEqual(
            mensagens_conversa[-1],
            {
                "role": "user",
                "content": "É possível parcelar?",
            },
        )
        self.assertTrue(
            any(
                "plano trimestral" in item.get("content", "").lower()
                for item in mensagens_conversa
            )
        )

    def test_funcionamento_geral_e_respondido_pelo_ollama(self):
        modelo = OllamaFake(
            {
                "resposta": (
                    "A consultoria online Método HOOK é voltada ao "
                    "emagrecimento e oferece orientação de treinos "
                    "e alimentação conforme o plano contratado."
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }
        )
        servico = AtendimentoService(modelo)

        resultado = servico.processar_mensagem(
            uuid4(),
            "Como funciona a consultoria online Método HOOK?",
        )

        resposta = resultado["resposta"].lower()

        self.assertIn("emagrecimento", resposta)
        self.assertNotIn("acompanhamento personalizado", resposta)
        self.assertFalse(resultado["transferencia_humana"])
        self.assertEqual(modelo.chamadas, 1)
        self.assertEqual(modelo.chamadas_resposta, 1)


class AtendimentoTransferenciasAdicionaisTests(
    BackendMockMixin,
    unittest.TestCase,
):

    def test_situacoes_obrigatorias_transferem_sem_chamar_ollama(self):
        mensagens = [
            "Quero falar com o Wilson.",
            "Quero cancelar minha consultoria.",
            "Quero solicitar reembolso.",
            "Meu pagamento foi recusado.",
            "Quero reclamar do atendimento.",
        ]

        for mensagem in mensagens:
            with self.subTest(mensagem=mensagem):
                self.backend.status_atendimento = "BOT"
                self.backend.mensagens = []
                self.backend.resumo = ""
                self.backend.transferencias_registradas = 0

                modelo = OllamaFake()
                atendimento = AtendimentoService(modelo)
                session_id = uuid4()

                resultado = atendimento.processar_mensagem(
                    session_id,
                    mensagem,
                )

                self.assertTrue(resultado["transferencia_humana"])
                self.assertEqual(
                    resultado["status_atendimento"],
                    "AGUARDANDO_HUMANO",
                )

                self.assertEqual(modelo.chamadas, 0)
                self.assertEqual(modelo.chamadas_resposta, 0)
                self.assertEqual(modelo.chamadas_resumo, 0)

                self.assertTrue(resultado["resumo_para_humano"])

                self.assertEqual(
                    self.backend.transferencias_registradas,
                    1,
                )

                segunda_resposta = atendimento.processar_mensagem(
                    session_id,
                    "Gostaria de continuar a conversa.",
                )

                self.assertTrue(segunda_resposta["transferencia_humana"])
                self.assertEqual(
                    segunda_resposta["status_atendimento"],
                    "AGUARDANDO_HUMANO",
                )

                self.assertEqual(modelo.chamadas, 0)
                self.assertEqual(
                    self.backend.transferencias_registradas,
                    1,
                )


if __name__ == "__main__":
    unittest.main()
