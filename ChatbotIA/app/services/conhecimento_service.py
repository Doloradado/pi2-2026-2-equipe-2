import json
import re
import unicodedata
from pathlib import Path


class ConhecimentoService:
    """
    Recupera informações oficiais para contextualizar o modelo.

    Seleciona somente as informações pertinentes à mensagem e ao histórico.
    Não escreve respostas ao cliente nem substitui a interpretação do Ollama.
    """

    MAX_SECOES = 5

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
        "um mes": "mensal",
        "1 mes": "mensal",
        "um ano": "anual",
        "1 ano": "anual",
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
        "ele inclui",
        "ela inclui",
        "e esse",
        "e essa",
        "nesse",
        "nesse plano",
        "esse plano",
        "essa modalidade",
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
        "mais detalhes",
        "e os beneficios",
        "quais beneficios",
        "o que oferece",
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
    )

    TERMOS_PRECO = (
        "preco",
        "precos",
        "valor",
        "valores",
        "quanto custa",
        "quanto custam",
        "quanto fica",
        "quanto sai",
        "qual o investimento",
        "investimento",
        "custa",
        "custam",
    )

    TERMOS_PARCELAMENTO = (
        "parcelar",
        "parcelamento",
        "parcelas",
        "parcelado",
        "parcelada",
        "cartao",
        "dividir",
        "em vezes",
        "12 vezes",
        "doze vezes",
    )

    # Categorias complementares. O conteúdo comercial e os detalhes
    # das modalidades são recuperados separadamente.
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
            "como funciona a consultoria",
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
            "emagrecer",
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
            "recursos",
            "beneficio",
            "beneficios",
            "vantagem",
            "diferencial",
            "o que oferece",
            "o que tem",
            "personaliza",
            "inclui",
            "incluido",
            "incluidos",
            "incluso",
            "inclusos",
            "o que vem",
            "vem no plano",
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

    PRIORIDADE_SECOES = (
        "saude",
        "contratacao",
        "modalidades",
        "modalidade",
        "comercial",
        "parcelamento",
        "recursos",
        "atendimento",
        "dificuldades",
        "objecoes",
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
        texto = unicodedata.normalize("NFD", str(texto).lower())

        texto = "".join(
            caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
        )

        texto = re.sub(r"[^\w\s]", " ", texto)

        return re.sub(r"\s+", " ", texto).strip()

    @staticmethod
    def _contem_expressao(texto: str, expressao: str) -> bool:
        if not texto or not expressao:
            return False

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

    @staticmethod
    def _json_compacto(dados) -> str:
        return json.dumps(
            dados,
            ensure_ascii=False,
            separators=(",", ":"),
        )

    def _contem_algum_termo(
        self,
        texto: str,
        termos: tuple[str, ...],
    ) -> bool:
        texto = self._normalizar(texto)

        return any(
            self._contem_expressao(
                texto,
                self._normalizar(termo),
            )
            for termo in termos
        )

    def _modalidades_na_mensagem(self, texto: str) -> set[str]:
        texto = self._normalizar(texto)
        encontradas = set()

        for termo, modalidade in self.MODALIDADES.items():
            termo_normalizado = self._normalizar(termo)

            if self._contem_expressao(texto, termo_normalizado):
                encontradas.add(modalidade)

        return encontradas

    def _eh_referencia_contextual(self, texto: str) -> bool:
        texto = self._normalizar(texto)

        if self._contem_algum_termo(
            texto,
            self.REFERENCIAS_AO_CONTEXTO,
        ):
            return True

        palavras = texto.split()

        return len(palavras) <= 5 and bool(
            palavras
            and palavras[0]
            in {
                "e",
                "ele",
                "ela",
                "esse",
                "essa",
                "nesse",
                "nessa",
            }
        )

    def _ultima_modalidade_historico(
        self,
        historico: list[dict] | None,
    ) -> set[str]:
        if not isinstance(historico, list):
            return set()

        for item in reversed(historico):
            if not isinstance(item, dict):
                continue

            if item.get("role") not in ("user", "assistant"):
                continue

            conteudo = item.get("content", "")

            if not isinstance(conteudo, str):
                continue

            encontradas = self._modalidades_na_mensagem(conteudo)

            # Menções a várias modalidades não representam necessariamente
            # a modalidade à qual o cliente está se referindo.
            if len(encontradas) == 1:
                return encontradas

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

    def _identificar_secoes(
        self,
        texto: str,
        modalidades: set[str],
    ) -> list[str]:
        texto_normalizado = self._normalizar(texto)
        secoes = []

        for secao, palavras in self.PALAVRAS_CHAVE.items():
            if any(
                self._contem_expressao(
                    texto_normalizado,
                    self._normalizar(palavra),
                )
                for palavra in palavras
            ):
                secoes.append(secao)

        if self._contem_algum_termo(
            texto_normalizado,
            self.TERMOS_PRECO,
        ):
            secoes.append("comercial")

        if self._contem_algum_termo(
            texto_normalizado,
            self.TERMOS_PARCELAMENTO,
        ):
            secoes.append("parcelamento")

        if self._contem_algum_termo(
            texto_normalizado,
            self.TERMOS_CONSULTA_MODALIDADES,
        ):
            secoes.append("modalidades")

        if modalidades:
            secoes.append("modalidade")

        return list(dict.fromkeys(secoes))

    def _limitar_secoes(self, secoes: list[str]) -> list[str]:
        if len(secoes) <= self.MAX_SECOES:
            return secoes

        prioridade = {
            nome: indice for indice, nome in enumerate(self.PRIORIDADE_SECOES)
        }

        ordenadas = sorted(
            secoes,
            key=lambda nome: prioridade.get(nome, len(prioridade)),
        )

        selecionadas = set(ordenadas[: self.MAX_SECOES])

        # Preserva a ordem original das seções selecionadas.
        return [secao for secao in secoes if secao in selecionadas]

    def _detalhes_modalidade(
        self,
        modalidade: str,
        planos: dict,
    ) -> dict:
        registro = planos.get(modalidade)

        if isinstance(registro, dict) and registro:
            return registro

        # Compatibilidade com a estrutura anterior, na qual as modalidades
        # mensal, semestral e anual podiam estar agrupadas em "outras_modalidades".
        outras = planos.get("outras_modalidades", {})

        if not isinstance(outras, dict):
            outras = {}

        modalidades_existentes = {
            self._normalizar(nome)
            for nome in outras.get("modalidades_existentes", [])
            if isinstance(nome, str)
        }

        nome_exibicao = modalidade.capitalize()

        return {
            "nome": f"Plano {nome_exibicao}",
            "existencia": (
                f"A modalidade {modalidade} existe."
                if modalidade in modalidades_existentes or modalidade == "mensal"
                else ""
            ),
            "informacoes_pendentes": outras.get(
                "informacoes_pendentes",
                [],
            ),
            "restricoes": outras.get(
                "restricoes",
                [],
            ),
            "confirmacao": outras.get(
                "confirmacao",
                "",
            ),
        }

    def _recursos_confirmados_por_plano(
        self,
        modalidades: set[str] | None = None,
    ) -> dict:
        recursos = self.conhecimento.get("recursos", {})
        planos = self.conhecimento.get("planos", {})

        inclusao = recursos.get(
            "inclusao_confirmada_por_plano",
            {},
        )

        if not isinstance(inclusao, dict):
            inclusao = {}

        resultado = {}

        modalidades_selecionadas = (
            modalidades
            if modalidades
            else {"mensal", "trimestral", "semestral", "anual"}
        )

        for modalidade in sorted(modalidades_selecionadas):
            registro = inclusao.get(modalidade)

            if isinstance(registro, dict):
                resultado[modalidade] = registro
                continue

            # Compatibilidade com a versão anterior do JSON.
            if modalidade == "trimestral":
                trimestral = planos.get("trimestral", {})

                if not isinstance(trimestral, dict):
                    trimestral = {}

                itens = recursos.get(
                    "recursos_confirmados_trimestral",
                    trimestral.get(
                        "recursos_inclusos",
                        trimestral.get("inclui", []),
                    ),
                )

                resultado[modalidade] = {
                    "recursos_inclusos": itens,
                    "situacao": ("Itens confirmados na modalidade trimestral."),
                }
            else:
                resultado[modalidade] = {
                    "recursos_inclusos": None,
                    "situacao": (
                        "Informação não cadastrada. "
                        "A equipe precisa confirmar os recursos incluídos."
                    ),
                }

        return resultado

    def _contexto_recursos(
        self,
        modalidades: set[str],
    ) -> dict:
        recursos = self.conhecimento.get("recursos", {})

        return {
            "regra_geral": recursos.get(
                "regra_geral",
                recursos.get(
                    "regra",
                    "A existência de um serviço não significa que esteja "
                    "incluído em todos os planos.",
                ),
            ),
            "servicos_e_recursos_da_consultoria": recursos.get(
                "servicos_e_recursos_da_consultoria",
                [],
            ),
            "inclusao_confirmada_por_plano": (
                self._recursos_confirmados_por_plano(modalidades)
            ),
            "regra_trimestral": recursos.get(
                "regra_trimestral",
                "",
            ),
            "regras_de_apresentacao": recursos.get(
                "regras_de_apresentacao",
                [],
            ),
        }

    def _contexto_modalidade(
        self,
        modalidades: set[str],
    ) -> dict:
        planos = self.conhecimento.get("planos", {})

        detalhes = {
            modalidade: self._detalhes_modalidade(
                modalidade,
                planos,
            )
            for modalidade in sorted(modalidades)
        }

        return {
            "modalidades_mencionadas": sorted(modalidades),
            "detalhes": detalhes,
            "recursos_confirmados_por_modalidade": (
                self._recursos_confirmados_por_plano(modalidades)
            ),
            "regras_outras_modalidades": planos.get(
                "regras_outras_modalidades",
                planos.get("outras_modalidades", {}),
            ),
        }

    def _contexto_comercial(
        self,
        modalidades: set[str],
    ) -> dict:
        planos = self.conhecimento.get("planos", {})

        if modalidades:
            return {
                "modalidades_mencionadas": sorted(modalidades),
                "detalhes_comerciais": {
                    modalidade: self._detalhes_modalidade(
                        modalidade,
                        planos,
                    )
                    for modalidade in sorted(modalidades)
                },
                "regra": (
                    "Responder somente sobre as modalidades mencionadas. "
                    "Não transferir preços ou condições de uma modalidade "
                    "para outra."
                ),
            }

        return {
            "oferta_principal": planos.get(
                "estrategia_comercial",
                {},
            ),
            "plano_trimestral": planos.get(
                "trimestral",
                {},
            ),
            "regra": (
                "Quando o cliente perguntar genericamente quanto custa "
                "a consultoria, apresentar a oferta trimestral como "
                "opção principal. Não inventar outras condições."
            ),
        }

    def _contexto_parcelamento(
        self,
        modalidades: set[str],
    ) -> dict:
        planos = self.conhecimento.get("planos", {})
        parcelamento = planos.get("parcelamento", {})

        if modalidades:
            detalhes = {
                modalidade: self._detalhes_modalidade(
                    modalidade,
                    planos,
                )
                for modalidade in sorted(modalidades)
            }

            return {
                "modalidades_mencionadas": sorted(modalidades),
                "detalhes": detalhes,
                "regras_de_parcelamento": parcelamento,
                "regra": (
                    "Considerar exclusivamente as condições da modalidade "
                    "mencionada. Não presumir que outras modalidades "
                    "possuem as mesmas condições do trimestral."
                ),
            }

        return {
            "plano_trimestral": planos.get(
                "trimestral",
                {},
            ),
            "regras_de_parcelamento": parcelamento,
            "regra": (
                "Se não houver modalidade identificável no histórico, "
                "considerar a oferta principal trimestral sem inventar "
                "condições para outras modalidades."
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
                    "identidade_atendimento",
                    "",
                ),
            },
            "principios_de_atendimento": {
                "continuidade": atendimento.get(
                    "continuidade",
                    [],
                ),
                "regras_de_conducao": atendimento.get(
                    "regras_de_conducao",
                    [],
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
                        "objetivo_atendimento",
                        "",
                    ),
                    "identificacao_lead": atendimento.get(
                        "identificacao_lead",
                        {},
                    ),
                    "processo_comercial": atendimento.get(
                        "processo_comercial",
                        [],
                    ),
                }

            elif secao == "dificuldades":
                conteudo = self._obter_caminho(
                    conhecimento,
                    "atendimento.dificuldades_comuns",
                )

            elif secao == "recursos":
                conteudo = self._contexto_recursos(modalidades)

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
                        "modalidades_existentes",
                        [],
                    ),
                    "orientacao": planos.get(
                        "consulta_de_modalidades",
                        (
                            "Quando perguntarem diretamente quais "
                            "modalidades existem, informar todas "
                            "as opções cadastradas."
                        ),
                    ),
                }

            elif secao == "modalidade":
                conteudo = self._contexto_modalidade(modalidades)

            elif secao == "comercial":
                conteudo = self._contexto_comercial(modalidades)

            elif secao == "parcelamento":
                conteudo = self._contexto_parcelamento(modalidades)

            if conteudo:
                resultado.append((secao, conteudo))

        return resultado

    def obter_contexto(
        self,
        mensagem: str,
        historico: list[dict] | None = None,
    ) -> str:
        modalidades = self._resolver_modalidades(
            mensagem,
            historico,
        )

        secoes = self._identificar_secoes(
            mensagem,
            modalidades,
        )

        secoes = self._limitar_secoes(secoes)

        partes = [
            (
                "REFERÊNCIA OFICIAL DO ATENDIMENTO HOOK.\n"
                "Utilize estas informações como fonte factual para responder "
                "ao cliente. A interpretação da intenção e a formulação "
                "da resposta cabem ao assistente. Não invente preços, "
                "inclusões, condições comerciais, links ou procedimentos. "
                "Não transfira informações de uma modalidade para outra."
            ),
            "CONTEXTO GERAL:\n" + self._json_compacto(self._contexto_base()),
        ]

        for nome, conteudo in self._montar_secoes(
            secoes,
            modalidades,
        ):
            partes.append(f"{nome.upper()}:\n{self._json_compacto(conteudo)}")

        return "\n\n".join(partes)
