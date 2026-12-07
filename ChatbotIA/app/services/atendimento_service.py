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

        if sessao.aguardando_humano:
            return {
                "resposta": (
                    "Seu atendimento está sinalizado para continuidade pela equipe. "
                    "Wilson ou um responsável dará sequência à sua solicitação."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": sessao.motivo_transferencia,
                "resumo_para_humano": sessao.resumo_para_humano,
                "status_atendimento": "AGUARDANDO_HUMANO",
            }

        sessao.historico.append({"role": "user", "content": mensagem})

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
                "resumo_para_humano": self._criar_resumo_local(sessao.historico),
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

        sessao.historico.append({"role": "assistant", "content": resposta["resposta"]})

        if resposta["transferencia_humana"]:
            self._registrar_transferencia(sessao, resposta)

        return {
            **resposta,
            "status_atendimento": (
                "AGUARDANDO_HUMANO" if sessao.aguardando_humano else "BOT"
            ),
        }

    def _registrar_transferencia(self, sessao: SessaoLocal, resposta: dict) -> None:
        sessao.aguardando_humano = True
        sessao.motivo_transferencia = (
            resposta["motivo_transferencia"] or "Avaliação da equipe necessária"
        )
        sessao.resumo_para_humano = resposta[
            "resumo_para_humano"
        ] or self._criar_resumo_local(sessao.historico)

    def reiniciar_sessao(self, session_id: UUID) -> bool:
        return self.sessoes.pop(session_id, None) is not None

    @staticmethod
    def _criar_resumo_local(historico: list[dict]) -> str:
        trechos = []

        for item in historico[-8:]:
            autor = "Cliente" if item["role"] == "user" else "Atendimento Hook"
            trechos.append(f"{autor}: {item['content']}")

        return "\n".join(trechos)
