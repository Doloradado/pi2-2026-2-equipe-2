import json
import re
import unicodedata
from pathlib import Path


class ConhecimentoService:
    MAX_SECOES = 4
    MAX_MENSAGENS_HISTORICO = 4

    MODALIDADES = {
        "trimestral": "trimestral",
        "mensal": "mensal",
        "semestral": "semestral",
        "anual": "anual",
        "seis meses": "semestral",
        "6 meses": "semestral",
        "doze meses": "anual",
        "12 meses": "anual",
    }

    REFERENCIAS_AO_CONTEXTO = (
        "e quanto",
        "quanto custa",
        "qual o valor",
        "e o preco",
        "o que inclui",
        "ele inclui",
        "ela inclui",
        "e esse",
        "e essa",
        "nesse plano",
        "esse plano",
        "essa modalidade",
        "e a duracao",
        "e o pagamento",
        "e o parcelamento",
        "me fale mais",
        "mais detalhes",
    )

    PALAVRAS_CHAVE = {
        "institucional": (
            "metodo hook",
            "consultoria",
            "o que e",
            "quem e",
            "sobre a consultoria",
            "quem e wilson",
        ),
        "atendimento": (
            "como funciona",
            "funcionamento",
            "como trabalha",
            "como acontece",
            "etapas",
            "processo",
        ),
        "dificuldades": (
            "motivacao",
            "desanimo",
            "desistir",
            "constancia",
            "dificuldade",
            "disciplina",
            "frequencia",
            "manter os treinos",
            "manter a rotina",
            "doces",
            "alimentacao",
            "tempo",
            "rotina",
            "ja tentei",
            "tentativas",
            "perder peso",
        ),
        "recursos": (
            "treino",
            "treinamento",
            "exercicio",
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
            "vantagem",
            "diferencial",
            "o que oferece",
            "o que tem",
            "personaliza",
        ),
        "objecoes": (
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
        ),
        "contratacao": (
            "contratar",
            "contratacao",
            "quero comecar",
            "quero entrar",
            "quero fechar",
            "quero adquirir",
            "quero me inscrever",
            "comprar",
            "link",
            "pagamento",
            "pagar",
            "cartao",
            "cadastro",
            "avaliacao inicial",
        ),
        "saude": (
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
            "dieta",
        ),
        "privacidade": (
            "dados",
            "privacidade",
            "senha",
            "informacoes pessoais",
        ),
    }

    RECURSOS_POR_TEMA = {
        "treinos_personalizados": (
            "treino",
            "treinos",
            "treinamento",
            "exercicio",
            "exercicios",
            "personalizacao",
            "personalizar",
            "personalizado",
        ),
        "treino_em_casa": (
            "treino em casa",
            "treinos em casa",
            "em casa",
        ),
        "aplicativo": (
            "aplicativo",
            "app",
            "video",
            "videos",
        ),
        "avaliacoes": (
            "avaliacao",
            "avaliacoes",
            "questionario",
            "questionarios",
        ),
        "acompanhamento": (
            "acompanhamento",
            "acompanhar",
            "evolucao",
            "ajustes",
            "ajustar",
        ),
        "suporte": (
            "suporte",
            "whatsapp",
        ),
        "orientacao_nutricional": (
            "nutricional",
            "alimentar",
            "alimentacao",
            "dieta",
        ),
    }

    RELACAO_RECURSOS_POR_TEMA = {
        "perda_de_motivacao": (
            "motivacao",
            "desanimo",
            "desistir",
            "constancia",
            "disciplina",
        ),
        "treino_em_casa": ("casa",),
        "dificuldade_com_exercicios": (
            "exercicio",
            "treino",
        ),
        "dificuldade_alimentar": (
            "alimentacao",
            "alimentar",
            "dieta",
            "doces",
        ),
        "falta_de_tempo": (
            "tempo",
            "rotina",
            "disponibilidade",
        ),
        "tentativas_anteriores": (
            "ja tentei",
            "tentativas",
        ),
    }

    CAMINHOS_SECOES = {
        "institucional": "institucional",
        "atendimento": "atendimento",
        "dificuldades": "atendimento.dificuldades_comuns",
        "recursos": "recursos",
        "plano_trimestral": "planos.trimestral",
        "outras_modalidades": "planos.outras_modalidades",
        "objecoes": "planos.objecoes",
        "contratacao": "contratacao",
        "saude": "saude_e_responsabilidade",
        "privacidade": "privacidade",
    }

    PRIORIDADE_SECOES = (
        "plano_trimestral",
        "outras_modalidades",
        "contratacao",
        "saude",
        "recursos",
        "objecoes",
        "dificuldades",
        "atendimento",
        "institucional",
        "privacidade",
    )

    def __init__(self):
        caminho = (
            Path(__file__).resolve().parent.parent / "knowledge" / "metodo_hook.json"
        )

        with caminho.open("r", encoding="utf-8") as arquivo:
            self.conhecimento = json.load(arquivo)

    @staticmethod
    def _normalizar(texto: str) -> str:
        texto = unicodedata.normalize("NFD", texto.lower())
        texto = "".join(
            caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
        )
        texto = re.sub(r"[^\w\s]", " ", texto)
        return re.sub(r"\s+", " ", texto).strip()

    @staticmethod
    def _contem_expressao(texto: str, expressao: str) -> bool:
        return bool(
            re.search(
                rf"(?<!\w){re.escape(expressao)}(?!\w)",
                texto,
            )
        )

    @staticmethod
    def _obter_caminho(dados: dict, caminho: str):
        atual = dados

        for chave in caminho.split("."):
            if not isinstance(atual, dict):
                return None

            atual = atual.get(chave)

            if atual is None:
                return None

        return atual

    def _modalidades_na_mensagem(self, texto: str) -> set[str]:
        encontradas = set()

        for termo, modalidade in self.MODALIDADES.items():
            if self._contem_expressao(texto, termo):
                encontradas.add(modalidade)

        return encontradas

    def _eh_referencia_contextual(self, texto: str) -> bool:
        return any(
            self._contem_expressao(texto, referencia)
            for referencia in self.REFERENCIAS_AO_CONTEXTO
        )

    def _resolver_modalidades(
        self,
        texto: str,
        historico: list[dict] | None,
    ) -> set[str]:
        modalidades = self._modalidades_na_mensagem(texto)

        if modalidades:
            return modalidades

        if not historico or not self._eh_referencia_contextual(texto):
            return set()

        mensagens = [
            item.get("content", "")
            for item in historico
            if item.get("role") == "user" and isinstance(item.get("content"), str)
        ][-self.MAX_MENSAGENS_HISTORICO :]

        for mensagem in reversed(mensagens):
            modalidades = self._modalidades_na_mensagem(self._normalizar(mensagem))

            if modalidades:
                return modalidades

        return set()

    def _eh_consulta_de_preco(self, texto: str) -> bool:
        termos = (
            "preco",
            "valor",
            "custa",
            "quanto custa",
            "quanto fica",
            "quanto sai",
            "parcelamento",
            "parcelar",
            "parcelas",
        )

        return any(self._contem_expressao(texto, termo) for termo in termos)

    def _eh_consulta_de_modalidades(self, texto: str) -> bool:
        termos = (
            "quais planos",
            "quais sao os planos",
            "quais modalidades",
            "quais sao as modalidades",
            "outros planos",
            "outras modalidades",
            "todos os planos",
            "todas as modalidades",
        )

        return any(self._contem_expressao(texto, termo) for termo in termos)

    def _eh_pedido_de_outra_opcao(self, texto: str) -> bool:
        termos = (
            "outro plano",
            "outra modalidade",
            "outra opcao",
            "outras opcoes",
            "tem outro",
            "tem outra",
        )

        return any(self._contem_expressao(texto, termo) for termo in termos)

    def _identificar_secoes(
        self,
        texto: str,
        modalidades: set[str],
    ) -> list[str]:
        secoes = []

        for secao, palavras in self.PALAVRAS_CHAVE.items():
            if any(self._contem_expressao(texto, palavra) for palavra in palavras):
                secoes.append(secao)

        if self._eh_consulta_de_modalidades(texto):
            secoes.extend(("plano_trimestral", "outras_modalidades"))

        elif "trimestral" in modalidades:
            secoes.append("plano_trimestral")

        elif modalidades.intersection({"mensal", "semestral", "anual"}):
            secoes.append("outras_modalidades")

        elif self._eh_pedido_de_outra_opcao(texto):
            secoes.append("outras_modalidades")

        elif self._eh_consulta_de_preco(texto):
            secoes.append("plano_trimestral")

        if (
            "contratacao" in secoes
            and not modalidades
            and not self._eh_pedido_de_outra_opcao(texto)
        ):
            secoes.append("plano_trimestral")

        if modalidades == {"trimestral"}:
            secoes = [secao for secao in secoes if secao != "outras_modalidades"]

        elif modalidades and "trimestral" not in modalidades:
            secoes = [
                secao
                for secao in secoes
                if secao not in ("plano_trimestral", "recursos")
            ]

        return list(dict.fromkeys(secoes))

    def _selecionar_recursos(
        self,
        texto: str,
        recursos: dict,
    ) -> dict:
        selecionados = {
            campo: recursos[campo]
            for campo, palavras in self.RECURSOS_POR_TEMA.items()
            if campo in recursos
            and any(self._contem_expressao(texto, palavra) for palavra in palavras)
        }

        if not selecionados:
            return {"restricao": recursos.get("restricao", "")}

        if recursos.get("restricao"):
            selecionados["restricao"] = recursos["restricao"]

        relacoes = recursos.get("relacao_com_necessidades", {})

        if isinstance(relacoes, dict):
            relacoes_selecionadas = {
                campo: relacoes[campo]
                for campo, palavras in self.RELACAO_RECURSOS_POR_TEMA.items()
                if campo in relacoes
                and any(self._contem_expressao(texto, palavra) for palavra in palavras)
            }

            if relacoes_selecionadas:
                selecionados["relacao_com_necessidades"] = relacoes_selecionadas

        return selecionados

    def _montar_secoes(
        self,
        secoes: list[str],
        texto: str,
    ) -> list[tuple[str, object]]:
        resultado = []

        for secao in secoes:
            caminho = self.CAMINHOS_SECOES.get(secao)

            if not caminho:
                continue

            conteudo = self._obter_caminho(
                self.conhecimento,
                caminho,
            )

            if conteudo is None:
                continue

            if secao == "recursos" and isinstance(conteudo, dict):
                conteudo = self._selecionar_recursos(texto, conteudo)

            resultado.append((secao, conteudo))

        return resultado

    def obter_contexto(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
    ) -> str:
        texto = self._normalizar(mensagem)
        modalidades = self._resolver_modalidades(texto, historico)

        secoes = self._identificar_secoes(texto, modalidades)

        secoes.sort(key=lambda secao: self.PRIORIDADE_SECOES.index(secao))

        secoes = secoes[: self.MAX_SECOES]

        partes = [
            "INFORMAÇÕES OFICIAIS DE REFERÊNCIA.",
            "Use somente os fatos presentes nas seções recuperadas.",
            "A ausência de uma informação não autoriza inventar ou presumir dados.",
        ]

        for nome, conteudo in self._montar_secoes(secoes, texto):
            if isinstance(conteudo, (dict, list)):
                conteudo = json.dumps(
                    conteudo,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )

            partes.append(f"{nome.upper()}:\n{conteudo}")

        return "\n\n".join(partes)
