import re
import unicodedata
from dataclasses import dataclass, field
from uuid import UUID

from app.config import MAX_HISTORY_MESSAGES
from app.services.conhecimento_service import ConhecimentoService
from app.services.ollama_service import OllamaService
from app.services.regras_transferencia import identificar_transferencia_obrigatoria


def normalizar_mensagem(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(
        caractere for caractere in texto if unicodedata.category(caractere) != "Mn"
    )
    texto = re.sub(r"[!?.,;:]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def identificar_saudacao(mensagem: str) -> bool:
    texto = normalizar_mensagem(mensagem)

    padrao = (
        r"^(?:"
        r"oi+|oie+|oui+|ola+|opa+|e ai|eai|"
        r"hey+|hello+|bom dia|boa tarde|boa noite|"
        r"tudo bem|tudo bom"
        r")"
        r"(?:\s+(?:tudo bem|tudo bom|como vai|como voce esta))?$"
    )

    return bool(re.fullmatch(padrao, texto))


def identificar_pergunta_sobre_planos(mensagem: str) -> bool:
    texto = normalizar_mensagem(mensagem)

    padroes = [
        r"\bquais (sao )?os planos\b",
        r"\bquais planos\b",
        r"\bque planos\b",
        r"\btem outros planos\b",
        r"\bexistem outros planos\b",
        r"\bquais as modalidades\b",
        r"\bquais modalidades\b",
        r"\bquais opcoes de plano\b",
        r"\bopcoes de planos\b",
        r"\bme fale sobre os planos\b",
        r"\bquero conhecer os planos\b",
        r"\bquero saber sobre os planos\b",
    ]

    return any(re.search(padrao, texto) for padrao in padroes)


@dataclass
class SessaoLocal:
    historico: list[dict] = field(default_factory=list)
    aguardando_humano: bool = False
    motivo_transferencia: str = ""
    resumo_para_humano: str = ""
    resumo_persistido: str = ""


class AtendimentoService:
    def __init__(
        self,
        ollama: OllamaService,
        conhecimento: ConhecimentoService | None = None,
    ):
        self.ollama = ollama
        self.conhecimento = conhecimento or ConhecimentoService()
        self.sessoes: dict[UUID, SessaoLocal] = {}

    def processar_mensagem(self, session_id: UUID, mensagem: str) -> dict:
        sessao = self.sessoes.setdefault(session_id, SessaoLocal())

        contexto = self._obter_contexto_backend(session_id)

        status_atendimento = (contexto.get("statusAtendimento") or "BOT").upper()

        sessao.resumo_persistido = contexto.get("resumoTags") or ""

        motivo_persistido, resumo_persistido = self._extrair_dados_transferencia(
            sessao.resumo_persistido
        )

        if status_atendimento in (
            "AGUARDANDO_HUMANO",
            "EM_ATENDIMENTO_HUMANO",
        ):
            sessao.aguardando_humano = True
            sessao.motivo_transferencia = (
                motivo_persistido or sessao.motivo_transferencia
            )
            sessao.resumo_para_humano = resumo_persistido or sessao.resumo_para_humano

            return {
                "resposta": (
                    "Seu atendimento está sinalizado para continuidade pela equipe. "
                    "Wilson ou um responsável dará sequência à sua solicitação."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": sessao.motivo_transferencia,
                "resumo_para_humano": sessao.resumo_para_humano,
                "status_atendimento": status_atendimento,
            }

        if status_atendimento != "BOT":
            raise RuntimeError(
                f"Estado de atendimento não reconhecido: {status_atendimento}"
            )

        sessao.aguardando_humano = False

        sessao.historico = self._converter_historico(contexto.get("mensagens", []))

        ultima_mensagem = sessao.historico[-1] if sessao.historico else None

        if not (
            ultima_mensagem
            and ultima_mensagem.get("role") == "user"
            and ultima_mensagem.get("content", "").strip() == mensagem.strip()
        ):
            sessao.historico.append(
                {
                    "role": "user",
                    "content": mensagem,
                }
            )

        transferencia, motivo = identificar_transferencia_obrigatoria(mensagem)

        if identificar_pergunta_sobre_planos(mensagem):
            resposta = {
                "resposta": (
                    "Nosso principal plano é o trimestral, com duração de 3 meses, "
                    "por R$ 349,90. Ele inclui 3 treinos personalizados e 1 plano "
                    "alimentar, com possibilidade de parcelamento em até 12 vezes. "
                    "Para conhecer as outras modalidades, Wilson ou um responsável "
                    "da nossa equipe poderá orientar você. Vou sinalizar seu "
                    "atendimento para essa continuidade."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": (
                    "Solicitação de informações sobre outras modalidades de plano"
                ),
                "resumo_para_humano": self._criar_resumo_local(sessao.historico),
            }

        elif transferencia:
            resposta = {
                "resposta": (
                    "Entendi. Esse assunto precisa de continuidade pela equipe. "
                    "Vou sinalizar seu atendimento para Wilson ou um responsável."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": motivo,
                "resumo_para_humano": "",
            }

        elif identificar_saudacao(mensagem):
            resposta = {
                "resposta": (
                    "Olá! Sou o assistente virtual automático do Método HOOK. "
                    "Como posso ajudar você?"
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }

        else:
            try:
                conhecimento = self.conhecimento.obter_contexto(
                    mensagem,
                    sessao.historico[:-1],
                )

                historico_modelo = [
                    {
                        "role": "system",
                        "content": conhecimento,
                    },
                    *sessao.historico[-MAX_HISTORY_MESSAGES:],
                ]

                resposta = self.ollama.responder(historico_modelo)

            except Exception:
                sessao.historico.pop()
                raise

        elif identificar_saudacao(mensagem):
            resposta = {
                "resposta": (
                    "Olá! Sou o assistente virtual automático do Método HOOK. "
                    "Como posso ajudar você?"
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }

        else:
            resposta_deterministica = self._responder_consulta_comercial(mensagem)

            if resposta_deterministica:
                resposta = {
                    "resposta": resposta_deterministica,
                    "transferencia_humana": False,
                    "motivo_transferencia": "",
                    "resumo_para_humano": "",
                }

            else:
                conhecimento = self.conhecimento.obter_contexto(
                    mensagem,
                    sessao.historico[:-1],
                )

                historico_modelo = [
                    {
                        "role": "system",
                        "content": conhecimento,
                    },
                    *sessao.historico[-MAX_HISTORY_MESSAGES:],
                ]

                resposta = self.ollama.responder(historico_modelo)

                if not isinstance(resposta, dict):
                    raise RuntimeError(
                        "A ChatbotIA retornou uma resposta em formato inválido."
                    )

        if not isinstance(resposta.get("resposta"), str):
            raise RuntimeError("A ChatbotIA não retornou um texto de resposta válido.")

        resposta["transferencia_humana"] = bool(
            resposta.get("transferencia_humana", False)
        )

        if resposta["transferencia_humana"]:
            motivo = (resposta.get("motivo_transferencia") or "").strip()

            resposta["motivo_transferencia"] = (
                motivo or "Necessidade de continuidade pela equipe"
            )

            resumo = resposta.get("resumo_para_humano")

            if not isinstance(resumo, str) or not resumo.strip():
                resumo = self._gerar_resumo_ia(
                    sessao.historico,
                    resposta["motivo_transferencia"],
                    "",
                )

            resposta["resumo_para_humano"] = resumo.strip()

            if not resposta["resumo_para_humano"]:
                raise RuntimeError(
                    "Não foi possível gerar um resumo válido para a transferência."
                )

        sessao.historico.append(
            {
                "role": "assistant",
                "content": resposta["resposta"],
            }
        )

        if resposta["transferencia_humana"]:
            self._registrar_transferencia(
                session_id,
                sessao,
                resposta,
            )

        return {
            **resposta,
            "status_atendimento": (
                "AGUARDANDO_HUMANO" if sessao.aguardando_humano else "BOT"
            ),
        }

    @staticmethod
    def _responder_consulta_comercial(mensagem: str) -> str | None:
        modalidades = identificar_modalidades(mensagem)
        consulta_preco = eh_consulta_de_preco(mensagem)
        consulta_recursos = eh_consulta_de_recursos(mensagem)

        if not consulta_preco and not consulta_recursos:
            return None

        if not modalidades:
            if consulta_preco:
                return (
                    "A consultoria possui modalidades mensal, trimestral, "
                    "semestral e anual. Qual delas você deseja consultar?"
                )

            return None

        if len(modalidades) > 1:
            return (
                "A consultoria possui modalidades mensal, trimestral, "
                "semestral e anual. Sobre qual plano você deseja saber?"
            )

        modalidade = next(iter(modalidades))

        if modalidade != "trimestral":
            nome_modalidade = {
                "mensal": "mensal",
                "semestral": "semestral",
                "anual": "anual",
            }[modalidade]

            return (
                f"As informações sobre valores e recursos do plano {nome_modalidade} "
                "precisam ser confirmadas com Wilson ou um responsável. "
                "Não quero passar informações incorretas."
            )

        return None

    @staticmethod
    def _extrair_dados_transferencia(resumo_tags: str) -> tuple[str, str]:
        if not isinstance(resumo_tags, str) or not resumo_tags.strip():
            return "", ""

        padrao = re.search(
            r"Motivo da transferência:\s*(.*?)" r"\s*Resumo:\s*(.*)",
            resumo_tags,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if not padrao:
            return "", resumo_tags.strip()

        motivo = padrao.group(1).strip()
        resumo = padrao.group(2).strip()

        return motivo, resumo

    def _obter_contexto_backend(self, session_id: UUID) -> dict:
        if not BACKEND_API_KEY:
            raise RuntimeError("BACKEND_API_KEY não está configurada.")

        url = f"{BACKEND_API_URL.rstrip('/')}" f"/api/Sessao/{session_id}/contexto"

        try:
            resposta = requests.get(
                url,
                headers={
                    "X-ChatbotIA-Key": BACKEND_API_KEY,
                },
                timeout=10,
            )

            resposta.raise_for_status()
            contexto = resposta.json()

            if not isinstance(contexto, dict):
                raise RuntimeError("O Backend retornou um contexto de sessão inválido.")

            return contexto

        except requests.RequestException as erro:
            raise RuntimeError(
                f"Não foi possível recuperar o contexto da sessão: {erro}"
            ) from erro

        except ValueError as erro:
            raise RuntimeError(
                "O Backend retornou um JSON inválido ao consultar a sessão."
            ) from erro

    @staticmethod
    def _converter_historico(mensagens: list) -> list[dict]:
        historico = []

        if not isinstance(mensagens, list):
            return historico

        for mensagem in mensagens:
            if not isinstance(mensagem, dict):
                continue

            remetente = str(mensagem.get("remetente", "")).strip().upper()

            conteudo = mensagem.get("conteudo", "")

            if not isinstance(conteudo, str) or not conteudo.strip():
                continue

            if remetente == "CLIENTE":
                role = "user"
            elif remetente in ("BOT", "ADMIN", "ATENDENTE"):
                role = "assistant"
            else:
                continue

            historico.append(
                {
                    "role": role,
                    "content": conteudo,
                }
            )

        return historico

    def _gerar_resumo_ia(
        self,
        historico: list[dict],
        motivo: str,
        resumo_anterior: str,
    ) -> str:
        mensagens_recentes = historico[-MAX_HISTORY_MESSAGES:]

        mensagens_cliente = [
            mensagem["content"].strip()
            for mensagem in mensagens_recentes
            if mensagem.get("role") == "user"
            and isinstance(mensagem.get("content"), str)
            and mensagem["content"].strip()
        ]

        ultima_solicitacao = (
            mensagens_cliente[-1]
            if mensagens_cliente
            else "Não foi identificada uma solicitação textual do cliente."
        )

        instrucao = (
            "Gere um resumo objetivo da conversa para um atendente humano "
            "do Método HOOK. A transferência já foi decidida pelo sistema. "
            "A solicitação do CLIENTE é a parte mais importante do resumo. "
            "Não produza um resumo composto apenas pelas informações "
            "fornecidas pelo BOT. Registre o que o cliente perguntou, "
            "solicitou ou informou e, quando relevante, o que o BOT respondeu. "
            "Inclua dúvidas ainda não esclarecidas e o motivo pelo qual a "
            "equipe humana precisa dar continuidade. "
            "Utilize somente fatos presentes no histórico. Não invente dados, "
            "não faça suposições e não atribua ao cliente informações ditas "
            "somente pelo BOT. "
            "Não repita a conversa integralmente. "
            f"Motivo da transferência: {motivo}. "
            f"Última solicitação identificada do cliente: "
            f"{ultima_solicitacao}. "
            f"Resumo anterior da sessão: "
            f"{resumo_anterior or 'Não existe resumo anterior relevante.'}. "
            "Retorne o resultado no campo resumo_para_humano."
        )

        historico_modelo = [
            {
                "role": "system",
                "content": instrucao,
            },
            *mensagens_recentes,
        ]

        resultado = self.ollama.responder(historico_modelo)

        resumo = resultado.get("resumo_para_humano", "")

        if not isinstance(resumo, str) or not resumo.strip():
            raise RuntimeError(
                "O Ollama não retornou um resumo válido para a transferência."
            )

        return resumo.strip()

    def _registrar_transferencia(
        self,
        session_id: UUID,
        sessao: SessaoLocal,
        resposta: dict,
    ) -> None:
        motivo = resposta["motivo_transferencia"]
        resumo = resposta["resumo_para_humano"].strip()

        if not resumo:
            raise RuntimeError(
                "Não é possível transferir o atendimento sem um resumo válido."
            )

        if not BACKEND_API_KEY:
            raise RuntimeError("BACKEND_API_KEY não está configurada.")

        url = f"{BACKEND_API_URL.rstrip('/')}" f"/api/Sessao/{session_id}/transferir"

        try:
            resposta_backend = requests.put(
                url,
                headers={
                    "Content-Type": "application/json",
                    "X-ChatbotIA-Key": BACKEND_API_KEY,
                },
                json={
                    "motivo": motivo,
                    "resumo": resumo,
                },
                timeout=10,
            )

            resposta_backend.raise_for_status()

        except requests.RequestException as erro:
            raise RuntimeError(
                f"Não foi possível registrar a transferência no Backend: {erro}"
            ) from erro

        sessao.aguardando_humano = True
        sessao.motivo_transferencia = motivo
        sessao.resumo_para_humano = resumo
        sessao.resumo_persistido = (
            f"Motivo da transferência: {motivo}\n\nResumo:\n{resumo}"
        )

    def reiniciar_sessao(self, session_id: UUID) -> bool:
        """Remove somente o estado temporário local da sessão."""
        return self.sessoes.pop(session_id, None) is not None
