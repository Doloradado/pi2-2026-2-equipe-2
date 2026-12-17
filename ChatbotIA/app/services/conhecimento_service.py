import json
import re
import unicodedata
from pathlib import Path


class ConhecimentoService:
    MAX_SECOES = 3

    RECURSOS_POR_TEMA = {
        "treinos_personalizados": [
            "treino",
            "treinos",
            "treinamento",
            "treinamentos",
            "exercicio",
            "exercicios",
            "personalizacao",
            "personalizar",
            "personalizam",
            "personalizado",
            "personalizada",
            "personalizados",
        ],
        "treino_em_casa": [
            "treino em casa",
            "treinos em casa",
            "em casa",
        ],
        "aplicativo": [
            "aplicativo",
            "app",
            "video",
            "videos",
        ],
        "avaliacoes": [
            "avaliacao",
            "avaliacoes",
            "questionario",
            "questionarios",
        ],
        "acompanhamento": [
            "acompanhamento",
            "acompanhar",
            "acompanha",
            "evolucao",
            "ajustes",
            "ajustar",
        ],
        "suporte": [
            "suporte",
            "whatsapp",
        ],
        "orientacao_nutricional": [
            "nutricional",
            "alimentar",
            "alimentacao",
            "dieta",
            "orientacao nutricional",
        ],
    }

    def __init__(self):
        caminho = (
            Path(__file__).resolve().parent.parent / "knowledge" / "metodo_hook.json"
        )

        with caminho.open("r", encoding="utf-8") as arquivo:
            self.conhecimento = json.load(arquivo)

        self.palavras_chave = {
            "institucional": [
                "metodo hook",
                "consultoria",
                "o que e",
                "quem e",
                "sobre a consultoria",
            ],
            "funcionamento": [
                "como funciona",
                "funcionamento",
                "como trabalha",
                "como acontece",
                "etapas",
            ],
            "recursos": [
                "treino",
                "treinos",
                "treinamento",
                "exercicio",
                "exercicios",
                "academia",
                "casa",
                "aplicativo",
                "app",
                "video",
                "avaliacao",
                "acompanhamento",
                "whatsapp",
                "alimentar",
                "nutricional",
                "suporte",
                "servicos",
                "beneficio",
                "beneficios",
                "vantagem",
                "vantagens",
                "diferencial",
                "diferenciais",
                "o que oferece",
                "o que inclui",
                "o que tem",
                "personaliza",
                "personalizar",
                "personalizacao",
            ],
            "dificuldades_comuns_dos_leads": [
                "motivacao",
                "desanimo",
                "desistir",
                "constancia",
                "dificuldade",
                "dificuldades",
                "doces",
                "alimentacao",
                "tempo",
                "rotina",
                "ja tentei",
                "tentativas",
                "perder peso",
            ],
            "conexao_entre_necessidades_e_recursos": [
                "motivacao",
                "desanimo",
                "desistir",
                "constancia",
                "dificuldade",
                "doces",
                "alimentacao",
                "tempo",
                "rotina",
                "casa",
                "exercicio",
            ],
            "plano_trimestral": [
                "trimestral",
                "preco",
                "valor",
                "custa",
                "quanto",
                "contratar",
                "contratacao",
                "comprar",
                "investimento",
                "349 90",
                "parcelamento",
                "parcelar",
                "cartao",
            ],
            "outras_modalidades": [
                "outros planos",
                "outro plano",
                "outras modalidades",
                "semestral",
                "anual",
                "mensal",
                "smart",
                "seis meses",
                "doze meses",
                "12 meses",
                "6 meses",
                "outra opcao",
                "outras opcoes",
            ],
            "objecoes": [
                "caro",
                "cara",
                "pensar",
                "vou pensar",
                "medo de desistir",
                "sem tempo",
                "nao tenho tempo",
                "ja tentei",
                "marido",
                "esposa",
            ],
            "contratacao": [
                "contratar",
                "comprar",
                "quero comecar",
                "quero entrar",
                "link",
                "pagamento",
                "pagar",
                "cartao",
                "cadastro",
                "avaliacao inicial",
            ],
            "saude_e_responsabilidade": [
                "saude",
                "dor",
                "dores",
                "lesao",
                "lesoes",
                "doenca",
                "doencas",
                "gravidez",
                "ansiedade",
                "compulsao",
                "medicamento",
                "medicamentos",
                "dieta",
            ],
            "privacidade": [
                "dados",
                "privacidade",
                "senha",
                "informacoes pessoais",
            ],
            "transferencia_humana": [
                "wilson",
                "atendente",
                "pessoa",
                "humano",
                "reembolso",
                "cancelamento",
                "reclamacao",
                "desconto",
                "negociacao",
                "cobranca",
                "problema no pagamento",
                "pagamento divergente",
            ],
        }

        self._validar_estrutura()

    def _validar_estrutura(self):
        """
        Valida as partes essenciais sem exigir que todos os campos opcionais
        estejam presentes. Isso também permite compatibilidade com versões
        anteriores da base.
        """
        secoes_obrigatorias = (
            "institucional",
            "atendimento",
            "recursos",
            "planos",
        )

        for secao in secoes_obrigatorias:
            if not isinstance(self.conhecimento.get(secao), dict):
                raise ValueError(
                    f"A seção '{secao}' deve existir e ser um objeto JSON."
                )

        planos = self.conhecimento["planos"]

        if not isinstance(planos.get("modalidades_existentes", []), list):
            raise ValueError(
                "A propriedade 'planos.modalidades_existentes' deve ser uma lista."
            )

    @staticmethod
    def _normalizar(texto: str) -> str:
        texto = unicodedata.normalize("NFD", texto.lower())
        texto = "".join(
            caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
        )
        texto = re.sub(r"[!?.,;:]+", " ", texto)
        return re.sub(r"\s+", " ", texto).strip()

    @staticmethod
    def _contem_expressao(texto: str, expressao: str) -> bool:
        expressao = re.escape(expressao)
        return bool(
            re.search(
                rf"(?<!\w){expressao}(?!\w)",
                texto,
            )
        )

    def _identificar_secoes(self, texto: str) -> list[str]:
        secoes = []

        for secao, palavras in self.palavras_chave.items():
            if any(self._contem_expressao(texto, palavra) for palavra in palavras):
                secoes.append(secao)

        return secoes

    def _selecionar_recursos(
        self,
        texto: str,
        recursos: dict,
    ) -> dict:
        campos_identificados = []

        for campo, palavras in self.RECURSOS_POR_TEMA.items():
            if any(self._contem_expressao(texto, palavra) for palavra in palavras):
                campos_identificados.append(campo)

        # Perguntas gerais recebem todos os recursos documentados.
        if not campos_identificados:
            return recursos

        selecionados = {
            campo: recursos[campo]
            for campo in campos_identificados
            if campo in recursos
        }

        # Quando a pergunta envolve inclusão ou disponibilidade,
        # recupera também a restrição oficial dos recursos.
        termos_inclusao = [
            "inclui",
            "incluido",
            "incluida",
            "disponivel",
            "disponiveis",
            "todos os planos",
            "todos os recursos",
        ]

        pergunta_sobre_inclusao = any(
            self._contem_expressao(texto, termo) for termo in termos_inclusao
        )

        if pergunta_sobre_inclusao and "restricao" in recursos:
            selecionados["restricao"] = recursos["restricao"]

        return selecionados

    def _recuperar_historico_relevante(
        self,
        mensagem: str,
        historico: list[dict] | None,
    ) -> list[str]:
        if not historico:
            return []

        texto = self._normalizar(mensagem)
        palavras = texto.split()

        referencias_ao_contexto = [
            "e esse",
            "e essa",
            "e o outro",
            "e a outra",
            "e quanto",
            "e como",
            "nesse caso",
            "nesse plano",
            "esse plano",
            "essa opcao",
            "ele inclui",
            "ela inclui",
        ]

        mensagem_ambigua = len(palavras) <= 6 or any(
            self._contem_expressao(texto, expressao)
            for expressao in referencias_ao_contexto
        )

        if not mensagem_ambigua:
            return []

        mensagens_anteriores = [
            item["content"]
            for item in historico[-4:]
            if (item.get("role") == "user" and isinstance(item.get("content"), str))
        ]

        if not mensagens_anteriores:
            return []

        texto_anterior = self._normalizar(mensagens_anteriores[-1])

        return self._identificar_secoes(texto_anterior)

    def obter_contexto(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
    ) -> str:
        texto = self._normalizar(mensagem)

        secoes = self._identificar_secoes(texto)

        if not secoes:
            secoes = self._recuperar_historico_relevante(
                mensagem,
                historico,
            )

        if "dificuldades_comuns_dos_leads" in secoes:
            secoes.append("conexao_entre_necessidades_e_recursos")

        if "objecoes" in secoes and any(
            self._contem_expressao(texto, palavra)
            for palavra in ["caro", "cara", "preco", "valor"]
        ):
            secoes.append("plano_trimestral")

        if "plano_trimestral" in secoes and any(
            self._contem_expressao(texto, palavra)
            for palavra in ["contratar", "comprar", "link", "pagar", "pagamento"]
        ):
            secoes.append("contratacao")

        secoes = list(dict.fromkeys(secoes))[: self.MAX_SECOES]

        partes = [
            "CONHECIMENTO OFICIAL RECUPERADO.",
            "Use apenas os fatos abaixo. Não invente informações ausentes.",
        ]

        for secao in secoes:
            conteudo = self.conhecimento.get(secao)

            if conteudo is None:
                continue

            if secao == "recursos" and isinstance(conteudo, dict):
                conteudo = self._selecionar_recursos(
                    texto,
                    conteudo,
                )

            if isinstance(conteudo, (dict, list)):
                conteudo = json.dumps(
                    conteudo,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )

            partes.append(f"{secao.upper()}:\n{conteudo}")

        return "\n\n".join(partes)
