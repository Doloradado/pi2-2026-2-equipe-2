import unittest

from app.services.regras_transferencia import identificar_transferencia_obrigatoria


class RegrasTransferenciaTests(unittest.TestCase):
    def test_pedido_para_falar_com_wilson(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Quero falar com o Wilson"
        )
        self.assertTrue(resultado)
        self.assertIn("humano", motivo.lower())

    def test_pedido_de_desconto(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Consegue fazer um desconto?"
        )
        self.assertTrue(resultado)
        self.assertEqual(motivo, "Negociação comercial não autorizada")

    def test_pergunta_comercial_comum_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Quanto custa o plano trimestral?"
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_cancelamento_transfere(self):
        resultado, _ = identificar_transferencia_obrigatoria(
            "Quero solicitar cancelamento"
        )
        self.assertTrue(resultado)

    def test_solicitacao_direta_para_wilson(self):
        mensagens = [
            "Quero falar com o Wilson.",
            "Preciso falar com uma pessoa.",
            "Quero atendimento humano.",
        ]

        for mensagem in mensagens:
            with self.subTest(mensagem=mensagem):
                transferencia, motivo = identificar_transferencia_obrigatoria(mensagem)
                self.assertTrue(transferencia)
                self.assertEqual(motivo, "Solicitação de atendimento humano")

    def test_pedido_de_cancelamento(self):
        transferencia, motivo = identificar_transferencia_obrigatoria(
            "Quero cancelar minha consultoria."
        )

        self.assertTrue(transferencia)
        self.assertEqual(motivo, "Cancelamento, reembolso ou reclamação")

    def test_pedido_de_reembolso(self):
        transferencia, motivo = identificar_transferencia_obrigatoria(
            "Quero solicitar meu reembolso."
        )

        self.assertTrue(transferencia)
        self.assertEqual(motivo, "Cancelamento, reembolso ou reclamação")

    def test_problema_de_pagamento(self):
        mensagens = [
            "Meu pagamento foi recusado.",
            "Fui cobrado duas vezes.",
            "Meu Pix não caiu.",
        ]

        for mensagem in mensagens:
            with self.subTest(mensagem=mensagem):
                transferencia, motivo = identificar_transferencia_obrigatoria(mensagem)
                self.assertTrue(transferencia)
                self.assertEqual(motivo, "Problema ou divergência de pagamento")

    def test_reclamacao(self):
        transferencia, motivo = identificar_transferencia_obrigatoria(
            "Quero reclamar do atendimento."
        )

        self.assertTrue(transferencia)
        self.assertEqual(motivo, "Cancelamento, reembolso ou reclamação")

    def test_pergunta_sobre_plano_mensal_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria("Tem plano mensal?")
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_pergunta_sobre_plano_semestral_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Tem plano semestral?"
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_pergunta_sobre_plano_anual_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Vocês oferecem plano anual?"
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_pedido_de_plano_de_seis_meses_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Quero contratar um plano de 6 meses."
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_recusa_do_trimestral_com_pedido_de_alternativa_nao_transfere(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Não quero o trimestral, tem outro?"
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")

    def test_cliente_nao_quer_continuar(self):
        resultado, motivo = identificar_transferencia_obrigatoria(
            "Não quero continuar."
        )
        self.assertFalse(resultado)
        self.assertEqual(motivo, "")


if __name__ == "__main__":
    unittest.main()
