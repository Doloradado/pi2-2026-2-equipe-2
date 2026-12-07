from dataclasses import dataclass, field
from uuid import UUID

from app.config import MAX_HISTORY_MESSAGES
from app.services.ollama_service import OllamaService
from app.services.regras_transferencia import identificar_transferencia_obrigatoria


@dataclass
class SessaoLocal:
    historico: list[dict] = field(default_factory=list)
    aguardando_humano: bool = False
    motivo_transferencia: str = ""
    resumo_para_humano: str = ""


class AtendimentoService:
    def __init__(self, ollama: OllamaService):
        self.ollama = ollama
        self.sessoes: dict[UUID, SessaoLocal] = {}

    def processar_mensagem(self, session_id: UUID, mensagem: str) -> dict:
        sessao = self.sessoes.setdefault(session_id, SessaoLocal())

        if sessao.aguardando_humano:
            return {
                "resposta": (
                    "Sua conversa está sinalizada para continuidade pela equipe. "
                    "Nesta versão local de testes, a transferência ainda não envia "
                    "uma notificação para Wilson."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": sessao.motivo_transferencia,
                "resumo_para_humano": sessao.resumo_para_humano,
                "status_atendimento": "AGUARDANDO_HUMANO",
            }

        sessao.historico.append({"role": "user", "content": mensagem})

        transferencia, motivo = identificar_transferencia_obrigatoria(mensagem)

        if transferencia:
            resposta = {
                "resposta": (
                    "Entendi. Esse assunto precisa de continuidade pela equipe. "
                    "Nesta versão local de testes, o atendimento ficará sinalizado, "
                    "mas ainda não há notificação automática para Wilson."
                ),
                "transferencia_humana": True,
                "motivo_transferencia": motivo,
                "resumo_para_humano": self._criar_resumo_local(sessao.historico),
            }
        else:
            try:
                contexto = sessao.historico[-MAX_HISTORY_MESSAGES:]
                resposta = self.ollama.responder(contexto)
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
