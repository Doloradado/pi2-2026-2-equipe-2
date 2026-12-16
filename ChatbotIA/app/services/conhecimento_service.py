import json
import re
import unicodedata
from pathlib import Path


class ConhecimentoService:
    MAX_SECOES = 4

    MODALIDADES = {
        "trimestral": "trimestral",
        "mensal": "mensal",
        "semestral": "semestral",
        "anual": "anual",
        "seis meses": "semestral",
        "6 meses": "semestral",
        "doze meses": "anual",
        "12 meses": "anual",
        "tres meses": "trimestral",
        "3 meses": "trimestral",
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
        "e os beneficios",
        "quais beneficios",
        "o que oferece",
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
            "beneficios",
            "vantagem",
            "vantagens",
            "diferencial",
            "diferenciais",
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

    CAMINHOS_SECOES = {
        "institucional": "institucional",
        "atendimento": "atendimento",
        "dificuldades": "atendimento.dificuldades_comuns",
        "recursos": "recursos",
        "plano_trimestral": "planos.trimestral",
        "outras_modalidades": "planos",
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

        if not caminho.exists():
            raise FileNotFoundError(
                f"Arquivo de conhecimento não encontrado: {caminho}"
            )

        with caminho.open("r", encoding="utf-8") as arquivo:
            self.conhecimento = json.load(arquivo)

        if not isinstance(self.conhecimento, dict):
            raise ValueError(
                "A estrutura do arquivo metodo_hook.json deve ser um objeto JSON."
            )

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

    def _ultima_mensagem_usuario(
        self,
        historico: list[dict] | None,
        mensagem_atual: str,
    ) -> str | None:
        if not historico:
            return None

        mensagem_atual_normalizada = self._normalizar(mensagem_atual)

        for item in reversed(historico):
            if not isinstance(item, dict):
                continue

            if item.get("role") != "user":
                continue

            conteudo = item.get("content", "")

            if not isinstance(conteudo, str):
                continue

            conteudo_normalizado = self._normalizar(conteudo)

            if conteudo_normalizado == mensagem_atual_normalizada:
                continue

            return conteudo_normalizado

        return None

    def _resolver_modalidades(
        self,
        texto: str,
        historico: list[dict] | None,
    ) -> set[str]:
        modalidades = self._modalidades_na_mensagem(texto)

        if modalidades:
            return modalidades

        if not self._eh_referencia_contextual(texto):
            return set()

        ultima_mensagem = self._ultima_mensagem_usuario(
            historico,
            texto,
        )

        if not ultima_mensagem:
            return set()

        return self._modalidades_na_mensagem(ultima_mensagem)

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
            "investimento",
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
            "sem ser",
            "diferente do",
            "diferente da",
            "fora o",
            "fora a",
            "alem do",
            "alem da",
        )

        return any(self._contem_expressao(texto, termo) for termo in termos)

    def _eh_consulta_de_beneficios(self, texto: str) -> bool:
        termos = (
            "beneficio",
            "beneficios",
            "vantagem",
            "vantagens",
            "diferencial",
            "diferenciais",
            "o que inclui",
            "o que oferece",
            "o que tem",
            "servicos",
            "recursos",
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

        consulta_modalidades = self._eh_consulta_de_modalidades(texto)
        pedido_outra_opcao = self._eh_pedido_de_outra_opcao(texto)
        consulta_preco = self._eh_consulta_de_preco(texto)
        consulta_beneficios = self._eh_consulta_de_beneficios(texto)

        if consulta_modalidades:
            secoes.extend(("plano_trimestral", "outras_modalidades"))

        elif pedido_outra_opcao:
            secoes.append("outras_modalidades")

        elif modalidades:
            if "trimestral" in modalidades:
                secoes.append("plano_trimestral")

            if modalidades - {"trimestral"}:
                secoes.append("outras_modalidades")

        elif consulta_preco:
            # Sem modalidade identificada, não disponibiliza
            # o preço do trimestral.
            secoes.append("outras_modalidades")

        elif consulta_beneficios:
            # Disponibiliza os recursos confirmados do trimestral,
            # mas sem carregar os dados comerciais e o preço.
            secoes.append("recursos")

        if "contratacao" in secoes and not modalidades and not pedido_outra_opcao:
            secoes.append("plano_trimestral")

        if modalidades and "trimestral" not in modalidades and not pedido_outra_opcao:
            secoes = [
                secao
                for secao in secoes
                if secao not in ("plano_trimestral", "recursos")
            ]

        return list(dict.fromkeys(secoes))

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

            if secao == "recursos":
                if not isinstance(conteudo, dict):
                    continue

                conteudo = {
                    "regra": conteudo.get("regra", ""),
                    "recursos_confirmados_trimestral": conteudo.get(
                        "recursos_confirmados_trimestral",
                        [],
                    ),
                    "restricao": conteudo.get("restricao", ""),
                }

            if secao == "outras_modalidades":
                if not isinstance(conteudo, dict):
                    continue

                conteudo = {
                    "modalidades_existentes": conteudo.get(
                        "modalidades_existentes",
                        [],
                    ),
                    "outras_modalidades": conteudo.get(
                        "outras_modalidades",
                        {},
                    ),
                }

            resultado.append((secao, conteudo))

        return resultado

    def obter_contexto(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
    ) -> str:
        texto = self._normalizar(mensagem)

        modalidades = self._resolver_modalidades(
            texto,
            historico,
        )

        secoes = self._identificar_secoes(
            texto,
            modalidades,
        )

        secoes = [secao for secao in self.PRIORIDADE_SECOES if secao in secoes][
            : self.MAX_SECOES
        ]

        partes = [
            "INFORMAÇÕES OFICIAIS DE REFERÊNCIA.",
            "Utilize somente os fatos expressamente confirmados.",
            "Não transforme informações pendentes em fatos.",
            "A ausência de informação não autoriza suposições.",
            (
                "Não invente preços, condições de pagamento, benefícios, "
                "serviços, suporte ou características dos planos."
            ),
            (
                "O preço de R$ 349,90 e as condições de até 12x no cartão "
                "são exclusivos do plano trimestral. Nunca atribua esses "
                "dados a outra modalidade."
            ),
            (
                "Se a pergunta sobre preço não identificar a modalidade, "
                "pergunte a qual plano o cliente se refere. Não presuma "
                "que ele esteja perguntando pelo trimestral."
            ),
            (
                "Os recursos confirmados do plano trimestral não devem "
                "ser apresentados como recursos de outras modalidades."
            ),
            (
                "Se uma informação comercial ou um benefício não estiver "
                "explicitamente confirmado, informe que precisa ser "
                "confirmado com Wilson ou um responsável."
            ),
        ]

        for nome, conteudo in self._montar_secoes(
            secoes,
            texto,
        ):
            if isinstance(conteudo, (dict, list)):
                conteudo = json.dumps(
                    conteudo,
                    ensure_ascii=False,
                    separators=(",", ":"),
                )

            partes.append(f"{nome.upper()}:\n{conteudo}")

        return "\n\n".join(partes)
