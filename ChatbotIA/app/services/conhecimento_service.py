import json
import re
import unicodedata
from pathlib import Path


class ConhecimentoService:
    MODALIDADES = {
        "trimestral": ("trimestral", "tres meses", "3 meses", "um trimestre"),
        "mensal": ("mensal", "mensalidade", "um mes", "1 mes"),
        "semestral": ("semestral", "seis meses", "6 meses", "meio ano"),
        "anual": ("anual", "doze meses", "12 meses", "um ano", "1 ano"),
    }

    PLURAIS_IRREGULARES = {
        "lesoes": "lesao",
        "meses": "mes",
        "vezes": "vez",
        "dores": "dor",
        "mulheres": "mulher",
    }

    REFERENCIAS_AO_CONTEXTO = (
        "e quanto",
        "quanto custa",
        "quanto fica",
        "qual o valor",
        "e o preco",
        "o que inclui",
        "o que esta incluido",
        "o que esta incluso",
        "esta incluido",
        "esta incluso",
        "ele inclui",
        "ela inclui",
        "e esse",
        "e essa",
        "nesse",
        "nessa",
        "esse plano",
        "essa modalidade",
        "desse plano",
        "deste plano",
        "nesse plano",
        "neste plano",
        "do plano",
        "no plano",
        "dessa modalidade",
        "desta modalidade",
        "nessa modalidade",
        "nesta modalidade",
        "da modalidade",
        "e a duracao",
        "e o pagamento",
        "e o parcelamento",
        "parcelar",
        "parcelamento",
        "parcelas",
        "no cartao",
        "pelo cartao",
        "tem como dividir",
        "da para dividir",
        "me fale mais",
        "me explica melhor",
        "explica melhor",
        "mais detalhes",
        "quais sao os beneficios",
        "quais os beneficios",
        "quais beneficios",
        "os beneficios",
        "e os beneficios",
        "quais sao os recursos",
        "quais recursos",
        "quais sao os servicos",
        "quais servicos",
        "o que oferece",
        "o que recebe",
        "o que vem",
    )

    TERMOS_CONSULTA_MODALIDADES = (
        "quais planos",
        "quais sao os planos",
        "quais modalidades",
        "quais sao as modalidades",
        "quais opcoes",
        "quais sao as opcoes",
        "outras opcoes",
        "outros planos",
        "todas as modalidades",
        "opcoes de plano",
        "planos disponiveis",
        "modalidades disponiveis",
        "quais planos existem",
    )

    TERMOS_PRECO = (
        "preco",
        "valor",
        "quanto custa",
        "quanto custam",
        "quanto fica",
        "quanto sai",
        "qual o investimento",
        "investimento",
        "custa",
        "custam",
        "caro",
        "cara",
        "mensalidade",
        "por mes",
        "quanto pagaria",
        "comparar planos",
        "compare os planos",
    )

    TERMOS_PARCELAMENTO = (
        "parcelar",
        "parcelamento",
        "parcela",
        "parcelado",
        "parcelada",
        "cartao",
        "dividir",
        "em vezes",
        "12 vezes",
        "doze vezes",
        "pagamento a vista",
        "a vista",
    )

    TERMOS_BENEFICIOS = (
        "beneficio",
        "beneficios",
        "vantagem",
        "vantagens",
        "diferencial",
        "diferenciais",
    )

    TERMOS_CONTEUDO_DE_PLANO = (
        "beneficio",
        "vantagem",
        "diferencial",
        "inclui",
        "incluido",
        "incluso",
        "recurso",
        "recursos",
        "item",
        "itens",
        "o que oferece",
        "o que recebe",
        "o que vem",
        "quais servicos",
        "quais recursos",
        "servicos do plano",
        "recursos do plano",
        "itens do plano",
        "tem no plano",
        "vem no plano",
        "faz parte",
    )

    TERMOS_REFERENCIA_EXPLICITA_PLANO = (
        "do plano",
        "no plano",
        "nesse plano",
        "neste plano",
        "desse plano",
        "deste plano",
        "esse plano",
        "da modalidade",
        "nessa modalidade",
        "nesta modalidade",
        "dessa modalidade",
        "desta modalidade",
        "essa modalidade",
        "para esse plano",
        "para essa modalidade",
        "beneficios do plano",
        "recursos do plano",
        "itens do plano",
    )

    TERMOS_INCLUSAO_DIRETA = (
        "o que inclui",
        "o que esta incluido",
        "o que esta incluso",
        "o que vem",
        "o que recebe",
        "quais itens estao incluidos",
        "quais itens estao inclusos",
        "quais recursos estao incluidos",
        "quais recursos estao inclusos",
    )

    TERMOS_CONSULTORIA_GERAL = (
        "beneficio da consultoria",
        "beneficios da consultoria",
        "vantagem da consultoria",
        "vantagens da consultoria",
        "diferenciais da consultoria",
        "servicos da consultoria",
        "recursos da consultoria",
        "o que a consultoria oferece",
        "o que a consultoria inclui",
        "o que esta incluido na consultoria",
        "o que esta incluso na consultoria",
        "quais servicos a consultoria oferece",
        "quais recursos a consultoria oferece",
        "servicos oferecidos pela consultoria",
        "recursos oferecidos pela consultoria",
        "o que voces oferecem",
        "a consultoria inclui",
        "consultoria inclui",
    )

    TERMOS_TRANSFERENCIA = (
        "falar com wilson",
        "falar com o wilson",
        "quero falar com",
        "gostaria de falar com",
        "posso falar com o responsavel",
        "falar diretamente com o responsavel",
        "falar com o responsavel",
        "falar com uma pessoa",
        "falar com alguem",
        "atendimento humano",
        "atendente humano",
        "quero um atendente",
        "pessoa de verdade",
        "conversar com uma pessoa",
        "quero negociar",
        "negociar o valor",
        "tem como negociar",
        "quero contratar",
        "vou contratar",
        "quero fechar",
        "quero comprar",
        "quero pagar",
        "quero fazer minha inscricao",
        "quero me inscrever",
        "pode mandar o link",
        "me envie o link",
        "quero iniciar minha contratacao",
        "problema no pagamento",
        "pagamento recusado",
        "pagamento nao passou",
        "nao consigo pagar",
        "cobranca indevida",
        "fui cobrado",
        "quero reclamar",
        "fazer uma reclamacao",
        "estou insatisfeito",
    )

    PALAVRAS_CHAVE = {
        "atendimento": (
            "como funciona",
            "funcionamento",
            "como trabalha",
            "como acontece",
            "etapas",
            "processo",
            "como e a consultoria",
            "como seria",
            "consultoria funciona",
            "metodo hook",
            "metodo",
            "como voces trabalham",
            "como funciona o atendimento",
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
            "dieta",
            "tempo",
            "rotina",
            "ja tentei",
            "tentativas",
            "perder peso",
            "perder quilos",
            "perder kilos",
            "perda de peso",
            "emagrecer",
            "emagrecimento",
            "nao consigo",
            "nao sei por onde comecar",
            "comecar do zero",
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
            "demonstrativo",
            "avaliacao",
            "acompanhamento",
            "whatsapp",
            "alimentar",
            "nutricional",
            "suporte",
            "servico",
            "recurso",
            "beneficio",
            "vantagem",
            "diferencial",
            "item",
            "o que oferece",
            "o que tem",
            "personaliza",
            "personalizado",
            "personalizacao",
            "inclui",
            "incluido",
            "incluso",
            "o que vem",
            "vem no plano",
            "treinar em casa",
            "treino em casa",
            "videos demonstrativos",
            "video demonstrativo",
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
            "cadastro",
        ),
        "saude": (
            "saude",
            "dor",
            "lesao",
            "doenca",
            "gravidez",
            "gestante",
            "ansiedade",
            "compulsao",
            "medicamento",
            "remedio",
            "orientacao medica",
            "diabetes",
            "hipertensao",
        ),
        "privacidade": (
            "dados",
            "privacidade",
            "senha",
            "informacoes pessoais",
        ),
    }

    CHAVES_TRANSFERENCIA = {
        "transferencia_humana",
        "regras_de_transferencia",
        "regras_transferencia",
        "regras_de_transferencia_humana",
        "criterios_de_transferencia",
        "criterios_transferencia",
        "quando_transferir",
        "quando_transferir_para_humano",
        "transferencia_para_humano",
    }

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

        self._validar_estrutura()

    def _validar_estrutura(self):
        for secao in ("institucional", "atendimento", "recursos", "planos"):
            if not isinstance(self.conhecimento.get(secao), dict):
                raise ValueError(
                    f"A seção '{secao}' deve existir e ser um objeto JSON."
                )

        if not isinstance(
            self.conhecimento["planos"].get("modalidades_existentes", []),
            list,
        ):
            raise ValueError(
                "A propriedade 'planos.modalidades_existentes' deve ser uma lista."
            )

    @staticmethod
    def _normalizar(texto: str) -> str:
        texto = unicodedata.normalize("NFD", str(texto).lower())
        texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
        texto = re.sub(r"[^\w\s]", " ", texto)
        return re.sub(r"\s+", " ", texto).strip()

    @classmethod
    def _normalizar_token(cls, token: str) -> str:
        token = cls._normalizar(token)

        if token in cls.PLURAIS_IRREGULARES:
            return cls.PLURAIS_IRREGULARES[token]

        if token.endswith("coes"):
            return token[:-4] + "cao"

        if token.endswith("oes"):
            return token[:-3] + "ao"

        if token.endswith("s") and len(token) > 3:
            return token[:-1]

        return token

    @classmethod
    def _contem_expressao(cls, texto: str, expressao: str) -> bool:
        palavras = [
            cls._normalizar_token(p)
            for p in cls._normalizar(texto).split()
        ]
        procuradas = [
            cls._normalizar_token(p)
            for p in cls._normalizar(expressao).split()
        ]

        if not palavras or not procuradas or len(procuradas) > len(palavras):
            return False

        tamanho = len(procuradas)

        return any(
            palavras[i : i + tamanho] == procuradas
            for i in range(len(palavras) - tamanho + 1)
        )

    @classmethod
    def _contem_algum_termo(
        cls,
        texto: str,
        termos: tuple[str, ...],
    ) -> bool:
        return any(cls._contem_expressao(texto, termo) for termo in termos)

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

    @staticmethod
    def _json_compacto(dados) -> str:
        return json.dumps(
            dados,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    def _modalidades_na_mensagem(self, texto: str) -> set[str]:
        encontradas = set()

        for modalidade, termos in self.MODALIDADES.items():
            if self._contem_algum_termo(texto, termos):
                encontradas.add(modalidade)

        return encontradas

    def _eh_referencia_contextual(self, texto: str) -> bool:
        if self._contem_algum_termo(
            texto,
            self.REFERENCIAS_AO_CONTEXTO,
        ):
            return True

        palavras = self._normalizar(texto).split()

        return 0 < len(palavras) <= 6 and palavras[0] in {
            "e",
            "ele",
            "ela",
            "esse",
            "essa",
            "nesse",
            "nessa",
        }

    def _ultima_modalidade_historico(
        self,
        historico: list[dict] | None,
    ) -> set[str]:
        if not isinstance(historico, list):
            return set()

        for item in reversed(historico[-12:]):
            if not isinstance(item, dict) or item.get("role") != "user":
                continue

            conteudo = item.get("content", "")

            if not isinstance(conteudo, str):
                continue

            encontradas = self._modalidades_na_mensagem(conteudo)

            if len(encontradas) == 1:
                return encontradas

            if len(encontradas) > 1:
                return set()

            if self._eh_referencia_contextual(conteudo):
                continue

            return set()

        return set()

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

        return self._ultima_modalidade_historico(historico)

    def _eh_consulta_especifica_de_plano(
        self,
        texto: str,
        modalidades: set[str],
    ) -> bool:
        """
        Identifica perguntas sobre benefícios, recursos ou inclusões
        de uma modalidade específica.

        Uma pergunta explicitamente sobre a consultoria em geral
        continua sendo classificada como consulta de recursos gerais.
        """

        if self._contem_algum_termo(
            texto,
            self.TERMOS_CONSULTORIA_GERAL,
        ):
            return False

        pergunta_sobre_conteudo = self._contem_algum_termo(
            texto,
            self.TERMOS_CONTEUDO_DE_PLANO,
        )

        if not pergunta_sobre_conteudo:
            return False

        # Se a modalidade veio da mensagem ou do histórico,
        # a pergunta sobre benefícios/recursos pertence a esse plano.
        if modalidades:
            return True

        # Sem modalidade, só classifica como pergunta de plano
        # quando a própria mensagem deixa clara essa referência.
        referencia_explicita = self._contem_algum_termo(
            texto,
            self.TERMOS_REFERENCIA_EXPLICITA_PLANO,
        )

        inclusao_direta = self._contem_algum_termo(
            texto,
            self.TERMOS_INCLUSAO_DIRETA,
        )

        return referencia_explicita or inclusao_direta

    def _identificar_secoes(
        self,
        texto: str,
        modalidades: set[str],
    ) -> list[str]:
        secoes = []

        for secao, termos in self.PALAVRAS_CHAVE.items():
            if self._contem_algum_termo(texto, termos):
                secoes.append(secao)

        # Se a pergunta trata dos benefícios ou recursos de um plano,
        # substitui a seção geral pela seção exclusiva da modalidade.
        if self._eh_consulta_especifica_de_plano(texto, modalidades):
            secoes = [
                secao for secao in secoes
                if secao != "recursos"
            ]
            secoes.append("recursos_plano")

        if self._contem_algum_termo(texto, self.TERMOS_PRECO):
            secoes.append("comercial")

        if self._contem_algum_termo(texto, self.TERMOS_PARCELAMENTO):
            secoes.append("parcelamento")

        if self._contem_algum_termo(
            texto,
            self.TERMOS_CONSULTA_MODALIDADES,
        ):
            secoes.append("modalidades")

        if modalidades:
            secoes.append("modalidade")

        if self._contem_algum_termo(
            texto,
            self.TERMOS_TRANSFERENCIA,
        ):
            secoes.append("transferencia")

        return list(dict.fromkeys(secoes))

    def _detalhes_modalidade(self, modalidade: str, planos: dict) -> dict:
        registro = planos.get(modalidade)

        if isinstance(registro, dict) and registro:
            return registro

        return {
            "nome": f"Plano {modalidade.capitalize()}",
            "existencia": f"A modalidade {modalidade} existe.",
            "informacoes_pendentes": [
                "Preço.",
                "Condições de pagamento.",
                "Recursos incluídos.",
                "Condições específicas de contratação.",
            ],
            "regra": (
                "As informações não cadastradas precisam ser confirmadas "
                "com Wilson ou pela equipe."
            ),
        }

    def _recursos_confirmados_por_plano(
        self,
        modalidades: set[str] | None = None,
    ) -> dict:
        recursos = self.conhecimento.get("recursos", {})
        planos = self.conhecimento.get("planos", {})
        inclusao = recursos.get("inclusao_confirmada_por_plano", {})

        if not isinstance(inclusao, dict):
            inclusao = {}

        # Não assume o trimestral quando nenhuma modalidade foi identificada.
        if not modalidades:
            return {}

        resultado = {}

        for modalidade in sorted(modalidades):
            registro = inclusao.get(modalidade)

            if isinstance(registro, dict):
                resultado[modalidade] = registro
                continue

            # Fallback para o cadastro comercial do trimestral,
            # caso a seção específica de inclusões não exista.
            if modalidade == "trimestral":
                trimestral = planos.get("trimestral", {})

                if (
                    isinstance(trimestral, dict)
                    and "recursos_inclusos" in trimestral
                ):
                    resultado[modalidade] = {
                        "recursos_inclusos": trimestral.get(
                            "recursos_inclusos"
                        ),
                        "situacao": (
                            "Itens cadastrados como inclusos "
                            "na modalidade trimestral."
                        ),
                    }
                    continue

            resultado[modalidade] = {
                "recursos_inclusos": None,
                "situacao": (
                    "Informação não cadastrada. A equipe precisa "
                    "confirmar os recursos incluídos."
                ),
            }

        return resultado

    def _contexto_recursos(self) -> dict:
        """
        Contexto exclusivo para perguntas sobre serviços existentes
        na consultoria, sem presumir sua inclusão em qualquer plano.
        """

        recursos = self.conhecimento.get("recursos", {})

        return {
            "escopo": (
                "Informações sobre serviços e recursos existentes "
                "na consultoria em geral. Esta seção não confirma "
                "a inclusão desses serviços em uma modalidade."
            ),
            "regra_geral": recursos.get(
                "regra_geral",
                "A existência de um serviço não significa que esteja "
                "incluído em todos os planos.",
            ),
            "servicos_e_recursos_da_consultoria": recursos.get(
                "servicos_e_recursos_da_consultoria", []
            ),
            "distincao_entre_servico_e_inclusao": recursos.get(
                "distincao_entre_servico_e_inclusao", {}
            ),
            "orientacao": (
                "Responder sobre a existência ou o funcionamento "
                "dos serviços consultados. Não apresentar serviços "
                "gerais como itens inclusos em um plano específico."
            ),
        }

    def _contexto_recursos_plano(
        self,
        modalidades: set[str],
    ) -> dict:
        """
        Contexto exclusivo para benefícios, recursos e inclusões
        de uma modalidade específica.

        Não inclui a lista geral de serviços da consultoria.
        """

        if not modalidades:
            return {
                "escopo": (
                    "Pergunta sobre benefícios ou itens incluídos "
                    "em um plano, mas a modalidade não foi identificada."
                ),
                "modalidade_nao_identificada": True,
                "orientacao": (
                    "Não presumir que o cliente esteja falando do "
                    "plano trimestral. Perguntar qual modalidade "
                    "deseja consultar."
                ),
            }

        return {
            "escopo": (
                "Pergunta sobre benefícios, recursos ou itens "
                "incluídos exclusivamente na modalidade identificada."
            ),
            "modalidades_consultadas": sorted(modalidades),
            "inclusao_confirmada_por_plano": (
                self._recursos_confirmados_por_plano(modalidades)
            ),
            "regra": (
                "Utilizar somente os itens confirmados para a modalidade "
                "consultada. Não apresentar a lista geral de serviços "
                "da consultoria como se fossem benefícios ou itens "
                "incluídos nesse plano. Não transferir recursos de "
                "outras modalidades. Se a inclusão não estiver "
                "confirmada, informar que Wilson ou a equipe precisa "
                "verificar."
            ),
        }

    def _contexto_modalidade(self, modalidades: set[str]) -> dict:
        planos = self.conhecimento.get("planos", {})
        campos = (
            "nome",
            "duracao",
            "existencia",
            "posicionamento",
            "informacoes_pendentes",
            "restricoes",
            "confirmacao",
            "regra",
        )

        detalhes = {}

        for modalidade in sorted(modalidades):
            registro = self._detalhes_modalidade(modalidade, planos)
            detalhes[modalidade] = {
                campo: registro[campo]
                for campo in campos
                if campo in registro and registro[campo] not in (None, "")
            }

        return {
            "modalidades_mencionadas": sorted(modalidades),
            "detalhes": detalhes,
        }

    def _contexto_comercial(self, modalidades: set[str]) -> dict:
        planos = self.conhecimento.get("planos", {})
        campos = (
            "nome",
            "duracao",
            "existencia",
            "valor_total",
            "pagamento",
            "recursos_inclusos",
            "informacoes_pendentes",
            "regra",
            "posicionamento",
        )

        if modalidades:
            detalhes = {}

            for modalidade in sorted(modalidades):
                registro = self._detalhes_modalidade(modalidade, planos)
                detalhes[modalidade] = {
                    campo: registro[campo]
                    for campo in campos
                    if campo in registro and registro[campo] not in (None, "")
                }

            return {
                "modalidades_mencionadas": sorted(modalidades),
                "detalhes_comerciais": detalhes,
                "regra": (
                    "Responder somente sobre as modalidades mencionadas. "
                    "Não transferir preços ou condições de uma modalidade "
                    "para outra. Informar quando algum dado não estiver "
                    "cadastrado."
                ),
            }

        trimestral = self._detalhes_modalidade("trimestral", planos)
        existentes = planos.get("modalidades_existentes", [])
        existentes_texto = self._json_compacto(existentes)
        outras_modalidades = {}

        for modalidade in ("mensal", "semestral", "anual"):
            existe = modalidade in planos or self._contem_expressao(
                existentes_texto, modalidade
            )

            if not existe:
                continue

            registro = self._detalhes_modalidade(modalidade, planos)
            outras_modalidades[modalidade] = {
                campo: registro[campo]
                for campo in campos
                if campo in registro and registro[campo] not in (None, "")
            }

        return {
            "oferta_principal": planos.get("estrategia_comercial", {}),
            "plano_trimestral": {
                campo: trimestral[campo]
                for campo in campos
                if campo in trimestral and trimestral[campo] not in (None, "")
            },
            "outras_modalidades": outras_modalidades,
            "modalidades_existentes": existentes,
            "regra": (
                "Quando o cliente perguntar genericamente quanto custa "
                "a consultoria, apresentar o plano trimestral como opção "
                "principal. Informar que os preços e as condições das "
                "outras modalidades precisam ser confirmados quando não "
                "estiverem cadastrados. Não inventar valores."
            ),
        }

    def _contexto_parcelamento(self, modalidades: set[str]) -> dict:
        planos = self.conhecimento.get("planos", {})
        parcelamento = planos.get("parcelamento", {})
        condicoes = {}

        for modalidade in sorted(modalidades):
            registro = self._detalhes_modalidade(modalidade, planos)
            condicoes[modalidade] = {
                campo: registro[campo]
                for campo in ("nome", "pagamento")
                if campo in registro and registro[campo] not in (None, "")
            }

            if "pagamento" not in condicoes[modalidade]:
                condicoes[modalidade]["situacao"] = (
                    "As condições de parcelamento precisam ser "
                    "confirmadas por Wilson ou pela equipe."
                )

        if not modalidades:
            condicoes["modalidade_nao_identificada"] = {
                "situacao": (
                    "Não foi possível identificar a modalidade. "
                    "Perguntar ao cliente qual plano deseja consultar."
                )
            }

        # As regras gerais de parcelamento só são fornecidas quando
        # o trimestral foi identificado.
        regras = parcelamento if modalidades == {"trimestral"} else {}

        return {
            "regras_de_parcelamento": regras,
            "condicoes_por_modalidade": condicoes,
            "regra": (
                "Considerar exclusivamente as condições da modalidade "
                "identificada no texto ou no histórico. Se nenhuma "
                "modalidade puder ser identificada, perguntar qual plano "
                "o cliente deseja consultar. Não presumir que outras "
                "modalidades possuem o mesmo parcelamento do trimestral."
            ),
        }

    def _contexto_transferencia(self) -> dict:
        encontrados = {}

        def procurar(objeto, caminho=""):
            if isinstance(objeto, dict):
                for chave, valor in objeto.items():
                    chave_normalizada = self._normalizar(str(chave)).replace(
                        " ", "_"
                    )
                    novo_caminho = (
                        f"{caminho}.{chave}" if caminho else str(chave)
                    )

                    if chave_normalizada in self.CHAVES_TRANSFERENCIA:
                        encontrados[novo_caminho] = valor
                    else:
                        procurar(valor, novo_caminho)

            elif isinstance(objeto, list):
                for indice, valor in enumerate(objeto):
                    procurar(valor, f"{caminho}[{indice}]")

        procurar(self.conhecimento)

        return {
            "regras_cadastradas": encontrados,
            "criterios_gerais": (
                "Encaminhar quando o cliente pedir atendimento humano ou "
                "falar com o responsável, demonstrar intenção efetiva de "
                "contratar ou pagar, solicitar negociação, apresentar "
                "problema de pagamento ou registrar reclamação. "
                "Perguntas informativas, por si só, não exigem transferência."
            ),
            "orientacao": (
                "Não afirmar que a transferência foi realizada antes "
                "de o sistema confirmar o encaminhamento."
            ),
        }

    def _contexto_base(self) -> dict:
        conhecimento = self.conhecimento
        institucional = conhecimento.get("institucional", {})
        atendimento = conhecimento.get("atendimento", {})

        return {
            "consultoria": {
                "nome": institucional.get("nome", ""),
                "responsavel": institucional.get("responsavel", ""),
                "descricao": institucional.get("descricao", ""),
                "identidade_atendimento": institucional.get(
                    "identidade_atendimento", ""
                ),
                "metodo": institucional.get("metodo", {}),
            },
            "principios_de_atendimento": {
                "continuidade": atendimento.get("continuidade", []),
                "regras_de_conducao": atendimento.get(
                    "regras_de_conducao", []
                ),
            },
        }

    def _montar_secoes(
        self,
        secoes: list[str],
        modalidades: set[str],
    ) -> list[tuple[str, object]]:
        conhecimento = self.conhecimento
        planos = conhecimento.get("planos", {})
        resultado = []

        for secao in secoes:
            conteudo = None

            if secao == "atendimento":
                atendimento = conhecimento.get("atendimento", {})
                conteudo = {
                    "objetivo_atendimento": atendimento.get(
                        "objetivo_atendimento", ""
                    ),
                    "identificacao_lead": atendimento.get(
                        "identificacao_lead", {}
                    ),
                    "processo_comercial": atendimento.get(
                        "processo_comercial", []
                    ),
                }

            elif secao == "dificuldades":
                conteudo = self._obter_caminho(
                    conhecimento,
                    "atendimento.dificuldades_comuns",
                )

            elif secao == "recursos":
                conteudo = self._contexto_recursos()

            elif secao == "recursos_plano":
                conteudo = self._contexto_recursos_plano(modalidades)

            elif secao == "objecoes":
                conteudo = planos.get("objecoes", {})

            elif secao == "contratacao":
                conteudo = conhecimento.get("contratacao", {})

            elif secao == "saude":
                conteudo = conhecimento.get(
                    "saude_e_responsabilidade",
                    conhecimento.get("saude", {}),
                )

            elif secao == "privacidade":
                conteudo = conhecimento.get("privacidade", {})

            elif secao == "modalidades":
                conteudo = {
                    "modalidades_existentes": planos.get(
                        "modalidades_existentes", []
                    ),
                    "orientacao": planos.get("consulta_de_modalidades", {}),
                }

            elif secao == "modalidade":
                conteudo = self._contexto_modalidade(modalidades)

            elif secao == "comercial":
                conteudo = self._contexto_comercial(modalidades)

            elif secao == "parcelamento":
                conteudo = self._contexto_parcelamento(modalidades)

            elif secao == "transferencia":
                conteudo = self._contexto_transferencia()

            if conteudo:
                resultado.append((secao, conteudo))

        return resultado

    def obter_contexto(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
    ) -> str:
        modalidades = self._resolver_modalidades(mensagem, historico)
        secoes = self._identificar_secoes(mensagem, modalidades)

        partes = [
            (
                "REFERÊNCIA OFICIAL DO ATENDIMENTO HOOK.\n"
                "Utilize estas informações como fonte factual para "
                "responder ao cliente. A interpretação da intenção e "
                "a formulação da resposta cabem ao assistente.\n"
                "Não invente preços, inclusões, condições comerciais, "
                "links ou procedimentos.\n"
                "Não transfira informações de uma modalidade para outra.\n"
                "Responda diretamente ao que foi perguntado.\n"
                "Considere o contexto da conversa e não repita perguntas "
                "já respondidas.\n"
                "Diferencie a existência de um serviço de sua inclusão "
                "em um plano específico.\n"
                "Quando uma informação não estiver cadastrada, deixe "
                "essa limitação explícita, sem inventar uma resposta."
            ),
            "CONTEXTO GERAL:\n" + self._json_compacto(self._contexto_base()),
        ]

        for nome, conteudo in self._montar_secoes(secoes, modalidades):
            partes.append(
                f"{nome.upper()}:\n{self._json_compacto(conteudo)}"
            )

        return "\n\n".join(partes)