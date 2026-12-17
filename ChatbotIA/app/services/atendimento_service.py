import re
import unicodedata
from dataclasses import dataclass, field
from uuid import UUID

import requests

from app.config import (
    MAX_HISTORY_MESSAGES,
    BACKEND_API_URL,
    BACKEND_API_KEY,
)
from app.services.conhecimento_service import ConhecimentoService
from app.services.ollama_service import OllamaService
from app.services.regras_transferencia import (
    identificar_transferencia_obrigatoria,
)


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
        r"oi+|oie+|opa+|ola+|e ai|eai|"
        r"hey+|hello+|bom dia|boa tarde|boa noite|"
        r"tudo bem|tudo bom"
        r")"
        r"(?:\s+(?:tudo bem|tudo bom|como vai|como voce esta))?$"
    )

    return bool(re.fullmatch(padrao, texto))


def identificar_aceite_encaminhamento(
    mensagem: str,
    historico: list[dict],
) -> bool:
    """
    Reconhece o consentimento do cliente somente quando a última
    mensagem do assistente ofereceu explicitamente encaminhamento.
    """

    texto = normalizar_mensagem(mensagem)

    if not texto or not historico:
        return False

    ultima_mensagem = historico[-1]

    if ultima_mensagem.get("role") != "assistant":
        return False

    ultima_resposta = normalizar_mensagem(ultima_mensagem.get("content", ""))

    if not ultima_resposta:
        return False

    # A mensagem anterior precisa conter uma oferta explícita
    # de encaminhamento para uma pessoa ou equipe.
    termos_encaminhamento = (
        "encaminhar",
        "encaminhamento",
        "passar para a equipe",
        "transferir para a equipe",
        "falar com a equipe",
        "falar com uma pessoa",
        "atendimento humano",
        "atendente",
        "wilson",
    )

    if not any(termo in ultima_resposta for termo in termos_encaminhamento):
        return False

    # Também precisa existir uma oferta ou pergunta de consentimento.
    termos_oferta = (
        "posso",
        "gostaria",
        "deseja",
        "quer",
        "se quiser",
        "caso queira",
        "podemos",
    )

    if not any(termo in ultima_resposta for termo in termos_oferta):
        return False

    # Respostas afirmativas aceitas.
    respostas_afirmativas = {
        "sim",
        "sim pode",
        "sim por favor",
        "pode",
        "pode encaminhar",
        "pode me encaminhar",
        "pode encaminhar sim",
        "pode ser",
        "claro",
        "claro que sim",
        "quero",
        "quero sim",
        "quero falar",
        "quero falar com a equipe",
        "quero falar com uma pessoa",
        "por favor",
        "pode passar",
        "pode passar para a equipe",
        "aceito",
        "está bem",
        "tudo bem",
        "ok",
        "okay",
    }

    if texto in respostas_afirmativas:
        return True

    # Variações afirmativas que mantêm o sentido de consentimento.
    padroes_afirmativos = (
        r"^(?:sim|claro|ok|okay|pode ser|aceito)"
        r"(?:\s+(?:pode|sim|por favor|encaminhar|me encaminhar))*$",
        r"^(?:pode|quero)"
        r"(?:\s+(?:sim|por favor|me encaminhar|encaminhar|passar))*$",
    )

    return any(re.fullmatch(padrao, texto) for padrao in padroes_afirmativos)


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

        # Não responder automaticamente enquanto o atendimento
        # estiver sob responsabilidade da equipe humana.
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
                    "Sua conversa já foi encaminhada para a equipe, "
                    "que dará continuidade ao atendimento."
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

        # Recuperar o histórico persistido no Backend.
        sessao.historico = self._converter_historico(contexto.get("mensagens", []))

        # Evitar duplicar a mensagem atual, que normalmente já foi
        # registrada no histórico antes da chamada à ChatbotIA.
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

        # Transferências obrigatórias são decididas pelo código,
        # nunca exclusivamente pelo modelo de linguagem.
        transferencia_obrigatoria, motivo_obrigatorio = (
            identificar_transferencia_obrigatoria(mensagem)
        )

        if transferencia_obrigatoria:
            texto_resposta = self._mensagem_de_encaminhamento(motivo_obrigatorio)

            resumo = self._gerar_resumo(
                sessao.historico,
                motivo_obrigatorio,
                sessao.resumo_persistido,
            )

            resposta = {
                "resposta": texto_resposta,
                "transferencia_humana": True,
                "motivo_transferencia": motivo_obrigatorio,
                "resumo_para_humano": resumo,
            }

            sessao.historico.append(
                {
                    "role": "assistant",
                    "content": texto_resposta,
                }
            )

            self._registrar_transferencia(
                session_id,
                sessao,
                resposta,
            )

            return {
                **resposta,
                "status_atendimento": "AGUARDANDO_HUMANO",
            }

        # Reconhecer o aceite contextual de encaminhamento.
        # O histórico é consultado sem a mensagem atual do cliente.
        if identificar_aceite_encaminhamento(
            mensagem,
            sessao.historico[:-1],
        ):
            motivo = "Aceite de encaminhamento para atendimento humano"

            texto_resposta = (
                "Perfeito! Vou encaminhar sua conversa para a equipe "
                "dar continuidade ao atendimento."
            )

            resumo = self._gerar_resumo(
                sessao.historico,
                motivo,
                sessao.resumo_persistido,
            )

            resposta = {
                "resposta": texto_resposta,
                "transferencia_humana": True,
                "motivo_transferencia": motivo,
                "resumo_para_humano": resumo,
            }

            sessao.historico.append(
                {
                    "role": "assistant",
                    "content": texto_resposta,
                }
            )

            self._registrar_transferencia(
                session_id,
                sessao,
                resposta,
            )

            return {
                **resposta,
                "status_atendimento": "AGUARDANDO_HUMANO",
            }

        # Saudações simples não precisam passar pelo modelo.
        if identificar_saudacao(mensagem):
            resposta = {
                "resposta": (
                    "Olá! Sou o assistente virtual do Atendimento Hook. "
                    "Como posso ajudar você?"
                ),
                "transferencia_humana": False,
                "motivo_transferencia": "",
                "resumo_para_humano": "",
            }

        else:
            conhecimento = self.conhecimento.obter_contexto(
                mensagem,
                sessao.historico[:-1],
            )

            if sessao.resumo_persistido:
                conhecimento += (
                    "\n\nCONTEXTO ANTERIOR DO ATENDIMENTO:\n"
                    + sessao.resumo_persistido
                    + "\n\nConsidere essas informações como histórico "
                    "já conhecido. Não as interprete como uma nova "
                    "mensagem do cliente."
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
            raise RuntimeError("A ChatbotIA retornou uma resposta em formato inválido.")

        texto_resposta = resposta.get("resposta", "")

        if not isinstance(texto_resposta, str):
            raise RuntimeError("A ChatbotIA não retornou um texto de resposta válido.")

        transferencia_modelo = resposta.get(
            "transferencia_humana",
            False,
        )

        if not isinstance(transferencia_modelo, bool):
            raise RuntimeError(
                "O indicador de transferência retornado pelo modelo é inválido."
            )

        # O modelo pode sugerir uma transferência, mas não pode
        # executá-la. As transferências obrigatórias e os aceites
        # contextuais já foram verificados deterministicamente.
        transferencia = False

        if not texto_resposta.strip():
            raise RuntimeError("O modelo retornou uma resposta vazia.")

        resposta["motivo_transferencia"] = ""
        resposta["resumo_para_humano"] = ""

        resposta["resposta"] = texto_resposta.strip()
        resposta["transferencia_humana"] = transferencia

        # Atualizar o histórico local.
        sessao.historico.append(
            {
                "role": "assistant",
                "content": resposta["resposta"],
            }
        )

        return {
            **resposta,
            "status_atendimento": "BOT",
        }

    @staticmethod
    def _mensagem_de_encaminhamento(motivo: str) -> str:
        motivo_normalizado = motivo.casefold()

        if "saúde" in motivo_normalizado or "saude" in motivo_normalizado:
            return (
                "Obrigado por compartilhar isso. Como envolve uma questão "
                "de saúde, vou encaminhar sua conversa para a equipe avaliar "
                "com o cuidado necessário."
            )

        if "atendimento humano" in motivo_normalizado:
            return (
                "Claro! Vou encaminhar sua conversa para Wilson ou alguém "
                "da equipe continuar com você por aqui."
            )

        return (
            "Vou encaminhar sua solicitação para a equipe verificar "
            "e dar continuidade ao atendimento."
        )

    @staticmethod
    def _extrair_dados_transferencia(
        resumo_tags: str,
    ) -> tuple[str, str]:
        if not isinstance(resumo_tags, str) or not resumo_tags.strip():
            return "", ""

        padrao = re.search(
            r"Motivo da transferência:\s*(.*?)\s*Resumo:\s*(.*)",
            resumo_tags,
            flags=re.IGNORECASE | re.DOTALL,
        )

        if not padrao:
            return "", resumo_tags.strip()

        return (
            padrao.group(1).strip(),
            padrao.group(2).strip(),
        )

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

    @staticmethod
    def _gerar_resumo(
        historico: list[dict],
        motivo: str,
        resumo_anterior: str,
    ) -> str:
        mensagens_recentes = historico[-MAX_HISTORY_MESSAGES:]

        solicitacoes = []
        mensagens_normalizadas = set()

        for item in mensagens_recentes:
            if item.get("role") != "user":
                continue

            conteudo = item.get("content", "")

            if not isinstance(conteudo, str) or not conteudo.strip():
                continue

            conteudo = conteudo.strip()
            normalizado = normalizar_mensagem(conteudo)

            if not normalizado or normalizado in mensagens_normalizadas:
                continue

            mensagens_normalizadas.add(normalizado)
            solicitacoes.append(conteudo)

        respostas = [
            item["content"].strip()
            for item in mensagens_recentes
            if item.get("role") == "assistant"
            and isinstance(item.get("content"), str)
            and item["content"].strip()
        ]

        partes = [
            f"Motivo da transferência: {motivo}.",
        ]

        if solicitacoes:
            partes.append(
                "Solicitações e informações relatadas pelo cliente: "
                + "; ".join(solicitacoes[-5:])
            )

        if respostas:
            partes.append(
                "Últimas orientações fornecidas: " + "; ".join(respostas[-2:])
            )

        if resumo_anterior.strip():
            partes.append("Resumo anterior disponível: " + resumo_anterior.strip())

        return " ".join(partes)[:2000]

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
                "Não foi possível recuperar o contexto da sessão: " f"{erro}"
            ) from erro

        except ValueError as erro:
            raise RuntimeError(
                "O Backend retornou um JSON inválido ao consultar a sessão."
            ) from erro

    def _registrar_transferencia(
        self,
        session_id: UUID,
        sessao: SessaoLocal,
        resposta: dict,
    ) -> None:
        motivo = (
            resposta.get("motivo_transferencia")
            or "Necessidade de avaliação pela equipe"
        ).strip()

        resumo = resposta.get(
            "resumo_para_humano",
            "",
        ).strip()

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
                "Não foi possível registrar a transferência no Backend: " f"{erro}"
            ) from erro

        sessao.aguardando_humano = True
        sessao.motivo_transferencia = motivo
        sessao.resumo_para_humano = resumo

        sessao.resumo_persistido = (
            f"Motivo da transferência: {motivo}\n\n" f"Resumo:\n{resumo}"
        )

    def reiniciar_sessao(self, session_id: UUID) -> bool:
        """Remove somente o estado temporário local da sessão."""
        return self.sessoes.pop(session_id, None) is not None
